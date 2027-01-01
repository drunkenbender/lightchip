"""Maschinenkonfiguration unten in der linken Leiste (unter den Ebenen).

Zeigt die Äste Statisch, Werkzeugseite, Werkstückseite
und Spannmittel mit dem, was Lightchip schon kennt: Maschine, Werkzeuge und
Rohteil. Doppelklick öffnet „Maschine & Rohteil“.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QWidget

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine import Machine
from lightchip.cam.stock import Stock
from lightchip.ui import texts
from lightchip.ui.icons import icon


def _n(v: float) -> str:
    return f"{v:g}".replace(".", ",")


class MachineTree(QTreeWidget):
    """Baum Maschine / Werkzeuge / Rohteil / Spannmittel."""

    open_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("machine_tree")
        self.setHeaderLabel(texts.DOCK_MACHINE_TREE)
        self.setToolTip(texts.MT_HINT)
        self.itemDoubleClicked.connect(lambda _i, _c: self.open_requested.emit())

    def show_setup(self, machine: Machine, stock: Stock, tool_count: int,
                   fixtures: Sequence[Fixture] = ()) -> None:
        self.clear()
        static = QTreeWidgetItem(self, [texts.MT_STATIC])
        static.setIcon(0, icon("machine", on_list=True))
        QTreeWidgetItem(static, [texts.MT_MACHINE.format(name=machine.name)])
        tool_side = QTreeWidgetItem(self, [texts.MT_TOOL_SIDE])
        tool_side.setIcon(0, icon("tools", on_list=True))
        QTreeWidgetItem(tool_side, [texts.MT_TOOLS.format(count=tool_count)])
        work = QTreeWidgetItem(self, [texts.MT_WORK_SIDE])
        work.setIcon(0, icon("view3d", on_list=True))
        x, y, z = stock.size
        QTreeWidgetItem(work, [texts.MT_STOCK.format(x=_n(x), y=_n(y), z=_n(z))
                               + f", {stock.material}"])
        clamps = QTreeWidgetItem(self, [texts.MT_CLAMPS])
        for f in fixtures:
            QTreeWidgetItem(clamps, [f"{f.name} {_n(f.dx)} × {_n(f.dy)} × {_n(f.dz)} mm"])
        if not fixtures:
            QTreeWidgetItem(clamps, [texts.MT_NONE])
        self.expandAll()
