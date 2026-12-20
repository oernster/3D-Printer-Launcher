"""The strip along the foot of the window and its donate button.

The donate button is the one thing in the launcher that sends the user away to
a page on the web, so what is asserted is the address handed outward, through
a seam of our own rather than by mocking Qt or opening a browser mid-run.
"""

from __future__ import annotations

import os

import pytest

# Must be set before QApplication is created, so no display is needed.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6.QtWidgets")

# Written out rather than read from the source it is checking. Comparing the
# constant against itself passes whatever it is changed to, which for a payment
# address is the one change that must never happen quietly.
EXPECTED_DONATE_URL = "https://www.paypal.com/ncp/payment/BYQZH7K7D5VHG"


@pytest.fixture
def window(qt_app, populated_config):
    from main_window import MainWindow

    return MainWindow()


def test_donate_sits_first_at_the_foot_and_says_where_it_goes(window):
    from bottom_tray import DONATE_TOOLTIP

    window.show()
    tray = window.bottom_tray
    button = tray.donate_button
    assert tray.layout().itemAt(0).widget() is button, "first in the row"
    assert tray.geometry().top() > window.top_tray.geometry().bottom(), "at the foot"
    assert button.isEnabled()
    assert not button.icon().isNull(), "wears the artwork"
    assert button.toolTip() == DONATE_TOOLTIP
    assert "opens your browser" in button.toolTip()


def test_the_footer_picture_is_smaller_than_the_tray_above(window):
    from tray_icons import TRAY_SEPARATOR

    top = next(
        item for item in window.top_tray.items() if item.objectName() != TRAY_SEPARATOR
    )
    assert window.bottom_tray.donate_button.height() < top.height()


def test_pressing_donate_asks_the_desktop_for_that_one_address(window, monkeypatch):
    """The seam is stood in front of, so no browser opens in a test run."""

    import main_window
    from version import DONATE_URL

    asked: list[str] = []
    monkeypatch.setattr(
        main_window, "open_externally", lambda address: asked.append(address) or True
    )
    window.bottom_tray.donate_button.click()
    assert asked == [EXPECTED_DONATE_URL]
    assert DONATE_URL == EXPECTED_DONATE_URL, "the address changed"
    assert DONATE_URL.startswith("https://"), "never handed out over plain http"


def test_a_desktop_that_will_not_open_a_browser_says_so(window, monkeypatch):
    """Silence would leave a button that appears to do nothing at all."""

    import main_window

    monkeypatch.setattr(main_window, "open_externally", lambda address: False)
    window.bottom_tray.donate_button.click()
    assert window.statusBar().currentMessage() == main_window.DONATE_REFUSED
