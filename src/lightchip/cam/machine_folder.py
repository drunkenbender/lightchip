"""Gemeinsamer Maschinenordner dieses PCs.

Maschinen, 3D-Modelle und eigene Bauteile gehören zum PC und nicht zum Benutzer:
Unter Windows liegen sie in ``%PROGRAMDATA%\\Lightchip``. Dieser Ordner wandert
weder mit einem servergespeicherten Profil noch mit OneDrive auf andere PCs, und
alle Benutzer des PCs arbeiten mit denselben Maschinen. Unter Linux bleibt es beim
Benutzerordner.

Der Ordner enthält nur Daten (JSON, STL). Programme oder Vorlagen mit Code werden
von dort nie geladen, weil jeder Benutzer des PCs hineinschreiben darf.
"""

from __future__ import annotations

import filecmp
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from lightchip import APP_NAME
from lightchip.cam.datafiles import (
    FORMAT_VERSION,
    GEOMETRY_DIR,
    DataFileError,
    default_data_dir,
    ensure_user_data,
    write_json,
)
from lightchip.cam.machine import Machine, load_machine, save_machine

PARTS_DIR = "Maschinenbauteile"
"""Ablage für eigene STL-Dateien, aus denen Maschinen gebaut werden."""
MARKER = "maschinen_uebernommen.json"
"""Steht im Benutzerordner, sobald dessen Maschinen übernommen sind."""
USERS = "*S-1-5-32-545"
"""Gruppe „Benutzer“, unabhängig von der Sprache von Windows."""


def default_machine_dir(user_dir: Path) -> Path:
    """Maschinenordner dieses PCs (Linux: der Benutzerordner)."""
    if sys.platform != "win32":
        return user_dir
    return Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData") / APP_NAME


def prepare(folder: Path) -> bool:
    """Ordner anlegen und für alle Benutzer freigeben; False = nicht beschreibbar.

    Das macht das Programm beim ersten Start ohne erhöhte Rechte und nicht das
    Setup: So kann ein untergeschobener Verweis an dieser Stelle keinen fremden
    Ordner für alle Benutzer öffnen.
    """
    try:
        folder.mkdir(parents=True)
    except FileExistsError:
        pass
    except OSError:
        return False
    else:
        _share(folder)
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def _share(folder: Path) -> None:
    """Gerade angelegten Ordner für alle Benutzer änderbar machen (nur Windows)."""
    if sys.platform != "win32":
        return
    tool = Path(os.environ.get("SYSTEMROOT") or r"C:\Windows") / "System32" / "icacls.exe"
    try:
        subprocess.run([str(tool), str(folder), "/grant", f"{USERS}:(OI)(CI)M"], check=False,
                       capture_output=True, timeout=20,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return  # dann darf nur ändern, wer die Datei angelegt hat


def take_over(user_dir: Path, folder: Path) -> None:
    """Maschinen und Modelle einmalig aus dem Benutzerordner kopieren (bis 0.9.32 dort).

    Die alten Dateien bleiben stehen. Vorhandenes im Maschinenordner wird nie
    überschrieben: Hat ein zweiter Benutzer andere Werte, kommen sie als eigene
    Maschine mit einer Nummer am Namen dazu.
    """
    marker = user_dir / MARKER
    if folder == user_dir or not (user_dir / "machines").is_dir():
        return
    if marker.exists() and (folder / "machines").is_dir():
        return
    ensure_user_data(user_dir)  # alte Vorgaben erst auf den heutigen Stand bringen
    shipped = default_data_dir()
    renamed: dict[str, str] = {}
    models = Path(GEOMETRY_DIR) / "maschinen"
    for source in _children(user_dir / models):
        if not source.is_dir() or _same_tree(source, shipped / models / source.name):
            continue
        target = folder / models / source.name
        if target.exists():
            if _same_tree(source, target):
                continue
            target = _free(target)
            renamed[source.name] = target.name
        _copy_tree(source, target)
    for kind in ("fraeser", "spannmittel"):
        for source in _children(user_dir / GEOMETRY_DIR / kind):
            target = folder / GEOMETRY_DIR / kind / source.name
            if source.is_file() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
    for source in _children(user_dir / "machines"):
        machine = _machine(source)
        target = folder / "machines" / source.name
        if machine is None and source.suffix.lower() == ".json" and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)  # unlesbar: wird wie bisher gemeldet
        if machine is None or machine == _machine(shipped / "machines" / source.name):
            continue
        machine = replace(machine, model=renamed.get(machine.model, machine.model))
        target = folder / "machines" / f"{machine.id}.json"
        if target.exists():
            if machine == _machine(target):
                continue
            target = _free(target)
            number = target.stem.rsplit(" ", 1)[-1]
            machine = replace(machine, id=target.stem, name=f"{machine.name} {number}")
        save_machine(target.parent, machine)
    (folder / "machines").mkdir(parents=True, exist_ok=True)
    write_json(marker, {"format_version": FORMAT_VERSION, "ordner": str(folder)})


def _children(folder: Path) -> list[Path]:
    return sorted(folder.iterdir()) if folder.is_dir() else []


def _machine(path: Path) -> Machine | None:
    try:
        return load_machine(path) if path.suffix.lower() == ".json" else None
    except (OSError, DataFileError):
        return None


def _free(path: Path) -> Path:
    """Noch freier Name daneben: „Name 2“, „Name 3“ …"""
    k = 2
    while (free := path.with_name(f"{path.stem} {k}{path.suffix}")).exists():
        k += 1
    return free


def _same_tree(a: Path, b: Path) -> bool:
    """Gleiche Dateien mit gleichem Inhalt (Modellordner haben keine Unterordner)?"""
    if not a.is_dir() or not b.is_dir():
        return False
    names = {p.name for p in a.iterdir()}
    if names != {p.name for p in b.iterdir()}:
        return False
    return filecmp.cmpfiles(a, b, names, shallow=False)[1:] == ([], [])


def _copy_tree(source: Path, target: Path) -> None:
    """Ordner vollständig kopieren oder gar nicht (Rechte kommen vom Zielordner)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = Path(tempfile.mkdtemp(prefix=".kopie-", dir=target.parent))
    try:
        copy = part / target.name
        shutil.copytree(source, copy, copy_function=shutil.copyfile)
        copy.rename(target)
    finally:
        shutil.rmtree(part, ignore_errors=True)
