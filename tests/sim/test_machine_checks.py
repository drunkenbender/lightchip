"""Regressionsfälle für die NC-Maschinenprüfung, ohne GUI."""
from pathlib import Path

import numpy as np
import pytest

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine_model import MachineModel, Part
from lightchip.cam.stock import Stock
from lightchip.cam.toolpath import ArcXY, Jump, Linear, Move, Rapid, ToolChange
from lightchip.cam.tools import Tool
from lightchip.sim.checks import MAX_PER_KIND, capped
from lightchip.sim.heightmap import Simulator
from lightchip.sim.machine_checks import check_machine_program
from lightchip.sim.machine_motion import JogMotion, approach

MODEL = MachineModel("Prüfmodell", Path("."), ())
TOOL = Tool(diameter=2.0, length=20.0)
CLAMP = Fixture("clamp", "Spanneisen", 49.0, -2.0, 0.0, 2.0, 4.0, 5.0)


def test_machine_swept_segment_hits_even_if_endpoints_clear() -> None:
    zero = MODEL.work_zero_at((0.0, 0.0), 20.0, TOOL.stickout)
    a = MODEL.work_to_machine((0.0, 0.0, 2.0), zero)
    b = MODEL.work_to_machine((100.0, 0.0, 2.0), zero)
    boxes = [(CLAMP.name, CLAMP.box())]
    assert MODEL.collisions(a, zero, TOOL.stickout, TOOL.radius, boxes) == []
    assert MODEL.collisions(b, zero, TOOL.stickout, TOOL.radius, boxes) == []
    hit, = MODEL.contacts(a, b, zero, TOOL.stickout, TOOL.radius, boxes)
    assert (hit.part, hit.other) == ("Fräser", "Spanneisen")
    assert (hit.enter, hit.leave) == pytest.approx((0.48, 0.52))  # X 48 bis 52: ±Radius


def test_whole_program_checks_fixture_even_without_graphics() -> None:
    moves = [ToolChange(1, 1), Rapid(0, 0, 2), Rapid(100, 0, 2)]
    warnings = check_machine_program(moves, MODEL, {1: TOOL}, (0, 0), 20, [CLAMP])
    assert [w.index for w in warnings if w.kind == "machine_collision"] == [2]
    assert not check_machine_program(moves, MODEL, {1: TOOL}, (0, 0), 20, [])


def test_arc_sweep_checks_fixture_between_endpoints() -> None:
    upper = Fixture("clamp", "Spanneisen", 48, 48, 0, 4, 4, 5)
    moves = [ToolChange(1, 1), Rapid(100, 0, 2),
             ArcXY(0, 0, 2, -50, 0, False, 1000)]
    warnings = check_machine_program(moves, MODEL, {1: TOOL}, (0, 0), 20, [upper])
    assert any(w.kind == "machine_collision" and w.index == 2 for w in warnings)


def test_missing_model_is_not_a_clean_machine_check() -> None:
    warnings = check_machine_program([], None, {}, None, 20, [])
    assert warnings[0].kind == "machine_incomplete"


def test_jog_motion_headless() -> None:
    points = approach((0, 0, 0), (10, 0, 2), 5)
    motion = JogMotion((0, 0, 0), points, 60)
    assert motion.advance(5) == (0, 0, 5)
    assert motion.advance(20) == (10, 0, 2)
    assert motion.done


def crashes(moves: list[Move], fixtures: list[Fixture] | None = None,
            model: MachineModel = MODEL) -> list[tuple[int, str]]:
    found = check_machine_program(moves, model, {1: TOOL}, (0, 0), 20, fixtures or [])
    return [(w.index, w.text) for w in found if w.kind == "machine_collision"]


def test_staying_in_contact_is_reported_once() -> None:
    """Durchfräsen in den Tisch: eine Meldung je Eintauchen, nicht je Satz."""
    moves = [ToolChange(1, 1), Rapid(0, 0, 5), Linear(0, 0, -20.2, 100),
             Linear(50, 0, -20.2, 100), Linear(50, 50, -20.2, 100), Rapid(50, 50, 5),
             Linear(50, 50, -20.2, 100)]
    assert [i for i, _ in crashes(moves)] == [2, 6]


def test_second_obstacle_in_contact_with_first_is_reported() -> None:
    moves = [ToolChange(1, 1), Rapid(0, 0, 5), Linear(0, 0, -20.2, 100), Linear(100, 0, -20.2, 100)]
    clamp = Fixture("clamp", "Spanneisen", 49.0, -2.0, -25.0, 2.0, 4.0, 30.0)
    found = crashes(moves, [clamp])
    assert [i for i, _ in found] == [2, 3]
    assert "Tisch" in found[0][1] and "Spanneisen" in found[1][1] and "Tisch" not in found[1][1]


def test_path_after_unread_block_is_not_checked() -> None:
    moves = [ToolChange(1, 1), Rapid(0, 0, 2), Jump(100, 0, 2), Rapid(110, 0, 2)]
    assert crashes(moves, [CLAMP]) == []
    # Steht der Ort sicher fest, zählt er selbst, aber nicht der Weg dorthin
    assert [i for i, _ in crashes([*moves[:2], Jump(50, 0, 2, True)], [CLAMP])] == [2]
    assert crashes([*moves[:2], Jump(50, 0, 2)], [CLAMP]) == []


def test_source_of_each_collision_is_known() -> None:
    mesh = np.zeros((3, 6), np.float32)
    model = MachineModel("AL", Path("."), (Part("spindel.stl", "z", (0, 0, 0), mesh),))
    moves = [ToolChange(1, 1), Rapid(0, 0, 2), Rapid(100, 0, 2), Linear(100, 0, -45, 100)]

    def run(m: MachineModel | None, substitute: bool) -> list[tuple[str, str]]:
        return [(w.kind, w.source) for w in check_machine_program(
            moves, m, {1: TOOL}, (0, 0), 20, [CLAMP], substitute)]

    setup = ("machine_collision", "setup")
    assert run(model, False) == [setup, setup]
    # auch ohne Modell: Fräser gegen Spannmittel und Tisch; aber nie „vollständig“
    assert run(None, True) == [("machine_incomplete", ""), setup, setup]
    only_spindle = [ToolChange(1, 1), Rapid(0, 0, 5), Linear(0, 0, -19.99, 100)]
    low = MachineModel("AL", Path("."), (Part("spindel.stl", "z", (0, 0, 0), mesh - 30),))
    w, = check_machine_program(only_spindle, low, {1: TOOL}, (0, 0), 20, [])
    assert w.source == "machine" and "Ersatz" not in w.text
    note, w = check_machine_program(only_spindle, low, {1: TOOL}, (0, 0), 20, [], True)
    assert note.kind == "machine_incomplete" and "AL" in note.text
    assert w.source == "substitute" and "Ersatzmodell" in w.text


def test_sensor_is_checked_on_arcs() -> None:
    mesh = np.zeros((6, 6), np.float32)
    mesh[:, :3] = [[48, 48, 0], [52, 52, 0], [48, 52, 0], [48, 48, 30], [52, 52, 30], [48, 52, 30]]
    model = MachineModel("M", Path("."), (Part("s.stl", "", (0, 0, 0), mesh, "sensor"),))
    moves = [ToolChange(1, 1), Rapid(100, 0, 2), ArcXY(0, 0, 2, -50, 0, False, 1000)]
    assert [i for i, _ in crashes(moves, model=model)] == [2]
    moves[2] = ArcXY(0, 0, 2, -50, 0, True, 1000)  # unten herum: frei
    assert crashes(moves, model=model) == []


def test_many_messages_are_summed_up() -> None:
    found = check_machine_program(
        [ToolChange(1, 1), *(Rapid(0, 0, z) for _ in range(50) for z in (5.0, -21.0))],
        MODEL, {1: TOOL}, (0, 0), 20, [])
    assert len(found) == 50
    short = capped(found)
    assert len(short) == MAX_PER_KIND + 1 and "30 weitere" in short[-1].text


@pytest.mark.parametrize("arc", [False, True])
def test_playback_halts_at_the_crash_and_can_go_on(arc: bool) -> None:
    clamp = Fixture("clamp", "Spanneisen", 48, 48, 0, 4, 4, 5) if arc else CLAMP
    way: Move = ArcXY(0, 0, 2, -50, 0, False, 1000) if arc else Rapid(0, 0, 2)
    moves = [ToolChange(1, 1), Rapid(100, 0, 2), way, Linear(0, -10, 2, 100)]
    w, = check_machine_program(moves, MODEL, {1: TOOL}, (0, 0), 20, [clamp])
    for budget in (0.7, 1e6):  # langsam und schnell: dieselbe Stelle
        sim = Simulator(moves, Stock(size=(100, 100, 20)), {1: TOOL})
        sim.stops = {w.index: w.fraction}
        for _ in range(2000):
            sim.advance(budget)
            if sim.halted is not None:
                break
        assert sim.halted == w.index == sim.index == 2
        assert sim.pos == pytest.approx((w.x, w.y, w.z), abs=0.06)
        zero = MODEL.work_zero_at((0, 0), 20, TOOL.stickout)
        assert MODEL.collisions(MODEL.work_to_machine(sim.pos or (0, 0, 0), zero), zero,
                                TOOL.stickout, TOOL.radius + 0.06, [("k", clamp.box())])
        sim.advance(budget)
        assert sim.index == 2  # steht, bis es weitergehen soll
        sim.resume()
        for _ in range(2000):
            sim.advance(budget)
        assert sim.done and sim.pos == (0, -10, 2)
        sim.run_to_stop(w.index, w.fraction)
        assert sim.halted == 2 and sim.pos == pytest.approx((w.x, w.y, w.z), abs=0.06)
