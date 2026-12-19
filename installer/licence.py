"""The licence the setup program carries, shown with a line saying whose it is."""

from __future__ import annotations

import pathlib

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

LICENCE_WIDTH_PX = 720
LICENCE_HEIGHT_PX = 640
MISSING_TEXT = "The licence text is missing from this setup file."


def licence_text(path: pathlib.Path | None) -> str:
    """The licence as written; a plain statement when the file is absent."""
    if path is None:
        return MISSING_TEXT
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return MISSING_TEXT


class LicenceDialog(QDialog):
    """One licence text under a note, with Close as its only action."""

    def __init__(
        self, title: str, path: pathlib.Path | None, note: str, parent: QWidget
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        layout = QVBoxLayout(self)
        self.note = QLabel(note, self)
        self.note.setObjectName("Lead")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.body = QTextBrowser(self)
        self.body.setLineWrapMode(QTextBrowser.LineWrapMode.WidgetWidth)
        self.body.setPlainText(licence_text(path))
        layout.addWidget(self.body, 1)
        row = QHBoxLayout()
        row.addStretch()
        close = QPushButton("Close", self)
        close.setObjectName("Primary")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        layout.addLayout(row)
        self.resize(LICENCE_WIDTH_PX, LICENCE_HEIGHT_PX)
