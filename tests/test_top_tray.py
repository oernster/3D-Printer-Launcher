"""The tray across the top of the window and the theme artwork it wears.

Offscreen, like the other Qt tests: they assert on what the tray holds and in
what order, never on how it looks.
"""

from __future__ import annotations

import os

import pytest

# Must be set before QApplication is created, so no display is needed.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6.QtWidgets")


class TestThemeArtwork:
    """The light and dark buttons wear the sun and moon, which the build ships."""

    def test_both_images_sit_where_the_launcher_looks(self):
        from styles import DARK, LIGHT, theme_image

        for mode in (LIGHT, DARK):
            assert theme_image(mode).is_file(), mode

    def test_the_build_carries_the_folder_they_sit_in(self):
        from buildexe import build_command
        from styles import ASSETS_DIR_NAME

        wanted = f"--include-data-dir={ASSETS_DIR_NAME}={ASSETS_DIR_NAME}"
        assert wanted in build_command()


# The tray, left to right, by each button's hover text; None marks a rule.
TRAY_ORDER = (
    "Open Development Folder",
    "Open Configuration Folder",
    None,
    "Manage Printers / Tools",
    "Start all",
    "Stop all",
    None,
    "Open all logs",
    "Clear log",
    "View licence",
    "Switch to light mode",
    "How it works",
    "About",
)


def _tray_reading(window):
    """The tray as drawn: each button's hover text, None for each rule."""
    from tray_icons import TRAY_SEPARATOR

    return tuple(
        None if item.objectName() == TRAY_SEPARATOR else item.toolTip()
        for item in window.top_tray.items()
    )


class TestTopTray:
    """The band of pictures that replaced the text buttons above the cards."""

    def test_the_tray_reads_in_the_agreed_order(self, qt_app, populated_config):
        from main_window import MainWindow

        assert _tray_reading(MainWindow()) == TRAY_ORDER

    def test_every_picture_the_tray_names_is_shipped(self):
        import top_tray
        from styles import THEME_IMAGES, asset_path

        names = [
            value
            for key, value in vars(top_tray).items()
            if key.endswith("_ICON") and isinstance(value, str)
        ]
        names += list(THEME_IMAGES.values())
        assert len(names) == 12
        for name in names:
            assert asset_path(name).is_file(), name

    def test_every_button_wears_its_picture_at_one_height(
        self, qt_app, populated_config
    ):
        from main_window import MainWindow
        from tray_icons import TRAY_SEPARATOR

        buttons = [
            item
            for item in MainWindow().top_tray.items()
            if item.objectName() != TRAY_SEPARATOR
        ]
        for button in buttons:
            assert not button.icon().isNull(), button.toolTip()
            assert button.text() == ""
        assert len({button.height() for button in buttons}) == 1

    def test_the_toggle_starts_dark_and_offers_the_other_mode(
        self, qt_app, populated_config
    ):
        from main_window import MainWindow
        from styles import DARK, LIGHT

        window = MainWindow()
        toggle = window.top_tray.btn_theme
        assert window.theme == DARK
        assert toggle.toolTip() == "Switch to light mode"
        sun = toggle.icon().cacheKey()
        toggle.click()
        assert window.theme == LIGHT
        assert toggle.toolTip() == "Switch to dark mode"
        assert toggle.icon().cacheKey() != sun

    def test_a_missing_picture_leaves_the_button_named(self, qt_app):
        from tray_icons import tray_button

        button = tray_button("no-such-picture.png", "Words instead", 40)
        assert button.icon().isNull()
        assert button.text() == "Words instead"

    def test_licence_toggle_and_about_sit_at_the_far_right(
        self, qt_app, populated_config
    ):
        """Read off where things are drawn, not off the order of the list."""

        from main_window import MainWindow
        from top_tray import TRAY_EDGE_PX, TRAY_SPACING_PX

        window = MainWindow()
        window.show()
        qt_app.processEvents()
        tray = window.top_tray
        about = tray.btn_about.geometry()
        assert tray.width() - about.right() <= TRAY_EDGE_PX + 1, "About ends the row"
        gap = tray.btn_licence.geometry().left() - tray.btn_clear_log.geometry().right()
        assert gap > TRAY_SPACING_PX * 10, "a clear stretch before the right group"

    def test_measuring_the_tray_leaves_no_button_behind(self, qt_app, populated_config):
        """The button the tray is measured against once sat in the corner."""

        from PySide6.QtWidgets import QPushButton

        from main_window import MainWindow

        window = MainWindow()
        window.show()
        qt_app.processEvents()
        blank = [
            button
            for button in window.findChildren(QPushButton)
            if button.isVisible() and not button.text() and not button.toolTip()
        ]
        assert blank == []
