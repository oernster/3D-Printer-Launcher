"""Finding whatever holds the install's files open, then ending it.

Two kinds of process hold them. The launcher holds its own executable. The
helper tools it started hold the private runtime's python.exe and its DLLs;
they outlive a launcher that is ended by force, because Windows does not
end a process's children with it. Both are asked about BEFORE any file is
touched, so an update never stops halfway over a locked file.

The launcher is found by its image name. The tools are found by WHERE their
executable lives, inside this install's runtime folder, never by the name
python.exe: that name would match every other Python on the machine.

The process TREE is never touched. A tree kill decides descent from recorded
parent process ids, which churn on a machine where the launcher has been
started and killed repeatedly, so setup could be recorded as a descendant and
end itself.
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import time

from app_spec import RUNTIME_DIR_NAME, RUNTIME_PYTHON_NAME
from installer import processes
from version import EXE_NAME

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LIST_TIMEOUT_S = 5.0
CLOSE_TIMEOUT_S = 10.0
POLL_STEP_S = 0.2


def tasklist_arguments() -> list[str]:
    """The command that asks Windows whether the launcher is open."""
    return ["tasklist", "/fi", f"imagename eq {EXE_NAME}", "/nh"]


def taskkill_arguments() -> list[str]:
    """The command that ends every launcher by name.

    `/f` stays, because a polite close would let the launcher keep its files.
    `/t` must NEVER appear: see the module docstring.
    """
    return ["taskkill", "/f", "/im", EXE_NAME]


def end_pid_arguments(pid: int) -> list[str]:
    """The command that ends one helper tool by its process id; again no `/t`."""
    return ["taskkill", "/f", "/pid", str(pid)]


def _run(arguments: list[str], timeout: float) -> str:
    """Run one console command with no window of its own; its output, else ''."""
    try:
        result = subprocess.run(  # noqa: S603 - fixed commands, no shell
            arguments,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout


def names_a_process(output: str) -> bool:
    """True when tasklist's output actually names the executable.

    With no match tasklist prints an information line rather than nothing, so
    the executable's own name is what is looked for.
    """
    return EXE_NAME.lower() in output.lower()


def launcher_running() -> bool:
    """Whether the launcher is open. An unanswerable question is 'no'."""
    return names_a_process(_run(tasklist_arguments(), LIST_TIMEOUT_S))


def occupants(folder: pathlib.Path) -> tuple[int, ...]:
    """Every python.exe whose executable lives inside `folder`.

    Setup's own process is left out whatever it is. It never runs from a
    runtime folder; even so, a rule that could end setup is not left to chance.
    """
    own = os.getpid()
    found = []
    for process in processes.table():
        if process.pid == own or process.name.lower() != RUNTIME_PYTHON_NAME:
            continue
        image = processes.image_path(process.pid)
        if image is not None and processes.is_inside(folder, image):
            found.append(process.pid)
    return tuple(found)


def runtime_folder(target: pathlib.Path) -> pathlib.Path:
    """The install's private runtime, where the helper tools run from."""
    return target / RUNTIME_DIR_NAME


def is_running(target: pathlib.Path) -> bool:
    """Whether the launcher or any tool it started still holds the install."""
    return launcher_running() or bool(occupants(runtime_folder(target)))


def close(target: pathlib.Path, now: float | None = None) -> bool:
    """End the launcher and its tools, then wait for the files to be free.

    Returns whether they are gone. The clock is injectable so a test can drive
    the timeout without waiting on one.
    """
    _run(taskkill_arguments(), LIST_TIMEOUT_S)
    for pid in occupants(runtime_folder(target)):
        _run(end_pid_arguments(pid), LIST_TIMEOUT_S)
    started = time.monotonic() if now is None else now
    while is_running(target):
        if time.monotonic() - started > CLOSE_TIMEOUT_S:
            return False
        time.sleep(POLL_STEP_S)
    return True
