"""Umrisse von Texten: Schrift → geschlossene Konturen aus Linien und Bögen.

Die Buchstaben kommen aus den Schriften des Rechners. Jeder Umriss wird mit
höchstens 0,01 mm Abweichung in Linien und Bögen umgerechnet und lässt sich
danach fräsen wie jede andere Kontur.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from PySide6.QtGui import QFont, QFontMetricsF, QPainterPath

from lightchip.core.edit import Affine2, transform
from lightchip.core.entities import Circle, Entity, Polyline, Segment, is_closed, segments_of
from lightchip.core.polygon import ring_to_polyline
from lightchip.core.shape import bounds
from lightchip.core.textitem import TextItem
from lightchip.core.units import new_id
from lightchip.core.vec import Vec2

PIXELS = 1000
"""Schriftgröße beim Umrechnen: groß genug, damit Rundungen glatt sind."""
TOL = 0.01


def _font(item: TextItem) -> QFont:
    font = QFont(item.font) if item.font else QFont()
    font.setPixelSize(PIXELS)
    font.setBold(item.bold)
    font.setItalic(item.italic)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return font


def _along(segs: list[Segment], dist: float) -> tuple[Vec2, float]:
    """Punkt und Richtung (Grad) in einer Entfernung vom Anfang; davor und danach gerade weiter."""
    rest = dist
    for k, s in enumerate(segs):
        n = s.length()
        if rest <= n or k == len(segs) - 1:
            inside = max(0.0, min(n, rest))
            p = s.point_at_length(inside)
            chord = (s.end - s.start).angle_deg() if not s.is_arc else 0.0
            if s.is_arc:
                chord = (p - s.center).angle_deg() + (90.0 if s.sweep_rad > 0 else -90.0)
            return p + Vec2.from_polar(rest - inside, chord), chord
        rest -= n
    raise ValueError("Die Geometrie hat keine Länge.")


def outlines(item: TextItem, layer: str) -> list[Entity]:
    """Umrisse aller Buchstaben an ihrer endgültigen Lage."""
    font = _font(item)
    metrics = QFontMetricsF(font)
    cap = metrics.capHeight() or metrics.ascent() * 0.7
    k = item.height / cap
    kx = k * item.width_scale
    path_segs = segments_of(item.path) if item.path is not None else None
    path_len = sum(s.length() for s in path_segs) if path_segs else 0.0
    result: list[Entity] = []
    for row, line in enumerate(item.text.split("\n")):
        advances = [metrics.horizontalAdvance(ch) * kx for ch in line]
        width = sum(advances) + item.gap * max(0, len(line) - 1)
        fx = kx
        gap = item.gap
        if item.align == "fit" and item.fit_length > 0 and width > 0:
            f = item.fit_length / width
            fx, gap, width = kx * f, gap * f, item.fit_length
            advances = [a * f for a in advances]
        room = path_len - width if path_segs else -width
        x = {"center": room / 2, "right": room}.get(item.align, 0.0)
        y = -row * item.line_spacing * item.height
        for ch, adv in zip(line, advances, strict=True):
            glyph = QPainterPath()
            glyph.addText(0.0, 0.0, font, ch)
            if path_segs:
                mid, angle = _along(path_segs, x + adv / 2)
                m = Affine2.rotate(angle)
                m = replace(m, e=mid.x, f=mid.y)
                shift = Vec2(-adv / 2, y)
            else:
                m = Affine2.rotate(item.angle)
                m = replace(m, e=item.position.x, f=item.position.y)
                shift = Vec2(x, y)
            for poly in glyph.simplified().toSubpathPolygons():
                pts = [m.apply(Vec2(q.x() * fx, -q.y() * k) + shift) for q in poly.toList()]
                ring = ring_to_polyline(pts, layer, TOL)
                if ring is not None:
                    result.append(ring)
            x += adv + gap
    return result


def _anchors(entities: list[Entity]) -> np.ndarray:
    pts: list[Vec2] = []
    for e in entities:
        if isinstance(e, Circle):
            pts.append(e.center)
        elif isinstance(e, Polyline):
            pts.extend(p for p, _b in e.vertices)
    return np.array([[p.x, p.y, 1.0] for p in pts], dtype=float).reshape(-1, 3)


def motion(item: TextItem, current: list[Entity]) -> Affine2:
    """Wie wurde der Text seit dem Anlegen verschoben, gedreht oder skaliert?

    Dazu werden die Umrisse aus den gespeicherten Angaben neu gerechnet und mit
    den jetzigen verglichen. Passen sie nicht mehr zusammen, zählt nur die Lage.
    """
    old = outlines(item, "")
    if not old or not current:
        return Affine2()
    a, b = _anchors(old), _anchors(current)
    if a.shape == b.shape and len(a) >= 3:
        m, *_ = np.linalg.lstsq(a, b[:, :2], rcond=None)
        if float(np.abs(a @ m - b[:, :2]).max()) < 0.05 * max(1.0, item.height / 10):
            t = Affine2(*(float(v) for v in (m[0, 0], m[1, 0], m[0, 1], m[1, 1],
                                             m[2, 0], m[2, 1])))
            near_unit = max(abs(t.a - 1), abs(t.b), abs(t.c), abs(t.d - 1)) < 1e-6
            return Affine2.translate(t.e, t.f) if near_unit else t
    lo_old, lo_new = bounds(old)[0], bounds(current)[0]
    return Affine2.translate(lo_new.x - lo_old.x, lo_new.y - lo_old.y)


def rebuilt(old: TextItem, current: list[Entity], new: TextItem) -> list[Entity]:
    """Umrisse mit neuen Angaben an der Stelle, an der der Text jetzt steht."""
    m = motion(old, current)
    if not m.keeps_circles:
        size = math.sqrt(abs(m.det))
        m = Affine2(size, 0.0, 0.0, size, m.e, m.f)
    layer = current[0].layer if current else ""
    moved = [transform(e, m) for e in outlines(new, layer)]
    return [replace(e, id=new_id()) for e in moved if is_closed(e)]
