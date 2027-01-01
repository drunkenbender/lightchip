"""G-Code lesen (M8.2): Text -> Bewegungsliste für Simulation und Prüfungen.

Vorschau des Lightchip/cncGraF-Dialekts: G00–G03 (XY-Bögen mit I/J),
G71/G21, G90/G91, T/D, M03/M04/M05, M06, M07/M08/M09, M30/M02, S, F.
Nicht modellierte Koordinatensysteme und Befehle erzeugen Warnungen; die
Vorschau ist dann keine vollständige Simulation der Steuerung.

Ist am Anfang eine Achse noch unbekannt (z. B. „G00 Z10“ vor dem ersten X/Y),
wird der erste später bekannte Wert eingesetzt.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace

from lightchip.cam.toolpath import (
    ArcXY,
    Coolant,
    Linear,
    Move,
    Rapid,
    Spindle,
    ToolChange,
)

_WORD = re.compile(r"([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")
_IGNORED_G = {17, 40, 64, 80, 94, 97}
START_Z = 50.0
"""Angenommene Z-Höhe, solange das Programm noch keine genannt hat."""


@dataclass(frozen=True)
class ReadWarning:
    line: int
    """Zeilennummer im Text (ab 1)."""
    text: str


@dataclass
class Program:
    """Gelesener G-Code."""

    moves: list[Move] = field(default_factory=list)
    lines: list[int] = field(default_factory=list)
    """Zeilennummer (ab 1) zu jedem Eintrag in ``moves``."""
    warnings: list[ReadWarning] = field(default_factory=list)


def _strip_comments(line: str) -> str:
    line = re.sub(r"\([^)]*\)", " ", line)
    return line.split(";", 1)[0]


def parse(text: str) -> Program:
    """G-Code lesen, mit Zeilennummern und Warnungen."""
    prog = Program()
    pos: list[float | None] = [None, None, None]
    motion = 0
    absolute = True
    metric = True
    feed = 0.0
    rpm = 0.0
    spindle_on = False
    unknown_seen: set[str] = set()

    def warn(n: int, msg: str) -> None:
        prog.warnings.append(ReadWarning(n, msg))

    for n, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comments(raw.upper()).strip()
        if not line or line in ("%",):
            continue
        if line.startswith("O") and line[1:].strip().isdigit():
            continue
        words = _WORD.findall(line)
        rest = _WORD.sub("", line).strip()
        if rest:
            warn(n, f"Unverständlicher Text „{rest}“ wird übersprungen.")
        values: dict[str, float] = {}
        gcodes: list[int] = []
        mcodes: list[int] = []
        unsupported_block = bool(rest)
        for letter, num in words:
            v = float(num)
            if letter in ("G", "M") and not v.is_integer():
                warn(n, f"Nicht unterstützter Befehl {letter}{num}; Satz übersprungen.")
                unsupported_block = True
                continue
            if letter == "G":
                gcodes.append(round(v))
            elif letter == "M":
                mcodes.append(round(v))
            elif letter == "N":
                continue
            else:
                values[letter] = v
        machine_coords = False
        for g in gcodes:
            if g in (0, 1, 2, 3):
                motion = g
            elif g == 90:
                absolute = True
            elif g == 91:
                absolute = False
            elif g == 53:
                machine_coords = True
            elif g in (71, 21):
                metric = True
            elif g in (70, 20):
                metric = False
                warn(n, "Zoll-Angaben werden nicht unterstützt; Bewegungen übersprungen.")
            elif g in (54, 55, 56, 57, 58, 59, 43, 49):
                warn(n, f"G{g}: Koordinaten-/Längenkorrektur nicht modelliert; "
                     "Vorschau verwendet Projektkoordinaten.")
            elif g in _IGNORED_G:
                pass
            else:
                unsupported_block = True
                key = f"G{g}"
                if key not in unknown_seen:
                    warn(n, f"Unbekannter Befehl {key} wird übersprungen.")
                    unknown_seen.add(key)
        # Ereignisse vor der Bewegung
        if "F" in values:
            feed = values.pop("F")
        if "S" in values:
            rpm = values.pop("S")
            if spindle_on and not (set(mcodes) & {3, 4, 5}):
                prog.moves.append(Spindle(rpm, "cw"))
                prog.lines.append(n)
        if "T" in values:
            tool = int(values.pop("T"))
            offset = int(values.pop("D", values.pop("H", tool)))
            prog.moves.append(ToolChange(tool, offset))
            prog.lines.append(n)
        else:
            values.pop("D", None)
            values.pop("H", None)
        for m in mcodes:
            event: Move | None = None
            if m in (3, 4):
                event = Spindle(rpm, "cw" if m == 3 else "ccw")
                spindle_on = True
            elif m == 5:
                event = Spindle(0.0, "off")
                spindle_on = False
            elif m in (7, 8):
                event = Coolant(True, "mist" if m == 7 else "flood")
            elif m == 9:
                event = Coolant(False)
            elif m in (0, 1, 2, 6, 30):
                pass
            else:
                key = f"M{m}"
                if key not in unknown_seen:
                    warn(n, f"Unbekannter Befehl {key} wird übersprungen.")
                    unknown_seen.add(key)
            if event is not None:
                prog.moves.append(event)
                prog.lines.append(n)
        # Bewegung
        axes = {k: values.pop(k) for k in ("X", "Y", "Z") if k in values}
        i = values.pop("I", 0.0)
        j = values.pop("J", 0.0)
        for k in sorted(values):
            key = f"Adresse {k}"
            if key not in unknown_seen:
                warn(n, f"Unbekannte {key} wird übersprungen.")
                unknown_seen.add(key)
        arc_command = motion in (2, 3) and (i != 0.0 or j != 0.0)
        if not axes and not arc_command:
            continue
        if machine_coords:
            # G53 ohne Achsen ist der übliche Kopf des Lightchip-Posts.
            warn(n, "G53-Bewegung in Maschinenkoordinaten nicht modelliert; Satz übersprungen.")
            continue
        if unsupported_block or not metric:
            continue
        if values:
            # Insbesondere R-Bögen und weitere Achsen nicht als I/J-Bogen raten.
            continue
        new = list(pos)
        for idx, k in enumerate("XYZ"):
            if k in axes:
                prev = pos[idx]
                base = prev if (not absolute and prev is not None) else 0.0
                new[idx] = axes[k] + base
        x = new[0] if new[0] is not None else float("nan")
        y = new[1] if new[1] is not None else float("nan")
        z = new[2] if new[2] is not None else float("nan")
        if motion == 0:
            prog.moves.append(Rapid(x, y, z))
        elif motion == 1:
            prog.moves.append(Linear(x, y, z, feed))
        else:
            sx, sy = pos[0], pos[1]
            if sx is None or sy is None or math.hypot(i, j) < 1e-9:
                warn(n, "Bogen ohne bekannten Startpunkt oder I/J-Radius übersprungen.")
                continue
            cx, cy = sx + i, sy + j
            radius = math.hypot(i, j)
            if abs(math.hypot(x - cx, y - cy) - radius) > max(0.01, radius * 1e-6):
                warn(n, "I/J-Radius und Bogenendpunkt widersprechen sich; Satz übersprungen.")
                continue
            prog.moves.append(ArcXY(x, y, z, i, j, motion == 2, feed))
        prog.lines.append(n)
        pos = new
    _fill_unknown(prog)
    return prog


def _fill_unknown(prog: Program) -> None:
    """Am Anfang unbekannte Achsen mit dem ersten bekannten Wert füllen."""
    first: dict[str, float] = {}
    for m in prog.moves:
        if isinstance(m, (Rapid, Linear, ArcXY)):
            for k in ("x", "y", "z"):
                v = getattr(m, k)
                if k not in first and v == v:  # nicht NaN
                    first[k] = v
    defaults = {"x": first.get("x", 0.0), "y": first.get("y", 0.0), "z": first.get("z", START_Z)}
    for idx, m in enumerate(prog.moves):
        if isinstance(m, (Rapid, Linear, ArcXY)):
            x = m.x if m.x == m.x else defaults["x"]  # NaN ist ungleich sich selbst
            y = m.y if m.y == m.y else defaults["y"]
            z = m.z if m.z == m.z else defaults["z"]
            if (x, y, z) != (m.x, m.y, m.z):
                prog.moves[idx] = replace(m, x=x, y=y, z=z)


def read_gcode(text: str) -> list[Move]:
    """G-Code -> Bewegungsliste (Schnittstelle der Spezifikation)."""
    return parse(text).moves
