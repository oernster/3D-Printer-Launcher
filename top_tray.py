"""The tray of picture buttons across the top of the window, below the menus.

Laid out the ClearBudget way: one band, every picture cropped to its artwork
and painted at one height, groups divided by themed vertical rules. Left to
right: the two folders; Manage, Start all and Stop all; the logs; then, pushed
to the far right, the licence, the theme toggle, How it works and About.

The seven entries the menus also offer take their wording and their action from
the menus' own constants and `MenuActions`, so a menu entry and its tray button
cannot say or do different things.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

import menus
from styles import DARK, LICENCE_IMAGE, LIGHT, THEME_IMAGES
from tray_icons import TRAY_BUTTON, apply_image_face, tray_button, tray_separator

OPEN_DEVELOPMENT_FOLDER_ICON = "open-development-folder.png"
OPEN_CONFIGURATION_FOLDER_ICON = "open-configuration-folder.png"
MANAGE_ICON = "manage.png"
START_ALL_ICON = "start-all.png"
STOP_ALL_ICON = "stop-all.png"
OPEN_ALL_LOGS_ICON = "open-all-logs.png"
CLEAR_LOG_ICON = "clear-log.png"
LICENCE_ICON = LICENCE_IMAGE
HELP_GUIDE_ICON = "help-guide.png"
ABOUT_ICON = "help-about.png"

START_ALL = "Start all"
STOP_ALL = "Stop all"
OPEN_ALL_LOGS = "Open all logs"
CLEAR_LOG = "Clear log"

# The toggle shows the appearance it would switch TO, as ClearBudget's and the
# setup program's do: the sun while dark, the moon while light.
_OTHER = {DARK: LIGHT, LIGHT: DARK}
TOGGLE_TOOLTIPS = {DARK: "Switch to light mode", LIGHT: "Switch to dark mode"}

# Spacing inside the band, in logical pixels.
TRAY_EDGE_PX = 12
TRAY_VERTICAL_PX = 6
TRAY_SPACING_PX = 6


@dataclass(frozen=True, slots=True)
class TrayActions:
    """What each tray button runs: the menus' actions plus the tray's own four."""

    menu: menus.MenuActions
    start_all: Callable[[], None]
    stop_all: Callable[[], None]
    open_all_logs: Callable[[], None]
    clear_log: Callable[[], None]


class TopTray(QWidget):
    """The band of picture buttons, built once for the window."""

    def __init__(
        self, actions: TrayActions, glyph_height: int, theme: str, parent=None
    ) -> None:
        super().__init__(parent)
        self.setObjectName("TopTray")
        # A plain QWidget paints a stylesheet background only when told to.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # A container is never a focus stop, so it is said rather than assumed.
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._glyph_height = glyph_height
        menu = actions.menu

        def button(icon: str, tooltip: str, slot: Callable[[], None]):
            made = tray_button(icon, tooltip, glyph_height)
            made.clicked.connect(slot)
            return made

        self.btn_open_development_folder = button(
            OPEN_DEVELOPMENT_FOLDER_ICON,
            menus.OPEN_DEVELOPMENT_FOLDER,
            menu.open_development_folder,
        )
        self.btn_open_configuration_folder = button(
            OPEN_CONFIGURATION_FOLDER_ICON,
            menus.OPEN_CONFIGURATION_FOLDER,
            menu.open_configuration_folder,
        )
        self.btn_manage = button(
            MANAGE_ICON, menus.MANAGE_PRINTERS, menu.manage_printers
        )
        self.btn_start_all = button(START_ALL_ICON, START_ALL, actions.start_all)
        self.btn_stop_all = button(STOP_ALL_ICON, STOP_ALL, actions.stop_all)
        self.btn_open_all_logs = button(
            OPEN_ALL_LOGS_ICON, OPEN_ALL_LOGS, actions.open_all_logs
        )
        self.btn_clear_log = button(CLEAR_LOG_ICON, CLEAR_LOG, actions.clear_log)
        self.btn_licence = button(LICENCE_ICON, menus.VIEW_LICENCE, menu.view_licence)
        self.btn_theme = QPushButton()
        self.btn_theme.setObjectName(TRAY_BUTTON)
        self.btn_theme.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_theme.clicked.connect(menu.toggle_theme)
        self.show_theme(theme)
        self.btn_help_guide = button(HELP_GUIDE_ICON, menus.HELP_GUIDE, menu.help_guide)
        self.btn_about = button(ABOUT_ICON, menus.ABOUT, menu.about)

        # The work sits at the left; what is about the launcher itself (its
        # licence, its look, its guide, About) is pushed to the far right by
        # the stretch between the two. The gap sets it apart, so it needs no
        # rule.
        left: tuple[QWidget, ...] = (
            self.btn_open_development_folder,
            self.btn_open_configuration_folder,
            tray_separator(glyph_height),
            self.btn_manage,
            self.btn_start_all,
            self.btn_stop_all,
            tray_separator(glyph_height),
            self.btn_open_all_logs,
            self.btn_clear_log,
        )
        right: tuple[QWidget, ...] = (
            self.btn_licence,
            self.btn_theme,
            self.btn_help_guide,
            self.btn_about,
        )
        self._items = left + right
        row = QHBoxLayout(self)
        row.setContentsMargins(
            TRAY_EDGE_PX, TRAY_VERTICAL_PX, TRAY_EDGE_PX, TRAY_VERTICAL_PX
        )
        row.setSpacing(TRAY_SPACING_PX)
        for item in left:
            row.addWidget(item)
        row.addStretch(1)
        for item in right:
            row.addWidget(item)

    def items(self) -> tuple[QWidget, ...]:
        """The tray's buttons and rules, left to right as they are drawn."""
        return self._items

    def show_theme(self, theme: str) -> None:
        """Re-face the toggle for `theme`: it offers the other appearance."""
        apply_image_face(
            self.btn_theme,
            THEME_IMAGES[_OTHER[theme]],
            TOGGLE_TOOLTIPS[theme],
            self._glyph_height,
        )
