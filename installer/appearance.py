"""Switching the setup program between the two palettes.

The toggle wears the launcher's own sun and moon artwork and shows the
appearance it would switch TO, so the sun shows while setup is dark.
Repainting and re-facing the toggle happen in one function: a repaint that left
the toggle showing the mode just departed would invite a second press.
"""

from __future__ import annotations

import pathlib

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QPushButton

from installer import paths, theme
from styles import DARK_GLYPH, LIGHT, LIGHT_GLYPH


def toggle_asset(mode: str) -> pathlib.PurePath:
    """The artwork for the appearance the toggle would switch to."""
    if theme.next_mode(mode) == LIGHT:
        return paths.LIGHT_MODE_ASSET
    return paths.DARK_MODE_ASSET


def toggle_glyph(mode: str) -> str:
    """The stand-in for that artwork, should it be missing from this build."""
    return LIGHT_GLYPH if theme.next_mode(mode) == LIGHT else DARK_GLYPH


def face(mode: str, button: QPushButton) -> None:
    """Show the arriving appearance's artwork; its glyph when the art is absent."""
    artwork = paths.bundled(toggle_asset(mode))
    if artwork is None:
        button.setIcon(QIcon())
        button.setText(toggle_glyph(mode))
    else:
        button.setIcon(QIcon(str(artwork)))
        button.setText("")


def wear_licence(button: QPushButton, label: str) -> None:
    """Give the Licence button the launcher's licence picture.

    It matches the toggle beside it, which wears a picture too. The label
    stands in should the picture be missing from this build; it names the
    button on hover either way.
    """
    artwork = paths.bundled(paths.LICENCE_IMAGE_ASSET)
    button.setToolTip(label)
    if artwork is None:
        button.setIcon(QIcon())
        button.setText(label)
    else:
        button.setIcon(QIcon(str(artwork)))
        button.setText("")


def apply(mode: str, button: QPushButton) -> None:
    """Repaint the whole setup program, then re-face its toggle."""
    face(mode, button)
    button.setToolTip(f"Switch to the {theme.next_mode(mode)} appearance")
    application = QApplication.instance()
    if application is not None:
        application.setStyleSheet(theme.installer_stylesheet(mode))
