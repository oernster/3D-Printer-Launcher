"""What is already on this machine, read once before anything is drawn.

A setup program that opens every box ticked whatever is there offers a user who
deliberately deleted a desktop shortcut the shortcut again, as though they had
asked for it. The boxes say what is true instead; the reading is taken once
and passed around, so no two screens can disagree about it.
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass

from installer import paths
from installer.registry import read_registered
from version import EXE_NAME


@dataclass(frozen=True, slots=True)
class Existing:
    """What the machine already holds, at the moment setup started."""

    version: str
    location: pathlib.Path
    desktop: bool
    start_menu: bool

    @property
    def installed(self) -> bool:
        """Whether there is an install to talk about at all."""
        return bool(self.version)

    @property
    def executable(self) -> pathlib.Path:
        """The installed launcher, wherever the Apps list says it is."""
        return self.location / EXE_NAME


def look() -> Existing:
    """Read the registry and the shortcut folders as they stand."""
    recorded = read_registered()
    location = pathlib.Path(
        recorded.get("InstallLocation", str(paths.default_target()))
    )
    desktop, start_menu = paths.shortcut_paths()
    return Existing(
        version=recorded.get("DisplayVersion", ""),
        location=location,
        desktop=desktop.exists(),
        start_menu=start_menu.exists(),
    )
