"""Offene Linienzüge seitlich versetzen: so fährt der Fräser links/rechts einer Kontur."""

import math
from itertools import pairwise

import pytest

from lightchip.core.entities import Segment
from lightchip.core.offset import offset_open
from lightchip.core.vec import Vec2


def path(*pts: tuple[float, float]) -> list[Segment]:
    v = [Vec2(*p) for p in pts]
    return [Segment(a, b) for a, b in pairwise(v)]


def check(out: list[Segment], original: list[Segment], d: float) -> None:
    """Lückenlos, und kein Punkt der Bahn liegt näher an der Kontur als ``d``."""
    for a, b in pairwise(out):
        assert a.end.distance_to(b.start) < 1e-6
    for s in out:
        for i in range(21):
            p = at(s, i / 20)
            near = min(p.distance_to(at(o, k / 400)) for o in original for k in range(401))
            assert near >= abs(d) - 1e-3


def at(s: Segment, t: float) -> Vec2:
    if not s.is_arc:
        return s.start + (s.end - s.start) * t
    r = s.start - s.center
    a = s.sweep_rad * t
    return s.center + Vec2(r.x * math.cos(a) - r.y * math.sin(a),
                           r.x * math.sin(a) + r.y * math.cos(a))


def test_line_left_and_right() -> None:
    line = path((0, 0), (10, 0))
    (left,), (right,) = offset_open(line, 3), offset_open(line, -3)
    assert (left.start, left.end) == (Vec2(0, 3), Vec2(10, 3))
    assert (right.start, right.end) == (Vec2(0, -3), Vec2(10, -3))


def test_zero_distance_keeps_path() -> None:
    line = path((0, 0), (10, 0), (10, 10))
    assert offset_open(line, 0) == line
    assert offset_open([], 3) == []


def test_inner_corner_is_cut_at_intersection() -> None:
    corner = path((0, 0), (20, 0), (20, 20))  # Linkskurve, Bahn links = innen
    out = offset_open(corner, 3)
    assert len(out) == 2
    assert out[0].end.distance_to(Vec2(17, 3)) < 1e-9
    check(out, corner, 3)


def test_outer_corner_gets_arc_around_it() -> None:
    corner = path((0, 0), (20, 0), (20, 20))
    out = offset_open(corner, -3)
    assert len(out) == 3 and out[1].is_arc
    assert out[1].radius == pytest.approx(3)
    assert out[1].center.distance_to(Vec2(20, 0)) < 1e-9
    check(out, corner, 3)


@pytest.mark.parametrize("d", [4.0, -4.0])
@pytest.mark.parametrize("bulge", [1.0, -1.0, 0.4, -0.4])
def test_arc_changes_radius_by_distance(d: float, bulge: float) -> None:
    arc = [Segment(Vec2(0, 0), Vec2(20, 0), bulge)]
    (out,) = offset_open(arc, d)
    assert out.center.distance_to(arc[0].center) < 1e-6
    assert abs(out.radius - arc[0].radius) == pytest.approx(4)
    check([out], arc, d)


@pytest.mark.parametrize("d", [2.0, -2.0])
@pytest.mark.parametrize("bulge", [1.0, -1.0])
def test_line_arc_line_stays_clear(d: float, bulge: float) -> None:
    track = [Segment(Vec2(0, 0), Vec2(20, 0)), Segment(Vec2(20, 0), Vec2(40, 0), bulge),
             Segment(Vec2(40, 0), Vec2(60, 0))]
    out = offset_open(track, d)
    assert len(out) >= 3
    check(out, track, d)


def test_arc_smaller_than_tool_vanishes() -> None:
    arc = [Segment(Vec2(0, 0), Vec2(4, 0), 1.0)]  # Radius 2, GUZ: links = innen
    assert offset_open(arc, 3) == []


@pytest.mark.xfail(strict=True, reason="bekannter Fehler: Stufen kürzer als der Fräserradius")
def test_step_shorter_than_tool_radius_stays_clear() -> None:
    """Stufe von 1 mm, Fräserradius 3: die Bahn darf die Kontur nicht verletzen."""
    step = path((0, 0), (20, 0), (20, 1), (40, 1))
    for d in (3, -3):
        check(offset_open(step, d), step, d)


def test_vanished_fillet_stays_clear() -> None:
    """Innenradius 2 zwischen zwei Geraden, Fräserradius 3."""
    b = math.tan(math.pi / 8)
    track = [Segment(Vec2(0, 0), Vec2(18, 0)), Segment(Vec2(18, 0), Vec2(20, 2), b),
             Segment(Vec2(20, 2), Vec2(20, 20))]
    check(offset_open(track, 3), track, 3)
