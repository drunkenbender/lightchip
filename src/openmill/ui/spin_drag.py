"""Zahlenfelder durch Ziehen an den Pfeilen verstellen.

Linke Maustaste auf dem Auf- oder Ab-Pfeil eines Zahlenfelds drücken und die
Maus nach oben oder unten ziehen: Jede ``STEP_PX`` Pixel ändert sich der Wert
um einen Schritt (nach oben = größer). Ein einfacher Klick auf den Pfeil
funktioniert wie bisher.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QStyle, QStyleOptionSpinBox

STEP_PX = 6
"""So viele Pixel Mausweg ergeben einen Schritt."""
START_PX = 4
"""Erst ab so viel Mausweg beginnt das Ziehen (sonst normaler Klick)."""


def _on_arrows(box: QAbstractSpinBox, pos: QPointF) -> bool:
    opt = QStyleOptionSpinBox()
    opt.initFrom(box)
    opt.buttonSymbols = box.buttonSymbols()
    opt.subControls = (QStyle.SubControl.SC_SpinBoxUp | QStyle.SubControl.SC_SpinBoxDown)
    hit = box.style().hitTestComplexControl(
        QStyle.ComplexControl.CC_SpinBox, opt, pos.toPoint(), box)
    return hit in (QStyle.SubControl.SC_SpinBoxUp, QStyle.SubControl.SC_SpinBoxDown)


class SpinDragFilter(QObject):
    """Anwendungsweiter Ereignisfilter für alle Zahlenfelder."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._box: QAbstractSpinBox | None = None
        self._start_y = 0.0
        self._done = 0
        self._dragging = False

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # Qt-Methodenname
        if not isinstance(obj, QAbstractSpinBox) or not isinstance(event, QMouseEvent):
            return False
        kind = event.type()
        if kind == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton and _on_arrows(obj, event.position()):
                self._box = obj
                self._start_y = event.position().y()
                self._done = 0
                self._dragging = False
            return False
        if obj is not self._box:
            return False
        if kind == QEvent.Type.MouseMove and event.buttons() & Qt.MouseButton.LeftButton:
            dy = self._start_y - event.position().y()
            if not self._dragging and abs(dy) < START_PX:
                return False
            if not self._dragging:
                self._dragging = True
                # Dauerklick des Pfeils beenden, ab jetzt zählt nur der Mausweg
                release = QMouseEvent(QEvent.Type.MouseButtonRelease, event.position(),
                                      event.globalPosition(), Qt.MouseButton.LeftButton,
                                      Qt.MouseButton.NoButton, event.modifiers())
                self._box = None
                QApplication.sendEvent(obj, release)
                self._box = obj
            steps = int(dy / STEP_PX)
            if steps != self._done:
                obj.stepBy(steps - self._done)
                self._done = steps
            return True
        if kind == QEvent.Type.MouseButtonRelease:
            dragging = self._dragging
            self._box = None
            self._dragging = False
            return dragging
        return False


def install(app: QApplication) -> SpinDragFilter:
    """Filter einmal an der Anwendung anbringen."""
    existing = app.findChild(SpinDragFilter)
    if isinstance(existing, SpinDragFilter):
        return existing
    flt = SpinDragFilter(app)
    app.installEventFilter(flt)
    return flt
