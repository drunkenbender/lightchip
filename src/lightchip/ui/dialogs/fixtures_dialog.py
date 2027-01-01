"""Fenster „Spannmittel“.

Vakuumtisch, Maschinenschraubstock oder Spanneisen mit Maßen und Lage. Lage
X/Y = linke untere Ecke in Zeichnungskoordinaten, Z = Unterkante (Z 0 ist die
Oberseite des Rohteils). Die Spannmittel erscheinen in Zeichnung, 3D-Ansicht
und Simulation.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from lightchip.cam.fixtures import KINDS, Fixture, preset
from lightchip.ui import texts
from lightchip.ui.theme import set_tone

COLUMNS = ("kind", "name", "x", "y", "z", "dx", "dy", "dz")


class FixturesDialog(QDialog):
    """Liste der Spannmittel bearbeiten; :meth:`fixtures` liefert das Ergebnis."""

    def __init__(self, fixtures: list[Fixture], stock_size: tuple[float, float, float],
                 stock_lo: tuple[float, float], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("fixtures_dialog")
        self.setWindowTitle(texts.FIX_TITLE)
        self.stock_size = stock_size
        self.stock_lo = stock_lo
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setObjectName("fixtures_table")
        self.table.setHorizontalHeaderLabels(list(texts.FIX_COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        add_row = QHBoxLayout()
        for kind in KINDS:
            b = QPushButton(texts.FIX_ADD.format(name=texts.FIX_KIND_NAMES[kind]))
            b.setObjectName(f"fix_add_{kind}")
            b.clicked.connect(lambda _=False, k=kind: self.add(k))
            add_row.addWidget(b)
        remove = QPushButton(texts.FIX_REMOVE)
        remove.setObjectName("fix_remove")
        remove.clicked.connect(self.remove_current)
        add_row.addStretch(1)
        add_row.addWidget(remove)
        hint = QLabel(texts.FIX_HINT)
        hint.setWordWrap(True)
        set_tone(hint, "hint")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(add_row)
        layout.addWidget(self.table, 1)
        layout.addWidget(hint)
        layout.addWidget(buttons)
        self.resize(820, 340)
        for f in fixtures:
            self._append(f)

    def _spin(self, value: float, lo: float = -10000.0) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(lo, 10000.0)
        s.setDecimals(1)
        s.setSuffix(" mm")
        s.setValue(value)
        return s

    def _append(self, f: Fixture) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        kind = QComboBox()
        for k in KINDS:
            kind.addItem(texts.FIX_KIND_NAMES[k], k)
        kind.setCurrentIndex(max(0, KINDS.index(f.kind) if f.kind in KINDS else 0))
        self.table.setCellWidget(row, 0, kind)
        self.table.setCellWidget(row, 1, QLineEdit(f.name))
        for col, value in enumerate((f.x, f.y, f.z), start=2):
            self.table.setCellWidget(row, col, self._spin(value))
        for col, value in enumerate((f.dx, f.dy, f.dz), start=5):
            self.table.setCellWidget(row, col, self._spin(value, 0.1))
        self.table.resizeColumnsToContents()

    def add(self, kind: str) -> None:
        """Neues Spannmittel mit Vorgabemaßen passend zum Rohteil."""
        self._append(preset(kind, self.stock_size, self.stock_lo))

    def remove_current(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            row = self.table.rowCount() - 1
        if row >= 0:
            self.table.removeRow(row)

    def fixtures(self) -> list[Fixture]:
        out: list[Fixture] = []
        for row in range(self.table.rowCount()):
            kind = self.table.cellWidget(row, 0)
            name = self.table.cellWidget(row, 1)
            spins = [self.table.cellWidget(row, c) for c in range(2, 8)]
            assert isinstance(kind, QComboBox) and isinstance(name, QLineEdit)
            vals = [s.value() for s in spins if isinstance(s, QDoubleSpinBox)]
            k = str(kind.currentData())
            out.append(Fixture(k, name.text().strip() or texts.FIX_KIND_NAMES[k], *vals))
        return out
