"""Build the 3D Printer Launcher setup program with Nuitka.

Run from the repository root, after build_nuitka.py and build_runtime.py:

    python buildinstaller.py

What it does, in order:

1. Checks Nuitka is installed, before anything is touched.
2. Stages the payload (installer/build_payload.py): the launcher exe, the
   private runtime and the tool folders, zipped under build/installer-stage.
3. Compiles installer/app.py into one file carrying that payload, the icon,
   the header mark, the licence and VERSION.
4. Moves the result to dist-installer/3D-Printer-Launcher-Setup.exe,
   retrying past the brief locks antivirus takes on a new executable.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from build_nuitka import ICON_FILENAME, pe_version, require_nuitka
from installer import build_payload
from installer.paths import (
    DARK_MODE_ASSET,
    ICON_ASSET,
    LICENCE_ASSET,
    LIGHT_MODE_ASSET,
    MARK_ASSET,
    PAYLOAD_DIR,
    SETUP_NAME,
    STAGE_DIR,
)
from installer.registry import PUBLISHER
from version import APP_NAME, VERSION_FILENAME, read_version

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "installer" / "app.py"
BUILD_DIR = ROOT / "build" / "setup-dist"
DIST_DIR = ROOT / "dist-installer"
DATA_FILES = (
    ICON_ASSET,
    MARK_ASSET,
    LICENCE_ASSET,
    LIGHT_MODE_ASSET,
    DARK_MODE_ASSET,
    Path(VERSION_FILENAME),
)
UNLINK_RETRIES = 40
UNLINK_DELAY_S = 0.25
BYTES_PER_MIB = 1024 * 1024


def jobs() -> int:
    """Compile on every core the machine has."""
    return os.cpu_count() or 1


def command(version: str) -> list[str]:
    """The whole Nuitka invocation for the setup program."""
    numeric = pe_version(version)
    parts = [
        sys.executable,
        "-m",
        "nuitka",
        "--onefile",
        "--assume-yes-for-downloads",
        "--enable-plugin=pyside6",
        f"--jobs={jobs()}",
        "--windows-console-mode=disable",
        f"--windows-icon-from-ico={ICON_FILENAME}",
        f"--output-dir={BUILD_DIR}",
        f"--output-filename={SETUP_NAME}",
        f"--company-name={PUBLISHER}",
        f"--product-name={APP_NAME} Setup",
        f"--file-version={numeric}",
        f"--product-version={numeric}",
        # Windows reads this as the program's name: Task Manager lists the
        # process under it, so it is the name rather than a sentence.
        f"--file-description={APP_NAME} Setup",
        f"--include-data-dir={ROOT / STAGE_DIR}={PAYLOAD_DIR}",
    ]
    for relative in DATA_FILES:
        parts.append(f"--include-data-file={ROOT / relative}={relative.as_posix()}")
    parts.append(str(ENTRY))
    return parts


def move_into_place(built: Path, final: Path) -> bool:
    """Move the setup file into dist-installer, retrying past file locks.

    Antivirus and Explorer hold a new executable open briefly, so a single
    attempt fails intermittently for reasons unrelated to the build. A lock
    that outlasts the retries is most often a setup still running.
    """
    final.parent.mkdir(parents=True, exist_ok=True)
    last: OSError | None = None
    for _ in range(UNLINK_RETRIES):
        try:
            final.unlink(missing_ok=True)
            shutil.move(str(built), str(final))
            return True
        except OSError as error:
            last = error
            time.sleep(UNLINK_DELAY_S)
    print(f"gave up after {UNLINK_RETRIES * UNLINK_DELAY_S:.0f}s: {last}")
    print(f"{final.name} is most likely still running; close it and build again.")
    return False


def main() -> int:
    """Stage the payload, build the setup program and place it."""
    require_nuitka()
    version = read_version()
    print(f"{SETUP_NAME} {version} ({jobs()} jobs)")
    if build_payload.main() != 0:
        return 1
    shutil.rmtree(BUILD_DIR, ignore_errors=True)
    # Built from constants in this file and the VERSION file; no shell.
    result = subprocess.run(command(version), cwd=ROOT, check=False)  # noqa: S603
    if result.returncode != 0:
        print("Nuitka failed", file=sys.stderr)
        return result.returncode
    built = BUILD_DIR / SETUP_NAME
    if not built.is_file():
        print(f"expected {built}, which is not there", file=sys.stderr)
        return 1
    final = DIST_DIR / SETUP_NAME
    if not move_into_place(built, final):
        return 1
    print(f"built {final} ({final.stat().st_size / BYTES_PER_MIB:.0f} MiB)")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
