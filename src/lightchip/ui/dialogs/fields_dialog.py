"""Fenster mit den Eingaben eines Befehls (Reihe, Lochkreis, Ellipse, Verlängern …).

Welche Eingaben es gibt, steht beim Befehl (``ToolSpec.fields``). Die zuletzt
benutzten Werte werden gemerkt. Formen zeigen rechts eine Vorschau.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from lightchip.core.entities import Entity
from lightchip.core.shape import bounds
from lightchip.ui import texts
from lightchip.ui.canvas import COLOR_BG, COLOR_ENTITY, entity_path
from lightchip.ui.tools.base import Field, ToolSpec
from lightchip.ui.view_transform import ViewTransform


class ShapePreview(QWidget):
    """Kleine Vorschau von Geometrie, füllt das Feld immer aus."""

    def __init__(self, shapes: Callable[[], list[Entity]], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shapes = shapes
        self.setMinimumSize(220, 160)

    def paintEvent(self, event: QPaintEvent) -> None:  # Qt-Methodenname
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), COLOR_BG)
        try:
            shapes = self._shapes()
        except (ValueError, ZeroDivisionError):
            shapes = []
        if shapes:
            view = ViewTransform(float(self.width()), float(self.height()))
            view.fit(*bounds(shapes), margin=0.08)
            p.setPen(QPen(COLOR_ENTITY, 1.4))
            for e in shapes:
                p.drawPath(entity_path(view, e))
        p.end()


class FieldsDialog(QDialog):
    """Eingaben eines Befehls. ``values()`` liefert sie als Wörterbuch."""

    def __init__(self, spec: ToolSpec, settings: QSettings | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._settings = settings
        self.setObjectName(f"fields_{spec.key}")
        self.setWindowTitle(spec.title)
        self.inputs: dict[str, QCheckBox | QDoubleSpinBox | QSpinBox] = {}
        form = QFormLayout()
        for f in spec.fields:
            w = self._input(f, self._stored(f))
            w.setObjectName(f"field_{f.key}")
            w.setToolTip(f.tip)
            self.inputs[f.key] = w
            if isinstance(w, QCheckBox):
                form.addRow(w)
                w.toggled.connect(self._changed)
            else:
                form.addRow(f.label, w)
                w.valueChanged.connect(self._changed)
        row = QHBoxLayout()
        row.addLayout(form)
        self.preview: ShapePreview | None = None
        make = spec.preview
        if make is not None:
            self.preview = ShapePreview(lambda: make(self.values()))
            row.addWidget(self.preview, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        col = QVBoxLayout(self)
        col.addLayout(row)
        hint = QLabel(texts.FIELDS_HINT.get(spec.key, ""))
        hint.setWordWrap(True)
        hint.setVisible(bool(hint.text()))
        col.addWidget(hint)
        col.addWidget(buttons)
        self._changed()

    def _stored(self, f: Field) -> float | bool:
        if self._settings is None:
            return f.default
        value: Any = self._settings.value(f"command/{self.spec.key}/{f.key}", f.default)
        if f.kind == "bool":
            return str(value).lower() in ("true", "1")
        try:
            return float(value)
        except (TypeError, ValueError):
            return f.default

    @staticmethod
    def _input(f: Field, value: float | bool) -> QCheckBox | QDoubleSpinBox | QSpinBox:
        if f.kind == "bool":
            box = QCheckBox(f.label)
            box.setChecked(bool(value))
            return box
        if f.kind == "int":
            whole = QSpinBox()
            whole.setRange(int(f.low), int(f.high))
            whole.setValue(int(value))
            return whole
        spin = QDoubleSpinBox()
        spin.setRange(f.low, f.high)
        spin.setDecimals(3)
        spin.setSuffix({"mm": " mm", "angle": "°"}.get(f.kind, ""))
        spin.setValue(float(value))
        spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        return spin

    def _changed(self, *_args: object) -> None:
        for f in self.spec.fields:
            if f.active:
                box = self.inputs[f.active.lstrip("!")]
                assert isinstance(box, QCheckBox)
                self.inputs[f.key].setEnabled(box.isChecked() != f.active.startswith("!"))
        if self.preview is not None:
            self.preview.update()

    def values(self) -> dict[str, Any]:
        """Jetzige Werte (Zahlen bzw. Ja/Nein)."""
        return {key: w.isChecked() if isinstance(w, QCheckBox) else w.value()
                for key, w in self.inputs.items()}

    def accept(self) -> None:
        """Werte merken und schließen."""
        if self._settings is not None:
            for key, value in self.values().items():
                self._settings.setValue(f"command/{self.spec.key}/{key}", value)
        super().accept()
