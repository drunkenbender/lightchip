"""Weitere Befehle: Bereiche, Dehnen, Verzerren, Reihe, Verlängern, Bruch mit
Intervall, Gruppieren, Element-Typ ändern, Lochkreis, Ellipse und Text.

Viele davon zeigen zuerst ein Fenster (``ToolSpec.fields``); die Werte stehen
danach in ``ToolContext.params``. Kein Qt-Import.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from lightchip.core import area, edit, shape
from lightchip.core.construct import rectangle
from lightchip.core.coords import parse_point
from lightchip.core.document import Document, Layer
from lightchip.core.entities import (
    Entity,
    is_closed,
    length,
    point_at,
    segments_of,
    with_layer,
)
from lightchip.core.polygon import closed_polyline, signed_area
from lightchip.core.selection import pick
from lightchip.core.textitem import TextItem
from lightchip.core.units import new_id
from lightchip.core.vec import Vec2
from lightchip.ui import texts
from lightchip.ui.tools.base import (
    Edit,
    Field,
    Step,
    StepKind,
    StepTool,
    Tool,
    ToolContext,
    ToolSpec,
    Values,
)
from lightchip.ui.tools.edit_catalog import (
    EdgesThenTargetsTool,
    InstantTool,
    _current,
    _picked,
    _pt,
)


# ---------------------------------------------------------------------------
# Bereich Schnitt / Löschen / Stutzen
# ---------------------------------------------------------------------------
class AreaTool(EdgesThenTargetsTool):
    """Erst die schneidenden bzw. begrenzenden Konturen, dann die Konturen, die
    bearbeitet werden. Beides einzeln anklicken oder mit einem Rahmen wählen."""

    def box_pick(self, ids: list[str]) -> None:
        """Rahmen gezogen: alle Elemente darin."""
        if not self.picking_targets:
            self.edges.extend(i for i in ids if i not in self.edges)
            return
        targets = [e for e in self.ctx.doc.entities if e.id in ids and e.id not in self.edges]
        edges = self._edges()
        remove: list[str] = []
        add: list[Entity] = []
        for e in targets:
            try:
                change = self._apply(e, edges, Vec2(0.0, 0.0))  # type: ignore[operator]
            except ValueError:
                continue  # hier überschneidet sich nichts
            remove += change.remove
            add += change.add
        if remove:
            self._commit(Edit(remove, add))
        else:
            self.ctx.message(texts.MSG_AREA_NONE)


def _area(ctx: ToolContext, title: str, edges: str, target: str,
          run: Callable[[Entity, list[Entity]], list[Entity]]) -> Tool:
    def apply(e: Entity, bounds: list[Entity], _at: Vec2) -> Edit:
        if e.id in {b.id for b in bounds}:
            raise ValueError(texts.ERR_AREA_SAME)
        result = run(e, bounds)
        if result == [e]:
            raise ValueError(texts.MSG_AREA_NONE)
        return Edit([e.id], result)

    return AreaTool(ctx, title, edges, target, apply)


def _area_cut(ctx: ToolContext) -> Tool:
    return _area(ctx, texts.TOOL_AREA_CUT, texts.P_AREA_CUTTERS, texts.P_AREA_CUT, area.cut)


def _area_delete(ctx: ToolContext) -> Tool:
    return _area(ctx, texts.TOOL_AREA_DELETE, texts.P_AREA_BOUNDS, texts.P_AREA_DELETE,
                 area.delete_inside)


def _area_trim(ctx: ToolContext) -> Tool:
    return _area(ctx, texts.TOOL_AREA_TRIM, texts.P_AREA_BOUNDS, texts.P_AREA_TRIM,
                 area.trim_outside)


# ---------------------------------------------------------------------------
# Dehnen und Verzerren
# ---------------------------------------------------------------------------
class HandleTool(Tool):
    """Geometrie an den Griffen ihres umschließenden Rechtecks ziehen.

    Griff mit gedrückter Taste ziehen oder zwei Klicks: Griff, neue Lage.
    Der Befehl bleibt aktiv, bis die rechte Maustaste ihn beendet.
    """

    drag = True
    """Loslassen nach dem Ziehen zählt als zweiter Klick."""

    def __init__(self, ctx: ToolContext, title: str, corners_only: bool) -> None:
        super().__init__(ctx)
        self.title = title
        self.corners_only = corners_only
        self.ids = list(ctx.selection)
        self.handle: tuple[int, int] | None = None

    def _entities(self) -> list[Entity]:
        ids = set(self.ids)
        return [e for e in self.ctx.doc.entities if e.id in ids]

    def _box(self) -> tuple[Vec2, Vec2] | None:
        found = self._entities()
        return shape.bounds(found) if found else None

    def _spots(self) -> dict[tuple[int, int], Vec2]:
        box = self._box()
        if box is None:
            return {}
        (lo, hi), mid = box, (box[0] + box[1]) * 0.5
        xs, ys = {-1: lo.x, 0: mid.x, 1: hi.x}, {-1: lo.y, 0: mid.y, 1: hi.y}
        return {(i, j): Vec2(xs[i], ys[j]) for i in (-1, 0, 1) for j in (-1, 0, 1)
                if (i and j) or ((i or j) and not self.corners_only)}

    def handles(self) -> list[Vec2]:
        """Griffe zum Anzeigen."""
        return list(self._spots().values())

    def prompt(self) -> str:
        if self.handle is None:
            return texts.P_HANDLE_CORNER if self.corners_only else texts.P_HANDLE
        return texts.P_HANDLE_TO

    def expects(self) -> StepKind:
        return "pick" if self.handle is None else "point"

    @property
    def last_point(self) -> Vec2 | None:
        return None if self.handle is None else self._spots().get(self.handle)

    def _result(self, to: Vec2) -> list[Entity]:
        box = self._box()
        if self.handle is None or box is None:
            return []
        lo, hi = box
        if self.corners_only:
            order = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            spots = self._spots()
            quad = [to if k == self.handle else spots[k] for k in order]
            return shape.distort(self._entities(), quad)
        m = shape.stretch_matrix(lo, hi, self.handle, to)
        return [edit.transform(e, m) for e in self._entities()]

    def click(self, p: Vec2) -> None:
        if self.handle is None:
            spots = self._spots()
            near = min(spots, key=lambda k: spots[k].distance_to(p), default=None)
            if near is None or spots[near].distance_to(p) > self.ctx.pick_tol * 1.5:
                self.ctx.message(self.prompt())
                return
            self.handle = near
            return
        try:
            new = self._result(p)
            self._commit(Edit([e.id for e in new], new))
        except ValueError as exc:
            self.ctx.message(str(exc))
            return
        self.handle = None

    def enter_text(self, text: str) -> None:
        if self.handle is None or not text.strip():
            self.ctx.message(self.prompt())
            return
        try:
            self.click(parse_point(text, self._relative_base(), self.ctx.rel_zero))
        except ValueError as exc:
            self.ctx.message(str(exc))

    def back(self) -> bool:
        if self.handle is None:
            return False
        self.handle = None
        return True

    def cancel(self) -> None:
        self.handle = None

    def preview(self, cursor: Vec2) -> list[Entity]:
        box = self._box()
        if box is None:
            return []
        frame: list[Entity] = []
        lo, hi = box
        if hi.x - lo.x > 1e-6 and hi.y - lo.y > 1e-6:
            frame = [rectangle(lo, hi, self.ctx.layer)]
        try:
            return [*frame, *self._result(cursor)]
        except ValueError:
            return frame


# ---------------------------------------------------------------------------
# Reihe, Verlängern, Bruch mit Intervall
# ---------------------------------------------------------------------------
def _grid_array(ctx: ToolContext) -> Tool:
    p = ctx.params

    def run(src: list[Entity]) -> Edit:
        copies = shape.grid_array(src, int(p["columns"]), int(p["rows"]), p["dx"], p["dy"])
        return Edit([], copies, sources=[e.id for e in src])

    return InstantTool(ctx, texts.TOOL_GRID_ARRAY, run)


def _lengthen(ctx: ToolContext) -> Tool:
    p = ctx.params

    def build(v: Values, _layer: str) -> Edit:
        hit = _picked(v, 0)
        e = _current(ctx, hit.entity)
        return Edit([e.id], [shape.lengthen(e, p["length"], hit.at, bool(p["percent"]))])

    return StepTool(ctx, texts.TOOL_LENGTHEN, [Step("pick", texts.P_LENGTHEN)], build)


def _split_interval(ctx: ToolContext) -> Tool:
    p = ctx.params

    def build(v: Values, _layer: str) -> Edit:
        hit = _picked(v, 0)
        e = _current(ctx, hit.entity)
        count = int(p["count"]) if p["equal"] else 0
        return Edit([e.id], shape.split_interval(e, hit.at, p["distance"], count,
                                                 bool(p["whole"])))

    return StepTool(ctx, texts.TOOL_SPLIT_INTERVAL, [Step("pick", texts.P_SPLIT_INTERVAL)], build)


# ---------------------------------------------------------------------------
# Gruppieren und Element-Typ
# ---------------------------------------------------------------------------
def _group(ctx: ToolContext) -> Tool:
    def run(src: list[Entity]) -> Edit:
        if len(src) < 2:
            raise ValueError(texts.ERR_GROUP_TWO)
        return Edit([], [], after=lambda doc: _group_ids(doc, [e.id for e in src]))

    return InstantTool(ctx, texts.TOOL_GROUP, run)


def _group_ids(doc: Document, ids: list[str]) -> None:
    doc.group(ids)


def _ungroup(ctx: ToolContext) -> Tool:
    def run(src: list[Entity]) -> Edit:
        ids = [e.id for e in src]
        if all(ctx.doc.group_of(i) is None for i in ids):
            raise ValueError(texts.ERR_NO_GROUP)
        return Edit([], [], after=lambda doc: _ungroup_ids(doc, ids))

    return InstantTool(ctx, texts.TOOL_UNGROUP, run)


def _ungroup_ids(doc: Document, ids: list[str]) -> None:
    doc.ungroup(ids)


GEOMETRY, CONSTRUCTION, MATERIAL, TEXT = "geometry", "construction", "material", "text"


def element_type(doc: Document, e: Entity) -> str:
    """Element-Typ: Text, Konstruktion (Hilfslinie) oder Geometrie."""
    if doc.text_of(e.id) is not None:
        return TEXT
    return CONSTRUCTION if doc.layer(e.layer).construction else GEOMETRY


def _layer_for(ctx: ToolContext, construction: bool) -> tuple[str, Layer | None]:
    """Ebene für den neuen Typ und, falls sie noch fehlt, die anzulegende Ebene."""
    doc = ctx.doc
    if doc.layer(ctx.layer).construction == construction:
        return ctx.layer, None
    for layer in doc.layers:
        if layer.construction == construction:
            return layer.id, None
    new = Layer(new_id(), texts.LAYER_NAME_CONSTRUCTION if construction
                else texts.LAYER_NAME_GEOMETRY, construction=construction)
    return new.id, new


def _change_type(ctx: ToolContext) -> Tool:
    source, target = (str(ctx.params.get(k, GEOMETRY)) for k in ("source", "target"))

    def run(src: list[Entity]) -> Edit:
        chosen = [e for e in src if element_type(ctx.doc, e) == source]
        if not chosen:
            raise ValueError(texts.ERR_TYPE_NONE.format(kind=texts.TYPE_NAMES[source]))
        ids = [e.id for e in chosen]
        layer, missing = _layer_for(ctx, target in (CONSTRUCTION, MATERIAL))

        def after(doc: Document) -> None:
            if missing is not None:
                doc.add_layer(missing)
            if source == TEXT:
                doc.ungroup(ids)
            doc.replace(ids, [with_layer(e, layer) for e in chosen])

        if target == MATERIAL and ctx.set_stock is not None:
            lo, hi = shape.bounds(chosen)
            if hi.x - lo.x < 1.0 or hi.y - lo.y < 1.0:
                raise ValueError(texts.ERR_TYPE_STOCK)
            ctx.set_stock(lo, hi)
        return Edit([], [], after=after)

    return InstantTool(ctx, texts.TOOL_CHANGE_TYPE, run)


def stock_to_entity(ctx: ToolContext, target: str) -> bool:
    """Element-Typ „von Material“: Umriss des Rohteils als Element anlegen."""
    if ctx.stock is None:
        return False
    layer, missing = _layer_for(ctx, target == CONSTRUCTION)
    with ctx.doc.transaction(texts.TOOL_CHANGE_TYPE):
        if missing is not None:
            ctx.doc.add_layer(missing)
        ctx.doc.add(rectangle(*ctx.stock, layer))
    return True


# ---------------------------------------------------------------------------
# Lochkreis, Ellipse, Text
# ---------------------------------------------------------------------------
def _holes(p: dict[str, Any], center: Vec2, layer: str) -> list[Entity]:
    return shape.bolt_circle(center, p["pitch"], p["hole"], int(p["count"]), p["start"], layer)


def _bolt_circle(ctx: ToolContext) -> Tool:
    return StepTool(ctx, texts.TOOL_BOLT_CIRCLE, [Step("point", texts.P_CENTER)],
                    lambda v, layer: _holes(ctx.params, _pt(v, 0), layer))


def _ellipse_at(p: dict[str, Any], center: Vec2, layer: str) -> list[Entity]:
    return [shape.ellipse(center, p["axis_x"], p["axis_y"], p["angle"], layer,
                          int(p["quadrants"]))]


def _ellipse(ctx: ToolContext) -> Tool:
    return StepTool(ctx, texts.TOOL_ELLIPSE, [Step("point", texts.P_CENTER)],
                    lambda v, layer: _ellipse_at(ctx.params, _pt(v, 0), layer))


def text_path(e: Entity, at: Vec2, align: str) -> Entity:
    """Geometrie als Grundlinie: nach rechts laufend, geschlossene außen herum ab dem Klick."""
    if not is_closed(e):
        segs = segments_of(e)
        return edit.reverse(e) if segs[-1].end.x < segs[0].start.x else e
    ring: Entity = closed_polyline(e)
    if signed_area(ring) > 0:
        ring = edit.reverse(ring)
    if align == "center":  # Mitte des Textes an der Klickstelle: gegenüber öffnen
        half = length(ring) / 2.0
        t = (edit.position(ring, at) + half) % (2.0 * half)
        at = point_at(edit.piece(ring, 0.0, max(t, 1e-3)), 1.0)
    return edit.split(ring, at)[0]


def _text(ctx: ToolContext) -> Tool:
    item: TextItem = ctx.params.get("item") or TextItem("", "")
    on_path = bool(ctx.params.get("on_path"))

    def build(v: Values, layer: str) -> Edit:
        if ctx.outline is None:
            raise ValueError(texts.ERR_TEXT_EMPTY)
        state = ctx.doc.layer(layer)
        if state.locked or not state.visible:
            raise ValueError(texts.MSG_LAYER_LOCKED)
        placed = replace(item, group=new_id())
        if on_path:
            hit = _picked(v, 0)
            placed = replace(placed, path=text_path(_current(ctx, hit.entity), hit.at,
                                                    item.align))
        else:
            placed = replace(placed, position=_pt(v, 0))
        shapes = ctx.outline(placed, layer)
        if not shapes:
            raise ValueError(texts.ERR_TEXT_EMPTY)

        def after(doc: Document) -> None:
            doc.group([e.id for e in shapes], placed.group)
            doc.set_text(placed)

        return Edit([], list(shapes), after=after)

    step = Step("pick", texts.P_TEXT_PATH) if on_path else Step("point", texts.P_TEXT_POINT)
    return StepTool(ctx, texts.TOOL_TEXT, [step], build)


class TextEditTool(Tool):
    """Text anklicken, das Fenster mit seinen Angaben öffnet sich."""

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self.title = texts.TOOL_TEXT_EDIT

    def prompt(self) -> str:
        return texts.P_TEXT_EDIT

    def expects(self) -> StepKind:
        return "pick"

    def click(self, p: Vec2) -> None:
        found = [e for e in self.ctx.doc.selectable_entities()
                 if self.ctx.doc.text_of(e.id) is not None]
        hit = pick(found, p, self.ctx.pick_tol)
        item = self.ctx.doc.text_of(hit.id) if hit is not None else None
        if item is None:
            self.ctx.message(texts.ERR_NO_TEXT)
        elif self.ctx.edit_text is not None:
            self.ctx.edit_text(item)

    def enter_text(self, text: str) -> None:
        if text.strip():
            self.ctx.message(texts.ERR_NEED_PICK)


_M, _T, _K = texts.GROUP_MODIFY, texts.GROUP_TRIM, texts.GROUP_CONTOUR
_X, _S = texts.GROUP_EXTRA, texts.GROUP_SHAPES
_ORIGIN = Vec2(0.0, 0.0)

MORE_SHAPES: tuple[ToolSpec, ...] = (
    ToolSpec("bolt_circle", _S, texts.TOOL_BOLT_CIRCLE, _bolt_circle, fields=(
        Field("pitch", texts.F_PITCH, 80.0, low=0.01),
        Field("hole", texts.F_HOLE, 6.0, low=0.01),
        Field("count", texts.F_COUNT, 6, "int", 1, 1000),
        Field("start", texts.F_START_ANGLE, 0.0, "angle", -360, 360, texts.F_START_ANGLE_TIP),
    ), preview=lambda p: _holes(p, _ORIGIN, "")),
    ToolSpec("ellipse", _S, texts.TOOL_ELLIPSE, _ellipse, fields=(
        Field("axis_x", texts.F_AXIS_X, 80.0, low=0.01),
        Field("axis_y", texts.F_AXIS_Y, 40.0, low=0.01),
        Field("angle", texts.F_ROTATION, 0.0, "angle", -360, 360),
        Field("quadrants", texts.F_QUADRANTS, 4, "int", 1, 4, texts.F_QUADRANTS_TIP),
    ), preview=lambda p: _ellipse_at(p, _ORIGIN, "")),
    ToolSpec("text", texts.GROUP_TEXT, texts.TOOL_TEXT, _text),
    ToolSpec("text_edit", texts.GROUP_TEXT, texts.TOOL_TEXT_EDIT, TextEditTool),
)
"""Neue Zeichenbefehle."""

MORE_TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec("grid_array", _M, texts.TOOL_GRID_ARRAY, _grid_array, needs_selection=True,
             instant=True, fields=(
        Field("columns", texts.F_COLUMNS, 3, "int", 1, 500),
        Field("rows", texts.F_ROWS, 2, "int", 1, 500),
        Field("dx", texts.F_DX, 50.0, tip=texts.F_DX_TIP),
        Field("dy", texts.F_DY, 50.0, tip=texts.F_DX_TIP),
    )),
    ToolSpec("stretch", _M, texts.TOOL_STRETCH,
             lambda c: HandleTool(c, texts.TOOL_STRETCH, False), needs_selection=True),
    ToolSpec("distort", _M, texts.TOOL_DISTORT,
             lambda c: HandleTool(c, texts.TOOL_DISTORT, True), needs_selection=True),
    ToolSpec("split_interval", _T, texts.TOOL_SPLIT_INTERVAL, _split_interval, fields=(
        Field("distance", texts.F_INTERVAL, 20.0, low=0.01, active="!equal"),
        Field("whole", texts.F_WHOLE, True, "bool", active="!equal"),
        Field("equal", texts.F_EQUAL, False, "bool"),
        Field("count", texts.F_PARTS, 4, "int", 2, 5000, active="equal"),
    )),
    ToolSpec("lengthen", _T, texts.TOOL_LENGTHEN, _lengthen, fields=(
        Field("length", texts.F_LENGTH, 10.0, "number", tip=texts.F_LENGTH_TIP),
        Field("percent", texts.F_PERCENT, False, "bool"),
    )),
    ToolSpec("area_cut", _K, texts.TOOL_AREA_CUT, _area_cut),
    ToolSpec("area_delete", _K, texts.TOOL_AREA_DELETE, _area_delete),
    ToolSpec("area_trim", _K, texts.TOOL_AREA_TRIM, _area_trim),
    ToolSpec("change_type", _X, texts.TOOL_CHANGE_TYPE, _change_type, needs_selection=True,
             instant=True),
    ToolSpec("group", _X, texts.TOOL_GROUP, _group, needs_selection=True, instant=True),
    ToolSpec("ungroup", _X, texts.TOOL_UNGROUP, _ungroup, needs_selection=True, instant=True),
)
"""Neue Bearbeitungsbefehle."""
