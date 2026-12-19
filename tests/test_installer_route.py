"""The setup program's Qt-free decisions: the route, the wording, the theme.

Pure functions, so every install state is asserted here rather than read off a
screenshot of the window.
"""

from __future__ import annotations

import pathlib
import re

import pytest

from installer import paths, theme, wording
from installer.route import Route, route_for, version_key
from installer.steplog import LOG_NAME, StepLog
from styles import DARK, LIGHT, THEMES
from version import APP_NAME, EXE_NAME

HEX_COLOUR = re.compile(r"#[0-9A-Fa-f]{6}\b")


class TestRoute:
    @pytest.mark.parametrize(
        ("installed", "arriving", "expected"),
        [
            ("", "2.2.2", Route.INSTALL),
            ("2.2.1", "2.2.2", Route.UPDATE),
            ("2.10.0", "2.9.0", Route.DOWNGRADE),
            ("2.2.2", "2.2.2", Route.MANAGE),
        ],
    )
    def test_the_route_follows_what_is_recorded(self, installed, arriving, expected):
        assert route_for(installed, arriving, uninstalling=False) is expected

    def test_being_asked_to_uninstall_settles_it(self):
        assert route_for("", "1.0.0", uninstalling=True) is Route.UNINSTALL

    def test_versions_compare_as_numbers_not_text(self):
        assert version_key("2.10.0") > version_key("2.9.0")

    def test_a_trailing_label_is_ignored(self):
        assert version_key("0.0.0-dev") == (0, 0, 0)


class TestWording:
    def test_every_route_has_a_go_ahead_and_a_lead(self):
        for route in Route:
            assert wording.primary_label(route)
            assert wording.lead(route)

    @pytest.mark.parametrize("route", [Route.UPDATE, Route.DOWNGRADE])
    def test_a_change_between_two_versions_names_neither_in_the_heading(self, route):
        heading = wording.heading(route, "1.0.0", "2.0.0")
        assert "1.0.0" not in heading
        assert "2.0.0" not in heading

    def test_an_install_names_the_version_it_carries(self):
        assert "2.2.2" in wording.heading(Route.INSTALL, "", "2.2.2")

    def test_manage_names_the_installed_version(self):
        assert "2.2.2" in wording.heading(Route.MANAGE, "2.2.2", "2.2.2")

    def test_an_update_says_what_it_keeps(self):
        assert wording.KEPT_NOTE in wording.lead(Route.UPDATE)
        assert wording.KEPT_NOTE in wording.lead(Route.DOWNGRADE)

    def test_every_written_route_has_a_working_title(self):
        for route in (Route.INSTALL, Route.UPDATE, Route.DOWNGRADE, Route.MANAGE):
            assert wording.working_title(route, "2.2.2")

    def test_the_failure_lead_names_the_log(self):
        text = wording.FAILED_LEAD.format(error="boom", log="C:/x.log")
        assert "boom" in text
        assert "C:/x.log" in text


class TestTheme:
    @pytest.mark.parametrize("mode", [DARK, LIGHT])
    def test_every_colour_comes_from_the_launcher_palette(self, mode):
        palette = set(THEMES[mode].values())
        colours = theme.colours_for(mode)
        derived = {colours.danger_soft, colours.selection}
        for name in colours.__slots__:
            value = getattr(colours, name)
            assert value in palette or value in derived, name

    @pytest.mark.parametrize("mode", [DARK, LIGHT])
    def test_the_stylesheet_writes_no_colour_of_its_own(self, mode):
        palette = {value.upper() for value in THEMES[mode].values()}
        written = {
            found.upper()
            for found in HEX_COLOUR.findall(theme.installer_stylesheet(mode))
        }
        # The one solid colour derived rather than read: the window's glow.
        colours = theme.colours_for(mode)
        glow = theme.blended(colours.accent, colours.window, theme.GLOW_ALPHA)
        assert written <= palette | {glow.upper()}

    def test_the_glow_is_a_faint_mix_of_the_accent_into_the_window(self):
        assert theme.blended("#FF0000", "#000000", 0.5) == "#800000"
        assert theme.blended("#7C5CFF", "#0B0E14", 0) == "#0B0E14"

    def test_the_ring_is_green_and_never_the_accent(self):
        for mode in (DARK, LIGHT):
            colours = theme.colours_for(mode)
            assert colours.ring == THEMES[mode]["ok"]
            assert colours.ring != colours.accent

    def test_the_toggle_alternates(self):
        assert theme.next_mode(DARK) == LIGHT
        assert theme.next_mode(LIGHT) == DARK

    def test_tinted_is_a_transparency_of_the_same_colour(self):
        assert theme.tinted("#FF5D5D", 0.5) == "rgba(255, 93, 93, 0.5)"


class TestPaths:
    def test_the_install_is_per_user(self, tmp_path, monkeypatch):
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        assert paths.default_target() == tmp_path / "Programs" / APP_NAME

    def test_the_setup_name_follows_the_exe_name(self):
        assert paths.SETUP_NAME.startswith(EXE_NAME.removesuffix(".exe"))

    def test_the_mark_and_licence_are_found_in_a_checkout(self):
        assert paths.bundled(paths.MARK_ASSET) is not None
        assert paths.bundled(paths.LICENCE_ASSET) is not None

    def test_an_absent_file_is_none(self):
        assert paths.bundled(pathlib.PurePath("no", "such.file")) is None


class TestStepLog:
    def test_each_step_is_on_disk_as_soon_as_it_is_written(self, tmp_path):
        log = StepLog(tmp_path)
        log.write("one")
        log.write("two")
        assert log.path == tmp_path / LOG_NAME
        assert log.path.read_text(encoding="utf-8").splitlines() == ["one", "two"]

    def test_an_unwritable_log_never_stops_setup(self, tmp_path):
        log = StepLog(tmp_path / "missing" / "folder")
        log.write("still fine")
        assert log.lines == ["still fine"]
