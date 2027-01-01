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
            near = min(o.distance_to(p) for o in original)
            assert near >= abs(d) - 0.011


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
    assert out[0].end.distance_to(Vec2(17, 3)) < 0.01
    check(out, corner, 3)


def test_outer_corner_gets_arc_around_it() -> None:
    corner = path((0, 0), (20, 0), (20, 20))
    out = offset_open(corner, -3)
    assert len(out) == 3 and out[1].is_arc
    assert out[1].radius == pytest.approx(3, abs=0.01)
    assert out[1].center.distance_to(Vec2(20, 0)) < 0.02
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


@pytest.mark.parametrize("points", [
    [(0, 0), (20, 0), (21, 1), (21, 20)],  # kleine Fase in der Innenecke
    [(0, 0), (20, 0), (20, 4), (40, 4)],  # Stufe
    [(0, 0), (20, 0), (20, -10), (24, -10), (24, 0), (40, 0)],  # Nut, schmaler als Fräser
    [(0, 0), (20, 0), (21, -1), (22, 0), (40, 0)],  # Kerbe
])
@pytest.mark.parametrize("d", [5, -5])
def test_details_smaller_than_tool_stay_clear(points: list[tuple[float, float]], d: float
                                              ) -> None:
    track = path(*points)
    out = offset_open(track, d)
    check(out, track, d)
    # Anfang und Ende der Bahn stehen neben Anfang und Ende der Kontur
    assert out[0].start.distance_to(track[0].start) == pytest.approx(5, abs=0.01)
    assert out[-1].end.distance_to(track[-1].end) == pytest.approx(5, abs=0.01)


@pytest.mark.parametrize("d", [6, -6])
def test_curve_of_many_short_lines_stays_clear(d: float) -> None:
    """Welle aus kurzen Strecken, enger als der Fräser (so kommen Kurven aus DXF)."""
    wave = path(*[(x / 2, 4 * math.sin(x / 8)) for x in range(160)])
    check(offset_open(wave, d), wave, d)


def test_u_turn_goes_around_tip() -> None:
    there_and_back = path((0, 0), (20, 0), (0, 0))
    out = offset_open(there_and_back, 3)
    check(out, there_and_back, 3)
    assert max(at(s, k / 50).x for s in out for k in range(51)) == pytest.approx(23, abs=0.02)
