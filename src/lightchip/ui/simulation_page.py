"""Reiter „6 Simulation“ (M8.3–M8.5).

Simuliert den erzeugten G-Code (oder eine geöffnete G-Code-Datei): Das
Werkzeug fährt die Bahn ab und trägt Material vom Rohteil ab.

In der Mitte nur die Ansicht mit dem Schieber für die
Position. Alle Bedienelemente – Anfang, Start/Pause, Einzelschritt, Bis Ende,
Tempo, Toleranz, Transparenz für Rohteil/Bahnen/Werkzeug, Laufzeit und
Prüfungen – stehen in :attr:`SimulationPage.panel`, das das Hauptfenster in
die linke Leiste (Projektmanager → Simulation) setzt. Ein Klick auf eine
Meldung springt an die Stelle.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from lightchip.cam.machine import Machine
from lightchip.cam.stock import Stock
from lightchip.cam.toolpath import ArcXY, Jump, Linear, Rapid, ToolChange
from lightchip.cam.tools import Tool
from lightchip.core.vec import Vec2
from lightchip.sim.checks import (
    DEFAULT_RAPID,
    TOOL_CHANGE_SECONDS,
    CheckWarning,
    capped,
    check,
    format_duration,
    runtime,
)
from lightchip.sim.gcode_reader import Program, parse
from lightchip.sim.heightmap import FALLBACK_TOOL, Simulator
from lightchip.sim.machine_checks import COLLISION, INCOMPLETE
from lightchip.ui import texts
from lightchip.ui.icons import icon
from lightchip.ui.sim_view import SimView
from lightchip.ui.solid_view import SolidSimView, gl_available
from lightchip.ui.theme import set_tone
from lightchip.ui.view3d import HeightmapView3D

TICK_MS = 40
TOLERANCES = (0.1, 0.25, 0.5, 1.0)
"""Rastergröße der Simulation in mm (fein = genauer, aber langsamer)."""


def _m(v: float) -> str:
    return f"{v / 1000:.1f}".replace(".", ",")


class SimulationPage(QWidget):
    """Simulation mit Materialabtrag."""

    message = Signal(str)
    project_requested = Signal()
    rewound = Signal()
    """Anfang des Programms: Hauptfenster stellt die Maschine an den Parkpunkt."""
    interrupted = Signal()
    """Angehalten, während die Maschine zum Wechselpunkt oder zurück fährt."""
    collision_found = Signal(str)
    """Die Simulation hat wegen einer Kollision angehalten (Meldung)."""
    """„Bearbeitungen simulieren“ gedrückt: Hauptfenster liefert den G-Code."""

    def __init__(
        self,
        tools: Callable[[], dict[str, Tool]],
        stock: Callable[[], Stock],
        machine: Callable[[], Machine],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.tools_source = tools
        self.stock_source = stock
        self.machine_source = machine
        self.program = Program()
        self.gcode_lines: list[str] = []
        self.sim: Simulator | None = None
        self.from_project = True
        self.stale = True
        self.warnings: list[CheckWarning] = []
        self._seeking = False

        self.view = SimView()
        self.view3d = HeightmapView3D()
        self.views = QTabWidget()
        self.views.setObjectName("sim_views")
        # Volumen-Simulation mit OpenGL; ohne OpenGL die einfache Ansicht
        self.solid: SolidSimView | None = SolidSimView() if gl_available() else None
        if self.solid is not None:
            self.views.addTab(self.solid, texts.SIM_VIEW_SOLID)
            self.solid.failed.connect(self._solid_failed)
        self.views.addTab(self.view, texts.SIM_VIEW_TOP)
        if self.solid is None:
            self.views.addTab(self.view3d, texts.SIM_VIEW_3D)
        self.views.currentChanged.connect(lambda _i: self._redraw())
        self.source_label = QLabel(texts.SIM_SOURCE_PROJECT)
        self.source_label.setObjectName("sim_source")
        self.project_button = QPushButton(texts.SIM_USE_PROJECT)
        self.project_button.setObjectName("sim_project")
        self.project_button.clicked.connect(self.project_requested.emit)
        self.open_button = QPushButton(texts.SIM_OPEN_FILE)
        self.open_button.setObjectName("sim_open")
        self.open_button.clicked.connect(self.open_file)
        self.source_label.setWordWrap(True)

        def transport(name: str, key: str, text: str, slot: object) -> QToolButton:
            b = QToolButton()
            b.setObjectName(name)
            b.setIcon(icon(key))
            b.setIconSize(QSize(26, 26))
            b.setToolTip(text)
            b.setText(text)
            b.setAutoRaise(True)
            b.clicked.connect(slot)
            return b

        self.reset_button = transport("sim_reset", "sim_rewind", texts.SIM_RESET, self.rewind)
        self.play_button = transport("sim_play", "sim_play", texts.SIM_START, self.toggle_play)
        self.step_button = transport("sim_step", "sim_step", texts.SIM_STEP, self.single_step)
        self.end_button = transport("sim_end", "sim_end", texts.SIM_TO_END, self.to_end)
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setObjectName("sim_speed")
        self.speed.setRange(1, 100)
        self.speed.setValue(30)  # 40 ist zum Zusehen zu schnell
        controls = QHBoxLayout()
        for b in (self.reset_button, self.play_button, self.step_button, self.end_button):
            controls.addWidget(b)
        controls.addStretch(1)

        self.position = QSlider(Qt.Orientation.Horizontal)
        self.position.setObjectName("sim_position")
        self.position.valueChanged.connect(self._seek)
        self.position_label = QLabel()
        self.line_label = QLabel()
        self.line_label.setObjectName("sim_line")
        self.line_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        # Mitte: nur die Ansicht mit Positionsschieber
        left = QVBoxLayout(self)
        left.setContentsMargins(4, 4, 4, 4)
        left.addWidget(self.views, 1)
        if self.solid is not None:
            solid = self.solid
            # Ansichtsknöpfe für die 3D-Simulation (Maus: drehen/schieben/zoomen)
            corner = QWidget()
            views_row = QHBoxLayout(corner)
            views_row.setContentsMargins(0, 0, 4, 0)
            for text, az, el in texts.SIM_VIEWS:
                view_button = QPushButton(text)
                view_button.setFlat(True)
                view_button.clicked.connect(
                    lambda _=False, a=az, e=el: solid.set_view(a, e))
                views_row.addWidget(view_button)
            self.views.setCornerWidget(corner)
        left.addWidget(self.position)
        row = QHBoxLayout()
        row.addWidget(self.position_label)
        row.addWidget(self.line_label, 1)
        # aktuelle Spindelposition sehen
        self.spindle_label = QLabel()
        self.spindle_label.setObjectName("sim_spindle")
        row.addWidget(self.spindle_label)
        left.addLayout(row)

        self.tolerance = QComboBox()
        self.tolerance.setObjectName("sim_tolerance")
        for cell in TOLERANCES:
            self.tolerance.addItem(f"{cell:g} mm".replace(".", ","), cell)
        self.tolerance.setCurrentIndex(TOLERANCES.index(0.25))
        self.tolerance.setToolTip(texts.SIM_TOLERANCE_TIP)
        self.tolerance.currentIndexChanged.connect(lambda _i: self._reload())
        self.stop_box = QCheckBox(texts.SIM_STOP)
        self.stop_box.setObjectName("sim_stop")
        self.stop_box.setToolTip(texts.SIM_STOP_TIP)
        self.stop_box.setChecked(True)
        self.stop_box.toggled.connect(lambda _on: self._set_stops())
        self.alpha: dict[str, QSlider] = {}
        alpha_box = QGroupBox(texts.SIM_TRANSPARENCY)
        form = QFormLayout(alpha_box)
        for key, label in (("stock", texts.SIM_ALPHA_STOCK), ("paths", texts.SIM_ALPHA_PATHS),
                           ("tool", texts.SIM_ALPHA_TOOL)):
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setObjectName(f"sim_alpha_{key}")
            slider.setRange(0, 100)
            slider.setValue(0)
            slider.setToolTip(texts.SIM_ALPHA_TIP)
            slider.valueChanged.connect(self._apply_alpha)
            form.addRow(label, slider)
            self.alpha[key] = slider

        self.runtime_label = QLabel()
        self.runtime_label.setObjectName("sim_runtime")
        self.runtime_label.setWordWrap(True)
        self.runtime_detail = QLabel()
        self.runtime_detail.setWordWrap(True)
        self.runtime_detail.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.notes = QLabel()
        self.notes.setObjectName("sim_notes")
        self.notes.setWordWrap(True)
        self.checks = QListWidget()
        self.checks.setObjectName("sim_checks")
        self.checks.setWordWrap(True)
        self.checks.itemClicked.connect(self._check_clicked)
        check_box = QGroupBox(texts.SIM_CHECKS)
        cl = QVBoxLayout(check_box)
        hint = QLabel(texts.SIM_CHECKS_HINT)
        hint.setWordWrap(True)
        hint.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        cl.addWidget(hint)
        cl.addWidget(self.checks)
        safety = QLabel(texts.SIM_SAFETY)
        safety.setWordWrap(True)
        set_tone(safety, "warn")

        # Linke Leiste (Projektmanager → Simulation): alle Bedienelemente
        self.panel = QWidget()
        self.panel.setObjectName("sim_panel")
        side = QVBoxLayout(self.panel)
        side.setContentsMargins(6, 6, 6, 6)
        side.addWidget(self.source_label)
        side.addWidget(self.project_button)
        side.addWidget(self.open_button)
        side.addLayout(controls)
        speed_form = QFormLayout()
        speed_form.addRow(texts.SIM_SPEED, self.speed)
        speed_form.addRow(texts.SIM_TOLERANCE, self.tolerance)
        speed_form.addRow(self.stop_box)
        side.addLayout(speed_form)
        side.addWidget(alpha_box)
        side.addWidget(self.runtime_label)
        side.addWidget(self.runtime_detail)
        side.addWidget(self.notes)
        side.addWidget(check_box, 1)
        side.addWidget(safety)

        self._last: tuple[str, str | None] | None = None
        self.machine_check: Callable[[], list[CheckWarning]] | None = None
        """Prüft das Programm gegen Maschine und Spannmittel (setzt das Hauptfenster)."""
        self.crashes: list[CheckWarning] = []
        """Alle Kollisionen des Programms; dort hält das Abspielen an."""
        self._program_warnings: list[CheckWarning] = []
        self.machine_pos: Callable[[tuple[float, float, float]],
                                   tuple[float, float, float] | None] | None = None
        """Werkzeuglage (Werkstück) → Maschinenlage, None ohne Maschine (Hauptfenster)."""
        self.sequence: Callable[[str, int, Callable[[], None]], None] | None = None
        """Ablauf an der Maschine: ``sequence(ereignis, werkzeug, weiter)``
        mit ereignis "tool" (vor jedem Werkzeugwechsel: zum Wechselpunkt, fragen,
        anfahren; dann ``weiter``) bzw. "end" (zurück zum Wechselpunkt)."""
        self._waiting = False
        self._machine_shown = False
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.clock = QElapsedTimer()
        self.timer.timeout.connect(self._tick)
        self._update_controls()

    # --- Laden -------------------------------------------------------------------
    def tools_by_number(self) -> dict[int, Tool]:
        out: dict[int, Tool] = {}
        for t in self.tools_source().values():
            out.setdefault(t.number, t)
        return out

    def load_gcode(self, text: str, source: str | None = None) -> None:
        """G-Code lesen, ganz durchrechnen (Prüfungen) und das Ergebnis zeigen."""
        self.timer.stop()
        self.from_project = source is None
        self.stale = False
        self._last = (text, source)
        self.source_label.setText(source or texts.SIM_SOURCE_PROJECT)
        self.program = parse(text)
        self.gcode_lines = text.splitlines()
        tools = self.tools_by_number()
        stock = self.stock_source()
        machine = self.machine_source()
        self.sim = Simulator(self.program.moves, stock, tools, self.cell())
        self.sim.step(len(self.program.moves) + 1)
        found = check(self.program.moves, machine, tools, stock, self.sim)
        read = [CheckWarning("read", texts.SIM_READ_LINE.format(line=w.line, text=w.text))
                for w in self.program.warnings]
        if self.program.skipped:
            read.insert(0, CheckWarning(INCOMPLETE, texts.SIM_READ_INCOMPLETE.format(
                count=self.program.skipped)))
        self._program_warnings = [*capped(read), *found]
        self.refresh_machine_checks()
        self._show_runtime(machine)
        notes: list[str] = []
        if self.sim.unknown_tools:
            notes.append(texts.SIM_UNKNOWN_TOOLS.format(
                tools=", ".join(f"T{n}" for n in sorted(self.sim.unknown_tools))
            ))
        if self.program.warnings:
            w = self.program.warnings[0]
            notes.append(texts.SIM_READ_WARNINGS.format(
                count=len(self.program.warnings), first=f"Zeile {w.line}: {w.text}"
            ))
        if not self.program.moves:
            notes.append(texts.SIM_EMPTY)
        self.notes.setText("\n".join(notes))
        self.notes.setVisible(bool(notes))
        self.view.set_moves(self.program.moves)
        self.view.mark = None
        self.view._fitted = False
        self.view.set_heightmap(self.sim.hm)
        self.view3d.set_heightmap(self.sim.hm)
        if self.solid is not None:
            self.solid.set_moves(self.program.moves)
            self.solid.set_heightmap(self.sim.hm)
        # vor dem Abspielen das unbearbeitete Rohteil zeigen
        self.sim.reset()
        self.view.set_heightmap(self.sim.hm)
        self.view3d.set_heightmap(self.sim.hm)
        if self.solid is not None:
            self.solid.set_heightmap(self.sim.hm)
        self._seeking = True
        self.position.setRange(0, len(self.program.moves))
        self.position.setValue(0)
        self._seeking = False
        self._show_position()

    def cell(self) -> float:
        """Gewählte Toleranz = Rastergröße der Simulation in mm."""
        return float(self.tolerance.currentData() or 0.25)

    def _reload(self) -> None:
        if self._last is not None:
            self.load_gcode(*self._last)

    def _apply_alpha(self) -> None:
        """Transparenz-Schieber: 0 = deckend, 100 = unsichtbar."""
        self.view.alpha = {k: 1.0 - s.value() / 100.0 for k, s in self.alpha.items()}
        self.view.update()
        if self.solid is not None:
            self.solid.alpha = dict(self.view.alpha, paths=self.view.alpha["paths"] * 0.3)
            self.solid.update()

    def mark_stale(self) -> None:
        if self.from_project:
            self.stale = True

    def open_file(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, texts.SIM_OPEN_FILE, str(Path.home()), texts.SIM_OPEN_FILTER
        )
        if name:
            self.load_file(Path(name))

    def load_file(self, path: Path) -> None:
        text = path.read_bytes().decode("latin-1")
        self.load_gcode(text, texts.SIM_SOURCE_FILE.format(name=path.name))

    def _show_runtime(self, machine: Machine) -> None:
        rt = runtime(self.program.moves, machine)
        text = texts.SIM_RUNTIME.format(time=format_duration(rt.seconds))
        if rt.rapid_assumed:
            text += texts.SIM_RUNTIME_ASSUMED.format(rapid=int(DEFAULT_RAPID))
        self.runtime_label.setText(text)
        self.runtime_detail.setText(texts.SIM_RUNTIME_DETAIL.format(
            feed=_m(rt.feed_length), rapid=_m(rt.rapid_length), changes=rt.tool_changes,
            tc=int(TOOL_CHANGE_SECONDS),
        ))

    def _fill_checks(self) -> None:
        self.checks.clear()
        if not self.warnings:
            self.checks.addItem(texts.SIM_CHECKS_NONE)
            return
        for w in self.warnings:
            prefix = ""
            if 0 <= w.index < len(self.program.lines):
                prefix = f"Zeile {self.program.lines[w.index]}: "
            item = QListWidgetItem(prefix + w.text)
            item.setData(Qt.ItemDataRole.UserRole, w)
            self.checks.addItem(item)

    # --- Abspielen -----------------------------------------------------------
    def _update_controls(self) -> None:
        has = self.sim is not None and bool(self.program.moves)
        for b in (self.reset_button, self.play_button, self.step_button, self.end_button):
            b.setEnabled(has)
        # An den Parkpunkt geht es auch ohne Programm, sobald eine Maschine da ist
        self.reset_button.setEnabled(has or self._machine_shown)
        self.position.setEnabled(has)

    def set_machine_shown(self, on: bool) -> None:
        self._machine_shown = on
        self.refresh_machine_checks()
        self._update_controls()

    def _show_position(self, spindle: bool = True) -> None:
        self._update_controls()
        if self.sim is None:
            return
        idx = self.sim.index
        total = len(self.program.moves)
        self.position_label.setText(texts.SIM_POSITION.format(index=idx, total=total))
        last = idx - 1
        if 0 <= last < len(self.program.lines):
            n = self.program.lines[last]
            text = self.gcode_lines[n - 1] if 0 < n <= len(self.gcode_lines) else ""
            self.line_label.setText(texts.SIM_LINE.format(line=n, text=text.strip()))
        else:
            self.line_label.setText("")
        tool = self.current_tool()
        self.view.set_position(idx, self.sim.pos, tool.diameter / 2 if tool is not None else 0.0)
        if spindle:
            self._show_spindle()
        if not self._seeking:
            self._seeking = True
            self.position.setValue(idx)
            self._seeking = False

    def _show_spindle(self) -> None:
        pos = self.sim.pos if self.sim is not None else None
        if pos is None:
            self.spindle_label.setText("")
            return
        machine = self.machine_pos(pos) if self.machine_pos is not None else None
        if machine is not None:
            self.spindle_label.setText(texts.SIM_SPINDLE_MACHINE.format(
                x=machine[0], y=machine[1], z=machine[2]))
        else:
            self.spindle_label.setText(texts.SIM_SPINDLE_WORK.format(x=pos[0], y=pos[1], z=pos[2]))

    def _set_playing(self, on: bool) -> None:
        self.play_button.setIcon(icon("sim_pause" if on else "sim_play"))
        self.play_button.setText(texts.SIM_PAUSE if on else texts.SIM_START)
        self.play_button.setToolTip(self.play_button.text())

    def _solid_failed(self) -> None:
        """OpenGL ging doch nicht: einfache 3D-Ansicht statt der Volumensimulation."""
        if self.solid is None:
            return
        self.views.removeTab(self.views.indexOf(self.solid))
        corner = self.views.cornerWidget()
        if corner is not None:
            corner.hide()
        self.solid.deleteLater()
        self.solid = None
        self.views.addTab(self.view3d, texts.SIM_VIEW_3D)
        self.views.setCurrentWidget(self.view3d)
        self._redraw()

    def show_3d(self) -> None:
        """3D-Ansicht zeigen (Rohteil mit allen Taschen)."""
        self.views.setCurrentWidget(self.solid if self.solid is not None else self.view3d)

    def _redraw(self) -> None:
        if self.sim is not None:
            self.view.set_heightmap(self.sim.hm)
            if self.views.currentWidget() is self.view3d:
                self.view3d.set_heightmap(self.sim.hm)
            if self.solid is not None:
                self.solid.set_heightmap(self.sim.hm)
                self.solid.set_tool(self.current_tool(), self.sim.pos)
        self._show_position()

    def rewind(self) -> None:
        """Zum Anfang: Rohteil unbearbeitet, Spindel am Parkpunkt der Maschine."""
        self.timer.stop()
        self._waiting = False
        self._set_playing(False)
        if self.sim is not None:
            self.sim.reset()
            self.view.mark = None
        self._redraw()
        self.rewound.emit()

    def show_machine_spindle(self, pos: tuple[float, float, float]) -> None:
        """Maschinenlage anzeigen, solange das Programm noch nicht läuft."""
        self.spindle_label.setText(texts.SIM_SPINDLE_MACHINE.format(x=pos[0], y=pos[1], z=pos[2]))

    def current_tool(self) -> Tool | None:
        """Werkzeug in der Spindel. Vor dem ersten Werkzeugwechsel ist noch keins
        bekannt: dann das erste der Bibliothek, wie im Bild."""
        sim = self.sim
        if sim is not None and (sim.tool is not FALLBACK_TOOL or sim.unknown_tools):
            return sim.tool
        return next(iter(self.tools_source().values()), None)

    def refresh_machine_checks(self) -> None:
        """Kollisionen neu rechnen (Programm, Spannmittel, Nullpunkt oder Maschine neu)."""
        found = (self.machine_check() if self.machine_check is not None and self.program.moves
                 else [])
        self.crashes = [w for w in found if w.kind == COLLISION]
        self.warnings = [*capped(found), *self._program_warnings]
        self._set_stops()
        self._fill_checks()

    def _set_stops(self) -> None:
        if self.sim is not None:
            self.sim.stops = ({w.index: w.fraction for w in self.crashes}
                              if self.stop_box.isChecked() else {})

    def _report_crash(self, index: int) -> None:
        for w in self.crashes:
            if w.index == index:
                self.collision_found.emit(texts.MSG_SIM_COLLISION.format(text=w.text))

    def pause(self) -> None:
        """Ablauf anhalten; ein wartender Werkzeugwechsel darf nicht fortsetzen."""
        self.timer.stop()
        waiting, self._waiting = self._waiting, False
        self._set_playing(False)
        if waiting:
            self.interrupted.emit()

    def insert_tool(self) -> None:
        """Werkzeug am Wechselpunkt eingesetzt: gleich zeigen, nicht erst nach der Anfahrt.

        Die Maschine bleibt dabei stehen, wo sie ist.
        """
        if self.sim is None or self.sim.pending_tool_change is None:
            return
        self.sim.take_tool_change()
        if self.solid is not None:
            self.solid.set_tool(self.current_tool(), self.sim.pos)
        self._show_position(spindle=False)

    def toggle_play(self) -> None:
        if self.timer.isActive() or self._waiting:
            self.pause()
            return
        if self.sim is not None and self.sim.done:
            self.sim.reset()
        if self.sim is not None:
            self.sim.hold_tool_changes = self.sequence is not None
            self.sim.resume()
        self._resume()

    def _resume(self) -> None:
        self._waiting = False
        self.clock.start()
        self.timer.start()
        self._set_playing(True)

    def _wait_for_machine(self, event: str, tool: int) -> None:
        """Abspielen ruht, solange die Maschine (nur Simulation) fährt bzw. gefragt wird."""
        assert self.sequence is not None
        self.timer.stop()
        self._waiting = True
        sim = self.sim
        change = sim.pending_tool_change if sim is not None else None

        def go_on() -> None:
            if not self._waiting:
                return  # inzwischen angehalten
            if event == "tool" and sim is not None:
                if change is not None and sim.pending_tool_change is change:
                    sim.take_tool_change()  # noch nicht durch insert_tool geschehen
                self._redraw()
            self._resume()

        def finished() -> None:
            self._waiting = False
            self._set_playing(False)

        self.sequence(event, tool, go_on if event == "tool" else finished)

    def single_step(self) -> None:
        self.pause()
        sim = self.sim
        if sim is not None:
            change = self._next_tool_change()
            if change is None:
                sim.step(1)
            else:
                sim.run_to(change + 1)  # das neue Werkzeug ist ein eigener Schritt
        self._redraw()
        self._place_machine()

    def _next_tool_change(self) -> int | None:
        """Index des Werkzeugwechsels, wenn er vor der nächsten Bewegung kommt."""
        sim = self.sim
        if sim is None or sim.rest or sim.halted is not None:
            return None
        for k in range(sim.index, len(sim.moves)):
            if isinstance(sim.moves[k], ToolChange):
                return k
            if isinstance(sim.moves[k], (Rapid, Linear, ArcXY, Jump)):
                return None
        return None

    def _place_machine(self) -> None:
        """Nach einem Sprung im Programm: Maschine ans Werkzeug stellen.

        Vor der ersten Bewegung ist der Ort des Werkzeugs unbekannt. Dann steht die
        Maschine am Parkpunkt und nicht im Nullpunkt auf dem Tisch.
        """
        if self.sim is None:
            return
        if self.sim.pos is None:
            self.rewound.emit()
        elif self.solid is not None:
            self.solid.set_machine_pos(None)

    def to_end(self) -> None:
        self.pause()
        if self.sim is not None:
            self.sim.step(len(self.program.moves) + 1)
        self._redraw()
        self._place_machine()

    def mm_per_tick(self) -> float:
        """Weglänge je Takt: Tempo 1 → 0,5 mm, Tempo 100 → etwa 2 m."""
        v = self.speed.value()
        return float(0.5 * 1.087 ** v)

    def _tick(self) -> None:
        sim = self.sim
        if sim is not None and self.sequence is not None and sim.hold_tool_changes:
            change = sim.pending_tool_change
            if change is not None:
                self._wait_for_machine("tool", change.tool)
                return
            if sim.done:
                sim.hold_tool_changes = False
                self._wait_for_machine("end", 0)
                return
        if sim is None or sim.done:
            self.timer.stop()
            self._set_playing(False)
            return
        # zählt die echte Zeit, auch
        # wenn das Zeichnen (Maschine in 3D) länger als ein Takt dauert
        ticks = self.clock.restart() / TICK_MS if self.clock.isValid() else 1.0
        sim.advance(self.mm_per_tick() * min(max(ticks, 1.0), 10.0))
        self._redraw()
        if sim.halted is not None:  # Kollision: stehen bleiben, Teile sind rot
            self.timer.stop()
            self._set_playing(False)
            self._report_crash(sim.halted)

    def _seek(self, value: int) -> None:
        if self._seeking or self.sim is None:
            return
        self.pause()
        self.sim.run_to(value)
        self._redraw()
        self._place_machine()

    def _check_clicked(self, item: QListWidgetItem) -> None:
        w = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(w, CheckWarning) or self.sim is None:
            return
        self.pause()
        if w.index >= 0:
            if w.kind == COLLISION:
                self.sim.run_to_stop(w.index, w.fraction)
            else:
                self.sim.run_to(w.index + 1)
            self.view.mark = Vec2(w.x, w.y)
        self._redraw()
        self._place_machine()
