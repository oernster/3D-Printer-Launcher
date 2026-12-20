"""The setup program's look: the house shell over the launcher's own palette.

Translated from the house setup program's stylesheet (Stellody's), so the
geometry and the type scale are the house ones. Only the colours are the
launcher's, read from the same THEMES table its window uses, which keeps every
colour value in one home. The two fills the house shell needs that the
launcher has no name for (a selection and a soft danger) are derived from its
accent and its error colour by transparency, never written as new values.

The ring model is the house one and it is not the launcher's: no ring at rest,
a green ring while an enabled control is hovered or focused and a permanent
red ring while a control is disabled. So this is a stylesheet in its own right
rather than a layer over the launcher's.
"""

from __future__ import annotations

from dataclasses import dataclass

from styles import DARK, LIGHT, THEMES

WINDOW_WIDTH_PX = 850
WINDOW_HEIGHT_PX = 770
MARK_PX = 126
TOGGLE_PX = 74
TOGGLE_GLYPH_PX = 34
TOGGLE_ICON_PX = 55
CHECK_PX = 24
TRACK_PX = 9
RING_PX = 2

SHELL_MARGIN_SIDE_PX = 26
SHELL_MARGIN_TOP_PX = 22
SHELL_MARGIN_BOTTOM_PX = 18
HEADER_GAP_PX = 13
HEADER_PAD_PX = 15
FOOTER_GAP_PX = 9
OPTION_GAP_PX = 10
OPTION_SPACING_PX = 11

BASE_FONT_PX = 18
FLOW_FONT_PX = 22
TITLE_FONT_PX = 32
SUB_FONT_PX = 18
HEADING_FONT_PX = 28
INFO_FONT_PX = 16
HINT_FONT_PX = 15
STATUS_FONT_PX = 16
VERDICT_FONT_PX = 44
LICENCE_FONT_PX = 13

GLOW_ALPHA = 0.11
GLOW_CENTRE = -0.08
GLOW_RADIUS = 0.9
GLOW_EDGE = 0.7
SELECTION_ALPHA = 0.18
DANGER_SOFT_ALPHA = 0.16
HEX_PAIRS = ((1, 3), (3, 5), (5, 7))


@dataclass(frozen=True, slots=True)
class Colours:
    """The colours the house shell paints with, for one appearance."""

    window: str
    text: str
    text_muted: str
    accent: str
    surface: str
    surface_alt: str
    border: str
    ring: str
    danger: str
    danger_soft: str
    disabled_text: str
    disabled_surface: str
    selection: str


def _channels(colour: str) -> tuple[int, ...]:
    """The red, green and blue of one `#rrggbb` colour."""
    return tuple(int(colour[start:end], 16) for start, end in HEX_PAIRS)


def tinted(colour: str, alpha: float) -> str:
    """One `#rrggbb` palette colour at a given transparency."""
    red, green, blue = _channels(colour)
    return f"rgba({red}, {green}, {blue}, {alpha})"


def blended(colour: str, base: str, share: float) -> str:
    """`colour` mixed into `base` at `share`, as a solid `#rrggbb`.

    The window's own glow is solid rather than a transparency: the top-level
    window has nothing painted under it, so a translucent stop was measured
    compositing over Qt's default light background, a white cloud in place of
    a faint tint of the accent.
    """
    mixed = (
        round(top * share + bottom * (1 - share))
        for top, bottom in zip(_channels(colour), _channels(base), strict=True)
    )
    return "#" + "".join(f"{channel:02X}" for channel in mixed)


def colours_for(mode: str) -> Colours:
    """The launcher's palette for one appearance, named as the shell needs it.

    The ring is the launcher's own "running" green: green is what the house
    ring is; the accent is never a ring, because it carries identity.
    """
    table = THEMES[mode]
    return Colours(
        window=table["bg"],
        text=table["text"],
        text_muted=table["text_muted"],
        accent=table["grad_a"],
        surface=table["card"],
        surface_alt=table["btn"],
        border=table["border"],
        ring=table["ok"],
        danger=table["error"],
        danger_soft=tinted(table["error"], DANGER_SOFT_ALPHA),
        disabled_text=table["text_muted"],
        disabled_surface=table["btn_disabled"],
        selection=tinted(table["grad_a"], SELECTION_ALPHA),
    )


def next_mode(mode: str) -> str:
    """The appearance the toggle switches to."""
    return LIGHT if mode == DARK else DARK


def installer_stylesheet(mode: str) -> str:
    """The whole setup program stylesheet for one appearance."""
    colour = colours_for(mode)
    glow = blended(colour.accent, colour.window, GLOW_ALPHA)
    return f"""
    QWidget {{
        background: {colour.window};
        color: {colour.text};
        font-family: 'Segoe UI';
        font-size: {BASE_FONT_PX}px;
    }}
    /* The glow belongs to the window, so everything drawn over it says so
       rather than painting the flat colour back on top of it. */
    QWidget#Shell {{
        background: qradialgradient(
            cx: 0.5, cy: {GLOW_CENTRE}, radius: {GLOW_RADIUS},
            fx: 0.5, fy: {GLOW_CENTRE},
            stop: 0 {glow}, stop: {GLOW_EDGE} {colour.window}
        );
    }}
    QWidget#Pane, QWidget#Body, QWidget#Footer, QLabel, QCheckBox {{
        background: transparent;
    }}
    QLabel#FlowFrom {{ font-size: {FLOW_FONT_PX}px; color: {colour.text_muted}; }}
    QLabel#FlowArrow {{ font-size: {FLOW_FONT_PX}px; color: {colour.accent}; }}
    QLabel#FlowTo {{ font-size: {FLOW_FONT_PX}px; font-weight: 700; }}
    QLabel#HeaderTitle {{ font-size: {TITLE_FONT_PX}px; font-weight: 700; }}
    QLabel#HeaderSub {{ font-size: {SUB_FONT_PX}px; color: {colour.text_muted}; }}
    QLabel#Heading {{ font-size: {HEADING_FONT_PX}px; font-weight: 700; }}
    QLabel#Lead {{ color: {colour.text_muted}; }}
    QLabel#Hint {{ font-size: {HINT_FONT_PX}px; color: {colour.text_muted}; }}
    QLabel#Status {{ font-size: {STATUS_FONT_PX}px; color: {colour.text_muted}; }}
    QLabel#Verdict {{ font-size: {VERDICT_FONT_PX}px; }}
    QLabel#InfoBox {{
        background: {colour.surface};
        border: 1px solid {colour.border};
        border-radius: 9px;
        padding: 13px 16px;
        font-size: {INFO_FONT_PX}px;
        color: {colour.text_muted};
    }}
    QFrame#Rule {{ background: {colour.border}; border: none; }}
    QCheckBox {{
        spacing: {OPTION_GAP_PX}px;
        border: {RING_PX}px solid transparent;
        border-radius: 8px;
        padding: 5px 7px;
    }}
    QCheckBox:enabled:hover, QCheckBox:enabled:focus {{
        border-color: {colour.ring};
    }}
    QCheckBox:disabled {{
        border-color: {colour.danger};
        color: {colour.disabled_text};
    }}
    QCheckBox::indicator {{
        width: {CHECK_PX}px;
        height: {CHECK_PX}px;
        border: 1px solid {colour.border};
        border-radius: 5px;
        background: {colour.surface};
    }}
    QCheckBox::indicator:checked {{
        background: {colour.accent};
        border-color: {colour.accent};
    }}
    QCheckBox::indicator:disabled {{ background: {colour.disabled_surface}; }}
    QPushButton {{
        background: {colour.surface_alt};
        color: {colour.text};
        border: {RING_PX}px solid transparent;
        border-radius: 9px;
        padding: 11px 22px;
        font-weight: 600;
    }}
    QPushButton:enabled:hover, QPushButton:enabled:focus {{
        border-color: {colour.ring};
    }}
    QPushButton:disabled {{
        border-color: {colour.danger};
        color: {colour.disabled_text};
    }}
    QPushButton#Primary {{
        background: {colour.selection};
        color: {colour.accent};
    }}
    QPushButton#Primary:enabled:hover, QPushButton#Primary:enabled:focus {{
        border-color: {colour.ring};
    }}
    QPushButton#Danger {{
        background: {colour.danger_soft};
        color: {colour.danger};
    }}
    QPushButton#Danger:enabled:hover, QPushButton#Danger:enabled:focus {{
        border-color: {colour.ring};
    }}
    QPushButton#ThemeToggle, QPushButton#LicenceButton {{
        background: {colour.surface_alt};
        border-radius: 12px;
        padding: 0px;
        font-size: {TOGGLE_GLYPH_PX}px;
        min-width: {TOGGLE_PX}px;
        max-width: {TOGGLE_PX}px;
        min-height: {TOGGLE_PX}px;
        max-height: {TOGGLE_PX}px;
    }}
    QPushButton#ThemeToggle:enabled:hover, QPushButton#ThemeToggle:enabled:focus,
    QPushButton#LicenceButton:enabled:hover,
    QPushButton#LicenceButton:enabled:focus {{
        border-color: {colour.ring};
    }}
    QProgressBar {{
        background: {colour.surface_alt};
        border: 1px solid {colour.border};
        border-radius: 5px;
        max-height: {TRACK_PX}px;
        min-height: {TRACK_PX}px;
        text-align: center;
        color: transparent;
    }}
    QProgressBar::chunk {{ background: {colour.accent}; border-radius: 4px; }}
    QTextBrowser {{
        background: {colour.surface};
        border: 1px solid {colour.border};
        border-radius: 9px;
        color: {colour.text};
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: {LICENCE_FONT_PX}px;
    }}
    QDialog {{ background: {colour.window}; }}
    """
