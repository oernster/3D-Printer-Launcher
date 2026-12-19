"""Offscreen smoke tests for the Qt layer.

These do not assert on appearance, which would be fragile. They assert that
the widgets can be constructed and driven at all, which is the failure the
project has actually suffered: a rename that left a name undefined and a
dialog still written against an older configuration shape. Both raise on
construction and both are invisible to a linter run alone.

A modal dialog is exercised by opening it for real and closing it from a
zero-delay timer, which runs once its event loop has started.
"""

from __future__ import annotations

import os

import pytest

# Must be set before QApplication is created, so no display is needed.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from app_spec import KIND_NORMAL, KIND_ONESHOT, AppSpec
from config import ToolEntry, default_tools, save_tools_config


@pytest.fixture
def populated_config(config_dir):
    save_tools_config(default_tools())
    return config_dir


class TestAppRunnerCard:
    """The card that broke: a constant was referenced but never defined."""

    def _spec(self, tmp_path, kind):
        return AppSpec(
            name="Test printer", project_dir=tmp_path, script="app.py", kind=kind
        )

    def test_a_normal_card_builds(self, qt_app, tmp_path):
        from runner_widget import AppRunner

        card = AppRunner(self._spec(tmp_path, KIND_NORMAL), lambda name, text: None)
        assert card.btn_start.text() == "Start"
        assert not card.is_running()

    def test_a_oneshot_card_shows_a_single_run_action(self, qt_app, tmp_path):
        from runner_widget import AppRunner

        card = AppRunner(self._spec(tmp_path, KIND_ONESHOT), lambda name, text: None)
        assert card.btn_start.text() == "Run"
        assert card.btn_stop.isHidden()

    def test_validation_reports_a_missing_script(self, qt_app, tmp_path):
        from runner_widget import AppRunner

        card = AppRunner(self._spec(tmp_path, KIND_NORMAL), lambda name, text: None)
        ok, message = card.validate()
        assert not ok
        assert message


class TestMainWindow:
    def test_the_window_builds_and_titles_itself_with_the_version(
        self, qt_app, populated_config
    ):
        from main_window import MainWindow
        from version import __version__

        window = MainWindow()
        assert __version__ in window.windowTitle()

    def test_a_card_is_built_for_every_enabled_tool(self, qt_app, populated_config):
        from main_window import MainWindow

        window = MainWindow()
        assert len(window.runners) == len(default_tools())

    def test_stop_all_is_disabled_when_nothing_runs(self, qt_app, populated_config):
        from main_window import MainWindow

        window = MainWindow()
        assert not window.btn_stop_all.isEnabled()
        assert window.btn_start_all.isEnabled()


def _menu_layout(window):
    """Each top-level menu's title with the text of its entries, in order."""
    return [
        (menu_action.text(), [a.text() for a in menu_action.menu().actions()])
        for menu_action in window.menuBar().actions()
    ]


class TestMenus:
    """File, Settings, About: each holding exactly its own entries."""

    def test_the_menu_bar_reads_file_settings_about(self, qt_app, populated_config):
        import menus
        from main_window import MainWindow

        assert _menu_layout(MainWindow()) == [
            (
                menus.FILE_MENU,
                [menus.OPEN_DEVELOPMENT_FOLDER, menus.OPEN_CONFIGURATION_FOLDER],
            ),
            (menus.SETTINGS_MENU, [menus.MANAGE_PRINTERS, menus.TOGGLE_THEME]),
            (menus.ABOUT_MENU, [menus.VIEW_LICENCE, menus.ABOUT]),
        ]

    def test_the_theme_entry_flips_the_theme_each_time(self, qt_app, populated_config):
        from main_window import MainWindow
        from styles import DARK, LIGHT

        window = MainWindow()
        window.set_theme(DARK)
        window.toggle_theme()
        assert window.theme == LIGHT
        window.toggle_theme()
        assert window.theme == DARK

    def test_check_for_updates_comes_last_in_about(self, qt_app, populated_config):
        import menus
        from main_window import MainWindow
        from update_check import UpdateService, platform_key_for
        from update_check_ui import MENU_ITEM_TEXT, install_update_check

        class SilentSource:
            def latest_release(self):
                return None

        window = MainWindow()
        install_update_check(
            window, UpdateService(SilentSource(), "0.0.0", platform_key_for("win32"))
        )
        about = dict(_menu_layout(window))[menus.ABOUT_MENU]
        assert about == [menus.VIEW_LICENCE, menus.ABOUT, MENU_ITEM_TEXT]
        window.update_controller._recheck_timer.stop()


def _read_modal(open_it, read):
    """Run open_it, apply read to the modal dialog it shows, then close it.

    The reading happens while the dialog is open, since QMessageBox.about
    deletes its box as it closes.
    """
    from PySide6.QtCore import QTimer

    seen = []

    def close_it():
        dialog = QtWidgets.QApplication.activeModalWidget()
        seen.append(read(dialog))
        dialog.reject()

    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(close_it)
    timer.start(0)
    try:
        open_it()
    finally:
        timer.stop()  # no dialog opened: never let it fire into a later test
    assert seen, "no modal dialog was shown"
    return seen[0]


class TestAboutMenuDialogs:
    """View licence and About both answer inside the launcher's own window."""

    def test_view_licence_shows_the_licence_in_a_dialog(self, qt_app, populated_config):
        from app_spec import BASE_DIR
        from licence_dialog import LicenceDialog
        from main_window import LICENCE_FILENAME, MainWindow

        kind, text = _read_modal(
            MainWindow().open_license,
            lambda dialog: (type(dialog), dialog.body.toPlainText()),
        )
        assert kind is LicenceDialog
        assert text == (BASE_DIR / LICENCE_FILENAME).read_text(encoding="utf-8")

    def test_about_names_the_author_and_the_copyright(self, qt_app, populated_config):
        from main_window import MainWindow
        from version import AUTHOR, COPYRIGHT_YEAR

        text = _read_modal(MainWindow().show_about, lambda dialog: dialog.text())
        assert f"by {AUTHOR}\n© {AUTHOR} {COPYRIGHT_YEAR}" in text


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

    def test_the_buttons_wear_the_artwork_rather_than_a_glyph(
        self, qt_app, populated_config
    ):
        from main_window import MainWindow

        window = MainWindow()
        for button in (window.btn_light, window.btn_dark):
            assert not button.icon().isNull()
            assert button.text() == ""
        assert window.btn_light.icon().cacheKey() != window.btn_dark.icon().cacheKey()

    def test_a_missing_image_falls_back_to_the_glyph(
        self, qt_app, monkeypatch, tmp_path
    ):
        import main_window
        from styles import DARK, LIGHT, THEME_GLYPHS

        monkeypatch.setattr(main_window, "theme_image", lambda mode: tmp_path / mode)
        for mode in (LIGHT, DARK):
            button = main_window.theme_button(mode)
            assert button.icon().isNull()
            assert button.text() == THEME_GLYPHS[mode]


class TestToolForm:
    """The form that broke: it was still written against the old field names."""

    def test_an_entry_round_trips_through_the_form(self, qt_app):
        from tool_form import ToolForm

        original = ToolEntry(
            id="voron",
            label="Voron Trident",
            project_dir="VoronTemps",
            script="app.py",
            moonraker_host="printer.local",
            moonraker_api_port=7130,
            dashboard_port=5001,
        )

        form = ToolForm()
        form.load(original)
        updated, message = form.to_entry(original)

        assert message == ""
        assert updated == original

    def test_the_host_field_shows_the_host_not_the_whole_url(self, qt_app):
        from tool_form import ToolForm

        entry = ToolEntry(
            id="v",
            label="V",
            project_dir="d",
            script="s.py",
            moonraker_host="printer.local",
        )
        form = ToolForm()
        form.load(entry)
        assert form.edit_moonraker_host.text() == "printer.local"

    def test_a_missing_label_is_reported_rather_than_saved(self, qt_app):
        from tool_form import ToolForm

        entry = ToolEntry(id="v", label="V", project_dir="d", script="s.py")
        form = ToolForm()
        form.load(entry)
        form.edit_label.setText("   ")

        updated, message = form.to_entry(entry)
        assert updated is None
        assert message

    def test_a_blank_host_clears_the_url(self, qt_app):
        from tool_form import ToolForm

        entry = ToolEntry(
            id="v",
            label="V",
            project_dir="d",
            script="s.py",
            moonraker_host="printer.local",
        )
        form = ToolForm()
        form.load(entry)
        form.edit_moonraker_host.setText("")

        updated, _ = form.to_entry(entry)
        assert updated.moonraker_host is None
        assert updated.moonraker_url is None

    def test_a_nonsense_dashboard_port_becomes_none(self, qt_app):
        from tool_form import ToolForm

        entry = ToolEntry(id="v", label="V", project_dir="d", script="s.py")
        form = ToolForm()
        form.load(entry)
        form.edit_dashboard_port.setText("soon")

        updated, _ = form.to_entry(entry)
        assert updated.dashboard_port is None


class TestManageToolsDialog:
    def test_the_dialog_builds_and_lists_every_tool(self, qt_app, populated_config):
        from manage_tools_dialog import ManageToolsDialog

        dialog = ManageToolsDialog()
        assert dialog.list.count() == len(default_tools())

    def test_selecting_a_row_loads_it_into_the_form(self, qt_app, populated_config):
        from manage_tools_dialog import ManageToolsDialog

        dialog = ManageToolsDialog()
        dialog.list.setCurrentRow(0)
        assert dialog.form.edit_label.text() == default_tools()[0].label

    def test_add_appends_a_row(self, qt_app, populated_config):
        from manage_tools_dialog import ManageToolsDialog

        dialog = ManageToolsDialog()
        before = dialog.list.count()
        dialog._on_add()
        assert dialog.list.count() == before + 1
