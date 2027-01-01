"""Fräsbahn einer Bearbeitung aus dem Dokument berechnen (M7.4).

Sammelt die Elemente der Bearbeitung, verkettet sie zu Konturen und ruft
Kontur- bzw. Taschenberechnung auf. Die *Signatur* fasst alles zusammen, was
das Ergebnis beeinflusst (Geometrie, Einstellungen, Werkzeug, Rohteil); ändert
sie sich, ist eine berechnete Bahn veraltet.
"""

from __future__ import annotations

import hashlib

from lightchip.cam.operations import Operation, op_to_dict
from lightchip.cam.pocket import compute_pocket
from lightchip.cam.profile import compute_profile
from lightchip.cam.stock import Stock
from lightchip.cam.toolpath import Toolpath
from lightchip.cam.tools import CuttingData, Tool
from lightchip.core.contours import build_contours
from lightchip.core.document import Document
from lightchip.core.entities import Entity


def op_entities(op: Operation, doc: Document) -> tuple[list[Entity], list[str]]:
    """Elemente der Bearbeitung und Hinweise zu gelöschten Elementen."""
    by_id = {e.id: e for e in doc.entities}
    found = [by_id[i] for i in op.geometry if i in by_id]
    missing = len(op.geometry) - len(found)
    warnings = [f"{missing} Element(e) der Bearbeitung gibt es nicht mehr."] if missing else []
    return found, warnings


def signature(
    op: Operation, doc: Document, tool: Tool | None, stock: Stock,
    cutting: CuttingData | None = None,
) -> str:
    """Kurzer Fingerabdruck aller Eingaben der Berechnung."""
    entities, _ = op_entities(op, doc)
    sides = [doc.tool_side_of(e.id) for e in entities] if op.type == "profile" else []
    text = repr((sorted(op_to_dict(op).items()), entities, sides, tool, stock, cutting))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def compute_operation(
    op: Operation, doc: Document, tool: Tool, stock: Stock,
    cutting: CuttingData | None = None,
) -> Toolpath:
    """Fräsbahn berechnen; Fehler in den Eingaben stehen in ``warnings``."""
    entities, warnings = op_entities(op, doc)
    problems = op.problems() + tool.problems()
    if problems or not entities:
        return Toolpath(op.id, tool.id, [], warnings + problems
                        + ([] if entities else ["Keine Kontur gewählt."]))
    result = build_contours(entities)
    warnings += result.messages
    contours = result.contours + (result.open_chains if op.type == "profile" else [])
    if op.type == "pocket":
        path = compute_pocket(op, contours, tool, stock, cutting)
    else:
        # Jede Kontur nach ihrer eigenen Frässeite; ohne Festlegung gilt die Bearbeitung
        sides: dict[str, tuple[str, str]] = {}
        for contour in contours:
            for source in result.sources.get(contour.id, [contour.id]):
                chosen = doc.tool_side_of(source)
                if chosen is not None:
                    sides[contour.id] = chosen
                    break
        path = compute_profile(op, contours, tool, stock, cutting, sides)
    path.warnings[:0] = warnings
    path.signature = signature(op, doc, tool, stock, cutting)
    return path
