"""Maschinenordner des PCs: Übernahme aus dem Benutzerordner, mehrere Benutzer."""

import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from lightchip.cam.datafiles import ensure_user_data
from lightchip.cam.machine import load_machine, load_machines, save_machine
from lightchip.cam.machine_folder import default_machine_dir, prepare, take_over
from lightchip.cam.machine_model import list_models

MODELS = Path("geometrie") / "maschinen"


def _user(folder: Path, feed: float, extra: bytes = b"") -> Path:
    """Benutzerordner wie bis 0.9.32, mit geänderter Maschine und eigenem Modell."""
    ensure_user_data(folder)
    m = load_machine(folder / "machines" / "haase_al1290.json")
    save_machine(folder / "machines", replace(m, max_feed=feed, model="Eigene"))
    own = folder / MODELS / "Eigene"
    own.mkdir()
    for path in (folder / MODELS / "haase_al1065").iterdir():
        (own / path.name).write_bytes(path.read_bytes())
    (own / "LIESMICH.txt").write_bytes(extra)
    return folder


def test_machines_move_to_the_pc_folder_once(tmp_path: Path) -> None:
    user, pc = _user(tmp_path / "anna", 1111), tmp_path / "pc"
    take_over(user, pc)
    ensure_user_data(user, machine_dir=pc)
    machines, errors = load_machines(pc / "machines")
    assert not errors and set(machines) == {"haase_al1065", "haase_al1290"}
    assert machines["haase_al1290"].max_feed == 1111
    assert list_models(pc / MODELS) == ["Eigene", "haase_al1065"]
    assert load_machine(user / "machines" / "haase_al1290.json").max_feed == 1111  # Sicherung
    # Spätere Änderungen und gelöschte Maschinen kommen nicht aus der Sicherung zurück
    save_machine(pc / "machines", replace(machines["haase_al1290"], max_feed=2222))
    take_over(user, pc)
    assert load_machine(pc / "machines" / "haase_al1290.json").max_feed == 2222
    assert len(load_machines(pc / "machines")[0]) == 2


def test_second_user_never_overwrites_the_first(tmp_path: Path) -> None:
    pc = tmp_path / "pc"
    take_over(_user(tmp_path / "anna", 1111), pc)
    take_over(_user(tmp_path / "bert", 2222, b"anders"), pc)
    take_over(_user(tmp_path / "carl", 1111), pc)  # wie Anna: nichts Neues
    machines, _ = load_machines(pc / "machines")
    assert set(machines) == {"haase_al1290", "haase_al1290 2"}
    first, second = machines["haase_al1290"], machines["haase_al1290 2"]
    assert (first.max_feed, first.model) == (1111, "Eigene")
    assert (second.max_feed, second.model) == (2222, "Eigene 2")
    assert second.name == first.name + " 2"
    assert (pc / MODELS / "Eigene 2" / "LIESMICH.txt").read_bytes() == b"anders"
    assert (pc / MODELS / "Eigene" / "LIESMICH.txt").read_bytes() == b""


def test_unreadable_machine_is_kept(tmp_path: Path) -> None:
    user = _user(tmp_path / "anna", 1111)
    (user / "machines" / "kaputt.json").write_text("{", encoding="utf-8")
    take_over(user, tmp_path / "pc")
    assert (tmp_path / "pc" / "machines" / "kaputt.json").read_text(encoding="utf-8") == "{"


def test_folder_that_cannot_be_used(tmp_path: Path) -> None:
    file = tmp_path / "datei"
    file.write_text("", encoding="utf-8")
    assert not prepare(file) and not prepare(file / "darunter")
    assert prepare(tmp_path / "neu") and prepare(tmp_path / "neu")
    assert list((tmp_path / "neu").iterdir()) == []


def test_place_per_system(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "ProgramData"))
    monkeypatch.setattr(sys, "platform", "linux")
    assert default_machine_dir(tmp_path) == tmp_path
    monkeypatch.setattr(sys, "platform", "win32")
    assert default_machine_dir(tmp_path) == tmp_path / "ProgramData" / "Lightchip"


@pytest.mark.skipif(sys.platform != "win32", reason="Rechte nur unter Windows")
def test_all_users_may_change_machines(tmp_path: Path) -> None:
    folder = tmp_path / "pc"
    assert prepare(folder)
    (folder / "machines").mkdir()
    file = folder / "machines" / "m.json"
    file.write_text("{}", encoding="utf-8")
    command = ("(Get-Acl -LiteralPath $env:DATEI).Access | Where-Object { "
               "$_.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value"
               " -eq 'S-1-5-32-545' } | ForEach-Object { $_.FileSystemRights }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", command], check=True,
                         capture_output=True, text=True, env={**os.environ, "DATEI": str(file)})
    assert "Modify" in out.stdout
