"""Zahlenfelder: einheitliches Aussehen und Verstellen durch Ziehen.

Alle Zahlenfelder sehen gleich aus: ein flaches Feld mit zwei kleinen Pfeilen
übereinander am rechten Rand, unabhängig vom Stil des Betriebssystems.

Linke Maustaste auf dem Auf- oder Ab-Pfeil eines Zahlenfelds drücken und die
Maus nach oben oder unten ziehen: Jede ``STEP_PX`` Pixel ändert sich der Wert
um einen Schritt (nach oben = größer). Am Bildschirmrand springt der
Mauszeiger auf die andere Seite, der Weg ist also nicht begrenzt. Ein
einfacher Klick auf den Pfeil ändert den Wert um einen Schritt.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QCursor, QMouseEvent, QPainter, QPalette, QPolygonF
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QProxyStyle,
    QStyle,
    QStyleOptionComplex,
    QStyleOptionSpinBox,
    QWidget,
)

STEP_PX = 6
"""So viele Pixel Mausweg ergeben einen Schritt."""
START_PX = 4
"""Erst ab so viel Mausweg beginnt das Ziehen (sonst normaler Klick)."""
EDGE_PX = 2
"""So nah am Bildschirmrand springt der Mauszeiger auf die andere Seite."""

_UP = QStyle.SubControl.SC_SpinBoxUp
_DOWN = QStyle.SubControl.SC_SpinBoxDown


class SpinBoxStyle(QProxyStyle):
    """Zahlenfeld mit flachem Rahmen und Pfeilen übereinander (hell und dunkel)."""

    def __init__(self) -> None:
        super().__init__("Fusion")

    def drawComplexControl(  # Qt-Methodenname
        self, control: QStyle.ComplexControl, option: QStyleOptionComplex,
        painter: QPainter, widget: QWidget | None = None,
    ) -> None:
        if control != QStyle.ComplexControl.CC_SpinBox or not isinstance(
                option, QStyleOptionSpinBox):
            super().drawComplexControl(control, option, painter, widget)
            return
        pal = option.palette
        state = option.state
        enabled = bool(state & QStyle.StateFlag.State_Enabled)
        text = pal.color(QPalette.ColorRole.Text)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        border = QColor(text)
        border.setAlpha(90 if enabled else 45)
        if state & QStyle.StateFlag.State_HasFocus:
            border = pal.color(QPalette.ColorRole.Highlight)
        painter.setPen(border)
        painter.setBrush(pal.color(QPalette.ColorRole.Base))
        painter.drawRoundedRect(option.rect.toRectF().adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
        painter.setPen(Qt.PenStyle.NoPen)
        allowed = option.stepEnabled
        for sub, flag, sign in (
            (_UP, QAbstractSpinBox.StepEnabledFlag.StepUpEnabled, -1),
            (_DOWN, QAbstractSpinBox.StepEnabledFlag.StepDownEnabled, 1),
        ):
            rect = self.subControlRect(control, option, sub, widget)  # type: ignore[arg-type]
            color = QColor(text)
            if not enabled or not allowed & flag:
                color.setAlpha(70)
            elif option.activeSubControls & sub:
                color = pal.color(QPalette.ColorRole.Highlight)
            else:
                color.setAlpha(170)
            painter.setBrush(color)
            painter.drawPolygon(_arrow(rect, sign))
        painter.restore()


def _arrow(rect: QRect, sign: int) -> QPolygonF:
    """Dreieck nahe der Feldmitte (``sign`` -1 = nach oben, 1 = nach unten)."""
    x = rect.toRectF().center().x()
    base = (rect.bottom() if sign < 0 else rect.top() + 1) + sign
    return QPolygonF([QPointF(x - 3.5, base), QPointF(x + 3.5, base),
                      QPointF(x, base + sign * 4.5)])


def _on_arrows(box: QAbstractSpinBox, pos: QPointF) -> bool:
    opt = QStyleOptionSpinBox()
    opt.initFrom(box)
    opt.buttonSymbols = box.buttonSymbols()
    opt.frame = box.hasFrame()
    opt.subControls = _UP | _DOWN
    style = box.style()
    return any(
        style.subControlRect(QStyle.ComplexControl.CC_SpinBox, opt, sub, box)
        .contains(pos.toPoint()) for sub in (_UP, _DOWN))


class SpinDragFilter(QObject):
    """Anwendungsweiter Ereignisfilter für alle Zahlenfelder."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.style = SpinBoxStyle()
        self.style.setParent(self)
        self._box: QAbstractSpinBox | None = None
        self._last_y = 0.0
        self._way = 0.0
        """Mausweg nach oben, der noch keinen ganzen Schritt ergeben hat."""
        self._dragging = False

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # Qt-Methodenname
        if not isinstance(obj, QAbstractSpinBox):
            return False
        kind = event.type()
        if kind == QEvent.Type.Polish:
            if not obj.property("lightchip_style"):
                obj.setProperty("lightchip_style", True)
                obj.setStyle(self.style)
            return False
        if not isinstance(event, QMouseEvent):
            return False
        if kind == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton and _on_arrows(obj, event.position()):
                self._box = obj
                self._last_y = event.globalPosition().y()
                self._way = 0.0
                self._dragging = False
            return False
        if obj is not self._box:
            return False
        if kind == QEvent.Type.MouseMove and event.buttons() & Qt.MouseButton.LeftButton:
            return self._drag(obj, event)
        if kind == QEvent.Type.MouseButtonRelease:
            dragging = self._dragging
            self._box = None
            self._dragging = False
            return dragging
        return False

    def _drag(self, box: QAbstractSpinBox, event: QMouseEvent) -> bool:
        y = event.globalPosition().y()
        screen = box.screen().geometry()
        dy = self._last_y - y
        if abs(dy) > screen.height() / 2:
            return True  # noch unterwegs gewesene Meldung von vor dem Sprung am Rand
        self._last_y = y
        self._way += dy
        if not self._dragging:
            if abs(self._way) < START_PX:
                return False
            self._dragging = True
            # Dauerklick des Pfeils beenden, ab jetzt zählt nur der Mausweg
            release = QMouseEvent(QEvent.Type.MouseButtonRelease, event.position(),
                                  event.globalPosition(), Qt.MouseButton.LeftButton,
                                  Qt.MouseButton.NoButton, event.modifiers())
            self._box = None
            QApplication.sendEvent(box, release)
            self._box = box
        steps = int(self._way / STEP_PX)
        if steps:
            self._way -= steps * STEP_PX
            box.stepBy(steps)
        # Am oberen oder unteren Rand auf der anderen Seite weiterfahren
        target = None
        if y <= screen.top() + EDGE_PX:
            target = screen.bottom() - 4 * EDGE_PX
        elif y >= screen.bottom() - EDGE_PX:
            target = screen.top() + 4 * EDGE_PX
        if target is not None:
            self._last_y = float(target)
            QCursor.setPos(QPoint(round(event.globalPosition().x()), target))
        return True


def install(app: QApplication) -> SpinDragFilter:
    """Filter einmal an der Anwendung anbringen."""
    existing = app.findChild(SpinDragFilter)
    if isinstance(existing, SpinDragFilter):
        return existing
    flt = SpinDragFilter(app)
    app.installEventFilter(flt)
    return flt
