"""Fenster „Abrunden“ bzw. „Fase“.

Erst Radius bzw. Abstände und die Art wählen, dann OK: Bei „einzeln“ klickt man
die Ecken nacheinander an, bei „alle“ wählt man ganze Konturen (Klick oder
Rahmen) und schließt mit der rechten Maustaste ab. Beides läuft, bis die rechte
Maustaste ohne offene Auswahl oder Esc den Befehl beendet.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from lightchip.ui import texts


@dataclass(frozen=True, slots=True)
class CornerSettings:
    kind: str
    """"fillet" oder "chamfer"."""
    radius: float = 5.0
    d1: float = 4.0
    d2: float = 4.0
    all_corners: bool = False
    relief: bool = False
    """Abrunden: Ecken ausstellen (Freimachung statt Rundung)."""


def _spin(value: float) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(0.01, 10000.0)
    box.setDecimals(3)
    box.setSuffix(" mm")
    box.setValue(value)
    return box


class CornerDialog(QDialog):
    """Einstellungen für Abrunden oder Fase."""

    def __init__(self, kind: str, settings: QSettings | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.kind = kind
        self._settings = settings
        self.setObjectName(f"corner_dialog_{kind}")
        self.setWindowTitle(texts.TOOL_FILLET if kind == "fillet" else texts.TOOL_CHAMFER)
        key = f"corner/{kind}/"

        def stored(name: str, default: float) -> float:
            if settings is None:
                return default
            try:
                return float(settings.value(key + name, default))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                return default

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.radius = _spin(stored("radius", 5.0))
        self.radius.setObjectName("corner_radius_value")
        self.d1 = _spin(stored("d1", 4.0))
        self.d1.setObjectName("corner_d1")
        self.d2 = _spin(stored("d2", 4.0))
        self.d2.setObjectName("corner_d2")
        if kind == "fillet":
            form.addRow(texts.CORNER_RADIUS, self.radius)
        else:
            form.addRow(texts.CORNER_D1, self.d1)
            form.addRow(texts.CORNER_D2, self.d2)
        layout.addLayout(form)

        box = QGroupBox(texts.CORNER_GROUP)
        col = QVBoxLayout(box)
        self.single = QRadioButton(texts.CORNER_SINGLE)
        self.single.setObjectName("corner_single")
        self.all = QRadioButton(texts.CORNER_ALL)
        self.all.setObjectName("corner_all")
        group = QButtonGroup(self)
        group.addButton(self.single)
        group.addButton(self.all)
        all_stored = settings is not None and str(settings.value(key + "all", "false")) == "true"
        (self.all if all_stored else self.single).setChecked(True)
        col.addWidget(self.single)
        col.addWidget(self.all)
        layout.addWidget(box)
        self.relief = QCheckBox(texts.CORNER_RELIEF)
        self.relief.setObjectName("corner_relief")
        self.relief.setToolTip(texts.CORNER_RELIEF_TIP)
        if kind == "fillet":
            layout.addWidget(self.relief)
        else:
            self.relief.hide()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def value(self) -> CornerSettings:
        return CornerSettings(self.kind, self.radius.value(), self.d1.value(), self.d2.value(),
                              self.all.isChecked(), self.relief.isChecked())

    def accept(self) -> None:  # Qt-Methodenname
        if self._settings is not None:
            key = f"corner/{self.kind}/"
            v = self.value()
            self._settings.setValue(key + "radius", v.radius)
            self._settings.setValue(key + "d1", v.d1)
            self._settings.setValue(key + "d2", v.d2)
            self._settings.setValue(key + "all", "true" if v.all_corners else "false")
        super().accept()
