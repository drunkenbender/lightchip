"""Stutzen/Verlängern mit mehreren Kanten, Ebenen,
Reiter Simulation, Spannmittel, Maschine, größere Symbole, lösbare Gruppen."""

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from PySide6.QtCore import QSettings
from pytestqt.qtbot import QtBot

from lightchip.cam.fixtures import Fixture, fixture_from_dict, fixture_to_dict, preset
from lightchip.cam.machine import Machine, machine_from_dict, machine_to_dict
from lightchip.core import edit
from lightchip.core.document import Document
from lightchip.core.entities import Line
from lightchip.core.vec import Vec2
from lightchip.io.project_file import Project, load_project, save_project
from lightchip.ui import ribbon
from lightchip.ui.dialogs.fixtures_dialog import FixturesDialog
from lightchip.ui.main_window import DRAW_TAB, SIM_TAB, MainWindow
from lightchip.ui.panels.layers import COL_LOCKED, COL_VISIBLE
from lightchip.ui.solid_view import box_mesh
from lightchip.ui.tools.base import ToolContext
from lightchip.ui.tools.catalog import tool_by_key


def make(key: str, doc: Document):
    ctx = ToolContext(doc=doc, layer="L1", pick_tol=1.0, message=lambda _m: None)
    return tool_by_key(key).make(ctx)


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.ask_before_close = False
    yield w


def test_line_right_click_ends_chain_but_stays_active() -> None:
    doc = Document()
    tool = make("line_2p", doc)
    tool.click(Vec2(0, 0))
    tool.click(Vec2(10, 0))
    assert tool.back()  # erster Rechtsklick: Linienzug fertig, Befehl bleibt
    assert not tool.back()  # zweiter Rechtsklick: Befehl beenden
    assert len(doc.entities) == 1


def test_trim_with_two_cutters_and_virtual_extension() -> None:
    doc = Document()
    doc.add(Line("h", "L1", Vec2(-20, 0), Vec2(20, 0)))
    doc.add(Line("a", "L1", Vec2(-10, -5), Vec2(-10, 5)))
    doc.add(Line("b", "L1", Vec2(10, 2), Vec2(10, 8)))  # trifft die Waagerechte nicht
    tool = make("trim", doc)
    tool.click(Vec2(-10, 3))
    tool.click(Vec2(10, 5))
    assert tool.back()  # Kanten fertig
    tool.click(Vec2(0, 0))  # Mittelstück weg
    rest = sorted((e for e in doc.entities if e.id not in ("a", "b")),
                  key=lambda e: e.p1.x)  # type: ignore[attr-defined]
    assert len(rest) == 2
    assert rest[0].p2.almost_equal(Vec2(-10, 0))  # type: ignore[attr-defined]
    assert rest[1].p1.almost_equal(Vec2(10, 0))  # type: ignore[attr-defined]
    assert tool.back()  # zurück zur Kantenwahl, nicht beenden
    assert not tool.back()


def test_extend_to_virtual_boundary() -> None:
    target = Line("t", "L1", Vec2(0, 0), Vec2(5, 0))
    far = Line("f", "L1", Vec2(20, 5), Vec2(20, 10))
    near = Line("n", "L1", Vec2(12, 3), Vec2(12, 9))
    out = edit.extend_multi(target, [far, near], Vec2(4, 0))
    assert out.p2.almost_equal(Vec2(12, 0))  # type: ignore[attr-defined]


def test_layers_panel_has_stock_row_and_two_columns(window: MainWindow) -> None:
    p = window.layers_panel
    assert p.table.columnCount() == 3 and {COL_VISIBLE, COL_LOCKED} == {1, 2}
    row = p.stock_row()
    assert p.table.item(row, 0).text() == "Rohteil"
    window.set_stock_visible(False)
    assert not window.draw_page.canvas.show_stock
    window.set_stock_visible(True)
    assert window.draw_page.canvas.show_stock


def test_simulation_ribbon_tab_and_side_tab(window: MainWindow) -> None:
    r = window.ribbon
    r.tabBarClicked.emit(r.index_of("sim"))
    assert window.tabs.currentIndex() == SIM_TAB
    r.tabBarClicked.emit(r.index_of("geometry"))
    assert window.tabs.currentIndex() == DRAW_TAB
    # Reiter Simulation unten links schaltet die Mitte nicht um
    window.side_tabs.setCurrentIndex(window.side_tabs.indexOf(window.sim_side))
    assert window.tabs.currentIndex() == DRAW_TAB


def test_fixtures_roundtrip_and_dialog(qtbot: QtBot, tmp_path: Path) -> None:
    f = preset("vise", (300.0, 200.0, 20.0), (0.0, 0.0))
    assert f.kind == "vise" and f.dx > 0
    assert fixture_from_dict(fixture_to_dict(f)) == f
    project = Project()
    project.fixtures = [f, preset("clamp", (300.0, 200.0, 20.0), (0.0, 0.0))]
    path = tmp_path / "p.lightchip"
    save_project(path, project)
    assert load_project(path).fixtures == project.fixtures
    dlg = FixturesDialog(project.fixtures, (300.0, 200.0, 20.0), (0.0, 0.0))
    qtbot.addWidget(dlg)
    assert dlg.fixtures() == project.fixtures


def test_set_fixtures_marks_project(window: MainWindow) -> None:
    window.set_fixtures([Fixture("vacuum", "Vakuumtisch", 0, 0, -20, 500, 400, 20)])
    assert window.project.fixtures[0].kind == "vacuum"
    assert window.draw_page.canvas.fixtures


def test_machine_sensor_and_spindle_roundtrip() -> None:
    m = Machine(name="AL1290", tool_sensor=(1200.0, 20.0), spindle="HF-Spindel",
                spindle_power=2.2)
    back = machine_from_dict(machine_to_dict(m))
    assert back.tool_sensor == (1200.0, 20.0)
    assert back.spindle == "HF-Spindel" and back.spindle_power == 2.2


def test_box_mesh_shape() -> None:
    mesh = box_mesh([((0, 0, 0), (1, 2, 3))])
    assert isinstance(mesh, np.ndarray) and mesh.shape == (36, 6)


def test_bigger_icons_and_detachable_groups(window: MainWindow) -> None:
    assert ribbon.ICON >= 40
    group = next(g for g in window.ribbon.all_groups() if g.buttons)
    bar = window.detach_group(group)
    assert group.isHidden() and bar.isMovable() and bar.actions()
    assert group.objectName() in window.detached
    window.attach_group(group.objectName())
    assert not group.isHidden() and group.objectName() not in window.detached


def test_old_project_with_haas_machine_loads_as_haase() -> None:
    path = Path(__file__).resolve().parents[1] / "fixtures" / "beispiel.omp"
    assert '"machine": "haas"' in path.read_text(encoding="utf-8")
    assert load_project(path).machine == "haase_al1290"


def test_machine_visible_and_model_choice(window: MainWindow, qtbot: QtBot) -> None:
    from lightchip.ui.dialogs.machine_dialog import MachineDialog

    al1290 = window.store.machines["haase_al1290"]
    dlg = MachineDialog(al1290, window, ["haase_al1065"])
    qtbot.addWidget(dlg)
    assert dlg.machine().model == ""
    dlg.model.setCurrentIndex(dlg.model.findData("haase_al1065"))
    assert dlg.machine().model == "haase_al1065"
    window.set_machine_visible(True)  # AL1290 hat kein Modell → vorhandenes zeigen
    assert window.machine_model is not None and window.machine_visible_action.isChecked()
    msg = window.statusBar().currentMessage()
    assert "haase_al1065" in msg or "OpenGL" in msg
    window.project_page.save_machine(dlg.machine())
    window.set_machine_visible(True)
    assert window.machine_model is not None and window.machine_visible_action.isChecked()
    window.set_machine_visible(False)
    assert window.machine_model is None


def test_jog_motion_and_clamp() -> None:
    from lightchip.ui.panels.jog_panel import JogMotion, clamp

    m = JogMotion((0.0, 0.0, 0.0), (100.0, 0.0, 0.0), 6000.0)  # 100 mm/s
    assert m.advance(0.5) == pytest.approx((50.0, 0.0, 0.0))
    assert m.advance(1.0) == (100.0, 0.0, 0.0) and m.done
    assert clamp((2000.0, -5.0, 50.0), ((0, 0, 0), (1055, 660, 124))) == (1055, 0, 50.0)


def test_jog_panel_starts_at_park_and_steps(window: MainWindow, qtbot: QtBot) -> None:
    from lightchip.cam.machine_model import load_model
    from lightchip.ui.panels.jog_panel import JogPanel

    al1065 = window.store.machines["haase_al1065"]
    assert al1065.park == (840.0, 640.0, 124.0)
    window.project_page.machine_combo.setCurrentIndex(
        window.project_page.machine_combo.findData("haase_al1065"))
    window.set_machine_visible(True)
    jog = window.jog_panel
    assert jog.isEnabled() and jog.position == (840.0, 640.0, 124.0)
    seen: list[object] = []
    jog.moved.connect(seen.append)
    jog.findChild(type(jog.go_button), "jog_zp").click()  # oben am Anschlag
    assert jog.position[2] == 124.0
    jog.findChild(type(jog.go_button), "jog_xm").click()
    assert jog.position == (830.0, 640.0, 124.0) and seen
    jog.target[0].setValue(100.0)
    jog.go()
    for _ in range(1000):
        jog.tick(0.1)
        if jog.motion is None:
            break
    assert jog.position == (100.0, 640.0, 124.0)
    # Werkzeugspitze hängt an der Maschine
    model = load_model(window.store.models_dir / "haase_al1065")
    zero = window.sim_work_zero()
    stickout = next(iter(window.store.tools.values())).stickout
    assert zero == pytest.approx(model.work_zero_at(None, window.project.stock.size[2], stickout))
    # Z = Oberseite Werkstück auf dem T-Nutentisch
    assert zero[2] == pytest.approx(model.table_z + window.project.stock.size[2]
                                    - model.tip[2] + stickout)
    work = model.machine_to_work(jog.position, zero)
    assert model.work_to_machine(work, zero) == pytest.approx(jog.position)
    # Maschinenpunkte: nur Simulation; Park/Messpunkt im Profil, Nullpunkt im Projekt
    jog.take_point("zero")
    assert window.project.sim_work_zero is not None
    assert window.project.sim_work_zero[:2] == jog.position[:2]
    assert window.sim_work_zero()[2] == pytest.approx(zero[2])  # Z bleibt berechnet
    jog.findChild(type(jog.go_button), "jog_ym").click()
    jog.take_point("sensor")
    m = window.store.machines["haase_al1065"]
    assert m.tool_sensor == (100.0, 630.0) and m.tool_sensor_z == 124.0
    assert jog.position == (100.0, 630.0, 124.0)  # Speichern stellt die Maschine nicht zurück
    assert isinstance(jog, JogPanel)


def test_sim_work_zero_saved_in_project_only(tmp_path: Path) -> None:
    project = Project()
    project.sim_work_zero = (255.87, 161.43, 94.67)
    path = tmp_path / "z.lightchip"
    save_project(path, project)
    assert load_project(path).sim_work_zero == (255.87, 161.43, 94.67)
    save_project(path, Project())
    assert "sim_work_zero" not in path.read_text(encoding="utf-8")


def test_shipped_machine_points() -> None:
    from lightchip.cam.datafiles import default_data_dir
    from lightchip.cam.machine import load_machine

    al1290 = load_machine(default_data_dir() / "machines" / "haase_al1290.json")
    assert al1290.park == (750.5, 850.0, 124.0) and al1290.tool_sensor == (1229.02, 924.8)
    al1065 = load_machine(default_data_dir() / "machines" / "haase_al1065.json")
    assert al1065.tool_sensor == (984.86, 656.37)


def test_collision_message_when_jogging_into_table(window: MainWindow) -> None:
    window.project_page.machine_combo.setCurrentIndex(
        window.project_page.machine_combo.findData("haase_al1065"))
    window.set_machine_visible(True)
    jog = window.jog_panel
    assert window.collision_message(jog.position) == ""
    jog.move_to((840.0, 640.0, 0.0))
    for _ in range(2000):
        jog.tick(0.05)
        if jog.motion is None:
            break
    # angehalten, bevor Z 0 erreicht ist, Meldung in der Statuszeile
    assert jog.position[2] > 0.0
    assert "Kollision" in window.statusBar().currentMessage()
    assert "Fräser" in window.collision_message(jog.position)


def test_approach_order_and_rapid_per_axis() -> None:
    from lightchip.ui.panels.jog_panel import JogMotion, approach

    # Punkt anfahren: erst Z frei (124), dann X/Y gemeinsam, dann Z
    path = approach((100.0, 100.0, 20.0), (840.0, 640.0, 50.0), 124.0)
    assert path == [(100.0, 100.0, 124.0), (840.0, 640.0, 124.0), (840.0, 640.0, 50.0)]
    # Werkstücknullpunkt: erst X/Y, dann Z
    path = approach((840.0, 640.0, 124.0), (0.0, 0.0, 60.0), 124.0, z_last=True)
    assert path == [(0.0, 0.0, 124.0), (0.0, 0.0, 60.0)]
    # AL1065: Eilgang X/Y 9000 mm/min = 150 mm/s, Z 3000 mm/min = 50 mm/s
    m = JogMotion((0.0, 0.0, 124.0), [(300.0, 0.0, 124.0), (300.0, 0.0, 24.0)], 9000, 3000)
    assert m.durations == pytest.approx([2.0, 2.0])
    assert m.advance(1.0) == pytest.approx((150.0, 0.0, 124.0))
    assert m.advance(2.0) == pytest.approx((300.0, 0.0, 74.0))


def test_take_axis_and_al1065_rapid(window: MainWindow) -> None:
    al1065 = window.store.machines["haase_al1065"]
    assert al1065.rapid_feed == 9000 and al1065.rapid_feed_z == 3000
    jog = window.jog_panel
    jog.setEnabled(True)
    jog.setup((840.0, 640.0, 124.0), ((0, 0, 0), (1055, 660, 124)), 9000, 3000)
    jog.target[1].setValue(0.0)
    jog.findChild(type(jog.go_button), "jog_take_y").click()
    assert jog.target[1].value() == 640.0
    assert jog.rapid_z == 3000
