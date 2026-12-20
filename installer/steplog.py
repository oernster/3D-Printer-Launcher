"""A plain record of what the setup program did, in order.

The worst installer failures are the ones that never raise, so every step is
written down and flushed as it happens rather than at the end.
"""

from __future__ import annotations

import contextlib
import pathlib
import tempfile

from version import EXE_NAME

# Named after the exe so the log is found under the name the user knows.
LOG_NAME = f"{pathlib.PurePath(EXE_NAME).stem.lower()}-setup.log"


class StepLog:
    """A plain record of what the setup program did, in order."""

    def __init__(self, folder: pathlib.Path | None = None) -> None:
        base = pathlib.Path(tempfile.gettempdir()) if folder is None else folder
        self.path = base / LOG_NAME
        self.lines: list[str] = []

    def write(self, message: str) -> None:
        """Record one step and flush it, so a crash still leaves the trail."""
        self.lines.append(message)
        # A log that cannot be written must never be what stops the install.
        with contextlib.suppress(OSError):
            self.path.write_text("\n".join(self.lines), encoding="utf-8")
