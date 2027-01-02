"""Hilfe-Knopf und Anleitung im Programm."""

import re
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QFont, QTextDocument
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from lightchip.ui.help_window import HelpWindow, manual_path
from lightchip.ui.main_window import MainWindow


def test_help_button_on_every_tab(qtbot: QtBot, tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    w.ask_before_close = False
    qtbot.addWidget(w)
    w.show()
    corner = w.ribbon.cornerWidget(Qt.Corner.TopRightCorner)
    for i in range(w.ribbon.count()):
        w.ribbon.setCurrentIndex(i)
        assert corner.isVisible() and corner.width() > 10
    assert w.help_action.shortcut().toString() == "F1"
    w.help_action.trigger()
    first = w.help_window
    assert first is not None and first.isVisible() and not first.isModal()
    first.close()
    w.help_action.trigger()
    assert w.help_window is first and first.isVisible()


@pytest.mark.parametrize("size", [0, 7.5, 11])  # je nach Schrift springt die Ansicht anders
def test_manual_chapters_and_pictures(qtbot: QtBot, size: float) -> None:
    path = manual_path()
    assert path is not None
    text = path.read_text(encoding="utf-8")
    old = QApplication.font()
    if size:
        font = QFont(old)
        font.setPointSizeF(size)
        QApplication.setFont(font)
    dlg = HelpWindow(path)
    QApplication.setFont(old)
    qtbot.addWidget(dlg)
    dlg.show()
    titles = [dlg.chapters.item(i).text().strip() for i in range(dlg.chapters.count())]
    assert titles == re.findall(r"^##+ (.+)$", text, re.M)
    kind = int(QTextDocument.ResourceType.ImageResource.value)
    for name in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text):
        image = dlg.view.loadResource(kind, QUrl(name))
        assert image is not None, name
        assert image.width() / image.devicePixelRatio() <= dlg.view.viewport().width()
    row = titles.index("Simulation")
    dlg.chapters.itemClicked.emit(dlg.chapters.item(row))
    assert dlg.chapters.currentRow() == row
    assert dlg.view.verticalScrollBar().value() > 0
    dlg.view.verticalScrollBar().setValue(0)
    assert dlg.chapters.currentRow() <= 0
