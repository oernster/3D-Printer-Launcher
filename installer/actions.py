"""What installing, repairing and uninstalling actually do.

The window is a thin shell over this module and owns no install logic of its
own. Unlike a program that keeps everything in the user's profile, the
launcher keeps two kinds of the user's own file inside its install folder: the
webcam helper's saved password and each tool's log. An update therefore never
wipes the folder; it removes what the previous version shipped, keeps those
files and writes the new version around them.
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import zipfile
from collections.abc import Callable

from app_spec import LOG_PREFIX, LOG_SUFFIX
from config import user_config_dir
from installer import paths
from installer.plan import InstallPlan
from installer.processes import is_inside
from installer.registry import register, unregister
from version import APP_NAME, EXE_NAME
from webcam_credentials import CREDENTIALS_FILENAME, WEBCAM_TOOL_DIR

# What the setup program reports as it works: a percentage and the step now
# running. The ladder is weighted by where the time goes rather than by the
# number of steps. Measured 2026-12-19 over an update on a stand-in payload of
# 1,296 entries (the tools' libraries with every dependency, the interpreter's
# DLLs, a zipped standard library, a 60 MiB exe): clearing the old files took
# 12% of the time, writing the new ones 46% and each shortcut 21%; the
# uninstaller copy and the Apps list entry were too quick to register.
ProgressCallback = Callable[[int, str], None]
PCT_START = 2
PCT_CLEARED = 14
PCT_EXTRACTED = 58
PCT_UNINSTALLER = 59
PCT_REGISTRY = 60
PCT_DESKTOP = 80
PCT_DONE = 100

# The user's own files inside the install folder, which an update keeps.
CREDENTIALS = pathlib.PurePosixPath(WEBCAM_TOOL_DIR, CREDENTIALS_FILENAME)

# Windows only; absent elsewhere, so it is read rather than named.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# PowerShell as Windows ships it, found on the system path, with no profile
# and no prompt; the statement to run follows -Command.
POWERSHELL = (
    "powershell",
    "-NoProfile",
    "-NonInteractive",
    "-ExecutionPolicy",
    "Bypass",
    "-Command",
)


def silent(percent: int, message: str) -> None:
    """The default progress sink, for callers that show nothing."""


def kept(relative: pathlib.PurePosixPath) -> bool:
    """Whether a file in the install folder is the user's, so an update keeps it."""
    if relative == CREDENTIALS:
        return True
    return relative.name.startswith(LOG_PREFIX) and relative.name.endswith(LOG_SUFFIX)


def clear_previous(target: pathlib.Path) -> int:
    """Remove what an earlier version shipped, keeping the user's own files.

    Deepest first, so a folder is emptied before it is asked to go; a folder
    still holding a kept file stays. Setup's own copy under `_uninstall` is
    left for `install` to replace, since it may be the program running now.
    Returns how many files went.
    """
    if not target.is_dir():
        return 0
    removed = 0
    for item in sorted(target.rglob("*"), reverse=True):
        relative = pathlib.PurePosixPath(item.relative_to(target).as_posix())
        if relative.parts[0] == paths.UNINSTALL_DIR:
            continue
        if item.is_dir():
            if not any(item.iterdir()):
                item.rmdir()
            continue
        if not kept(relative):
            item.unlink()
            removed += 1
    return removed


def extract_payload(
    archive: pathlib.Path,
    target: pathlib.Path,
    progress: ProgressCallback = silent,
    band: tuple[int, int] = (PCT_CLEARED, PCT_EXTRACTED),
) -> int:
    """Unpack the payload into the install folder, moving the bar as it goes.

    Every entry is checked against the target first, so a crafted archive
    cannot write outside the install folder. A kept file the archive also
    carries (it never should) is left as the user had it.
    """
    target.mkdir(parents=True, exist_ok=True)
    low, high = band
    with zipfile.ZipFile(archive) as bundle:
        entries = bundle.namelist()
        for entry in entries:
            if not is_inside(target, target / entry):
                raise ValueError(f"archive entry escapes the install folder: {entry}")
        shown = low
        for done, entry in enumerate(entries, start=1):
            destination = target / entry
            if not (destination.exists() and kept(pathlib.PurePosixPath(entry))):
                bundle.extract(entry, target)
            percent = low + (high - low) * done // len(entries)
            if percent != shown:
                shown = percent
                progress(percent, f"Writing files ({done} of {len(entries)})...")
    return len(entries)


def _quoted(value: object) -> str:
    """A PowerShell single-quoted literal; a quote inside is doubled."""
    return "'" + str(value).replace("'", "''") + "'"


def create_shortcut(link: pathlib.Path, executable: pathlib.Path) -> bool:
    """Create a Windows shortcut to the launcher, wearing the launcher's icon.

    PowerShell runs with no window of its own: setup has no console, so a
    console child would be handed a brand new one, flashing over the progress.
    """
    link.parent.mkdir(parents=True, exist_ok=True)
    script = (
        "$w = New-Object -ComObject WScript.Shell;"
        f"$s = $w.CreateShortcut({_quoted(link)});"
        f"$s.TargetPath = {_quoted(executable)};"
        f"$s.WorkingDirectory = {_quoted(executable.parent)};"
        f"$s.Description = {_quoted(APP_NAME)};"
        f"$s.IconLocation = {_quoted(executable)};"
        "$s.Save()"
    )
    result = subprocess.run(  # noqa: S603 - fixed program, quoted literals
        [*POWERSHELL, script],
        capture_output=True,
        text=True,
        check=False,
        creationflags=NO_WINDOW,
    )
    return result.returncode == 0


def place_shortcut(link: pathlib.Path, executable: pathlib.Path, wanted: bool) -> None:
    """Place one shortcut when wanted; remove a stale one when not."""
    if wanted:
        create_shortcut(link, executable)
    else:
        link.unlink(missing_ok=True)


def set_shortcuts(executable: pathlib.Path, desktop: bool, start_menu: bool) -> None:
    """Put the two shortcuts where the boxes now say they should be."""
    for link, wanted in zip(paths.shortcut_paths(), (desktop, start_menu), strict=True):
        place_shortcut(link, executable, wanted)


def place_uninstaller(target: pathlib.Path) -> pathlib.Path:
    """Copy this setup program into the install, for the Apps list to run.

    Skipped when setup already IS that copy: a repair started from the Apps
    list would otherwise copy a running file onto itself.
    """
    uninstaller = target / paths.UNINSTALL_DIR / paths.SETUP_NAME
    uninstaller.parent.mkdir(parents=True, exist_ok=True)
    own = paths.setup_executable()
    if own.resolve() != uninstaller.resolve():
        shutil.copy2(own, uninstaller)
    return uninstaller


def install(
    plan: InstallPlan, archive: pathlib.Path, progress: ProgressCallback = silent
) -> pathlib.Path:
    """Deploy the launcher, register it and place its shortcuts.

    The same for a first install, an update, a downgrade and a reinstall:
    whatever an earlier version shipped goes, the user's own files stay.
    """
    progress(PCT_START, "Removing the previous version's files...")
    clear_previous(plan.target)
    progress(PCT_CLEARED, "Writing files...")
    extract_payload(archive, plan.target, progress)
    executable = plan.target / EXE_NAME
    progress(PCT_EXTRACTED, "Registering the uninstaller...")
    uninstaller = place_uninstaller(plan.target)
    progress(PCT_UNINSTALLER, "Writing the Apps list entry...")
    register(plan, uninstaller)
    # Each shortcut is reported on its own: starting PowerShell is the slowest
    # step left once the files are written.
    desktop, start_menu = paths.shortcut_paths()
    progress(PCT_REGISTRY, "Placing the Desktop shortcut...")
    place_shortcut(desktop, executable, plan.desktop_shortcut)
    progress(PCT_DESKTOP, "Placing the Start Menu entry...")
    place_shortcut(start_menu, executable, plan.start_menu_shortcut)
    progress(PCT_DONE, "Done.")
    return executable


def repair(
    target: pathlib.Path, archive: pathlib.Path, progress: ProgressCallback = silent
) -> pathlib.Path:
    """Write the files back over the install, changing nothing else.

    The shortcuts and the Apps list entry are left exactly as they are: that
    is the whole difference between a repair and a reinstall. It is also why
    a repair asks no questions.
    """
    progress(PCT_START, "Writing the files back...")
    extract_payload(archive, target, progress, band=(PCT_START, PCT_DONE))
    progress(PCT_DONE, "Done.")
    return target / EXE_NAME


def uninstall(
    target: pathlib.Path,
    progress: ProgressCallback = silent,
    remove_settings: bool = False,
) -> None:
    """Remove the launcher, its tools, its shortcuts and its Apps list entry.

    The printer list and settings in the user's profile stay unless asked
    for, since a later install would otherwise make the user enter every
    printer again.
    """
    progress(PCT_START, "Removing shortcuts...")
    for link in paths.shortcut_paths():
        link.unlink(missing_ok=True)
    progress(PCT_CLEARED, "Removing the Apps list entry...")
    unregister()
    progress(PCT_REGISTRY, "Removing files...")
    shutil.rmtree(target, ignore_errors=True)
    if remove_settings:
        progress(PCT_DESKTOP, "Removing your printer list and settings...")
        shutil.rmtree(user_config_dir(), ignore_errors=True)
    progress(PCT_DONE, "Done.")
