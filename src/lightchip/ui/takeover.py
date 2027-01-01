"""Einstellungen und Benutzerordner aus der Zeit übernehmen, als das Programm OpenMill hieß.

Bis 0.9.31 lagen sie unter dem alten Namen. Beim ersten Start werden sie unter
den neuen Namen kopiert; die alten bleiben unverändert als Sicherung stehen.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSettings, QStandardPaths

from lightchip import APP_NAME, OLD_DATA_NAME


def take_over_old_data() -> None:
    """Beim Programmstart aufrufen; tut nichts, wenn schon alles übernommen ist."""
    base = Path(QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.GenericDataLocation))
    copy_folder(base / OLD_DATA_NAME, base / APP_NAME)
    copy_settings(QSettings(OLD_DATA_NAME, OLD_DATA_NAME), QSettings(APP_NAME, APP_NAME),
                  base / OLD_DATA_NAME, base / APP_NAME)


def copy_folder(old: Path, new: Path) -> bool:
    """Ordner vollständig kopieren oder gar nicht; True = kopiert."""
    if new.exists() or not old.is_dir():
        return False
    part = new.with_name(new.name + ".kopie")  # erst fertig umbenennen: nie ein halber Ordner
    try:
        if part.exists():
            shutil.rmtree(part)
        shutil.copytree(old, part)
        part.rename(new)
    except (OSError, shutil.Error):
        shutil.rmtree(part, ignore_errors=True)
        return False
    return True


def copy_settings(old: QSettings, new: QSettings, old_dir: Path, new_dir: Path) -> bool:
    """Alle Werte kopieren, wenn es unter dem neuen Namen noch keine gibt; True = kopiert."""
    old.setFallbacksEnabled(False)
    new.setFallbacksEnabled(False)
    if new.allKeys() or not old.allKeys():
        return False
    for key in old.allKeys():
        new.setValue(key, _moved(old.value(key), old_dir, new_dir))
    new.sync()
    return new.status() == QSettings.Status.NoError


def _moved(value: Any, old_dir: Path, new_dir: Path) -> Any:
    """Pfade im alten Benutzerordner (zuletzt benutzt, Startordner) zeigen auf den neuen."""
    if isinstance(value, list):
        return [_moved(v, old_dir, new_dir) for v in value]
    if isinstance(value, str) and new_dir.is_dir():
        path = Path(value)
        if path.is_absolute() and path.is_relative_to(old_dir):
            return str(new_dir / path.relative_to(old_dir))
    return value
