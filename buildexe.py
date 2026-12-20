"""Build the launcher into a single-file Windows executable with Nuitka.

Run from the repository root:

    python buildexe.py

It writes dist/PrintNexus.exe, which buildinstaller.py then packs into
the setup program. The version stamped into the executable's metadata is read
from the VERSION file, the same file the running application reads, so a build
cannot claim a version the application does not report.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

from styles import ASSETS_DIR_NAME
from version import APP_DESCRIPTION, APP_NAME, EXE_NAME, __version__

REPO_ROOT = Path(__file__).resolve().parent
DIST_DIR = REPO_ROOT / "dist"

ICON_FILENAME = "filament.ico"

ENTRY_SCRIPT = "main.py"

# The executable's file name. Without it Nuitka names the binary after the
# entry script (main.exe). The name has one home, version.py, because the
# setup program finds, starts and closes the exe by the same name.
OUTPUT_FILENAME = EXE_NAME

# Windows PE metadata wants four numeric components; VERSION carries three.
PE_VERSION_COMPONENTS = 4

# What Nuitka's PySide6 plugin bundles by default that neither this launcher
# nor the setup program uses; both build with qt_trim_flags(). Everything is
# left out with --noinclude-dlls, measured against Nuitka 4.1.3's compilation
# report: --noinclude-qt-plugins left the families below in place. A plugin
# left out still has its libraries collected, so those are named too.
#
# Neither program talks to the network through Qt or draws an SVG icon.
UNUSED_QT_PLUGIN_FAMILIES = ("iconengines", "tls")
QT_PLUGIN_FAMILY_DLLS = "PySide6/qt-plugins/{name}/*.dll"
# Brought only by plugins left out here: qpdf brought qt6pdf and qt6network,
# the SVG icon engine and image format qt6svg.
UNUSED_QT_LIBRARIES = ("qt6pdf", "qt6network", "qt6svg")
QT_LIBRARY_DLL = "{name}.dll"
# PNG is built into QtGui, so it needs no plugin. qico is kept: the setup
# program sets its window icon from filament.ico.
UNUSED_IMAGE_FORMATS = (
    "qgif",
    "qicns",
    "qjpeg",
    "qpdf",
    "qsvg",
    "qtga",
    "qtiff",
    "qwbmp",
    "qwebp",
)
# A Windows desktop program needs qwindows alone.
UNUSED_PLATFORM_PLUGINS = ("qdirect2d", "qminimal", "qoffscreen")
QT_PLUGIN_DLL = "PySide6/qt-plugins/*/{name}.dll"
# PySide6/__init__.py imports QtNetwork only when a PySide6/openssl folder
# exists (a compiled program never has one); it tolerates its absence.
UNUSED_QT_MODULES = ("PySide6.QtNetwork",)


def qt_trim_flags() -> list[str]:
    """The Nuitka flags that leave the unused Qt pieces out of a build."""

    patterns = [QT_PLUGIN_FAMILY_DLLS.format(name=n) for n in UNUSED_QT_PLUGIN_FAMILIES]
    patterns += [QT_LIBRARY_DLL.format(name=n) for n in UNUSED_QT_LIBRARIES]
    for name in (*UNUSED_IMAGE_FORMATS, *UNUSED_PLATFORM_PLUGINS):
        patterns.append(QT_PLUGIN_DLL.format(name=name))
    flags = [f"--noinclude-dlls={pattern}" for pattern in patterns]
    flags += [f"--nofollow-import-to={module}" for module in UNUSED_QT_MODULES]
    return flags


def pe_version(version: str) -> str:
    """Pad a semantic version out to the four components Windows expects.

    A pre-release suffix such as the 0.0.0-dev fallback has no place in PE
    metadata, so only the leading numeric components are kept.
    """

    numeric = version.split("-", 1)[0]
    parts = [p for p in numeric.split(".") if p.isdigit()][:PE_VERSION_COMPONENTS]
    parts += ["0"] * (PE_VERSION_COMPONENTS - len(parts))
    return ".".join(parts)


def build_command() -> list[str]:
    """The full Nuitka invocation, including the version metadata flags."""

    stamped = pe_version(__version__)
    return [
        sys.executable,
        "-m",
        "nuitka",
        "--onefile",
        "--enable-plugin=pyside6",
        "--windows-console-mode=disable",
        f"--windows-icon-from-ico={ICON_FILENAME}",
        f"--product-name={APP_NAME}",
        f"--product-version={stamped}",
        f"--file-version={stamped}",
        f"--file-description={APP_DESCRIPTION}",
        # The theme artwork, unpacked beside the modules that read it.
        f"--include-data-dir={ASSETS_DIR_NAME}={ASSETS_DIR_NAME}",
        *qt_trim_flags(),
        "--output-dir=dist",
        f"--output-filename={OUTPUT_FILENAME}",
        ENTRY_SCRIPT,
    ]


def require_nuitka() -> None:
    """Stop with something actionable when the packaging tool is absent.

    Nuitka is build tooling rather than a runtime dependency, so it is declared
    in requirements-dev.txt and a virtual environment built from
    requirements.txt alone will not have it. Left to itself the build reports
    only "No module named nuitka" wrapped in a CalledProcessError traceback,
    which says nothing about where to get it.
    """

    if importlib.util.find_spec("nuitka") is not None:
        return

    print(
        "Nuitka is not installed in this interpreter:\n"
        f"  {sys.executable}\n\n"
        "It is build tooling rather than a runtime dependency, so it is\n"
        "declared in requirements-dev.txt. Install it with:\n\n"
        "  python -m pip install -r requirements-dev.txt\n",
        file=sys.stderr,
    )
    raise SystemExit(1)


def main() -> None:
    # Checked before the output directory is touched: a missing build tool must
    # not cost the previous build.
    require_nuitka()

    if DIST_DIR.is_dir():
        print("Removing existing dist directory...")
        shutil.rmtree(DIST_DIR)

    cmd = build_command()
    print(f"Building {APP_NAME} {__version__}")
    print("Running:", " ".join(cmd))
    # Every element of cmd is built from constants in this file and the
    # VERSION file, so there is no untrusted input and no shell involved.
    subprocess.check_call(cmd, cwd=REPO_ROOT)  # noqa: S603


if __name__ == "__main__":  # pragma: no cover
    main()
