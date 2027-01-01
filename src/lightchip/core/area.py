"""Bereichsbefehle: Schnitt, Löschen und Stutzen von Flächen an anderen Konturen.

* **Schnitt**: Eine geschlossene Kontur zerfällt an den schneidenden Konturen in
  mehrere geschlossene Teilflächen, eine offene in Teilstücke.
* **Löschen**: Was innerhalb der gewählten Begrenzung liegt, fällt weg.
* **Stutzen**: Was außerhalb der gewählten Begrenzung liegt, fällt weg.

Die schneidenden bzw. begrenzenden Konturen bleiben immer unverändert. Gerechnet
wird direkt mit Linien und Bögen, die Teilflächen behalten also exakte Bögen.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import replace

from lightchip.core.contours import build_contours
from lightchip.core.edit import piece, position
from lightchip.core.entities import (
    Entity,
    Polyline,
    Segment,
    distance_to,
    is_closed,
    length,
    polyline_from_segments,
    segments_of,
)
from lightchip.core.intersect import intersections
from lightchip.core.polygon import area, closed_polyline, contains, signed_area
from lightchip.core.units import new_id
from lightchip.core.vec import Vec2

TINY = 1e-6
"""Kleinere Stücke (mm) und Flächen (mm²) gelten als nicht vorhanden."""
CONTAINS_TOL = 0.001


def _cut_positions(e: Entity, cutter: Entity) -> list[float]:
    """Schnittstellen auf ``e`` als Länge ab Anfang, ohne doppelte."""
    result: list[float] = []
    for t in sorted(position(e, p) for p in intersections(e, cutter)):
        if not result or t - result[-1] > TINY:
            result.append(t)
    if len(result) > 1 and is_closed(e) and length(e) - result[-1] + result[0] <= TINY:
        result.pop()  # Anfang und Ende sind derselbe Punkt
    return result


def _pieces(e: Entity, cuts: list[float]) -> list[Entity]:
    """Teilstücke zwischen den Schnittstellen (geschlossen: über den Anfang hinweg)."""
    total = length(e)
    if not cuts:
        return [e]
    if is_closed(e):
        if len(cuts) < 2:
            return [e]
        return [piece(e, a, b, new_id()) for a, b in zip(cuts, cuts[1:] + cuts[:1], strict=True)]
    bounds = [0.0, *(c for c in cuts if TINY < c < total - TINY), total]
    if len(bounds) == 2:
        return [e]
    return [piece(e, a, b, new_id()) for a, b in itertools.pairwise(bounds)]


def _middle(e: Entity) -> Vec2:
    """Punkt auf halber Länge."""
    rest = length(e) / 2.0
    segs = segments_of(e)
    for s in segs:
        if rest <= s.length():
            return s.point_at_length(rest)
        rest -= s.length()
    return segs[-1].end


def _strictly_inside(contour: Entity, p: Vec2) -> bool:
    return distance_to(contour, p) > TINY and contains(contour, p, CONTAINS_TOL)


def _closed_from(segs: list[Segment], layer: str) -> Polyline | None:
    segs = [s for s in segs if s.length() > TINY]
    if len(segs) < 2:
        return None
    ring = polyline_from_segments(new_id(), layer, segs, closed=True)
    return ring if area(ring) > TINY else None


def _split_region(region: Polyline, cutter: Entity) -> list[Polyline]:
    """Fläche an einem Schneidzug teilen (so oft, wie er sie durchquert)."""
    for part in _pieces(cutter, _cut_positions(cutter, region)):
        if is_closed(part):
            continue
        segs = segments_of(part)
        start, end = segs[0].start, segs[-1].end
        if distance_to(region, start) > 1e-4 or distance_to(region, end) > 1e-4:
            continue  # Schneide endet mitten in der Fläche
        if start.distance_to(end) <= TINY or not _strictly_inside(region, _middle(part)):
            continue
        ta, tb = position(region, start), position(region, end)
        total = length(region)
        if abs(ta - tb) <= TINY or total - abs(ta - tb) <= TINY:
            continue
        back = [s.reversed() for s in reversed(segs)]
        one = _closed_from(segments_of(piece(region, ta, tb)) + back, region.layer)
        two = _closed_from(segments_of(piece(region, tb, ta)) + segs, region.layer)
        if one is None or two is None:
            continue
        return [*_split_region(one, cutter), *_split_region(two, cutter)]
    return [region]


def _cutters(cutters: list[Entity]) -> list[Entity]:
    """Einzelne Linien und Bögen, die zusammenhängen, zählen als ein Schneidzug."""
    found = build_contours(cutters)
    return [*found.contours, *found.open_chains]


def cut(target: Entity, cutters: list[Entity]) -> list[Entity]:
    """Bereich Schnitt. Ohne Schnitt kommt ``[target]`` zurück."""
    edges = _cutters([c for c in cutters if c.id != target.id])
    if is_closed(target):
        regions = [closed_polyline(target)]
        for edge in edges:
            regions = [r for region in regions for r in _split_region(region, edge)]
        if len(regions) == 1:
            return [target]
        same = signed_area(target) >= 0
        out: list[Entity] = []
        for k, r in enumerate(regions):
            if (signed_area(r) >= 0) != same:
                segs = [s.reversed() for s in reversed(segments_of(r))]
                r = polyline_from_segments(r.id, r.layer, segs, closed=True)
            out.append(replace(r, id=target.id if k == 0 else r.id))
        return out
    cuts = sorted({round(t, 9) for edge in edges for t in _cut_positions(target, edge)})
    merged: list[float] = []
    for t in cuts:
        if not merged or t - merged[-1] > TINY:
            merged.append(t)
    parts = _pieces(target, merged)
    if len(parts) == 1:
        return [target]
    return [replace(p, id=target.id) if k == 0 else p for k, p in enumerate(parts)]


def _inner_point(region: Entity) -> Vec2:
    """Irgendein Punkt sicher innerhalb der Fläche, nahe am längsten Stück."""
    for s in sorted(segments_of(region), key=lambda x: -x.length()):
        mid = s.point_at_length(s.length() / 2.0)
        if s.is_arc:
            normal = (s.center - mid).normalized()
        else:
            normal = (s.end - s.start).normalized().perp_left()
        for step in (0.05, 0.005):
            for sign in (1.0, -1.0):
                p = mid + normal * (sign * step)
                if contains(region, p, CONTAINS_TOL):
                    return p
    return _middle(region)


def _bounds(bounds: list[Entity]) -> list[Polyline]:
    closed = build_contours(bounds).contours
    if not closed:
        raise ValueError("Die Begrenzung muss eine geschlossene Kontur sein.")
    return closed


def _filter(target: Entity, bounds: list[Entity], keep: Callable[[bool], bool]) -> list[Entity]:
    closed = _bounds([b for b in bounds if b.id != target.id])
    parts = cut(target, list(closed))
    result = []
    for p in parts:
        probe = _inner_point(p) if is_closed(p) else _middle(p)
        if keep(any(contains(b, probe, CONTAINS_TOL) for b in closed)):
            result.append(p)
    if result == [target]:
        raise ValueError("Hier überschneidet sich nichts, das Element bleibt, wie es ist.")
    return [replace(p, id=target.id) if k == 0 else (
        p if p.id != target.id else replace(p, id=new_id())) for k, p in enumerate(result)]


def delete_inside(target: Entity, bounds: list[Entity]) -> list[Entity]:
    """Bereich Löschen: Teile innerhalb der Begrenzung entfernen (leer = alles weg)."""
    return _filter(target, bounds, lambda inside: not inside)


def trim_outside(target: Entity, bounds: list[Entity]) -> list[Entity]:
    """Bereich Stutzen: Teile außerhalb der Begrenzung entfernen (leer = alles weg)."""
    return _filter(target, bounds, lambda inside: inside)


def total_area(entities: list[Entity]) -> float:
    """Summe der Flächen (zum Prüfen)."""
    return math.fsum(area(e) for e in entities)
