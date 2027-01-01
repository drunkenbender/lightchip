"""Bearbeitungsbefehle (M4): Ändern, Trimmen, Kontur.

Wie die Zeichenbefehle: jede Variante beschreibt ihre Eingaben und ruft eine
Funktion aus ``lightchip.core.edit``, ``core.offset`` oder ``core.boolean``.
Das Ergebnis ist eine :class:`Edit` (entfernen + hinzufügen) und damit genau
ein Undo-Schritt.

* **Ändern** (Verschieben, Kopieren, Drehen, Spiegeln, Skalieren, Reihe,
  Verbinden, Richtung umkehren) arbeitet mit der Auswahl: erst Elemente
  wählen, dann den Befehl.
* **Trimmen** und **Kontur** arbeiten mit angeklickten Elementen.

Kein Qt-Import.
"""

from __future__ import annotations

from dataclasses import replace

from lightchip.core import boolean, corners, edit
from lightchip.core.contours import build_contours, contour_of
from lightchip.core.coords import parse_point
from lightchip.core.edit import Affine2
from lightchip.core.entities import Arc, Circle, Entity, Line, Polyline, is_closed
from lightchip.core.offset import offset
from lightchip.core.polygon import closed_polyline, contains, signed_area
from lightchip.core.selection import pick
from lightchip.core.units import EPS, new_id
from lightchip.core.vec import Vec2
from lightchip.ui import texts
from lightchip.ui.tools.base import (
    Edit,
    Picked,
    Step,
    StepKind,
    StepTool,
    Tool,
    ToolContext,
    ToolSpec,
    Values,
)


def _pt(v: Values, i: int) -> Vec2:
    value = v[i]
    assert isinstance(value, Vec2)
    return value


def _num(v: Values, i: int) -> float:
    value = v[i]
    assert isinstance(value, float)
    return value


def _picked(v: Values, i: int) -> Picked:
    value = v[i]
    assert isinstance(value, Picked)
    return value


def _selected(ctx: ToolContext) -> list[Entity]:
    """Die beim Start ausgewählten Elemente (in Zeichenreihenfolge, nur noch vorhandene)."""
    chosen = set(ctx.selection)
    return [e for e in ctx.doc.entities if e.id in chosen]


def _current(ctx: ToolContext, e: Entity) -> Entity:
    """Aktueller Stand eines angeklickten Elements (es kann sich inzwischen geändert haben)."""
    return ctx.doc.find(e.id)


# ---------------------------------------------------------------------------
# Ändern (mit Auswahl)
# ---------------------------------------------------------------------------
def _transform_tool(
    ctx: ToolContext,
    title: str,
    steps: list[Step],
    matrix: object,
    copy: bool = False,
) -> Tool:
    make_matrix = matrix  # Callable[[Values], Affine2]

    def build(v: Values, _layer: str) -> Edit:
        m = make_matrix(v)  # type: ignore[operator]
        src = _selected(ctx)
        if copy:
            return Edit([], [replace(edit.transform(e, m), id=new_id()) for e in src],
                        sources=[e.id for e in src])
        return Edit([e.id for e in src], [edit.transform(e, m) for e in src])

    keep = (lambda v, _c: v[:1]) if copy else None
    return StepTool(ctx, title, steps, build, keep=keep, finish_after=not copy)


def _move(ctx: ToolContext) -> Tool:
    return _transform_tool(
        ctx,
        texts.TOOL_MOVE,
        [Step("point", texts.P_BASE_POINT), Step("point", texts.P_TARGET_POINT)],
        lambda v: Affine2.translate(*(_pt(v, 1) - _pt(v, 0)).as_list()),
    )


def _copy(ctx: ToolContext) -> Tool:
    return _transform_tool(
        ctx,
        texts.TOOL_COPY,
        [Step("point", texts.P_BASE_POINT), Step("point", texts.P_TARGET_POINT)],
        lambda v: Affine2.translate(*(_pt(v, 1) - _pt(v, 0)).as_list()),
        copy=True,
    )


def clockwise_deg(c: Vec2, p: Vec2) -> float:
    """Winkel von c nach p, 0° = rechts, im Uhrzeigersinn steigend.

    Kein Einrasten in 45°-Schritten mehr, frei drehen.
    """
    return (-(p - c).angle_deg()) % 360.0


class RotateTool(StepTool):
    """Drehen mit Hilfslinien: waagerechte Bezugslinie, Linie zum Zeiger, Winkelbogen
    und Winkelanzeige; frei drehbar ohne Einrasten.

    Der Winkel steigt im Uhrzeigersinn, auch bei der Eingabe.
    """

    def _angle(self, cursor: Vec2) -> float | None:
        if len(self.values) != 1:
            return None
        c = _pt(self.values, 0)
        if c.distance_to(cursor) < EPS:
            return None
        return clockwise_deg(c, cursor)

    def preview(self, cursor: Vec2) -> list[Entity]:
        shapes = super().preview(cursor)
        ang = self._angle(cursor)
        if ang is None:
            return shapes
        c = _pt(self.values, 0)
        r = c.distance_to(cursor)
        layer = self.ctx.layer
        guides: list[Entity] = [
            Line("hilfe_0", layer, c, Vec2(c.x + r, c.y)),
            Line("hilfe_w", layer, c, Vec2.from_polar(r, -ang, c)),
        ]
        if 0.5 < ang < 359.5:
            guides.append(Arc("hilfe_b", layer, c, r * 0.35, 360.0 - ang, 360.0))
        return shapes + guides

    def preview_label(self, cursor: Vec2) -> tuple[Vec2, str] | None:
        ang = self._angle(cursor)
        if ang is None:
            return None
        text = f"{ang:.1f}°".replace(".", ",").replace(",0°", "°")
        return cursor, text


def _rotate(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        m = Affine2.rotate(-_num(v, 1), _pt(v, 0))
        src = _selected(ctx)
        return Edit([e.id for e in src], [edit.transform(e, m) for e in src])

    return RotateTool(
        ctx,
        texts.TOOL_ROTATE,
        [
            Step("point", texts.P_ROTATE_CENTER),
            Step("number", texts.P_ROTATE_ANGLE,
                 from_point=lambda v, p: clockwise_deg(_pt(v, 0), p)),
        ],
        build,
        finish_after=True,
    )


def _mirror(ctx: ToolContext, copy: bool) -> Tool:
    return _transform_tool(
        ctx,
        texts.TOOL_MIRROR_COPY if copy else texts.TOOL_MIRROR,
        [Step("point", texts.P_MIRROR_1), Step("point", texts.P_MIRROR_2)],
        lambda v: Affine2.mirror(_pt(v, 0), _pt(v, 1)),
        copy=copy,
    )


def _scale(ctx: ToolContext) -> Tool:
    # keine Gummilinie zum Zeiger; Schloss offen → X und Y getrennt
    if ctx.scale_locked:
        return _transform_tool(
            ctx,
            texts.TOOL_SCALE,
            [Step("point", texts.P_SCALE_BASE),
             Step("number", texts.P_SCALE_FACTOR, rubber=False)],
            lambda v: Affine2.scale(_num(v, 1), _pt(v, 0)),
        )
    return _transform_tool(
        ctx,
        texts.TOOL_SCALE,
        [Step("point", texts.P_SCALE_BASE),
         Step("number", texts.P_SCALE_FACTOR_X, rubber=False),
         Step("number", texts.P_SCALE_FACTOR_Y, rubber=False)],
        lambda v: Affine2.scale_xy(_num(v, 1), _num(v, 2), _pt(v, 0)),
    )


def _array(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        d = _pt(v, 2) - _pt(v, 1)
        src = _selected(ctx)
        return Edit([], edit.array(src, int(_num(v, 0)), d.x, d.y), sources=[e.id for e in src])

    return StepTool(
        ctx,
        texts.TOOL_ARRAY,
        [
            Step("number", texts.P_ARRAY_COUNT, integer=True),
            Step("point", texts.P_BASE_POINT),
            Step("point", texts.P_ARRAY_NEXT),
        ],
        build,
        finish_after=True,
    )


class InstantTool(Tool):
    """Befehl ohne Eingaben: wird beim Start sofort ausgeführt."""

    def __init__(self, ctx: ToolContext, title: str, run: object) -> None:
        super().__init__(ctx)
        self.title = title
        self._run = run  # Callable[[list[Entity]], Edit]

    def execute(self) -> bool:
        """Ausführen. False = Fehler (Meldung wurde gezeigt)."""
        try:
            self._commit(self._run(_selected(self.ctx)))  # type: ignore[operator]
        except ValueError as exc:
            self.ctx.message(str(exc))
            return False
        return True


def _join(ctx: ToolContext) -> Tool:
    def run(src: list[Entity]) -> Edit:
        joined = edit.join(src)
        return Edit([e.id for e in src], [joined])

    return InstantTool(ctx, texts.TOOL_JOIN, run)


def _delete(ctx: ToolContext) -> Tool:
    """Löschen: Befehl, Konturen anklicken, rechte Maustaste."""
    def run(src: list[Entity]) -> Edit:
        return Edit([e.id for e in src], [])

    return InstantTool(ctx, texts.TOOL_DELETE, run)


def _fmt_mm(v: float) -> str:
    return f"{v:.3f}".replace(".", ",")


class MeasureTool(Tool):
    """Abstand zwischen zwei Punkten messen; ändert nichts.

    Fänge wirken wie beim Zeichnen. Das Ergebnis bleibt stehen, bis der nächste
    Punkt angeklickt wird.
    """

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self.title = texts.TOOL_MEASURE
        self.points: list[Vec2] = []

    def prompt(self) -> str:
        return texts.P_MEASURE_2 if len(self.points) == 1 else texts.P_MEASURE_1

    def expects(self) -> StepKind:
        return "point"

    @property
    def last_point(self) -> Vec2 | None:
        return self.points[-1] if self.points else None

    @staticmethod
    def result(a: Vec2, b: Vec2) -> str:
        d = b - a
        ang = d.angle_deg() % 360.0 if d.length() > EPS else 0.0
        return texts.MSG_MEASURE.format(d=_fmt_mm(d.length()), dx=_fmt_mm(d.x),
                                        dy=_fmt_mm(d.y), a=f"{ang:.2f}".replace(".", ","))

    def click(self, p: Vec2) -> None:
        if len(self.points) != 1:
            self.points = [p]
            return
        self.points.append(p)
        self.ctx.message(self.result(*self.points))

    def enter_text(self, text: str) -> None:
        if not text.strip():
            return
        try:
            self.click(parse_point(text, self._relative_base(), self.ctx.rel_zero))
        except ValueError as exc:
            self.ctx.message(str(exc))

    def back(self) -> bool:
        if not self.points:
            return False
        self.points = []
        return True

    def cancel(self) -> None:
        self.points = []

    def _ends(self, cursor: Vec2) -> tuple[Vec2, Vec2] | None:
        if len(self.points) == 2:
            return self.points[0], self.points[1]
        if len(self.points) == 1 and self.points[0].distance_to(cursor) > EPS:
            return self.points[0], cursor
        return None

    def preview(self, cursor: Vec2) -> list[Entity]:
        ends = self._ends(cursor)
        return [] if ends is None else [Line("vorschau", self.ctx.layer, *ends)]

    def preview_label(self, cursor: Vec2) -> tuple[Vec2, str] | None:
        ends = self._ends(cursor)
        if ends is None:
            return None
        a, b = ends
        return cursor, f"{_fmt_mm(a.distance_to(b))} mm"


def _reverse(ctx: ToolContext) -> Tool:
    def run(src: list[Entity]) -> Edit:
        ctx.message(texts.MSG_REVERSED.format(count=len(src)))
        return Edit([e.id for e in src], [edit.reverse(e) for e in src])

    return InstantTool(ctx, texts.TOOL_REVERSE, run)


# ---------------------------------------------------------------------------
# Trimmen (mit Anklicken)
# ---------------------------------------------------------------------------
class EdgesThenTargetsTool(Tool):
    """Trimmen/Verlängern:

    1. Beliebig viele Schneidkanten bzw. Grenzen anklicken (nochmal = abwählen),
       rechte Maustaste oder Enter schließt die Auswahl ab.
    2. Stücke bzw. Elemente anklicken, jedes wird sofort bearbeitet.
       Rechte Maustaste beginnt wieder bei 1, erst ohne Auswahl endet der Befehl.
    """

    def __init__(self, ctx: ToolContext, title: str, edge_prompt: str, target_prompt: str,
                 apply: object) -> None:
        super().__init__(ctx)
        self.title = title
        self.edge_prompt = edge_prompt
        self.target_prompt = target_prompt
        self._apply = apply  # Callable[[Entity, list[Entity], Vec2], Edit]
        self.edges: list[str] = []
        self.picking_targets = False

    def prompt(self) -> str:
        if self.picking_targets:
            return self.target_prompt
        return f"{self.edge_prompt} ({len(self.edges)})" if self.edges else self.edge_prompt

    def expects(self) -> StepKind:
        return "pick"

    def _edges(self) -> list[Entity]:
        found = []
        for i in self.edges:
            try:
                found.append(self.ctx.doc.find(i))
            except KeyError:
                continue
        return found

    def click(self, p: Vec2) -> None:
        hit = pick(self.ctx.doc.selectable_entities(), p, self.ctx.pick_tol)
        if hit is None:
            self.ctx.message(texts.ERR_NOTHING_PICKED)
            return
        if not self.picking_targets:
            if hit.id in self.edges:
                self.edges.remove(hit.id)
            else:
                self.edges.append(hit.id)
            return
        try:
            change = self._apply(hit, self._edges(), p)  # type: ignore[operator]
            self._commit(change)
        except ValueError as exc:
            self.ctx.message(str(exc))
            return
        # Kanten, die selbst geändert wurden, behalten ihre ID oder fallen weg
        self.edges = [e.id for e in self._edges()]

    def enter_text(self, text: str) -> None:
        if text.strip():
            self.ctx.message(texts.ERR_NEED_PICK)
        else:
            self.back()

    def finish(self) -> None:
        self.back()

    def back(self) -> bool:
        if not self.picking_targets:
            if not self.edges:
                return False  # nichts gewählt: Befehl endet
            self.picking_targets = True
            return True
        self.picking_targets = False
        self.edges = []
        return True

    def cancel(self) -> None:
        self.edges = []
        self.picking_targets = False

    def preview(self, cursor: Vec2) -> list[Entity]:
        return [replace(e, id=f"vorschau_kante_{k}") for k, e in enumerate(self._edges())]


def _trim(ctx: ToolContext) -> Tool:
    def apply(target: Entity, edges: list[Entity], at: Vec2) -> Edit:
        return Edit([target.id], edit.trim_multi(target, edges, at))

    return EdgesThenTargetsTool(ctx, texts.TOOL_TRIM, texts.P_PICK_CUTTERS,
                                texts.P_PICK_TRIM, apply)


def _trim_both(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        a, b = _picked(v, 0), _picked(v, 1)
        ea, eb = _current(ctx, a.entity), _current(ctx, b.entity)
        if ea.id == eb.id:
            raise ValueError("Bitte zwei verschiedene Elemente anklicken.")
        na, nb = edit.trim_both(ea, eb, a.at, b.at)
        return Edit([ea.id, eb.id], [na, nb])

    return StepTool(
        ctx,
        texts.TOOL_TRIM_BOTH,
        [Step("pick", texts.P_PICK_FIRST), Step("pick", texts.P_PICK_SECOND)],
        build,
    )


def _extend(ctx: ToolContext) -> Tool:
    def apply(target: Entity, edges: list[Entity], at: Vec2) -> Edit:
        if not isinstance(target, Line | Arc):
            raise ValueError(texts.ERR_EXTEND_KIND)
        return Edit([target.id], [edit.extend_multi(target, edges, at)])

    return EdgesThenTargetsTool(ctx, texts.TOOL_EXTEND, texts.P_PICK_BOUNDARIES,
                                texts.P_PICK_EXTEND, apply)


def _split(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        picked = _picked(v, 0)
        current = _current(ctx, picked.entity)
        return Edit([current.id], edit.split(current, picked.at))

    return StepTool(ctx, texts.TOOL_SPLIT, [Step("pick", texts.P_PICK_SPLIT)], build)


def _line_or_arc(e: Entity) -> bool:
    return isinstance(e, Line | Arc)


def _fillet(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        a = _current(ctx, _picked(v, 1).entity)
        b = _current(ctx, _picked(v, 2).entity)
        if a.id == b.id:
            raise ValueError("Bitte zwei verschiedene Elemente anklicken.")
        na, arc, nb = edit.fillet(a, b, _num(v, 0))
        return Edit([a.id, b.id], [na, arc, nb])

    return StepTool(
        ctx,
        texts.TOOL_FILLET,
        [
            Step("number", texts.P_FILLET_RADIUS),
            Step("pick", texts.P_PICK_FIRST, accept=_line_or_arc),
            Step("pick", texts.P_PICK_SECOND, accept=_line_or_arc),
        ],
        build,
        keep=lambda v, _c: v[:1],  # gleicher Radius für die nächste Ecke
    )


class CornerPickTool(Tool):
    """Abrunden/Fase „einzeln“: Ecken nacheinander anklicken.

    Klick auf einen Konturzug bearbeitet die nächste Ecke des angeklickten
    Stücks. Bei einzelnen Linien/Bögen werden wie bisher zwei Elemente
    angeklickt. Der Befehl bleibt aktiv, bis die rechte Maustaste ihn beendet.
    """

    def __init__(self, ctx: ToolContext, kind: str, radius: float = 5.0, d1: float = 4.0,
                 d2: float = 4.0, relief: bool = False) -> None:
        super().__init__(ctx)
        self.kind = kind
        self.title = texts.TOOL_FILLET if kind == "fillet" else texts.TOOL_CHAMFER
        self.radius, self.d1, self.d2, self.relief = radius, d1, d2, relief
        self.first: Picked | None = None

    def prompt(self) -> str:
        return texts.P_CORNER_SECOND if self.first is not None else texts.P_CORNER_PICK

    def expects(self) -> StepKind:
        return "pick"

    def _corner(self, poly: Polyline, i: int) -> Polyline:
        if self.kind == "fillet":
            return corners.fillet_corner(poly, i, self.radius, self.relief)
        return corners.chamfer_corner(poly, i, self.d1, self.d2)

    def click(self, p: Vec2) -> None:
        candidates = [e for e in self.ctx.doc.selectable_entities()
                      if isinstance(e, Polyline | Line | Arc)]
        hit = pick(candidates, p, self.ctx.pick_tol)
        if hit is None:
            self.ctx.message(texts.ERR_NOTHING_PICKED)
            return
        try:
            if isinstance(hit, Polyline) and self.first is None:
                new = self._corner(hit, corners.nearest_corner(hit, p))
                self._commit(Edit([hit.id], [new]))
                return
            if not isinstance(hit, Line | Arc):
                raise ValueError(texts.P_CORNER_SECOND)
            if self.first is None:
                self.first = Picked(hit, p)
                return
            a = _current(self.ctx, self.first.entity)
            self.first = None
            if a.id == hit.id:
                raise ValueError("Bitte zwei verschiedene Elemente anklicken.")
            parts: tuple[Entity, Entity, Entity]
            if self.kind == "fillet":
                parts = edit.fillet(a, hit, self.radius)
            else:
                parts = edit.chamfer(a, hit, self.d1, self.d2)
            self._commit(Edit([a.id, hit.id], list(parts)))
        except ValueError as exc:
            self.ctx.message(str(exc))

    def enter_text(self, text: str) -> None:
        if text.strip():
            self.ctx.message(texts.ERR_NEED_PICK)

    def back(self) -> bool:
        if self.first is not None:
            self.first = None
            return True
        return False

    def cancel(self) -> None:
        self.first = None


def corners_on_all(ctx: ToolContext, kind: str, ids: list[str], radius: float = 5.0,
                   d1: float = 4.0, d2: float = 4.0, relief: bool = False) -> int:
    """Abrunden/Fase „alle“: alle passenden Ecken der gewählten Konturzüge (ein Undo-Schritt)."""
    title = texts.TOOL_FILLET if kind == "fillet" else texts.TOOL_CHAMFER
    old: list[str] = []
    new: list[Entity] = []
    total = 0
    for e in ctx.doc.entities:
        if e.id not in ids or not isinstance(e, Polyline):
            continue
        if kind == "fillet":
            poly, n = corners.fillet_all(e, radius, relief)
        else:
            poly, n = corners.chamfer_all(e, d1, d2)
        if n:
            old.append(e.id)
            new.append(poly)
            total += n
    if total:
        with ctx.doc.transaction(title):
            ctx.doc.replace(old, new)
        ctx.message(texts.MSG_CORNERS_DONE.format(what=title, count=total))
    else:
        ctx.message(texts.MSG_CORNERS_NONE.format(what=title))
    return total


def _explode(ctx: ToolContext) -> Tool:
    """Konturzug aufbrechen: Konturen wählen, rechte Maustaste zerlegt sie."""
    def run(src: list[Entity]) -> Edit:
        polys = [e for e in src if isinstance(e, Polyline)]
        parts = [p for e in polys for p in corners.explode(e)]
        ctx.message(texts.MSG_EXPLODED.format(count=len(polys), parts=len(parts)))
        return Edit([e.id for e in polys], parts)

    return InstantTool(ctx, texts.TOOL_EXPLODE, run)


def _chamfer(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        a = _current(ctx, _picked(v, 2).entity)
        b = _current(ctx, _picked(v, 3).entity)
        if a.id == b.id:
            raise ValueError("Bitte zwei verschiedene Elemente anklicken.")
        na, cut, nb = edit.chamfer(a, b, _num(v, 0), _num(v, 1))
        return Edit([a.id, b.id], [na, cut, nb])

    return StepTool(
        ctx,
        texts.TOOL_CHAMFER,
        [
            Step("number", texts.P_CHAMFER_1),
            Step("number", texts.P_CHAMFER_2),
            Step("pick", texts.P_PICK_FIRST, accept=_line_or_arc),
            Step("pick", texts.P_PICK_SECOND, accept=_line_or_arc),
        ],
        build,
        keep=lambda v, _c: v[:2],
    )


# ---------------------------------------------------------------------------
# Kontur: Offset und boolesche Operationen
# ---------------------------------------------------------------------------
def _closed_entity(e: Entity) -> bool:
    return is_closed(e)


def _offset(ctx: ToolContext) -> Tool:
    def build(v: Values, _layer: str) -> Edit:
        contour = closed_polyline(_current(ctx, _picked(v, 1).entity))
        dist = abs(_num(v, 0))
        sign = -1.0 if contains(contour, _pt(v, 2)) else 1.0
        result = offset([contour], sign * dist)
        if not result:
            raise ValueError("Bei diesem Abstand bleibt innen nichts übrig.")
        return Edit([], [replace(p, id=new_id()) for p in result])

    return StepTool(
        ctx,
        texts.TOOL_OFFSET,
        [
            Step("number", texts.P_OFFSET_DIST),
            Step("pick", texts.P_PICK_CONTOUR, accept=_closed_entity),
            Step("point", texts.P_OFFSET_SIDE),
        ],
        build,
        keep=lambda v, _c: v[:1],
    )


def _round_corners(polys: list, r: float) -> list:  # type: ignore[type-arg]
    """Ecken abrunden: erst nach außen und zurück (Innenecken), dann umgekehrt (Außenecken)."""
    if r <= 0:
        return polys
    result = []
    for p in polys:
        step = offset(offset([p], r), -r)
        step = offset(offset(step, -r), r)
        result.extend(step)
    return result


def _contour_at(ctx: ToolContext, e: Entity) -> tuple[Polyline, list[str]] | None:
    """Geschlossene Kontur des angeklickten Elements (auch Kette aus Linien/Bögen)."""
    return contour_of(ctx.doc.entities, e.id)


def _fold(op: object) -> object:
    """Mehrere Konturen nacheinander verrechnen (Differenz: a minus alle b auf einmal)."""
    if op is boolean.difference:
        return op

    def run(a: list[Polyline], b: list[Polyline]) -> list[Polyline]:
        acc = a
        for c in b:
            acc = op(acc, [c])  # type: ignore[operator]
        return acc

    return run


def _run_boolean(
    ctx: ToolContext, op: object, a: list[Polyline], b: list[Polyline], remove: list[str],
    layer: str,
) -> Edit:
    result: list[Polyline] = op(a, b)  # type: ignore[operator]
    result = _round_corners(result, ctx.corner_radius)
    if not result:
        raise ValueError("Das Ergebnis ist leer.")
    new: list[Entity] = [replace(p, id=new_id(), layer=layer) for p in result]
    return Edit([] if ctx.keep_originals else remove, new)


def _boolean(ctx: ToolContext, title: str, op: object, second_prompt: str) -> Tool:
    """Boolesche Operation.

    Sind beim Start schon mindestens zwei geschlossene Konturen ausgewählt, wird
    sofort gerechnet (Differenz: größte Kontur minus alle anderen). Sonst nach
    zwei Konturen fragen. Als Kontur zählt auch eine geschlossene Kette aus
    einzelnen Linien und Bögen.
    """
    selected = _selected(ctx)
    if selected:
        # erst alle Konturen wählen, rechte Maustaste rechnet –
        # auch mit mehr als zwei Konturen.
        found = build_contours(selected)
        if len(found.contours) < 2:
            def refuse(_src: list[Entity]) -> Edit:
                raise ValueError(texts.ERR_BOOLEAN_TWO)

            return InstantTool(ctx, title, refuse)
        if len(found.contours) >= 2:
            contours = sorted(found.contours, key=lambda c: -abs(signed_area(c)))

            def run(_src: list[Entity]) -> Edit:
                remove = [i for c in contours for i in found.sources.get(c.id, [])]
                return _run_boolean(ctx, _fold(op), contours[:1], contours[1:], remove,
                                    selected[0].layer)

            return InstantTool(ctx, title, run)

    def build(v: Values, _layer: str) -> Edit:
        ea = _current(ctx, _picked(v, 0).entity)
        eb = _current(ctx, _picked(v, 1).entity)
        ca, cb = _contour_at(ctx, ea), _contour_at(ctx, eb)
        if ca is None or cb is None:
            raise ValueError("Bitte zwei geschlossene Konturen anklicken.")
        if set(ca[1]) & set(cb[1]):
            raise ValueError("Bitte zwei verschiedene Konturen anklicken.")
        return _run_boolean(ctx, op, [ca[0]], [cb[0]], ca[1] + cb[1], ea.layer)

    def accept(e: Entity) -> bool:
        return is_closed(e) or _contour_at(ctx, e) is not None

    return StepTool(
        ctx,
        title,
        [
            Step("pick", texts.P_PICK_A, accept=accept),
            Step("pick", second_prompt, accept=accept),
        ],
        build,
    )


def _union(ctx: ToolContext) -> Tool:
    return _boolean(ctx, texts.TOOL_UNION, boolean.union, texts.P_PICK_B)


def _difference(ctx: ToolContext) -> Tool:
    return _boolean(ctx, texts.TOOL_DIFFERENCE, boolean.difference, texts.P_PICK_B_DIFF)


def _intersection(ctx: ToolContext) -> Tool:
    return _boolean(ctx, texts.TOOL_INTERSECTION, boolean.intersection, texts.P_PICK_B)


def _xor(ctx: ToolContext) -> Tool:
    return _boolean(ctx, texts.TOOL_XOR, boolean.xor, texts.P_PICK_B)


_M, _T, _K = texts.GROUP_MODIFY, texts.GROUP_TRIM, texts.GROUP_CONTOUR
_X = texts.GROUP_EXTRA

EDIT_TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec("move", _M, texts.TOOL_MOVE, _move, needs_selection=True),
    ToolSpec("copy", _M, texts.TOOL_COPY, _copy, needs_selection=True),
    ToolSpec("rotate", _M, texts.TOOL_ROTATE, _rotate, needs_selection=True),
    ToolSpec("mirror", _M, texts.TOOL_MIRROR, lambda c: _mirror(c, False), needs_selection=True),
    ToolSpec("mirror_copy", _M, texts.TOOL_MIRROR_COPY, lambda c: _mirror(c, True),
             needs_selection=True),
    ToolSpec("scale", _M, texts.TOOL_SCALE, _scale, needs_selection=True),
    ToolSpec("array", _M, texts.TOOL_ARRAY, _array, needs_selection=True),
    ToolSpec("join", _M, texts.TOOL_JOIN, _join, needs_selection=True, instant=True),
    ToolSpec("reverse", _M, texts.TOOL_REVERSE, _reverse, needs_selection=True, instant=True),
    ToolSpec("trim", _T, texts.TOOL_TRIM, _trim),
    ToolSpec("trim_both", _T, texts.TOOL_TRIM_BOTH, _trim_both),
    ToolSpec("extend", _T, texts.TOOL_EXTEND, _extend),
    ToolSpec("split", _T, texts.TOOL_SPLIT, _split),
    ToolSpec("fillet", _T, texts.TOOL_FILLET, _fillet),
    ToolSpec("chamfer", _T, texts.TOOL_CHAMFER, _chamfer),
    ToolSpec("offset", _K, texts.TOOL_OFFSET, _offset),
    ToolSpec("union", _K, texts.TOOL_UNION, _union, needs_selection=True),
    ToolSpec("difference", _K, texts.TOOL_DIFFERENCE, _difference, needs_selection=True),
    ToolSpec("intersection", _K, texts.TOOL_INTERSECTION, _intersection,
             needs_selection=True),
    ToolSpec("xor", _K, texts.TOOL_XOR, _xor, needs_selection=True),
    ToolSpec("explode", _T, texts.TOOL_EXPLODE, _explode, needs_selection=True, instant=True),
    ToolSpec("delete", _X, texts.TOOL_DELETE, _delete, needs_selection=True, instant=True),
    ToolSpec("measure", _X, texts.TOOL_MEASURE, MeasureTool),
)
"""Alle Bearbeitungsbefehle in Menü-Reihenfolge."""

_ = Circle  # Kreis wird über is_closed/closed_polyline unterstützt
