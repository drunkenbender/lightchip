"""Angaben zu einem Text in der Zeichnung.

Gezeichnet und gefräst werden die Umrisse der Buchstaben, ganz normale
Konturen, die eine Gruppe bilden. Damit sich der Text später noch bearbeiten
lässt, merkt sich das Dokument zusätzlich diese Angaben.
"""

from __future__ import annotations

from dataclasses import dataclass

from lightchip.core.entities import Entity
from lightchip.core.vec import Vec2

ALIGNMENTS = ("left", "center", "right", "fit")


@dataclass(frozen=True, slots=True)
class TextItem:
    """Ein Text (auch mehrzeilig)."""

    group: str
    """Gruppe mit den Umrissen."""
    text: str
    font: str = ""
    """Schriftart; leer = Standardschrift."""
    bold: bool = False
    italic: bool = False
    height: float = 10.0
    """Höhe der Großbuchstaben in mm."""
    width_scale: float = 1.0
    gap: float = 0.0
    """Zusätzlicher Abstand zwischen den Buchstaben in mm."""
    line_spacing: float = 1.5
    """Zeilenabstand als Vielfaches der Höhe."""
    angle: float = 0.0
    align: str = "left"
    fit_length: float = 0.0
    """Nur bei Ausrichtung „fit“: Länge der Zeile in mm."""
    position: Vec2 = Vec2(0.0, 0.0)  # noqa: RUF009 – Vec2 ist unveränderlich
    path: Entity | None = None
    """Geometrie, auf der der Text läuft; None = gerade ab ``position``."""
