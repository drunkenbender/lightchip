"""Hinweis auf eine neue Version: nur melden, installieren erst auf Klick."""

import json
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import pytest
from PySide6.QtCore import QSettings, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox
from pytestqt.qtbot import QtBot

from lightchip import __version__, update
from lightchip.ui import texts, updater
from lightchip.ui.main_window import MainWindow
from lightchip.ui.updater import KEY_CHECK, UpdateDialog


class Server(BaseHTTPRequestHandler):
    content = b""
    asked: list[str]

    def do_GET(self) -> None:
        type(self).asked.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", str(len(self.content)))
        self.end_headers()
        self.wfile.write(self.content)

    def log_message(self, *_args: object) -> None:
        pass


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[type[Server]]:
    for name in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    Server.asked = []
    http = HTTPServer(("127.0.0.1", 0), Server)
    Thread(target=http.serve_forever, daemon=True).start()
    monkeypatch.setattr(update, "LATEST_URL", f"http://127.0.0.1:{http.server_port}/latest")
    yield Server
    http.shutdown()
    http.server_close()


@pytest.fixture
def said(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    out: list[str] = []
    monkeypatch.setattr(QMessageBox, "information", lambda _w, _title, text: out.append(text))
    return out


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    w.ask_before_close = False
    yield w
    w.updater.stop()


def latest(version: str) -> bytes:
    return json.dumps({"tag_name": f"v{version}", "draft": False, "prerelease": False,
                       "assets": []}).encode()


def test_hint_appears_and_nothing_is_loaded(
        window: MainWindow, server: type[Server], qtbot: QtBot, said: list[str]) -> None:
    server.content = latest("99.0.0")
    window.updater.check_at_start()
    qtbot.waitUntil(window.updater.button.isVisible)
    assert "99.0.0" in window.updater.button.text()
    assert server.asked == ["/latest"] and not said


def test_same_version_is_only_told_on_request(
        window: MainWindow, server: type[Server], qtbot: QtBot, said: list[str]) -> None:
    server.content = latest(__version__)
    window.updater.check_at_start()
    qtbot.waitUntil(lambda: not window.updater._searching)
    assert not said and not window.updater.button.isVisible()
    window.backstage.update_button.click()
    qtbot.waitUntil(lambda: bool(said))
    assert __version__ in said[0]


def test_offline_is_silent_at_start(window: MainWindow, qtbot: QtBot, said: list[str],
                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setattr(update, "LATEST_URL", "http://127.0.0.1:9/latest")
    window.updater.check_at_start()
    qtbot.waitUntil(lambda: not window.updater._searching)
    assert not said
    window.updater.check_now()
    qtbot.waitUntil(lambda: bool(said))
    assert said == [texts.UPD_OFFLINE]


def test_search_can_be_switched_off(window: MainWindow, server: type[Server]) -> None:
    config = window.config()
    assert config.updates
    config.updates = False
    window.set_config(config)
    assert not window.config().updates
    assert window._settings.contains(KEY_CHECK)
    window.updater.check_at_start()
    assert not window.updater._threads and not server.asked


def dialog(window: MainWindow, url: str, size: int, mode: str | None = "ALLUSERS") -> UpdateDialog:
    release = update.Release("99.0.0", update.Package(url, size, "0" * 64))
    d = UpdateDialog(window.updater, release, mode, window)
    d.show()
    return d


def test_damaged_download_installs_nothing(window: MainWindow, server: type[Server],
                                           qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(update, "SetupRun", lambda *_a: pytest.fail("Setup gestartet"))
    server.content = b"kaputt"
    d = dialog(window, update.LATEST_URL, 6)
    d.go.click()
    qtbot.waitUntil(lambda: d.status.text() == texts.UPD_DAMAGED)
    assert d.go.isEnabled()


class FakeRun:
    def __init__(self, setup: update.LockedSetup, mode: str) -> None:
        self.setup, self.mode, self.is_ready, self.is_ended = setup, mode, False, False

    def ready(self) -> bool:
        return self.is_ready

    def ended(self) -> bool:
        return self.is_ended


def test_save_question_cancel_and_handover(window: MainWindow, server: type[Server], qtbot: QtBot,
                                           monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(update, "SetupRun", FakeRun)
    monkeypatch.setattr(update, "setup_from", lambda data, _release: data)
    left: list[bool] = []
    window.updater.leave = lambda: left.append(True)
    window.updater.ask_save = lambda: False
    server.content = b"setup"
    d = dialog(window, update.LATEST_URL, 5)
    d.go.click()
    qtbot.waitUntil(lambda: bool(d._content) and d.go.isEnabled())
    assert d._run is None  # Speichern abgebrochen: kein Setup

    window.updater.ask_save = lambda: True
    d.go.click()
    assert len(server.asked) == 1  # nicht noch einmal geladen
    run = d._run
    assert isinstance(run, FakeRun) and run.mode == "ALLUSERS"
    d.reject()
    assert d.isVisible()
    run.is_ended = True  # Windows-Abfrage abgelehnt
    qtbot.waitUntil(lambda: d.status.text() == texts.UPD_CANCELLED)
    assert not left and not run.setup.path.exists()

    d.go.click()
    run = d._run
    assert isinstance(run, FakeRun)
    run.is_ready = True
    qtbot.waitUntil(lambda: bool(left))
    assert run.setup.path.exists()  # bleibt gesperrt bis zum Programmende
    run.setup.discard()
    d._run = None


def test_without_setup_only_the_page_opens(window: MainWindow,
                                           monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[QUrl] = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: bool(opened.append(url)))
    d = dialog(window, "https://github.com/x", 1, None)
    assert d.go.text() == texts.UPD_PAGE
    d.go.click()
    assert [u.toString() for u in opened] == [d._release.page]
    assert not window.updater._threads


def test_leaving_ends_the_program_without_asking(window: MainWindow) -> None:
    window.updater.leave()
    assert not window.isVisible()


def test_real_address_is_github() -> None:
    assert updater.update.LATEST_URL.startswith("https://api.github.com/repos/")
