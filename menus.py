"""The launcher's menu bar: File, Settings and About, in that order.

The window says what each entry does; this module owns which menu holds it,
the order and the wording, so the menu bar has one home. The About menu is
returned so the entrypoint's update check can add its own entry last without
this module importing the update check.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QMenu

FILE_MENU = "File"
SETTINGS_MENU = "Settings"
ABOUT_MENU = "About"

OPEN_DEVELOPMENT_FOLDER = "Open Development Folder"
OPEN_CONFIGURATION_FOLDER = "Open Configuration Folder"
MANAGE_PRINTERS = "Manage Printers / Tools"
TOGGLE_THEME = "Light/Dark mode"
VIEW_LICENCE = "View licence"
HELP_GUIDE = "How it works"
ABOUT = "About"


@dataclass(frozen=True, slots=True)
class MenuActions:
    """What each menu entry runs, supplied by the window."""

    open_development_folder: Callable[[], None]
    open_configuration_folder: Callable[[], None]
    manage_printers: Callable[[], None]
    toggle_theme: Callable[[], None]
    view_licence: Callable[[], None]
    help_guide: Callable[[], None]
    about: Callable[[], None]


def _add(menu: QMenu, window: QMainWindow, text: str, slot: Callable[[], None]):
    action = QAction(text, window)
    action.triggered.connect(slot)
    menu.addAction(action)
    return action


def build_menus(window: QMainWindow, actions: MenuActions) -> QMenu:
    """Fill the window's menu bar; answer the About menu."""

    bar = window.menuBar()

    file_menu = bar.addMenu(FILE_MENU)
    _add(file_menu, window, OPEN_DEVELOPMENT_FOLDER, actions.open_development_folder)
    _add(
        file_menu, window, OPEN_CONFIGURATION_FOLDER, actions.open_configuration_folder
    )

    settings_menu = bar.addMenu(SETTINGS_MENU)
    _add(settings_menu, window, MANAGE_PRINTERS, actions.manage_printers)
    _add(settings_menu, window, TOGGLE_THEME, actions.toggle_theme)

    about_menu = bar.addMenu(ABOUT_MENU)
    _add(about_menu, window, VIEW_LICENCE, actions.view_licence)
    _add(about_menu, window, HELP_GUIDE, actions.help_guide)
    _add(about_menu, window, ABOUT, actions.about)
    return about_menu
