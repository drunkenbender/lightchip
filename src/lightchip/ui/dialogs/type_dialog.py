"""Fenster „Element-Typ ändern“: von welchem Typ in welchen."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QGroupBox,
    QHBoxLayout,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from lightchip.ui import texts

SOURCES = ("geometry", "construction", "material", "text")
TARGETS = ("geometry", "construction", "material")


class TypeDialog(QDialog):
    """Zwei Spalten, Von und Nach."""

    def __init__(self, source: str = "geometry", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("type_dialog")
        self.setWindowTitle(texts.TOOL_CHANGE_TYPE)
        row = QHBoxLayout()
        self.source = self._column(row, texts.TYPE_FROM, SOURCES)
        self.target = self._column(row, texts.TYPE_TO, TARGETS)
        self.source[source].setChecked(True)
        self.target["geometry" if source != "geometry" else "construction"].setChecked(True)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                        | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.OPD_CANCEL)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        col = QVBoxLayout(self)
        col.addLayout(row)
        col.addWidget(self.buttons)
        for b in (*self.source.values(), *self.target.values()):
            b.toggled.connect(self._check)
        self._check()

    def _column(self, row: QHBoxLayout, title: str, keys: tuple[str, ...]
                ) -> dict[str, QRadioButton]:
        box = QGroupBox(title)
        col = QVBoxLayout(box)
        group = QButtonGroup(self)
        out = {}
        for key in keys:
            b = QRadioButton(texts.TYPE_NAMES[key])
            b.setToolTip(texts.TYPE_TIPS[key])
            group.addButton(b)
            col.addWidget(b)
            out[key] = b
        col.addStretch(1)
        row.addWidget(box)
        return out

    def _check(self, *_args: object) -> None:
        v = self.value()
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(
            v["source"] != v["target"])

    def value(self) -> dict[str, str]:
        """``{"source": …, "target": …}``"""
        def chosen(buttons: dict[str, QRadioButton]) -> str:
            return next((k for k, b in buttons.items() if b.isChecked()), "")

        return {"source": chosen(self.source), "target": chosen(self.target)}
