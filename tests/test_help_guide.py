"""How it works: opened from its tray button, reading itself, naming the tray.

Offscreen, like the other Qt tests: they assert on what the guide holds and
shows, never on how it looks.
"""

from __future__ import annotations

import os

import pytest

# Must be set before QApplication is created, so no display is needed.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

QtWidgets = pytest.importorskip("PySide6.QtWidgets")


def _read_guide(window, read):
    """Press the tray's guide button, apply read to the guide, then close it."""
    from PySide6.QtCore import QTimer

    seen = []

    def close_it():
        dialog = QtWidgets.QApplication.activeModalWidget()
        seen.append(read(dialog))
        dialog.reject()

    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(close_it)
    timer.start(0)
    try:
        window.top_tray.btn_help_guide.click()
    finally:
        timer.stop()
    return seen[0]


class TestHelpGuide:
    def test_its_picture_is_bundled(self):
        from styles import asset_path
        from top_tray import HELP_GUIDE_ICON

        assert asset_path(HELP_GUIDE_ICON).is_file()

    def test_the_tray_button_opens_a_guide_that_reads_itself(
        self, qt_app, populated_config
    ):
        from auto_scroller import AutoScroller
        from help_guide import GUIDE_TITLE, HelpGuideDialog
        from main_window import MainWindow

        kind, title, scroller, overflow = _read_guide(
            MainWindow(),
            lambda dialog: (
                type(dialog),
                dialog.windowTitle(),
                type(dialog.scroller),
                dialog.body.verticalScrollBar().maximum(),
            ),
        )
        assert kind is HelpGuideDialog
        assert title == GUIDE_TITLE
        assert scroller is AutoScroller
        assert overflow > 0, "a guide that fits would never move"

    def test_every_picture_is_the_trays_own_at_the_trays_size(
        self, qt_app, populated_config
    ):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QTextDocument

        from help_guide import GUIDE_PICTURES, picture_url
        from main_window import MainWindow
        from tray_icons import image_pixmap

        window = MainWindow()

        def sizes(dialog):
            document = dialog.body.document()
            html = dialog.body.toHtml()
            found = {}
            for name in GUIDE_PICTURES:
                url = picture_url(name)
                resource = document.resource(
                    QTextDocument.ResourceType.ImageResource, QUrl(url)
                )
                found[name] = (url in html, resource.size())
            return found

        found = _read_guide(window, sizes)
        for name in GUIDE_PICTURES:
            shown, size = found[name]
            assert shown, name
            assert size == image_pixmap(name, window._glyph_height).size(), name

    def test_it_names_every_button_in_both_trays(self, qt_app, populated_config):
        import menus
        from main_window import MainWindow

        window = MainWindow()
        text = _read_guide(window, lambda dialog: dialog.body.toPlainText())
        tray = window.top_tray
        names = [
            item.toolTip()
            for item in tray.items()
            if isinstance(item, QtWidgets.QPushButton) and item is not tray.btn_theme
        ]
        names += [menus.TOGGLE_THEME, window.bottom_tray.donate_button.toolTip()]
        for name in names:
            assert name in text, name

    def test_a_missing_picture_leaves_its_line_reading(self):
        import menus
        from help_guide import guide_html

        html = guide_html(frozenset())
        assert "<img" not in html
        assert menus.HELP_GUIDE in html
        assert menus.ABOUT in html
