"""Befehle, Ansichten und Einstellungen aus 0.9.27 in der Oberfläche."""

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from pytestqt.qtbot import QtBot

from lightchip.core.construct import rectangle
from lightchip.core.entities import Circle, Line, bbox
from lightchip.core.textitem import TextItem
from lightchip.core.vec import Vec2
from lightchip.io.project_file import Project
from lightchip.ui import texts
from lightchip.ui.canvas import DisplayOptions
from lightchip.ui.main_window import DRAW_TAB, MainWindow
from lightchip.ui.tools.catalog import tool_by_key
from lightchip.ui.view_transform import ViewTransform


def make(qtbot: QtBot, tmp_path: Path) -> MainWindow:
    settings = QSettings(str(tmp_path / "einstellungen.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.ask_before_close = False
    w.tabs.setCurrentIndex(DRAW_TAB)
    w.canvas.view = ViewTransform(w.canvas.width(), w.canvas.height(), 2.0, Vec2(0, 0))
    return w


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    yield make(qtbot, tmp_path)


def at(w: MainWindow, x: float, y: float) -> QPoint:
    sx, sy = w.canvas.view.to_screen(Vec2(x, y))
    return QPoint(round(sx), round(sy))


def click(qtbot: QtBot, w: MainWindow, x: float, y: float,
          button: Qt.MouseButton = Qt.MouseButton.LeftButton) -> None:
    qtbot.mouseMove(w.canvas, at(w, x, y))
    qtbot.mouseClick(w.canvas, button, pos=at(w, x, y))


def drag(qtbot: QtBot, w: MainWindow, a: QPoint, b: QPoint,
         mod: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier) -> None:
    left = Qt.MouseButton.LeftButton
    qtbot.mousePress(w.canvas, left, mod, a)
    qtbot.mouseMove(w.canvas, (a + b) / 2)
    qtbot.mouseMove(w.canvas, b)
    qtbot.mouseRelease(w.canvas, left, mod, b)


def params(w: MainWindow, **values: object) -> None:
    w.draw_page.ask_params = lambda _spec: values  # type: ignore[method-assign]


def test_bolt_circle_and_ellipse_place_shapes(qtbot: QtBot, window: MainWindow) -> None:
    spec_defaults = {}
    for key in ("bolt_circle", "ellipse"):
        spec_defaults[key] = {f.key: f.default for f in tool_by_key(key).fields}
    params(window, **spec_defaults["bolt_circle"])
    window.draw_page.start_tool("bolt_circle")
    click(qtbot, window, 0, 0)
    holes = window.project.document.entities
    assert len(holes) > 2 and all(isinstance(e, Circle) for e in holes)
    params(window, **spec_defaults["ellipse"])
    window.draw_page.start_tool("ellipse")
    click(qtbot, window, 0, 0)
    assert len(window.project.document.entities) > len(holes)


def test_group_is_selected_as_a_whole(qtbot: QtBot, window: MainWindow) -> None:
    doc = window.project.document
    doc.add(Circle("a", "L1", Vec2(0, 0), 10))
    doc.add(Circle("b", "L1", Vec2(50, 0), 10))
    window.canvas.set_selection({"a", "b"})
    window.draw_page.start_tool("group")
    window.draw_page.select_mode()
    window.canvas.set_selection(set())
    click(qtbot, window, 10, 0)
    assert set(window.canvas.selected) == {"a", "b"}
    window.draw_page.start_tool("ungroup")
    window.draw_page.select_mode()
    window.canvas.set_selection(set())
    click(qtbot, window, 10, 0)
    assert set(window.canvas.selected) == {"a"}


def test_text_create_edit_and_save(qtbot: QtBot, window: MainWindow, tmp_path: Path) -> None:
    doc = window.project.document
    params(window, item=TextItem("", "AB", height=10.0), on_path=False)
    window.draw_page.start_tool("text")
    click(qtbot, window, 5, 5)
    assert doc.entities and len(doc.state.texts) == 1
    item = doc.state.texts[0]
    window.draw_page.change_text(item, replace(item, height=20.0))
    boxes = [bbox(e) for e in doc.entities]
    height = max(hi.y for _, hi in boxes) - min(lo.y for lo, _ in boxes)
    assert height == pytest.approx(20.0, abs=1.5)
    path = tmp_path / "text.lightchip"
    assert window.save_to(path)
    assert window.load(path)
    assert window.project.document.state.texts[0].height == 20.0


def test_zoom_window_previous_and_ctrl_pan(qtbot: QtBot, window: MainWindow) -> None:
    canvas = window.canvas
    before = (canvas.view.scale, canvas.view.center)
    window.zoom_window()
    drag(qtbot, window, at(window, -20, 20), at(window, 20, -20))
    assert canvas.view.scale > before[0]
    assert not canvas.selected and not canvas.zoom_window_armed
    window.zoom_previous()
    assert canvas.view.scale == pytest.approx(before[0])
    drag(qtbot, window, at(window, 0, 0), at(window, 20, 0),
         Qt.KeyboardModifier.ControlModifier)
    assert canvas.view.center.x == pytest.approx(before[1].x - 20, abs=1.0)


def test_line_starts_as_tangent(qtbot: QtBot, window: MainWindow) -> None:
    doc = window.project.document
    doc.add(Circle("k", "L1", Vec2(0, 0), 20))
    snaps = window.draw_page.snap_bar.actions_by_name
    snaps["auto"].setChecked(False)
    snaps["tangent"].setChecked(True)
    window.draw_page.start_tool("line_2p")
    click(qtbot, window, 1, 20)
    snaps["tangent"].setChecked(False)
    click(qtbot, window, 60, 20)
    line = next(e for e in doc.entities if isinstance(e, Line))
    # Berührpunkt: Radius steht senkrecht auf der Linie
    touch = line.p1 if line.p1.length() < line.p2.length() else line.p2
    other = line.p2 if touch is line.p1 else line.p1
    d = other - touch
    assert touch.length() == pytest.approx(20)
    assert d.x * touch.x + d.y * touch.y == pytest.approx(0, abs=1e-6)


def test_context_menu_without_and_with_selection(qtbot: QtBot, window: MainWindow) -> None:
    opened: list[object] = []
    window.canvas.context_requested.disconnect()
    window.canvas.context_requested.connect(opened.append)
    window.project.document.add(Circle("k", "L1", Vec2(0, 0), 10))
    names = [a.text() for a in window.build_context_menu().actions()]
    assert texts.TOOL_MOVE not in names
    click(qtbot, window, 10, 0, Qt.MouseButton.RightButton)
    assert opened and set(window.canvas.selected) == {"k"}
    names = [a.text() for a in window.build_context_menu().actions()]
    assert texts.TOOL_MOVE in names and window.delete_action.text() in names


def test_display_options_and_settings_are_remembered(qtbot: QtBot, tmp_path: Path) -> None:
    window = make(qtbot, tmp_path)
    window.option_actions["break_points"].trigger()
    window.set_grid((5.0, 2.5))
    config = window.config()
    config.wheel_inverted = True
    config.recent = 3
    window.set_config(config)
    window._settings.sync()
    again = make(qtbot, tmp_path)
    assert again.canvas.options.break_points != DisplayOptions().break_points
    assert again.canvas.grid_spacing == (5.0, 2.5)
    assert again.canvas.wheel_inverted and again.config() == config


def test_all_display_options_paint(qtbot: QtBot, window: MainWindow) -> None:
    window.project.document.add(rectangle(Vec2(0, 0), Vec2(50, 30), "L1"))
    for key in window.option_actions:
        window.set_option(key, True)
    assert not window.canvas.grab().isNull()
    window.shading_action.trigger()
    assert window.draw_page.is_3d() and window.draw_page.wire_view.shaded
    assert not window.draw_page.wire_view.grab().isNull()
    window.zoom_all()
    window.zoom_window()
    assert not window.canvas.zoom_window_armed


def test_drawing_template_opens_as_new_project(qtbot: QtBot, window: MainWindow) -> None:
    window.project.document.add(Circle("k", "L1", Vec2(0, 0), 10))
    path = window.drawing_templates_dir() / "platte"
    assert window.store_drawing_template(path)
    window._set_project(Project(), None)
    assert not window.project.document.entities
    assert window.load_drawing_template(path.with_suffix(".lightchip"))
    assert len(window.project.document.entities) == 1
    assert window.path is None


def test_stock_from_rectangle(qtbot: QtBot, window: MainWindow) -> None:
    window.stock_from(Vec2(0, 0), Vec2(120, 80))
    assert window.project.stock.size[:2] == (120, 80)
    lo, hi = window.draw_page.stock()
    assert (lo, hi) == (Vec2(0, 0), Vec2(120, 80))


def test_layer_menu_moves_selection(qtbot: QtBot, window: MainWindow) -> None:
    doc = window.project.document
    doc.add(Circle("k", "L1", Vec2(0, 0), 10))
    window.layers_panel.add_layer()
    target = next(x for x in doc.layers if x.id != "L1")
    window.canvas.set_selection({"k"})
    window.layers_panel.move_requested.emit(target.id)
    assert doc.find("k").layer == target.id
    window.canvas.set_selection(set())
    window.layers_panel.select_requested.emit(target.id)
    assert set(window.canvas.selected) == {"k"}
    window.layers_panel.show_only("L1")
    assert not doc.layer(target.id).visible
    assert window.layers_panel.build_menu(0).actions()


def test_insert_keeps_text(qtbot: QtBot, window: MainWindow, tmp_path: Path) -> None:
    params(window, item=TextItem("", "A"), on_path=False)
    window.draw_page.start_tool("text")
    click(qtbot, window, 0, 0)
    path = tmp_path / "teil.lightchip"
    assert window.save_to(path)
    window._set_project(Project(), None)
    window.insert_project_file(path)
    doc = window.project.document
    assert len(doc.state.texts) == 1
    assert doc.group_members(doc.state.texts[0].group)


def test_virtual_intersection(qtbot: QtBot, window: MainWindow) -> None:
    doc = window.project.document
    doc.add(Line("a", "L1", Vec2(-40, 0), Vec2(-10, 0)))
    doc.add(Line("b", "L1", Vec2(0, 10), Vec2(0, 40)))
    window.draw_page.start_tool("circle_cr")
    window.canvas.isect_armed = True
    click(qtbot, window, -20, 0)
    click(qtbot, window, 0, 20)
    tool = window.canvas.tool
    assert tool is not None and tool.last_point is not None
    assert tool.last_point.length() == pytest.approx(0, abs=1e-6)
