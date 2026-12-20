"""Shared test fixtures.

The project is a flat set of modules at the repository root rather than an
installed package, so the root goes on ``sys.path`` before anything imports
from it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from config import CONFIG_DIR_ENV_VAR, default_tools, save_tools_config


@pytest.fixture(autouse=True)
def delete_leftover_windows():
    """Delete every top-level window a test leaves behind, once it ends.

    A launcher window and its cards refer to each other, so only Python's
    cycle collector frees them. Measured: two such windows freed that way in
    one run end the process with an access violation, after every test has
    passed. Deleting them through Qt while the application lives avoids it.
    """

    yield
    widgets = sys.modules.get("PySide6.QtWidgets")
    application = widgets.QApplication.instance() if widgets else None
    if application is None:
        return
    from PySide6.QtCore import QCoreApplication, QEvent

    for window in application.topLevelWidgets():
        window.close()
        window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    # The setup program styles the whole application; left in place, its type
    # leaks into every later test. Measured: an About that only overflowed
    # under the setup program's larger type passed for that reason alone.
    application.setStyleSheet("")


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    """Point the configuration at a throwaway directory for one test."""

    target = tmp_path / "config"
    monkeypatch.setenv(CONFIG_DIR_ENV_VAR, str(target))
    return target


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def qt_app():
    """One offscreen QApplication for every test that needs Qt."""

    # Must be set before QApplication is created, so no display is needed.
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    app = widgets.QApplication.instance() or widgets.QApplication([])
    yield app


@pytest.fixture
def populated_config(config_dir):
    """A throwaway configuration holding the shipped default tools."""
    save_tools_config(default_tools())
    return config_dir
