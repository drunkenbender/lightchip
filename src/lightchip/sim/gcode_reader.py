"""G-Code lesen (M8.2): Text -> Bewegungsliste für Simulation und Prüfungen.

Verstanden wird der Lightchip/cncGraF-Dialekt: G00–G03 (XY-Bögen mit I/J),
G04, G71/G21, G90/G91, T/D, M03/M04/M05, M06, M07/M08/M09, M30/M02, S, F.

Was nicht verstanden wird, erzeugt je Satz eine Warnung mit Zeilennummer. Fehlt
dadurch eine Bewegung, zählt :attr:`Program.skipped` sie, und der Ort gilt als
unbekannt, bis neue Koordinaten kommen. Der Weg dorthin wird nicht erfunden,
sondern steht als :class:`~lightchip.cam.toolpath.Jump` in der Liste.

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
    Jump,
    Linear,
    Move,
    Rapid,
    Spindle,
    ToolChange,
)

_WORD = re.compile(r"([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")
_IGNORED_G = {40, 64, 80, 94, 97}
_WORK_ZERO_G = {54, 55, 56, 57, 58, 59}
_SHIFT_G = {10, 51, 52, 68, 92}
"""Verschieben, drehen oder skalieren die Koordinaten: danach ist kein Ort mehr sicher."""
START_Z = 50.0
"""Angenommene Z-Höhe, solange das Programm noch keine genannt hat."""
ARC_TOL = 0.05
"""So weit (mm) darf der Endpunkt neben dem Kreis liegen (gerundete Zahlen)."""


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
    skipped: int = 0
    """Sätze mit Bewegung, die in ``moves`` fehlen: Simulation unvollständig."""


@dataclass
class _Block:
    """Ein Satz, in Wörter zerlegt."""

    values: dict[str, float] = field(default_factory=dict)
    gcodes: list[int] = field(default_factory=list)
    mcodes: list[int] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    """Befehle, die es hier nicht gibt (G81, G54.1, M99 …)."""
    rest: str = ""
    """Text, der kein Wort ergibt."""


def _strip_comments(line: str) -> str:
    line = re.sub(r"\([^)]*\)", " ", line)
    return line.split(";", 1)[0]


def _split(line: str) -> _Block:
    block = _Block(rest=_WORD.sub("", line).strip())
    for letter, num in _WORD.findall(line):
        v = float(num)
        if letter == "N":
            continue
        if letter not in ("G", "M"):
            block.values[letter] = v
        elif not v.is_integer():
            block.unknown.append(f"{letter}{num}")
        elif letter == "G":
            block.gcodes.append(int(v))
        else:
            block.mcodes.append(int(v))
    return block


class _Reader:
    """Zustand der Steuerung beim Lesen."""

    def __init__(self) -> None:
        self.prog = Program()
        self.pos: list[float | None] = [None, None, None]
        self.lost: set[int] = set()
        """Achsen, deren Lage nach einem nicht gelesenen Satz unbekannt ist."""
        self.motion: int | None = 0
        """Letzter Wegbefehl; None nach einem unbekannten (z. B. Bohrzyklus)."""
        self.absolute = True
        self.metric = True
        self.plane_xy = True
        self.home: int | None = None
        """Nullpunkt (G54 …), der dem Werkstücknullpunkt des Projekts entspricht."""
        self.work_zero: int | None = None
        self.shifted = ""
        self.length = ""
        """„on“ nach G43, „off“ nach G49 mitten im Programm (Z dann unbekannt)."""
        self.feed = 0.0
        self.rpm = 0.0
        self.spindle_on = False
        self.line = 0
        self.noted: set[str] = set()

    def warn(self, text: str) -> None:
        self.prog.warnings.append(ReadWarning(self.line, text))

    def warn_once(self, key: str, text: str) -> None:
        if key not in self.noted:
            self.noted.add(key)
            self.warn(text)

    def add(self, move: Move) -> None:
        self.prog.moves.append(move)
        self.prog.lines.append(self.line)

    # --- Satz ------------------------------------------------------------------
    def block(self, line: str) -> None:
        if line.startswith("/"):
            self.warn_once("/", "Ausblendsätze (/) werden mitgerechnet.")
            line = line[1:]
        b = _split(line)
        machine_coords = dwell = False
        explicit = False
        for g in b.gcodes:
            if g in (0, 1, 2, 3):
                self.motion = g
                explicit = True
            elif g == 4:
                dwell = True
            elif g in (17, 18, 19):
                self.plane_xy = g == 17
            elif g in (90, 91):
                self.absolute = g == 90
            elif g == 53:
                machine_coords = True
            elif g in (71, 21):
                self.metric = True
            elif g in (70, 20):
                self.metric = False
                self.warn("Zoll-Angaben werden nicht unterstützt.")
            elif g in _WORK_ZERO_G:
                self.work_zero = g
                if self.home is None:
                    self.home = g
                    self.warn(f"G{g}: gilt als Werkstücknullpunkt des Projekts.")
            elif g == 43:
                self.length = "on"
                self.warn_once("G43", "G43: Werkzeuglänge wie im Projekt angenommen.")
            elif g == 49:
                self.length = "off" if self.length else ""
            elif g in _SHIFT_G:
                self.shifted = self.shifted or f"G{g}"
                b.unknown.append(f"G{g}")
            elif g not in _IGNORED_G:
                b.unknown.append(f"G{g}")
        unknown_g = [k for k in b.unknown if k.startswith("G")]
        if unknown_g and not explicit and any(k in b.values for k in "XYZ"):
            self.motion = None  # z. B. G81: folgende Koordinaten sind Bohrungen
        self._events(b)
        if b.rest:
            self.warn(f"Unverständlicher Text „{b.rest}“.")
        for key in b.unknown:
            self.warn_once(key, f"Unbekannter Befehl {key}.")
        if dwell:  # Verweilzeit: X/P/S sind Sekunden, kein Weg
            return
        axes = {k: b.values.pop(k) for k in "XYZ" if k in b.values}
        i, j = b.values.pop("I", 0.0), b.values.pop("J", 0.0)
        if b.values.get("K") == 0.0:
            del b.values["K"]  # in der XY-Ebene ohne Bedeutung
        for k in sorted(b.values):
            self.warn_once(k, f"Unbekannte Adresse {k}.")
        arc = self.motion in (2, 3)
        garbled = bool(b.rest) and (bool(axes) or any(k in b.rest for k in "XYZ"))
        if not axes and not (arc and (i != 0.0 or j != 0.0)) and not garbled:
            return
        reason = ""
        if garbled:
            reason = "Satz nicht verständlich"
        elif machine_coords:
            reason = "G53 fährt in Maschinenkoordinaten"
        elif not self.metric:
            reason = "Zoll-Angaben"
        elif self.motion is None:
            reason = "kein bekannter Wegbefehl"
        elif self.shifted:
            reason = f"Koordinaten sind seit {self.shifted} verschoben"
        elif self.work_zero != self.home:
            reason = f"Nullpunkt G{self.work_zero} liegt nicht im Projekt"
        elif self.length == "off" and "Z" in axes:
            reason = "Werkzeuglänge ist seit G49 abgeschaltet"
        elif not self.absolute and any(
                self.pos["XYZ".index(k)] is None for k in axes):
            reason = "G91 ohne bekannten Ausgangspunkt"
        if self.home is None:
            self.home = self.work_zero = 54  # Bewegung ohne Angabe: G54 ist voreingestellt
        if reason:
            # Text statt Zahlen kann jede Achse meinen
            self._skip(reason, {"X", "Y", "Z"} if garbled or self.motion is None else set(axes))
            return
        self._move(axes, i, j, "R" in b.values)

    def _events(self, b: _Block) -> None:
        """Vorschub, Drehzahl, Werkzeug und M-Befehle (wirken vor der Bewegung)."""
        values, mcodes = b.values, b.mcodes
        if "F" in values:
            self.feed = values.pop("F")
        if "S" in values:
            self.rpm = values.pop("S")
            if self.spindle_on and not (set(mcodes) & {3, 4, 5}):
                self.add(Spindle(self.rpm, "cw"))
        if "T" in values:
            tool = int(values.pop("T"))
            self.add(ToolChange(tool, int(values.pop("D", values.pop("H", tool)))))
        values.pop("D", None)
        values.pop("H", None)
        for m in mcodes:
            if m in (3, 4):
                self.spindle_on = True
                self.add(Spindle(self.rpm, "cw" if m == 3 else "ccw"))
            elif m == 5:
                self.spindle_on = False
                self.add(Spindle(0.0, "off"))
            elif m in (7, 8):
                self.add(Coolant(True, "mist" if m == 7 else "flood"))
            elif m == 9:
                self.add(Coolant(False))
            elif m not in (0, 1, 2, 6, 30):
                b.unknown.append(f"M{m}")

    # --- Bewegung ----------------------------------------------------------------
    def _skip(self, reason: str, axes: set[str]) -> None:
        """Bewegung fehlt: Lage dieser Achsen ist ab jetzt unbekannt."""
        self.prog.skipped += 1
        self.warn(f"Bewegung nicht simuliert: {reason}.")
        for idx, k in enumerate("XYZ"):
            if k in axes:
                self.lost.add(idx)
        if 2 in self.lost:  # nur zum Zeigen: lieber oben als im Material
            self.pos[2] = max(self.pos[2] if self.pos[2] is not None else START_Z, START_Z)

    def _move(self, axes: dict[str, float], i: float, j: float, has_r: bool) -> None:
        old = list(self.pos)
        unsure = bool(self.lost)
        for idx, k in enumerate("XYZ"):
            if k not in axes:
                continue
            prev = self.pos[idx]
            if self.absolute:
                self.pos[idx] = axes[k]
                self.lost.discard(idx)
            else:
                self.pos[idx] = axes[k] + (prev if prev is not None else 0.0)
        x, y, z = (v if v is not None else math.nan for v in self.pos)
        known = not self.lost and None not in self.pos
        if unsure:  # Anfang unbekannt, also auch der Weg, selbst wenn er senkrecht aussieht
            self.add(Jump(x, y, z, known))
            return
        if self.motion == 0:
            self.add(Rapid(x, y, z))
        elif self.motion == 1:
            self.add(Linear(x, y, z, self.feed))
        else:
            problem = self._arc_problem(old, x, y, i, j, has_r)
            if problem:
                self.prog.skipped += 1
                self.warn(f"Bewegung nicht simuliert: {problem}.")
                self.add(Jump(x, y, z, known))
            else:
                self.add(ArcXY(x, y, z, i, j, self.motion == 2, self.feed))

    def _arc_problem(self, start: list[float | None], x: float, y: float,
                     i: float, j: float, has_r: bool) -> str:
        sx, sy = start[0], start[1]
        radius = math.hypot(i, j)
        if not self.plane_xy:
            return "Bogen nicht in der XY-Ebene"
        if radius < 1e-9:
            return "Bogen mit R statt I/J" if has_r else "Bogen ohne I/J"
        if sx is None or sy is None:
            return "Bogen ohne bekannten Startpunkt"
        if abs(math.hypot(x - sx - i, y - sy - j) - radius) > ARC_TOL:
            return "Endpunkt liegt nicht auf dem Bogen"
        return ""


def parse(text: str) -> Program:
    """G-Code lesen, mit Zeilennummern und Warnungen."""
    reader = _Reader()
    for n, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comments(raw.upper()).strip()
        if not line or line == "%" or (line.startswith("O") and line[1:].strip().isdigit()):
            continue
        reader.line = n
        reader.block(line)
    _fill_unknown(reader.prog)
    return reader.prog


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
        if isinstance(m, (Rapid, Linear, ArcXY, Jump)):
            x = m.x if m.x == m.x else defaults["x"]  # NaN ist ungleich sich selbst
            y = m.y if m.y == m.y else defaults["y"]
            z = m.z if m.z == m.z else defaults["z"]
            if (x, y, z) != (m.x, m.y, m.z):
                prog.moves[idx] = replace(m, x=x, y=y, z=z)


def read_gcode(text: str) -> list[Move]:
    """G-Code -> Bewegungsliste (Schnittstelle der Spezifikation)."""
    return parse(text).moves
