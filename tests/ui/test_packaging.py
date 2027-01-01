"""M9: Selbsttest der Pakete, Beispielprojekt, Aufruf von der Kommandozeile."""

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings
from pytestqt.qtbot import QtBot

from lightchip import __version__
from lightchip.__main__ import main
from lightchip.cam.compute import compute_operation
from lightchip.cam.datafiles import default_data_dir
from lightchip.cam.tools import load_tools
from lightchip.io.project_file import load_project
from lightchip.ui.app import ICON, smoke_test
from lightchip.ui.main_window import EXAMPLE_PROJECT, MainWindow


def test_version_option(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["lightchip", "--version"]) == 0
    assert capsys.readouterr().out.strip() == __version__


def test_smoke_test_writes_gcode(qtbot: QtBot, tmp_path: Path) -> None:
    out = tmp_path / "selbsttest.anc"
    assert smoke_test(str(out)) == 0
    data = out.read_bytes()
    assert data.startswith(b"N10 G53 G71\r\n")
    assert data.rstrip().endswith(b"M30")


def test_example_project_computes_without_warnings() -> None:
    project = load_project(EXAMPLE_PROJECT)
    tools, errors = load_tools(default_data_dir() / "tools")
    assert not errors
    assert len(project.operations) == 2
    for op in project.operations:
        tp = compute_operation(op, project.document, tools[op.tool], project.stock)
        assert tp.motions(), op.name
        assert tp.warnings == [], (op.name, tp.warnings)


def test_open_example_from_help_menu(qtbot: QtBot, tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.ask_before_close = False
    assert w.open_example()
    assert w.path is None  # Speichern fragt nach neuem Ort, nicht im Programmordner
    assert len(w.project.operations) == 2


def test_icon_is_packaged() -> None:
    assert ICON.exists() and ICON.stat().st_size > 1000
