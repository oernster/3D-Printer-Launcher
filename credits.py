"""The open source works 3D Printer Launcher is built with, for Help > About.

The launcher itself loads only PySide6 on top of Python (measured by importing
main.py and listing the third-party modules that load); the helper tools it
starts run from source with their own imports, so they are credited apart.
Each licence was read from the package's own metadata.
"""

from __future__ import annotations

_LAUNCHER_CREDITS = (
    "Python - PSF Licence",
    "PySide6 (Qt for Python) - LGPL-3.0",
    "Nuitka - AGPL-3.0 with the Runtime Library Exception (packaging)",
)

_HELPER_TOOL_CREDITS = (
    "Flask - BSD-3-Clause",
    "Waitress - Zope Public License 2.1",
    "aiohttp - Apache-2.0 and MIT",
    "paramiko - LGPL-2.1",
)

OPEN_SOURCE_CREDITS = (
    "\n".join(_LAUNCHER_CREDITS)
    + "\n\nThe helper tools it starts also use:\n"
    + "\n".join(_HELPER_TOOL_CREDITS)
)
