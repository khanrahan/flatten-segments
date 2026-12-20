"""Main Window Module.

This module provides the WindowMain widget class for the main application
interface.
"""

from PySide6 import QtCore, QtWidgets

from flatten_segments_pyflame_button import PyFlameButton
from flatten_segments_pyflame_label import PyFlameLabel
from flatten_segments_pyflame_push_button_menu import PyFlamePushButtonMenu
from flatten_segments_pyflame_window_mixin import WindowMixin


class WindowMain(WindowMixin, QtWidgets.QWidget):
    """Main application window for Flatten Segments.

    This class provides the primary interface for the application, including:
    - Starting segments menu button
    - OK/Cancel action buttons

    The window uses Qt signals to communicate user interactions to the
    controller class (FlattenSegments), following a view-controller pattern.

    Attributes:
        signal_ok: Emitted when OK button is clicked.
        signal_cancel: Emitted when Cancel button is clicked.
    """
    signal_ok = QtCore.Signal()
    signal_cancel = QtCore.Signal()

    def __init__(
            self,
            title_version: str,
            parent_widget: QtWidgets.QWidget | None = None
    ) -> None:
        """Initialize the main window instance.

        Args:
            title_version: Window title string to display.
            parent_widget: Optional parent Qt widget.

        Notes:
            PySide can behave unexpectedly when a parent widget is not
            provided. For example, the WindowMain could get lost behind the
            Flame app window.
        """
        super().__init__(parent=parent_widget)
        self.title_version = title_version
        self._labels = {}
        self._buttons = {}
        self._layouts = {}
        self._init_window()

    def _init_labels(self) -> None:
        """Initialize all label widgets used in the window."""
        self._labels['sources'] = PyFlameLabel('Starting Segments', 'normal')

    def _init_buttons(self) -> None:
        """Initialize all button widgets used in the window."""
        self._buttons['sources'] = PyFlamePushButtonMenu('', [])
        self._buttons['ok'] = PyFlameButton(
            'Ok', button_color='blue', button_width=110)
        self._buttons['ok'].clicked.connect(self._on_ok_clicked)
        self._buttons['cancel'] = PyFlameButton('Cancel', button_width=110)
        self._buttons['cancel'].clicked.connect(self._on_cancel_clicked)

    def _on_ok_clicked(self) -> None:
        """Emit signal_ok; ignore the checked state clicked emits."""
        self.signal_ok.emit()

    def _on_cancel_clicked(self) -> None:
        """Emit signal_cancel; ignore the checked state clicked emits."""
        self.signal_cancel.emit()

    def _init_layouts(self) -> None:
        """Initialize and configure all layout managers for the window."""
        self._layouts['grid'] = QtWidgets.QGridLayout()
        self._layouts['grid'].setVerticalSpacing(10)
        self._layouts['grid'].setHorizontalSpacing(10)
        self._layouts['grid'].addWidget(self._labels['sources'], 0, 0)
        self._layouts['grid'].addWidget(self._buttons['sources'], 0, 1)

        self._layouts['hbox'] = QtWidgets.QHBoxLayout()
        self._layouts['hbox'].addStretch(1)
        self._layouts['hbox'].addWidget(self._buttons['cancel'])
        self._layouts['hbox'].addWidget(self._buttons['ok'])

        self._layouts['vbox'] = QtWidgets.QVBoxLayout()
        self._layouts['vbox'].setContentsMargins(20, 20, 20, 20)
        self._layouts['vbox'].addLayout(self._layouts['grid'])
        self._layouts['vbox'].addSpacing(20)
        self._layouts['vbox'].addLayout(self._layouts['hbox'])

    def _init_window(self) -> None:
        """Build and configure the complete window interface.

        Sets window properties (size, style, title, flags), initializes all
        widgets (labels, buttons), arranges them in layouts, sets the main
        layout, and centers the window on screen.
        """
        self.setMinimumSize(200, 130)
        self.setStyleSheet('background-color: #272727')
        self.setWindowTitle(self.title_version)

        # Mac needs this to close the window
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)

        # Keeps on top of Flame but not other windows
        self.setWindowFlags(QtCore.Qt.Tool)

        # Widgets
        self._init_labels()
        self._init_buttons()

        # Layouts
        self._init_layouts()
        self.setLayout(self._layouts['vbox'])

        # Center window
        self._center_window()

    @property
    def sources(self) -> list[str]:
        """The options offered by the starting segments menu. Can be set.

        Returns:
            The option strings in the starting segments menu.
        """
        return self._buttons['sources'].menu_options

    @sources.setter
    def sources(self, options: list[str]) -> None:
        self._buttons['sources'].populate_menu(options)

    @property
    def source_selected(self) -> str:
        """The selected starting segments option. Can be set.

        Returns:
            The text of the starting segments menu button.
        """
        return self._buttons['sources'].text()

    @source_selected.setter
    def source_selected(self, option: str) -> None:
        self._buttons['sources'].setText(option)
