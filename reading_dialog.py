"""A text that reads itself, under a line saying what it is, with Close below.

The licence (in the launcher and the setup program) and About both open one.
The text sits in a QTextBrowser with the house auto-scroller on it, so anything
taller than the box holds still, then reads itself down gently, rewinds and
repeats; a reader who scrolls, clicks or types takes over at once.
"""

from __future__ import annotations

from PySide6.QtGui import QFontMetrics, QShowEvent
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

SIDES = 2  # a frame or a margin is paid on the left and again on the right


class ReadingDialog(QDialog):
    """One text under a note, with Close as its only action."""

    def __init__(
        self, title: str, text: str, note: str, height_px: int, parent: QWidget
    ) -> None:
        super().__init__(parent)
        self._visible_lines: int | None = None
        self.setWindowTitle(title)
        layout = QVBoxLayout(self)
        self.note = QLabel(note, self)
        self.note.setObjectName("Lead")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.body = QTextBrowser(self)
        self.body.setLineWrapMode(QTextBrowser.LineWrapMode.WidgetWidth)
        self.body.setPlainText(text)
        # The text reads itself. It is a QTextBrowser, never a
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
        self.resize(self._fitting_width(), height_px)

    def show_lines(self, count: int) -> None:
        """Size the box to show `count` lines of the text, in its own type.

        A height in pixels holds a different number of lines under each font,
        so a box meant to be shorter than its text is sized in lines instead.
        Applied as the dialog appears: measured, the layout has not run before
        then, so the text's box reads the same small height whatever the size.
        """
        self._visible_lines = count

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self._visible_lines is None:
            return
        document = self.body.document()
        spacing = QFontMetrics(document.defaultFont()).lineSpacing()
        wanted = self._visible_lines * spacing + SIDES * round(
            document.documentMargin()
        )
        self.resize(
            self.width(), self.height() + wanted - self.body.viewport().height()
        )

    def _fitting_width(self) -> int:
        """As wide as the text's longest line and no wider.

        The text is broken into lines of its own, so its longest line decides
        the width; a fixed width left a wide empty band to the right of it.
        The note above wraps to whatever this gives. Measured after polishing,
        since the font comes from the stylesheet.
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
