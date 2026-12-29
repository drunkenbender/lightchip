"""Maschine von Hand fahren – nur in der 3D-Simulation.

Knöpfe X−/X+, Y−/Y+, Z−/Z+ mit einstellbarer Schrittweite und drei Felder
für ein Ziel, das im Eilgang oder mit eigenem Vorschub angefahren wird.
Alles in Maschinenkoordinaten (mm, Z 0 = unten). Die Bewegung selbst
rechnet :class:`JogMotion`, damit sie ohne Bildschirm prüfbar ist.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from openmill.ui import texts

Pos = tuple[float, float, float]
TICK_MS = 30
STEPS = (0.1, 1.0, 10.0, 50.0, 100.0)
POINTS = (("zero", texts.JOG_POINT_ZERO), ("park", texts.JOG_POINT_PARK),
          ("sensor", texts.JOG_POINT_SENSOR))
"""Punkte, die nur für Simulation und Anschauung gelten (nie im G-Code)."""


class JogMotion:
    """Geradlinige Fahrt von ``start`` nach ``target`` mit ``feed`` mm/min."""

    def __init__(self, start: Pos, target: Pos, feed: float) -> None:
        self.start = start
        self.target = target
        self.length = math.dist(start, target)
        self.feed = max(feed, 1.0)
        self.elapsed = 0.0

    @property
    def done(self) -> bool:
        return self.elapsed * self.feed / 60.0 >= self.length

    def advance(self, seconds: float) -> Pos:
        """Zeit weiterzählen und die neue Lage liefern."""
        self.elapsed += seconds
        if self.length < 1e-9 or self.done:
            return self.target
        t = self.elapsed * self.feed / 60.0 / self.length
        a, b = self.start, self.target
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def clamp(pos: Pos, limits: tuple[Pos, Pos] | None) -> Pos:
    """Lage auf den Verfahrweg begrenzen (Achsen ohne Weg bleiben frei)."""
    if limits is None:
        return pos
    lo, hi = limits
    out = []
    for v, a, b in zip(pos, lo, hi, strict=True):
        out.append(min(max(v, a), b) if b > a else v)
    return (out[0], out[1], out[2])


class JogPanel(QGroupBox):
    """Bedienfeld „Maschine fahren“."""

    moved = Signal(object)
    """Neue Maschinenlage (x, y, z)."""
    point_changed = Signal(str, object)
    """Ein Punkt wurde festgelegt: Name aus :data:`POINTS` und (x, y, z)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(texts.JOG_TITLE, parent)
        self.setObjectName("jog_panel")
        self.position: Pos = (0.0, 0.0, 0.0)
        self.park: Pos = (0.0, 0.0, 0.0)
        self.limits: tuple[Pos, Pos] | None = None
        self.rapid = 6000.0
        self.motion: JogMotion | None = None
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(lambda: self.tick(TICK_MS / 1000.0))

        layout = QVBoxLayout(self)
        hint = QLabel(texts.JOG_HINT)
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #6b7280;")
        layout.addWidget(hint)
        self.pos_label = QLabel()
        layout.addWidget(self.pos_label)

        grid = QGridLayout()
        self.jog_buttons: dict[str, QPushButton] = {}
        for row, axis in enumerate("XYZ"):
            for col, sign in enumerate((-1, 1)):
                b = QPushButton(f"{axis}{'−' if sign < 0 else '+'}")
                b.setObjectName(f"jog_{axis.lower()}{'m' if sign < 0 else 'p'}")
                b.setAutoRepeat(True)
                b.clicked.connect(lambda _=False, i=row, s=sign: self.step(i, s))
                grid.addWidget(b, row, col)
                self.jog_buttons[b.objectName()] = b
        self.step_box = QComboBox()
        for s in STEPS:
            self.step_box.addItem(f"{s:g} mm", s)
        self.step_box.setCurrentIndex(STEPS.index(10.0))
        grid.addWidget(QLabel(texts.JOG_STEP), 0, 2)
        grid.addWidget(self.step_box, 1, 2)
        layout.addLayout(grid)

        layout.addWidget(QLabel(texts.JOG_TARGET))
        target = QHBoxLayout()
        self.target: list[QDoubleSpinBox] = []
        for axis in "XYZ":
            box = QDoubleSpinBox()
            box.setRange(-10000, 10000)
            box.setDecimals(1)
            box.setPrefix(f"{axis} ")
            box.setObjectName(f"jog_target_{axis.lower()}")
            target.addWidget(box)
            self.target.append(box)
        layout.addLayout(target)

        feed_row = QHBoxLayout()
        self.rapid_check = QCheckBox(texts.JOG_RAPID)
        self.rapid_check.setChecked(True)
        self.feed = QDoubleSpinBox()
        self.feed.setRange(1, 100000)
        self.feed.setDecimals(0)
        self.feed.setValue(1000)
        self.feed.setSuffix(" mm/min")
        self.feed.setPrefix(texts.JOG_FEED + " ")
        self.feed.setEnabled(False)
        self.rapid_check.toggled.connect(lambda on: self.feed.setEnabled(not on))
        feed_row.addWidget(self.rapid_check)
        feed_row.addWidget(self.feed, 1)
        layout.addLayout(feed_row)

        buttons = QGridLayout()
        self.go_button = QPushButton(texts.JOG_GO)
        self.go_button.setObjectName("jog_go")
        self.go_button.clicked.connect(self.go)
        self.stop_button = QPushButton(texts.JOG_STOP)
        self.stop_button.clicked.connect(self.stop)
        self.park_button = QPushButton(texts.JOG_PARK)
        self.park_button.setObjectName("jog_park")
        self.park_button.clicked.connect(self.go_park)
        self.ref_button = QPushButton(texts.JOG_REF)
        self.ref_button.setObjectName("jog_ref")
        self.ref_button.setToolTip(texts.JOG_REF_TIP)
        self.ref_button.clicked.connect(self.go_reference)
        for i, b in enumerate((self.go_button, self.stop_button, self.park_button,
                               self.ref_button)):
            buttons.addWidget(b, i // 2, i % 2)
        layout.addLayout(buttons)

        points = QGroupBox(texts.JOG_POINTS)
        pgrid = QGridLayout(points)
        pnote = QLabel(texts.JOG_POINTS_HINT)
        pnote.setWordWrap(True)
        pnote.setStyleSheet("color: #6b7280;")
        pgrid.addWidget(pnote, 0, 0, 1, 3)
        self.points: dict[str, list[QDoubleSpinBox]] = {}
        for row, (key, label) in enumerate(POINTS, start=1):
            base = row * 3 - 2
            pgrid.addWidget(QLabel(label), base, 0, 1, 3)
            boxes = []
            for col, axis in enumerate("XYZ"):
                box = QDoubleSpinBox()
                box.setRange(-10000, 10000)
                box.setDecimals(2)
                box.setPrefix(f"{axis} ")
                box.setObjectName(f"point_{key}_{axis.lower()}")
                box.editingFinished.connect(lambda k=key: self._point_edited(k))
                pgrid.addWidget(box, base + 1, col)
                boxes.append(box)
            self.points[key] = boxes
            take = QPushButton(texts.JOG_TAKE)
            take.setObjectName(f"point_{key}_take")
            take.setToolTip(texts.JOG_TAKE_TIP)
            take.clicked.connect(lambda _=False, k=key: self.take_point(k))
            go = QPushButton(texts.JOG_GOTO)
            go.setObjectName(f"point_{key}_go")
            go.clicked.connect(lambda _=False, k=key: self.move_to(
                clamp(self.point(k), self.limits)))
            pgrid.addWidget(take, base + 2, 0, 1, 2)
            pgrid.addWidget(go, base + 2, 2)
        layout.addWidget(points)
        self._show_pos()

    # --- Punkte (nur Simulation) -----------------------------------------------
    def point(self, key: str) -> Pos:
        b = self.points[key]
        return (b[0].value(), b[1].value(), b[2].value())

    def set_point(self, key: str, pos: Pos) -> None:
        """Punkt anzeigen (ohne Signal)."""
        for box, v in zip(self.points[key], pos, strict=True):
            box.blockSignals(True)
            box.setValue(v)
            box.blockSignals(False)
        if key == "park":
            self.park = pos

    def take_point(self, key: str) -> None:
        """Aktuelle Maschinenlage als Punkt übernehmen."""
        self.set_point(key, self.position)
        self.point_changed.emit(key, self.position)

    def _point_edited(self, key: str) -> None:
        pos = self.point(key)
        if key == "park":
            self.park = pos
        self.point_changed.emit(key, pos)

    # --- Einstellungen ----------------------------------------------------------
    def setup(self, park: Pos, limits: tuple[Pos, Pos] | None, rapid: float) -> None:
        """Maschine übernehmen und an den Startpunkt stellen."""
        self.stop()
        self.park = park
        self.limits = limits
        self.rapid = rapid if rapid > 0 else 6000.0
        self.set_pos(clamp(park, limits))
        for box, v in zip(self.target, self.position, strict=True):
            box.setValue(v)

    def set_pos(self, pos: Pos) -> None:
        self.position = pos
        self._show_pos()
        self.moved.emit(pos)

    def _show_pos(self) -> None:
        x, y, z = self.position
        self.pos_label.setText(texts.JOG_POS.format(x=x, y=y, z=z))

    # --- Fahren -----------------------------------------------------------------
    def step(self, axis: int, sign: int) -> None:
        """Um eine Schrittweite verfahren (sofort)."""
        self.stop()
        p = list(self.position)
        p[axis] += sign * float(self.step_box.currentData())
        self.set_pos(clamp((p[0], p[1], p[2]), self.limits))

    def go(self) -> None:
        """Zum Ziel aus den drei Feldern fahren (Eilgang oder Vorschub)."""
        goal = clamp((self.target[0].value(), self.target[1].value(),
                      self.target[2].value()), self.limits)
        self.move_to(goal)

    def go_reference(self) -> None:
        """Wie die Referenzfahrt der HAASE: X 0, Y 0, Z ganz oben."""
        top = self.limits[1][2] if self.limits is not None else 124.0
        self.move_to((0.0, 0.0, top))

    def go_park(self) -> None:
        self.move_to(clamp(self.park, self.limits))

    def move_to(self, goal: Pos) -> None:
        feed = self.rapid if self.rapid_check.isChecked() else self.feed.value()
        self.motion = JogMotion(self.position, goal, feed)
        self.timer.start()

    def tick(self, seconds: float) -> None:
        if self.motion is None:
            self.timer.stop()
            return
        self.set_pos(self.motion.advance(seconds))
        if self.motion is not None and self.motion.done:  # stop() bei Kollision
            self.stop()

    def stop(self) -> None:
        self.timer.stop()
        self.motion = None
