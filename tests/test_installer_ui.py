"""The setup window, driven offscreen against a faked reading of the machine.

What the machine holds is swapped for a fixed Existing, so the tests neither
read nor write the registry of whoever runs them; anything that would place a
shortcut is swapped for a recorder.
"""

from __future__ import annotations

import os
import pathlib

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QCheckBox

from installer import (
    actions,
    appearance,
    existing,
    paths,
    performing,
    screens,
    wording,
)
from installer.app import SetupWindow
from installer.steplog import StepLog
from licence_dialog import LicenceDialog
from reading_dialog import SIDES
from styles import DARK, DARK_GLYPH, LIGHT, LIGHT_GLYPH
from version import read_version


def machine(version: str = "") -> existing.Existing:
    return existing.Existing(
        version=version,
        location=pathlib.Path("C:/nowhere"),
        desktop=False,
        start_menu=True,
    )


@pytest.fixture
def make_window(qt_app, monkeypatch, tmp_path):
    made = []

    def build(version: str = "", uninstalling: bool = False) -> SetupWindow:
        monkeypatch.setattr(existing, "look", lambda: machine(version))
        window = SetupWindow(uninstalling=uninstalling, log=StepLog(tmp_path))
        made.append(window)
        return window

    yield build
    for window in made:
        window.close()
        window.deleteLater()


def labels(window: SetupWindow) -> list[str]:
    return [button.text() for button in window._footer.buttons()]


def older(version: str) -> str:
    return "0.0.1" if version != "0.0.1" else "0.0.0"


class TestRoutes:
    def test_a_first_install_offers_cancel_and_install(self, make_window):
        window = make_window()
        assert labels(window) == ["Cancel", "Install"]
        assert window._body.currentIndex() == screens.SCREEN_ROUTE
        assert window._desktop.isChecked()
        assert window._start_menu.isChecked()

    def test_an_update_marks_uninstall_as_dangerous(self, make_window):
        window = make_window(older(read_version()))
        assert labels(window) == ["Uninstall", "Not now", "Update"]
        assert window._footer.buttons()[0].objectName() == "Danger"
        assert window._footer.buttons()[-1].objectName() == "Primary"

    def test_the_boxes_open_on_what_is_already_there(self, make_window):
        window = make_window(older(read_version()))
        assert not window._desktop.isChecked()
        assert window._start_menu.isChecked()

    def test_a_matching_version_offers_repair_and_reinstall(self, make_window):
        window = make_window(read_version())
        assert labels(window) == ["Uninstall", "Close", "Reinstall", "Repair"]

    def test_on_manage_a_box_applies_at_once(self, make_window, monkeypatch):
        calls = []
        monkeypatch.setattr(actions, "set_shortcuts", lambda *a: calls.append(a))
        window = make_window(read_version())
        window._desktop.setChecked(True)
        assert calls
        assert calls[-1][1] is True


class TestUninstall:
    def test_the_flag_opens_on_removal(self, make_window):
        window = make_window(read_version(), uninstalling=True)
        assert window._body.currentIndex() == screens.SCREEN_UNINSTALL
        assert labels(window) == ["Cancel", "Uninstall"]
        assert window._footer.buttons()[-1].objectName() == "Danger"

    def test_cancelling_removal_returns_to_the_route(self, make_window):
        window = make_window(read_version(), uninstalling=True)
        window._footer.buttons()[0].click()
        assert window._body.currentIndex() == screens.SCREEN_ROUTE

    def test_removal_is_reachable_from_the_route(self, make_window):
        window = make_window(older(read_version()))
        window._footer.buttons()[0].click()
        assert window._body.currentIndex() == screens.SCREEN_UNINSTALL

    def test_settings_are_kept_unless_asked(self, make_window):
        assert not make_window(uninstalling=True)._forget.isChecked()


class TestWork:
    def test_the_progress_screen_offers_nothing(self, make_window):
        window = make_window()
        window._working("Working")
        assert window._body.currentIndex() == screens.SCREEN_PROGRESS
        assert labels(window) == []

    def test_a_missing_payload_ends_in_a_verdict_naming_the_log(
        self, make_window, monkeypatch
    ):
        monkeypatch.setattr(paths, "payload_zip", lambda: None)
        window = make_window()
        window._write_files()
        assert window._body.currentIndex() == screens.SCREEN_VERDICT
        assert window._verdict_mark.text() == performing.ALERT
        assert str(window.log.path) in window._verdict_lead.text()
        assert labels(window) == ["Close"]

    def test_no_option_is_ever_disabled(self, make_window):
        window = make_window(read_version())
        for box in window.findChildren(QCheckBox):
            assert box.isEnabled()


class TestAppearance:
    def test_the_toggle_wears_the_artwork_of_the_mode_it_moves_to(self, make_window):
        assert appearance.toggle_asset(DARK) == paths.LIGHT_MODE_ASSET
        assert appearance.toggle_asset(LIGHT) == paths.DARK_MODE_ASSET
        window = make_window()
        sun = window._theme_button.icon().cacheKey()
        assert not window._theme_button.icon().isNull()
        assert window._theme_button.text() == ""
        window._theme_button.click()
        assert window._theme_button.icon().cacheKey() != sun

    def test_the_toggle_falls_back_to_its_glyph_without_the_artwork(
        self, make_window, monkeypatch
    ):
        window = make_window()
        monkeypatch.setattr(paths, "bundled", lambda relative: None)
        window._theme_button.click()  # now light, so it offers the dark
        assert window._theme_button.icon().isNull()
        assert window._theme_button.text() == DARK_GLYPH
        window._theme_button.click()
        assert window._theme_button.text() == LIGHT_GLYPH

    def test_the_licence_button_wears_the_licence_picture(self, make_window):
        window = make_window()
        button = window._licence
        assert paths.bundled(paths.LICENCE_IMAGE_ASSET) is not None
        assert not button.icon().isNull()
        assert button.text() == ""
        assert button.toolTip() == wording.LICENCE_BUTTON

    def test_the_licence_button_names_itself_without_the_picture(
        self, make_window, monkeypatch
    ):
        monkeypatch.setattr(paths, "bundled", lambda relative: None)
        button = make_window()._licence
        assert button.icon().isNull()
        assert button.text() == wording.LICENCE_BUTTON

    def test_the_licence_dialog_is_as_wide_as_its_longest_line(
        self, make_window, qt_app
    ):
        window = make_window()
        dialog = LicenceDialog(
            wording.LICENCE_TITLE,
            paths.bundled(paths.LICENCE_ASSET),
            wording.LICENCE_NOTE,
            window,
        )
        dialog.show()  # only a shown dialog lays its children out
        qt_app.processEvents()
        dialog.close()
        lines = dialog.body.toPlainText().splitlines()
        metrics = QFontMetrics(dialog.body.font())
        longest = max(metrics.horizontalAdvance(line) for line in lines)
        room = dialog.body.viewport().width() - SIDES * round(
            dialog.body.document().documentMargin()
        )
        assert longest <= room < longest + metrics.averageCharWidth()

    def test_it_starts_neutral(self, make_window):
        window = make_window()
        window.show()
        assert window.focusWidget() is window._start
