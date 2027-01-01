"""Weitere Bearbeitungen: Dehnen, Verzerren, Raster-Reihe, Verlängern um eine Länge,
Bruch mit Intervall sowie Lochkreis und Ellipse. Wie in :mod:`lightchip.core.edit`
sind alle Funktionen rein und liefern neue Elemente.
"""

from __future__ import annotations

import math
from dataclasses import replace
from itertools import pairwise

import numpy as np

from lightchip.core.arcfit import fit_arcs
from lightchip.core.edit import Affine2, piece, position, transform
from lightchip.core.entities import (
    Arc,
    Circle,
    Entity,
    Line,
    Polyline,
    Segment,
    bbox,
    is_closed,
    length,
    polyline_from_segments,
    segments_of,
)
from lightchip.core.polygon import linearize, ring_to_polyline
from lightchip.core.units import EPS, new_id
from lightchip.core.vec import Vec2


def bounds(entities: list[Entity]) -> tuple[Vec2, Vec2]:
    """Umschließendes Rechteck mehrerer Elemente."""
    if not entities:
        raise ValueError("Keine Elemente gewählt.")
    boxes = [bbox(e) for e in entities]
    return (Vec2(min(b[0].x for b in boxes), min(b[0].y for b in boxes)),
            Vec2(max(b[1].x for b in boxes), max(b[1].y for b in boxes)))


# ---------------------------------------------------------------------------
# Dehnen und Verzerren
# ---------------------------------------------------------------------------
def stretch_matrix(lo: Vec2, hi: Vec2, handle: tuple[int, int], to: Vec2) -> Affine2:
    """Abbildung für das Ziehen an einem Griff des umschließenden Rechtecks.

    ``handle`` = (-1, 0 oder 1 in X, ebenso in Y). Die gegenüberliegende Seite
    bleibt stehen. Über sie hinweg ziehen ist nicht erlaubt.
    """
    def axis(a: float, b: float, side: int, target: float) -> tuple[float, float]:
        if side == 0 or b - a < EPS:
            return 1.0, 0.0
        fixed, moving = (a, b) if side > 0 else (b, a)
        factor = (target - fixed) / (moving - fixed)
        if factor < 1e-3:
            raise ValueError("So weit lässt sich die Geometrie nicht zusammendrücken.")
        return factor, fixed * (1.0 - factor)

    fx, tx = axis(lo.x, hi.x, handle[0], to.x)
    fy, ty = axis(lo.y, hi.y, handle[1], to.y)
    return Affine2(fx, 0.0, 0.0, fy, tx, ty)


def _is_convex(quad: list[Vec2]) -> bool:
    signs = [(quad[(i + 1) % 4] - quad[i]).cross(quad[(i + 2) % 4] - quad[(i + 1) % 4])
             for i in range(4)]
    return all(s > EPS for s in signs) or all(s < -EPS for s in signs)


def distort(entities: list[Entity], quad: list[Vec2], tol: float = 0.01) -> list[Entity]:
    """Verzerren: das umschließende Rechteck wird zum Viereck ``quad`` (links unten,
    rechts unten, rechts oben, links oben). Geraden bleiben gerade, Bögen werden zu
    Kurven aus Bögen angenähert (Abweichung höchstens ``tol``)."""
    lo, hi = bounds(entities)
    if hi.x - lo.x < EPS or hi.y - lo.y < EPS:
        raise ValueError("Zum Verzerren muss die Geometrie eine Breite und eine Höhe haben.")
    if not _is_convex(quad):
        raise ValueError("Die Ecken dürfen sich nicht überkreuzen oder nach innen klappen.")
    src = [lo, Vec2(hi.x, lo.y), hi, Vec2(lo.x, hi.y)]
    rows, rhs = [], []
    for p, q in zip(src, quad, strict=True):
        x, y = (p.x - lo.x) / (hi.x - lo.x), (p.y - lo.y) / (hi.y - lo.y)
        rows += [[x, y, 1, 0, 0, 0, -q.x * x, -q.x * y], [0, 0, 0, x, y, 1, -q.y * x, -q.y * y]]
        rhs += [q.x, q.y]
    h = np.linalg.solve(np.array(rows, dtype=float), np.array(rhs, dtype=float))

    def apply(p: Vec2) -> Vec2:
        x, y = (p.x - lo.x) / (hi.x - lo.x), (p.y - lo.y) / (hi.y - lo.y)
        w = h[6] * x + h[7] * y + 1.0
        return Vec2(float((h[0] * x + h[1] * y + h[2]) / w),
                    float((h[3] * x + h[4] * y + h[5]) / w))

    size = max(hi.x - lo.x, hi.y - lo.y)
    grow = max(1.0, max(a.distance_to(b) for a in quad for b in quad) / size)

    def one(e: Entity) -> Entity:
        if isinstance(e, Line):
            return replace(e, p1=apply(e.p1), p2=apply(e.p2))
        if not any(s.is_arc for s in segments_of(e)):
            assert isinstance(e, Polyline)
            return replace(e, vertices=tuple((apply(p), 0.0) for p, _b in e.vertices))
        pts = [apply(p) for p in linearize(e, tol / 4 / grow)]
        if is_closed(e):
            ring = ring_to_polyline(pts, e.layer, tol)
            if ring is None:
                raise ValueError("Beim Verzerren bliebe nichts übrig.")
            return replace(ring, id=e.id)
        return polyline_from_segments(e.id, e.layer, fit_arcs(pts, tol), closed=False)

    return [one(e) for e in entities]


# ---------------------------------------------------------------------------
# Reihe als Raster
# ---------------------------------------------------------------------------
def grid_array(entities: list[Entity], columns: int, rows: int, dx: float, dy: float
               ) -> list[Entity]:
    """Kopien in ``columns`` Spalten (Abstand dx) und ``rows`` Reihen (Abstand dy);
    das Original ist die erste Stelle und kommt nicht noch einmal vor."""
    if columns < 1 or rows < 1 or columns * rows < 2:
        raise ValueError("Eine Reihe braucht zusammen mindestens 2 Stück.")
    if (columns > 1 and abs(dx) < EPS) or (rows > 1 and abs(dy) < EPS):
        raise ValueError("Der Abstand darf nicht 0 sein.")
    result: list[Entity] = []
    for r in range(rows):
        for c in range(columns):
            if r or c:
                m = Affine2.translate(dx * c, dy * r)
                result.extend(replace(transform(e, m), id=new_id()) for e in entities)
    return result


# ---------------------------------------------------------------------------
# Verlängern um eine Länge, Bruch mit Intervall
# ---------------------------------------------------------------------------
def lengthen(e: Entity, amount: float, pick: Vec2, percent: bool = False) -> Entity:
    """Das Ende nahe ``pick`` um ``amount`` mm (oder Prozent) länger bzw. kürzer machen."""
    if is_closed(e):
        raise ValueError("Verlängern geht nur mit offenen Geometrien.")
    total = length(e)
    if percent:
        amount = total * amount / 100.0
    if abs(amount) < EPS:
        raise ValueError("Die Länge darf nicht 0 sein.")
    at_end = position(e, pick) >= total / 2.0
    if amount < 0:
        if total + amount <= EPS:
            raise ValueError("So weit lässt sich das Element nicht kürzen.")
        return piece(e, 0.0, total + amount) if at_end else piece(e, -amount, total)
    segs = segments_of(e)
    if not at_end:
        segs = [s.reversed() for s in reversed(segs)]
    last = segs[-1]
    if last.is_arc:
        sweep = last.sweep_rad * (last.length() + amount) / last.length()
        if abs(sweep) >= 2 * math.pi - 1e-6:
            raise ValueError("Der Bogen würde zum Vollkreis.")
        a0 = (last.start - last.center).angle_deg()
        end = Vec2.from_polar(last.radius, a0 + math.degrees(sweep), last.center)
        segs[-1] = Segment(last.start, end, math.tan(sweep / 4.0))
    else:
        segs[-1] = Segment(last.start, last.end + (last.end - last.start).normalized() * amount)
    if not at_end:
        segs = [s.reversed() for s in reversed(segs)]
    if isinstance(e, Line):
        return replace(e, p1=segs[0].start, p2=segs[-1].end)
    if isinstance(e, Arc):
        a0 = (segs[0].start - e.center).angle_deg()
        a1 = (segs[-1].end - e.center).angle_deg()
        return replace(e, start_angle=a0, end_angle=a1)
    return polyline_from_segments(e.id, e.layer, segs, closed=False)


def split_interval(e: Entity, pick: Vec2, distance: float = 0.0, count: int = 0,
                   whole: bool = True) -> list[Entity]:
    """In Stücke brechen, gemessen vom Ende nahe ``pick``.

    ``count`` ≥ 2: in so viele gleich lange Stücke. Sonst alle ``distance`` mm
    (``whole``) oder nur einmal in diesem Abstand.
    """
    total = length(e)
    closed = is_closed(e)
    if count:
        if count < 2:
            raise ValueError("Mindestens 2 Teile angeben.")
        cuts = [total * k / count for k in range(1, count)]
    else:
        if distance <= EPS:
            raise ValueError("Der Abstand muss größer als 0 sein.")
        if distance >= total - EPS:
            raise ValueError("Der Abstand ist länger als das Element.")
        n = math.ceil(total / distance - 1e-9) - 1 if whole else 1
        cuts = [distance * k for k in range(1, n + 1)]
        if not closed and position(e, pick) > total / 2.0:
            cuts = sorted(total - c for c in cuts)
    if len(cuts) > 5000:
        raise ValueError("Das ergäbe zu viele Teile. Bitte einen größeren Abstand wählen.")
    marks = [0.0, *cuts, total]
    return [piece(e, a, b, e.id if k == 0 else new_id())
            for k, (a, b) in enumerate(pairwise(marks))]


# ---------------------------------------------------------------------------
# Lochkreis und Ellipse
# ---------------------------------------------------------------------------
def bolt_circle(center: Vec2, pitch_diameter: float, hole_diameter: float, count: int,
                start_angle: float, layer: str) -> list[Entity]:
    """Bohrungen gleichmäßig auf einem Lochkreis; Winkel ab rechts gegen den Uhrzeigersinn."""
    if pitch_diameter <= EPS or hole_diameter <= EPS:
        raise ValueError("Die Durchmesser müssen größer als 0 sein.")
    if not 1 <= count <= 1000:
        raise ValueError("Die Anzahl muss zwischen 1 und 1000 liegen.")
    return [Circle(new_id(), layer,
                   Vec2.from_polar(pitch_diameter / 2, start_angle + 360.0 * k / count, center),
                   hole_diameter / 2) for k in range(count)]


def ellipse(center: Vec2, axis_x: float, axis_y: float, angle: float, layer: str,
            quadrants: int = 4, tol: float = 0.01) -> Entity:
    """Ellipse aus Bögen (Abweichung höchstens ``tol``); ``axis_*`` = ganze Achslängen."""
    if axis_x <= EPS or axis_y <= EPS:
        raise ValueError("Die Achsen müssen größer als 0 sein.")
    if not 1 <= quadrants <= 4:
        raise ValueError("Es gibt 1 bis 4 Quadranten.")
    if quadrants == 4 and abs(axis_x - axis_y) < EPS:
        return Circle(new_id(), layer, center, axis_x / 2)
    a, b = axis_x / 2, axis_y / 2
    steps = max(24, math.ceil(math.pi / 2 / math.acos(1 - min(tol / 8 / max(a, b), 0.5)) / 2))
    segs: list[Segment] = []
    for q in range(quadrants):
        pts = []
        for k in range(steps + 1):
            t = math.pi / 2 * (q + k / steps)
            pts.append(center + Vec2(a * math.cos(t), b * math.sin(t)).rotated(angle))
        if segs:
            pts[0] = segs[-1].end
        if q == 3:
            pts[-1] = segs[0].start
        segs.extend(fit_arcs(pts, tol / 2))
    return polyline_from_segments(new_id(), layer, segs, closed=quadrants == 4)
