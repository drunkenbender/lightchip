"""Startbild: steht auf dem Bildschirm, während Lightchip lädt.

Das Bild ist fertig gerendert (``packaging/startbild``); Programmname und
Version schreibt Lightchip selbst hinein. Klick oder Taste schließt es, sobald
alles geladen ist. Abschalten: Ansicht → „Startbild“.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QRectF, QSettings, Qt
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

from lightchip import APP_NAME, __version__
from lightchip.cam.datafiles import default_data_dir
from lightchip.ui import texts

IMAGE = default_data_dir() / "startbild.jpg"
KEY_SPLASH = "start/splash"
WIDTH, HEIGHT = 960, 540
MIN_SECONDS = 2.0
"""So lange steht das Bild mindestens, sonst blitzt es auf schnellen Rechnern nur auf."""


def splash_enabled(settings: QSettings) -> bool:
    return str(settings.value(KEY_SPLASH, True)).lower() in ("true", "1")


class SplashScreen(QWidget):
    """Rahmenloses Fenster in der Bildschirmmitte."""

    def __init__(self, path: Path = IMAGE) -> None:
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("splash")
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self._pixmap = QPixmap(str(path))
        self._skipped = False
        self._clock = QElapsedTimer()
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        scale = min(1.0, 0.8 * area.width() / WIDTH, 0.8 * area.height() / HEIGHT)
        self.setFixedSize(round(WIDTH * scale), round(HEIGHT * scale))
        self.move(area.center() - self.rect().center())

    def image_ok(self) -> bool:
        """Selbsttest: Ist das Bild da und lesbar?"""
        return not self._pixmap.isNull()

    def start(self) -> None:
        self._clock.start()
        if self.image_ok():  # ohne Bild startet Lightchip einfach ohne Startbild
            self.show()

    @property
    def done(self) -> bool:
        """Mindestzeit vorbei oder weggeklickt."""
        return (self._skipped or not self.image_ok()
                or self._clock.elapsed() >= MIN_SECONDS * 1000)

    def paintEvent(self, _event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.SmoothPixmapTransform
                         | QPainter.RenderHint.TextAntialiasing)
        p.drawPixmap(self.rect(), self._pixmap)
        p.scale(self.width() / WIDTH, self.height() / HEIGHT)
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        font = QFont(self.font())
        font.setPixelSize(46)
        font.setWeight(QFont.Weight.DemiBold)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1)
        p.setFont(font)
        p.setPen(QColor("#f2f3f5"))
        p.drawText(QRectF(660, 36, 268, 56), right, APP_NAME)
        font = QFont(self.font())
        font.setPixelSize(14)
        p.setFont(font)
        p.setPen(QColor("#a9afb9"))
        p.drawText(QRectF(660, 92, 268, 20), right, texts.SPLASH_SUBTITLE)
        p.drawText(QRectF(660, 112, 268, 20), right,
                   texts.SPLASH_VERSION.format(version=__version__))
        p.end()

    def mousePressEvent(self, _event: QMouseEvent) -> None:
        self._skipped = True

    def keyPressEvent(self, _event: QKeyEvent) -> None:
        self._skipped = True

    def closeEvent(self, event: QCloseEvent) -> None:
        self._skipped = True  # auch Alt+F4 darf den Start nicht aufhalten
        event.accept()
