"""Single source of truth for the application version.

The version lives in the ``VERSION`` file at the repository root so the
build scripts and the running application cannot drift apart. When that
file is missing (for example in a packaged build that did not ship it),
:data:`FALLBACK_VERSION` is used instead.
"""

from __future__ import annotations

from pathlib import Path

APP_NAME = "3D Printer Launcher"

# One line saying what it is: the exe's file description and the setup
# program's header both read it.
APP_DESCRIPTION = "Launcher for Klipper printer dashboards and helper tools"

# The executable's file name. APP_NAME carries spaces, so the file name is its
# own hyphenated constant rather than derived from it. The build names the exe
# with it and the setup program finds, starts and closes the exe by it.
EXE_NAME = "3D-Printer-Launcher.exe"

# Who wrote it: the About box credits them, the setup program records them
# as publisher and the build stamps them into the setup program.
AUTHOR = "Oliver Ernster"

# The year the About box's copyright line carries.
COPYRIGHT_YEAR = 2026

# Where the donate button sends a browser. The only address the launcher knows
# for it; the address is handed to the desktop rather than fetched, so nothing
# here opens a connection of its own.
DONATE_URL = "https://www.paypal.com/ncp/payment/BYQZH7K7D5VHG"

VERSION_FILENAME = "VERSION"

FALLBACK_VERSION = "0.0.0-dev"


def _candidate_paths() -> list[Path]:
    """Places the VERSION file may live, most specific first."""

    here = Path(__file__).resolve().parent

    # Imported lazily so a packaged build that cannot resolve its own root
    # still falls back cleanly rather than failing at import time.
    from app_spec import BASE_DIR

    candidates = [here / VERSION_FILENAME, BASE_DIR / VERSION_FILENAME]

    seen: list[Path] = []
    for path in candidates:
        if path not in seen:
            seen.append(path)
    return seen


def read_version() -> str:
    """Return the version string or FALLBACK_VERSION if none is readable."""

    for path in _candidate_paths():
        try:
            text = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if text:
            return text
    return FALLBACK_VERSION


__version__ = read_version()
