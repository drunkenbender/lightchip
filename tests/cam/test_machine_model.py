"""3D-Modell der Maschine aus STL-Baugruppen."""

import json
import struct
from pathlib import Path

import numpy as np
import pytest

from lightchip.cam.datafiles import DataFileError, default_data_dir, ensure_user_data
from lightchip.cam.machine import load_machine
from lightchip.cam.machine_model import list_models, load_model, read_stl

AL1065 = default_data_dir() / "geometrie" / "maschinen" / "haase_al1065"


def _binary_stl(path: Path, tris: list[tuple[tuple[float, float, float], ...]]) -> None:
    data = bytearray(80) + struct.pack("<I", len(tris))
    for t in tris:
        data += struct.pack("<3f", 0, 0, 0)
        for v in t:
            data += struct.pack("<3f", *v)
        data += b"\0\0"
    path.write_bytes(bytes(data))


def test_read_binary_and_ascii_stl(tmp_path: Path) -> None:
    tri = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    _binary_stl(tmp_path / "a.stl", [tri])
    mesh = read_stl(tmp_path / "a.stl")
    assert mesh.shape == (3, 6) and np.allclose(mesh[0, 3:], (0, 0, 1))
    (tmp_path / "b.stl").write_text(
        "solid t\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\n"
        "vertex 0 1 0\nendloop\nendfacet\nendsolid t\n", encoding="ascii")
    assert np.allclose(read_stl(tmp_path / "b.stl"), mesh)
    (tmp_path / "c.stl").write_bytes(b"kaputt")
    with pytest.raises(DataFileError):
        read_stl(tmp_path / "c.stl")


def test_shipped_al1065_model() -> None:
    m = load_model(AL1065)
    assert [p.axis for p in m.parts] == ["", "x", "y", "z", "z", "z", "z"]
    assert m.tip == (0.0, 0.0, 0.4)  # Unterkante Spannzangenmutter (wie real)
    lo, hi = m.bounds()
    # cm → mm und um 180° gedreht: Tisch in +X/+Y
    assert hi[0] > 1100 and hi[1] > 600 and lo[0] > -100 and lo[1] > -150
    off = m.offsets((100.0, 50.0, m.tip[2] + 30.0))
    assert off["x"] == (100.0, 0.0, 0.0) and off["y"] == (100.0, 50.0, 0.0)
    assert off["z"] == pytest.approx((100.0, 50.0, 30.0))
    assert m.offsets(None)["z"] == (0.0, 0.0, 0.0)


def test_al1065_machine_profile() -> None:
    m = load_machine(default_data_dir() / "machines" / "haase_al1065.json")
    assert m.travel_x == (0, 1055) and m.travel_y == (0, 660) and m.max_rpm == 25000
    assert m.model == "haase_al1065"


def test_geometry_folder_is_copied_and_never_overwritten(tmp_path: Path) -> None:
    ensure_user_data(tmp_path)
    folder = tmp_path / "geometrie" / "maschinen" / "haase_al1065"
    assert list_models(tmp_path / "geometrie" / "maschinen") == ["haase_al1065"]
    assert (tmp_path / "geometrie" / "fraeser").is_dir()
    assert (tmp_path / "geometrie" / "spannmittel").is_dir()
    own = json.loads((folder / "aufbau.json").read_text(encoding="utf-8"))
    own["faktor"] = 1
    (folder / "aufbau.json").write_text(json.dumps(own), encoding="utf-8")
    (folder / "basis.stl").write_bytes(b"eigene")
    ensure_user_data(tmp_path)
    assert json.loads((folder / "aufbau.json").read_text(encoding="utf-8"))["faktor"] == 1
    assert (folder / "basis.stl").read_bytes() == b"eigene"


def test_bad_model_file(tmp_path: Path) -> None:
    (tmp_path / "aufbau.json").write_text(json.dumps(
        {"format_version": 1, "teile": [{"datei": "fehlt.stl", "achse": "x"}]}), "utf-8")
    with pytest.raises(DataFileError):
        load_model(tmp_path)


def test_untouched_old_al1065_aufbau_gets_spindle(tmp_path: Path) -> None:
    from lightchip.cam.datafiles import LEGACY_FILES

    ensure_user_data(tmp_path)
    target = tmp_path / "geometrie" / "maschinen" / "haase_al1065" / "aufbau.json"
    old = LEGACY_FILES["geometrie/maschinen/haase_al1065/aufbau.json"][0]
    target.write_text(json.dumps(old), encoding="utf-8")
    ensure_user_data(tmp_path)
    files = [t["datei"] for t in json.loads(target.read_text(encoding="utf-8"))["teile"]]
    assert "spindel.stl" in files and "spannzangenmutter.stl" in files


def test_collisions_with_table_and_fixtures() -> None:
    m = load_model(AL1065)
    assert m.table_z == pytest.approx(0.1)
    zero = (0.0, 0.0, 120.0)
    # oben: nichts stößt an
    assert m.collisions((500.0, 300.0, 124.0), zero, stickout=85.0, radius=5.0) == []
    # Z 0 mit 85 mm Fräser: Fräser im Tisch (wie an der echten Maschine)
    hits = m.collisions((500.0, 300.0, 0.0), zero, stickout=85.0, radius=5.0)
    assert ("Fräser", "Tisch") in hits
    assert not any(part == "spannzangenmutter.stl" for part, _ in hits)  # 0,3 mm Luft
    # ohne Werkzeug unter Z 0: Mutter im Tisch
    hits = m.collisions((500.0, 300.0, -1.0), zero)
    assert ("spannzangenmutter.stl", "Tisch") in hits
    # Spannmittel: Quader unter der Werkzeugspitze
    box = ((90.0, 90.0, -40.0), (110.0, 110.0, 5.0))
    pos = m.work_to_machine((100.0, 100.0, 2.0), zero)
    assert ("Fräser", "Vise") in m.collisions(pos, zero, 85.0, 5.0, [("Vise", box)])
    pos = m.work_to_machine((200.0, 100.0, 2.0), zero)
    assert m.collisions(pos, zero, 85.0, 5.0, [("Vise", box)]) == []
