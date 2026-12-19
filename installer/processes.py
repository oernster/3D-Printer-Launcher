"""The system's process table, read through Toolhelp.

One home for two callers: running.py looks for whatever holds the install's
files open before setup touches them; launching.py looks for the window of
the launcher it has just started. Off Windows and on any failure alike, the table
reads as empty, which leaves each caller with its plainer answer.
"""

from __future__ import annotations

import ctypes
import pathlib
import sys
from dataclasses import dataclass

TH32CS_SNAPPROCESS = 0x00000002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
MAX_PATH = 260
# Long enough for any path Windows will hand back with long paths enabled.
LONG_PATH = 32767
ON_WINDOWS = sys.platform == "win32"


@dataclass(frozen=True, slots=True)
class Process:
    """One row of the process table: who it is, who started it, its image."""

    pid: int
    parent: int
    name: str


def _kernel32():
    """A private handle on kernel32 with its prototypes declared.

    Declared on a private instance rather than on `ctypes.windll`, so nothing
    else in the process inherits these signatures. HANDLE results are typed
    so a 64-bit handle is never cut down to an int.
    """
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    for walk in (kernel.Process32First, kernel.Process32Next):
        walk.argtypes = (wintypes.HANDLE, ctypes.c_void_p)
        walk.restype = wintypes.BOOL
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    )
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    return kernel


def _entry_type():
    """Toolhelp's PROCESSENTRY32 layout, built only where wintypes exists."""
    from ctypes import wintypes

    class ProcessEntry(ctypes.Structure):
        _fields_ = (
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_char * MAX_PATH),
        )

    return ProcessEntry


def table() -> tuple[Process, ...]:
    """Every live process at one instant; empty when it cannot be read."""
    if not ON_WINDOWS:
        return ()
    kernel = _kernel32()
    snapshot = kernel.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    invalid = ctypes.c_void_p(-1).value
    if not snapshot or snapshot == invalid:
        return ()
    entry = _entry_type()()
    entry.dwSize = ctypes.sizeof(entry)
    found: list[Process] = []
    try:
        more = kernel.Process32First(snapshot, ctypes.byref(entry))
        while more:
            name = entry.szExeFile.decode("mbcs", errors="replace")
            found.append(
                Process(int(entry.th32ProcessID), int(entry.th32ParentProcessID), name)
            )
            more = kernel.Process32Next(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    return tuple(found)


def image_path(pid: int) -> pathlib.Path | None:
    """The full path of a process's executable; None when it cannot be asked."""
    if not ON_WINDOWS:
        return None
    from ctypes import wintypes

    kernel = _kernel32()
    handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        buffer = ctypes.create_unicode_buffer(LONG_PATH)
        size = wintypes.DWORD(LONG_PATH)
        if not kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return pathlib.Path(buffer.value)
    finally:
        kernel.CloseHandle(handle)


def family(root: int, parents: dict[int, int]) -> set[int]:
    """A process and everything descended from it, given who parented whom.

    A process table is a forest read at one instant; a pid can be reused, so a
    cycle is possible rather than unthinkable: each pid is visited once.
    """
    children: dict[int, list[int]] = {}
    for child, parent in parents.items():
        children.setdefault(parent, []).append(child)
    seen = {root}
    pending = [root]
    while pending:
        for child in children.get(pending.pop(), ()):
            if child not in seen:
                seen.add(child)
                pending.append(child)
    return seen


def is_inside(base: pathlib.Path, candidate: pathlib.Path) -> bool:
    """True when a path stays within a directory once resolved."""
    try:
        candidate.resolve().relative_to(base.resolve())
    except ValueError:
        return False
    return True
