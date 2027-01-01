"""Linien, deren Anfang erst mit dem zweiten Punkt feststeht: Tangente und Lot.

Mit den Fängen „Tangente“ und „Lot“ darf schon der erste Punkt einer Linie ein
Element sein. Wo die Linie es berührt bzw. senkrecht trifft, ergibt sich aus dem
zweiten Punkt. Gibt es mehrere Lösungen, gewinnt die, die den Klickstellen am
nächsten liegt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from lightchip.core.entities import Entity, Segment, segments_of
from lightchip.core.units import EPS
from lightchip.core.vec import Vec2


@dataclass(frozen=True, slots=True)
class Touch:
    """Vorgemerkter Punkt auf einem Element."""

    kind: str
    """"tangent" oder "perpendicular"."""
    entity: Entity
    at: Vec2
    """Klickstelle; entscheidet zwischen mehreren Lösungen."""

    def segment(self) -> Segment:
        """Angeklicktes Teilstück."""
        segs = segments_of(self.entity)
        if self.kind == "tangent":
            segs = [s for s in segs if s.is_arc]
        if not segs:
            raise ValueError("Die Tangente braucht einen Kreis oder Bogen.")
        return min(segs, key=lambda s: s.distance_to(self.at))


def tangent_points(p: Vec2, center: Vec2, radius: float) -> list[Vec2]:
    """Berührpunkte der Tangenten von ``p`` an einen Kreis (keine, wenn p innen liegt)."""
    d = p.distance_to(center)
    if d <= radius + EPS:
        return []
    half = math.degrees(math.acos(radius / d))
    to_p = (p - center).angle_deg()
    return [Vec2.from_polar(radius, to_p + s * half, center) for s in (1.0, -1.0)]


def _to_point(t: Touch, p: Vec2) -> list[Vec2]:
    """Mögliche Punkte auf dem Element für eine Linie nach ``p``."""
    s = t.segment()
    if t.kind == "tangent":
        return tangent_points(p, s.center, s.radius)
    if s.is_arc:
        if p.distance_to(s.center) <= EPS:
            return []
        out = (p - s.center).normalized() * s.radius
        return [s.center + out, s.center - out]
    d = (s.end - s.start).normalized()
    return [s.start + d * (p - s.start).dot(d)]


def _tangent_tangent(a: Segment, b: Segment) -> list[tuple[Vec2, Vec2]]:
    d = a.center.distance_to(b.center)
    if d <= EPS:
        return []
    base = (b.center - a.center).angle_deg()
    out = []
    for side in (1.0, -1.0):  # gleiche bzw. gegenüberliegende Seite
        cos = (a.radius - side * b.radius) / d
        if abs(cos) > 1.0:
            continue
        ang = math.degrees(math.acos(cos))
        for sign in (1.0, -1.0):
            u = Vec2.from_polar(1.0, base + sign * ang)
            out.append((a.center + u * a.radius, b.center + u * (side * b.radius)))
    return out


def _both(a: Touch, b: Touch) -> list[tuple[Vec2, Vec2]]:
    sa, sb = a.segment(), b.segment()
    if a.kind == "tangent" and b.kind == "tangent":
        return _tangent_tangent(sa, sb)
    if a.kind == "tangent":
        return [(q, p) for p, q in _both(b, a)]
    # a ist ein Lot
    if sa.is_arc:
        ends = _to_point(b, sa.center)
        return [(p, q) for q in ends for p in _to_point(a, q)]
    u = (sa.end - sa.start).normalized()
    if b.kind == "tangent":
        ends = [sb.center + u * sb.radius, sb.center - u * sb.radius]
    elif sb.is_arc:
        foot = _to_point(a, sb.center)[0]
        ends = _to_point(b, foot)
    elif abs(u.cross((sb.end - sb.start).normalized())) < 1e-9:
        ends = _to_point(b, _to_point(a, a.at)[0])
    else:
        ends = []  # zwei nicht parallele Geraden haben kein gemeinsames Lot
    return [(_to_point(a, q)[0], q) for q in ends]


def touch_line(first: Touch | Vec2, second: Touch | Vec2) -> tuple[Vec2, Vec2]:
    """Anfangs- und Endpunkt der Linie; mindestens ein Ende ist vorgemerkt."""
    pairs: list[tuple[Vec2, Vec2]]
    if isinstance(first, Touch) and isinstance(second, Touch):
        pairs = _both(first, second)
    elif isinstance(first, Touch):
        assert isinstance(second, Vec2)
        pairs = [(p, second) for p in _to_point(first, second)]
    elif isinstance(second, Touch):
        pairs = [(first, p) for p in _to_point(second, first)]
    else:
        return first, second
    pairs = [(p, q) for p, q in pairs if p.distance_to(q) > EPS]
    if not pairs:
        raise ValueError("So ist keine Tangente bzw. kein Lot möglich.")

    def miss(pair: tuple[Vec2, Vec2]) -> float:
        return sum(q.distance_to(t.at if isinstance(t, Touch) else t)
                   for t, q in zip((first, second), pair, strict=True))

    return min(pairs, key=miss)
