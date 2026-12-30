"""Ecken von Konturzügen abrunden, anfasen und ausstellen.

Wie in CAM „Abrunden“/„Fase“:

* **einzeln**: eine angeklickte Ecke eines Konturzugs,
* **alle**: alle Ecken, an die das gedachte Testwerkzeug mit dem Radius passt
  (Ecken mit zu kurzen Nachbarkanten bleiben, wie sie sind),
* **Ecken ausstellen**: statt einer Rundung bekommt die Ecke eine Freimachung
  (Kreis mit dem Radius, der durch die Ecke geht), damit z. B. eine Kiste mit
  scharfen Ecken in die gefräste Tasche passt.

Bearbeitet werden nur Ecken zwischen zwei geraden Kanten.
Ohne Qt, damit die Rechnung testbar bleibt.
"""

from __future__ import annotations

import math
from dataclasses import replace

from openmill.core.entities import Arc, Entity, Line, Polyline, Segment, segments_of
from openmill.core.polygon import signed_area
from openmill.core.units import EPS, new_id
from openmill.core.vec import Vec2

Vertex = tuple[Vec2, float]


def _bulge(sweep_rad: float) -> float:
    return math.tan(sweep_rad / 4.0)


def _neighbours(poly: Polyline, i: int) -> tuple[int, int] | None:
    n = len(poly.vertices)
    if poly.closed:
        return (i - 1) % n, (i + 1) % n
    if 0 < i < n - 1:
        return i - 1, i + 1
    return None


def corner_count(poly: Polyline) -> int:
    return len(poly.vertices)


def _corner_geometry(poly: Polyline, i: int) -> tuple[Vec2, Vec2, Vec2, float, float] | None:
    """(Ecke, Richtung hinein, Richtung hinaus, Länge davor, Länge danach) oder None."""
    nb = _neighbours(poly, i)
    if nb is None:
        return None
    a, b = nb
    verts = poly.vertices
    if abs(verts[a][1]) > 1e-12 or abs(verts[i][1]) > 1e-12:
        return None  # eine der Kanten ist ein Bogen
    p_prev, p, p_next = verts[a][0], verts[i][0], verts[b][0]
    l_in, l_out = p.distance_to(p_prev), p.distance_to(p_next)
    if l_in < EPS or l_out < EPS:
        return None
    u_in = (p - p_prev) * (1.0 / l_in)
    u_out = (p_next - p) * (1.0 / l_out)
    if abs(u_in.cross(u_out)) < 1e-9:
        return None  # gerade durch, keine Ecke
    return p, u_in, u_out, l_in, l_out


def _replace_vertex(poly: Polyline, i: int, new: list[Vertex]) -> Polyline:
    verts = list(poly.vertices)
    verts[i:i + 1] = new
    return replace(poly, vertices=tuple(verts))


def fillet_corner(poly: Polyline, i: int, radius: float, relief: bool = False) -> Polyline:
    """Ecke ``i`` abrunden bzw. ausstellen. ValueError, wenn es nicht passt."""
    geo = _corner_geometry(poly, i)
    if geo is None:
        raise ValueError("An dieser Stelle ist keine Ecke zwischen zwei geraden Kanten.")
    if radius <= EPS:
        raise ValueError("Der Radius muss größer als 0 sein.")
    p, u_in, u_out, l_in, l_out = geo
    turn = math.acos(max(-1.0, min(1.0, u_in.dot(u_out))))  # Richtungsänderung
    corner = math.pi - turn  # Innenwinkel zwischen den Kanten
    left = u_in.cross(u_out) > 0
    if not relief:
        t = radius / math.tan(corner / 2.0)
        if t > l_in + 1e-9 or t > l_out + 1e-9:
            raise ValueError("Der Radius ist für diese Ecke zu groß.")
        t1, t2 = p - u_in * t, p + u_out * t
        bulge = _bulge(turn) * (1.0 if left else -1.0)
        new = [(t1, bulge), (t2, poly.vertices[i][1])]
    else:
        # Freimachung: Kreis mit dem Radius, Mitte auf der Winkelhalbierenden, durch die Ecke
        d = (u_out - u_in).normalized()
        c = p + d * radius
        s = 2.0 * radius * math.cos(corner / 2.0)
        if s > l_in + 1e-9 or s > l_out + 1e-9:
            raise ValueError("Der Radius ist für diese Ecke zu groß.")
        t1, t2 = p - u_in * s, p + u_out * s
        a1 = math.atan2(t1.y - c.y, t1.x - c.x)
        a2 = math.atan2(t2.y - c.y, t2.x - c.x)
        ap = math.atan2(p.y - c.y, p.x - c.x)
        ccw = (a2 - a1) % (2 * math.pi)
        through = (ap - a1) % (2 * math.pi)
        sweep = ccw if through <= ccw else -((a1 - a2) % (2 * math.pi))
        new = [(t1, _bulge(sweep)), (t2, poly.vertices[i][1])]
    return _replace_vertex(poly, i, new)


def chamfer_corner(poly: Polyline, i: int, d1: float, d2: float) -> Polyline:
    """Ecke ``i`` anfasen: ``d1`` auf der Kante davor, ``d2`` auf der Kante danach."""
    geo = _corner_geometry(poly, i)
    if geo is None:
        raise ValueError("An dieser Stelle ist keine Ecke zwischen zwei geraden Kanten.")
    if d1 <= EPS or d2 <= EPS:
        raise ValueError("Die Abstände müssen größer als 0 sein.")
    p, u_in, u_out, l_in, l_out = geo
    if d1 > l_in + 1e-9 or d2 > l_out + 1e-9:
        raise ValueError("Die Fase ist für diese Ecke zu groß.")
    return _replace_vertex(poly, i, [(p - u_in * d1, 0.0), (p + u_out * d2, poly.vertices[i][1])])


def _convex(poly: Polyline, i: int) -> bool:
    """Ecke ragt nach außen (nur sinnvoll bei geschlossenen Konturen)."""
    geo = _corner_geometry(poly, i)
    if geo is None:
        return False
    _p, u_in, u_out, _a, _b = geo
    ccw = signed_area(poly) > 0
    return (u_in.cross(u_out) > 0) == ccw


def _all_corners(poly: Polyline, apply_one: object,
                 only_convex: bool = False) -> tuple[Polyline, int]:
    count = 0
    i = 0
    while i < len(poly.vertices):
        if only_convex and not _convex(poly, i):
            i += 1
            continue
        try:
            new = apply_one(poly, i)  # type: ignore[operator]
        except ValueError:
            i += 1
            continue
        added = len(new.vertices) - len(poly.vertices)
        poly = new
        count += 1
        i += 1 + added
    return poly, count


def fillet_all(poly: Polyline, radius: float, relief: bool = False) -> tuple[Polyline, int]:
    """Alle Ecken, an die das Testwerkzeug passt. Rückgabe: neuer Zug, Anzahl Ecken.

    Beim Ausstellen nur die nach außen ragenden Ecken (dort kommt der Fräser nicht hin).
    """
    return _all_corners(poly, lambda q, k: fillet_corner(q, k, radius, relief),
                        only_convex=relief and poly.closed)


def chamfer_all(poly: Polyline, d1: float, d2: float) -> tuple[Polyline, int]:
    return _all_corners(poly, lambda q, k: chamfer_corner(q, k, d1, d2))


def nearest_corner(poly: Polyline, at: Vec2) -> int:
    """Ecke des angeklickten Stücks, die dem Klick am nächsten liegt."""
    segs = poly.segments()
    n = len(poly.vertices)
    k = min(range(len(segs)), key=lambda j: segs[j].distance_to(at))
    s = segs[k]
    return k if at.distance_to(s.start) <= at.distance_to(s.end) else (k + 1) % n


def explode(e: Entity, layer: str | None = None) -> list[Entity]:
    """Konturzug in seine einzelnen Linien und Bögen zerlegen (CAM „Konturzug aufbrechen“)."""
    if not isinstance(e, Polyline):
        return [e]
    out: list[Entity] = []
    for s in segments_of(e):
        if s.length() < EPS:
            continue
        out.append(_segment_entity(s, layer or e.layer))
    return out


def _segment_entity(s: Segment, layer: str) -> Entity:
    if not s.is_arc:
        return Line(new_id(), layer, s.start, s.end)
    c = s.center
    a0 = math.degrees(math.atan2(s.start.y - c.y, s.start.x - c.x))
    a1 = math.degrees(math.atan2(s.end.y - c.y, s.end.x - c.x))
    return Arc(new_id(), layer, c, s.radius, a0 % 360.0, a1 % 360.0, s.sweep_rad > 0)
