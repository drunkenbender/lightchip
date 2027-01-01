"""Kontur mit Frässeite zwischendurch, Meldung ohne Fräspfad, „Zum Anfang“ am Parkpunkt."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtWidgets import QMessageBox
from pytestqt.qtbot import QtBot

from lightchip.core.construct import rectangle
from lightchip.core.entities import Polyline
from lightchip.core.vec import Vec2
from lightchip.ui import texts
from lightchip.ui.main_window import MainWindow
from lightchip.ui.tools.base import GatherTool

LEFT, RIGHT = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "einstellungen.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.ask_before_close = False
    yield w


def add_square(w: MainWindow, size: float) -> Polyline:
    sq = rectangle(Vec2(20, 20), Vec2(20 + size, 20 + size), w.draw_page.layer_id)
    w.project.document.add(sq)
    w.zoom_all()
    return sq


def at(w: MainWindow, x: float, y: float) -> QPoint:
    sx, sy = w.canvas.view.to_screen(Vec2(x, y))
    return QPoint(round(sx), round(sy))


@pytest.mark.parametrize("end", ["rechts", "esc", "schließen"])
def test_tool_side_while_picking_keeps_contour(window: MainWindow, qtbot: QtBot,
                                               end: str) -> None:
    sq = add_square(window, 60)
    action = window.nc_actions["profile"]
    assert action.text() == "Kontur"
    action.trigger()
    window.operation_dialog.accept()
    dialog = window.edit_tool_side()  # dorthin verweist das Fenster der Kontur
    qtbot.mouseClick(window.canvas, LEFT, pos=at(window, 50, 20))
    if end == "rechts":
        qtbot.mouseClick(window.canvas, RIGHT, pos=at(window, 50, 50))
    elif end == "esc":
        window.draw_page.escape()
    else:
        dialog.close()
    qtbot.waitUntil(lambda: isinstance(window.canvas.tool, GatherTool))
    assert window.canvas.selected == {sq.id}
    qtbot.mouseClick(window.canvas, RIGHT, pos=at(window, 50, 50))
    assert len(window.ops_model.ops) == 1
    op = window.ops_model.ops[0]
    assert op.side == "inside"
    assert window.ops_model.paths[op.id].motions()
    assert [p.op_id for p in window.canvas.toolpaths] == [op.id]


def test_tool_side_alone_starts_nothing(window: MainWindow, qtbot: QtBot) -> None:
    add_square(window, 60)
    window.new_operation("profile")
    window.operation_dialog.accept()
    window.draw_page.escape()  # Kontur abgebrochen
    window.edit_tool_side().close()
    qtbot.wait(20)
    assert window.canvas.tool is None and not window.ops_model.ops


def test_no_path_says_why(window: MainWindow) -> None:
    sq = add_square(window, 8)  # zu klein für Ø 10 innen
    window.project.document.set_tool_side([sq.id], "inside", "climb")
    window.canvas.set_selection({sq.id})
    window.new_operation("profile")
    window.operation_dialog.accept()
    box = window.findChild(QMessageBox, "no_path_box")
    assert box is not None and "zu klein" in box.text()
    box.close()


def test_rewind_jumps_to_park(window: MainWindow) -> None:
    page = window.simulation_page
    assert not page.reset_button.isEnabled()
    combo = window.project_page.machine_combo
    combo.setCurrentIndex(combo.findData("haase_al1065"))
    window.set_machine_visible(True)
    jog = window.jog_panel
    park = (840.0, 640.0, 124.0)
    jog.set_pos((100.0, 100.0, 124.0))
    page.reset_button.click()  # geht auch ohne Programm
    assert jog.position == park

    sq = add_square(window, 60)
    window.canvas.set_selection({sq.id})
    window.new_operation("profile")
    window.operation_dialog.accept()
    page.load_gcode(window.gcode_page.generate())
    page.to_end()
    assert jog.position != park
    went_on: list[bool] = []
    window._travel((100.0, 100.0, 124.0), lambda: went_on.append(True))
    page.reset_button.click()
    assert jog.position == park and jog.motion is None and not went_on
    assert window._after_travel is None
    assert page.sim is not None and page.sim.index == 0
    assert page.spindle_label.text() == texts.SIM_SPINDLE_MACHINE.format(x=840, y=640, z=124)
    if page.solid is not None:
        assert page.solid.current_machine_pos() == park


def test_each_contour_keeps_its_own_side(window: MainWindow) -> None:
    """Verschiedene Frässeiten in einer Bearbeitung: jede Kontur auf ihrer Seite."""
    doc = window.project.document
    layer = window.draw_page.layer_id
    a = rectangle(Vec2(0, 0), Vec2(60, 60), layer)
    b = rectangle(Vec2(100, 0), Vec2(160, 60), layer)
    doc.add(a)
    doc.add(b)
    doc.set_tool_side([a.id], "outside", "climb")
    doc.set_tool_side([b.id], "inside", "climb")
    window.canvas.set_selection({a.id, b.id})
    window.new_operation("profile")
    window.operation_dialog.accept()
    op = window.ops_model.ops[0]

    def cut_x() -> tuple[list[float], list[float]]:
        xs = [m.x for m in window.ops_model.paths[op.id].motions() if m.z < 0]
        return [x for x in xs if x < 80], [x for x in xs if x > 80]

    left, right = cut_x()
    radius = window.store.tools[op.tool].radius
    assert (min(left), max(left)) == pytest.approx((-radius, 60 + radius), abs=0.02)
    assert (min(right), max(right)) == pytest.approx((100 + radius, 160 - radius), abs=0.02)
    first = next(m for m in window.ops_model.paths[op.id].motions() if m.z < 0)
    assert first.x > 80  # innen vor außen

    doc.set_tool_side([b.id], "outside", "climb")
    doc.set_tool_side([a.id], "inside", "climb")  # geändert: Bahn zieht nach
    window.ops_model.compute_stale()
    left, right = cut_x()
    assert min(left) == pytest.approx(radius, abs=0.02)
    assert max(right) == pytest.approx(160 + radius, abs=0.02)
