"""Offset (Abstand) für Konturen (M4.4) mit Clipper2 über pyclipr.

Positiver Abstand macht jede geschlossene Kontur größer (außen), negativer
kleiner (innen) – unabhängig vom Umlaufsinn. Jede Kontur wird einzeln
versetzt; Inseln in Taschen behandelt später die Fräsbahn (M7).

Das Ergebnis besteht wieder aus Linien und Bögen (siehe
:mod:`lightchip.core.polygon`).
"""

from __future__ import annotations

import math

import numpy as np
import pyclipr

from lightchip.core.arcfit import fit_arcs
from lightchip.core.entities import Polyline, Segment, polyline_from_segments
from lightchip.core.polygon import as_ccw, linearize, ring_to_polyline
from lightchip.core.units import EPS
from lightchip.core.vec import Vec2

SCALE = 100_000
"""Clipper rechnet mit ganzen Zahlen: 1 mm = 100 000 Einheiten (0,01 µm)."""

_JOINS = {
    "round": pyclipr.JoinType.Round,
    "miter": pyclipr.JoinType.Miter,
    "square": pyclipr.JoinType.Square,
}


def _to_array(points: list[Vec2]) -> np.ndarray:
    return np.array([[p.x, p.y] for p in points], dtype=float)


def _to_points(arr: np.ndarray) -> list[Vec2]:
    return [Vec2(float(x), float(y)) for x, y in arr]


def offset(
    c: list[Polyline], distance: float, join: str = "round", tol: float = 0.01
) -> list[Polyline]:
    """Versetzt geschlossene Konturen um ``distance`` (mm, + außen, − innen).

    ``join``: Ecken außen ``round`` (Bogen), ``miter`` (spitz) oder ``square``.
    Eine Kontur, die beim Verkleinern verschwindet, fällt weg. Offene
    Polylinien lösen ValueError aus.
    """
    if join not in _JOINS:
        raise ValueError(f"Unbekannte Eckenart {join!r}: erlaubt sind round, miter, square.")
    result: list[Polyline] = []
    for contour in c:
        if not contour.closed:
            raise ValueError("Offset geht nur für geschlossene Konturen.")
        if abs(distance) < EPS:
            result.append(contour)
            continue
        # feiner zerlegen, damit nach dem Versetzen die Summe der Fehler ≤ tol bleibt
        pts = as_ccw(linearize(contour, tol / 4))
        off = pyclipr.ClipperOffset()
        off.scaleFactor = SCALE
        off.arcTolerance = tol / 4 * SCALE
        off.miterLimit = 10.0
        off.addPath(_to_array(pts), _JOINS[join], pyclipr.EndType.Polygon)
        for ring in off.execute(distance):
            poly = ring_to_polyline(as_ccw(_to_points(ring)), contour.layer, tol)
            if poly is not None:
                result.append(poly)
    return result


# ---------------------------------------------------------------------------
# Offene Linienzüge seitlich versetzen (links/rechts fräsen)
# ---------------------------------------------------------------------------
def _offset_segment(s: Segment, d: float) -> Segment | None:
    """Teilstück um ``d`` nach links (in Fahrtrichtung) versetzen; None = verschwindet."""
    if not s.is_arc:
        n = (s.end - s.start).normalized().perp_left()
        return Segment(s.start + n * d, s.end + n * d)
    c = s.center
    ccw = s.sweep_rad > 0
    r = s.radius - d if ccw else s.radius + d  # links von GUZ-Bogen = zur Mitte hin
    if r <= EPS:
        return None
    return Segment(c + (s.start - c).normalized() * r, c + (s.end - c).normalized() * r, s.bulge)


def offset_open(segs: list[Segment], d: float, tol: float = 0.01) -> list[Segment]:
    """Offenen Linienzug um ``d`` mm versetzen (+ links, − rechts der Fahrtrichtung).

    Außenecken bekommen einen Bogen um die Ecke (so fährt die Werkzeugmitte),
    Innenecken enden am Schnittpunkt. Stufen, Kerben und Bögen, in die das
    Werkzeug nicht passt, werden überfahren: Die Bahn bleibt überall ``d`` von
    der Kontur entfernt (Abweichung ≤ ``tol``).

    Dazu wird die Fläche gebildet, in der die Werkzeugmitte nicht stehen darf
    (alles näher als ``d``). Die Bahn ist das Stück ihres Randes zwischen dem
    versetzten Anfang und dem versetzten Ende auf der gewünschten Seite.
    """
    segs = [s for s in segs if s.length() >= EPS]
    if abs(d) < EPS or not segs:
        return segs
    first, last = _offset_segment(segs[0], d), _offset_segment(segs[-1], d)
    if len(segs) == 1:
        return [first] if first is not None else []
    start = first.start if first is not None else segs[0].start
    end = last.end if last is not None else segs[-1].end
    rings = _forbidden_rings(segs, abs(d), tol)
    ring = min(rings, key=lambda r: _nearest(r, start)[0] + _nearest(r, end)[0])
    # Clipper führt den Rand so, dass die verbotene Fläche links liegt
    a, b = (start, end) if d < 0 else (end, start)
    points = _between(ring, a, b)
    if d > 0:
        points.reverse()
    return fit_arcs(points, tol / 2)


def _forbidden_rings(segs: list[Segment], r: float, tol: float) -> list[list[Vec2]]:
    """Ränder der Fläche, die näher als ``r`` am Linienzug liegt (Löcher andersherum)."""
    pts = linearize(polyline_from_segments("", "", segs, closed=False), tol / 4)
    off = pyclipr.ClipperOffset()
    off.scaleFactor = SCALE
    off.arcTolerance = tol / 4 * SCALE
    off.addPath(_to_array(pts), pyclipr.JoinType.Round, pyclipr.EndType.Round)
    return [_to_points(ring) for ring in off.execute(r)]


def _nearest(ring: list[Vec2], p: Vec2) -> tuple[float, int, Vec2]:
    """Nächster Punkt auf dem Ring: (Abstand, Nummer der Kante, Punkt)."""
    best = (math.inf, 0, p)
    for k, a in enumerate(ring):
        b = ring[(k + 1) % len(ring)]
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.dot(ab), EPS * EPS)))
        q = a + ab * t
        best = min(best, (p.distance_to(q), k, q), key=lambda x: x[0])
    return best


def _between(ring: list[Vec2], a: Vec2, b: Vec2) -> list[Vec2]:
    """Punkte des Rings von ``a`` bis ``b`` in Umlaufrichtung, beide auf den Ring gelegt."""
    _, i, pa = _nearest(ring, a)
    _, j, pb = _nearest(ring, b)
    n = len(ring)
    steps = (j - i) % n
    if steps == 0 and ring[i].distance_to(pb) < ring[i].distance_to(pa):
        steps = n  # gleiche Kante, Ziel liegt hinter dem Anfang: einmal ganz herum
    return [pa, *(ring[(i + k) % n] for k in range(1, steps + 1)), pb]
