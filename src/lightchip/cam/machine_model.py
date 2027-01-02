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
from functools import cached_property
from pathlib import Path
from typing import Any

import numpy as np

from lightchip.cam.datafiles import (
    FORMAT_VERSION,
    DataFileError,
    check_version,
    safe_file_name,
    write_json,
)

AXES = ("", "x", "y", "z")
TOOL_PART = "Fräser"
TABLE = "Tisch"
COLLISION_TOL = 0.05
"""So weit (mm) darf etwas die Tischoberfläche berühren, ohne dass es kracht."""
MODEL_FILE = "aufbau.json"
SENSOR = "Werkzeugsensor"


@dataclass(frozen=True)
class Role:
    """Aufgabe einer Baugruppe: Achse, Farbe und Dateiname im Maschinenordner."""

    key: str
    axis: str
    color: str
    stem: str


ROLES = (
    Role("frame", "", "#5b6573", "gestell"),
    Role("x", "x", "#9aa5b4", "x-achse"),
    Role("y", "y", "#d08c3c", "y-achse"),
    Role("z", "z", "#c9ced6", "z-achse"),
    Role("spindle", "z", "#2f3a46", "spindel"),
    Role("sensor", "", "#4caf7a", "werkzeugsensor"),
)
"""Felder des Fensters „Maschine bauen“, in dieser Reihenfolge."""
SPINDLE_FILES = ("eurohals.stl", "spannzangenmutter.stl")
"""Gehören in Modellen ohne „rolle“ (bis 0.9.30) zur Spindel."""


@dataclass(frozen=True)
class Part:
    """Eine Baugruppe: Dreiecke (N·3, 6) mit Normalen, Achse und Farbe."""

    name: str
    axis: str
    color: tuple[float, float, float]
    mesh: np.ndarray = field(repr=False, compare=False)
    role: str = ""

    @cached_property
    def zmin(self) -> float:
        """Unterste Stelle der Baugruppe (gezeichnete Stellung)."""
        return float(self.mesh[:, 2].min()) if len(self.mesh) else 0.0

    @cached_property
    def box(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """Kleinste und größte Ecke (gezeichnete Stellung), nur mit Dreiecken."""
        lo, hi = self.mesh[:, :3].min(axis=0), self.mesh[:, :3].max(axis=0)
        return ((float(lo[0]), float(lo[1]), float(lo[2])),
                (float(hi[0]), float(hi[1]), float(hi[2])))


Point = tuple[float, float, float]
Box = tuple[Point, Point]


@dataclass(frozen=True)
class Contact:
    """Berührung auf einer Strecke, Anfang und Ende als Anteil 0 … 1."""

    part: str
    other: str
    enter: float
    leave: float


def _inside(start: Point, end: Point, lower: Point, upper: Point) -> tuple[float, float] | None:
    """Anteil (von, bis) der Strecke im offenen Quader, None = geht vorbei."""
    enter, leave = 0.0, 1.0
    for a, b, lo, hi in zip(start, end, lower, upper, strict=True):
        if lo >= hi:
            return None
        d = b - a
        if abs(d) < 1e-12:
            if not lo < a < hi:
                return None
        else:
            t0, t1 = sorted(((lo - a) / d, (hi - a) / d))
            enter, leave = max(enter, t0), min(leave, t1)
            if enter >= leave:
                return None
    return enter, leave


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
        den Fräser außerdem gegen den Werkzeugsensor und gegen Spannmittel
        (Quader in Werkstückkoordinaten).
        Das Rohteil zählt nicht – dort soll der Fräser ja schneiden.
        """
        return [(c.part, c.other)
                for c in self.contacts(pos, pos, zero, stickout, radius, fixtures)]

    def contacts(self, start: Point, end: Point, zero: Point, stickout: float = 0.0,
                 radius: float = 0.0, fixtures: Sequence[tuple[str, Box]] = ()) -> list[Contact]:
        """Wie :meth:`collisions`, aber für die ganze Strecke von ``start`` bis ``end``.

        Spannmittel und Sensor sind Quader, kein Vergleich der STL-Flächen.
        """
        out: list[Contact] = []
        inf = math.inf

        def test(part: str, other: str, offset: Point, lower: Point, upper: Point) -> None:
            a = (start[0] + offset[0], start[1] + offset[1], start[2] + offset[2])
            b = (end[0] + offset[0], end[1] + offset[1], end[2] + offset[2])
            span = _inside(a, b, lower, upper)
            if span is not None:
                out.append(Contact(part, other, *span))

        below: tuple[Point, Point] = ((-inf, -inf, -inf), (inf, inf, self.table_z - COLLISION_TOL))
        tip = (self.tip[0], self.tip[1], self.tip[2] - stickout)
        if stickout > 0:
            test(TOOL_PART, TABLE, tip, *below)
        for p in self.parts:
            if p.axis == "z":
                test(p.name, TABLE, (0.0, 0.0, p.zmin), *below)
            if p.role == "sensor" and stickout > 0 and len(p.mesh):
                lo, hi = p.box
                test(TOOL_PART, SENSOR, tip, (lo[0] - radius, lo[1] - radius, lo[2] - stickout),
                     (hi[0] + radius, hi[1] + radius, hi[2] - COLLISION_TOL))
        if stickout > 0:
            work = (-zero[0], -zero[1], -zero[2])
            for name, (lo, hi) in fixtures:
                test(TOOL_PART, name, work, (lo[0] - radius, lo[1] - radius, lo[2] - stickout),
                     (hi[0] + radius, hi[1] + radius, hi[2] - COLLISION_TOL))
        return out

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
        mesh = transform_mesh(read_stl(path), float(item.get("faktor", factor)), rot)
        parts.append(Part(name, axis, _color(str(item.get("farbe", ""))), mesh,
                          str(item.get("rolle", ""))))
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


@dataclass(frozen=True)
class PartFile:
    """Eine STL-Datei für den Bau einer Maschine (``role`` aus :data:`ROLES`)."""

    role: str
    path: Path
    color: str = ""
    factor: float | None = None
    """Eigener Maßstab nach mm, None = der des ganzen Bauplans."""


@dataclass(frozen=True)
class Plan:
    """Angaben für den Bau einer Maschine aus einzelnen STL-Dateien.

    Alle Dateien sind am Maschinennullpunkt ausgerichtet: gezeichnet bei
    X 0, Y 0, Z 0, Spindelmitte über dem Nullpunkt.
    """

    files: tuple[PartFile, ...] = ()
    factor: float = 1.0
    rot_z: float = 0.0
    table_z: float = 0.0


@dataclass(frozen=True)
class PlanCheck:
    """Was beim Zusammensetzen herauskommt (mm, Modellkoordinaten)."""

    size: tuple[float, float, float] = (0.0, 0.0, 0.0)
    tip_z: float = 0.0
    sensor: tuple[float, float] | None = None
    """Mitte des Werkzeugsensors = Maschinenkoordinaten X/Y."""
    spindle_centered: bool = True
    table_ahead: bool = True
    """Gestell liegt von der Spindel aus in +X/+Y."""


def check_plan(plan: Plan, meshes: dict[Path, np.ndarray]) -> PlanCheck:
    """Maße und Lage der Baugruppen; ``meshes`` = Inhalt der STL-Dateien."""
    boxes: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for f in plan.files:
        factor = plan.factor if f.factor is None else f.factor
        pts = transform_mesh(meshes[f.path], factor, plan.rot_z)[:, :3]
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        if f.role in boxes:
            lo = np.minimum(lo, boxes[f.role][0])
            hi = np.maximum(hi, boxes[f.role][1])
        boxes[f.role] = (lo, hi)
    if not boxes:
        return PlanCheck()
    size = (np.max([b[1] for b in boxes.values()], axis=0)
            - np.min([b[0] for b in boxes.values()], axis=0))
    holder = boxes.get("spindle") or boxes.get("z")
    sensor = None
    if "sensor" in boxes:
        mid = (boxes["sensor"][0] + boxes["sensor"][1]) / 2
        sensor = (round(float(mid[0]), 3), round(float(mid[1]), 3))
    centered = ahead = True
    if "spindle" in boxes:
        lo, hi = boxes["spindle"]
        centered = bool((lo[:2] <= 0).all() and (hi[:2] >= 0).all())
    if "frame" in boxes:
        ahead = bool((boxes["frame"][0][:2] + boxes["frame"][1][:2] > 0).all())
    return PlanCheck((float(size[0]), float(size[1]), float(size[2])),
                     round(float(holder[0][2]), 3) if holder else 0.0,
                     sensor, centered, ahead)


def read_plan(folder: Path) -> Plan:
    """Vorhandenes Modell als Bauplan, um einzelne Teile auszutauschen."""
    model = load_model(folder)  # prüft Datei, Achsen und STL-Dateien
    d = json.loads((folder / MODEL_FILE).read_text(encoding="utf-8"))
    spindles = {*SPINDLE_FILES, *(str(s) for s in d.get("spindeln", []))}
    keys = {r.key for r in ROLES}
    files: list[PartFile] = []
    for part, item in zip(model.parts, d.get("teile", []), strict=True):
        role = part.role
        if role not in keys:  # ältere Modelle ohne „rolle“
            role = "spindle" if part.name in spindles else part.axis or "frame"
        files.append(PartFile(role, folder / part.name, str(item.get("farbe", "")),
                              float(item["faktor"]) if "faktor" in item else None))
    return Plan(tuple(files), float(d.get("faktor", 1.0)), float(d.get("drehung_z", 0.0)),
                model.table_z)


def build_model(root: Path, name: str, plan: Plan) -> Path:
    """Maschinenordner ``root/name`` aus einzelnen STL-Dateien anlegen.

    Die Dateien werden kopiert, die Originale bleiben, wo sie sind. Ein
    vorhandener Ordner gleichen Namens bekommt den neuen Aufbau.
    """
    folder_name = safe_file_name(name)
    if not folder_name:
        raise DataFileError("Bitte einen Namen eingeben.")
    if not plan.files:
        raise DataFileError("Bitte mindestens eine STL-Datei laden.")
    meshes: dict[Path, np.ndarray] = {}
    content: list[tuple[str, bytes]] = []
    items: list[dict[str, str | float]] = []
    # Erst alles lesen: Quellen dürfen im selben Ordner liegen
    for role in ROLES:
        for k, f in enumerate(f for f in plan.files if f.role == role.key):
            meshes[f.path] = read_solid(f.path)
            target = f"{role.stem}-{k + 1}.stl" if k else f"{role.stem}.stl"
            content.append((target, f.path.read_bytes()))
            items.append({"datei": target, "achse": role.axis, "farbe": f.color or role.color,
                          "rolle": role.key}
                         | ({} if f.factor is None else {"faktor": f.factor}))
    check = check_plan(plan, meshes)
    folder = root / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    for target, data in content:
        tmp = folder / (target + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(folder / target)
    write_json(folder / MODEL_FILE, {
        "format_version": FORMAT_VERSION,
        "name": folder_name,
        "faktor": plan.factor,
        "drehung_z": plan.rot_z,
        "teile": items,
        "werkzeugspitze": [0, 0, check.tip_z],
        "werkstueck_nullpunkt": [0, 0],
        "spindeln": [i["datei"] for i in items if i["rolle"] == "spindle"],
        "tisch_z": plan.table_z,
    })
    return folder


def read_solid(path: Path) -> np.ndarray:
    """STL lesen und ablehnen, wenn kein brauchbarer Körper darin steht."""
    mesh = read_stl(path)
    if not len(mesh) or not np.isfinite(mesh).all():
        raise DataFileError(f"{path.name}: enthält keinen brauchbaren 3D-Körper.")
    return mesh
