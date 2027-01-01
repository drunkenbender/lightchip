"""Fenster „Maschine bauen“: 3D-Modell aus einzelnen STL-Dateien.

Je Baugruppe ein Feld (Gestell, X, Y, Z, Spindel, Werkzeugsensor). Alle
Dateien sind am Maschinennullpunkt ausgerichtet und sitzen deshalb ohne
Ausrichten richtig.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lightchip.cam.datafiles import DataFileError, safe_file_name
from lightchip.cam.machine_model import (
    ROLES,
    PartFile,
    Plan,
    PlanCheck,
    build_model,
    check_plan,
    read_plan,
    read_solid,
)
from lightchip.ui import texts
from lightchip.ui.data_store import DataStore
from lightchip.ui.theme import set_tone

SMALL, BIG = 300.0, 10000.0
"""Außerhalb dieser Größe (mm) stimmt meist die Einheit nicht."""


class BuildMachineDialog(QDialog):
    """Maschine zusammensetzen; nach OK steht der Ordnername in :attr:`built`."""

    def __init__(self, store: DataStore, model: str = "", name: str = "",
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(texts.BUILD_TITLE)
        self.store = store
        self.built = ""
        self.result_check = PlanCheck()
        self._folder = ""
        """Zuletzt benutzter Ordner der Dateiauswahl."""
        self._meshes: dict[Path, np.ndarray] = {}
        self.files: dict[str, list[PartFile]] = {r.key: [] for r in ROLES}

        hint = QLabel(texts.BUILD_HINT)
        hint.setWordWrap(True)
        set_tone(hint, "hint")
        form = QFormLayout()
        self.name = QLineEdit()
        self.name.setObjectName("build_name")
        form.addRow(texts.BUILD_NAME, self.name)
        self.shown: dict[str, QLineEdit] = {}
        self.remove: dict[str, QPushButton] = {}
        for role in ROLES:
            shown = QLineEdit()
            shown.setReadOnly(True)
            shown.setPlaceholderText(texts.BUILD_EMPTY)
            shown.setMinimumWidth(220)
            load = QPushButton(texts.BUILD_LOAD)
            load.setObjectName(f"build_load_{role.key}")
            load.setToolTip(texts.BUILD_LOAD_TIP)
            load.setAutoDefault(False)
            load.clicked.connect(lambda _=False, k=role.key: self.choose(k))
            remove = QPushButton(texts.BUILD_REMOVE)
            remove.setAutoDefault(False)
            remove.clicked.connect(lambda _=False, k=role.key: self.set_files(k, []))
            row = QHBoxLayout()
            row.addWidget(shown, 1)
            row.addWidget(load)
            row.addWidget(remove)
            label = QLabel(texts.BUILD_ROLES[role.key])
            label.setToolTip(texts.BUILD_ROLE_TIPS[role.key])
            form.addRow(label, row)
            self.shown[role.key] = shown
            self.remove[role.key] = remove
        self.unit = QComboBox()
        self.unit.setObjectName("build_unit")
        for title, factor in texts.BUILD_UNITS:
            self.unit.addItem(title, factor)
        form.addRow(texts.BUILD_UNIT, self.unit)
        self.rotation = QComboBox()
        self.rotation.setObjectName("build_rotation")
        self.rotation.setToolTip(texts.BUILD_ROTATION_TIP)
        for angle in (0.0, 90.0, 180.0, 270.0):
            self.rotation.addItem(f"{angle:g}°", angle)
        form.addRow(texts.BUILD_ROTATION, self.rotation)
        self.table_z = QDoubleSpinBox()
        self.table_z.setRange(-10000, 10000)
        self.table_z.setDecimals(2)
        self.table_z.setSuffix(" mm")
        self.table_z.setToolTip(texts.BUILD_TABLE_Z_TIP)
        form.addRow(texts.BUILD_TABLE_Z, self.table_z)

        self.info = QLabel()
        set_tone(self.info, "hint")
        self.warning = QLabel()
        self.warning.setWordWrap(True)
        set_tone(self.warning, "warn")
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        clear = self.buttons.addButton(texts.BUILD_CLEAR,
                                       QDialogButtonBox.ButtonRole.ResetRole)
        clear.clicked.connect(self.clear)
        self.buttons.accepted.connect(self.build)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addLayout(form)
        layout.addWidget(self.info)
        layout.addWidget(self.warning)
        layout.addStretch(1)
        layout.addWidget(self.buttons)
        self.unit.currentIndexChanged.connect(self._refresh)
        self.rotation.currentIndexChanged.connect(self._refresh)
        if model:
            self._load_existing(model)
        own = model and store.model_state(model) == "own"
        self.name.setText(model if own else self._free_name(name or texts.MACHINE_DIALOG_TITLE))
        self._refresh()
        self.resize(max(self.sizeHint().width(), 620), self.sizeHint().height())

    def _free_name(self, name: str) -> str:
        """Noch freier Ordnername, der mit ``name`` beginnt."""
        base = safe_file_name(name) or texts.MACHINE_DIALOG_TITLE
        free, k = base, 2
        while self.store.model_state(free):
            free, k = f"{base} {k}", k + 1
        return free

    def _load_existing(self, model: str) -> None:
        """Teile des eingetragenen Modells zeigen, damit sich eines tauschen lässt."""
        try:
            plan = read_plan(self.store.models_dir / model)
            meshes = {f.path: read_solid(f.path) for f in plan.files}
        except (OSError, ValueError, TypeError):
            return  # unlesbar: leer anfangen
        self._meshes.update(meshes)
        for f in plan.files:
            self.files[f.role].append(f)
        for combo, value, text in (
                (self.unit, plan.factor, texts.BUILD_UNIT_OTHER.format(factor=plan.factor)),
                (self.rotation, plan.rot_z, f"{plan.rot_z:g}°")):
            if combo.findData(value) < 0:
                combo.addItem(text, value)
            combo.setCurrentIndex(combo.findData(value))
        self.table_z.setValue(plan.table_z)

    # --- Dateien ----------------------------------------------------------------
    def choose(self, role: str) -> None:
        """STL-Dateien für eine Baugruppe wählen."""
        names, _ = QFileDialog.getOpenFileNames(
            self, f"{texts.BUILD_TITLE}: {texts.BUILD_ROLES[role]}", self._folder,
            texts.BUILD_FILTER)
        if names:
            self._folder = str(Path(names[0]).parent)
            self.set_files(role, [Path(n) for n in names])

    def set_files(self, role: str, paths: list[Path]) -> None:
        """Dateien einer Baugruppe ersetzen; fehlerhafte werden gemeldet."""
        try:
            for path in paths:
                self._meshes[path] = read_solid(path)
        except (OSError, DataFileError) as exc:
            QMessageBox.warning(self, texts.TITLE_ERROR, str(exc))
            return
        self.files[role] = [PartFile(role, p) for p in paths]
        self._refresh()

    def clear(self) -> None:
        """Von vorn anfangen: keine Dateien, Vorgabewerte."""
        self.files = {r.key: [] for r in ROLES}
        self.unit.setCurrentIndex(0)
        self.rotation.setCurrentIndex(0)
        self.table_z.setValue(0.0)
        self._refresh()

    def plan(self) -> Plan:
        """Bauplan aus den Feldern."""
        return Plan(tuple(f for r in ROLES for f in self.files[r.key]),
                    float(self.unit.currentData()), float(self.rotation.currentData()),
                    self.table_z.value())

    def _refresh(self) -> None:
        for key, files in self.files.items():
            names = ", ".join(f.path.name for f in files)
            self.shown[key].setText(names)
            self.shown[key].setToolTip("\n".join(str(f.path) for f in files))
            self.remove[key].setEnabled(bool(files))
        plan = self.plan()
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(bool(plan.files))
        check = self.result_check = check_plan(plan, self._meshes)
        if not plan.files:
            self.info.clear()
            self.warning.clear()
            return
        x, y, z = check.size
        lines = [texts.BUILD_SIZE.format(x=x, y=y, z=z)]
        if self.files["spindle"] or self.files["z"]:
            lines.append(texts.BUILD_TIP_Z.format(z=check.tip_z))
        if check.sensor is not None:
            lines.append(texts.BUILD_SENSOR_AT.format(x=check.sensor[0], y=check.sensor[1]))
        self.info.setText("   |   ".join(lines).replace(".", ","))
        warnings = []
        # Die Größe sagt nur mit Gestell etwas über die Einheit aus
        if self.files["frame"] and max(check.size) < SMALL:
            warnings.append(texts.BUILD_WARN_SMALL)
        if max(check.size) > BIG:
            warnings.append(texts.BUILD_WARN_BIG)
        if not check.spindle_centered:
            warnings.append(texts.BUILD_WARN_SPINDLE)
        if not check.table_ahead:
            warnings.append(texts.BUILD_WARN_TABLE)
        self.warning.setText("\n".join(warnings))

    # --- Bauen --------------------------------------------------------------------
    def ask_replace(self, name: str) -> bool:
        """Eigenes Modell gleichen Namens ersetzen? (Tests ersetzen das)"""
        return (QMessageBox.question(self, texts.BUILD_TITLE,
                                     texts.BUILD_REPLACE.format(name=name))
                == QMessageBox.StandardButton.Yes)

    def build(self) -> None:
        """Dateien in den Maschinenordner kopieren und das Fenster schließen."""
        name = safe_file_name(self.name.text())
        if not name:
            QMessageBox.warning(self, texts.TITLE_ERROR, texts.MACHINE_NAME_BAD)
            return
        state = self.store.model_state(name)
        if state == "shipped":
            QMessageBox.warning(self, texts.TITLE_ERROR, texts.BUILD_SHIPPED.format(name=name))
            return
        if state and not self.ask_replace(name):
            return
        try:
            folder = build_model(self.store.models_dir, name, self.plan())
        except (OSError, DataFileError) as exc:
            QMessageBox.warning(self, texts.TITLE_ERROR, str(exc))
            return
        self.built = folder.name
        self.accept()
