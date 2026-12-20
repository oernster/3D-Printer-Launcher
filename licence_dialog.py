"""A licence text shown under a line saying whose it is.

The launcher's View licence and the setup program's Licence button both
open it. It is a reading dialog whose text comes from a file.
"""

from __future__ import annotations

import pathlib

from PySide6.QtWidgets import QWidget

from reading_dialog import ReadingDialog

LICENCE_HEIGHT_PX = 640
MISSING_TEXT = "The licence text could not be found."


def licence_text(path: pathlib.Path | None) -> str:
    """The licence as written; a plain statement when the file is absent."""
    if path is None:
        return MISSING_TEXT
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return MISSING_TEXT


class LicenceDialog(ReadingDialog):
    """One licence file under a note, with Close as its only action."""

    def __init__(
        self, title: str, path: pathlib.Path | None, note: str, parent: QWidget
    ) -> None:
        super().__init__(title, licence_text(path), note, LICENCE_HEIGHT_PX, parent)
