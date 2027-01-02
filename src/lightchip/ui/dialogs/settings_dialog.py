"""Fenster „Konfigurieren“ und „Raster/Ortho“."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from lightchip.ui import texts

OPTION_ORDER = ("tool_sides", "tools", "rapids", "path_arrows", "rapids_white", "holder", "solid",
                "break_points", "zero_in_zoom")
"""Anzeige-Optionen in Menü-Reihenfolge (Felder von ``canvas.DisplayOptions``)."""


def _buttons(dialog: QDialog) -> QDialogButtonBox:
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                           | QDialogButtonBox.StandardButton.Cancel)
    box.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
    box.accepted.connect(dialog.accept)
    box.rejected.connect(dialog.reject)
    return box


@dataclass
class Config:
    """Werte des Fensters „Konfigurieren“."""

    recent: int = 12
    splash: bool = True
    wheel_inverted: bool = False
    gradient: bool = True
    options: dict[str, bool] = field(default_factory=dict)
    updates: bool = True


class SettingsDialog(QDialog):
    """Einstellungen des Programms, nach Themen auf Reitern.

    ``links`` sind Knöpfe, die weitere Fenster öffnen (Tastenbelegung …):
    Reiter → Liste aus Beschriftung und Funktion.
    """

    def __init__(self, config: Config, links: dict[str, list[tuple[str, Callable[[], object]]]],
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("settings_dialog")
        self.setWindowTitle(texts.CFG_TITLE)
        self.resize(480, 400)
        self.tabs = QTabWidget()
        general = self._page(texts.CFG_GENERAL)
        self.recent = QSpinBox()
        self.recent.setRange(1, 50)
        self.recent.setValue(config.recent)
        general.addRow(texts.CFG_RECENT, self.recent)
        self.splash = self._check(general, texts.CFG_SPLASH, config.splash)
        self.updates = self._check(general, texts.CFG_UPDATES, config.updates)
        self.updates.setToolTip(texts.CFG_UPDATES_TIP)
        drawing = self._page(texts.CFG_DRAWING)
        self.wheel = self._check(drawing, texts.CFG_WHEEL, config.wheel_inverted)
        self.wheel.setToolTip(texts.CFG_WHEEL_TIP)
        self.gradient = self._check(drawing, texts.CFG_GRADIENT, config.gradient)
        display = self._page(texts.CFG_DISPLAY)
        self.options = {}
        for key in OPTION_ORDER:
            self.options[key] = self._check(display, texts.OPTION_NAMES[key], config.options[key])
            self.options[key].setToolTip(texts.OPTION_TIPS[key])
        pages = {"general": general, "drawing": drawing, "display": display}
        for name, items in links.items():
            for title, slot in items:
                button = QPushButton(title)
                button.clicked.connect(lambda _=False, run=slot: run())
                pages[name].addRow(button)
        col = QVBoxLayout(self)
        col.addWidget(self.tabs)
        col.addWidget(_buttons(self))

    def _page(self, title: str) -> QFormLayout:
        page = QWidget()
        form = QFormLayout(page)
        self.tabs.addTab(page, title)
        return form

    @staticmethod
    def _check(form: QFormLayout, title: str, on: bool) -> QCheckBox:
        box = QCheckBox(title)
        box.setChecked(on)
        form.addRow(box)
        return box

    def value(self) -> Config:
        """Einstellungen laut Fenster."""
        return Config(self.recent.value(), self.splash.isChecked(),
                      self.wheel.isChecked(), self.gradient.isChecked(),
                      {k: b.isChecked() for k, b in self.options.items()},
                      self.updates.isChecked())


class GridDialog(QDialog):
    """Rasterabstand in X und Y, dazu die Schalter für Raster- und Ortho-Fang."""

    def __init__(self, spacing: tuple[float, float] | None, grid_on: bool, ortho_on: bool,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("grid_dialog")
        self.setWindowTitle(texts.GRID_TITLE)
        self.auto = QCheckBox(texts.GRID_AUTO)
        self.auto.setToolTip(texts.GRID_AUTO_TIP)
        self.auto.setChecked(spacing is None)
        self.x_spin = self._spin(spacing[0] if spacing else 10.0)
        self.y_spin = self._spin(spacing[1] if spacing else 10.0)
        self.grid_on = QCheckBox(texts.GRID_SNAP)
        self.grid_on.setChecked(grid_on)
        self.ortho_on = QCheckBox(texts.GRID_ORTHO)
        self.ortho_on.setChecked(ortho_on)
        form = QFormLayout()
        form.addRow(self.auto)
        form.addRow(texts.GRID_X, self.x_spin)
        form.addRow(texts.GRID_Y, self.y_spin)
        form.addRow(self.grid_on)
        form.addRow(self.ortho_on)
        hint = QLabel(texts.GRID_HINT)
        hint.setWordWrap(True)
        col = QVBoxLayout(self)
        col.addLayout(form)
        col.addWidget(hint)
        col.addWidget(_buttons(self))
        self.auto.toggled.connect(self._changed)
        self._changed()

    @staticmethod
    def _spin(value: float) -> QDoubleSpinBox:
        box = QDoubleSpinBox()
        box.setRange(0.01, 10000.0)
        box.setDecimals(3)
        box.setSuffix(" mm")
        box.setValue(value)
        return box

    def _changed(self, *_args: object) -> None:
        for w in (self.x_spin, self.y_spin):
            w.setEnabled(not self.auto.isChecked())

    def spacing(self) -> tuple[float, float] | None:
        """Abstand in X und Y; None = passend zum Zoom."""
        return None if self.auto.isChecked() else (self.x_spin.value(), self.y_spin.value())
