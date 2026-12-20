"""How it works: what the window's pictures mean and what no screen can say.

Ported from ClearBudget's How It Works. Two jobs, in this order. It NAMES the
furniture, each entry led by the very picture the tray draws, cropped and
sized exactly as the tray paints it, so pictures that replaced text buttons can
be identified by someone who has just met them. Then it states the few rules
the window depends on and cannot show: what Start and Stop really do, why every
dashboard needs a port of its own and where your settings live.

Every name comes from the constant the control itself wears (the menus' and
the trays' wording), so this screen cannot call a button something the button
does not call itself. A picture missing from the build leaves its line reading
without it rather than stopping the screen opening.

It is deliberately short. A help screen nobody finishes explains nothing, so
anything a control says for itself on hover is left to the control.
"""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QWidget

import menus
from bottom_tray import DONATE_ICON, DONATE_TOOLTIP
from reading_dialog import ReadingDialog
from styles import DARK, LIGHT, THEME_IMAGES
from top_tray import (
    ABOUT_ICON,
    CLEAR_LOG,
    CLEAR_LOG_ICON,
    HELP_GUIDE_ICON,
    LICENCE_ICON,
    MANAGE_ICON,
    OPEN_ALL_LOGS,
    OPEN_ALL_LOGS_ICON,
    OPEN_CONFIGURATION_FOLDER_ICON,
    OPEN_DEVELOPMENT_FOLDER_ICON,
    START_ALL,
    START_ALL_ICON,
    STOP_ALL,
    STOP_ALL_ICON,
)
from tray_icons import image_pixmap
from version import APP_NAME

GUIDE_TITLE = f"How {APP_NAME} works"
GUIDE_NOTE = (
    "What each picture in the window does, then what the screens cannot say "
    "for themselves."
)

# The guide's box. Its paragraphs wrap to the width, so unlike the licence it
# is not fitted to a longest line. This is ClearBudget's guide size; the
# height is kept short of the text so the guide reads itself.
GUIDE_WIDTH_PX = 640
GUIDE_HEIGHT_PX = 560

# Where a picture registered with the guide's document is found by its <img>.
RESOURCE_SCHEME = "tray"

# Every picture the guide shows, in the order it shows them.
GUIDE_PICTURES = (
    OPEN_DEVELOPMENT_FOLDER_ICON,
    OPEN_CONFIGURATION_FOLDER_ICON,
    MANAGE_ICON,
    START_ALL_ICON,
    STOP_ALL_ICON,
    OPEN_ALL_LOGS_ICON,
    CLEAR_LOG_ICON,
    LICENCE_ICON,
    THEME_IMAGES[LIGHT],
    THEME_IMAGES[DARK],
    HELP_GUIDE_ICON,
    ABOUT_ICON,
    DONATE_ICON,
)


def picture_url(name: str) -> str:
    """The address a picture is registered under in the guide's document."""
    return f"{RESOURCE_SCHEME}:{name}"


def _pic(name: str, available: frozenset[str]) -> str:
    """One picture inline, centred on its line; nothing if it is not there."""
    if name not in available:
        return ""
    return f'<img src="{picture_url(name)}" style="vertical-align: middle"> '


def guide_html(available: frozenset[str]) -> str:
    """The guide's text, showing only the pictures in `available`."""

    def row(icon: str, name: str, text: str) -> str:
        return f"<p>{_pic(icon, available)}<b>{name}</b>: {text}</p>"

    sun = _pic(THEME_IMAGES[LIGHT], available)
    moon = _pic(THEME_IMAGES[DARK], available)
    work = "\n".join(
        row(icon, name, text)
        for icon, name, text in (
            (
                OPEN_DEVELOPMENT_FOLDER_ICON,
                menus.OPEN_DEVELOPMENT_FOLDER,
                f"where {APP_NAME} and its helper tools live.",
            ),
            (
                OPEN_CONFIGURATION_FOLDER_ICON,
                menus.OPEN_CONFIGURATION_FOLDER,
                "where your printer list is kept.",
            ),
            (
                MANAGE_ICON,
                menus.MANAGE_PRINTERS,
                "add, edit or remove printers and tools; no code involved.",
            ),
            (
                START_ALL_ICON,
                START_ALL,
                "starts every tool that is not running; greyed out when all are.",
            ),
            (
                STOP_ALL_ICON,
                STOP_ALL,
                "stops every tool that is running; greyed out when none is.",
            ),
            (OPEN_ALL_LOGS_ICON, OPEN_ALL_LOGS, "opens each tool's log file."),
            (
                CLEAR_LOG_ICON,
                CLEAR_LOG,
                "empties the live log pane; the log files are left alone.",
            ),
        )
    )
    licence = row(LICENCE_ICON, menus.VIEW_LICENCE, "the LGPL-3.0 text.")
    guide = row(HELP_GUIDE_ICON, menus.HELP_GUIDE, "this screen.")
    about = row(
        ABOUT_ICON,
        menus.ABOUT,
        "the version, where your configuration file is and the credits.",
    )
    donate = row(DONATE_ICON, "Donate", DONATE_TOOLTIP + ".")
    return f"""\
<h3>The tray across the top</h3>
{work}
<p>At the far right:</p>
{licence}
<p>{sun}/{moon}<b>{menus.TOGGLE_THEME}</b>: the picture shows the look a press
switches TO, so the sun shows while the window is dark.</p>
{guide}
{about}
<p>Hover any picture to see its name. The menus hold the same entries.</p>

<hr>
<h3>The strip along the foot</h3>
{donate}
<p>{APP_NAME} itself sends nothing; nothing is held back behind it.</p>

<hr>
<h3>Each card</h3>
<p>One card per enabled tool, with a badge saying Stopped, Starting,
Running, Stopping or Error. <b>Start</b> runs the tool as a process of its
own, so a tool that hangs or crashes never takes the window with it.
<b>Stop</b> asks politely, then ends it outright if it has not gone within a
moment, so its dashboard port is really free again. A one-shot tool, such as
the webcam restart, shows a single <b>Run</b> instead. <b>Open log</b> and
<b>Open folder</b> open that tool's log file and its folder. Every line in
the log pane is tagged with the tool it came from; {APP_NAME}'s own lines
carry its name.</p>

<hr>
<h3>Rules the screens cannot show</h3>
<p><b>Every printer is a host and a port.</b> In {menus.MANAGE_PRINTERS} you
give the printer's hostname or IP address and Moonraker's port; the full
address is built from those and handed to the tool when it starts. There is
no built-in address: a tool with none says so and stops.</p>
<p><b>Every dashboard needs a port of its own.</b> Each one is a page on your
own machine, at http://127.0.0.1: followed by its dashboard port. Give each
enabled printer a different one and they all run at once; add each to OBS
Studio as a Browser source, using http:// rather than https://.</p>
<p><b>Your settings are yours.</b> The printer list lives in your own profile,
outside the program's folder, so an update never touches it; the webcam
password is written beside the webcam helper and an update keeps it too.</p>
<p><b>One question goes out.</b> Shortly after starting and once a day,
{APP_NAME} asks GitHub, anonymously, whether a newer release exists;
About &gt; Check for updates asks on demand. Everything else stays between
your machine and your printers.</p>
"""


class HelpGuideDialog(ReadingDialog):
    """The guide, reading itself, with the tray's own pictures inline."""

    def __init__(self, glyph_height: int, parent: QWidget) -> None:
        super().__init__(GUIDE_TITLE, "", GUIDE_NOTE, GUIDE_HEIGHT_PX, parent)
        document = self.body.document()
        available = set()
        for name in GUIDE_PICTURES:
            pixmap = image_pixmap(name, glyph_height)
            if pixmap is None:
                continue
            document.addResource(
                QTextDocument.ResourceType.ImageResource,
                QUrl(picture_url(name)),
                pixmap,
            )
            available.add(name)
        self.body.setHtml(guide_html(frozenset(available)))
        self.resize(GUIDE_WIDTH_PX, GUIDE_HEIGHT_PX)
