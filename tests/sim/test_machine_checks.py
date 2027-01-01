"""Regressionsfälle für die NC-Maschinenprüfung, ohne GUI."""
from pathlib import Path

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine_model import MachineModel
from lightchip.cam.toolpath import ArcXY, Rapid, ToolChange
from lightchip.cam.tools import Tool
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
    assert ("Fräser", "Spanneisen") in MODEL.collisions_along(
        a, b, zero, TOOL.stickout, TOOL.radius, boxes,
    )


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
