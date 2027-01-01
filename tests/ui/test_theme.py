"""Farbschema: Umschalten, Speichern und Lesbarkeit."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QPalette
from pytestqt.qtbot import QtBot

from lightchip.ui import icons, theme
from lightchip.ui.main_window import MainWindow


def luminance(name: str) -> float:
    def lin(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    c = QColor(name)
    return 0.2126 * lin(c.redF()) + 0.7152 * lin(c.greenF()) + 0.0722 * lin(c.blueF())


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("name", [theme.DARK, theme.LIGHT])
def test_contrast(name: str) -> None:
    t = theme.THEMES[name]
    text = [(fg, bg) for fg in ("text", "hint", "warn", "error", "ok")
            for bg in ("window", "list", "list_alt")]
    text += [("ctl_text", bg) for bg in ("ctl", "ctl_hover", "ctl_down", "field", "menu")]
    text += [("head_text", "head"), ("accent", "sel"), ("accent", "ctl_down"),
             ("accent", "menu"), ("on_accent", "accent")]
    for fg, bg in text:
        assert contrast(t[fg], t[bg]) >= 4.5, (fg, bg, contrast(t[fg], t[bg]))
    for line in (icons.DRAW, icons.EDIT, icons.BUILD, icons.NEUTRAL):
        for bg in ("ctl", "ctl_hover", "ctl_down", "menu"):
            assert contrast(line[0], t[bg]) >= 3, (line, bg)
    assert contrast(t["field_edge"], t["field"]) >= 3
    assert contrast(t["box_edge"], t["window"]) >= 3


def test_switch_is_saved(qtbot: QtBot, tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "x.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(window)
    window.ask_before_close = False
    window.show()
    tree = window.templates_panel.tree
    assert theme.current() == theme.DARK  # Vorgabe
    assert tree.palette().color(QPalette.ColorRole.Base).lightness() < 100
    window.theme_action.trigger()
    assert theme.current() == theme.LIGHT
    assert tree.palette().color(QPalette.ColorRole.Base).lightness() > 150
    assert theme.saved(settings) == theme.LIGHT
    assert window.ribbon.styleSheet()  # eigenes Aussehen bleibt erhalten
    window.theme_action.trigger()
    assert theme.saved(settings) == theme.DARK
