"""Maschinenprüfung: stößt auf den programmierten Wegen etwas an?

Rechnet ganze Strecken, unabhängig von Anzeige und Wiedergabetempo. Fräser gegen
Tisch und Spannmittel geht ohne Maschinenmodell, denn das Werkstück liegt auf dem
Tisch. Spindel, Z-Achse und Sensor brauchen das Modell der gewählten Maschine. Nicht
geprüft werden Fahrten, die nicht im G-Code stehen (Werkzeugwechsel, Parken),
die Spindel gegen Spannmittel und die Achsgrenzen.
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from pathlib import Path

from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine_model import TABLE, TOOL_PART, MachineModel
from lightchip.cam.toolpath import ArcXY, Jump, Linear, Move, Rapid, ToolChange
from lightchip.cam.tools import Tool
from lightchip.sim.checks import CheckWarning
from lightchip.sim.heightmap import arc_points

COLLISION = "machine_collision"
INCOMPLETE = "machine_incomplete"
SETUP, MACHINE, SUBSTITUTE = "setup", "machine", "substitute"
NO_MACHINE = MachineModel("", Path("."), ())
"""Nur der Tisch: für Maschinen ohne 3D-Modell."""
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
    fixtures: Sequence[Fixture], substitute: bool = False,
) -> list[CheckWarning]:
    """Jede neue Berührung eine Meldung, mit Ort und Anteil der Bewegung.

    Bleibt ein Teil über mehrere Bewegungen im Hindernis, zählt das einmal.
    ``substitute`` = ``model`` gehört zu einer anderen Maschine.
    """
    boxes = [(f.name, f.box()) for f in fixtures]
    on_setup = {TABLE, *(f.name for f in fixtures)}
    result: list[CheckWarning] = []
    if model is None:
        model = NO_MACHINE
        result.append(CheckWarning(
            INCOMPLETE, "Kein 3D-Modell dieser Maschine: nur Fräser gegen Tisch und Spannmittel "
            "geprüft, nicht Spindel, Z-Achse und Sensor."))
    elif substitute:
        result.append(CheckWarning(
            INCOMPLETE, f"Kein eigenes 3D-Modell: Spindel, Z-Achse und Sensor nur mit dem "
            f"Ersatzmodell {model.name} geprüft. Das sagt nichts Sicheres über diese Maschine."))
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
            pos = None  # der Weg dorthin ist unbekannt, höchstens der Ort selbst
            touching = set()
            if not move.known:
                continue
        elif not isinstance(move, (Rapid, Linear, ArcXY)):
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
        points = arc_points(start, move, ARC_CELL) if isinstance(move, ArcXY) else [start, end]
        radius = tool.radius
        if isinstance(move, ArcXY):
            # Die Sehne liegt etwas innerhalb des Bogens, und gerundete Endpunkte liegen
            # etwas neben dem Kreis: Fräser um beide Fehler dicker rechnen.
            size = math.hypot(move.i, move.j)
            off = math.hypot(end[0] - start[0] - move.i, end[1] - start[1] - move.j) - size
            radius += ARC_CELL / 2 + abs(off)
        fresh: list[str] = []
        sources: set[str] = set()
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
                if c.part == TOOL_PART and c.other in on_setup:
                    sources.add(SETUP)
                else:
                    sources.add(SUBSTITUTE if substitute else MACHINE)
                    if substitute:
                        text += " (Ersatzmodell)"
                if text not in fresh:
                    fresh.append(text)
            touching = {(c.part, c.other) for c in found if c.leave >= 1.0}
        if where is not None:
            fraction, (x, y, z) = where
            result.append(CheckWarning(COLLISION, f"Kollision: {', '.join(fresh)}.",
                                       idx, x, y, z, fraction,
                                       next(k for k in (SETUP, MACHINE, SUBSTITUTE)
                                            if k in sources)))
    return result
