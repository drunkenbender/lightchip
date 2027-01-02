"""Datendateien: Werkzeuge, Materialtabelle, Maschinen (JSON, UTF-8).

Mitgelieferte Vorgaben liegen im Paket unter ``lightchip/data``. Beim ersten
Start werden sie in den Benutzerordner kopiert (Windows:
``%LOCALAPPDATA%\\Lightchip``, Linux: ``~/.local/share/Lightchip``); geändert wird
nur dort. So bleibt die Werkzeugbibliothek bei einem Update erhalten.

Aufbau des Benutzerordners::

    tools/T01.json …     Werkzeugbibliothek
    materials.json       Materialtabelle

Aufbau des Maschinenordners (Windows: ``%PROGRAMDATA%\\Lightchip``, gilt für den PC,
siehe :mod:`lightchip.cam.machine_folder`; Linux: wie der Benutzerordner)::

    machines/haase_al1290.json   Maschinen
    geometrie/maschinen/<name>/  STL-Baugruppen + aufbau.json (3D-Simulation)
    geometrie/fraeser/, geometrie/spannmittel/   STL (vorgesehen)
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

FORMAT_VERSION = 1


class DataFileError(ValueError):
    """Werkzeug-, Material- oder Maschinendatei ist fehlerhaft (Meldung auf Deutsch)."""


def default_data_dir() -> Path:
    """Ordner mit den mitgelieferten Vorgaben."""
    return Path(__file__).resolve().parent.parent / "data"


RESERVED_NAMES = {"con", "prn", "aux", "nul", *(f"{p}{i}" for p in ("com", "lpt")
                                               for i in range(1, 10))}
"""Namen, die Windows für Dateien und Ordner nicht erlaubt."""


def safe_file_name(text: str) -> str:
    """Eingetippter Name als Datei- bzw. Ordnername: ohne Zeichen, die Windows oder
    Linux nicht erlauben; leer, wenn nichts Brauchbares übrig bleibt."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", text)
    name = " ".join(name.split())[:80].strip(" .")
    return "" if name.split(".")[0].strip().lower() in RESERVED_NAMES else name


GEOMETRY_DIR = "geometrie"
"""Ordner mit STL-Körpern: maschinen/<name>/, fraeser/, spannmittel/."""
OLD_MACHINE_FILE = "machines/haas.json"
NEW_MACHINE_FILE = "machines/haase_al1290.json"


def _migrate_haas_machine(user_dir: Path) -> None:
    """Bis 0.9.16 hieß die HAASE-Maschine fälschlich „haas“ (Datei haas.json).

    Nie geänderte alte Vorgaben fallen weg (die neue Vorgabe wird danach
    kopiert); eigene Werte bleiben erhalten und ziehen in die neue Datei um.
    """
    old_path = user_dir / OLD_MACHINE_FILE
    new_path = user_dir / NEW_MACHINE_FILE
    if not old_path.exists():
        return
    try:
        data = json.loads(old_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(data, dict) or data.get("id") != "haas":
        return
    travel = data.get("travel", {})
    placeholder = data in LEGACY_FILES.get(OLD_MACHINE_FILE, []) or not (
        data.get("max_feed") or data.get("max_rpm")
        or (isinstance(travel, dict) and any(r != [0, 0] for r in travel.values())))
    if not placeholder and new_path.exists():
        return
    if not placeholder:
        data["id"] = "haase_al1290"
        if data.get("postprocessor") in ("haas.j2", "haas_alphacam.j2"):
            data["postprocessor"] = "haase_cncgraf.j2"
        write_json(new_path, data)
    old_path.unlink()


MACHINE_PARTS = ("machines", GEOMETRY_DIR)
"""Gehört zur Maschine und damit in den Maschinenordner."""


def ensure_user_data(user_dir: Path, defaults: Path | None = None,
                     machine_dir: Path | None = None) -> None:
    """Fehlende Vorgabedateien in den Benutzerordner kopieren (vorhandene bleiben).

    Maschinen und Geometrien kommen nach ``machine_dir``, wenn angegeben.
    """
    src = defaults or default_data_dir()
    machine_dir = machine_dir or user_dir
    _migrate_haas_machine(machine_dir)
    tools_existed = (user_dir / "tools").exists()
    geometry = [p for p in (src / GEOMETRY_DIR).rglob("*")
                if p.is_file() and p.suffix.lower() in (".json", ".stl", ".txt")]
    for path in sorted({*src.rglob("*.json"), *geometry}):
        rel = path.relative_to(src)
        target = (machine_dir if rel.parts[0] in MACHINE_PARTS else user_dir) / rel
        if target.exists():
            # Geometrien gehören dem Benutzer: nur nie geänderte alte Vorgaben
            # (LEGACY_FILES) werden ersetzt, STL-Dateien nie
            if path.suffix.lower() == ".json":
                _update_untouched(path, target, src)
            continue
        # Werkzeuge nur beim allerersten Start anlegen: gelöschte bleiben gelöscht
        if path.parent.name == "tools" and tools_existed:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


LEGACY_DEFAULTS: dict[str, dict[str, Any]] = {
    # M8: Format des Referenzprogramms (T1 D10, T2 D6, M08)
    "tools/T01.json": {"offset_number": 1, "coolant": "none"},
    "tools/T02.json": {"offset_number": 2, "coolant": "none"},
}
"""Werte früherer Vorgaben. Steht eine Benutzerdatei noch genau so da (also nie
geändert), wird sie durch die neue Vorgabe ersetzt."""


LEGACY_FILES: dict[str, list[dict[str, Any]]] = {
    # bis 0.9.3: Maschine nur als Platzhalter (alles 0); nur noch für die
    # Umstellung haas.json → haase_al1290.json (siehe _migrate_haas_machine)
    "machines/haas.json": [{
        "format_version": 1, "id": "haas", "name": "Haas (Modell eintragen)",
        "travel": {"x": [0, 0], "y": [0, 0], "z": [0, 0]},
        "max_rpm": 0, "max_feed": 0, "rapid_feed": 0,
        "tool_changer": {"slots": 0, "command": "T{n} M06"},
        "work_offsets": ["G54", "G55", "G56", "G57", "G58", "G59"], "safe_z": 50.0,
        "retract": "G53 G49 Z0.", "postprocessor": "haas_alphacam.j2", "arc_mode": "IJ",
        "decimals": 3, "program_number_digits": 5,
    }],
    # 0.9.17–0.9.20: ohne Startpunkt/Messpunkt aus der cncGraF-Sicherung
    "machines/haase_al1290.json": [{
        "format_version": 1, "id": "haase_al1290", "name": "HAASE AL1290 Profi",
        "travel": {"x": [0, 1270], "y": [0, 925], "z": [-124, 0]},
        "max_rpm": 0, "max_feed": 6000, "rapid_feed": 6000,
        "tool_changer": {"slots": 0, "command": "T{n} M06"},
        "work_offsets": ["G54", "G55", "G56", "G57", "G58", "G59"], "safe_z": 50.0,
        "retract": "G53 G49 Z0.", "postprocessor": "haase_cncgraf.j2", "arc_mode": "IJ",
        "decimals": 3, "program_number_digits": 5,
    }],
    "machines/haase_al1065.json": [{
        "format_version": 1, "id": "haase_al1065", "name": "HAASE AL1065 Profi",
        "travel": {"x": [0, 1055], "y": [0, 660], "z": [-124, 0]},
        "max_rpm": rpm, "max_feed": 6000, "rapid_feed": 6000,
        "tool_changer": {"slots": 0, "command": "T{n} M06"},
        "work_offsets": ["G54", "G55", "G56", "G57", "G58", "G59"], "safe_z": 50.0,
        "retract": "G53 G49 Z0.", "postprocessor": "haase_cncgraf.j2", "arc_mode": "IJ",
        "decimals": 3, "program_number_digits": 5, "model": "haase_al1065", **extra,
    } for rpm, extra in ((0, {}), (25000, {}), (25000, {"park": [840, 640, 124]}), (25000, {
        "park": [840, 640, 124], "tool_sensor": [984.86, 656.37], "tool_sensor_z": 0}))],
    # 0.9.18–0.9.21: AL1065 ohne Spindel/Spannzangenmutter bzw. ohne tisch_z
    "geometrie/maschinen/haase_al1065/aufbau.json": [
        {'format_version': 1,
         'name': 'HAASE AL1065 Profi',
         'faktor': 10,
         'drehung_z': 180,
         'teile': [{'datei': 'basis.stl', 'achse': '', 'farbe': '#5b6573'},
                   {'datei': 'x-achse.stl', 'achse': 'x', 'farbe': '#9aa5b4'},
                   {'datei': 'y-achse.stl', 'achse': 'y', 'farbe': '#d08c3c'},
                   {'datei': 'z-achse.stl', 'achse': 'z', 'farbe': '#c9ced6'},
                   {'datei': 'eurohals.stl', 'achse': 'z', 'farbe': '#e6e9ee'},
                   {'datei': 'spindel.stl', 'achse': 'z', 'farbe': '#2f3a46'},
                   {'datei': 'spannzangenmutter.stl', 'achse': 'z', 'farbe': '#d4d8de'}],
         'werkzeugspitze': [0, 0, 0.4],
         'werkstueck_nullpunkt': [0, 0],
         'hoehenraster': [0],
         'spindeln': ['spindel.stl']},
        {'format_version': 1,
         'name': 'HAASE AL1065 Profi',
         'faktor': 10,
         'drehung_z': 180,
         'teile': [{'datei': 'basis.stl', 'achse': '', 'farbe': '#5b6573'},
                   {'datei': 'x-achse.stl', 'achse': 'x', 'farbe': '#9aa5b4'},
                   {'datei': 'y-achse.stl', 'achse': 'y', 'farbe': '#d08c3c'},
                   {'datei': 'z-achse.stl', 'achse': 'z', 'farbe': '#c9ced6'},
                   {'datei': 'eurohals.stl', 'achse': 'z', 'farbe': '#e6e9ee'}],
         'werkzeugspitze': [0, 0, 24.8],
         'werkstueck_nullpunkt': [0, 0],
         'hoehenraster': [0],
         'spindeln': []},
    ],
    # bis 0.9.3: ohne Schaumstoff
    "materials.json": [{"format_version": 1, "materials": [
        {"name": "MDF", "cutting_speed": 350.0, "plunge_factor": 0.3},
        {"name": "Sperrholz", "cutting_speed": 300.0, "plunge_factor": 0.3},
        {"name": "Weichholz", "cutting_speed": 300.0, "plunge_factor": 0.3},
        {"name": "Hartholz", "cutting_speed": 250.0, "plunge_factor": 0.25},
        {"name": "Kunststoff (POM, PE)", "cutting_speed": 250.0, "plunge_factor": 0.3},
        {"name": "Aluminium", "cutting_speed": 150.0, "plunge_factor": 0.2},
    ]}],
}
"""Ganze Inhalte früherer Vorgabedateien: unverändert gebliebene werden ersetzt."""

LEGACY_HASHES: dict[str, list[str]] = {
    # bis 0.9.3: Vorlagen im Gleichlauf (jetzt Gegenlauf)
    "templates.json": ["1751ef0bdf8944b56d3fdef3413d546b9743149f8aa335e1aa98c86dac995941",
                       # bis 0.9.25: Taschen mit Helix (jetzt senkrecht eintauchen)
                       "03c1ce38e17e8a2a3ff3f9feca1e2138bd0bd1757a9c141d97a27dc60300ecaf"],
}
"""Wie :data:`LEGACY_FILES`, aber als SHA-256 des JSON-Inhalts (für große Dateien)."""


def json_hash(data: Any) -> str:
    """Prüfsumme eines JSON-Inhalts (unabhängig von Formatierung und Reihenfolge)."""
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()


def _update_untouched(default: Path, target: Path, src: Path) -> None:
    key = default.relative_to(src).as_posix()
    old = LEGACY_DEFAULTS.get(key)
    try:
        new = json.loads(default.read_text(encoding="utf-8"))
        current = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if ((old is not None and current == {**new, **old}) or current in LEGACY_FILES.get(key, [])
            or json_hash(current) in LEGACY_HASHES.get(key, [])):
        shutil.copyfile(default, target)


def check_version(data: Any, what: str) -> dict[str, Any]:
    """JSON-Objekt mit passender ``format_version``, sonst :class:`DataFileError`."""
    if not isinstance(data, dict) or not isinstance(data.get("format_version"), int):
        raise DataFileError(f"{what}: format_version fehlt.")
    if data["format_version"] > FORMAT_VERSION:
        raise DataFileError(
            f"{what}: Formatversion {data['format_version']} ist zu neu für dieses Programm."
        )
    return data


def read_json(path: Path) -> Any:
    """JSON-Datei lesen; Syntaxfehler als :class:`DataFileError` mit Zeilennummer."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DataFileError(
            f"{path.name}: kein gültiges JSON ({exc.msg}, Zeile {exc.lineno})."
        ) from None


def write_json(path: Path, data: dict[str, Any]) -> None:
    """JSON-Datei sicher schreiben: erst Hilfsdatei, dann umbenennen."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
