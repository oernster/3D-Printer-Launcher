# styles.py
from __future__ import annotations

from pathlib import Path

# The two appearances, by the names THEMES is keyed on.
DARK = "dark"
LIGHT = "light"

# The artwork for each appearance: the launcher's tray toggle and the setup
# program's both show the one they would switch to. The images live in assets/
# beside this module, which a onefile build unpacks alongside it; the setup
# program's glyphs stand in wherever an image is missing.
ASSETS_DIR_NAME = "assets"
LIGHT_MODE_IMAGE = "light-mode.png"
DARK_MODE_IMAGE = "dark-mode.png"
# The licence picture: the top tray's View licence button and the setup
# program's Licence button both wear it.
LICENCE_IMAGE = "licence.png"
LIGHT_GLYPH = "☀"
DARK_GLYPH = "🌙"
THEME_IMAGES = {LIGHT: LIGHT_MODE_IMAGE, DARK: DARK_MODE_IMAGE}


def asset_path(name: str) -> Path:
    """Where the bundled picture `name` sits, whether or not it is there."""
    return Path(__file__).resolve().parent / ASSETS_DIR_NAME / name


def theme_image(mode: str) -> Path:
    """Where the artwork for one appearance sits, whether or not it is there."""
    return asset_path(THEME_IMAGES[mode])


THEMES = {
    "dark": {
        "bg": "#0B0E14",
        "panel": "#0F1422",
        "card": "#121A2C",
        "border": "rgba(255,255,255,0.10)",
        "border_strong": "rgba(255,255,255,0.14)",
        "text": "#EAF0FF",
        "text_muted": "rgba(234,240,255,0.62)",
        "grad_a": "#7C5CFF",
        "grad_b": "#FFB84D",
        "btn": "rgba(255,255,255,0.06)",
        "btn_hover": "rgba(255,255,255,0.10)",
        "btn_pressed": "rgba(255,255,255,0.05)",
        "btn_disabled": "rgba(255,255,255,0.03)",
        "log_bg": "#070A10",
        "log_text": "#D7E1FF",
        "ok": "#3DDC97",
        "stopped": "#FF5D5D",
        "warn": "#FFCC66",
        "error": "#FF5D5D",
    },
    "light": {
        "bg": "#F4F6FB",
        "panel": "#FFFFFF",
        "card": "#FFFFFF",
        "border": "rgba(10,14,22,0.14)",
        "border_strong": "rgba(10,14,22,0.20)",
        "text": "#0A0E16",
        "text_muted": "rgba(10,14,22,0.60)",
        "grad_a": "#6E56FF",
        "grad_b": "#FFB454",
        "btn": "rgba(10,14,22,0.05)",
        "btn_hover": "rgba(10,14,22,0.08)",
        "btn_pressed": "rgba(10,14,22,0.04)",
        "btn_disabled": "rgba(10,14,22,0.03)",
        "log_bg": "#F7F9FF",
        "log_text": "#101522",
        "ok": "#22C55E",
        "stopped": "#EF4444",
        "warn": "#F59E0B",
        "error": "#EF4444",
    },
}


def build_styles(theme: str = "dark") -> str:
    t = THEMES.get(theme, THEMES["dark"])

    return f"""
    /* Base */
    QMainWindow {{ background: {t["bg"]}; }}
    QWidget#Root {{ background: {t["bg"]}; }}

    /* Dialogs (e.g. Manage printers/tools) */
    QDialog {{
        background: {t["panel"]};
        color: {t["text"]};
    }}

    /* Panels (explicit so light mode is actually light) */
    QWidget#LeftPanel, QWidget#RightPanel {{
        background: {t["panel"]};
        border: 1px solid {t["border"]};
        border-radius: 18px;
    }}

    /* Explicit panel backgrounds (this fixes your "light mode isn't light") */
    QWidget#LeftPanel, QWidget#RightPanel {{
        background: {t["panel"]};
        border: 1px solid {t["border"]};
        border-radius: 18px;
    }}

    QLabel {{ color: {t["text"]}; }}
    #PanelTitle {{ font-size: 14px; font-weight: 900; margin-left: 2px; }}

    /* Cards */
    QWidget#AppCard {{
        background: {t["card"]};
        border: 1px solid {t["border"]};
        border-radius: 18px;
    }}
    QLabel#CardTitle {{ font-size: 16px; font-weight: 900; }}
    QLabel#CardMeta {{ color: {t["text_muted"]}; font-size: 12px; }}

    /* General buttons */
    QPushButton {{
        background: {t["btn"]};
        border: 1px solid {t["border"]};
        padding: 8px 12px;
        border-radius: 12px;
        color: {t["text"]};
        font-weight: 800;
    }}
    QPushButton:hover {{
        background: {t["btn_hover"]};
        border: 1px solid {t["border_strong"]};
    }}
    QPushButton:pressed {{ background: {t["btn_pressed"]}; }}
    QPushButton:disabled {{
        color: {t["text_muted"]};
        background: {t["btn_disabled"]};
        border: 1px solid {t["border"]};
    }}

    /* The tray across the top: one band, picture buttons, themed rules.
       A tray button's padding plus border is TRAY_BUTTON_CHROME_PX in
       tray_icons.py on each axis; change one and change the other. */
    QWidget#TopTray, QWidget#BottomTray {{
        background: {t["panel"]};
        border-bottom: 1px solid {t["border"]};
    }}
    /* The foot wears the head's band; only its rule moves to the other edge. */
    QWidget#BottomTray {{
        border-bottom: none;
        border-top: 1px solid {t["border"]};
    }}
    QPushButton#TrayButton {{
        background: transparent;
        padding: 2px;
        border: 2px solid transparent;
        border-radius: 10px;
    }}
    QPushButton#TrayButton:enabled:hover, QPushButton#TrayButton:enabled:focus {{
        background: {t["btn_hover"]};
        border: 2px solid {t["border_strong"]};
    }}
    QPushButton#TrayButton:disabled {{
        background: transparent;
        border: 2px solid transparent;
    }}
    QFrame#TraySeparator {{
        color: {t["border_strong"]};
    }}

    /* Gradient primary buttons */
    QPushButton#PrimaryButton {{
        border: 0px;
        padding: 9px 14px;
        border-radius: 14px;
        color: white;
        font-weight: 950;
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {t["grad_a"]},
            stop:1 {t["grad_b"]}
        );
    }}

    /* Start/Stop buttons */
    QPushButton#StartButton {{
        border: 0px;
        padding: 8px 12px;
        border-radius: 12px;
        color: #0B0E14;
        font-weight: 950;
        background: {t["ok"]};
    }}
    QPushButton#StopButton {{
        border: 0px;
        padding: 8px 12px;
        border-radius: 12px;
        color: #0B0E14;
        font-weight: 950;
        background: {t["stopped"]};
    }}

    /* Status badge */
    QLabel#StatusBadge {{
        border-radius: 12px;
        padding: 3px 10px;
        font-weight: 950;
        color: #0B0E14;
        min-width: 92px;
    }}
    QLabel#StatusBadge[kind="ok"]      {{ background: {t["ok"]}; }}
    QLabel#StatusBadge[kind="stopped"] {{ background: {t["stopped"]}; }}
    QLabel#StatusBadge[kind="warn"]    {{ background: {t["warn"]}; }}
    QLabel#StatusBadge[kind="error"]   {{ background: {t["error"]}; }}

    /* Log */
    #LogView {{
        background: {t["log_bg"]};
        border: 1px solid {t["border"]};
        border-radius: 16px;
        padding: 10px;
        color: {t["log_text"]};
        font-family: Consolas, "Cascadia Mono", monospace;
        font-size: 12px;
    }}

    /* Menus */
    QMenuBar {{ background: {t["bg"]}; color: {t["text"]}; }}
    QMenuBar::item {{ padding: 4px 14px; }}
    QMenuBar::item:selected {{ background: {t["btn_hover"]}; border-radius: 6px; }}

    QMenu {{ background: {t["panel"]}; color: {t["text"]};
             border: 1px solid {t["border"]}; }}
    QMenu::item {{ padding: 4px 18px; min-width: 150px; }}
    QMenu::item:selected {{ background: {t["btn_hover"]}; }}

    /* Scroll area that holds the cards */
    QWidget#CardsContainer {{
        background: {t["panel"]};
    }}
    QScrollArea#CardsScroll {{
        background: transparent;
        border: 0px;
    }}

    QScrollArea {{ background: transparent; }}
    """
