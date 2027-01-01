"""The look of AnkiMaps, in light and dark."""

from __future__ import annotations

from aqt.theme import theme_manager

DARK = {
    "ink": "#101923", "panel": "#18232f", "border": "#314a5e", "text": "#edf3f8", "muted": "#9cb2c3", "input": "#121b24",
    "button": "#223242", "hover": "#294257", "button_border": "#46657c", "accent": "#4cc9c2", "accent_hover": "#63d8d1",
    "accent_text": "#081317", "title": "#7fdad4", "selection": "rgba(76, 201, 194, 0.28)", "bar": "#2b7f7b",
}
LIGHT = {
    "ink": "#eef2f7", "panel": "#ffffff", "border": "#b9c7d5", "text": "#1a2230", "muted": "#516173", "input": "#ffffff",
    "button": "#e2dfff", "hover": "#d2ccff", "button_border": "#9d86ff", "accent": "#1f7fd6", "accent_hover": "#2d8ee6",
    "accent_text": "#ffffff", "title": "#7754ff", "selection": "rgba(45, 156, 255, 0.20)", "bar": "#9fd0ff",
}


def stylesheet() -> str:
    """For the setup window. The windows it opens inherit it."""
    c = DARK if theme_manager.night_mode else LIGHT
    return f"""
        QDialog {{ background: {c["ink"]}; }}
        QLabel, QCheckBox {{ color: {c["text"]}; }}
        QLabel#heading {{ color: {c["title"]}; font-size: 20px; font-weight: 700; }}
        QLabel#muted {{ color: {c["muted"]}; }}
        QFrame#card {{ background: {c["panel"]}; border: 1px solid {c["border"]}; border-radius: 6px; }}
        QFrame#new {{ background: {c["panel"]}; border: 2px solid {c["accent"]}; border-radius: 6px; }}
        QLineEdit, QPlainTextEdit, QTreeWidget, QTableWidget {{
            background: {c["input"]}; color: {c["text"]}; border: 1px solid {c["border"]}; border-radius: 6px;
            selection-background-color: {c["selection"]}; selection-color: {c["text"]};
        }}
        QLineEdit {{ padding: 6px 8px; }}
        QLineEdit:focus, QPlainTextEdit:focus, QTreeWidget:focus, QTableWidget:focus {{ border-color: {c["accent"]}; }}
        QTreeWidget::item {{ padding: 5px 4px; }}
        QTreeWidget::item:selected {{ background: {c["selection"]}; color: {c["text"]}; }}
        QHeaderView::section {{ background: {c["panel"]}; color: {c["muted"]}; border: 0; border-bottom: 1px solid {c["border"]}; padding: 5px 4px; }}
        QProgressBar {{ background: {c["ink"]}; color: {c["text"]}; border: 0; border-radius: 4px; text-align: center; margin: 3px 4px; min-height: 18px; }}
        QProgressBar::chunk {{ background: {c["bar"]}; border-radius: 4px; }}
        QPushButton {{
            background: {c["button"]}; color: {c["text"]}; border: 1px solid {c["button_border"]}; border-radius: 6px;
            padding: 8px 14px; font-weight: 600;
        }}
        QPushButton:hover {{ background: {c["hover"]}; }}
        QPushButton:focus {{ border: 2px solid {c["title"]}; padding: 7px 13px; }}
        QPushButton:disabled {{ color: {c["muted"]}; border-color: {c["border"]}; }}
        QPushButton#main {{ background: {c["accent"]}; color: {c["accent_text"]}; border-color: {c["accent"]}; }}
        QPushButton#main:hover {{ background: {c["accent_hover"]}; }}
        QPushButton#main:focus {{ border-color: {c["title"]}; }}
        QPushButton#main:disabled {{ background: {c["button"]}; color: {c["muted"]}; }}
        QPushButton#link {{ background: transparent; color: {c["muted"]}; border-color: transparent; padding: 8px 4px; text-decoration: underline; }}
        QPushButton#link:hover {{ color: {c["text"]}; }}
        QPushButton#link:focus {{ border: 1px solid {c["title"]}; }}
    """
