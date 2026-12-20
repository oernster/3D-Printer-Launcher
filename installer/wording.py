"""What the setup program says, decided from the route it is on.

Pure text decisions with no Qt in sight, so the wording for every install state
can be asserted in a test rather than read off a screenshot. The route is
decided once and handed here; nothing in this module re-derives it.
"""

from __future__ import annotations

from installer.route import Route
from version import APP_NAME

# Said wherever an install carries on over an earlier one, because those are
# the three things a user would be sorry to lose.
KEPT_NOTE = "Your printers, the saved webcam password and the tool logs are all kept."

PRIMARY_LABELS = {
    Route.INSTALL: "Install",
    Route.UPDATE: "Update",
    Route.DOWNGRADE: "Go back",
    Route.MANAGE: "Repair",
    Route.UNINSTALL: "Uninstall",
}

LEADS = {
    Route.INSTALL: (
        "This installs for your account only, so Windows will not ask for "
        "administrator rights. The helper tools bring their own Python, so "
        "nothing else needs installing."
    ),
    Route.UPDATE: f"A newer version is ready to install. {KEPT_NOTE}",
    Route.DOWNGRADE: (
        "This setup file carries an older version than the one installed. "
        f"{KEPT_NOTE}"
    ),
    Route.MANAGE: (
        "Repair puts the files back and leaves everything else alone. "
        "Reinstall writes them again with the choices below."
    ),
    Route.UNINSTALL: (
        f"This removes {APP_NAME}, its helper tools and its shortcuts, "
        "together with the webcam password saved beside them."
    ),
}


def primary_label(route: Route) -> str:
    """What the go-ahead button on this route does."""
    return PRIMARY_LABELS[route]


def heading(route: Route, installed: str, version: str) -> str:
    """The screen heading, which is where a single version belongs.

    An update and a downgrade name no version here: they are about two of
    them, so both are shown in the flow line under the heading instead.
    """
    if route is Route.UNINSTALL:
        return f"Remove {APP_NAME} {installed or version}?"
    if route is Route.INSTALL:
        return f"Install {APP_NAME} {version}"
    if route is Route.UPDATE:
        return "Update available"
    if route is Route.DOWNGRADE:
        return "Go back a version?"
    return f"{APP_NAME} {installed} is installed"


def lead(route: Route) -> str:
    """The muted line under the heading."""
    return LEADS[route]


def working_title(route: Route, version: str) -> str:
    """The progress screen's heading for the files being written."""
    titles = {
        Route.INSTALL: f"Installing {APP_NAME} {version}",
        Route.UPDATE: f"Updating {APP_NAME}",
        Route.DOWNGRADE: "Going back a version",
        Route.MANAGE: f"Reinstalling {APP_NAME}",
    }
    return titles[route]


LAUNCH_LABEL = f"Start {APP_NAME} and close setup when this finishes"
DESKTOP_LABEL = "Add a Desktop shortcut"
START_MENU_LABEL = "Add a Start Menu entry"
START_MENU_HINT = "Find it by typing its name in the Start Menu."

# The printer list and the launcher's settings live in the user's own profile
# rather than in the install folder, so removing the program leaves them for a
# later install unless this is ticked.
FORGET_LABEL = "Also remove your printer list and settings"
FORGET_HINT = (
    "They are kept by default, so a later install finds your printers where "
    "you left them. Removing them cannot be undone."
)

RUNNING_HEADING = f"{APP_NAME} is open"
RUNNING_LEAD = (
    "It has to close before setup can replace its files. Any dashboard or "
    "tool it started is stopped with it; start them again afterwards."
)
STILL_RUNNING_HEADING = f"{APP_NAME} is still open"
STILL_RUNNING_LEAD = (
    "Setup could not close it or one of its tools. Close them yourself, then "
    "run setup again."
)
LAUNCHING_LEAD = "It is starting now."
NOT_STARTED_LEAD = "Setup could not start it, though."

INSTALLED_LEAD = (
    "It is at {folder}. Open it from the Start Menu, then add your printers "
    "with Manage printers."
)
REPAIRED_HEADING = "Repair complete"
REPAIRED_LEAD = "The files have been put back and nothing else was changed."
REINSTALLED_LEAD = (
    "The files were written again and the shortcuts put back as the boxes "
    f"asked. {KEPT_NOTE}"
)
REMOVED_HEADING = f"{APP_NAME} has been removed"
KEPT_SETTINGS_LEAD = "Your printer list and settings were kept for a later install."
REMOVED_SETTINGS_LEAD = "Your printer list and settings were removed as well."

FAILED_HEADING = "Setup could not finish"
FAILED_LEAD = "{error}. A step by step log is at {log}."
NO_PAYLOAD = "The setup file does not contain the launcher's files"

# Said above the licence text. The setup program and the launcher are both
# covered by the LGPL-3.0, so one text serves both and the note says so.
LICENCE_BUTTON = "Licence"
LICENCE_TITLE = "Licence (LGPL-3.0)"
LICENCE_NOTE = (
    f"This setup program is covered by the LGPL-3.0 below, as is {APP_NAME} "
    "itself. The Python runtime and libraries it installs for the helper tools "
    "keep their own licences."
)
