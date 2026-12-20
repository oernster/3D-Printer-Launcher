"""A licence text shown under a line saying whose it is.

The launcher's View licence and the setup program's Licence button both
open it.
"""

from __future__ import annotations

import pathlib

from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from auto_scroller import AutoScroller

LICENCE_HEIGHT_PX = 640
MISSING_TEXT = "The licence text could not be found."
SIDES = 2  # a frame or a margin is paid on the left and again on the right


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
        # The licence reads itself. It is a QTextBrowser, never a
        # QPlainTextEdit, whose line-counted scrollbar would race the pace.
        self.scroller = AutoScroller(self.body)
        layout.addWidget(self.body, 1)
        row = QHBoxLayout()
        row.addStretch()
        close = QPushButton("Close", self)
        close.setObjectName("Primary")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        layout.addLayout(row)
        self.resize(self._fitting_width(), LICENCE_HEIGHT_PX)

    def _fitting_width(self) -> int:
        """As wide as the licence's longest line and no wider.

        The licence is set as fixed-width text broken into lines of its own,
        so its longest line decides the width; a fixed width left a wide empty
        band to the right of the text. The note above wraps to whatever this
        gives. Measured after polishing, since the font comes from the
        stylesheet.
        """
        self.body.ensurePolished()
        metrics = QFontMetrics(self.body.font())
        text = self.body.toPlainText().splitlines() or [""]
        longest = max(metrics.horizontalAdvance(line) for line in text)
        margins = self.layout().contentsMargins()
        return (
            longest
            + SIDES * round(self.body.document().documentMargin())
            + SIDES * self.body.frameWidth()
            + self.body.verticalScrollBar().sizeHint().width()
            + margins.left()
            + margins.right()
        )
