"""Eigenes Farbschema (hell und dunkel), unabhängig vom Design des Betriebssystems.

Neutrale Grautöne mit Orange als Hervorhebung. Knöpfe, Auswahl- und
Eingabefelder sind in beiden Schemas dunkel mit heller Schrift und abgerundet;
hell oder dunkel wird nur die Fläche darum herum. So bleiben Schrift und
Symbole überall gut lesbar: Text mindestens 4,5:1, Symbole mindestens 3:1
(geprüft in ``tests/ui/test_theme.py``).
"""

from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QWidget

from lightchip.cam.datafiles import default_data_dir

KEY_THEME = "view/theme"
DRAWING_CARD = QColor("#d6d6d6")
"""Heller Grund der erklärenden Skizzen in Fenstern, in beiden Schemas gleich."""
DARK = "dark"
LIGHT = "light"

# In beiden Schemas gleich: Bedienelemente
CONTROLS = {
    "ctl": "#5a5a5a", "ctl_hover": "#686868", "ctl_down": "#333333", "ctl_text": "#f0f0f0",
    "ctl_off": "#9c9c9c", "ctl_edge": "#3a3a3a",
    "field": "#383838", "field_edge": "#8c8c8c",
    "menu": "#3f3f3f", "accent": "#ffa726", "on_accent": "#1a1a1a",
    "sel": "#333333",
}

THEMES: dict[str, dict[str, str]] = {
    DARK: CONTROLS | {
        "window": "#4a4a4a", "list": "#434343", "list_alt": "#494949", "text": "#e6e6e6",
        "head": "#333333", "head_text": "#e6e6e6", "line": "#333333",
        "box_edge": "#a0a0a0",
        "hint": "#c8c8c8", "warn": "#ffc46b", "error": "#ffaaa2", "ok": "#8fe0a0",
    },
    LIGHT: CONTROLS | {
        "window": "#b4b4b4", "list": "#c2c2c2", "list_alt": "#bababa", "text": "#141414",
        "head": "#5a5a5a", "head_text": "#f0f0f0", "line": "#8a8a8a",
        "box_edge": "#383838",
        "hint": "#383838", "warn": "#5a3200", "error": "#7a0016", "ok": "#0f4a1c",
    },
}

_current = DARK


def current() -> str:
    """Kennung des eingestellten Schemas (``dark`` oder ``light``)."""
    return _current


def color(name: str) -> QColor:
    """Farbe des eingestellten Schemas."""
    return QColor(THEMES[_current][name])


def saved(settings: QSettings) -> str:
    """Gespeichertes Schema; ohne Einstellung dunkel."""
    return LIGHT if settings.value(KEY_THEME) == LIGHT else DARK


def set_tone(widget: QWidget, tone: str) -> None:
    """Schriftfarbe nach Bedeutung: ``hint``, ``warn``, ``error`` oder ``ok``."""
    if widget.property("tone") == tone:
        return
    widget.setProperty("tone", tone)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def _palette(t: dict[str, str]) -> QPalette:
    pal = QPalette()
    role = QPalette.ColorRole
    for r, name in (
        (role.Window, "window"), (role.WindowText, "text"), (role.Base, "list"),
        (role.AlternateBase, "list_alt"), (role.Text, "text"), (role.Button, "ctl"),
        (role.ButtonText, "ctl_text"), (role.BrightText, "error"), (role.ToolTipBase, "menu"),
        (role.ToolTipText, "ctl_text"), (role.PlaceholderText, "hint"),
        (role.Highlight, "accent"), (role.HighlightedText, "on_accent"), (role.Link, "hint"),
        (role.Mid, "line"), (role.Dark, "line"), (role.Light, "window"),
        (role.Midlight, "window"), (role.Shadow, "line"),
    ):
        pal.setColor(r, QColor(t[name]))
    faded = QColor(t["text"])
    faded.setAlpha(120)
    for r in (role.WindowText, role.Text):
        pal.setColor(QPalette.ColorGroup.Disabled, r, faded)
    pal.setColor(QPalette.ColorGroup.Disabled, role.ButtonText, QColor(t["ctl_off"]))
    return pal


def _control_palette(t: dict[str, str]) -> QPalette:
    """Dunkle Felder mit heller Schrift, auch im hellen Schema."""
    return _palette(t | {"window": t["field"], "text": t["ctl_text"], "list": t["field"],
                         "list_alt": t["ctl"], "hint": "#b8b8b8", "line": t["field_edge"]})


_QSS = """
QToolTip { background: @menu; color: @ctl_text; border: 1px solid @field_edge; padding: 3px; }
QLabel[tone="hint"] { color: @hint; }
QLabel[tone="warn"] { color: @warn; }
QLabel[tone="error"] { color: @error; }
QLabel[tone="ok"] { color: @ok; }

QPushButton, QToolButton {
  background: @ctl; color: @ctl_text; border: 1px solid @ctl_edge; border-radius: 6px; }
QPushButton { padding: 4px 12px; min-height: 16px; }
QToolButton { padding: 2px 1px; }
QPushButton:hover, QToolButton:hover { background: @ctl_hover; border-color: @accent; }
QPushButton:pressed, QToolButton:pressed { background: @ctl_down; }
QPushButton:checked, QToolButton:checked, QPushButton:default {
  background: @ctl_down; border: 1px solid @accent; }
QPushButton:checked, QToolButton:checked { color: @accent; }
QPushButton:disabled, QToolButton:disabled { color: @ctl_off; border-color: @ctl; }
QToolButton[popupMode="1"] { padding-right: 14px; }
QToolButton::menu-button {
  border: none; border-left: 1px solid @ctl_edge; width: 14px;
  border-top-right-radius: 6px; border-bottom-right-radius: 6px; }
QToolButton::menu-arrow { image: url(@icons/ui_down.svg); width: 9px; height: 9px; }
QToolButton::menu-indicator { image: none; }

#ribbon_popup { background: @window; border: 1px solid @field_edge; }

QLineEdit, QPlainTextEdit, QTextEdit {
  background: @field; color: @ctl_text; border: 1px solid @field_edge; border-radius: 5px;
  selection-background-color: @accent; selection-color: @on_accent; }
QLineEdit { padding: 2px 5px; placeholder-text-color: #b8b8b8; }
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus { border-color: @accent; }
QLineEdit:disabled { color: @ctl_off; }
QAbstractSpinBox QLineEdit, QComboBox QLineEdit {
  background: transparent; border: none; padding: 0; }
QComboBox {
  background: @ctl; color: @ctl_text; border: 1px solid @ctl_edge; border-radius: 6px;
  padding: 2px 20px 2px 8px; min-height: 17px; }
QComboBox:hover, QComboBox:focus { border-color: @accent; }
QComboBox:disabled { color: @ctl_off; }
QComboBox::drop-down { border: none; width: 18px; }
QComboBox::down-arrow { image: url(@icons/ui_down.svg); width: 10px; height: 10px; }
QComboBox QAbstractItemView {
  background: @menu; color: @ctl_text; border: 1px solid @field_edge;
  selection-background-color: @sel; selection-color: @accent; }

QDialogButtonBox { dialogbuttonbox-buttons-have-icons: 0; }

QCheckBox::indicator, QGroupBox::indicator, QAbstractItemView::indicator {
  width: 13px; height: 13px; background: @field; border: 1px solid @box_edge;
  border-radius: 4px; }
QAbstractItemView::indicator { border-color: @field_edge; }
QCheckBox::indicator:checked, QGroupBox::indicator:checked,
QAbstractItemView::indicator:checked { image: url(@icons/ui_check.svg); }
QCheckBox::indicator:hover { border-color: @accent; }
QRadioButton::indicator {
  width: 12px; height: 12px; background: @field; border: 1px solid @box_edge;
  border-radius: 7px; }
QRadioButton::indicator:checked { image: url(@icons/ui_dot.svg); }

QTreeView, QListView, QTableView {
  background: @list; alternate-background-color: @list_alt; color: @text;
  border: 1px solid @line; border-radius: 4px; outline: none; }
QTreeView::item:selected, QListView::item:selected, QTableView::item:selected {
  background: @sel; color: @accent; }
QHeaderView::section {
  background: @head; color: @head_text; border: none; border-right: 1px solid @line;
  padding: 3px 6px; }
QDockWidget {
  color: @head_text; titlebar-close-icon: url(@icons/ui_close.svg);
  titlebar-normal-icon: url(@icons/ui_float.svg); }
QDockWidget::close-button, QDockWidget::float-button { border: none; background: transparent; }
QDockWidget::close-button:hover, QDockWidget::float-button:hover { background: @ctl_hover; }
QDockWidget::title { background: @head; padding: 5px 8px; }
QGroupBox {
  border: 1px solid @line; border-radius: 6px; margin-top: 9px; padding-top: 6px; }
QGroupBox::title { subcontrol-origin: margin; left: 9px; padding: 0 3px; }

QToolBar { border: none; spacing: 2px; }
QToolBar QLabel { color: @text; }
QTabWidget::pane { border: none; }
QTabBar { background: transparent; qproperty-drawBase: 0; }
QTabBar::tab {
  background: @ctl; color: @ctl_text; border: 1px solid @ctl_edge; margin: 1px;
  padding: 4px 10px; border-radius: 6px; }
QTabBar::tab:hover { background: @ctl_hover; }
QTabBar::tab:selected { background: @ctl_down; color: @accent; border-color: @accent; }

QMenu { background: @menu; color: @ctl_text; border: 1px solid @field_edge; padding: 3px; }
QMenu::item { padding: 4px 22px 4px 10px; border-radius: 4px; }
QMenu::item:selected { background: @ctl_hover; }
QMenu::item:disabled { color: @ctl_off; }
QMenu::separator { height: 1px; background: @ctl_hover; margin: 3px 6px; }
QMenu::indicator {
  width: 13px; height: 13px; margin-left: 5px; background: @field;
  border: 1px solid @field_edge; border-radius: 4px; }
QMenu::indicator:checked { image: url(@icons/ui_check.svg); }

QSplitter::handle { background: @line; }
QScrollBar { background: @window; border: none; }
QScrollBar:vertical { width: 12px; }
QScrollBar:horizontal { height: 12px; }
QScrollBar::handle { background: @ctl_hover; border-radius: 4px; margin: 2px; }
QScrollBar::handle:hover { background: @accent; }
QScrollBar::handle:vertical { min-height: 24px; }
QScrollBar::handle:horizontal { min-width: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QSlider::groove:horizontal { height: 4px; background: @field; border-radius: 2px; }
QSlider::sub-page:horizontal { background: @accent; border-radius: 2px; }
QSlider::handle:horizontal {
  width: 12px; margin: -5px 0; background: @ctl_text; border: 1px solid @field;
  border-radius: 6px; }
"""


def stylesheet(name: str) -> str:
    """Stylesheet des Schemas ``name``."""
    values = THEMES[name] | {"icons": (default_data_dir() / "icons" / "lightchip").as_posix()}
    text = _QSS
    for key in sorted(values, key=len, reverse=True):  # „ctl_hover“ vor „ctl“
        text = text.replace("@" + key, values[key])
    return text


def apply(name: str) -> None:
    """Schema für das ganze Programm einstellen."""
    global _current
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        return
    _current = name if name in THEMES else DARK
    if app.property("lightchip_theme") == _current:
        return  # schon eingestellt (alles neu zu zeichnen dauert)
    app.setProperty("lightchip_theme", _current)
    t = THEMES[_current]
    # Titelleiste und Systemdialoge passend; danach die eigene Palette setzen
    app.styleHints().setColorScheme(
        Qt.ColorScheme.Dark if _current == DARK else Qt.ColorScheme.Light)
    QApplication.setStyle("Fusion")  # gleiches Aussehen unter Windows und Linux
    QApplication.setPalette(_palette(t))
    fields = _control_palette(t)
    for cls in ("QAbstractSpinBox", "QLineEdit", "QPlainTextEdit", "QTextEdit", "QComboBox",
                "QMenu", "PieMenu"):
        QApplication.setPalette(fields, cls)  # type: ignore[arg-type]
    app.setStyleSheet(stylesheet(_current))
