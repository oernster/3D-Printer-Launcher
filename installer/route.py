"""Which conversation the setup program is having.

One reading of the machine decides everything the window then shows: the
screen, its heading, the options on it and the buttons under it. Deciding it
once, here, is what stops those drifting apart.

Pure, so every state can be asserted in a test rather than read off a
screenshot.
"""

from __future__ import annotations

import enum
import itertools


class Route(enum.Enum):
    """The five states setup can be run in."""

    INSTALL = "install"
    UPDATE = "update"
    DOWNGRADE = "downgrade"
    MANAGE = "manage"
    UNINSTALL = "uninstall"


def version_key(version: str) -> tuple[int, ...]:
    """A dotted version as comparable numbers, ignoring any trailing label."""
    parts = []
    for chunk in version.split("."):
        digits = "".join(itertools.takewhile(str.isdigit, chunk))
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def route_for(installed: str, version: str, uninstalling: bool) -> Route:
    """Which route this run takes, from what is recorded as installed.

    Being asked to uninstall settles it before anything else is considered,
    because that is the one route the user names rather than setup deducing.
    """
    if uninstalling:
        return Route.UNINSTALL
    if not installed:
        return Route.INSTALL
    here, arriving = version_key(installed), version_key(version)
    if here < arriving:
        return Route.UPDATE
    if here > arriving:
        return Route.DOWNGRADE
    return Route.MANAGE
