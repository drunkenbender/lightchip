"""Bereichsbefehle, Dehnen/Verzerren, Raster, Verlängern, Bruch mit Intervall, Lochkreis."""

import math

import pytest

from lightchip.core import area, shape
from lightchip.core.construct import rectangle
from lightchip.core.entities import Arc, Circle, Line, bbox, is_closed, length
from lightchip.core.polygon import area as size
from lightchip.core.touch import Touch, touch_line
from lightchip.core.vec import Vec2

V = Vec2


def rect(x0, y0, x1, y1):
    return rectangle(V(x0, y0), V(x1, y1), "L1")


def sizes(parts):
    return sorted(round(size(p), 3) for p in parts)


def test_cut_closed_by_line_and_by_overlapping_rects():
    base = rect(0, 0, 100, 50)
    parts = area.cut(base, [Line("c", "L1", V(30, -10), V(30, 60))])
    assert sizes(parts) == [1500, 3500]
    assert parts[0].id == base.id and all(is_closed(p) for p in parts)
    # zwei überlappende Rechtecke, die mitten durchgehen: 5 Streifen
    parts = area.cut(base, [rect(20, -10, 60, 60), rect(40, -20, 80, 70)])
    assert sizes(parts) == [1000] * 5


def test_cut_keeps_exact_arcs():
    parts = area.cut(Circle("k", "L1", V(0, 0), 10), [Line("c", "L1", V(-20, 0), V(20, 0))])
    assert sizes(parts) == pytest.approx([50 * math.pi] * 2, abs=1e-3)
    assert all(sum(s.is_arc for s in p.segments()) >= 1 for p in parts)


def test_cutter_ending_inside_does_not_cut():
    base = rect(0, 0, 100, 50)
    assert area.cut(base, [Line("c", "L1", V(30, -10), V(30, 20))]) == [base]
    # zwei Linien, die zusammen durchgehen, schneiden
    two = [Line("a", "L1", V(30, -10), V(30, 20)), Line("b", "L1", V(30, 20), V(110, 20))]
    assert sizes(area.cut(base, two)) == [1400, 3600]


def test_cut_open_line():
    line = Line("l", "L1", V(0, 0), V(100, 0))
    parts = area.cut(line, [rect(20, -5, 60, 5)])
    assert sorted(length(p) for p in parts) == pytest.approx([20, 40, 40])


def test_delete_inside_and_trim_outside():
    base, tool = rect(0, 0, 100, 50), rect(60, 20, 140, 90)
    assert sizes(area.delete_inside(base, [tool])) == [5000 - 40 * 30]
    assert sizes(area.trim_outside(base, [tool])) == [40 * 30]
    line = Line("l", "L1", V(0, 30), V(200, 30))
    assert sum(length(p) for p in area.delete_inside(line, [tool])) == pytest.approx(120)
    assert length(area.trim_outside(line, [tool])[0]) == pytest.approx(80)
    inner = rect(70, 30, 80, 40)
    assert area.delete_inside(inner, [tool]) == []
    with pytest.raises(ValueError):
        area.trim_outside(inner, [tool])
    with pytest.raises(ValueError):
        area.delete_inside(base, [line])


def test_shared_edge_is_harmless():
    base = rect(0, 0, 100, 50)
    assert sizes(area.delete_inside(base, [rect(60, 0, 100, 50)])) == [3000]
    assert area.cut(base, [rect(100, 0, 150, 50)]) == [base]


def test_stretch_and_distort():
    base = rect(0, 0, 100, 50)
    m = shape.stretch_matrix(V(0, 0), V(100, 50), (1, 0), V(150, 7))
    assert m.apply(V(100, 50)) == V(150, 50) and m.apply(V(0, 0)) == V(0, 0)
    with pytest.raises(ValueError):
        shape.stretch_matrix(V(0, 0), V(100, 50), (1, 0), V(-5, 0))
    quad = [V(0, 0), V(100, 0), V(80, 60), V(10, 50)]
    out = shape.distort([base], quad)[0]
    corners = [p for p, _b in out.vertices]
    assert all(min(c.distance_to(q) for c in corners) < 1e-6 for q in quad)
    circle = shape.distort([Circle("k", "L1", V(50, 25), 25)], [
        V(25, 0), V(75, 0), V(75, 100), V(25, 100)])[0]
    lo, hi = bbox(circle)
    assert (hi.x - lo.x, hi.y - lo.y) == pytest.approx((50, 100), abs=0.03)
    with pytest.raises(ValueError):
        shape.distort([base], [V(0, 0), V(100, 0), V(10, 10), V(0, 50)])


def test_grid_array():
    out = shape.grid_array([Circle("k", "L1", V(0, 0), 2)], 3, 2, 10, 20)
    assert len(out) == 5
    assert {(c.center.x, c.center.y) for c in out} == {(10, 0), (20, 0), (0, 20), (10, 20),
                                                      (20, 20)}
    with pytest.raises(ValueError):
        shape.grid_array([], 1, 1, 10, 10)


@pytest.mark.parametrize("ccw", [True, False])
def test_lengthen(ccw):
    line = Line("l", "L1", V(0, 0), V(100, 0))
    assert shape.lengthen(line, 20, V(95, 0)).p2 == V(120, 0)
    assert shape.lengthen(line, -20, V(5, 0)).p1 == V(20, 0)
    assert shape.lengthen(line, 10, V(5, 0), percent=True).p1 == V(-10, 0)
    arc = Arc("a", "L1", V(0, 0), 10, 0, 90, True) if ccw else Arc(
        "a", "L1", V(0, 0), 10, 90, 0, False)
    for pick in (arc.start_point, arc.end_point):
        longer = shape.lengthen(arc, 5, pick)
        assert length(longer) == pytest.approx(length(arc) + 5)
        assert longer.ccw == ccw
    with pytest.raises(ValueError):
        shape.lengthen(rect(0, 0, 10, 10), 5, V(0, 0))


def test_split_interval():
    line = Line("l", "L1", V(0, 0), V(100, 0))
    def lengths(**kw):
        return [round(length(p), 6) for p in shape.split_interval(line, kw.pop("at"), **kw)]
    assert lengths(at=V(0, 0), count=4) == [25] * 4
    assert lengths(at=V(0, 0), distance=30) == [30, 30, 30, 10]
    assert lengths(at=V(100, 0), distance=30) == [10, 30, 30, 30]
    assert lengths(at=V(100, 0), distance=30, whole=False) == [70, 30]
    parts = shape.split_interval(Circle("k", "L1", V(0, 0), 10), V(10, 0), count=3)
    assert len(parts) == 3 and all(isinstance(p, Arc) for p in parts)


def test_bolt_circle_and_ellipse():
    holes = shape.bolt_circle(V(10, 0), 80, 6, 6, 90, "L1")
    assert len(holes) == 6 and holes[0].center.almost_equal(V(10, 40))
    e = shape.ellipse(V(5, 5), 80, 40, 0, "L1")
    assert is_closed(e) and size(e) == pytest.approx(math.pi * 800, abs=1)
    assert len(e.vertices) < 60
    lo, hi = bbox(e)
    assert (hi.x - lo.x, hi.y - lo.y) == pytest.approx((80, 40), abs=0.02)
    half = shape.ellipse(V(0, 0), 80, 40, 0, "L1", quadrants=2)
    assert not is_closed(half)


def test_touch_lines():
    k = Circle("k", "L1", V(0, 0), 10)
    p, q = touch_line(Touch("tangent", k, V(0, 10)), V(30, 10))
    assert p.almost_equal(V(0, 10)) and q == V(30, 10)
    p, _ = touch_line(Touch("tangent", k, V(0, -10)), V(30, 10))
    assert p.y < 0
    k2 = Circle("k2", "L1", V(50, 0), 10)
    p, q = touch_line(Touch("tangent", k, V(0, 10)), Touch("tangent", k2, V(50, 10)))
    assert p.almost_equal(V(0, 10)) and q.almost_equal(V(50, 10))
    p, q = touch_line(Touch("tangent", k, V(0, 10)), Touch("tangent", k2, V(50, -10)))
    assert abs((q - p).dot(p)) < 1e-6 and p.y > 0 > q.y
    line = Line("l", "L1", V(0, 0), V(100, 0))
    p, _ = touch_line(Touch("perpendicular", line, V(5, 0)), V(40, 30))
    assert p.almost_equal(V(40, 0))
    p, _ = touch_line(Touch("perpendicular", k, V(-10, 0)), V(30, 0))
    assert p.almost_equal(V(-10, 0))
    k3 = Circle("k3", "L1", V(50, 40), 10)
    p, q = touch_line(Touch("perpendicular", line, V(60, 0)), Touch("tangent", k3, V(60, 41)))
    assert p.almost_equal(V(60, 0)) and q.almost_equal(V(60, 40))
    with pytest.raises(ValueError):
        touch_line(Touch("tangent", k, V(0, 10)), V(1, 1))
