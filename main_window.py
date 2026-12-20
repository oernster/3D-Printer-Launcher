# main_window.py
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app_spec import BASE_DIR, AppSpec
from bottom_tray import BottomTray
from config import config_path, enabled_specs
from credits import OPEN_SOURCE_CREDITS
from help_guide import HelpGuideDialog
from licence_dialog import LicenceDialog
from links import open_externally
from manage_tools_dialog import ManageToolsDialog
from menus import MenuActions, build_menus
from reading_dialog import ReadingDialog
from runner_widget import AppRunner
from styles import DARK, LIGHT, build_styles
from top_tray import TopTray, TrayActions
from tray_icons import tray_glyph_height
from version import APP_NAME, AUTHOR, COPYRIGHT_YEAR, DONATE_URL, __version__

# What the status bar says when the desktop will not open the donation page,
# and how long it stays.
DONATE_REFUSED = "Could not open a browser for the donation page"
STATUS_MESSAGE_MS = 8000

# About's height, in lines of its text. Fewer than the credits run to, so they
# read themselves rather than the box growing to hold them all at once. Counted
# in lines rather than pixels: a fixed 300px held every line under one font
# and overflowed only under a larger one.
ABOUT_VISIBLE_LINES = 8

# The licence the launcher ships beside itself; the line shown above it.
LICENCE_FILENAME = "LICENSE"
LICENCE_NOTE = (
    f"{APP_NAME} is released under the LGPL-3.0 below. The libraries listed "
    "under About > About keep their own licences."
)

# Default window geometry, in logical pixels.
MIN_WINDOW_WIDTH = 980
MIN_WINDOW_HEIGHT = 700

# Initial splitter split, roughly half and half of MIN_WINDOW_WIDTH.
LEFT_PANEL_INITIAL_WIDTH = 500
RIGHT_PANEL_INITIAL_WIDTH = 480
LEFT_PANEL_MIN_WIDTH = 360


class MainWindow(QMainWindow):
    def __init__(self, specs: list[AppSpec] | None = None):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        # Increase default height further so the cards and log have extra space
        # on modern displays. This is roughly +6cm over the original height.
        self.setMinimumSize(QSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT))

        self.theme = DARK
        self.setStyleSheet(build_styles(self.theme))

        # Log view
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        # Wrap log lines at the widget edge so long messages don't run off
        # the side of the screen.
        self.log_view.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.log_view.setObjectName("LogView")

        # What each menu entry runs; the tray's matching buttons run the same.
        menu_actions = MenuActions(
            open_development_folder=self.open_dev_folder,
            open_configuration_folder=self.open_config_folder,
            manage_printers=self.open_manage_tools,
            toggle_theme=self.toggle_theme,
            view_licence=self.open_license,
            help_guide=self.show_help_guide,
            about=self.show_about,
        )

        # Root layout: the tray across the top, the two panels beneath it.
        central = QWidget()
        central.setObjectName("Root")
        column = QVBoxLayout(central)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        # Measured off a button wearing this window's styles, then detached at
        # once. A child left behind would be drawn in the window's corner;
        # deleteLater would leave it there until the event loop next ran.
        reference = QPushButton(self)
        glyph_height = tray_glyph_height(reference)
        self._glyph_height = glyph_height
        reference.setParent(None)
        self.top_tray = TopTray(
            TrayActions(
                menu=menu_actions,
                start_all=self.start_all,
                stop_all=self.stop_all,
                open_all_logs=self.open_all_logs,
                clear_log=self.log_view.clear,
            ),
            glyph_height,
            self.theme,
            central,
        )
        self.btn_start_all = self.top_tray.btn_start_all
        self.btn_stop_all = self.top_tray.btn_stop_all
        column.addWidget(self.top_tray)
        body = QWidget()
        column.addWidget(body, 1)
        self.bottom_tray = BottomTray(self.open_donation, glyph_height, central)
        column.addWidget(self.bottom_tray)
        root = QHBoxLayout(body)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)

        # -------- Left panel --------
        left = QWidget()
        left.setObjectName("LeftPanel")
        # Prevent the right log panel from visually "crushing" this section
        # when the window is resized or on unusual DPI setups.
        left.setMinimumWidth(LEFT_PANEL_MIN_WIDTH)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 12, 12, 12)
        left_layout.setSpacing(12)

        # Cards container inside scroll
        cards_container = QWidget()
        cards_container.setObjectName("CardsContainer")
        cards_layout = QVBoxLayout(cards_container)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setSpacing(12)

        self.cards_layout: QVBoxLayout = cards_layout
        self.runners: list[AppRunner] = []
        self._build_runners(specs if specs is not None else enabled_specs())

        scroll = QScrollArea()
        scroll.setObjectName("CardsScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(cards_container)

        left_layout.addWidget(scroll, 1)

        # -------- Right panel --------
        right = QWidget()
        right.setObjectName("RightPanel")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 12, 12, 12)
        right_layout.setSpacing(10)

        log_title = QLabel("Live output")
        log_title.setObjectName("PanelTitle")

        right_layout.addWidget(log_title)
        right_layout.addWidget(self.log_view, 1)

        # Assemble via splitter so the user can resize panels and neither
        # can overrun the other.
        splitter = QSplitter(Qt.Horizontal)
        splitter.setObjectName("MainSplitter")
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 3)  # left panel
        splitter.setStretchFactor(1, 2)  # right panel
        splitter.setHandleWidth(4)

        # Give an initial split with the divider pushed a bit further to the
        # right so the left tools column has more space by default.
        splitter.setSizes([LEFT_PANEL_INITIAL_WIDTH, RIGHT_PANEL_INITIAL_WIDTH])

        root.addWidget(splitter)
        self.setCentralWidget(central)

        # The About menu is kept so the entrypoint's update check can add its
        # entry last without this module importing it.
        self.about_menu = build_menus(self, menu_actions)
        self.update_controller = None

        # Apply initial theme once UI is wired up
        self.set_theme(self.theme)
        # Initialise top-level Start all / Stop all button states
        self._refresh_all_buttons()

    def set_theme(self, theme: str) -> None:
        """Switch between light and dark themes and update toggle state."""

        self.theme = theme
        self.setStyleSheet(build_styles(self.theme))

        # The toggle offers whichever appearance is not showing.
        self.top_tray.show_theme(theme)

    def toggle_theme(self) -> None:
        """Switch to whichever theme is not showing."""

        self.set_theme(LIGHT if self.theme == DARK else DARK)

    def append_log(self, app_name: str, text: str) -> None:
        if text.strip() and "\n" not in text.strip("\n"):
            line = f"[{app_name}] {text}"
        else:
            line = f"[{app_name}]\n{text}"
        self.log_view.appendPlainText(line.rstrip("\n"))

    def start_all(self) -> None:
        for r in self.runners:
            r.start()
        self._refresh_all_buttons()

    def stop_all(self) -> None:
        for r in self.runners:
            r.stop()
        self._refresh_all_buttons()

    def open_all_logs(self) -> None:
        for r in self.runners:
            r.open_log()

    def open_dev_folder(self) -> None:
        """Open the root PrintNexus project folder."""

        dev = BASE_DIR
        if dev.exists():
            QDesktopServices.openUrl(dev.as_uri())

    def open_donation(self) -> None:
        """Hand the donation page to whatever the desktop opens links with.

        The launcher opens no connection of its own here: the address goes
        outward and the browser does the asking. A desktop that declines says
        so in the status bar, since silence would leave a button that appears
        to do nothing.
        """

        if not open_externally(DONATE_URL):
            self.statusBar().showMessage(DONATE_REFUSED, STATUS_MESSAGE_MS)

    def open_license(self) -> None:
        """Show the LGPL-3.0 text in a dialog of the launcher's own."""

        LicenceDialog(
            f"{APP_NAME} licence", BASE_DIR / LICENCE_FILENAME, LICENCE_NOTE, self
        ).exec()

    def open_config_folder(self) -> None:
        """Open the per-user folder holding the live configuration."""

        folder = config_path().parent
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(folder.as_uri())

    def show_help_guide(self) -> None:
        """Show what the window's pictures mean, with the tray's own pictures."""

        HelpGuideDialog(self._glyph_height, self).exec()

    def show_about(self) -> None:
        """Show the version, where the configuration is kept and the credits."""

        about = ReadingDialog(
            f"About {APP_NAME}",
            f"Configuration: {config_path()}"
            f"\n\nOpen source credits:\n{OPEN_SOURCE_CREDITS}",
            f"{APP_NAME} {__version__}\nby {AUTHOR}\n© {AUTHOR} {COPYRIGHT_YEAR}",
            0,  # sized in lines just below, not in pixels
            self,
        )
        about.show_lines(ABOUT_VISIBLE_LINES)
        about.exec()

    def open_manage_tools(self) -> None:
        """Open the Manage Tools dialog."""

        dlg = ManageToolsDialog(self, on_saved=self._reload_tools_from_config)
        dlg.exec()

    # ---- Dynamic tools management ----

    def _build_runners(self, specs: list[AppSpec]) -> None:
        """(Re)build the AppRunner cards list from the given specs."""

        # Clear existing widgets from the layout
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)

        self.runners = []
        for spec in specs:
            runner = AppRunner(spec, self.append_log)
            self.runners.append(runner)
            self.cards_layout.addWidget(runner)

        self.cards_layout.addStretch(1)
        self._refresh_all_buttons()

    def _reload_tools_from_config(self) -> None:
        """Reload enabled tools from the live config and refresh the UI.

        This is used as a callback from the ManageToolsDialog so that changes
        take effect immediately without restarting the application.
        """

        self._build_runners(enabled_specs())

    def _refresh_all_buttons(self) -> None:
        """Update Start all / Stop all button enabled state.

        - Start all is enabled if at least one tool is not running.
        - Stop all is enabled if at least one tool is running.
        This gives users clear feedback which bulk action currently makes
        sense and avoids redundant clicks.
        """

        if not hasattr(self, "runners"):
            return

        any_running = any(r.is_running() for r in self.runners)
        any_stopped = any(not r.is_running() for r in self.runners)

        self.btn_start_all.setEnabled(any_stopped)
        self.btn_stop_all.setEnabled(any_running)
