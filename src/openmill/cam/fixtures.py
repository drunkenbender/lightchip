"""Spannmittel: Vakuumtisch, Maschinenschraubstock,
Spanneisen.

Jedes Spannmittel ist für Anzeige und Simulation ein Quader: linke untere Ecke
``x``/``y`` in Zeichnungskoordinaten, Unterkante ``z`` (Werkstückkoordinaten,
Z 0 = Oberseite Rohteil) und die Maße ``dx``/``dy``/``dz``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

KINDS = ("vacuum", "vise", "clamp")


@dataclass(frozen=True, slots=True)
class Fixture:
    kind: str = "vacuum"
    name: str = "Vakuumtisch"
    x: float = 0.0
    y: float = 0.0
    z: float = -60.0
    dx: float = 400.0
    dy: float = 300.0
    dz: float = 25.0

    def box(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """(kleinste Ecke, größte Ecke)."""
        return ((self.x, self.y, self.z),
                (self.x + self.dx, self.y + self.dy, self.z + self.dz))


def preset(kind: str, stock_size: tuple[float, float, float],
           stock_lo: tuple[float, float]) -> Fixture:
    """Sinnvolle Vorgabe passend zum Rohteil."""
    sx, sy, sz = stock_size
    x0, y0 = stock_lo
    if kind == "vise":
        return Fixture("vise", "Maschinenschraubstock", x0 + sx / 2 - 75, y0 - 40, -sz,
                       150.0, 40.0, min(sz, 30.0))
    if kind == "clamp":
        return Fixture("clamp", "Spanneisen", x0 - 20, y0 + sy / 2 - 15, 0.0,
                       60.0, 30.0, 12.0)
    return Fixture("vacuum", "Vakuumtisch", x0, y0, -sz - 25.0, sx, sy, 25.0)


def fixture_to_dict(f: Fixture) -> dict[str, Any]:
    return {"kind": f.kind, "name": f.name, "x": f.x, "y": f.y, "z": f.z,
            "dx": f.dx, "dy": f.dy, "dz": f.dz}


def fixture_from_dict(d: dict[str, Any]) -> Fixture:
    base = Fixture()
    return Fixture(
        kind=str(d.get("kind", base.kind)), name=str(d.get("name", base.name)),
        x=float(d.get("x", base.x)), y=float(d.get("y", base.y)), z=float(d.get("z", base.z)),
        dx=float(d.get("dx", base.dx)), dy=float(d.get("dy", base.dy)),
        dz=float(d.get("dz", base.dz)),
    )
