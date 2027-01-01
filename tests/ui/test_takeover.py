"""Umstieg von OpenMill (bis 0.9.31): Ordner, Einstellungen und alte Projekte."""

from pathlib import Path

import pytest
from PySide6.QtCore import QByteArray, QSettings, QStandardPaths
from pytestqt.qtbot import QtBot

from lightchip.ui import takeover
from lightchip.ui.data_store import default_user_dir
from lightchip.ui.main_window import MainWindow
from lightchip.ui.takeover import copy_folder, copy_settings

OLD_PROJECT = Path(__file__).resolve().parents[1] / "fixtures" / "beispiel.omp"


def ini(path: Path) -> QSettings:
    return QSettings(str(path), QSettings.Format.IniFormat)


def old_folder(tmp_path: Path) -> Path:
    old = tmp_path / "OpenMill"
    (old / "tools").mkdir(parents=True)
    (old / "tools" / "T77.json").write_text("eigenes", encoding="utf-8")
    return old


def test_folder_is_copied_once_and_old_one_stays(tmp_path: Path) -> None:
    old, new = old_folder(tmp_path), tmp_path / "Lightchip"
    assert copy_folder(old, new)
    assert (new / "tools" / "T77.json").read_text(encoding="utf-8") == "eigenes"
    assert (old / "tools" / "T77.json").exists()
    (new / "tools" / "T77.json").write_text("geändert", encoding="utf-8")
    assert not copy_folder(old, new)
    assert (new / "tools" / "T77.json").read_text(encoding="utf-8") == "geändert"


def test_failed_copy_leaves_nothing_half_done(tmp_path: Path, monkeypatch: pytest.MonkeyPatch
                                              ) -> None:
    old, new = old_folder(tmp_path), tmp_path / "Lightchip"

    def fail(src: Path, dst: Path) -> None:
        dst.mkdir()
        raise OSError("voll")

    monkeypatch.setattr(takeover.shutil, "copytree", fail)
    assert not copy_folder(old, new)
    assert [p.name for p in tmp_path.iterdir()] == ["OpenMill"]
    # Das Programm arbeitet dann mit dem alten Ordner weiter
    monkeypatch.setattr(QStandardPaths, "writableLocation", lambda _loc: str(tmp_path))
    assert default_user_dir() == old
    new.mkdir()
    assert default_user_dir() == new


def test_settings_are_copied_and_paths_follow(tmp_path: Path) -> None:
    old_dir, new_dir = tmp_path / "OpenMill", tmp_path / "Lightchip"
    new_dir.mkdir()
    old, new = ini(tmp_path / "alt.ini"), ini(tmp_path / "neu.ini")
    old.setValue("fenster/geometrie", QByteArray(b"\x00\x01"))
    old.setValue("ansicht/hell", "light")
    old.setValue("zuletzt", [str(old_dir / "v" / "a.omp"), str(tmp_path / "b.omp")])
    assert copy_settings(old, new, old_dir, new_dir)
    assert new.value("fenster/geometrie") == QByteArray(b"\x00\x01")
    assert new.value("ansicht/hell") == "light"
    assert new.value("zuletzt") == [str(new_dir / "v" / "a.omp"), str(tmp_path / "b.omp")]
    old.setValue("ansicht/hell", "dark")
    assert not copy_settings(old, new, old_dir, new_dir)
    assert new.value("ansicht/hell") == "light"


def test_old_project_opens_and_saves_in_place(qtbot: QtBot, tmp_path: Path) -> None:
    path = tmp_path / "teil.omp"
    path.write_bytes(OLD_PROJECT.read_bytes())
    window = MainWindow(ini(tmp_path / "s.ini"), data_dir=tmp_path / "daten")
    qtbot.addWidget(window)
    window.ask_before_close = False
    assert window.load(path)
    assert window.save()
    assert window.path == path
    assert not (tmp_path / "teil.lightchip").exists()
