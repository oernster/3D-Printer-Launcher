"""Where everything setup reads and writes lives, worked out in one place.

Everything is per user, so Windows never asks for administrator rights: files
under %LOCALAPPDATA%\\Programs, shortcuts in the user's own Desktop and Start
Menu folders and the uninstall record under HKCU (registry.py).
"""

from __future__ import annotations

import os
import pathlib
import sys

from styles import ASSETS_DIR_NAME, DARK_MODE_IMAGE, LICENCE_IMAGE, LIGHT_MODE_IMAGE
from version import APP_NAME, EXE_NAME

SETUP_NAME = f"{pathlib.PurePath(EXE_NAME).stem}-Setup.exe"
UNINSTALL_DIR = "_uninstall"
UNINSTALL_FLAG = "--uninstall"
SHORTCUT_NAME = f"{APP_NAME}.lnk"

PAYLOAD_ZIP = "payload.zip"
# The folder the setup build bundles the payload under.
PAYLOAD_DIR = "payload"
# Where the build stages the payload in a source checkout, relative to the
# repository root. It sits under build/ so the gate's linters, which skip that
# folder, never read the third-party code the private runtime carries.
STAGE_DIR = pathlib.PurePath("build", "installer-stage")

# The files setup draws or shows, by the same relative path in a source
# checkout and in the built setup program, which bundles them at those paths.
# The mark is the 256px rendering: the 64px filament.png would have to be
# scaled up to fill the 126px header mark.
MARK_ASSET = pathlib.PurePath("docs", "filament-256.png")
ICON_ASSET = pathlib.PurePath("filament.ico")
LICENCE_ASSET = pathlib.PurePath("LICENSE")
# The GPL the licence builds on; the LGPL asks for both to travel together.
GPL_ASSET = pathlib.PurePath("LICENSE-GPL-3.0.txt")
# The launcher's own sun and moon, worn by the theme toggle.
LIGHT_MODE_ASSET = pathlib.PurePath(ASSETS_DIR_NAME, LIGHT_MODE_IMAGE)
DARK_MODE_ASSET = pathlib.PurePath(ASSETS_DIR_NAME, DARK_MODE_IMAGE)
# The launcher's licence picture, worn by the Licence button.
LICENCE_IMAGE_ASSET = pathlib.PurePath(ASSETS_DIR_NAME, LICENCE_IMAGE)

ONEFILE_ENV = "NUITKA_ONEFILE_BINARY"


def programs_dir() -> pathlib.Path:
    """The per-user Programs directory Windows expects an app to live in."""
    local = os.environ.get("LOCALAPPDATA")
    base = pathlib.Path(local) if local else pathlib.Path.home() / "AppData" / "Local"
    return base / "Programs"


def default_target() -> pathlib.Path:
    """Where the launcher installs unless one is already recorded."""
    return programs_dir() / APP_NAME


def desktop_dir() -> pathlib.Path:
    """The current user's Desktop."""
    return pathlib.Path(os.path.expanduser("~")) / "Desktop"


def start_menu_dir() -> pathlib.Path:
    """The current user's Start Menu programs folder."""
    appdata = os.environ.get("APPDATA")
    base = pathlib.Path(appdata) if appdata else pathlib.Path.home() / "AppData/Roaming"
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def shortcut_paths() -> tuple[pathlib.Path, pathlib.Path]:
    """The desktop shortcut, then the Start Menu entry."""
    return desktop_dir() / SHORTCUT_NAME, start_menu_dir() / SHORTCUT_NAME


def roots() -> tuple[pathlib.Path, ...]:
    """Every directory the bundled files could reasonably sit under.

    Measured on Stellody's setup program under a Nuitka onefile build:
    `sys.argv[0]` is the executable the user launched, while `__file__` sits
    in the directory the bundle was unpacked into, with the bundled data
    beside it. The roots are searched rather than deduced, because the same
    module runs from a source checkout and from the unpack directory.
    """
    here = pathlib.Path(__file__).resolve()
    found = [here.parents[1], here.parent]
    main_file = getattr(sys.modules.get("__main__"), "__file__", None)
    if main_file:
        found.insert(0, pathlib.Path(main_file).resolve().parent)
    found.append(pathlib.Path(sys.argv[0]).resolve().parent)
    return tuple(dict.fromkeys(found))


def bundled(relative: pathlib.PurePath) -> pathlib.Path | None:
    """The first copy of a bundled file under any root; None when absent."""
    for root in roots():
        candidate = root / relative
        if candidate.is_file():
            return candidate
    return None


def payload_zip() -> pathlib.Path | None:
    """The bundled payload archive, built or staged; None when it is absent."""
    for relative in (
        pathlib.PurePath(PAYLOAD_DIR, PAYLOAD_ZIP),
        STAGE_DIR / PAYLOAD_ZIP,
    ):
        found = bundled(relative)
        if found is not None:
            return found
    return None


def setup_executable() -> pathlib.Path:
    """This setup program's own path, as the user launched it.

    Measured on Stellody's onefile setup: `sys.argv[0]` already IS the file
    the user double-clicked. The environment variable is consulted first only
    because a later Nuitka may set it; that version did not.
    """
    original = os.environ.get(ONEFILE_ENV)
    if original:
        return pathlib.Path(original).resolve()
    return pathlib.Path(sys.argv[0]).resolve()
