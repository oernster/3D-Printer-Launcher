"""Starting what setup has just written, then getting out of its way.

Setup's job is done once the launcher is running, so the same tick that starts
it also closes setup: a spent installer left on screen asks for a second
dismissal that says nothing.

The order matters. A window that arrives AFTER the program that launched it
has gone is denied the foreground by Windows and only flashes on the taskbar,
so setup stays until the new window is up, fronts it and closes then.

The window is not owned by the process setup started. The launcher is a
onefile build: a bootstrap that unpacks itself and runs the real program as a
child, so every process descended from the one started counts as the launcher.
"""

from __future__ import annotations

import ctypes
import pathlib
import subprocess

from installer import processes

# How long setup waits for the window before closing anyway. A missed
# foreground is a smaller fault than a setup program that will not go, so this
# is the worst case a user could see setup linger for, not a target.
FOREGROUND_WAIT_S = 5.0
FOREGROUND_POLL_MS = 200

# The values are Windows' own; subprocess only names the first two.
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
DETACHED = (
    getattr(subprocess, "DETACHED_PROCESS", 0)
    | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    | CREATE_BREAKAWAY_FROM_JOB
)


def launch(executable: pathlib.Path) -> subprocess.Popen | None:
    """Start the launcher on its own; None when it would not start at all.

    Detached and broken out of any job setup belongs to, so it outlives setup,
    which closes seconds later. A job that forbids breaking out refuses the
    flag rather than ignoring it, so a plain start is tried after it.
    """
    for flags in (DETACHED, 0):
        try:
            return subprocess.Popen(  # noqa: S603 - the exe setup just wrote
                [str(executable)], cwd=str(executable.parent), creationflags=flags
            )
        except OSError:
            continue
    return None


def front(pid: int) -> bool:
    """Bring the started launcher's first visible window forward.

    False when it has none yet. Called on a timer, so a false answer means
    "not yet" as often as it means "never": the caller decides when to stop.
    """
    try:
        user32 = ctypes.windll.user32
        from ctypes import wintypes
    except (AttributeError, OSError, ImportError):
        return False
    parents = {row.pid: row.parent for row in processes.table()}
    ours = processes.family(pid, parents)
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _on_window(handle, _extra):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value in ours and user32.IsWindowVisible(handle):
            found.append(handle)
            return False
        return True

    user32.EnumWindows(_on_window, 0)
    if not found:
        return False
    user32.SetForegroundWindow(found[0])
    return True
