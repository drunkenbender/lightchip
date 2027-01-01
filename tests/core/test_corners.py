"""Abrunden/Fase/Ausstellen an Konturzügen und Konturzug aufbrechen."""

import math

import pytest

from lightchip.core.construct import rectangle
from lightchip.core.corners import (
    chamfer_all,
    chamfer_corner,
    explode,
    fillet_all,
    fillet_corner,
    nearest_corner,
)
from lightchip.core.entities import Arc, Line, Polyline
from lightchip.core.polygon import area
from lightchip.core.vec import Vec2


def rect() -> Polyline:
    return rectangle(Vec2(0, 0), Vec2(40, 20), "L")


def test_fillet_all_corners_of_rectangle() -> None:
    f, n = fillet_all(rect(), 5)
    assert n == 4 and len(f.vertices) == 8
    assert area(f) == pytest.approx(800 - 4 * (25 - math.pi * 25 / 4))


def test_fillet_too_big_leaves_corner() -> None:
    f, n = fillet_all(rect(), 25)  # kurze Seite 20 mm: 25 mm passt nicht
    assert n == 0 and len(f.vertices) == 4
    with pytest.raises(ValueError):
        fillet_corner(rect(), 0, 25)


def test_relief_adds_material_cut_outside_corner() -> None:
    g, n = fillet_all(rect(), 5, relief=True)
    assert n == 4
    assert area(g) > 800  # Freimachungen ragen über die Ecken hinaus
    # die Freimachung geht durch die Ecke selbst
    arcs = [s for s in g.segments() if s.is_arc]
    assert len(arcs) == 4
    for corner in (Vec2(0, 0), Vec2(40, 0), Vec2(40, 20), Vec2(0, 20)):
        assert any(abs(s.center.distance_to(corner) - 5) < 1e-6 for s in arcs)


def test_chamfer() -> None:
    c, n = chamfer_all(rect(), 4, 4)
    assert n == 4 and area(c) == pytest.approx(768)
    one = chamfer_corner(rect(), 0, 3, 6)
    assert len(one.vertices) == 5


def test_nearest_corner_on_clicked_side() -> None:
    r = rect()
    i = nearest_corner(r, Vec2(38, 0.2))
    assert r.vertices[i][0].distance_to(Vec2(40, 0)) < 1e-9


def test_explode_into_lines_and_arcs() -> None:
    f, _n = fillet_all(rect(), 5)
    parts = explode(f)
    assert len(parts) == 8
    assert sum(isinstance(p, Line) for p in parts) == 4
    arcs = [p for p in parts if isinstance(p, Arc)]
    assert len(arcs) == 4 and all(a.radius == pytest.approx(5) for a in arcs)
