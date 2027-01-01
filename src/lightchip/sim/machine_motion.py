"""Qt-unabhängige Bewegungsplanung für die virtuelle Maschine."""
from __future__ import annotations

import math

Pos = tuple[float, float, float]


class JogMotion:
    """Fahrt über Zwischenpunkte, jede Achse mit ihrem eigenen Eilgang.

    Ein Stück dauert so lange wie die langsamste beteiligte Achse braucht
    (X/Y gemeinsam mit ``feed_xy``, Z mit ``feed_z``, beide in mm/min).
    """

    def __init__(self, start: Pos, target: Pos | list[Pos], feed_xy: float,
                 feed_z: float | None = None) -> None:
        points = target if isinstance(target, list) else [target]
        self.points = [start, *points]
        self.start = start
        self.target = self.points[-1]
        vxy = max(feed_xy, 1.0) / 60.0
        vz = max(feed_z if feed_z else feed_xy, 1.0) / 60.0
        self.durations = []
        for a, b in zip(self.points, self.points[1:], strict=False):
            dxy = math.hypot(b[0] - a[0], b[1] - a[1])
            self.durations.append(max(dxy / vxy, abs(b[2] - a[2]) / vz))
        self.total = sum(self.durations)
        self.length = sum(math.dist(a, b) for a, b in zip(self.points, self.points[1:],
                                                          strict=False))
        self.elapsed = 0.0

    @property
    def done(self) -> bool:
        return self.elapsed >= self.total - 1e-9

    def advance(self, seconds: float) -> Pos:
        """Zeit weiterzählen und die neue Lage liefern."""
        self.elapsed += seconds
        t = self.elapsed
        for (a, b), d in zip(zip(self.points, self.points[1:], strict=False),
                             self.durations, strict=True):
            if t <= d and d > 1e-12:
                f = t / d
                return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f,
                        a[2] + (b[2] - a[2]) * f)
            t -= d
        return self.target


def approach(start: Pos, goal: Pos, safe_z: float, z_last: bool = False) -> list[Pos]:
    """Anfahrweg wie an der Maschine.

    Normal: erst Z freifahren (nach oben auf ``safe_z``), dann X und Y gemeinsam,
    dann Z auf das Ziel. ``z_last`` (Werkstücknullpunkt): erst X/Y gemeinsam,
    dann Z.
    """
    if z_last:
        path = [(goal[0], goal[1], start[2]), goal]
    else:
        top = max(safe_z, goal[2])
        path = [(start[0], start[1], top), (goal[0], goal[1], top), goal]
    out: list[Pos] = []
    prev = start
    for p in path:
        if math.dist(p, prev) > 1e-9:
            out.append(p)
            prev = p
    return out or [goal]


def clamp(pos: Pos, limits: tuple[Pos, Pos] | None) -> Pos:
    """Lage auf den Verfahrweg begrenzen (Achsen ohne Weg bleiben frei)."""
    if limits is None:
        return pos
    lo, hi = limits
    out = []
    for v, a, b in zip(pos, lo, hi, strict=True):
        out.append(min(max(v, a), b) if b > a else v)
    return (out[0], out[1], out[2])
