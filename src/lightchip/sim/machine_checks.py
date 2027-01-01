"""Qt-unabhängige Vorprüfung der programmierten Maschinenbewegungen.

Der Maschinenaufbau ist ein vereinfachtes Kollisionsmodell. Der NC-Teil
simuliert weder die reale Steuerung noch den manuellen Werkzeugwechsel.
"""
from __future__ import annotations

import itertools
from collections.abc import Sequence

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine_model import MachineModel
from lightchip.cam.toolpath import ArcXY, Linear, Move, Rapid, ToolChange
from lightchip.cam.tools import Tool
from lightchip.sim.checks import CheckWarning
from lightchip.sim.heightmap import arc_points

ARC_CELL = 0.1  # mm: maximaler Sehnenfehler 0,05 mm


def check_machine_program(
    moves: Sequence[Move], model: MachineModel | None, tools: dict[int, Tool],
    zero_xy: tuple[float, float] | None, thickness: float,
    fixtures: Sequence[Fixture],
) -> list[CheckWarning]:
    """Prüft jede NC-Strecke, unabhängig von Darstellung und Wiedergabetempo."""
    if model is None:
        return [CheckWarning("machine_incomplete", "Kein 3D-Maschinenmodell: "
                             "Maschinenkollisionen nicht geprüft.")]
    boxes = [(f.name, f.box()) for f in fixtures]
    result: list[CheckWarning] = []
    pos: tuple[float, float, float] | None = None
    tool: Tool | None = None
    warned_unknown = False
    for idx, move in enumerate(moves):
        if isinstance(move, ToolChange):
            tool = tools.get(move.tool)
            continue
        if not isinstance(move, (Rapid, Linear, ArcXY)):
            continue
        end = (move.x, move.y, move.z)
        if tool is None:
            if not warned_unknown:
                result.append(CheckWarning("machine_incomplete",
                                           "Werkzeug unbekannt: Kollisionsprüfung unvollständig.",
                                           idx, *end))
                warned_unknown = True
            pos = end
            continue
        zero = model.work_zero_at(zero_xy, thickness, tool.stickout)
        points = arc_points(pos, move, ARC_CELL) if pos is not None and isinstance(
            move, ArcXY) else [pos or end, end]
        # Die Sehne kann geringfügig innerhalb des tatsächlichen Bogens liegen.
        radius = tool.radius + (ARC_CELL / 2 if isinstance(move, ArcXY) else 0.0)
        for a, b in itertools.pairwise(points):
            hits = model.collisions_along(
                model.work_to_machine(a, zero), model.work_to_machine(b, zero),
                zero, tool.stickout, radius, boxes,
            )
            if hits:
                parts = ", ".join(f"{part} ↔ {other}" for part, other in hits)
                result.append(CheckWarning("machine_collision",
                                           f"Maschinenkollision auf NC-Strecke: {parts}",
                                           idx, *b))
                break
        pos = end
    return result
