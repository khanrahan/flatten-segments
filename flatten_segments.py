"""
Script Name: Flatten Segments
Written By: Kieran Hanrahan

Script Version: 2.1.0
Flame Version: 2025

URL: http://github.com/khanrahan/flatten-segments

Creation Date: 01.12.24
Update Date: 03.07.25

Description:

    Takes vertically stacked segments and flattens them to just the top most
    segments.

Menus:

    Right-click selected segments in a sequence --> Edit... -->
        Flatten Segments

To Install:

    For all users, copy this file to:
    /opt/Autodesk/shared/python/

    For a specific user on Linux, copy this file to:
    /home/<user_name>/flame/python/

    For a specific user on Mac, copy this file to:
    /Users/<user_name>/Library/Preferences/Autodesk/flame/python/
"""  # noqa: D205, D212, D415

from __future__ import annotations

from typing import Any

import flame
from PySide6 import QtWidgets

from flatten_segments_pyflame_message_window import PyFlameMessageWindow
from flatten_segments_window_main import WindowMain

TITLE = 'Flatten Segments'
VERSION_INFO = (2, 1, 0)
VERSION = '.'.join([str(num) for num in VERSION_INFO])
TITLE_VERSION = f'{TITLE} v{VERSION}'
MESSAGE_PREFIX = '[PYTHON]'
SOURCE_KEEP = 'Keep'
SOURCE_DISCARD = 'Discard'


class FlattenSegments:
    """Flatten segments.

    Takes vertically stacked segments and flattens them to just the top most
    segment.

    Attributes:
        selection: The original selection, including any transitions.
        segments: The selected segments, without gaps or transitions.
        desktop: The current Flame desktop.
        sequence: The sequence or clip containing the segments.
        sequence_current_time_initial: The positioner time before flattening.
        reel_temp: Temporary reel holding the copied segments.
        destination_version: New version that receives the flattened result.
        destination_track: First track of the destination version.
    """

    def __init__(self, selection: tuple[object, ...]) -> None:
        """Initialize FlattenSegments instance and show the main window.

        Args:
            selection: Tuple of selected Flame objects provided by the Flame
                API.
        """
        self._message(TITLE_VERSION)
        self._message(f'Script called from {__file__}')

        self.selection = selection
        self.segments: list[flame.PySegment] = []

        self.desktop = flame.project.current_project.current_workspace.desktop
        self.sequence: flame.PySequence | flame.PyClip | None = None
        self.sequence_current_time_initial: int | None = None
        self.reel_temp: flame.PyReel | None = None
        self.destination_version: flame.PyVersion | None = None
        self.destination_track: flame.PyTrack | None = None

        # Windows
        self._windows = {
            'parent': self._get_flame_parent(),
            'main': None,
        }
        self._windows['main'] = WindowMain(TITLE_VERSION, self._windows['parent'])

        self._windows['main'].sources = [SOURCE_KEEP, SOURCE_DISCARD]
        self._windows['main'].source_selected = SOURCE_KEEP

        # Window Signals
        self._windows['main'].signal_ok.connect(self._on_ok_clicked)
        self._windows['main'].signal_cancel.connect(self._on_cancel_clicked)

        self._windows['main'].show()

    @staticmethod
    def _message(string: str) -> None:
        """Print message to shell window and append global MESSAGE_PREFIX.

        Args:
            string: Message string to print.
        """
        print(' '.join([MESSAGE_PREFIX, string]))

    @staticmethod
    def _get_flame_parent() -> QtWidgets.QWidget | None:
        """Get the Flame main window QtWidget for use as parent window.

        Returns:
            The Flame main window if found, otherwise None. QtWidgets can
            accept None as a parent, so returning None is safe.
        """
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == 'CF Main Window':
                return widget
        FlattenSegments._message('Could not find Flame main window!')
        return None

    @staticmethod
    def _get_specific_parent(
            child: object, targets: type | tuple[type, ...]
    ) -> object:
        """Ascend up the chain of parents until finding the target object.

        Args:
            child: Starting flame object.
            targets: Type or tuple of types, same as isinstance takes.

        Returns:
            The first object in the chain that is an instance of targets.
        """
        parents = []

        while child:
            if isinstance(child, targets):
                break
            child = child.parent
            parents.append(child)

        return parents[-1]

    def _get_sequence_parent(
            self, child: object
    ) -> flame.PySequence | flame.PyClip:
        """Get the parent PySequence or PyClip.

        A timeline seems possible to be PyClip or a PySequence.

        Args:
            child: Starting flame object.

        Returns:
            The parent PySequence or PyClip.
        """
        return self._get_specific_parent(child, (flame.PyClip, flame.PySequence))

    def _get_track_parent(self, child: object) -> flame.PyTrack:
        """Get parent PyTrack object.

        Args:
            child: Starting flame object.

        Returns:
            The parent PyTrack.
        """
        return self._get_specific_parent(child, (flame.PyTrack))

    def _get_version_parent(self, child: object) -> flame.PyVersion:
        """Get parent PyVersion object.

        Args:
            child: Starting flame object.

        Returns:
            The parent PyVersion.
        """
        return self._get_specific_parent(child, (flame.PyVersion))

    def _get_track_index(self, segment: flame.PySegment) -> int:
        """Get index of parent PyTrack.

        Args:
            segment: Segment to look up.

        Returns:
            Index of the segment's track within its version.
        """
        track = self._get_track_parent(segment)
        version = self._get_version_parent(segment)
        return version.tracks.index(track)

    def _get_version_index(self, segment: flame.PySegment) -> int:
        """Get index of parent PyVersion.

        Args:
            segment: Segment to look up.

        Returns:
            Index of the segment's version within the sequence.
        """
        version = self._get_version_parent(segment)
        return self.sequence.versions.index(version)

    def _selection_deselect(self) -> None:
        """Deselect everything so that lifting from the sequence may begin."""
        for item in self.selection:
            item.selected = False

    def _segments_filter(self) -> None:
        """Store the selected segments, leaving out gaps and transitions."""
        self.segments = [
            item for item in self.selection
            if isinstance(item, flame.PySegment) and item.type != 'Gap']

    def _segments_sort(self) -> None:
        """Sort selected PySegment objects.

        Put the selected segments in order from left to right, bottom to top.
        This is necessary so segments on higher tracks overwrite the lower
        ones.
        """
        segment_version_track = []

        for segment in self.segments:
            segment_version_track.append(
                    (segment,
                     self._get_version_index(segment),
                     self._get_track_index(segment)))

        ordered_segments = sorted(segment_version_track, key=lambda x: (x[1], x[2]))
        self.segments = [obj for (obj, version, track) in ordered_segments]

    def _reel_temp_create(self) -> None:
        """Create temporary reel.

        Create temporary reel on the desktop to contain the segments during
        flattening.
        """
        self.reel_temp = self.desktop.reel_groups[0].create_reel(
                'Flatten Segments TEMP')

    def _reel_temp_delete(self) -> None:
        """Remove it when no longer needed."""
        flame.delete(self.reel_temp)

    def _destination_create(self) -> None:
        """Create and store destination track & version in self.sequence."""
        self.destination_version = self.sequence.create_version()
        self.destination_track = self.destination_version.tracks[0]

    def _segments_flatten(self) -> None:
        """Flatten the selected segments.

        This function only takes PySegments. All transitions and gaps should
        already be filtered out.  Copy each selected segment out and then
        overwrite edit to the destination track.  Working from the bottom up,
        the top most segments are what will remain at the end.
        """
        for segment in self.segments:
            segment.selected = True
            new_clip = self.sequence.copy_selection_to_media_panel(self.reel_temp)
            self.sequence.overwrite(new_clip, segment.record_in, self.destination_track)
            flame.execute_shortcut('Deselect')

    def _versions_discard(self) -> None:
        """Delete every version except the destination version."""
        for version in self.sequence.versions:
            if version != self.destination_version:
                flame.delete(version, confirm=False)

    def _desktop_deselect(self) -> None:
        """Deselect entire desktop."""
        desktop_current = flame.project.current_project.current_workspace.desktop

        for reel_group in desktop_current.reel_groups:
            for reel in reel_group.reels:
                for child in reel.children:
                    child.selected = False

    def _selection_process(self, discard: bool) -> None:
        """Where the work gets done!

        Args:
            discard: True to delete every version except the new one.
        """
        # Store Current Sequence & Current Time
        self.sequence = self._get_sequence_parent(self.segments[0])
        self.sequence_current_time_initial = self.sequence.current_time.get_value()

        # Prepare Selection
        self._selection_deselect()
        self._segments_sort()

        # Create Temporary Reel
        self._reel_temp_create()
        self._message('Created temporary reel.')

        # Create Destination Version
        self._destination_create()

        # FLatten
        self._segments_flatten()
        self._message('Segments flattened.')

        # Cleanup
        self._reel_temp_delete()
        self._message('Deleted temporary reel.')

        if discard:
            self._versions_discard()
            self._message('Discarded original segments.')

        flame.execute_shortcut('Close Current Sequence')

        # Restore Selection
        # Necessary to deselect the entire desktop because otherwise the
        # selection moves to the first clip in the first reel during
        # deleting the temporary reel.
        self._desktop_deselect()
        self.sequence.selected = True

        # Restore Positioner Position/Time
        self.sequence.current_time = self.sequence_current_time_initial

        # Park Vertical Positioner on Destination Track
        self.sequence.primary_track = self.destination_track

    def _on_ok_clicked(self) -> None:
        """Handle Ok button press.

        Shows an error and keeps the window open if there are no segments to
        flatten. Asks for confirmation first if the source segments are to be
        discarded. Then flattens the segments and closes the window.
        """
        self._segments_filter()

        if not self.segments:
            PyFlameMessageWindow.error(
                'Select at least one segment. '
                'Gaps and transitions cannot be flattened.',
                self._windows['main'],
                title='Nothing to flatten')
            return

        discard = self._windows['main'].source_selected == SOURCE_DISCARD

        if discard and not PyFlameMessageWindow.confirm(
                'Confirm Discard',
                'This will remove the starting segments and leave only the '
                'flattened segments remaining.<br/>This cannot be undone.',
                self._windows['main']):
            return

        self._selection_process(discard)
        self._message('Done!')
        self._windows['main'].close()

    def _on_cancel_clicked(self) -> None:
        """Handle Cancel button press."""
        self._message('Cancelled!')
        self._windows['main'].close()


def scope_selection_timeline(selection: tuple[object, ...]) -> bool:
    """Return bool for whether selection contains only valid objects.

    PyTransition is included because a shift + left click range selection of
    segments will include the transitions in between.  Otherwise, the artist
    will not be presented with the menu item.

    Args:
        selection: Tuple of selected Flame objects to validate.

    Returns:
        True if all items are PyClip, PySegment or PyTransition objects.
    """
    valid_objects = (
            flame.PyClip,
            flame.PySegment,
            flame.PyTransition)

    return all(isinstance(item, valid_objects) for item in selection)


def get_timeline_custom_ui_actions() -> list[dict[str, Any]]:
    """Add right click menu item to Timeline."""
    menu_name = 'Edit...'
    action = {
        'name': 'Flatten Segments',
        'isVisible': scope_selection_timeline,
        'execute': FlattenSegments,
        'minimumVersion': '2025'
    }
    menu = {'name': menu_name, 'actions': [action]}
    return [menu]
