"""M8: Reiter „6 Simulation“ und „7 G-Code ausgeben“."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt
from pytestqt.qtbot import QtBot

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine_model import Point
from lightchip.cam.toolpath import ToolChange
from lightchip.core.construct import rectangle
from lightchip.core.vec import Vec2
from lightchip.sim.checks import CheckWarning
from lightchip.ui import texts
from lightchip.ui.main_window import GCODE_TAB, SIM_TAB, MainWindow, page_widget
from lightchip.ui.simulation_page import SimulationPage
from lightchip.ui.solid_view import SolidSimView


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "einstellungen.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.ask_before_close = False
    yield w


def add_pocket(w: MainWindow, x: float = 20, y: float = 30, size: float = 50) -> str:
    sq = rectangle(Vec2(x, y), Vec2(x + size, y + size), w.draw_page.layer_id)
    w.project.document.add(sq)
    w.canvas.set_selection({sq.id})
    op = w.new_operation("pocket")
    assert op is not None
    w.operation_dialog.close()
    return op.id


def test_tabs_exist(window: MainWindow) -> None:
    assert page_widget(window.tabs, SIM_TAB) is window.simulation_page
    assert window.tabs.widget(GCODE_TAB) is window.gcode_page


def test_gcode_tab_generates_in_workshop_format(window: MainWindow, tmp_path: Path) -> None:
    add_pocket(window)
    window.tabs.setCurrentIndex(GCODE_TAB)
    page = window.gcode_page
    lines = page.editor.toPlainText().splitlines()
    assert lines[:3] == ["N10 G53 G71", "N20 G40 G90", "N30 T1 D10"]
    assert lines[-1].endswith("M30")
    assert page.save_button.isEnabled()
    assert "Laufzeit" in page.info.text()
    assert page.save_to(tmp_path / "teil")
    data = (tmp_path / "teil.anc").read_bytes()
    assert data.startswith(b"N10 G53 G71\r\nN20 G40 G90\r\n")


def test_gcode_tab_without_operations(window: MainWindow) -> None:
    window.tabs.setCurrentIndex(GCODE_TAB)
    assert window.gcode_page.info.text() == texts.GC_NO_OPS
    assert not window.gcode_page.save_button.isEnabled()
    # Maschine hat noch keine Werte → Hinweis
    assert "Maschine" in window.gcode_page.hints.item(0).text()


def test_new_operation_marks_gcode_stale(window: MainWindow) -> None:
    window.tabs.setCurrentIndex(GCODE_TAB)
    assert window.gcode_page.text == ""
    window.tabs.setCurrentIndex(0)
    add_pocket(window)
    assert window.gcode_page.stale
    window.tabs.setCurrentIndex(GCODE_TAB)
    assert window.gcode_page.text.startswith("N10")


def test_simulation_tab_removes_material(window: MainWindow) -> None:
    add_pocket(window)
    window.project.stock = window.project.stock  # Rohteil wie im Projekt (Standard 420×300×35)
    window.tabs.setCurrentIndex(SIM_TAB)
    page = window.simulation_page
    # vor dem Abspielen unbearbeitetes Rohteil
    assert page.sim is not None and page.sim.index == 0
    assert page.sim.hm.z.min() == pytest.approx(0.0)
    page.to_end()
    assert page.sim.done
    assert page.sim.hm.z.min() == pytest.approx(window.project.operations[0].depth)
    assert texts.SIM_RUNTIME.split("{")[0] in page.runtime_label.text()
    page.rewind()
    assert page.sim.hm.z.min() == pytest.approx(0.0)
    page.single_step()
    assert page.sim.index > 0
    page.to_end()
    assert page.sim.done
    assert page.line_label.text().startswith("Zeile")


def test_play_and_pause(window: MainWindow, qtbot: QtBot) -> None:
    add_pocket(window)
    window.tabs.setCurrentIndex(SIM_TAB)
    page = window.simulation_page
    page.rewind()
    page.speed.setValue(1)
    page.toggle_play()
    assert page.play_button.text() == texts.SIM_PAUSE
    qtbot.waitUntil(lambda: page.sim is not None and page.sim.index > 0, timeout=3000)
    page.toggle_play()
    assert page.play_button.text() == texts.SIM_START
    assert not page.timer.isActive()


def test_simulate_button_on_gcode_tab(window: MainWindow) -> None:
    add_pocket(window)
    window.tabs.setCurrentIndex(GCODE_TAB)
    window.gcode_page.sim_button.click()
    assert window.tabs.currentIndex() == SIM_TAB
    assert window.simulation_page.program.moves


def test_open_file_with_problem_and_click_warning(window: MainWindow, tmp_path: Path) -> None:
    path = tmp_path / "fehler.anc"
    path.write_bytes(
        b"N10 G53 G71\r\nN20 T1 D10\r\nN30 M03 S11000\r\nN40 G00 Z10\r\n"
        b"N50 G00 X50 Y50\r\nN60 G00 Z-3\r\nN70 G00 X120\r\nN80 G00 Z10\r\nN90 M30\r\n"
    )
    page = window.simulation_page
    page.load_file(path)
    window.tabs.setCurrentIndex(SIM_TAB)
    assert "fehler.anc" in page.source_label.text()
    assert not page.stale  # Datei bleibt, auch wenn sich Bearbeitungen ändern
    items = [page.checks.item(i) for i in range(page.checks.count())]
    rapid = [it for it in items if isinstance(it.data(Qt.ItemDataRole.UserRole), CheckWarning)
             and it.data(Qt.ItemDataRole.UserRole).kind == "rapid"]
    assert rapid and rapid[0].text().startswith("Zeile 6")
    page._check_clicked(rapid[0])
    assert page.view.mark is not None
    w = rapid[0].data(Qt.ItemDataRole.UserRole)
    assert page.sim is not None and page.sim.index == w.index + 1


def test_tool_change_numbers_from_tool_library(window: MainWindow) -> None:
    page = window.simulation_page
    tools = page.tools_by_number()
    assert tools[1].diameter == 10.0 and tools[2].diameter == 6.0
    assert tools[1].offset_number == 10 and tools[2].offset_number == 6


def test_3d_view_shows_pocket(window: MainWindow) -> None:
    add_pocket(window)
    window.nc_actions["view3d"].trigger()
    page = window.simulation_page
    if page.solid is not None:  # mit OpenGL: Volumensimulation
        assert page.views.currentWidget() is page.solid
        assert page.solid.hm is not None
        return
    assert page.views.currentWidget() is page.view3d
    page.to_end()
    hm = page.view3d.hm
    assert hm is not None and float(hm.z.min()) < hm.top - 1  # Tasche ist tiefer
    page.view3d.repaint()
    assert page.view3d.quads_drawn > 100


CRASH = "T1 D10\nG00 X10 Y50 Z2\nG00 X100 Y50\nG00 Z5\n"


def crash_window(window: MainWindow, show: bool) -> None:
    window.project_page.machine_combo.setCurrentIndex(
        window.project_page.machine_combo.findData("haase_al1065"))
    window.set_fixtures([Fixture("clamp", "Spanneisen", 49, 48, 0, 2, 4, 5)])
    window.set_machine_visible(show)


def play(window: MainWindow) -> None:
    page = window.simulation_page
    page.sequence = None  # ohne Fahrt zum Werkzeugwechsel
    page.toggle_play()
    for _ in range(5000):
        if not page.timer.isActive():
            break
        page._tick()


def test_hidden_machine_and_fixtures_still_report_collisions(window: MainWindow) -> None:
    crash_window(window, show=False)
    window.set_fixtures_visible(False)
    page = window.simulation_page
    page.load_gcode(CRASH)
    assert [w.index for w in page.crashes] == [2]
    play(window)
    assert page.sim is not None and page.sim.halted == 2  # wie mit sichtbarer Maschine


def test_stopping_is_an_own_option_and_remembered(window: MainWindow) -> None:
    crash_window(window, show=True)
    page = window.simulation_page
    assert page.stop_box.isChecked()
    page.load_gcode(CRASH)
    found = [w.text for w in page.warnings]
    page.stop_box.setChecked(False)
    play(window)
    assert page.sim is not None and page.sim.done
    assert [w.text for w in page.warnings] == found
    assert str(window._settings.value("simulation/stop_at_collision")).lower() == "false"


def test_machine_without_model_still_checks_clamps(window: MainWindow) -> None:
    window.project_page.machine_combo.setCurrentIndex(
        window.project_page.machine_combo.findData("haase_al1290"))
    window.set_fixtures([Fixture("clamp", "Spanneisen", 49, 48, 0, 2, 4, 5)])
    page = window.simulation_page
    page.load_gcode(CRASH)
    assert [(w.index, w.source) for w in page.crashes] == [(2, "setup")]
    assert any(w.kind == "machine_incomplete" for w in page.warnings)


def test_playback_runs_to_the_crash_and_goes_on(window: MainWindow) -> None:
    crash_window(window, show=True)
    page = window.simulation_page
    page.load_gcode(CRASH)
    found: list[str] = []
    page.collision_found.connect(found.append)
    play(window)
    sim = page.sim
    assert sim is not None and sim.pos is not None and not sim.done
    radius = page.tools_by_number()[1].radius
    assert sim.pos[0] == pytest.approx(49 - radius, abs=0.2)  # vor dem Spanneisen
    assert len(found) == 1 and "Spanneisen" in found[0]
    assert "Spanneisen" in window.collision_message()
    play(window)
    assert sim.done and len(found) == 1
    page.to_end()
    page.checks.itemClicked.emit(page.checks.item(0))  # Klick zeigt die Stelle
    assert sim.pos[0] == pytest.approx(49 - radius, abs=0.2)


def test_check_list_follows_fixtures_and_zero(window: MainWindow) -> None:
    crash_window(window, show=False)
    page = window.simulation_page
    page.load_gcode(CRASH, "datei.anc")
    assert page.crashes
    window.set_fixtures([])
    assert not page.crashes and not any("Spanneisen" in w.text for w in page.warnings)
    window.set_fixtures([Fixture("clamp", "Spanneisen", 49, 48, 0, 2, 4, 5)])
    assert page.crashes


def test_missing_moves_make_the_check_incomplete(window: MainWindow) -> None:
    page = window.simulation_page
    page.load_gcode("T1 D10\nG00 X10 Y50 Z2\nG02 X20 Y50 R5 F100\n")
    assert any(w.kind == "machine_incomplete" and "1 Bewegung" in w.text for w in page.warnings)


def test_tool_before_first_change_is_the_library_tool(window: MainWindow) -> None:
    page = window.simulation_page
    first = next(iter(window.store.tools.values()))
    page.load_gcode(CRASH)
    assert window._sim_stickout() == first.stickout
    page.rewind()
    assert page.current_tool() is first


TWO_TOOLS = ("T1 D10\nG00 X10 Y10 Z5\nG01 Z-2 F500\nG01 X40\nG00 Z10\n"
             "T2 D6\nG00 Z10\nG00 X60 Y60\nG01 Z-2 F500\nG01 X90\nG00 Z10\nM30\n")


def machine_page(window: MainWindow, qtbot: QtBot) -> tuple[SimulationPage, SolidSimView]:
    """Seite mit 3D-Ansicht (ungezeichnet, geht auch ohne OpenGL) und sichtbarer Maschine."""
    page = window.simulation_page
    solid = page.solid
    if solid is None:
        solid = page.solid = SolidSimView()
        qtbot.addWidget(solid)
    window.project_page.machine_combo.setCurrentIndex(
        window.project_page.machine_combo.findData("haase_al1065"))
    window.set_machine_visible(True)
    page.load_gcode(TWO_TOOLS)
    window.jog_panel.rapid = window.jog_panel.rapid_z = 600000.0  # schnell fahren
    page.speed.setValue(100)
    return page, solid


def test_slider_back_never_drops_the_machine_to_zero(window: MainWindow, qtbot: QtBot) -> None:
    page, solid = machine_page(window, qtbot)
    park = window.jog_panel.park
    page.to_end()
    sim = page.sim
    assert sim is not None
    change = [k for k, m in enumerate(sim.moves) if isinstance(m, ToolChange)]
    for index in range(len(sim.moves), -1, -1):
        page.position.setValue(index)
        assert sim.index == index
        if sim.pos is None:  # vor der ersten Bewegung
            assert solid.current_machine_pos() == pytest.approx(park)
            assert window.jog_panel.position == pytest.approx(park)
        else:
            assert solid.drawn_tool_pos() == pytest.approx(sim.pos)
            assert solid.machine_pos is None
        number = sum(k < index for k in change)
        assert solid.tool is not None and solid.tool.number == max(number, 1)
    assert sim.pos is None
    # Maschine steht am Parkpunkt, eine Stelle im Programm holt sie zurück
    page.position.setValue(len(sim.moves))
    solid.set_machine_pos(park)
    page.position.setValue(len(sim.moves) - 1)
    assert solid.machine_pos is None


def test_new_tool_is_shown_right_after_the_change(
        window: MainWindow, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    page, solid = machine_page(window, qtbot)
    asked: list[tuple[int, int]] = []
    shown: list[tuple[int, bool]] = []

    def ask(number: int, _name: str) -> tuple[bool, bool]:
        assert solid.tool is not None
        asked.append((number, solid.tool.number))
        return True, True

    travel = window._travel

    def spy(goal: Point, then: Callable[[], None], z_last: bool = False) -> None:
        assert solid.tool is not None
        shown.append((solid.tool.number, solid.current_machine_pos()
                      == pytest.approx(window.jog_panel.position)))
        travel(goal, then, z_last)

    monkeypatch.setattr(window, "ask_tool_change", ask)
    monkeypatch.setattr(window, "_travel", spy)
    page.toggle_play()
    qtbot.waitUntil(lambda: page.sim is not None and page.sim.done and not page._waiting
                    and not page.timer.isActive() and window.jog_panel.motion is None,
                    timeout=60000)
    assert asked == [(1, 1), (2, 1)]  # beim Fragen steckt noch das alte Werkzeug
    # je Wechsel: zum Wechselpunkt, messen, anfahren; am Ende zurück
    assert [n for n, _ in shown] == [1, 1, 1, 1, 2, 2, 2]
    assert all(same for _, same in shown[1:])


def test_slider_during_tool_change_stops_the_travel(
        window: MainWindow, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    page, solid = machine_page(window, qtbot)
    monkeypatch.setattr(window, "ask_tool_change", lambda *_: pytest.fail("nicht fragen"))
    window.jog_panel.rapid = window.jog_panel.rapid_z = 60.0  # langsam: Fahrt dauert
    page.position.setValue(5)
    page.toggle_play()
    page._tick()
    assert page._waiting and window.jog_panel.motion is not None
    page.position.setValue(3)
    assert not page._waiting and window.jog_panel.motion is None
    assert window._after_travel is None and not page.timer.isActive()
    assert page.sim is not None and solid.drawn_tool_pos() == pytest.approx(page.sim.pos)


def test_single_step_stops_at_the_new_tool(window: MainWindow, qtbot: QtBot) -> None:
    page, solid = machine_page(window, qtbot)
    page.position.setValue(5)
    before = page.sim.pos if page.sim is not None else None
    page.single_step()
    assert page.sim is not None and page.sim.pos == before and page.sim.index == 6
    assert solid.tool is not None and solid.tool.number == 2
    page.single_step()
    assert page.sim.index == 7
