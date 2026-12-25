"""Build the PrintNexus setup program with Nuitka.

Run from the repository root, after buildexe.py:

    python buildinstaller.py
    python buildinstaller.py --embed-zip C:\\path\\to\\python-X.Y.Z-embed-amd64.zip

What it does, in order:

1. Checks Nuitka is installed and the launcher exe is built, before anything
   is touched or downloaded.
2. Builds build/runtime, the private Python the helper tools run on:
   a. Finds the Windows embeddable Python matching THIS interpreter's version
      and architecture: the zip named by --embed-zip, else a copy already
      cached in build/runtime-cache, else one downloaded from python.org into
      that cache. Matching the build interpreter is what lets step d use its
      own pip.
   b. Unpacks it into build/runtime, replacing any earlier one.
   c. Rewrites its ._pth file so Lib/site-packages is on the path. That file
      decides sys.path outright and leaves a script's own folder off it, which
      is why VoronTemps/app.py adds its own folder itself.
   d. Installs requirements-tools.txt into Lib/site-packages with this
      interpreter's pip. The versions match, so pip picks matching wheels.
   e. Removes what the tools never load: packages a library declares but
      the tools never import, pip's console scripts and sqlite3.
   f. Proves the result: the runtime's own python.exe imports every library.
3. Stages the payload (installer/build_payload.py): the launcher exe, the
   private runtime and the tool folders, zipped under build/installer-stage.
4. Compiles installer/app.py into one file carrying that payload, the icon,
   the header mark, the toggle artwork, the licence and VERSION.
5. Moves the result to dist-installer/PrintNexus-Setup.exe,
   retrying past the brief locks antivirus takes on a new executable.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from app_spec import RUNTIME_PYTHON_NAME
from buildexe import ICON_FILENAME, pe_version, qt_trim_flags, require_nuitka
from installer import build_payload
from installer.paths import (
    DARK_MODE_ASSET,
    GPL_ASSET,
    ICON_ASSET,
    LICENCE_ASSET,
    LICENCE_IMAGE_ASSET,
    LIGHT_MODE_ASSET,
    MARK_ASSET,
    PAYLOAD_DIR,
    SETUP_NAME,
    STAGE_DIR,
)
from version import APP_NAME, AUTHOR, VERSION_FILENAME, read_version

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "installer" / "app.py"
BUILD_DIR = ROOT / "build" / "setup-dist"
DIST_DIR = ROOT / "dist-installer"
DATA_FILES = (
    ICON_ASSET,
    MARK_ASSET,
    LICENCE_ASSET,
    GPL_ASSET,
    LICENCE_IMAGE_ASSET,
    LIGHT_MODE_ASSET,
    DARK_MODE_ASSET,
    Path(VERSION_FILENAME),
)
UNLINK_RETRIES = 40
UNLINK_DELAY_S = 0.25
BYTES_PER_MIB = 1024 * 1024

# The private runtime.
RUNTIME_DIR = ROOT / "build" / "runtime"
CACHE_DIR = ROOT / "build" / "runtime-cache"
REQUIREMENTS = ROOT / "requirements-tools.txt"
SITE_PACKAGES = Path("Lib", "site-packages")
EMBED_URL = "https://www.python.org/ftp/python/{version}/{name}"
PTH_SUFFIX = "._pth"
SITE_LINE = "import site"
COMMENT = "#"
PIN = "=="
EXTRAS = "["
DOWNLOAD_TIMEOUT_S = 120

# Installed because a library declares them, never loaded by the tools.
# Measured by running a whole SSH session (login, command, reply) on the
# runtime, the webcam tool's path: paramiko imports invoke only inside a
# try and uses it only for an ssh_config "Match exec" rule, which the tool
# never reads; pynacl's compiled module needs _cffi_backend, which stays,
# never the cffi package nor pycparser behind it.
UNUSED_PACKAGES = ("invoke", "pycparser", "cffi")
DIST_INFO = "{name}-*.dist-info"
# pip's console scripts: the launcher runs each tool as python.exe app.py.
SCRIPTS_DIR = "bin"
# Nothing the tools import reaches sqlite3; it is the largest such library.
UNUSED_RUNTIME_FILES = ("_sqlite3.pyd", "sqlite3.dll")


# ------------------------------------------------------------- the runtime


def embed_name() -> str:
    """The embeddable package matching the interpreter running this build."""
    return f"python-{platform.python_version()}-embed-{platform.machine().lower()}.zip"


def embed_url() -> str:
    """Where python.org publishes that package."""
    return EMBED_URL.format(version=platform.python_version(), name=embed_name())


def find_embed_zip(given: Path | None) -> Path:
    """The embeddable zip to unpack: the one named, the cached one or a download."""
    if given is not None:
        if not given.is_file():
            raise SystemExit(f"no such file: {given}")
        return given
    cached = CACHE_DIR / embed_name()
    if cached.is_file():
        return cached
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {embed_url()}")
    partial = cached.with_suffix(".part")
    # A fixed https URL on python.org, built from this interpreter's version.
    with (
        urllib.request.urlopen(  # noqa: S310
            embed_url(), timeout=DOWNLOAD_TIMEOUT_S
        ) as response,
        open(partial, "wb") as out,
    ):
        shutil.copyfileobj(response, out)
    partial.replace(cached)
    return cached


def pth_lines(existing: list[str]) -> list[str]:
    """The ._pth file's entries with the libraries folder and site added.

    The standard-library zip and the runtime folder are kept as python.org
    wrote them; comments and any earlier site line are dropped.
    """
    kept = [
        line.strip()
        for line in existing
        if line.strip() and not line.strip().startswith(COMMENT)
        if line.strip() != SITE_LINE
    ]
    return [*kept, str(SITE_PACKAGES), SITE_LINE]


def rewrite_pth(runtime: Path) -> Path:
    """Put Lib/site-packages on the runtime's path; the ._pth file rewritten."""
    found = sorted(runtime.glob(f"*{PTH_SUFFIX}"))
    if len(found) != 1:
        raise SystemExit(f"expected one {PTH_SUFFIX} file in {runtime}, saw {found}")
    pth = found[0]
    lines = pth_lines(pth.read_text(encoding="utf-8").splitlines())
    pth.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return pth


def import_names(requirements: Path) -> list[str]:
    """The module each requirement is imported as: its name, in lower case.

    An extra such as Flask[async] names what pip installs beside the package,
    never what it is imported as, so it is dropped here.
    """
    names = []
    for line in requirements.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith(COMMENT):
            name = line.split(PIN, 1)[0].split(EXTRAS, 1)[0]
            names.append(name.strip().lower())
    return names


def prune_runtime(runtime: Path) -> list[Path]:
    """Remove what the tools never load from a built runtime; what went."""
    site = runtime / SITE_PACKAGES
    doomed = [site / SCRIPTS_DIR]
    for name in UNUSED_PACKAGES:
        doomed += [site / name, *site.glob(DIST_INFO.format(name=name))]
    doomed += [runtime / name for name in UNUSED_RUNTIME_FILES]
    removed = []
    for path in doomed:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.is_file():
            path.unlink()
        else:
            continue
        removed.append(path)
    return removed


def build_runtime(embed_zip: Path | None) -> bool:
    """Unpack, extend and prove the private runtime; False when it cannot import."""
    archive = find_embed_zip(embed_zip)
    print(f"Unpacking {archive.name} into {RUNTIME_DIR}")
    shutil.rmtree(RUNTIME_DIR, ignore_errors=True)
    RUNTIME_DIR.mkdir(parents=True)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(RUNTIME_DIR)
    print(f"Rewrote {rewrite_pth(RUNTIME_DIR).name}")

    install = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "--no-warn-script-location",
        "--target",
        str(RUNTIME_DIR / SITE_PACKAGES),
        "-r",
        str(REQUIREMENTS),
    ]
    print("Running:", " ".join(install))
    # Built from constants in this file and this interpreter's own path.
    subprocess.check_call(install, cwd=ROOT)  # noqa: S603
    for path in prune_runtime(RUNTIME_DIR):
        print(f"Removed unused {path.relative_to(RUNTIME_DIR)}")

    # Run after the pruning, so it also proves nothing removed was needed:
    # importing paramiko loads pynacl and its compiled module with it.
    names = import_names(REQUIREMENTS)
    probe = [str(RUNTIME_DIR / RUNTIME_PYTHON_NAME), "-c", f"import {', '.join(names)}"]
    if subprocess.run(probe, check=False).returncode != 0:  # noqa: S603
        print(f"the runtime could not import {names}", file=sys.stderr)
        return False
    print(f"Runtime ready at {RUNTIME_DIR}; imports {', '.join(names)}")
    return True


# ------------------------------------------------------- the setup program


# Nuitka hands its job count to the onefile compressor as zstd worker threads
# at level 22; each worker reserves memory of its own. Measured on the
# 123 MB setup payload: 24 workers peaked at 14.9 GiB committed, which failed
# with "Allocation error : not enough memory" on a 64 GB machine with other
# programs open; 8 peaked at 6.9 GiB and finished in about half the time,
# with byte-identical output size.
MAX_JOBS = 8


def jobs() -> int:
    """Compile on the machine's cores, up to the compressor's measured ceiling."""
    return min(os.cpu_count() or 1, MAX_JOBS)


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
        *qt_trim_flags(),
        f"--jobs={jobs()}",
        "--windows-console-mode=disable",
        f"--windows-icon-from-ico={ICON_FILENAME}",
        f"--output-dir={BUILD_DIR}",
        f"--output-filename={SETUP_NAME}",
        f"--company-name={AUTHOR}",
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


def main(argv: list[str] | None = None) -> int:
    """Build the runtime, stage the payload, build the setup program, place it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embed-zip", type=Path, default=None)
    arguments = parser.parse_args(argv)

    require_nuitka()
    need = build_payload.exe_need()
    if need is not None:
        print(f"missing {need}", file=sys.stderr)
        return 1
    version = read_version()
    print(f"{SETUP_NAME} {version} ({jobs()} jobs)")
    if not build_runtime(arguments.embed_zip):
        return 1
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
