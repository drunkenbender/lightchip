"""Maschine bauen, Maschine speichern unter, leere Eingabezeile."""

import json
import struct
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QDialogButtonBox, QFileDialog, QMessageBox
from pytestqt.qtbot import QtBot

from lightchip.cam.datafiles import DataFileError, default_data_dir, safe_file_name
from lightchip.cam.machine import load_machine
from lightchip.cam.machine_model import PartFile, Plan, build_model, load_model, read_plan
from lightchip.ui.dialogs.build_machine_dialog import BuildMachineDialog
from lightchip.ui.dialogs.machine_dialog import MachineDialog
from lightchip.ui.main_window import MainWindow
from lightchip.ui.solid_view import box_mesh

AL1065 = default_data_dir() / "geometrie" / "maschinen" / "haase_al1065"
Box = tuple[tuple[float, float, float], tuple[float, float, float]]
BOXES: dict[str, Box] = {
    "frame": ((-50, -50, -100), (1000, 600, 0)),
    "x": ((-60, -60, 0), (60, 600, 300)),
    "y": ((-50, -50, 100), (50, 50, 300)),
    "z": ((-40, -40, 50), (40, 40, 250)),
    "spindle": ((-30, -30, 5), (30, 30, 200)),
    "sensor": ((880, 480, 0), (920, 520, 20)),
}


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> MainWindow:
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    w.ask_before_close = False
    qtbot.addWidget(w)
    return w


@pytest.fixture
def stls(tmp_path: Path) -> dict[str, Path]:
    """Sechs Quader als STL-Dateien, je Baugruppe einer."""
    out = {}
    folder = tmp_path / "Eigene Dateien"
    folder.mkdir()
    for key, box in BOXES.items():
        tris = box_mesh([box])[:, :3].reshape(-1, 3, 3)
        data = bytes(80) + struct.pack("<I", len(tris)) + b"".join(
            struct.pack("<12fH", 0, 0, 0, *t.flatten(), 0) for t in tris)
        out[key] = folder / f"Teil {key}.stl"
        out[key].write_bytes(data)
    return out


def _messages(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    seen: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text: seen.append(text))
    return seen


def test_safe_file_name() -> None:
    assert safe_file_name(" Fräse: groß/neu. ") == "Fräse groß neu"
    assert safe_file_name("..") == "" and safe_file_name("con") == "" == safe_file_name("?")


def test_build_model_places_all_parts(tmp_path: Path, stls: dict[str, Path]) -> None:
    plan = Plan(tuple(PartFile(k, p) for k, p in stls.items()))
    folder = build_model(tmp_path / "modelle", "Meine Fräse", plan)
    m = load_model(folder)
    assert [p.axis for p in m.parts] == ["", "x", "y", "z", "z", ""]
    assert m.tip == (0.0, 0.0, 5.0)  # Unterkante der Spindel
    zero = (0.0, 0.0, 100.0)
    # Fräser fährt von oben auf den Sensor (Oberkante 20): Spitze 5 + Z − 40
    assert m.collisions((900, 500, 55.5), zero, stickout=40) == []
    assert ("Fräser", "Werkzeugsensor") in m.collisions((900, 500, 54), zero, stickout=40)
    assert m.collisions((700, 500, 54), zero, stickout=40) == []
    # Alte Fassung lesen, ein Teil tauschen, unter demselben Namen ersetzen
    again = read_plan(folder)
    assert [f.role for f in again.files] == list(BOXES)
    build_model(tmp_path / "modelle", "Meine Fräse", Plan(again.files[1:]))
    assert [p.axis for p in load_model(folder).parts] == ["x", "y", "z", "z", ""]
    with pytest.raises(DataFileError):
        build_model(tmp_path / "modelle", "leer", Plan())


def test_shipped_model_rebuilds_identically(tmp_path: Path) -> None:
    plan = read_plan(AL1065)
    assert [f.role for f in plan.files] == ["frame", "x", "y", "z", *["spindle"] * 3]
    a, b = load_model(AL1065), load_model(build_model(tmp_path, "kopie", plan))
    assert b.tip == pytest.approx(a.tip, abs=0.01) and b.table_z == a.table_z
    assert sorted((p.axis, len(p.mesh), p.color) for p in a.parts) == sorted(
        (p.axis, len(p.mesh), p.color) for p in b.parts)


def test_build_dialog(window: MainWindow, qtbot: QtBot, stls: dict[str, Path],
                      monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    seen = _messages(monkeypatch)
    dlg = BuildMachineDialog(window.store, "", "Werkstatt", window)
    qtbot.addWidget(dlg)
    ok = dlg.buttons.button(QDialogButtonBox.StandardButton.Ok)
    assert dlg.name.text() == "Werkstatt" and not ok.isEnabled()
    for key, path in stls.items():
        dlg.set_files(key, [path])
    assert ok.isEnabled() and dlg.warning.text() == ""
    assert "1060 × 660 × 400" in dlg.info.text() and "X 900,0" in dlg.info.text()
    dlg.rotation.setCurrentIndex(dlg.rotation.findData(180.0))
    assert "Drehung" in dlg.warning.text()
    dlg.rotation.setCurrentIndex(0)
    bad = tmp_path / "kaputt.stl"
    bad.write_bytes(b"solid nichts")
    dlg.set_files("x", [bad])
    assert seen and dlg.files["x"][0].path == stls["x"]  # Meldung, altes Teil bleibt
    dlg.name.setText("HAASE_al1065")
    dlg.build()
    assert dlg.built == "" and "mitgeliefert" in seen[-1]
    dlg.name.setText("Werkstatt")
    dlg.build()
    assert dlg.built == "Werkstatt"
    # Gleicher Name: erst fragen
    again = BuildMachineDialog(window.store, "Werkstatt", "x", window)
    qtbot.addWidget(again)
    assert again.name.text() == "Werkstatt" and again.files["sensor"]
    asked: list[str] = []
    monkeypatch.setattr(again, "ask_replace", lambda name: bool(asked.append(name)))
    again.build()
    assert asked == ["Werkstatt"] and again.built == ""


def test_built_model_is_shown_and_sensor_filled(window: MainWindow, qtbot: QtBot,
                                                stls: dict[str, Path]) -> None:
    build = BuildMachineDialog(window.store, "", "Neu", window)
    qtbot.addWidget(build)
    for key, path in stls.items():
        build.set_files(key, [path])
    build.build()
    page = window.project_page
    dlg = MachineDialog(page.machine(), window, [], window.store)
    qtbot.addWidget(dlg)
    dlg.sensor_x.setValue(0)
    dlg.sensor_y.setValue(0)
    dlg.use_model(build)
    page.finish_edit(dlg, True)
    assert page.machine().model == "Neu" and page.machine().tool_sensor == (900.0, 500.0)
    assert window.machine_model is not None and len(window.machine_model.parts) == 6
    # Messen hält auf dem Sensor an, nicht erst am Tisch
    z = window._probe_point(page.machine())[2]
    assert z > page.machine().tool_sensor_z
    assert window.collision_message((900.0, 500.0, z)) == ""
    assert "Werkzeugsensor" in window.collision_message((900.0, 500.0, z - 1))


def test_save_as_never_overwrites(window: MainWindow, qtbot: QtBot,
                                  monkeypatch: pytest.MonkeyPatch) -> None:
    seen = _messages(monkeypatch)
    page = window.project_page
    before = (window.store.machines_dir / "haase_al1290.json").read_bytes()
    old = page.machine()
    dlg = MachineDialog(old, window, [], window.store)
    qtbot.addWidget(dlg)
    names = iter(["haase_AL1065", "haas", "a/b:", "unbenutzt"])
    monkeypatch.setattr(dlg, "ask_file_name", lambda _s: next(names))
    dlg.max_feed.setValue(4321)
    dlg.save_as()
    assert len(seen) == 2 and dlg.saved_as == "a b"
    page.finish_edit(dlg, True)
    new = load_machine(window.store.machines_dir / "a b.json")
    assert new.id == new.name == "a b" and new.max_feed == 4321
    assert new.tool_sensor_z == old.tool_sensor_z
    assert window.project.machine == "a b" == page.machine_combo.currentData()
    assert (window.store.machines_dir / "haase_al1290.json").read_bytes() == before
    window.store.reload()
    assert {"a b", "haase_al1065", "haase_al1290"} <= set(window.store.machines)


def test_input_line_is_empty_without_command(window: MainWindow) -> None:
    page = window.draw_page
    page.start_tool("line_2p")
    assert page.prompt_label.text() and page.input.placeholderText()
    page.escape()
    assert page.prompt_label.text() == "" == page.input.placeholderText()
    page.pick_rel_zero()
    assert page.prompt_label.text()


def test_model_file_names_roles(tmp_path: Path, stls: dict[str, Path]) -> None:
    plan = Plan((PartFile("spindle", stls["spindle"]), PartFile("spindle", stls["z"])))
    data = json.loads((build_model(tmp_path, "m", plan) / "aufbau.json").read_text("utf-8"))
    assert [t["datei"] for t in data["teile"]] == ["spindel.stl", "spindel-2.stl"]


def _cancelled(window: MainWindow, qtbot: QtBot, stls: dict[str, Path]) -> MachineDialog:
    """„Maschine bauen“ mit OK, das Fenster „Maschine“ danach abgebrochen."""
    build = BuildMachineDialog(window.store, "", "Neu", window)
    qtbot.addWidget(build)
    for key, path in stls.items():
        build.set_files(key, [path])
    build.build()
    page = window.project_page
    page.save_machine(replace(page.machine(), tool_sensor=(0.0, 0.0)))
    dlg = MachineDialog(page.machine(), window, [], window.store)
    qtbot.addWidget(dlg)
    dlg.max_feed.setValue(4321)
    dlg.use_model(build)
    return dlg


@pytest.mark.parametrize("use", [True, False])
def test_built_model_is_offered_after_cancel(
        window: MainWindow, qtbot: QtBot, stls: dict[str, Path],
        monkeypatch: pytest.MonkeyPatch, use: bool) -> None:
    dlg = _cancelled(window, qtbot, stls)
    page = window.project_page
    asked: list[str] = []
    monkeypatch.setattr(page, "ask_use_model", lambda m: bool(asked.append(m)) or use)
    before = page.machine()
    page.finish_edit(dlg, False)
    assert asked == ["Neu"] and page.machine().max_feed == before.max_feed != 4321
    assert page.machine().model == ("Neu" if use else before.model)
    assert page.machine().tool_sensor == ((900.0, 500.0) if use else (0.0, 0.0))
    assert (window.machine_model is not None) is use


def test_machine_is_still_there_after_restart(window: MainWindow, qtbot: QtBot,
                                              tmp_path: Path) -> None:
    page = window.project_page
    page.machine_combo.setCurrentIndex(page.machine_combo.findData("haase_al1065"))
    page._machine_chosen()
    window.set_machine_visible(True)
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window._settings.sync()
    again = MainWindow(settings, data_dir=tmp_path / "daten")
    again.ask_before_close = False
    qtbot.addWidget(again)
    assert again.project.machine == "haase_al1065"
    assert again.machine_model is not None and again.machine_visible_action.isChecked()
    assert again.tabs.currentIndex() == MainWindow(
        QSettings(str(tmp_path / "leer.ini"), QSettings.Format.IniFormat),
        data_dir=tmp_path / "daten").tabs.currentIndex()  # Startseite bleibt
    assert not again.is_modified()
    again.new_project()
    assert again.project.machine == "haase_al1065" and again.machine_model is not None
    again.set_machine_visible(False)
    again.new_project()
    assert again.machine_model is None


def test_single_part_in_another_unit(window: MainWindow, qtbot: QtBot, stls: dict[str, Path],
                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """Teil in mm in ein Modell tauschen, dessen übrige Dateien in cm gezeichnet sind."""
    dlg = BuildMachineDialog(window.store, "haase_al1065", "Neu", window)
    qtbot.addWidget(dlg)
    assert dlg.unit.currentText() == "Zentimeter"
    asked: list[str] = []
    monkeypatch.setattr(dlg, "ask_unit", lambda q: bool(asked.append(q)) or True)
    dlg.set_files("x", [stls["x"]])
    assert len(asked) == 1 and "Millimeter" in asked[0]
    assert dlg.shown["x"].text() == "Teil x.stl (Millimeter)" and "⚠ X" not in dlg.warning.text()
    dlg.build()
    folder = window.store.models_dir / dlg.built
    part = next(p for p in load_model(folder).parts if p.role == "x")
    assert part.box[1][2] - part.box[0][2] == pytest.approx(300)
    assert [f.factor for f in read_plan(folder).files if f.role in ("frame", "x")] == [None, 1.0]
    # Ablehnen: Einheit bleibt, aber das Teil ist auffällig groß
    monkeypatch.setattr(dlg, "ask_unit", lambda _q: False)
    dlg.set_files("x", [stls["x"]])
    assert "X-Achse ist größer" in dlg.warning.text()


def test_file_dialog_starts_in_parts_folder(window: MainWindow, qtbot: QtBot,
                                            monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []
    monkeypatch.setattr(QFileDialog, "getOpenFileNames",
                        lambda _p, _t, folder, _f: (seen.append(folder), ([], ""))[1])
    dlg = BuildMachineDialog(window.store, "", "Neu", window)
    qtbot.addWidget(dlg)
    dlg.choose("x")
    assert Path(seen[0]) == window.store.parts_dir and window.store.parts_dir.is_dir()
    assert window.store.parts_dir.name == "Maschinenbauteile"
