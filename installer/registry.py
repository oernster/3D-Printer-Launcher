"""Everything the setup program writes into the registry.

All of it is per user under HKCU, so Windows never asks for administrator
rights: the Apps list entry that offers to remove the launcher. The launcher
has no tray to wait in, so setup writes no sign-in entry at all.
"""

from __future__ import annotations

import contextlib
import pathlib

from installer.paths import UNINSTALL_FLAG
from installer.plan import InstallPlan
from version import APP_NAME, EXE_NAME

REGISTRY_ROOT = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
PUBLISHER = "Oliver Ernster"
BYTES_PER_KIB = 1024
RECORDED = ("DisplayVersion", "InstallLocation")


def installed_size_kib(target: pathlib.Path) -> int:
    """How much space the install takes, as Windows records it."""
    total = sum(item.stat().st_size for item in target.rglob("*") if item.is_file())
    return total // BYTES_PER_KIB


def registry_key() -> str:
    """The uninstall key the launcher registers itself under."""
    return f"{REGISTRY_ROOT}\\{APP_NAME}"


def entry_values(plan: InstallPlan, uninstaller: pathlib.Path) -> dict[str, str]:
    """The text values of the Apps list entry, kept apart so a test reads them."""
    return {
        "DisplayName": APP_NAME,
        "DisplayVersion": plan.version,
        "InstallLocation": str(plan.target),
        "UninstallString": f'"{uninstaller}" {UNINSTALL_FLAG}',
        "DisplayIcon": str(plan.target / EXE_NAME),
        "Publisher": PUBLISHER,
    }


def register(plan: InstallPlan, uninstaller: pathlib.Path) -> None:
    """Write the Apps list entry so Windows can offer to remove the launcher."""
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, registry_key()) as key:
        for name, value in entry_values(plan, uninstaller).items():
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        for name in ("NoModify", "NoRepair"):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(
            key, "EstimatedSize", 0, winreg.REG_DWORD, installed_size_kib(plan.target)
        )


def read_registered() -> dict[str, str]:
    """What the Apps list currently records, empty when nothing is installed."""
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, registry_key()) as key:
            found: dict[str, str] = {}
            for name in RECORDED:
                try:
                    found[name] = str(winreg.QueryValueEx(key, name)[0])
                except OSError:
                    continue
            return found
    except OSError:
        return {}


def unregister() -> None:
    """Remove the Apps list entry."""
    import winreg

    # Absent already is the outcome asked for, not a failure.
    with contextlib.suppress(OSError):
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, registry_key())
