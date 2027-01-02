"""Dialog Maschine (M6.2): alle Felder der Maschinendatei."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from lightchip.cam.datafiles import safe_file_name
from lightchip.cam.machine import Machine
from lightchip.ui import texts
from lightchip.ui.data_store import DataStore
from lightchip.ui.dialogs.build_machine_dialog import BuildMachineDialog
from lightchip.ui.theme import set_tone

FRAME = 48
"""Platz für Titelleiste und Fensterrand in Pixeln."""


def _spin(lo: float, hi: float, decimals: int, suffix: str) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(lo, hi)
    box.setDecimals(decimals)
    box.setSuffix(suffix)
    return box


class MachineDialog(QDialog):
    """Maschine bearbeiten. ``machine()`` liefert das Ergebnis.

    Mit ``store`` gibt es zusätzlich „Maschine bauen“ und „Speichern unter“;
    danach steht in ``built`` das neue 3D-Modell und in ``saved_as`` der Dateiname.
    """

    def __init__(self, machine: Machine, parent: QWidget | None = None,
                 models: Sequence[str] = (), store: DataStore | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(texts.MACHINE_DIALOG_TITLE)
        self._base = machine
        self._store = store
        self.built = ""
        self.saved_as = ""
        form = QFormLayout()
        self.name = QLineEdit(machine.name)
        self.id_label = QLabel(machine.id)
        form.addRow(texts.MACHINE_NAME, self.name)
        form.addRow(texts.MACHINE_ID, self.id_label)
        self.travel: dict[str, tuple[QDoubleSpinBox, QDoubleSpinBox]] = {}
        for axis, rng in (("X", machine.travel_x), ("Y", machine.travel_y),
                          ("Z", machine.travel_z)):
            lo, hi = _spin(-10000, 10000, 3, " mm"), _spin(-10000, 10000, 3, " mm")
            lo.setValue(rng[0])
            hi.setValue(rng[1])
            row = QHBoxLayout()
            row.addWidget(QLabel(texts.MACHINE_FROM))
            row.addWidget(lo)
            row.addWidget(QLabel(texts.MACHINE_TO))
            row.addWidget(hi)
            form.addRow(texts.MACHINE_TRAVEL.format(axis=axis), row)
            self.travel[axis] = (lo, hi)
        self.max_rpm = _spin(0, 100000, 0, " 1/min")
        self.max_rpm.setValue(machine.max_rpm)
        self.max_rpm.setObjectName("machine_max_rpm")
        self.max_feed = _spin(0, 200000, 0, " mm/min")
        self.max_feed.setValue(machine.max_feed)
        self.rapid = _spin(0, 200000, 0, " mm/min")
        self.rapid.setValue(machine.rapid_feed)
        self.slots = QSpinBox()
        self.slots.setRange(0, 500)
        self.slots.setValue(machine.tool_slots)
        self.tc_command = QLineEdit(machine.tool_change_command)
        self.work_offsets = QLineEdit(" ".join(machine.work_offsets))
        self.safe_z = _spin(-1000, 1000, 3, " mm")
        self.safe_z.setValue(machine.safe_z)
        self.retract = QLineEdit(machine.retract)
        self.post = QLineEdit(machine.postprocessor)
        self.arc_mode = QComboBox()
        self.arc_mode.addItems(["IJ", "R"])
        self.arc_mode.setCurrentText(machine.arc_mode)
        self.decimals = QSpinBox()
        self.decimals.setRange(0, 6)
        self.decimals.setValue(machine.decimals)
        self.prog_digits = QSpinBox()
        self.prog_digits.setRange(1, 8)
        self.prog_digits.setValue(machine.program_number_digits)
        form.addRow(texts.MACHINE_MAX_RPM, self.max_rpm)
        form.addRow(texts.MACHINE_MAX_FEED, self.max_feed)
        form.addRow(texts.MACHINE_RAPID, self.rapid)
        self.rapid_z = _spin(0, 200000, 0, " mm/min")
        self.rapid_z.setValue(machine.rapid_feed_z)
        self.rapid_z.setSpecialValueText(texts.MACHINE_RAPID_Z_SAME)
        form.addRow(texts.MACHINE_RAPID_Z, self.rapid_z)
        form.addRow(texts.MACHINE_SLOTS, self.slots)
        form.addRow(texts.MACHINE_TC_COMMAND, self.tc_command)
        form.addRow(texts.MACHINE_WORK_OFFSETS, self.work_offsets)
        form.addRow(texts.MACHINE_SAFE_Z, self.safe_z)
        form.addRow(texts.MACHINE_RETRACT, self.retract)
        form.addRow(texts.MACHINE_POST, self.post)
        form.addRow(texts.MACHINE_ARC_MODE, self.arc_mode)
        form.addRow(texts.MACHINE_DECIMALS, self.decimals)
        form.addRow(texts.MACHINE_PROG_DIGITS, self.prog_digits)
        # Werkzeuglängensensor und Spindel
        self.sensor_x = _spin(-10000, 10000, 3, " mm")
        self.sensor_x.setValue(machine.tool_sensor[0])
        self.sensor_y = _spin(-10000, 10000, 3, " mm")
        self.sensor_y.setValue(machine.tool_sensor[1])
        sensor = QHBoxLayout()
        sensor.addWidget(QLabel("X"))
        sensor.addWidget(self.sensor_x)
        sensor.addWidget(QLabel("Y"))
        sensor.addWidget(self.sensor_y)
        form.addRow(texts.MACHINE_SENSOR, sensor)
        self.spindle = QLineEdit(machine.spindle)
        self.spindle.setPlaceholderText(texts.MACHINE_SPINDLE_HINT)
        form.addRow(texts.MACHINE_SPINDLE, self.spindle)
        self.spindle_power = _spin(0, 100, 2, " kW")
        self.spindle_power.setValue(machine.spindle_power)
        form.addRow(texts.MACHINE_SPINDLE_POWER, self.spindle_power)
        park = QHBoxLayout()
        self.park: list[QDoubleSpinBox] = []
        for axis, value in zip("XYZ", machine.park, strict=True):
            box = _spin(-10000, 10000, 1, " mm")
            box.setValue(value)
            box.setObjectName(f"park_{axis.lower()}")
            park.addWidget(QLabel(axis))
            park.addWidget(box)
            self.park.append(box)
        form.addRow(texts.MACHINE_PARK, park)
        self.model = QComboBox()
        self.model.setObjectName("machine_model")
        self.model.addItem(texts.MACHINE_MODEL_NONE, "")
        for name in sorted({*models, *([machine.model] if machine.model else [])}):
            self.model.addItem(name, name)
        self.model.setCurrentIndex(max(self.model.findData(machine.model), 0))
        self.model.setToolTip(texts.MACHINE_MODEL_TIP)
        model_row = QHBoxLayout()
        model_row.addWidget(self.model, 1)
        self.build_button = QPushButton(texts.MACHINE_BUILD)
        self.build_button.setObjectName("machine_build")
        self.build_button.setToolTip(texts.MACHINE_BUILD_TIP)
        self.build_button.setAutoDefault(False)
        self.build_button.clicked.connect(self.build_machine)
        self.build_button.setVisible(store is not None)
        model_row.addWidget(self.build_button)
        form.addRow(texts.MACHINE_MODEL, model_row)
        hint = QLabel(texts.MACHINE_ZERO_HINT)
        set_tone(hint, "hint")
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        if store is not None:
            save_as = buttons.addButton(texts.MACHINE_SAVE_AS,
                                        QDialogButtonBox.ButtonRole.ActionRole)
            save_as.setObjectName("machine_save_as")
            save_as.setToolTip(texts.MACHINE_SAVE_AS_TIP)
            save_as.clicked.connect(self.save_as)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        # Die Felder scrollen, OK und Abbrechen bleiben immer sichtbar.
        page = QWidget()
        page.setLayout(form)
        self.fields_area = QScrollArea()
        self.fields_area.setFrameShape(QFrame.Shape.NoFrame)
        self.fields_area.setWidgetResizable(True)
        self.fields_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.fields_area.setWidget(page)
        bar = self.fields_area.verticalScrollBar().sizeHint().width()
        self.fields_area.setMinimumWidth(page.minimumSizeHint().width() + bar)
        layout = QVBoxLayout(self)
        layout.addWidget(self.fields_area, 1)
        layout.addWidget(hint)
        layout.addWidget(buttons)
        margins = layout.contentsMargins()
        rest = (margins.top() + margins.bottom() + 2 * layout.spacing()
                + hint.sizeHint().height() + buttons.sizeHint().height())
        room = self.screen().availableGeometry().height() - FRAME
        self.resize(self.sizeHint().width(), min(page.sizeHint().height() + rest, room))

    # --- Maschine bauen, Speichern unter -------------------------------------------
    def build_machine(self) -> None:
        """Fenster „Maschine bauen“ öffnen und das neue Modell eintragen."""
        if self._store is None:
            return
        dialog = BuildMachineDialog(self._store, str(self.model.currentData() or ""),
                                    self.name.text(), self)
        if dialog.exec():
            self.use_model(dialog)

    def use_model(self, dialog: BuildMachineDialog) -> None:
        """Gebautes Modell wählen; fehlende Sensorlage aus dem Modell übernehmen."""
        self.built = dialog.built
        if self.model.findData(self.built) < 0:
            self.model.addItem(self.built, self.built)
        self.model.setCurrentIndex(self.model.findData(self.built))
        sensor = dialog.result_check.sensor
        if sensor is not None and not (self.sensor_x.value() or self.sensor_y.value()):
            self.sensor_x.setValue(sensor[0])
            self.sensor_y.setValue(sensor[1])

    def ask_file_name(self, suggestion: str) -> str | None:
        """Dateiname erfragen; None = abgebrochen (Tests ersetzen das)."""
        text, ok = QInputDialog.getText(self, texts.MACHINE_SAVE_AS_TITLE,
                                        texts.MACHINE_SAVE_AS_LABEL,
                                        QLineEdit.EchoMode.Normal, suggestion)
        return text if ok else None

    def save_as(self) -> None:
        """Als neue Maschine speichern; vorhandene Dateien werden nie überschrieben."""
        if self._store is None:
            return
        text: str | None = self.name.text()
        while True:
            text = self.ask_file_name(text or "")
            if text is None:
                return
            name = safe_file_name(text.strip().removesuffix(".json"))
            if not name:
                message = texts.MACHINE_NAME_BAD
            elif self._store.machine_exists(name):
                message = texts.MACHINE_NAME_TAKEN.format(name=name)
            else:
                break
            QMessageBox.warning(self, texts.TITLE_ERROR, message)
        self.saved_as = name
        # Zwei gleich benannte Maschinen ließen sich in der Liste nicht unterscheiden
        if self.name.text().strip() in {"", *(m.name for m in self._store.machines.values())}:
            self.name.setText(name)
        self.accept()

    def machine_with_model(self) -> Machine:
        """Unveränderte Maschine, nur mit dem gebauten Modell und seinem Sensor."""
        sensor = self._base.tool_sensor
        if not any(sensor):
            sensor = (self.sensor_x.value(), self.sensor_y.value())
        return replace(self._base, model=self.built, tool_sensor=sensor)

    def machine(self) -> Machine:
        """Maschine aus den Feldern."""
        tx, ty, tz = ((lo.value(), hi.value()) for lo, hi in self.travel.values())
        offsets = tuple(w for w in self.work_offsets.text().replace(",", " ").split() if w)
        return Machine(
            id=self.saved_as or self._base.id,
            name=self.name.text().strip() or self._base.name,
            travel_x=tx,
            travel_y=ty,
            travel_z=tz,
            max_rpm=self.max_rpm.value(),
            max_feed=self.max_feed.value(),
            rapid_feed=self.rapid.value(),
            rapid_feed_z=self.rapid_z.value(),
            tool_slots=self.slots.value(),
            tool_change_command=self.tc_command.text().strip(),
            work_offsets=offsets or self._base.work_offsets,
            safe_z=self.safe_z.value(),
            retract=self.retract.text().strip(),
            postprocessor=self.post.text().strip() or self._base.postprocessor,
            arc_mode=self.arc_mode.currentText(),
            decimals=self.decimals.value(),
            program_number_digits=self.prog_digits.value(),
            tool_sensor=(self.sensor_x.value(), self.sensor_y.value()),
            tool_sensor_z=self._base.tool_sensor_z,
            spindle=self.spindle.text().strip(),
            spindle_power=self.spindle_power.value(),
            model=str(self.model.currentData() or ""),
            park=(self.park[0].value(), self.park[1].value(), self.park[2].value()),
        )
