"""Bild, Fänge, Löschen, Messen."""

from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QSettings, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QStyle, QStyleOptionSpinBox
from pytestqt.qtbot import QtBot

from lightchip.core.construct import rectangle
from lightchip.core.entities import Circle, Line
from lightchip.core.snap import Restrict, SnapMode, snap
from lightchip.core.vec import Vec2
from lightchip.image.vectorize import _corners, _smooth_ring
from lightchip.ui import spin_drag
from lightchip.ui.main_window import DRAW_TAB, MainWindow
from lightchip.ui.view_transform import ViewTransform


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.activateWindow()
    w.tabs.setCurrentIndex(DRAW_TAB)
    w.canvas.view = ViewTransform(w.canvas.width(), w.canvas.height(), 2.0, Vec2(0, 0))
    w.ask_before_close = False
    yield w


def screen(w: MainWindow, x: float, y: float) -> QPoint:
    sx, sy = w.canvas.view.to_screen(Vec2(x, y))
    return QPoint(round(sx), round(sy))


def test_auto_snap_off_at_start(window: MainWindow) -> None:
    assert not window.draw_page.snap_bar.is_on("auto")


def test_escape_ends_command_with_focus_elsewhere(qtbot: QtBot, window: MainWindow) -> None:
    dp = window.draw_page
    window.project.document.add(rectangle(Vec2(0, 0), Vec2(10, 10), "L1"))
    dp.start_tool("rotate")
    assert window.canvas.tool is not None
    window.layers_panel.setFocus()  # Fokus im Projektmanager, nicht auf der Zeichnung
    qtbot.keyClick(window.layers_panel, Qt.Key.Key_Escape)
    assert window.canvas.tool is None


def test_delete_command_first_then_pick(qtbot: QtBot, window: MainWindow) -> None:
    doc = window.project.document
    doc.add(Line("a", "L1", Vec2(0, 0), Vec2(50, 0)))
    doc.add(Line("b", "L1", Vec2(0, 20), Vec2(50, 20)))
    window.delete_selected()  # Entf bzw. Knopf ohne Auswahl: Befehl Löschen
    assert window.draw_page.current_spec is not None
    assert window.draw_page.current_spec.key == "delete"
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=screen(window, 25, 0))
    assert window.canvas.selected == {"a"}
    qtbot.mouseClick(window.canvas, Qt.MouseButton.RightButton, pos=screen(window, 25, 0))
    assert [e.id for e in doc.entities] == ["b"]
    # Befehl bleibt aktiv, rechte Maustaste ohne Auswahl beendet ihn
    qtbot.mouseClick(window.canvas, Qt.MouseButton.RightButton, pos=screen(window, 25, 0))
    assert window.canvas.tool is None


def test_measure_distance(window: MainWindow) -> None:
    messages: list[str] = []
    window.draw_page.message.connect(messages.append)
    window.draw_page.start_tool("measure")
    tool = window.canvas.tool
    assert tool is not None
    tool.click(Vec2(0, 0))
    tool.click(Vec2(30, 40))
    assert any("Abstand 50,000 mm" in m for m in messages)
    assert not window.project.document.entities


def test_intersection_snap_is_one_shot(qtbot: QtBot, window: MainWindow) -> None:
    doc = window.project.document
    doc.add(Line("h", "L1", Vec2(-50, 0), Vec2(50, 0)))
    doc.add(Line("v", "L1", Vec2(10, -50), Vec2(10, 50)))
    dp = window.draw_page
    dp.start_tool("line_2p")
    isect = dp.snap_bar.actions_by_name["intersection"]
    isect.setChecked(True)
    assert window.canvas.isect_armed
    assert "erstes Element" in dp.input.placeholderText()
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=screen(window, -30, 0))
    assert "zweites Element" in dp.input.placeholderText()
    qtbot.mouseClick(window.canvas, Qt.MouseButton.LeftButton, pos=screen(window, 10, 30))
    tool = window.canvas.tool
    assert tool is not None and tool.last_point is not None
    assert tool.last_point.distance_to(Vec2(10, 0)) < 1e-9
    assert not isect.isChecked() and not window.canvas.isect_armed


def test_intersection_needs_point_command(window: MainWindow) -> None:
    isect = window.draw_page.snap_bar.actions_by_name["intersection"]
    isect.setChecked(True)  # ohne Befehl: geht nicht, Knopf springt zurück
    assert not isect.isChecked()


def test_tangent_snap_keeps_point_on_circle() -> None:
    c = Circle("k", "L1", Vec2(0, 0), 10)
    base = Vec2(-40, 0)
    # Zeiger auf dem Kreis, weit weg von den Berührpunkten: Punkt liegt auf dem Kreis
    cursor = Vec2(10.2, 0)
    r = snap(cursor, [c], SnapMode.TANGENT, 10, 2.0, Restrict.NONE, base)
    assert abs(r.point.distance_to(c.center) - 10) < 1e-9
    # beide Berührpunkte rasten ein, oben wie unten
    for sign in (1, -1):
        tangent = Vec2(-2.5, sign * 9.682458365518542)
        near = tangent + Vec2(1.0, sign * 0.3)
        r = snap(near, [c], SnapMode.TANGENT, 10, 2.0, Restrict.NONE, base)
        assert r.kind == SnapMode.TANGENT
        assert r.point.distance_to(tangent) < 1e-6


def test_smoothing_keeps_sharp_tip() -> None:
    # spitzes Dreieck aus Pixeln: Spitze bei Index 100
    e1 = [(i, -30 + 0.3 * i) for i in range(100)]
    e2 = [(100 - i, 0.3 * i) for i in range(100)]
    e3 = [(0, 30 - i) for i in range(60)]
    tip_ring = np.array(e1 + e2 + e3, dtype=np.float64)
    corners = _corners(tip_ring, 3)
    assert 100 in corners.tolist()
    out = _smooth_ring(tip_ring, 13)
    assert np.linalg.norm(out[100] - tip_ring[100]) < 1e-9


def test_image_bottom_left_frame_move_and_delete(qtbot: QtBot, window: MainWindow,
                                                 tmp_path: Path) -> None:
    img = np.full((100, 200, 3), 235, np.uint8)
    path = tmp_path / "Foto.png"
    cv2.imencode(".png", img)[1].tofile(str(path))
    page = window.vectorize_page
    page.scale_spin.setValue(0.5)
    assert page.load_file(path)
    assert page.bg is not None and page.bg.offset == (0.0, 0.0)
    window.tabs.setCurrentIndex(DRAW_TAB)
    window.canvas.view = ViewTransform(window.canvas.width(), window.canvas.height(), 2.0,
                                       Vec2(50, 25))
    corners = window.canvas.image_corners()
    assert corners is not None and corners[0] == Vec2(0, 0) and corners[2] == Vec2(100, 50)
    # Rahmen links anfassen und 10 mm nach rechts ziehen
    qtbot.mousePress(window.canvas, Qt.MouseButton.LeftButton, pos=screen(window, 0, 25))
    assert window.canvas.image_selected
    qtbot.mouseMove(window.canvas, screen(window, 10, 25))
    qtbot.mouseRelease(window.canvas, Qt.MouseButton.LeftButton, pos=screen(window, 10, 25))
    assert page.bg is not None and abs(page.bg.offset[0] - 10) < 0.6
    assert window.project.background_image == page.bg
    # Entf entfernt das Bild
    window.canvas.image_selected = True
    window.delete_selected()
    assert page.bg is None and window.project.background_image is None
    assert window.canvas.background is None


def test_ribbon_image_group_only_insert(window: MainWindow) -> None:
    assert "vectorize" not in window.nc_actions
    assert "image_apply" not in window.nc_actions
    assert "image_load" in window.nc_actions


def _spin_box(qtbot: QtBot) -> QDoubleSpinBox:
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    spin_drag.install(app)
    box = QDoubleSpinBox()
    box.setRange(-1000, 1000)
    box.setValue(10)
    box.resize(120, 30)
    qtbot.addWidget(box)
    box.show()
    qtbot.waitExposed(box)
    return box


def _arrow_rect(box: QDoubleSpinBox, sub: QStyle.SubControl) -> QRect:
    opt = QStyleOptionSpinBox()
    opt.initFrom(box)
    opt.subControls = sub
    return box.style().subControlRect(QStyle.ComplexControl.CC_SpinBox, opt, sub, box)


def _send(box: QDoubleSpinBox, kind: QEvent.Type, pos: QPointF, global_y: float,
          buttons: Qt.MouseButton = Qt.MouseButton.LeftButton) -> None:
    ev = QMouseEvent(kind, pos, QPointF(box.mapToGlobal(pos).x(), global_y),
                     Qt.MouseButton.LeftButton, buttons, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(box, ev)


def test_spin_arrows_on_top_of_each_other(qtbot: QtBot) -> None:
    box = _spin_box(qtbot)
    up = _arrow_rect(box, QStyle.SubControl.SC_SpinBoxUp)
    down = _arrow_rect(box, QStyle.SubControl.SC_SpinBoxDown)
    assert up.bottom() <= down.top() and up.left() == down.left()
    image = box.grab().toImage()
    ratio = image.devicePixelRatio()
    assert all(len({image.pixelColor(round(x * ratio), round(y * ratio)).name()
                    for x in range(r.left(), r.right() + 1)
                    for y in range(r.top(), r.bottom() + 1)}) > 1 for r in (up, down))


@pytest.mark.parametrize("arrow", [QStyle.SubControl.SC_SpinBoxUp,
                                   QStyle.SubControl.SC_SpinBoxDown])
@pytest.mark.parametrize("direction", [1, -1])
def test_spin_drag_on_arrows(qtbot: QtBot, arrow: QStyle.SubControl, direction: int) -> None:
    box = _spin_box(qtbot)
    pos = QPointF(_arrow_rect(box, arrow).center())
    _send(box, QEvent.Type.MouseButtonPress, pos, 300)
    after_click = box.value()
    assert after_click == (11 if arrow == QStyle.SubControl.SC_SpinBoxUp else 9)
    y = 300 - direction * 5 * spin_drag.STEP_PX
    _send(box, QEvent.Type.MouseMove, pos, y)
    _send(box, QEvent.Type.MouseButtonRelease, pos, y, Qt.MouseButton.NoButton)
    assert box.value() == pytest.approx(after_click + 5 * direction)


@pytest.mark.parametrize("direction", [1, -1])
def test_spin_drag_continues_at_screen_edge(
        qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, direction: int) -> None:
    jumps: list[int] = []
    monkeypatch.setattr(spin_drag.QCursor, "setPos", lambda p: jumps.append(p.y()))
    box = _spin_box(qtbot)
    screen = box.screen().geometry()
    pos = QPointF(_arrow_rect(box, QStyle.SubControl.SC_SpinBoxUp).center())
    edge = screen.top() if direction > 0 else screen.bottom()
    start = edge + direction * 60
    _send(box, QEvent.Type.MouseButtonPress, pos, start)
    before = box.value()
    _send(box, QEvent.Type.MouseMove, pos, edge)
    assert box.value() == before + 10 * direction
    assert len(jumps) == 1 and abs(jumps[0] - edge) > screen.height() / 2
    _send(box, QEvent.Type.MouseMove, pos, edge)  # veraltete Meldung zählt nicht
    assert box.value() == before + 10 * direction
    _send(box, QEvent.Type.MouseMove, pos, jumps[0] - direction * 60)
    assert box.value() == before + 20 * direction
