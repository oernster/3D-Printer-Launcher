"""What the setup build ships; also the private runtime it ships the tools with."""

from __future__ import annotations

import ast
import importlib.metadata
import pathlib
import subprocess
import sys

import pytest
from packaging.requirements import Requirement

import buildexe
import buildinstaller
from app_spec import TOOL_DIR_NAMES
from installer import build_payload

ON_WINDOWS = sys.platform == "win32"


def root_modules(repo_root: pathlib.Path) -> set[str]:
    return {path.stem for path in repo_root.glob("*.py")}


def extra_packages(requirements: pathlib.Path) -> set[str]:
    """What the extras declared in a requirements file install, read from the
    installed packages' own metadata, so nothing here repeats a name."""
    brought = set()
    for line in requirements.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(buildinstaller.COMMENT):
            continue
        declared = Requirement(line)
        for dependency in importlib.metadata.requires(declared.name) or []:
            needed = Requirement(dependency)
            if needed.marker and any(
                needed.marker.evaluate({"extra": extra}) for extra in declared.extras
            ):
                brought.add(needed.name.lower())
    return brought


def imported_names(path: pathlib.Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names.add(node.module.split(".")[0])
    return names


class TestPayloadContents:
    def test_every_root_module_a_tool_needs_is_shipped(self, repo_root):
        roots = root_modules(repo_root)
        shipped = {pathlib.Path(name).stem for name in build_payload.SHARED_MODULES}
        pending = [
            repo_root / relative
            for relative in build_payload.tool_files(repo_root)
            if relative.suffix == ".py"
        ]
        needed: set[str] = set()
        while pending:
            for name in imported_names(pending.pop()) & roots:
                if name not in needed:
                    needed.add(name)
                    pending.append(repo_root / f"{name}.py")
        assert needed <= shipped, f"tools import {needed - shipped} unshipped"

    def test_a_tool_folders_own_user_files_are_never_shipped(self, tmp_path):
        tool = tmp_path / TOOL_DIR_NAMES[0]
        for name in ("app.py", "launcher_x.log", ".gitignore", "__pycache__/a.pyc"):
            target = tool / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x", encoding="utf-8")
        for name in TOOL_DIR_NAMES[1:]:
            (tmp_path / name).mkdir()
        shipped = {str(path) for path in build_payload.tool_files(tmp_path)}
        assert shipped == {f"{TOOL_DIR_NAMES[0]}/app.py"}

    def test_the_real_tools_ship_no_password_or_log(self, repo_root):
        for relative in build_payload.tool_files(repo_root):
            assert relative.name != "credentials.json"
            assert not relative.name.endswith(".log")


class TestRuntimeBuild:
    def test_the_pth_gains_the_libraries_and_site(self):
        written = buildinstaller.pth_lines(
            ["python313.zip", ".", "", "# Uncomment to run site.main()", "#import site"]
        )
        assert written == ["python313.zip", ".", "Lib\\site-packages", "import site"]

    def test_the_requirements_name_exactly_what_the_tools_need(self, repo_root):
        names = set(buildinstaller.import_names(buildinstaller.REQUIREMENTS))
        third_party = set()
        for relative in build_payload.tool_files(repo_root):
            if relative.suffix == ".py":
                third_party |= imported_names(repo_root / relative)
        for module in build_payload.SHARED_MODULES:
            third_party |= imported_names(repo_root / module)
        third_party -= set(sys.stdlib_module_names) | root_modules(repo_root)
        local = {
            path.stem
            for name in TOOL_DIR_NAMES
            for path in (repo_root / name).glob("*.py")
        }
        # An extra's packages are pinned beside it so the shipped runtime
        # matches the development venv, though no tool imports them by name.
        brought = extra_packages(buildinstaller.REQUIREMENTS)
        assert names == (third_party - local - {"__future__"}) | brought

    def test_async_views_ship_flask_with_its_async_extra(self, repo_root):
        # Flask runs an async view only with asgiref, which the async extra
        # brings; the import probe cannot see it missing, since flask itself
        # still imports. Without it every page answers 500 once installed.
        async_tools = [
            relative
            for relative in build_payload.tool_files(repo_root)
            if relative.suffix == ".py"
            and "flask" in imported_names(repo_root / relative)
            and any(
                isinstance(node, ast.AsyncFunctionDef)
                for node in ast.walk(
                    ast.parse((repo_root / relative).read_text(encoding="utf-8"))
                )
            )
        ]
        lines = buildinstaller.REQUIREMENTS.read_text(encoding="utf-8").lower()
        assert not async_tools or "flask[async]" in lines.replace(" ", "")

    def test_pruning_removes_the_unused_and_keeps_the_rest(self, tmp_path):
        site = tmp_path / buildinstaller.SITE_PACKAGES
        kept = [site / "paramiko", site / "_cffi_backend.pyd", tmp_path / "python.exe"]
        folders = [site / buildinstaller.SCRIPTS_DIR]
        for name in buildinstaller.UNUSED_PACKAGES:
            folders += [site / name, site / f"{name}-1.0.dist-info"]
        files = [tmp_path / name for name in buildinstaller.UNUSED_RUNTIME_FILES]
        for folder in folders:
            folder.mkdir(parents=True)
            (folder / "inside").write_text("x", encoding="utf-8")
        for path in (*kept, *files):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x", encoding="utf-8")
        removed = buildinstaller.prune_runtime(tmp_path)
        assert set(removed) == {*folders, *files}
        assert not any(path.exists() for path in removed)
        assert all(path.exists() for path in kept)
        assert buildinstaller.prune_runtime(tmp_path) == []

    def test_both_programs_leave_the_unused_qt_out(self):
        trim = buildexe.qt_trim_flags()
        for command in (buildexe.build_command(), buildinstaller.command("1.2.3")):
            assert all(flag in command for flag in trim)

    def test_the_package_matches_this_interpreter(self):
        assert sys.version.split()[0] in buildinstaller.embed_name()


def stand_in_runtime(folder: pathlib.Path) -> pathlib.Path:
    """This machine's own interpreter behind a ._pth file, as the runtime has.

    The embeddable package is the same python.exe with a ._pth file beside it;
    copying the base interpreter and writing one reproduces how it decides
    sys.path, with the venv's libraries standing in for the installed ones.
    """
    base = pathlib.Path(sys.base_prefix)
    stem = f"python{sys.version_info.major}{sys.version_info.minor}"
    for name in ("python.exe", f"{stem}.dll", "python3.dll"):
        (folder / name).write_bytes((base / name).read_bytes())
    for runtime_dll in base.glob("vcruntime140*.dll"):
        (folder / runtime_dll.name).write_bytes(runtime_dll.read_bytes())
    site = pathlib.Path(sys.prefix) / "Lib" / "site-packages"
    lines = [str(base / "Lib"), str(base / "DLLs"), str(site), "import site"]
    (folder / f"{stem}._pth").write_text("\n".join(lines), encoding="utf-8")
    return folder / "python.exe"


@pytest.mark.skipif(not ON_WINDOWS, reason="the runtime is a Windows package")
class TestToolsUnderTheRuntime:
    @pytest.mark.parametrize("script", ["VoronTemps/app.py", "qidi-temps/app.py"])
    def test_a_dashboard_imports_everything_it_needs(self, script, repo_root, tmp_path):
        python = stand_in_runtime(tmp_path)
        result = subprocess.run(  # noqa: S603 - a copy of this interpreter
            [str(python), str(repo_root / script), "--help"],
            capture_output=True,
            text=True,
            check=False,
            cwd=str(tmp_path),
        )
        assert result.returncode == 0, result.stderr
