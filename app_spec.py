# app_spec.py
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

# The bundled tool folders, which live beside the launcher. Finding the root
# looks for all three; the setup build ships exactly these.
TOOL_DIR_NAMES = ("qidi-temps", "qidiwebcamdrestart", "VoronTemps")


def _compute_base_dir() -> Path:
    """Return the real project root on disk.

    When running from source, this is the directory containing this file.
    When running as a compiled onefile Nuitka executable, module
    ``__file__`` points into the temporary extraction directory but we
    want the directory that contains the *outer* executable so that
    ``qidi-temps/``, ``qidiwebcamdrestart/``, etc. are found correctly.
    """

    # Nuitka sets ``__compiled__ = True`` for compiled code; many
    # packagers also set ``sys.frozen``. We treat either as "frozen" and
    # derive the base directory starting from the executable path
    # (sys.argv[0]).
    is_compiled = "__compiled__" in globals() or getattr(sys, "frozen", False)
    if is_compiled:
        exe_dir = Path(sys.argv[0]).resolve().parent

        # When built with Nuitka onefile, you currently get:
        #   dist/3D-Printer-Launcher.exe
        #   qidi-temps/
        #   qidiwebcamdrestart/
        #   VoronTemps/
        # i.e. the project folders live *next to* ``dist``, not inside it.
        # When you later ship the app, you might instead place
        # ``3D-Printer-Launcher.exe`` directly alongside those folders.
        #
        # To support both layouts, we probe `exe_dir` first, then its
        # parent and pick the first one that actually contains the
        # tool subdirectories.
        candidates = [exe_dir, exe_dir.parent]

        for base in candidates:
            if all((base / name).exists() for name in TOOL_DIR_NAMES):
                return base

        # Fallback: at least return the EXE directory so paths are
        # predictable even if the folder layout changes.
        return exe_dir

    # Normal "run from source" mode during development: BASE_DIR is the
    # repository root containing this file.
    return Path(__file__).resolve().parent


# Base directory of the 3Dprinterlauncher project
BASE_DIR = _compute_base_dir()

# Behavioural kinds a tool can have. "normal" is a long-running process with
# Start and Stop; "oneshot" runs to completion and shows a single Run action.
KIND_NORMAL = "normal"
KIND_ONESHOT = "oneshot"

# Every kind the configuration and the Manage dialog accept, in display order.
TOOL_KINDS = (KIND_NORMAL, KIND_ONESHOT)

# The folder beside the launcher holding the private Python the setup program
# ships for the helper tools. It is looked for before any venv, so an installed
# copy always runs its tools with the interpreter it was given.
RUNTIME_DIR_NAME = "runtime"
RUNTIME_PYTHON_NAME = "python.exe"

# Every tool's log sits beside it as LOG_PREFIX + name + LOG_SUFFIX. The setup
# program reads the same two pieces to keep those logs across an update.
LOG_PREFIX = "launcher_"
LOG_SUFFIX = ".log"


@dataclass(frozen=True)
class AppSpec:
    name: str
    project_dir: Path
    script: str
    # Optional behavioural hint used by the UI/runner; for example
    # KIND_ONESHOT hides the Stop button and uses a different label.
    kind: str = KIND_NORMAL
    # Optional per-tool Moonraker settings for Klipper dashboards.
    # When provided, the launcher will inject MOONRAKER_API_URL into the
    # child process environment and pass "--port" on the command line.
    moonraker_url: str | None = None
    # Local port the tool's own dashboard should listen on.
    dashboard_port: int | None = None

    @property
    def tool_python(self) -> Path:
        """The Python interpreter the bundled tools are started with.

        An installed copy carries its own interpreter in `runtime/`, with the
        tools' libraries already inside it, so it is preferred. A source
        checkout has none and uses the shared venv at `<repo>/venv`:
        - Windows: `<repo>/venv/Scripts/python.exe`
        - Linux/macOS: `<repo>/venv/bin/python` (or `python3`)

        The first candidate that exists is returned, so the launcher works
        across OSes and with different venv layouts.
        """

        candidates: list[Path] = [
            BASE_DIR / RUNTIME_DIR_NAME / RUNTIME_PYTHON_NAME,
            # POSIX venv layout
            BASE_DIR / "venv" / "bin" / "python3",
            BASE_DIR / "venv" / "bin" / "python",
            # Windows venv layout
            BASE_DIR / "venv" / "Scripts" / "python.exe",
        ]

        for p in candidates:
            if p.exists():
                return p

        # Return the most likely path for the current platform to produce a
        # helpful error message when validation fails.
        if sys.platform.startswith("win"):
            return BASE_DIR / "venv" / "Scripts" / "python.exe"
        return BASE_DIR / "venv" / "bin" / "python"

    @property
    def script_path(self) -> Path:
        return self.project_dir / self.script

    @property
    def log_path(self) -> Path:
        safe = "".join(
            c if c.isalnum() or c in "-_." else "_" for c in self.name.lower()
        )
        return self.project_dir / f"{LOG_PREFIX}{safe}{LOG_SUFFIX}"
