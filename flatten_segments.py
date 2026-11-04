"""
Script Name: Flatten Segments
Written By: Kieran Hanrahan

Script Version: 2.1.0
Flame Version: 2025

URL: http://github.com/khanrahan/flatten-segments

Creation Date: 01.12.24
Update Date: 03.07.25

Description:

    Takes vertically stacked segments and flattens them to just the top most segments.

Menus:

    Right-click selected segments in a sequence --> Edit... --> Flatten Segments

To Install:

    For all users, copy this file to:
    /opt/Autodesk/shared/python/

    For a specific user on Linux, copy this file to:
    /home/<user_name>/flame/python/

    For a specific user on Mac, copy this file to:
    /Users/<user_name>/Library/Preferences/Autodesk/flame/python/
"""

import flame
from PySide6 import QtCore, QtGui, QtWidgets

from flatten_segments_pyflame_button import PyFlameButton
from flatten_segments_pyflame_label import PyFlameLabel
from flatten_segments_pyflame_message_window import PyFlameMessageWindow
from flatten_segments_pyflame_push_button_menu import PyFlamePushButtonMenu

TITLE = 'Flatten Segments'
VERSION_INFO = (2, 1, 0)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'


class FlattenSegments:
    """Flatten segments.

    Takes vertically stacked segments and flattens them to just the top most segment.
    """

    def __init__(self, selection):

        self.message(TITLE_VERSION)
        self.message(f'Script called from {__file__}')

        self.selection = selection
        self.segments = []

        self.desktop = flame.project.current_project.current_workspace.desktop
        self.sequence = None
        self.sequence_current_time_initial = None
        self.reel_temp = None
        self.destination_version = None
        self.destination_track = None

        self.discard = False

        # Starting Dimensions
        self.window_x = 200
        self.window_y = 130

        self.main_window()

    @staticmethod
    def message(string):
        """Print message to shell window and append global MESSAGE_PREFIX."""
        print(' '.join([MESSAGE_PREFIX, string]))

    def get_specific_parent(self, child, targets):
        """Ascend up the chain of parents until finding the target object.

        Args:
            child: Starting flame object.
            targets: Tuple.  same as isinstance takes.
        """
        parents = []

        while child:
            if isinstance(child, targets):
                break
            child = child.parent
            parents.append(child)

        return parents[-1]

    def get_parent_sequence(self, child):
        """A timeline seems possible to be PyClip or a PySequence."""
        return self.get_specific_parent(child, (flame.PyClip, flame.PySequence))

    def get_parent_track(self, flame_object):
        """Get parent PyTrack object."""
        return self.get_specific_parent(flame_object, (flame.PyTrack))

    def get_parent_version(self, flame_object):
        """Get parent PyVersion object."""
        return self.get_specific_parent(flame_object, (flame.PyVersion))

    def get_track_index(self, segment):
        """Get index of parent PyTrack."""
        track = self.get_parent_track(segment)
        version = self.get_parent_version(segment)
        return version.tracks.index(track)

    def get_version_index(self, segment):
        """Get index of parent PyVersion."""
        version = self.get_parent_version(segment)
        return self.sequence.versions.index(version)

    def deselect_selection(self):
        """Deselect everything so that lifting from the sequence may begin."""
        for item in self.selection:
            item.selected = False

    def filter_selection(self):
        """Store the selected segments, leaving out gaps and transitions."""
        self.segments = [
            item for item in self.selection
            if isinstance(item, flame.PySegment) and item.type != 'Gap']

    def sort_selection(self):
        """Sort selected PySegment objects.

        Put the selected segments in order from left to right, bottom to top.  This
        is necessary so segments on higher tracks overwrite the lower ones.
        """
        segment_version_track = []

        for segment in self.segments:
            segment_version_track.append(
                    (segment,
                     self.get_version_index(segment),
                     self.get_track_index(segment)))

        ordered_segments = sorted(segment_version_track, key=lambda x: (x[1], x[2]))
        self.segments = [obj for (obj, version, track) in ordered_segments]

    def create_temp_reel(self):
        """Create temporary reel.

        Create temporary reel on the desktop to contain the segments during
        flattening.
        """
        self.reel_temp = self.desktop.reel_groups[0].create_reel(
                'Flatten Segments TEMP')

    def delete_temp_reel(self):
        """Remove it when no longer needed."""
        flame.delete(self.reel_temp)

    def create_destination(self):
        """Create and store destination track & version in self.sequence."""
        self.destination_version = self.sequence.create_version()
        self.destination_track = self.destination_version.tracks[0]

    def flatten_segments(self):
        """Flatten the selection.

        This function only takes PySegments. All transitions and gaps should already
        be filtered out.  Copy each selected segment out and then overwrite edit to the
        destination track.  Working from the bottom up, the top most segments are what
        will remain at the end.
        """
        for segment in self.segments:
            segment.selected = True
            new_clip = self.sequence.copy_selection_to_media_panel(self.reel_temp)
            self.sequence.overwrite(new_clip, segment.record_in, self.destination_track)
            flame.execute_shortcut('Deselect')

    def discard_versions(self):
        """Delete version of the parent sequence that are not the destination track."""
        for version in self.sequence.versions:
            if version != self.destination_version:
                flame.delete(version, confirm=False)

    def deselect_entire_desktop(self):
        """Deselect entire desktop."""
        desktop_current = flame.project.current_project.current_workspace.desktop

        for reel_group in desktop_current.reel_groups:
            for reel in reel_group.reels:
                for child in reel.children:
                    child.selected = False

    def process_selection(self):
        """Where the work gets done!"""
        # Store Current Sequence & Current Time
        self.sequence = self.get_parent_sequence(self.segments[0])
        self.sequence_current_time_initial = self.sequence.current_time.get_value()

        # Prepare Selection
        self.deselect_selection()
        self.sort_selection()

        # Create Temporary Reel
        self.create_temp_reel()
        self.message('Created temporary reel.')

        # Create Destination Version
        self.create_destination()

        # FLatten
        self.flatten_segments()
        self.message('Segments flattened.')

        # Cleanup
        self.delete_temp_reel()
        self.message('Deleted temporary reel.')

        if self.discard:
            self.discard_versions()
            self.message('Discarded original segments.')

        flame.execute_shortcut('Close Current Sequence')

        # Restore Selection
        # Necessary to deselect the entire desktop because otherwise the selection moves
        # to the first clip in the first reel during delete_temp_reel()
        self.deselect_entire_desktop()
        self.sequence.selected = True

        # Restore Positioner Position/Time
        self.sequence.current_time = self.sequence_current_time_initial

        # Park Vertical Positioner on Destination Track
        self.sequence.primary_track = self.destination_track

    def main_window(self):
        """The only GUI."""

        def sources_btn_toggle():
            """Update discard attribute when toggled."""
            if self.btn_sources.text() == 'Keep':
                self.discard = False
            else:
                self.discard = True

        def okay_button():
            """Triggered when the Okay button at the bottom is pressed."""
            self.filter_selection()

            if not self.segments:
                PyFlameMessageWindow.error(
                    'Select at least one segment. '
                    'Gaps and transitions cannot be flattened.',
                    self.window,
                    title='Nothing to flatten')
                return

            if self.discard and not PyFlameMessageWindow.confirm(
                    'Confirm Discard',
                    'This will remove the starting segments and leave only the '
                    'flattened segments remaining.<br/>This cannot be undone.',
                    self.window):
                return

            self.process_selection()
            self.message('Done!')
            self.window.close()

        def cancel_button():
            """Triggered when the Cancel button at the bottom is pressed."""
            self.message('Cancelled!')
            self.window.close()

        self.window = QtWidgets.QWidget()

        self.window.setMinimumSize(self.window_x, self.window_y)
        self.window.setStyleSheet('background-color: #272727')
        self.window.setWindowTitle(TITLE_VERSION)
        self.window.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        # Center Window
        resolution = QtGui.QGuiApplication.primaryScreen().screenGeometry()

        self.window.move(
                (resolution.width() / 2) - (self.window_x / 2),
                (resolution.height() / 2) - (self.window_y / 2 + 44))

        # Labels
        self.label_sources = PyFlameLabel('Source Segments', 'normal')

        # Buttons
        self.btn_sources = PyFlamePushButtonMenu(
                'Keep', ['Keep', 'Discard'], menu_action=sources_btn_toggle)

        self.btn_ok = PyFlameButton(
            'Ok', okay_button, button_color='blue', button_width=110)
        self.btn_cancel = PyFlameButton('Cancel', cancel_button, button_width=110)

        # Layout
        self.grid = QtWidgets.QGridLayout()
        self.grid.setVerticalSpacing(10)
        self.grid.setHorizontalSpacing(10)
        self.grid.addWidget(self.label_sources, 0, 0)
        self.grid.addWidget(self.btn_sources, 0, 1)

        self.hbox = QtWidgets.QHBoxLayout()
        self.hbox.addStretch(1)
        self.hbox.addWidget(self.btn_cancel)
        self.hbox.addWidget(self.btn_ok)

        self.vbox = QtWidgets.QVBoxLayout()
        self.vbox.setContentsMargins(20, 20, 20, 20)
        self.vbox.addLayout(self.grid)
        self.vbox.addSpacing(20)
        self.vbox.addLayout(self.hbox)

        self.window.setLayout(self.vbox)
        self.window.show()

        return self.window


def scope_segment(selection):
    """Return bool for whether selection contains only valid objects.

    PyTransition is included because a shift + left click range selection of segments
    will include the transitions in between.  Otherwise, the artist will not be
    presented with the menu item.
    """
    valid_objects = (
            flame.PyClip,
            flame.PySegment,
            flame.PyTransition)

    return all(isinstance(item, valid_objects) for item in selection)


def get_timeline_custom_ui_actions():
    """Python hook to add custom right click menu inside timeline window."""
    return [{'name': 'Edit...',
             'actions': [{'name': 'Flatten Segments',
                          'isVisible': scope_segment,
                          'execute': FlattenSegments,
                          'minimumVersion': '2025'}]
           }]
