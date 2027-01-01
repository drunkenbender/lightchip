"""Maschine von Hand fahren – nur in der 3D-Simulation.

Knöpfe X−/X+, Y−/Y+, Z−/Z+ mit einstellbarer Schrittweite und drei Felder
für ein Ziel, das im Eilgang oder mit eigenem Vorschub angefahren wird.
Alles in Maschinenkoordinaten (mm, Z 0 = unten). Die Bewegung selbst
rechnet :class:`JogMotion`, damit sie ohne Bildschirm prüfbar ist.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QElapsedTimer, QTimer, Signal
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

from lightchip.ui import texts
from lightchip.ui.theme import set_tone

Pos = tuple[float, float, float]
TICK_MS = 30
STEPS = (0.1, 1.0, 10.0, 50.0, 100.0)
POINTS = (("zero", texts.JOG_POINT_ZERO), ("park", texts.JOG_POINT_PARK),
          ("sensor", texts.JOG_POINT_SENSOR))
"""Punkte, die nur für Simulation und Anschauung gelten (nie im G-Code)."""


class JogMotion:
    """Fahrt über Zwischenpunkte, jede Achse mit ihrem eigenen Eilgang.

    Ein Stück dauert so lange wie die langsamste beteiligte Achse braucht
    (X/Y gemeinsam mit ``feed_xy``, Z mit ``feed_z``, beide in mm/min).
    """

    def __init__(self, start: Pos, target: Pos | list[Pos], feed_xy: float,
                 feed_z: float | None = None) -> None:
        points = target if isinstance(target, list) else [target]
        self.points = [start, *points]
        self.start = start
        self.target = self.points[-1]
        vxy = max(feed_xy, 1.0) / 60.0
        vz = max(feed_z if feed_z else feed_xy, 1.0) / 60.0
        self.durations = []
        for a, b in zip(self.points, self.points[1:], strict=False):
            dxy = math.hypot(b[0] - a[0], b[1] - a[1])
            self.durations.append(max(dxy / vxy, abs(b[2] - a[2]) / vz))
        self.total = sum(self.durations)
        self.length = sum(math.dist(a, b) for a, b in zip(self.points, self.points[1:],
                                                          strict=False))
        self.elapsed = 0.0

    @property
    def done(self) -> bool:
        return self.elapsed >= self.total - 1e-9

    def advance(self, seconds: float) -> Pos:
        """Zeit weiterzählen und die neue Lage liefern."""
        self.elapsed += seconds
        t = self.elapsed
        for (a, b), d in zip(zip(self.points, self.points[1:], strict=False),
                             self.durations, strict=True):
            if t <= d and d > 1e-12:
                f = t / d
                return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f,
                        a[2] + (b[2] - a[2]) * f)
            t -= d
        return self.target


def approach(start: Pos, goal: Pos, safe_z: float, z_last: bool = False) -> list[Pos]:
    """Anfahrweg wie an der Maschine.

    Normal: erst Z freifahren (nach oben auf ``safe_z``), dann X und Y gemeinsam,
    dann Z auf das Ziel. ``z_last`` (Werkstücknullpunkt): erst X/Y gemeinsam,
    dann Z.
    """
    if z_last:
        path = [(goal[0], goal[1], start[2]), goal]
    else:
        top = max(safe_z, goal[2])
        path = [(start[0], start[1], top), (goal[0], goal[1], top), goal]
    out: list[Pos] = []
    prev = start
    for p in path:
        if math.dist(p, prev) > 1e-9:
            out.append(p)
            prev = p
    return out or [goal]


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
    arrived = Signal()
    """Eine Fahrt ist am Ziel angekommen (nicht bei Abbruch oder Kollision)."""
    point_changed = Signal(str, object)
    """Ein Punkt wurde festgelegt: Name aus :data:`POINTS` und (x, y, z)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(texts.JOG_TITLE, parent)
        self.setObjectName("jog_panel")
        self.position: Pos = (0.0, 0.0, 0.0)
        self.park: Pos = (0.0, 0.0, 0.0)
        self.limits: tuple[Pos, Pos] | None = None
        self.rapid = 6000.0
        self.rapid_z = 3000.0
        self.motion: JogMotion | None = None
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.clock = QElapsedTimer()
        self.timer.timeout.connect(self._timer_tick)

        layout = QVBoxLayout(self)
        hint = QLabel(texts.JOG_HINT)
        hint.setWordWrap(True)
        set_tone(hint, "hint")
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
        take_row = QHBoxLayout()
        for i, axis in enumerate("XYZ"):
            b = QPushButton(texts.JOG_TAKE_AXIS.format(axis=axis))
            b.setObjectName(f"jog_take_{axis.lower()}")
            b.setToolTip(texts.JOG_TAKE_AXIS_TIP.format(axis=axis))
            b.clicked.connect(lambda _=False, k=i: self.take_axis(k))
            take_row.addWidget(b)
        layout.addLayout(take_row)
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
        set_tone(pnote, "hint")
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
                if key == "zero" and axis == "Z":
                    box.setEnabled(False)  # Z = Oberseite Werkstück (berechnet)
                    box.setToolTip(texts.JOG_ZERO_Z_TIP)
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
                clamp(self.point(k), self.limits), z_last=(k == "zero")))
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
    def setup(self, park: Pos, limits: tuple[Pos, Pos] | None, rapid: float,
              rapid_z: float = 0.0) -> None:
        """Maschine übernehmen und an den Startpunkt stellen."""
        self.stop()
        self.park = park
        self.limits = limits
        self.rapid = rapid if rapid > 0 else 6000.0
        self.rapid_z = rapid_z if rapid_z > 0 else self.rapid
        self.set_pos(clamp(park, limits))
        for box, v in zip(self.target, self.position, strict=True):
            box.setValue(v)

    def sync_pos(self, pos: Pos) -> None:
        """Lage übernehmen, ohne die Maschine zu bewegen (Simulation fährt selbst)."""
        self.position = pos
        self._show_pos()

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
        self.move_to((0.0, 0.0, self.safe_z()))

    def go_park(self) -> None:
        self.move_to(clamp(self.park, self.limits))

    def jump_to_park(self) -> None:
        """Sofort an den Parkpunkt stellen, ohne zu fahren."""
        self.stop()
        self.set_pos(clamp(self.park, self.limits))

    def safe_z(self) -> float:
        """Freifahrhöhe: ganz oben im Verfahrweg."""
        return self.limits[1][2] if self.limits is not None else 124.0

    def take_axis(self, axis: int) -> None:
        """Aktuelle Koordinate einer Achse ins Zielfeld übernehmen."""
        self.target[axis].setValue(self.position[axis])

    def move_to(self, goal: Pos, z_last: bool = False, rapid: bool | None = None) -> None:
        """Ziel anfahren: erst Z frei, dann X/Y, dann Z (``z_last``: X/Y, dann Z).

        ``rapid`` None = wie das Häkchen Eilgang, sonst fest (Ablauf der Simulation)."""
        if rapid if rapid is not None else self.rapid_check.isChecked():
            fxy, fz = self.rapid, self.rapid_z
        else:
            fxy = self.feed.value()
            fz = min(fxy, self.rapid_z)
        path = approach(self.position, goal, self.safe_z(), z_last)
        self.motion = JogMotion(self.position, path, fxy, fz)
        self.clock.start()
        self.timer.start()

    def _timer_tick(self) -> None:
        """Echtzeit: die wirklich vergangene Zeit zählt, nicht der Takt."""
        seconds = self.clock.restart() / 1000.0
        self.tick(min(seconds, 0.25))

    def tick(self, seconds: float) -> None:
        if self.motion is None:
            self.timer.stop()
            return
        self.set_pos(self.motion.advance(seconds))
        if self.motion is not None and self.motion.done:  # stop() bei Kollision
            self.stop()
            self.arrived.emit()

    def stop(self) -> None:
        self.timer.stop()
        self.motion = None
