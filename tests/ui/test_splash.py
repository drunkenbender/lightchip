"""Startanimation: Bilder da, Ablauf nach der Uhr, überspringen, abschalten."""

import threading
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from pytestqt.qtbot import QtBot

from openmill.ui import app as app_module
from openmill.ui.main_window import MainWindow
from openmill.ui.splash import FPS, SplashScreen, splash_enabled


def test_all_frames_can_be_decoded(qtbot: QtBot) -> None:
    s = SplashScreen()
    qtbot.addWidget(s)
    assert 4 <= s.duration <= 6
    for i in range(round(s.duration * FPS)):
        s.show_time((i + 0.5) / FPS)
        assert s.frame_ok(), i


def test_click_skips_to_the_end(qtbot: QtBot) -> None:
    s = SplashScreen()
    qtbot.addWidget(s)
    s.start()
    assert not s.done
    with qtbot.waitSignal(s.finished):
        qtbot.mouseClick(s, Qt.MouseButton.LeftButton)
    assert s.done


def test_closing_ends_the_animation(qtbot: QtBot) -> None:
    s = SplashScreen()
    qtbot.addWidget(s)
    s.start()
    s.close()
    assert s.done


def test_missing_file_does_not_block_the_start(qtbot: QtBot, tmp_path: Path) -> None:
    s = SplashScreen(tmp_path / "fehlt.zip")
    qtbot.addWidget(s)
    assert s.done
    s.start()
    assert s.done


def test_play_splash_returns_when_skipped(qtbot: QtBot, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    start = SplashScreen.start

    def start_and_skip(self: SplashScreen) -> None:
        start(self)
        self.finish()

    monkeypatch.setattr(SplashScreen, "start", start_and_skip)
    splash = app_module._play_splash(app_module._app(["openmill"]))
    qtbot.addWidget(splash)
    assert splash.done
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
