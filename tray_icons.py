"""Picture buttons for the trays, every one sized by the same painted height.

Ported from ClearBudget's `icon_buttons`, which measured why each step is here.

The crop matters more than it looks. Every source canvas carries its own
transparent margin and no two leave the same one, so fitting the raw canvas
would size each icon by however much empty space happens to surround it.
Cropping to the artwork first is what puts a row of different pictures on one
footing; matching on HEIGHT while following on WIDTH is what keeps them on one
baseline whatever their aspect.

The sources are full-size masters, cropped and scaled here at runtime rather
than shipped pre-scaled, so the one file is the only copy of each picture.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import QFrame, QPushButton

from styles import asset_path

# Object names the stylesheet dresses the tray pieces by.
TRAY_BUTTON = "TrayButton"
TRAY_SEPARATOR = "TraySeparator"

# The tray buttons' chrome: padding plus border on each side, as styled for
# QPushButton#TrayButton in styles.py. Added to the glyph it gives the button
# its fixed size, which is what stops Qt's push-button minimum width making an
# icon-sized control eighty-odd pixels wide.
TRAY_BUTTON_CHROME_PX = 8

# Every tray picture paints this multiple of a styled push button's height,
# ClearBudget's figure: the tray is the heaviest band on the window, so its
# pictures read slightly larger than the text buttons elsewhere.
TRAY_GLYPH_SCALE = 1.35

# Below this alpha a pixel counts as the canvas, not the artwork; the alpha
# sits in the top byte of an ARGB32 pixel.
OPAQUE_ALPHA = 1
ALPHA_SHIFT = 24
ALPHA_MASK = 0xFF

# Built pixmaps keyed by (file name, height). Decoding and scaling a master of
# over a megapixel is worth a noticeable fraction of a second, so each picture
# is built once per height. A dict rather than functools.cache at import time,
# because a QPixmap needs a QApplication alive.
_PIXMAP_CACHE: dict[tuple[str, int], QPixmap | None] = {}


def tray_glyph_height(reference: QPushButton) -> int:
    """The height every tray picture is painted at, from a styled button.

    Measured from a real button wearing the window's stylesheet rather than
    written as a pixel figure, so the tray follows the type and the display
    scale the rest of the window uses.
    """
    reference.ensurePolished()
    return max(1, round(reference.sizeHint().height() * TRAY_GLYPH_SCALE))


def opaque_bounding_rect(image: QImage) -> QRect:
    """The box around every pixel of `image` that is not transparent."""
    image = image.convertToFormat(QImage.Format.Format_ARGB32)
    width, height = image.width(), image.height()

    def opaque(x: int, y: int) -> bool:
        # The alpha channel is the top byte of an ARGB32 pixel.
        return (image.pixel(x, y) >> ALPHA_SHIFT) & ALPHA_MASK >= OPAQUE_ALPHA

    def row_has_content(y: int) -> bool:
        return any(opaque(x, y) for x in range(width))

    def col_has_content(x: int) -> bool:
        return any(opaque(x, y) for y in range(height))

    rows = [y for y in range(height) if row_has_content(y)]
    if not rows:
        return QRect()
    cols = [x for x in range(width) if col_has_content(x)]
    return QRect(cols[0], rows[0], cols[-1] - cols[0] + 1, rows[-1] - rows[0] + 1)


def image_pixmap(name: str, height_px: int) -> QPixmap | None:
    """The asset `name` cropped to its artwork and painted `height_px` tall.

    None rather than a placeholder when the file is absent or unreadable: a
    missing picture costs a control its looks, never its purpose.
    """
    key = (name, height_px)
    if key not in _PIXMAP_CACHE:
        _PIXMAP_CACHE[key] = _build_pixmap(asset_path(name), height_px)
    return _PIXMAP_CACHE[key]


def _build_pixmap(path: Path, height_px: int) -> QPixmap | None:
    """The uncached work: read, crop and scale. None when there is nothing."""
    if not path.is_file():
        return None
    image = QImage(str(path))
    if image.isNull():
        return None
    box = opaque_bounding_rect(image)
    if box.isEmpty():
        return None
    return QPixmap.fromImage(image.copy(box)).scaledToHeight(
        max(1, height_px), Qt.TransformationMode.SmoothTransformation
    )


def apply_image_face(
    button: QPushButton, name: str, tooltip: str, glyph_height: int
) -> None:
    """Dress `button` with the picture `name` and its hover text.

    Applied rather than built, because a button whose face changes under it
    (the theme toggle) must keep its identity: rebuilding it would cost its
    signal connection and its place in the tray.

    Falls back to the tooltip as TEXT when the artwork cannot be resolved, so
    a missing asset leaves the control reachable and named.
    """
    button.setToolTip(tooltip)
    pixmap = image_pixmap(name, glyph_height)
    if pixmap is None:
        button.setIcon(QIcon())
        button.setText(tooltip)
        # Sized to the words, so a face that held a picture before cannot
        # clip them.
        button.setFixedSize(button.sizeHint())
        return
    button.setText("")
    button.setIcon(QIcon(pixmap))
    button.setIconSize(pixmap.size())
    # Never narrower than tall: a narrow picture keeps a square button rather
    # than becoming a slot, so the row still reads as a row of icons.
    side = max(pixmap.width(), glyph_height)
    button.setFixedSize(
        side + TRAY_BUTTON_CHROME_PX, glyph_height + TRAY_BUTTON_CHROME_PX
    )


def tray_button(name: str, tooltip: str, glyph_height: int) -> QPushButton:
    """A tray button carrying the picture `name`, sized like its neighbours."""
    button = QPushButton()
    button.setObjectName(TRAY_BUTTON)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    apply_image_face(button, name, tooltip, glyph_height)
    return button


def tray_separator(glyph_height: int) -> QFrame:
    """A themed vertical rule dividing one group of tray buttons from the next."""
    separator = QFrame()
    separator.setObjectName(TRAY_SEPARATOR)
    separator.setFrameShape(QFrame.Shape.VLine)
    separator.setFixedHeight(glyph_height)
    return separator
