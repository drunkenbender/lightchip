"""Frage beim Werkzeugwechsel in der Simulation.

Die Maschine (nur Simulation) steht am Werkzeugwechselpunkt. Wie an der echten
Maschine: Werkzeug einlegen, auf Wunsch messen, dann den Fräsvorgang starten.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from lightchip.ui import texts


class ToolChangeDialog(QDialog):
    def __init__(self, number: int, name: str, measure: bool = True,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("tool_change_dialog")
        self.setWindowTitle(texts.SIM_TOOL_ASK_TITLE)
        layout = QVBoxLayout(self)
        label = QLabel(texts.SIM_TOOL_ASK.format(number=number, name=name))
        label.setWordWrap(True)
        layout.addWidget(label)
        self.measure = QCheckBox(texts.SIM_TOOL_MEASURE)
        self.measure.setObjectName("tool_change_measure")
        self.measure.setChecked(measure)
        layout.addWidget(self.measure)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(texts.SIM_TOOL_START)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
