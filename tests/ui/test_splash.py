"""Startbild: Bild da, Mindestzeit, wegklicken, abschalten."""

import threading
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt
from pytestqt.qtbot import QtBot

from lightchip.ui import app as app_module
from lightchip.ui.main_window import MainWindow
from lightchip.ui.splash import SplashScreen, splash_enabled


def test_image_is_packaged_and_shown(qtbot: QtBot) -> None:
    s = SplashScreen()
    qtbot.addWidget(s)
    assert s.image_ok()
    s.start()
    assert s.isVisible()
    assert not s.done
    assert not s.grab().isNull()


def test_click_ends_the_minimum_time(qtbot: QtBot) -> None:
    s = SplashScreen()
    qtbot.addWidget(s)
    s.start()
    qtbot.mouseClick(s, Qt.MouseButton.LeftButton)
    assert s.done


def test_closing_ends_the_minimum_time(qtbot: QtBot) -> None:
    s = SplashScreen()
    qtbot.addWidget(s)
    s.start()
    s.close()
    assert s.done


def test_missing_image_does_not_block_the_start(qtbot: QtBot, tmp_path: Path) -> None:
    s = SplashScreen(tmp_path / "fehlt.jpg")
    qtbot.addWidget(s)
    s.start()
    assert s.done
    assert not s.isVisible()


def test_show_splash_waits_for_loading(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("lightchip.ui.splash.MIN_SECONDS", 0.2)
    splash = app_module._show_splash(app_module._app(["lightchip"]))
    qtbot.addWidget(splash)
    assert splash.done
    assert splash.isVisible()  # bleibt stehen, bis das Hauptfenster da ist
    assert not any(t.name == "laden" for t in threading.enumerate())


def test_switch_in_view_ribbon_is_saved(qtbot: QtBot, tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.ask_before_close = False
    assert splash_enabled(settings)
    assert w.splash_action.isChecked()
    w.splash_action.trigger()
    assert not splash_enabled(settings)
