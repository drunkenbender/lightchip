"""Maschinenmodell (M6.2): Verfahrwege, Drehzahl, Vorschübe, Werkzeugwechsler.

Die Werte stehen in ``machines/<id>.json``. Eine 0 heißt „noch nicht
eingetragen“; das Programm zeigt dann eine gelbe Warnung, weil Prüfungen
(Verfahrweg, Drehzahl) sonst nicht möglich sind.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lightchip.cam.datafiles import (
    FORMAT_VERSION,
    DataFileError,
    check_version,
    read_json,
    write_json,
)

Range = tuple[float, float]


DEFAULT_MACHINE = "haase_al1290"
"""Kennung der HAASE-Maschine (bis 0.9.16 hieß sie fälschlich „haas“)."""
OLD_IDS = {"haas": DEFAULT_MACHINE}
OLD_POSTS = {"haas.j2": "haase_cncgraf.j2", "haas_alphacam.j2": "haase_cncgraf.j2"}
"""Alte Postprozessor-Namen aus früheren Maschinendateien."""


def machine_id(value: str) -> str:
    """Alte Maschinenkennung auf die neue abbilden (Projekte und Dateien bis 0.9.16)."""
    return OLD_IDS.get(value, value)


@dataclass(frozen=True, slots=True)
class Machine:
    """Fräsmaschine."""

    id: str = DEFAULT_MACHINE
    name: str = "HAASE (Modell eintragen)"
    travel_x: Range = (0.0, 0.0)
    travel_y: Range = (0.0, 0.0)
    travel_z: Range = (0.0, 0.0)
    max_rpm: float = 0.0
    max_feed: float = 0.0
    """Größter Arbeitsvorschub in mm/min."""
    rapid_feed: float = 0.0
    """Eilgang in mm/min (für die Laufzeit)."""
    tool_slots: int = 0
    tool_change_command: str = "T{n} M06"
    work_offsets: tuple[str, ...] = field(
        default=("G54", "G55", "G56", "G57", "G58", "G59")
    )
    safe_z: float = 50.0
    retract: str = "G53 G49 Z0."
    postprocessor: str = "haase_cncgraf.j2"
    arc_mode: str = "IJ"
    decimals: int = 3
    program_number_digits: int = 5
    tool_sensor: tuple[float, float] = (0.0, 0.0)
    """Lage des Werkzeuglängensensors (Maschinenkoordinaten X/Y)."""
    spindle: str = ""
    """Spindel (Bezeichnung, z. B. „HF-Spindel 2,2 kW“)."""
    spindle_power: float = 0.0
    rapid_feed_z: float = 0.0
    """Eilgang der Z-Achse in mm/min (0 = wie X/Y)."""
    tool_sensor_z: float = 0.0
    """Anfahrhöhe am Werkzeuglängensensor (Maschinenkoordinaten, nur Simulation)."""
    model: str = ""
    park: tuple[float, float, float] = (0.0, 0.0, 0.0)
    """Startpunkt (Werkzeugwechselpunkt) in Maschinenkoordinaten, Z 0 = unten."""
    """Ordner des 3D-Modells unter geometrie/maschinen/ ("" = keins)."""
    """Spindelleistung in kW."""

    def missing(self) -> list[str]:
        """Noch nicht eingetragene Werte (0) als deutsche Feldnamen."""
        names: list[str] = []
        for label, rng in (("Verfahrweg X", self.travel_x), ("Verfahrweg Y", self.travel_y),
                           ("Verfahrweg Z", self.travel_z)):
            if rng[0] == rng[1]:
                names.append(label)
        if self.max_rpm <= 0:
            names.append("Höchstdrehzahl")
        if self.max_feed <= 0:
            names.append("max. Vorschub")
        if self.rapid_feed <= 0:
            names.append("Eilgang")
        return names


def _range(value: Any) -> Range:
    return (float(value[0]), float(value[1]))


def _park(value: Any) -> tuple[float, float, float]:
    x, y, z = (float(v) for v in value)
    return (x, y, z)


def machine_from_dict(data: dict[str, Any]) -> Machine:
    """Maschine aus JSON-Objekt (Format der Spezifikation)."""
    d = check_version(data, "Maschine")
    base = Machine()
    try:
        travel = d.get("travel", {})
        changer = d.get("tool_changer", {})
        return Machine(
            id=machine_id(str(d.get("id", base.id))),
            name=str(d.get("name", base.name)),
            travel_x=_range(travel.get("x", base.travel_x)),
            travel_y=_range(travel.get("y", base.travel_y)),
            travel_z=_range(travel.get("z", base.travel_z)),
            max_rpm=float(d.get("max_rpm", 0)),
            max_feed=float(d.get("max_feed", 0)),
            rapid_feed=float(d.get("rapid_feed", 0)),
            tool_slots=int(changer.get("slots", 0)),
            tool_change_command=str(changer.get("command", base.tool_change_command)),
            work_offsets=tuple(str(w) for w in d.get("work_offsets", base.work_offsets)),
            safe_z=float(d.get("safe_z", base.safe_z)),
            retract=str(d.get("retract", base.retract)),
            postprocessor=OLD_POSTS.get(str(d.get("postprocessor", base.postprocessor)),
                                        str(d.get("postprocessor", base.postprocessor))),
            arc_mode=str(d.get("arc_mode", base.arc_mode)),
            decimals=int(d.get("decimals", base.decimals)),
            program_number_digits=int(d.get("program_number_digits", base.program_number_digits)),
            tool_sensor=_range(d.get("tool_sensor", base.tool_sensor)),
            spindle=str(d.get("spindle", {}).get("name", "")),
            spindle_power=float(d.get("spindle", {}).get("power_kw", 0.0)),
            model=str(d.get("model", "")),
            tool_sensor_z=float(d.get("tool_sensor_z", 0.0)),
            rapid_feed_z=float(d.get("rapid_feed_z", 0.0)),
            park=_park(d.get("park", [0, 0, 0])),
        )
    except (TypeError, ValueError, IndexError, AttributeError) as exc:
        raise DataFileError(f"Maschine: ungültiger Wert ({exc}).") from None


def _n(value: float) -> float | int:
    return int(value) if float(value).is_integer() else value


def machine_to_dict(m: Machine) -> dict[str, Any]:
    """Maschine als JSON-Objekt (Feldreihenfolge wie in der Spezifikation)."""
    return {
        "format_version": FORMAT_VERSION,
        "id": m.id,
        "name": m.name,
        "travel": {
            "x": [_n(v) for v in m.travel_x],
            "y": [_n(v) for v in m.travel_y],
            "z": [_n(v) for v in m.travel_z],
        },
        "max_rpm": _n(m.max_rpm),
        "max_feed": _n(m.max_feed),
        "rapid_feed": _n(m.rapid_feed),
        "tool_changer": {"slots": m.tool_slots, "command": m.tool_change_command},
        "work_offsets": list(m.work_offsets),
        "safe_z": m.safe_z,
        "retract": m.retract,
        "postprocessor": m.postprocessor,
        "arc_mode": m.arc_mode,
        "decimals": m.decimals,
        "program_number_digits": m.program_number_digits,
        "tool_sensor": [_n(v) for v in m.tool_sensor],
        "spindle": {"name": m.spindle, "power_kw": _n(m.spindle_power)},
        "tool_sensor_z": _n(m.tool_sensor_z),
        "rapid_feed_z": _n(m.rapid_feed_z),
        "model": m.model,
        "park": [_n(v) for v in m.park],
    }


def load_machine(path: Path) -> Machine:
    """Maschinendatei lesen."""
    return machine_from_dict(read_json(path))


def save_machine(folder: Path, m: Machine) -> Path:
    """Maschine als ``<id>.json`` speichern."""
    path = folder / f"{m.id}.json"
    write_json(path, machine_to_dict(m))
    return path


def load_machines(folder: Path) -> tuple[dict[str, Machine], list[str]]:
    """Alle Maschinen eines Ordners und Meldungen zu kaputten Dateien."""
    machines: dict[str, Machine] = {}
    errors: list[str] = []
    for path in sorted(folder.glob("*.json")):
        try:
            m = load_machine(path)
        except (OSError, DataFileError) as exc:
            errors.append(f"{path.name}: {exc}")
            continue
        machines[m.id] = m
    return machines, errors

