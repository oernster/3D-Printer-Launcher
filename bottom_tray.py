"""The strip along the foot of the window, holding the donate button.

The button belongs to nothing else on screen, so it sits at the far left where
nothing else is reached by accident, with the rest of the strip left empty
after it.

The strip is a subordinate band rather than a second header: its picture is
three quarters of the top tray's, derived from that height rather than written
as a fresh number, so the two cannot drift apart and the artwork stays large
enough to read. Its buttons are tray buttons, so they match the top tray by
construction.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from top_tray import TRAY_EDGE_PX, TRAY_SPACING_PX
from tray_icons import tray_button

BOTTOM_TRAY = "BottomTray"
DONATE_ICON = "donate.png"

# The picture never says it leaves the launcher, so the hover text does.
DONATE_TOOLTIP = "Buy the author a drink (opens your browser)"

# The footer's picture as a share of the top tray's: Stellody's subordinate
# strip, smaller than the header without the artwork becoming hard to read.
FOOTER_GLYPH_SHARE = 3 / 4

# The strip's own breathing room above and below, smaller than the top tray's
# to match its smaller pictures.
FOOTER_VERTICAL_PX = 3


def footer_glyph_height(tray_glyph_height: int) -> int:
    """The footer picture's height, derived from the top tray's."""
    return round(tray_glyph_height * FOOTER_GLYPH_SHARE)


class BottomTray(QWidget):
    """The foot of the window: donate first, then nothing."""

    def __init__(
        self,
        open_donation: Callable[[], None],
        tray_glyph_height: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(BOTTOM_TRAY)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # A container is never a stop, so it is said rather than assumed.
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.donate_button: QPushButton = tray_button(
            DONATE_ICON, DONATE_TOOLTIP, footer_glyph_height(tray_glyph_height)
        )
        self.donate_button.clicked.connect(open_donation)

        row = QHBoxLayout(self)
        row.setContentsMargins(
            TRAY_EDGE_PX, FOOTER_VERTICAL_PX, TRAY_EDGE_PX, FOOTER_VERTICAL_PX
        )
        row.setSpacing(TRAY_SPACING_PX)
        row.addWidget(self.donate_button)
        row.addStretch(1)
