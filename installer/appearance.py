"""Switching the setup program between the two palettes.

The toggle wears the launcher's own sun and moon and shows the appearance it
would switch TO, so the sun shows while setup is dark. Repainting and
re-facing the toggle happen in one function: a repaint that left the toggle
showing the mode just departed would invite a second press.
"""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QPushButton

from installer import theme
from styles import DARK_GLYPH, LIGHT, LIGHT_GLYPH


def toggle_glyph(mode: str) -> str:
    """The artwork for the appearance the toggle would switch to."""
    return LIGHT_GLYPH if theme.next_mode(mode) == LIGHT else DARK_GLYPH


def apply(mode: str, button: QPushButton) -> None:
    """Repaint the whole setup program, then re-face its toggle."""
    button.setText(toggle_glyph(mode))
    button.setToolTip(f"Switch to the {theme.next_mode(mode)} appearance")
    application = QApplication.instance()
    if application is not None:
        application.setStyleSheet(theme.installer_stylesheet(mode))
