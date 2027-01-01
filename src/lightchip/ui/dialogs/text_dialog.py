"""Fenster „Text“: Inhalt, Schrift, Lage, Ausrichtung und Maße mit Vorschau."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from PySide6.QtCore import QSettings
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFontComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from lightchip.core.entities import Entity
from lightchip.core.textitem import ALIGNMENTS, TextItem
from lightchip.core.vec import Vec2
from lightchip.ui import texts
from lightchip.ui.dialogs.fields_dialog import ShapePreview
from lightchip.ui.text_outline import outlines

KEY_FONT = "text/font"
"""Standardschrift (Projekt → Schriftarten)."""


def _spin(low: float, high: float, suffix: str = " mm") -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(low, high)
    box.setDecimals(3)
    box.setSuffix(suffix)
    return box


class TextDialog(QDialog):
    """Neuen Text anlegen oder einen vorhandenen ändern."""

    def __init__(self, item: TextItem | None = None, settings: QSettings | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self.editing = item is not None
        self.item = item if item is not None else self._last()
        self.setObjectName("text_dialog")
        self.setWindowTitle(texts.TOOL_TEXT_EDIT if self.editing else texts.TOOL_TEXT)
        self.resize(760, 460)

        self.edit = QPlainTextEdit(self.item.text)
        self.edit.setObjectName("text_input")
        self.edit.setMaximumHeight(90)
        self.edit.setPlaceholderText(texts.TXT_PLACEHOLDER)
        self.font_box = QFontComboBox()
        if self.item.font:
            self.font_box.setCurrentFont(QFont(self.item.font))
        self.bold = QCheckBox(texts.TXT_BOLD)
        self.bold.setChecked(self.item.bold)
        self.italic = QCheckBox(texts.TXT_ITALIC)
        self.italic.setChecked(self.item.italic)

        self.at_point = QRadioButton(texts.TXT_AT_POINT)
        self.on_path = QRadioButton(texts.TXT_ON_PATH)
        self.on_path.setToolTip(texts.TXT_ON_PATH_TIP)
        (self.on_path if self.item.path is not None else self.at_point).setChecked(True)
        self.angle = _spin(-360, 360, "°")
        self.angle.setValue(self.item.angle)

        self.align = QComboBox()
        for key in ALIGNMENTS:
            self.align.addItem(texts.TXT_ALIGN[key], key)
        self.align.setCurrentIndex(ALIGNMENTS.index(self.item.align))
        self.fit_length = _spin(0.1, 100000)
        self.fit_length.setValue(self.item.fit_length or 100.0)

        self.height_box = _spin(0.1, 10000)
        self.height_box.setObjectName("text_height")
        self.height_box.setValue(self.item.height)
        self.width_scale = _spin(0.05, 20, "")
        self.width_scale.setValue(self.item.width_scale)
        self.gap = _spin(-1000, 1000)
        self.gap.setValue(self.item.gap)
        self.line_spacing = _spin(0.1, 20, " × " + texts.TXT_HEIGHT)
        self.line_spacing.setValue(self.item.line_spacing)

        font_group = QGroupBox(texts.TXT_FONT)
        f = QFormLayout(font_group)
        f.addRow(self.font_box)
        style = QHBoxLayout()
        style.addWidget(self.bold)
        style.addWidget(self.italic)
        f.addRow(style)
        place = QGroupBox(texts.TXT_PLACE)
        f = QFormLayout(place)
        f.addRow(self.at_point)
        f.addRow(self.on_path)
        f.addRow(texts.F_ROTATION, self.angle)
        place.setEnabled(not self.editing or self.item.path is None)
        self.at_point.setVisible(not self.editing)
        self.on_path.setVisible(not self.editing)
        size = QGroupBox(texts.TXT_SIZE)
        f = QFormLayout(size)
        f.addRow(texts.TXT_HEIGHT, self.height_box)
        f.addRow(texts.TXT_WIDTH, self.width_scale)
        f.addRow(texts.TXT_GAP, self.gap)
        f.addRow(texts.TXT_LINES, self.line_spacing)
        f.addRow(texts.TXT_ALIGN_LABEL, self.align)
        f.addRow(texts.TXT_FIT, self.fit_length)

        self.preview = ShapePreview(self._preview)
        left = QVBoxLayout()
        left.addWidget(font_group)
        left.addWidget(place)
        left.addStretch(1)
        row = QHBoxLayout()
        row.addLayout(left)
        row.addWidget(size)
        row.addWidget(self.preview, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        col = QVBoxLayout(self)
        col.addWidget(self.edit)
        col.addLayout(row, 1)
        col.addWidget(buttons)

        self.edit.textChanged.connect(self._changed)
        self.font_box.currentFontChanged.connect(self._changed)
        for b in (self.bold, self.italic, self.at_point, self.on_path):
            b.toggled.connect(self._changed)
        for w in (self.angle, self.fit_length, self.height_box, self.width_scale, self.gap,
                  self.line_spacing):
            w.valueChanged.connect(self._changed)
        self.align.currentIndexChanged.connect(self._changed)
        self._changed()

    def _last(self) -> TextItem:
        """Zuletzt benutzte Maße und die Standardschrift."""
        s = self._settings
        if s is None:
            return TextItem("", "")

        def number(key: str, default: float) -> float:
            value: Any = s.value(f"text/{key}", default)
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

        return TextItem("", "", font=str(s.value(KEY_FONT, "") or ""),
                        height=max(0.1, number("height", 10.0)), gap=number("gap", 0.0),
                        width_scale=max(0.05, number("width_scale", 1.0)))

    def value(self) -> TextItem:
        """Angaben laut Fenster; Gruppe, Lage und Geometrie bleiben wie vorher."""
        angle = 0.0 if self.on_path.isChecked() else self.angle.value()
        return replace(
            self.item, text=self.edit.toPlainText().rstrip(),
            font=self.font_box.currentFont().family(), bold=self.bold.isChecked(),
            italic=self.italic.isChecked(), height=self.height_box.value(),
            width_scale=self.width_scale.value(), gap=self.gap.value(),
            line_spacing=self.line_spacing.value(), angle=angle,
            align=str(self.align.currentData()), fit_length=self.fit_length.value())

    def _preview(self) -> list[Entity]:
        item = self.value()
        if not item.text.strip():
            return []
        return outlines(replace(item, text=item.text[:200], position=Vec2(0.0, 0.0)), "")

    def _changed(self, *_args: object) -> None:
        self.fit_length.setEnabled(self.align.currentData() == "fit")
        self.angle.setEnabled(not self.on_path.isChecked())
        self.ok.setEnabled(bool(self.edit.toPlainText().strip()))
        self.preview.update()

    def accept(self) -> None:
        """Maße für den nächsten Text merken."""
        if self._settings is not None and not self.editing:
            item = self.value()
            for key in ("font", "height", "gap", "width_scale"):
                self._settings.setValue(f"text/{key}", getattr(item, key))
        super().accept()


class FontDialog(QDialog):
    """Schrift für neue Texte wählen, mit Vorschau der Umrisse."""

    def __init__(self, name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("font_dialog")
        self.setWindowTitle(texts.ACT_FONTS)
        self.resize(420, 300)
        self.font_box = QFontComboBox()
        if name:
            self.font_box.setCurrentFont(QFont(name))
        self.preview = ShapePreview(
            lambda: outlines(TextItem("", "Lightchip 123", font=self.name()), ""))
        self.font_box.currentFontChanged.connect(lambda _f: self.preview.update())
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        col = QVBoxLayout(self)
        col.addWidget(QLabel(texts.FONTS_LABEL))
        col.addWidget(self.font_box)
        col.addWidget(self.preview, 1)
        col.addWidget(buttons)

    def name(self) -> str:
        """Gewählte Schrift."""
        return self.font_box.currentFont().family()
