"""Startanimation: ein Schlüssel im Lichtstrahl, sein Schatten wird als Fach gefräst.

Die Bilder sind fertig gerendert (``packaging/startanimation``) und liegen in
``data/startanimation.zip``. Abgespielt wird nach der Uhr: Ist der Rechner beim
Laden beschäftigt, fallen Bilder aus, die Animation wird aber nicht langsamer.
Klick oder Taste überspringt sie. Abschalten: Ansicht → „Startanimation“.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QRectF, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QCursor,
    QFont,
    QGuiApplication,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from openmill import APP_NAME, __version__
from openmill.cam.datafiles import default_data_dir
from openmill.ui import texts

FRAMES_FILE = default_data_dir() / "startanimation.zip"
KEY_SPLASH = "start/animation"
FPS = 25
WIDTH, HEIGHT = 960, 540
TITLE_AT = 3.9
"""Ab dieser Sekunde blendet der Programmname ein (der Schlüssel liegt dann im Fach)."""
TITLE_FADE = 0.5


def splash_enabled(settings: QSettings) -> bool:
    return str(settings.value(KEY_SPLASH, True)).lower() in ("true", "1")


class SplashScreen(QWidget):
    """Rahmenloses Fenster in der Bildschirmmitte, meldet mit ``finished`` das Ende."""

    finished = Signal()

    def __init__(self, path: Path = FRAMES_FILE) -> None:
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("splash")
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._frames = self._read(path)
        self._index = -1
        self._pixmap = QPixmap()
        self.done = not self._frames
        self._clock = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(1000 // (2 * FPS))
        self._timer.timeout.connect(self._tick)
        self._place()

    @staticmethod
    def _read(path: Path) -> list[bytes]:
        """Bilder laden; fehlt die Datei oder ist sie kaputt, startet OpenMill ohne Animation."""
        try:
            with zipfile.ZipFile(path) as z:
                return [z.read(n) for n in sorted(z.namelist())]
        except (OSError, zipfile.BadZipFile):
            return []

    def _place(self) -> None:
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        scale = min(1.0, 0.8 * area.width() / WIDTH, 0.8 * area.height() / HEIGHT)
        self.setFixedSize(round(WIDTH * scale), round(HEIGHT * scale))
        self.move(area.center() - self.rect().center())

    @property
    def duration(self) -> float:
        return len(self._frames) / FPS

    def start(self) -> None:
        self._clock.start()
        self.show_time(0.0)
        self.show()
        if not self.done:
            self._timer.start()

    def _tick(self) -> None:
        t = self._clock.elapsed() / 1000
        self.show_time(t)
        if t >= self.duration:
            self.finish()

    def show_time(self, t: float) -> None:
        """Bild zur Sekunde ``t`` anzeigen."""
        index = min(len(self._frames) - 1, max(0, int(t * FPS)))
        if index == self._index or not self._frames:
            return
        self._index = index
        self._pixmap.loadFromData(self._frames[index])
        self.update()

    def finish(self) -> None:
        """Ende der Animation (auch durch Klick), das Schlussbild bleibt stehen."""
        self._timer.stop()
        if self.done:
            return
        self.show_time(self.duration)
        self.done = True
        self.finished.emit()

    def frame_ok(self) -> bool:
        """Selbsttest: Ist das aktuelle Bild wirklich entpackt worden (WebP-Unterstützung da)?"""
        return self._pixmap.width() == WIDTH

    def paintEvent(self, _event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.SmoothPixmapTransform
                         | QPainter.RenderHint.TextAntialiasing)
        p.fillRect(self.rect(), QColor("#0a0c10"))
        if not self._pixmap.isNull():
            p.drawPixmap(self.rect(), self._pixmap)
        p.scale(self.width() / WIDTH, self.height() / HEIGHT)
        title = min(1.0, max(0.0, (self._index / FPS - TITLE_AT) / TITLE_FADE))
        if title > 0:
            p.setOpacity(title)
            font = QFont(self.font())
            font.setPixelSize(58)
            font.setWeight(QFont.Weight.DemiBold)
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3)
            p.setFont(font)
            p.setPen(QColor("#f2f3f5"))
            p.drawText(QRectF(0, 22, WIDTH, 70), Qt.AlignmentFlag.AlignCenter, APP_NAME)
        font = QFont(self.font())
        font.setPixelSize(14)
        p.setFont(font)
        p.setPen(QColor("#a9afb9"))
        if title > 0:
            p.drawText(QRectF(0, 92, WIDTH, 22), Qt.AlignmentFlag.AlignCenter,
                       texts.SPLASH_SUBTITLE.format(version=__version__))
        p.end()

    def mousePressEvent(self, _event: QMouseEvent) -> None:
        self.finish()

    def keyPressEvent(self, _event: QKeyEvent) -> None:
        self.finish()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.finish()  # auch Alt+F4 darf den Start nicht aufhalten
        event.accept()
