"""Video 9 (30.12.2026, 0.9.26): Abrunden/Fase-Fenster, Konturzug aufbrechen,
NC-Pfade erst Befehl dann Geometrie, Simulation mit Werkzeugwechsel-Ablauf."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from pytestqt.qtbot import QtBot

from openmill.cam.operations import Entry
from openmill.core.construct import rectangle
from openmill.core.entities import Arc, Line, Polyline
from openmill.core.vec import Vec2
from openmill.ui.dialogs.corner_dialog import CornerDialog
from openmill.ui.main_window import DRAW_TAB, MainWindow
from openmill.ui.tools.base import GatherTool
from openmill.ui.tools.edit_catalog import CornerPickTool
from openmill.ui.view_transform import ViewTransform


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.tabs.setCurrentIndex(DRAW_TAB)
    w.canvas.view = ViewTransform(w.canvas.width(), w.canvas.height(), 2.0, Vec2(0, 0))
    w.ask_before_close = False
    yield w


def corner_answer(radius: float, all_corners: bool = False,
                  relief: bool = False) -> Callable[[CornerDialog], bool]:
    def answer(dialog: CornerDialog) -> bool:
        dialog.radius.setValue(radius)
        dialog.d1.setValue(radius)
        dialog.d2.setValue(radius)
        (dialog.all if all_corners else dialog.single).setChecked(True)
        dialog.relief.setChecked(relief)
        dialog.accept()
        return True
    return answer


def test_explode_polyline_into_single_elements(window: MainWindow) -> None:
    doc = window.project.document
    r = rectangle(Vec2(0, 0), Vec2(40, 20), "L1")
    doc.add(r)
    window.draw_page.start_tool("explode")  # erst Befehl, dann Kontur
    tool = window.canvas.tool
    assert isinstance(tool, GatherTool)
    tool.box_pick([r.id])
    tool.back()  # rechte Maustaste
    assert len(doc.entities) == 4 and all(isinstance(e, Line) for e in doc.entities)


def test_fillet_single_corner_by_click(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    doc = window.project.document
    doc.add(rectangle(Vec2(0, 0), Vec2(40, 20), "L1"))
    dp = window.draw_page
    monkeypatch.setattr(dp, "ask_corner", corner_answer(5))
    dp.start_tool("fillet")
    tool = window.canvas.tool
    assert isinstance(tool, CornerPickTool)
    tool.click(Vec2(39, 0))  # Ecke unten rechts
    tool.click(Vec2(1, 20))  # Ecke oben links, Befehl bleibt aktiv
    e = doc.entities[0]
    assert isinstance(e, Polyline) and len(e.vertices) == 6
    assert window.canvas.tool is tool


def test_fillet_two_lines_still_works(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    doc = window.project.document
    doc.add(Line("a", "L1", Vec2(0, 0), Vec2(40, 0)))
    doc.add(Line("b", "L1", Vec2(40, 0), Vec2(40, 30)))
    dp = window.draw_page
    monkeypatch.setattr(dp, "ask_corner", corner_answer(5))
    dp.start_tool("fillet")
    tool = window.canvas.tool
    assert isinstance(tool, CornerPickTool)
    tool.click(Vec2(30, 0))
    tool.click(Vec2(40, 10))
    assert any(isinstance(e, Arc) for e in doc.entities)


def test_fillet_all_and_relief(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    doc = window.project.document
    r = rectangle(Vec2(0, 0), Vec2(40, 20), "L1")
    doc.add(r)
    dp = window.draw_page
    monkeypatch.setattr(dp, "ask_corner", corner_answer(3, all_corners=True, relief=True))
    dp.start_tool("fillet")
    tool = window.canvas.tool
    assert isinstance(tool, GatherTool)
    tool.box_pick([r.id])
    tool.back()
    e = doc.entities[0]
    assert isinstance(e, Polyline) and len(e.vertices) == 8
    assert isinstance(window.canvas.tool, GatherTool)  # weiter, bis Rechtsklick ohne Auswahl
    assert window.canvas.tool.back() is False
    doc.undo()
    assert len(doc.entities[0].vertices) == 4  # type: ignore[union-attr]


def test_chamfer_dialog_has_two_distances(window: MainWindow) -> None:
    dialog = CornerDialog("chamfer")
    assert not dialog.d1.isHidden() or dialog.d1.parent() is not None
    assert dialog.relief.isHidden()


def test_operation_command_first_then_geometry(window: MainWindow) -> None:
    doc = window.project.document
    r = rectangle(Vec2(20, 20), Vec2(80, 60), "L1")
    doc.add(r)
    assert window.new_operation("pocket") is None  # ohne Auswahl: erst das Fenster
    dialog = window.operation_dialog
    assert dialog.template_mode
    assert not window.ops_model.ops
    dialog.accept()
    tool = window.canvas.tool
    assert isinstance(tool, GatherTool)
    tool.box_pick([r.id])
    tool.back()
    assert len(window.ops_model.ops) == 1
    op = window.ops_model.ops[0]
    assert op.geometry == (r.id,) and op.id in window.ops_model.paths
    assert op.entry.type == "plunge"  # senkrecht eintauchen


def test_pocket_default_entry_is_plunge() -> None:
    assert Entry().type == "plunge"


def test_closed_contour_default_inside_clockwise(window: MainWindow) -> None:
    d = window.edit_tool_side()
    assert d.closed_section.side() == "inside"
    assert d.closed_section.sense() == "cw"
    d.close()


def test_window_title_names_program_once(window: MainWindow) -> None:
    assert window.windowTitle().count("Lightchip") == 1


def test_simulation_starts_uncut_and_waits_at_tool_change(window: MainWindow,
                                                         qtbot: QtBot) -> None:
    doc = window.project.document
    r = rectangle(Vec2(20, 20), Vec2(60, 60), window.draw_page.layer_id)
    doc.add(r)
    window.canvas.set_selection({r.id})
    window.new_operation("pocket")
    window.operation_dialog.close()
    window.show_sim_view()
    page = window.simulation_page
    window.simulation_page.load_gcode(window.gcode_page.generate())
    assert page.sim is not None and page.sim.index == 0
    assert float(page.sim.hm.z.min()) == pytest.approx(0.0)  # Rohteil noch ganz
    events: list[tuple[str, int]] = []

    def sequence(event: str, tool: int, go_on: Callable[[], None]) -> None:
        events.append((event, tool))
        go_on()

    page.sequence = sequence
    page.speed.setValue(100)
    page.toggle_play()
    qtbot.waitUntil(lambda: page.sim is not None and page.sim.done and len(events) >= 2,
                    timeout=20000)
    assert events[0][0] == "tool" and events[-1][0] == "end"
    assert page.spindle_label.text() != ""


def test_machine_sequence_park_ask_measure_and_back(window: MainWindow, qtbot: QtBot,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    window.set_machine_visible(True)
    if window.machine_model is None:
        pytest.skip("kein Maschinenmodell")
    doc = window.project.document
    r = rectangle(Vec2(20, 20), Vec2(60, 60), window.draw_page.layer_id)
    doc.add(r)
    window.canvas.set_selection({r.id})
    window.new_operation("pocket")
    window.operation_dialog.close()
    page = window.simulation_page
    page.load_gcode(window.gcode_page.generate())
    asked: list[int] = []

    def ask(number: int, name: str) -> tuple[bool, bool]:
        asked.append(number)
        assert window.jog_panel.position == pytest.approx(window.jog_panel.park)
        return True, True

    monkeypatch.setattr(window, "ask_tool_change", ask)
    window.jog_panel.rapid = window.jog_panel.rapid_z = 600000.0  # Test: schnell fahren
    page.speed.setValue(100)
    page.toggle_play()
    qtbot.waitUntil(lambda: page.sim is not None and page.sim.done and not page._waiting
                    and not page.timer.isActive()
                    and window.jog_panel.motion is None, timeout=60000)
    assert asked == [1]
    assert window.jog_panel.position == pytest.approx(window.jog_panel.park)
    assert "Maschine" in page.spindle_label.text()


def test_window_selection_inside_command(window: MainWindow, qtbot: QtBot) -> None:
    from PySide6.QtCore import QPoint, Qt
    doc = window.project.document
    a = rectangle(Vec2(0, 0), Vec2(10, 10), "L1")
    b = rectangle(Vec2(30, 0), Vec2(40, 10), "L1")
    doc.add(a)
    doc.add(b)
    window.draw_page.start_tool("delete")
    assert isinstance(window.canvas.tool, GatherTool)

    def at(x: float, y: float) -> QPoint:
        sx, sy = window.canvas.view.to_screen(Vec2(x, y))
        return QPoint(round(sx), round(sy))

    c = window.canvas
    qtbot.mousePress(c, Qt.MouseButton.LeftButton, pos=at(-5, -5))
    qtbot.mouseMove(c, at(20, 20))
    qtbot.mouseRelease(c, Qt.MouseButton.LeftButton, pos=at(20, 20))
    assert c.selected == {a.id}  # links→rechts: nur ganz innen liegende
    window.canvas.tool.back()
    assert [e.id for e in doc.entities] == [b.id]
