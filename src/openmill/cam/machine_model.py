"""3D-Modell einer Maschine aus STL-Baugruppen.

Ein Ordner je Maschine unter ``geometrie/maschinen/<name>/`` im
Benutzerordner. Die Baugruppen sind zusammengebaut gezeichnet und einzeln
exportiert, haben also denselben Nullpunkt. ``aufbau.json`` sagt, welche
Datei an welcher Achse hängt; die X-Achse trägt Y und Z mit, die Y-Achse Z.

Koordinaten: Nach ``faktor`` (STL-Zahlen → mm) und ``drehung_z`` liegt der
Tisch in +X/+Y, die Tischoberfläche auf Z 0. Werkstückkoordinaten (Z 0 =
Oberseite Rohteil) kommen mit :meth:`MachineModel.to_model` dorthin.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from openmill.cam.datafiles import DataFileError, check_version

AXES = ("", "x", "y", "z")
TOOL_PART = "Fräser"
TABLE = "Tisch"
COLLISION_TOL = 0.05
"""So weit (mm) darf etwas die Tischoberfläche berühren, ohne dass es kracht."""
MODEL_FILE = "aufbau.json"


@dataclass(frozen=True)
class Part:
    """Eine Baugruppe: Dreiecke (N·3, 6) mit Normalen, Achse und Farbe."""

    name: str
    axis: str
    color: tuple[float, float, float]
    mesh: np.ndarray = field(repr=False, compare=False)

    @property
    def zmin(self) -> float:
        """Unterste Stelle der Baugruppe (gezeichnete Stellung)."""
        return float(self.mesh[:, 2].min()) if len(self.mesh) else 0.0


@dataclass(frozen=True)
class MachineModel:
    name: str
    folder: Path
    parts: tuple[Part, ...]
    tip: tuple[float, float, float] = (0.0, 0.0, 0.0)
    """Werkzeugspitze in der gezeichneten Stellung (mm, Modellkoordinaten)."""
    work_zero: tuple[float, float] = (0.0, 0.0)
    """Vorgabe für den Werkstücknullpunkt X/Y (Maschinenkoordinaten)."""
    table_z: float = 0.0
    """Höhe der Tischoberfläche (mm, Modellkoordinaten)."""

    def collisions(self, pos: tuple[float, float, float], zero: tuple[float, float, float],
                   stickout: float = 0.0, radius: float = 0.0,
                   fixtures: Sequence[tuple[str, tuple[tuple[float, float, float],
                                                       tuple[float, float, float]]]] = (),
                   ) -> list[tuple[str, str]]:
        """Welche Teile wo anstoßen: Liste (Teil, Gegenstück).

        Prüft Fräser und alle Baugruppen der Z-Achse gegen die Tischoberfläche,
        den Fräser außerdem gegen Spannmittel (Quader in Werkstückkoordinaten).
        Das Rohteil zählt nicht – dort soll der Fräser ja schneiden.
        """
        hits: list[tuple[str, str]] = []
        mz = pos[2]
        tip_model = self.tip[2] + mz - stickout
        if stickout > 0 and tip_model < self.table_z - COLLISION_TOL:
            hits.append((TOOL_PART, TABLE))
        for p in self.parts:
            if p.axis == "z" and p.zmin + mz < self.table_z - COLLISION_TOL:
                hits.append((p.name, TABLE))
        if stickout > 0 and fixtures:
            tx, ty, tz = self.machine_to_work(pos, zero)
            for name, ((ax, ay, az), (bx, by, bz)) in fixtures:
                if (ax - radius < tx < bx + radius and ay - radius < ty < by + radius
                        and tz < bz - COLLISION_TOL and tz + stickout > az):
                    hits.append((TOOL_PART, name))
        return hits

    def work_zero_at(self, xy: tuple[float, float] | None, stock_thickness: float,
                     stickout: float = 0.0) -> tuple[float, float, float]:
        """Werkstücknullpunkt in Maschinenkoordinaten: X/Y von oben
        gesehen links unten (``xy``, sonst Vorgabe aus aufbau.json), Z immer auf
        der Oberseite des Werkstücks – das Werkstück liegt auf dem T-Nutentisch.
        Z ist die Maschinenlage, bei der die Fräserspitze die Oberseite berührt."""
        x, y = xy if xy is not None else self.work_zero
        return (x, y, self.table_z + stock_thickness - self.tip[2] + stickout)

    def to_model(self, p: tuple[float, float, float],
                 zero: tuple[float, float, float]) -> tuple[float, float, float]:
        """Punkt in Werkstückkoordinaten → Modellkoordinaten."""
        return (p[0] + zero[0] + self.tip[0], p[1] + zero[1] + self.tip[1],
                p[2] + zero[2] + self.tip[2])

    @staticmethod
    def work_to_machine(p: tuple[float, float, float],
                        zero: tuple[float, float, float]) -> tuple[float, float, float]:
        """Werkzeugspitze in Werkstückkoordinaten → Maschinenkoordinaten (wie an der
        Steuerung: Maschine = Werkstück + Nullpunkt)."""
        return (p[0] + zero[0], p[1] + zero[1], p[2] + zero[2])

    @staticmethod
    def machine_to_work(pos: tuple[float, float, float],
                        zero: tuple[float, float, float]) -> tuple[float, float, float]:
        """Maschinenkoordinaten → Werkzeugspitze in Werkstückkoordinaten."""
        return (pos[0] - zero[0], pos[1] - zero[1], pos[2] - zero[2])

    def axis_offsets(self, pos: tuple[float, float, float]
                     ) -> dict[str, tuple[float, float, float]]:
        """Verschiebung je Achse für eine Maschinenposition (gezeichnet = X0 Y0 Z0)."""
        x, y, z = pos
        return {"": (0.0, 0.0, 0.0), "x": (x, 0.0, 0.0), "y": (x, y, 0.0), "z": (x, y, z)}

    def offsets(self, tip: tuple[float, float, float] | None
                ) -> dict[str, tuple[float, float, float]]:
        """Verschiebung je Achse, damit die Werkzeugspitze bei ``tip`` steht
        (Modellkoordinaten); ``None`` = gezeichnete Stellung."""
        if tip is None:
            dx = dy = dz = 0.0
        else:
            dx, dy, dz = (tip[i] - self.tip[i] for i in range(3))
        return {"": (0.0, 0.0, 0.0), "x": (dx, 0.0, 0.0), "y": (dx, dy, 0.0),
                "z": (dx, dy, dz)}

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        """Kleinste und größte Ecke aller Baugruppen (gezeichnete Stellung)."""
        pts = np.concatenate([p.mesh[:, :3] for p in self.parts]) if self.parts else (
            np.zeros((1, 3), np.float32))
        return pts.min(axis=0), pts.max(axis=0)


def read_stl(path: Path) -> np.ndarray:
    """STL (binär oder Text) lesen: Dreiecke als (N·3, 6) float32 mit Normalen."""
    data = path.read_bytes()
    tris: np.ndarray
    if len(data) >= 84:
        count = int.from_bytes(data[80:84], "little")
        if len(data) == 84 + 50 * count:
            dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
            tris = np.frombuffer(data, dtype=dt, count=count, offset=84)["v"].astype(np.float32)
            return _with_normals(tris)
    text = data.decode("ascii", errors="ignore")
    if not text.lstrip().lower().startswith("solid"):
        raise DataFileError(f"{path.name}: keine STL-Datei.")
    nums = re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)
    try:
        tris = np.array(nums, dtype=np.float32).reshape(-1, 3, 3)
    except ValueError:
        raise DataFileError(f"{path.name}: STL-Datei fehlerhaft.") from None
    return _with_normals(tris)


def _with_normals(tris: np.ndarray) -> np.ndarray:
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    length = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(length > 1e-12, n / np.maximum(length, 1e-12), np.array([0, 0, 1], np.float32))
    normals = np.repeat(n[:, None, :], 3, axis=1)
    out = np.concatenate([tris, normals], axis=2).reshape(-1, 6)
    return np.ascontiguousarray(out, dtype=np.float32)


def transform_mesh(mesh: np.ndarray, factor: float, rot_z: float) -> np.ndarray:
    """Maßstab und Drehung um Z auf Punkte und Normalen anwenden."""
    a = math.radians(rot_z)
    c, s = math.cos(a), math.sin(a)
    r = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)
    out = np.empty_like(mesh)
    out[:, :3] = (mesh[:, :3] * factor) @ r.T
    out[:, 3:] = mesh[:, 3:] @ r.T
    return out


def _color(text: str) -> tuple[float, float, float]:
    t = text.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", t):
        return (0.7, 0.72, 0.76)
    return (int(t[0:2], 16) / 255, int(t[2:4], 16) / 255, int(t[4:6], 16) / 255)


def _triple(value: Any, what: str) -> tuple[float, float, float]:
    try:
        x, y, z = (float(v) for v in value)
    except (TypeError, ValueError):
        raise DataFileError(f"{MODEL_FILE}: „{what}“ braucht drei Zahlen.") from None
    return (x, y, z)


def load_model(folder: Path) -> MachineModel:
    """Maschinenmodell aus einem Ordner laden (:data:`MODEL_FILE` + STL-Dateien)."""
    try:
        d = check_version(json.loads((folder / MODEL_FILE).read_text(encoding="utf-8")),
                          MODEL_FILE)
    except OSError as exc:
        raise DataFileError(f"{folder.name}: {MODEL_FILE} fehlt ({exc}).") from None
    except ValueError as exc:
        raise DataFileError(f"{folder.name}/{MODEL_FILE}: kein gültiges JSON ({exc}).") from None
    factor = float(d.get("faktor", 1.0))
    rot = float(d.get("drehung_z", 0.0))
    parts: list[Part] = []
    for item in d.get("teile", []):
        name = str(item.get("datei", ""))
        axis = str(item.get("achse", "")).lower()
        if axis not in AXES:
            raise DataFileError(f"{MODEL_FILE}: Achse „{axis}“ unbekannt (erlaubt: x, y, z).")
        path = folder / name
        if not path.is_file():
            raise DataFileError(f"{folder.name}: Datei {name} fehlt.")
        mesh = transform_mesh(read_stl(path), factor, rot)
        parts.append(Part(name, axis, _color(str(item.get("farbe", ""))), mesh))
    zero = d.get("werkstueck_nullpunkt", [0, 0])
    return MachineModel(
        name=str(d.get("name", folder.name)),
        folder=folder,
        parts=tuple(parts),
        tip=_triple(d.get("werkzeugspitze", [0, 0, 0]), "werkzeugspitze"),
        work_zero=(float(zero[0]), float(zero[1])),
        table_z=float(d.get("tisch_z", 0.0)),
    )


def list_models(root: Path) -> list[str]:
    """Namen der Maschinenordner (mit :data:`MODEL_FILE`) unter ``root``."""
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if (p / MODEL_FILE).is_file())
