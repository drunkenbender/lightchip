"""Maschinenprüfung: stößt auf den programmierten Wegen etwas an?

Rechnet ganze Strecken, unabhängig von Anzeige und Wiedergabetempo. Nicht
geprüft werden Fahrten, die nicht im G-Code stehen (Werkzeugwechsel, Parken),
die Spindel gegen Spannmittel und die Achsgrenzen.
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Sequence

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine_model import MachineModel
from lightchip.cam.toolpath import ArcXY, Jump, Linear, Move, Rapid, ToolChange
from lightchip.cam.tools import Tool
from lightchip.sim.checks import CheckWarning
from lightchip.sim.heightmap import arc_points

COLLISION = "machine_collision"
INCOMPLETE = "machine_incomplete"
ARC_CELL = 0.1
"""Bögen als Sehnen mit höchstens 0,05 mm Abstand zum Kreis."""
SHOW_DEPTH = 0.1
"""So weit (mm) hinter der ersten Berührung liegt die gemeldete Stelle, damit die
Teile dort sicher rot sind."""


def part_label(name: str) -> str:
    """Name einer Baugruppe lesbar machen (spannzangenmutter.stl → Spannzangenmutter)."""
    stem = name.rsplit(".", 1)[0]
    return stem[:1].upper() + stem[1:]


def check_machine_program(
    moves: Sequence[Move], model: MachineModel | None, tools: dict[int, Tool],
    zero_xy: tuple[float, float] | None, thickness: float,
    fixtures: Sequence[Fixture],
) -> list[CheckWarning]:
    """Jede neue Berührung eine Meldung, mit Ort und Anteil der Bewegung.

    Bleibt ein Teil über mehrere Bewegungen im Hindernis, zählt das einmal.
    """
    if model is None:
        return [CheckWarning(INCOMPLETE, "Kein 3D-Maschinenmodell: "
                             "Maschinenkollisionen nicht geprüft.")]
    boxes = [(f.name, f.box()) for f in fixtures]
    result: list[CheckWarning] = []
    pos: tuple[float, float, float] | None = None
    tool: Tool | None = None
    unknown: set[int] = set()
    number = 0
    touching: set[tuple[str, str]] = set()
    for idx, move in enumerate(moves):
        if isinstance(move, ToolChange):
            number = move.tool
            tool = tools.get(number)
            touching = set()
            continue
        if isinstance(move, Jump):
            pos = (move.x, move.y, move.z)
            touching = set()
            continue
        if not isinstance(move, (Rapid, Linear, ArcXY)):
            continue
        end = (move.x, move.y, move.z)
        start, pos = pos or end, end
        if tool is None:
            if number not in unknown:
                unknown.add(number)
                name = f"Werkzeug T{number} unbekannt" if number else "Kein Werkzeug gewählt"
                result.append(CheckWarning(
                    INCOMPLETE, f"{name}: Maschinenkollisionen dafür nicht geprüft.", idx, *end))
            continue
        zero = model.work_zero_at(zero_xy, thickness, tool.stickout)
        arc = isinstance(move, ArcXY)
        points = arc_points(start, move, ARC_CELL) if isinstance(move, ArcXY) else [start, end]
        # Die Sehne liegt etwas innerhalb des Bogens: Fräser um den Fehler dicker rechnen.
        radius = tool.radius + (ARC_CELL / 2 if arc else 0.0)
        fresh: list[str] = []
        where: tuple[float, tuple[float, float, float]] | None = None
        for k, (a, b) in enumerate(itertools.pairwise(points)):
            found = model.contacts(model.work_to_machine(a, zero), model.work_to_machine(b, zero),
                                   zero, tool.stickout, radius, boxes)
            new = [c for c in found if (c.part, c.other) not in touching or c.enter > 0]
            if new and where is None:
                first = min(new, key=lambda c: c.enter)
                t = min(first.enter + SHOW_DEPTH / max(math.dist(a, b), 1e-9),
                        (first.enter + first.leave) / 2)
                where = ((k + t) / (len(points) - 1),
                         (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                          a[2] + (b[2] - a[2]) * t))
            for c in new:
                text = f"{part_label(c.part)} ↔ {c.other}"
                if text not in fresh:
                    fresh.append(text)
            touching = {(c.part, c.other) for c in found if c.leave >= 1.0}
        if where is not None:
            fraction, (x, y, z) = where
            result.append(CheckWarning(COLLISION, f"Kollision: {', '.join(fresh)}.",
                                       idx, x, y, z, fraction))
    return result
