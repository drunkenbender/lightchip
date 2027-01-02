"""Hinweis auf eine neue Version und „Aktualisieren“.

Gesucht wird beim Start (abschaltbar, ``update/check``) oder über Datei → Hilfe.
Heruntergeladen und installiert wird nur nach einem Klick. Prüfung und Start des
Setups: :mod:`lightchip.update`.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEventLoop, QObject, QSettings, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QCloseEvent, QDesktopServices
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkProxyFactory,
    QNetworkProxyQuery,
    QNetworkReply,
    QNetworkRequest,
)
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QMessageBox,
    QProgressBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from lightchip import APP_NAME, __version__, update
from lightchip.old_install import install_mode
from lightchip.ui import texts

KEY_CHECK = "update/check"
SILENCE_MS = 20_000
"""So lange darf die Verbindung schweigen, dann gilt sie als abgebrochen."""


def check_enabled(settings: QSettings) -> bool:
    return str(settings.value(KEY_CHECK, True)).lower() in ("true", "1")


class Fetch(QThread):
    """Eine Adresse laden. Eigener Thread, weil schon die Suche nach dem Proxy dauern kann."""

    loaded = Signal(object)
    failed = Signal()
    progress = Signal(int)
    """Geladene Bytes."""

    def __init__(self, url: str, limit: int) -> None:
        super().__init__()
        self._url, self._limit = QUrl(url), limit

    def run(self) -> None:
        manager = QNetworkAccessManager()
        manager.setProxy(QNetworkProxyFactory.systemProxyForQuery(
            QNetworkProxyQuery(self._url))[0])
        request = QNetworkRequest(self._url)
        request.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, APP_NAME)
        request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        request.setTransferTimeout(SILENCE_MS)
        loop = QEventLoop()
        reply = manager.get(request)

        def received(count: int, _total: int) -> None:
            self.progress.emit(count)
            if count > self._limit:
                reply.abort()

        def watch() -> None:
            if self.isInterruptionRequested():
                reply.abort()

        reply.downloadProgress.connect(received)
        reply.finished.connect(loop.quit)
        timer = QTimer()
        timer.timeout.connect(watch)
        timer.start(100)
        if not reply.isFinished():
            loop.exec()
        timer.stop()
        ok = reply.error() == QNetworkReply.NetworkError.NoError
        data = reply.readAll().data() if ok else b""
        if self.isInterruptionRequested():
            return
        if ok:
            self.loaded.emit(data)
        else:
            self.failed.emit()


class Updater(QObject):
    """Sucht nach einer neuen Version und zeigt den Hinweis in der Statusleiste."""

    def __init__(self, window: QWidget, settings: QSettings, ask_save: Callable[[], bool],
                 leave: Callable[[], object]) -> None:
        super().__init__(window)
        self._window, self._settings = window, settings
        self.ask_save, self.leave = ask_save, leave
        self.release: update.Release | None = None
        self._threads: set[Fetch] = set()
        self._searching = False
        self._loud = False
        self.button = QToolButton()
        self.button.setObjectName("update_button")
        self.button.setStyleSheet(
            "background: #cfe8ff; color: #0b3a63; padding: 1px 6px; border-radius: 3px;")
        self.button.clicked.connect(self.show_dialog)
        self.button.hide()

    def check_at_start(self) -> None:
        if check_enabled(self._settings):
            self._search(loud=False)

    def check_now(self) -> None:
        """Auf Wunsch suchen; meldet auch „aktuell“ und „keine Verbindung“."""
        self._search(loud=True)

    def fetch(self, url: str, limit: int) -> Fetch:
        """Laden beginnen; der Aufrufer verbindet die Signale und ruft ``start`` auf."""
        thread = Fetch(url, limit)
        self._threads.add(thread)  # ein laufender Thread darf nicht verschwinden
        thread.finished.connect(self._forget)
        return thread

    def stop(self) -> None:
        """Am Programmende: laufende Übertragungen abbrechen."""
        for thread in list(self._threads):
            thread.requestInterruption()
        for thread in list(self._threads):
            thread.wait()

    def _forget(self) -> None:
        self._threads = {t for t in self._threads if not t.isFinished()}

    def _search(self, loud: bool) -> None:
        self._loud = self._loud or loud
        if self._searching:
            return
        self._searching = True
        thread = self.fetch(update.LATEST_URL, update.MAX_ANSWER)
        thread.loaded.connect(self._answer)
        thread.failed.connect(self._no_answer)
        thread.start()

    def _answer(self, data: object) -> None:
        loud = self._done()
        try:
            release = update.parse_release(bytes(data))  # type: ignore[call-overload]
        except update.UpdateError:
            if loud:
                self._say(texts.UPD_BAD_ANSWER)
            return
        if update.is_newer(release.version, __version__):
            self.release = release
            self.button.setText(texts.UPD_BUTTON.format(version=release.version))
            self.button.setToolTip(texts.UPD_BUTTON_TIP)
            self.button.show()
            if loud:
                self.show_dialog()
        elif loud:
            self._say(texts.UPD_CURRENT.format(version=__version__))

    def _no_answer(self) -> None:
        if self._done():
            self._say(texts.UPD_OFFLINE)

    def _done(self) -> bool:
        loud, self._loud, self._searching = self._loud, False, False
        return loud

    def _say(self, text: str) -> None:
        QMessageBox.information(self._window, texts.UPD_TITLE, text)

    def show_dialog(self) -> None:
        if self.release is not None:
            UpdateDialog(self, self.release, install_mode(), self._window).exec()


class UpdateDialog(QDialog):
    """Neue Version: herunterladen, prüfen, Setup starten.

    ``mode`` None: Dieses Lightchip stammt nicht vom Windows-Setup (Linux, entpackter
    Ordner). Dann öffnet der Knopf nur die Seite zum Herunterladen.
    """

    def __init__(self, updater: Updater, release: update.Release, mode: str | None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("update_dialog")
        self.setWindowTitle(texts.UPD_TITLE)
        self.setMinimumWidth(460)
        self._updater, self._release = updater, release
        self._mode = mode if release.package is not None else None
        self._thread: Fetch | None = None
        self._content: bytes | None = None
        self._run: update.SetupRun | None = None
        text = QLabel(texts.UPD_TEXT.format(new=release.version, old=__version__,
                                            changes=release.changes))
        text.setOpenExternalLinks(True)
        text.setWordWrap(True)
        self.status = QLabel(texts.UPD_HINT if self._mode else texts.UPD_HINT_LINK)
        self.status.setObjectName("update_status")
        self.status.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.hide()
        box = QDialogButtonBox()
        self.go = box.addButton(texts.UPD_GO if self._mode else texts.UPD_PAGE,
                                QDialogButtonBox.ButtonRole.ActionRole)
        self.later = box.addButton(texts.UPD_LATER, QDialogButtonBox.ButtonRole.RejectRole)
        self.go.clicked.connect(self.start)
        box.rejected.connect(self.reject)
        column = QVBoxLayout(self)
        for widget in (text, self.status, self.bar, box):
            column.addWidget(widget)
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._watch_setup)

    def start(self) -> None:
        """Knopf „Aktualisieren“ bzw. „Zum Herunterladen“."""
        package = self._release.package
        if self._mode is None or package is None:
            QDesktopServices.openUrl(QUrl(self._release.page))
            self.accept()
            return
        self.go.setEnabled(False)
        if self._content is not None:  # schon geladen, Speichern war abgebrochen
            self._install()
            return
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.show()
        self.status.setText(texts.UPD_LOADING)
        self._thread = self._updater.fetch(package.url, package.size)
        self._thread.progress.connect(
            lambda count: self.bar.setValue(round(100 * count / package.size)))
        self._thread.loaded.connect(self._loaded)
        self._thread.failed.connect(lambda: self._problem(texts.UPD_LOAD_FAILED))
        self._thread.start()

    def reject(self) -> None:
        if self._run is not None:
            return  # das Setup läuft schon; abbrechen kann man es dort
        if self._thread is not None:
            self._thread.requestInterruption()
        super().reject()

    def closeEvent(self, event: QCloseEvent) -> None:  # Qt-Methodenname
        if self._run is not None:
            event.ignore()
            return
        super().closeEvent(event)

    def _problem(self, text: str) -> None:
        self._thread = None
        self.bar.hide()
        self.status.setText(text)
        self.go.setEnabled(True)
        self.later.setEnabled(True)

    def _loaded(self, data: object) -> None:
        if self.result() == QDialog.DialogCode.Rejected and not self.isVisible():
            return
        self._thread = None
        self.bar.hide()
        try:
            self._content = update.setup_from(bytes(data),  # type: ignore[call-overload]
                                              self._release)
        except update.UpdateError:
            self._problem(texts.UPD_DAMAGED)
            return
        self._install()

    def _install(self) -> None:
        assert self._content is not None and self._mode is not None
        if not self._updater.ask_save():
            self._problem(texts.UPD_HINT)
            return
        setup = None
        try:
            setup = update.LockedSetup(self._content, self._release.version)
            self._run = update.SetupRun(setup, self._mode)
        except (OSError, update.UpdateError):
            if setup is not None:
                setup.discard()
            self._problem(texts.UPD_START_FAILED)
            return
        self.later.setEnabled(False)
        self.status.setText(texts.UPD_CONFIRM)
        self._timer.start()

    def _watch_setup(self) -> None:
        run = self._run
        if run is None:
            return
        if run.ready():
            self._timer.stop()
            self.setCursor(Qt.CursorShape.WaitCursor)
            # Die Sperre bleibt, bis das Programm zu Ende ist.
            QTimer.singleShot(0, self._updater.leave)
        elif run.ended():
            self._timer.stop()
            self._run = None
            run.setup.discard()
            self._problem(texts.UPD_CANCELLED)
