"""3D-Volumensimulation: Hilfsfunktionen und – wenn die
Testumgebung OpenGL hat – ein echtes Bild."""

import numpy as np
import pytest
from PySide6.QtGui import QVector3D
from pytestqt.qtbot import QtBot

from lightchip.cam.stock import Stock
from lightchip.cam.toolpath import Linear, Rapid, ToolChange
from lightchip.cam.tools import Tool
from lightchip.sim.heightmap import Simulator, empty_heightmap
from lightchip.ui.solid_view import (
    SolidSimView,
    _block,
    display_arrays,
    gl_available,
    path_lines,
    tool_color,
    tool_mesh,
)

T6 = Tool(id="T02", number=2, diameter=6.0, flute_length=20.0, length=60.0)


def test_tool_colors() -> None:
    assert tool_color(1) == pytest.approx((0.10, 0.80, 0.90))  # T1 cyan
    assert tool_color(2)[0] > 0.9 and tool_color(2)[2] < 0.2  # T2 orange
    assert tool_color(9) == tool_color(1)


def test_tool_mesh_has_cutter_shank_holder() -> None:
    verts, parts = tool_mesh(T6)
    assert verts.shape[1] == 6 and len(parts) == 4
    assert parts[0][2] == tool_color(2)  # Schneide in Werkzeugfarbe
    cutter = verts[parts[0][0]:parts[0][0] + parts[0][1]]
    assert cutter[:, 2].min() == 0 and cutter[:, 2].max() == pytest.approx(20)
    assert np.hypot(cutter[:, 0], cutter[:, 1]).max() == pytest.approx(3, abs=1e-5)


def test_path_lines_colors() -> None:
    moves = [ToolChange(2, 2), Rapid(0, 0, 10), Rapid(10, 0, 10), Linear(10, 0, -2, 300),
             Linear(20, 0, -2, 900)]
    lines = path_lines(moves)
    assert lines.shape == (6, 6)
    assert tuple(lines[0, 3:]) == pytest.approx((0.95, 0.25, 0.25))  # Eilgang rot
    assert tuple(lines[-1, 3:]) == pytest.approx(tool_color(2))


def test_display_arrays_block_keeps_deepest_and_owner() -> None:
    hm = empty_heightmap(Stock(size=(10, 6, 5)), 0.5)
    assert hm.owner is not None
    hm.z[3, 4] = -4.0
    hm.owner[3, 4] = 3
    z, owner = display_arrays(hm, 1)
    assert z.shape == hm.z.shape and owner[3, 4] == 3
    zb, ob = _block(hm.z, hm.owner, 4)
    assert zb.shape == (3, 5) and zb.min() == -4.0 and ob.max() == 3


def test_solid_view_renders_stock_and_tool(qtbot: QtBot) -> None:
    if not gl_available():
        pytest.skip("kein OpenGL 3.3 in der Testumgebung")
    stock = Stock(size=(100, 60, 20))
    moves = [ToolChange(2, 2), Rapid(30, -30, 10), Linear(30, -30, -5, 300),
             Linear(70, -30, -5, 900)]
    sim = Simulator(moves, stock, {2: T6}, 0.5)
    sim.step(100)
    view = SolidSimView()
    qtbot.addWidget(view)
    view.resize(400, 300)
    view.set_moves(moves)
    view.set_heightmap(sim.hm)
    view.set_tool(T6, sim.pos)
    view.show()
    qtbot.waitExposed(view)
    img = view.grabFramebuffer()
    assert view.ok
    colors = {img.pixelColor(x, y).name() for x in range(0, 400, 7) for y in range(0, 300, 7)}
    assert len(colors) > 20  # Rohteil, Tasche, Werkzeug – nicht nur Hintergrund


def test_round_wall_has_tool_color_only(qtbot: QtBot) -> None:
    """Senkrechte runde Wände tragen die Farbe des Fräsers, ohne Streifen in Holzfarbe."""
    if not gl_available():
        pytest.skip("kein OpenGL 3.3 in der Testumgebung")
    t1 = Tool(id="T01", number=1, diameter=40.0, flute_length=20.0, length=60.0)
    sim = Simulator([ToolChange(1, 1), Rapid(0, 0, 5), Linear(0, 0, -10, 300)],
                    Stock(size=(60, 60, 20), origin="center"), {1: t1}, 0.25)
    sim.step(100)
    view = SolidSimView()
    qtbot.addWidget(view)
    view.resize(400, 300)
    view.set_wood((1.0, 0.0, 0.0))
    view.set_heightmap(sim.hm)
    view.show()
    qtbot.waitExposed(view)
    img = view.grabFramebuffer()
    mvp, _eye = view.matrices()
    for deg in range(70, 171, 5):  # Wand, die der Betrachter sieht
        a = np.radians(deg)
        p = mvp.map(QVector3D(20 * float(np.cos(a)), 20 * float(np.sin(a)), -5.0))
        color = img.pixelColor(round((p.x() + 1) / 2 * img.width()),
                               round((1 - p.y()) / 2 * img.height()))
        assert color.blue() > color.red(), deg
