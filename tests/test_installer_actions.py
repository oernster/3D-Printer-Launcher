"""What installing, updating and removing do to the files.

Everything runs against a temporary profile: LOCALAPPDATA, APPDATA and the
home folder are pointed at a throwaway directory, so shortcuts land there. The
Apps list entry is the one thing swapped out, for a recorder: a test must not
write the real install record of whoever runs the suite.
"""

from __future__ import annotations

import pathlib
import sys
import zipfile

import pytest

from installer import actions, paths
from installer.plan import InstallPlan
from version import EXE_NAME

ON_WINDOWS = sys.platform == "win32"
CREDENTIALS = actions.CREDENTIALS.as_posix()
LOG = "VoronTemps/launcher_voron.log"


def make_zip(path: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    with zipfile.ZipFile(path, "w") as bundle:
        for name, text in files.items():
            bundle.writestr(name, text)
    return path


def write(root: pathlib.Path, relative: str, text: str = "x") -> pathlib.Path:
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


class TestKept:
    @pytest.mark.parametrize(
        "relative", [CREDENTIALS, LOG, "qidi-temps/launcher_x.log"]
    )
    def test_the_users_own_files_are_kept(self, relative):
        assert actions.kept(pathlib.PurePosixPath(relative))

    @pytest.mark.parametrize(
        "relative",
        [EXE_NAME, "VoronTemps/app.py", "runtime/python.exe", "credentials.json"],
    )
    def test_what_a_version_ships_is_not(self, relative):
        assert not actions.kept(pathlib.PurePosixPath(relative))


class TestClearPrevious:
    def test_the_old_version_goes_and_the_users_files_stay(self, tmp_path):
        for relative in (EXE_NAME, "VoronTemps/app.py", "runtime/Lib/x.py"):
            write(tmp_path, relative)
        kept_files = [write(tmp_path, CREDENTIALS), write(tmp_path, LOG)]
        actions.clear_previous(tmp_path)
        assert sorted(p for p in tmp_path.rglob("*") if p.is_file()) == sorted(
            kept_files
        )
        assert not (tmp_path / "runtime").exists()

    def test_setups_own_copy_is_left_for_install_to_replace(self, tmp_path):
        own = write(tmp_path, f"{paths.UNINSTALL_DIR}/{paths.SETUP_NAME}")
        actions.clear_previous(tmp_path)
        assert own.exists()

    def test_nothing_installed_is_nothing_to_clear(self, tmp_path):
        assert actions.clear_previous(tmp_path / "absent") == 0


class TestExtract:
    def test_an_entry_climbing_out_is_refused_before_anything_is_written(
        self, tmp_path
    ):
        archive = make_zip(
            tmp_path / "bad.zip", {"fine.txt": "a", "../escaped.txt": "b"}
        )
        target = tmp_path / "install"
        with pytest.raises(ValueError, match="escapes"):
            actions.extract_payload(archive, target)
        assert not (target / "fine.txt").exists()
        assert not (tmp_path / "escaped.txt").exists()

    def test_a_kept_file_is_never_overwritten(self, tmp_path):
        target = tmp_path / "install"
        saved = write(target, CREDENTIALS, "mine")
        archive = make_zip(tmp_path / "p.zip", {CREDENTIALS: "shipped"})
        actions.extract_payload(archive, target)
        assert saved.read_text(encoding="utf-8") == "mine"

    def test_the_bar_moves_forward_inside_its_band_and_reaches_the_end(self, tmp_path):
        files = {f"f{index}.txt": "x" for index in range(50)}
        archive = make_zip(tmp_path / "p.zip", files)
        seen: list[int] = []
        actions.extract_payload(
            archive, tmp_path / "install", lambda pct, _msg: seen.append(pct)
        )
        assert seen == sorted(seen)
        assert seen[-1] == actions.PCT_EXTRACTED
        assert all(actions.PCT_CLEARED < pct <= actions.PCT_EXTRACTED for pct in seen)


@pytest.fixture
def profile(tmp_path, monkeypatch):
    """A throwaway user profile, so shortcuts and the install land in it."""
    home = tmp_path / "home"
    for name, folder in (
        ("LOCALAPPDATA", home / "Local"),
        ("APPDATA", home / "Roaming"),
        ("USERPROFILE", home),
        ("HOME", home),
    ):
        folder.mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv(name, str(folder))
    return home


class RegistryRecorder:
    """Stands in for the Apps list entry, recording what was asked of it."""

    def __init__(self) -> None:
        self.registered: list[InstallPlan] = []
        self.unregistered = 0

    def register(self, plan, _uninstaller) -> None:
        self.registered.append(plan)

    def unregister(self) -> None:
        self.unregistered += 1


@pytest.fixture
def registry(monkeypatch):
    recorder = RegistryRecorder()
    monkeypatch.setattr(actions, "register", recorder.register)
    monkeypatch.setattr(actions, "unregister", recorder.unregister)
    return recorder


@pytest.mark.skipif(not ON_WINDOWS, reason="shortcuts are made by Windows")
class TestInstall:
    def test_an_update_keeps_the_password_and_writes_the_rest(
        self, tmp_path, profile, registry
    ):
        target = paths.default_target()
        write(target, CREDENTIALS, "mine")
        write(target, "VoronTemps/old_only.py")
        archive = make_zip(
            tmp_path / "p.zip", {EXE_NAME: "exe", "VoronTemps/app.py": "new"}
        )
        plan = InstallPlan(target=target, version="9.9.9", desktop_shortcut=False)

        executable = actions.install(plan, archive)

        assert executable == target / EXE_NAME
        assert (target / CREDENTIALS).read_text(encoding="utf-8") == "mine"
        assert not (target / "VoronTemps" / "old_only.py").exists()
        assert (target / paths.UNINSTALL_DIR / paths.SETUP_NAME).is_file()
        assert registry.registered == [plan]
        desktop, start_menu = paths.shortcut_paths()
        assert not desktop.exists()
        assert start_menu.is_file()

    def test_uninstall_keeps_the_settings_unless_asked(
        self, profile, registry, config_dir
    ):
        target = paths.default_target()
        write(target, EXE_NAME)
        write(config_dir, "tools_config.json", "{}")
        actions.uninstall(target)
        assert not target.exists()
        assert config_dir.exists()
        assert registry.unregistered == 1

        actions.uninstall(target, remove_settings=True)
        assert not config_dir.exists()

    def test_a_shortcut_path_with_a_quote_in_it_still_works(self, tmp_path):
        link = tmp_path / "O'Brien" / "test.lnk"
        assert actions.create_shortcut(link, tmp_path / EXE_NAME)
        assert link.is_file()
