"""Werkzeugbibliothek, Materialtabelle und Maschinen des Benutzers (M6).

Hält die Daten aus dem Benutzerordner im Speicher und meldet Änderungen per
Signal, damit Reiter und Statuszeile sich anpassen.
"""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QObject, QStandardPaths, Signal

from lightchip import APP_NAME, OLD_DATA_NAME
from lightchip.cam.datafiles import (
    GEOMETRY_DIR,
    DataFileError,
    default_data_dir,
    ensure_user_data,
    write_json,
)
from lightchip.cam.machine import DEFAULT_MACHINE, OLD_IDS, Machine, load_machines, save_machine
from lightchip.cam.machine_folder import PARTS_DIR, default_machine_dir, prepare, take_over
from lightchip.cam.templates import (
    Template,
    load_templates,
    migrate_templates,
    save_templates,
)
from lightchip.cam.tools import (
    CATALOG_IMPORT,
    Material,
    Tool,
    catalog_tools,
    delete_tool,
    find_material,
    load_materials,
    load_tools,
    save_materials,
    save_tool,
)


def default_user_dir() -> Path:
    """Benutzerordner (Windows: %LOCALAPPDATA%\\Lightchip, Linux: ~/.local/share/Lightchip)."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    folder, old = Path(base) / APP_NAME, Path(base) / OLD_DATA_NAME
    # Ließ sich der alte Ordner nicht übernehmen, mit ihm weiterarbeiten statt bei null.
    return old if old.is_dir() and not folder.exists() else folder


class DataStore(QObject):
    """Werkzeuge, Materialien und Maschinen."""

    tools_changed = Signal()
    materials_changed = Signal()
    machines_changed = Signal()
    templates_changed = Signal()

    def __init__(self, user_dir: Path | None = None, parent: QObject | None = None,
                 machine_dir: Path | None = None) -> None:
        super().__init__(parent)
        self.dir = user_dir or default_user_dir()
        self.machine_dir = machine_dir or (default_machine_dir(self.dir) if user_dir is None
                                           else self.dir)
        """Maschinen, 3D-Modelle und Bauteile; unter Windows je PC statt je Benutzer."""
        self._folder_error = ""
        self._open_machine_dir()
        self.tools: dict[str, Tool] = {}
        self.materials: list[Material] = []
        self.machines: dict[str, Machine] = {}
        self.templates: list[Template] = []
        self.errors: list[str] = []
        """Meldungen zu Dateien, die nicht gelesen werden konnten."""
        self.reload()

    @property
    def tools_dir(self) -> Path:
        return self.dir / "tools"

    @property
    def machines_dir(self) -> Path:
        return self.machine_dir / "machines"

    @property
    def parts_dir(self) -> Path:
        """Eigene STL-Dateien für „Maschine bauen“, auch in Unterordnern je Maschine."""
        return self.machine_dir / PARTS_DIR

    @property
    def geometry_dir(self) -> Path:
        """Austauschbare STL-Körper: maschinen/<name>/, fraeser/, spannmittel/."""
        return self.machine_dir / GEOMETRY_DIR

    @property
    def models_dir(self) -> Path:
        return self.geometry_dir / "maschinen"

    @property
    def materials_path(self) -> Path:
        return self.dir / "materials.json"

    @property
    def templates_path(self) -> Path:
        return self.dir / "templates.json"

    def _open_machine_dir(self) -> None:
        """Maschinenordner vorbereiten; geht das nicht, gilt der Benutzerordner."""
        if self.machine_dir == self.dir:
            return
        folder = self.machine_dir
        if not prepare(folder):
            self.machine_dir = self.dir
            self._folder_error = (f"{folder} ist nicht beschreibbar. Maschinen werden im "
                                  f"Benutzerordner gespeichert: {self.dir}")
            return
        try:
            take_over(self.dir, folder)
        except OSError as exc:
            self._folder_error = f"Maschinen nicht vollständig übernommen: {exc}"

    def reload(self) -> None:
        """Alles neu aus dem Benutzerordner lesen (fehlende Vorgaben werden angelegt)."""
        self.errors = [self._folder_error] if self._folder_error else []
        try:
            ensure_user_data(self.dir, machine_dir=self.machine_dir)
            self.parts_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.errors.append(str(exc))
        self.tools, errors = load_tools(self.tools_dir)
        self.errors += errors
        self._import_catalogs()
        try:
            self.materials = load_materials(self.materials_path)
        except (OSError, DataFileError) as exc:
            self.errors.append(str(exc))
            self.materials = []
        self.machines, errors = load_machines(self.machines_dir)
        self.errors += errors
        if not self.machines:
            self.machines = {DEFAULT_MACHINE: Machine()}
        try:
            self.templates = load_templates(self.templates_path)
            migrated = migrate_templates(self.templates)
            if migrated is not None:
                save_templates(self.templates_path, migrated)
                self.templates = migrated
        except (OSError, DataFileError) as exc:
            self.errors.append(str(exc))
            self.templates = []

    def _import_catalogs(self) -> None:
        """Herstellerfräser einmalig in die Bibliothek übernehmen (vhf DS-FO 10/6/3 mm).

        Gelöschte Werkzeuge kommen nicht wieder: erledigte Kataloge stehen in
        ``katalog_importiert.json``.
        """
        marker = self.dir / "katalog_importiert.json"
        try:
            done = list(json.loads(marker.read_text(encoding="utf-8")).get("kataloge", []))
        except (OSError, ValueError, AttributeError):
            done = []
        changed = False
        for name, diameters in CATALOG_IMPORT.items():
            if name in done:
                continue
            path = self.dir / "werkzeugkatalog" / name
            try:
                catalog = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            have = {t.article for t in self.tools.values() if t.article}
            first = max((t.number for t in self.tools.values()), default=0) + 1
            for tool in catalog_tools(catalog, diameters, first):
                if tool.article in have:
                    continue
                save_tool(self.tools_dir, tool)
            done.append(name)
            changed = True
        if changed:
            try:
                write_json(marker, {"format_version": 1, "kataloge": done})
            except OSError as exc:
                self.errors.append(str(exc))
            self.tools, errors = load_tools(self.tools_dir)
            self.errors += errors

    # --- Werkzeuge -------------------------------------------------------------
    def put_tool(self, tool: Tool, old_id: str | None = None) -> None:
        """Werkzeug speichern; bei geänderter Nummer wird die alte Datei entfernt."""
        save_tool(self.tools_dir, tool)
        if old_id and old_id != tool.id:
            delete_tool(self.tools_dir, old_id)
            self.tools.pop(old_id, None)
        self.tools[tool.id] = tool
        self.tools = dict(sorted(self.tools.items(), key=lambda kv: (kv[1].number, kv[0])))
        self.tools_changed.emit()

    def remove_tool(self, tool_id: str) -> None:
        """Werkzeug löschen."""
        delete_tool(self.tools_dir, tool_id)
        self.tools.pop(tool_id, None)
        self.tools_changed.emit()

    def free_number(self) -> int:
        """Kleinste freie Werkzeugnummer."""
        used = {t.number for t in self.tools.values()}
        n = 1
        while n in used:
            n += 1
        return n

    # --- Materialien -----------------------------------------------------------
    def set_materials(self, materials: list[Material]) -> None:
        """Materialtabelle ersetzen und speichern."""
        save_materials(self.materials_path, materials)
        self.materials = list(materials)
        self.materials_changed.emit()

    def material(self, name: str) -> Material | None:
        """Material nach Name."""
        return find_material(self.materials, name)

    # --- Maschinen -------------------------------------------------------------
    def machine(self, machine_id: str) -> Machine:
        """Maschine nach Kennung; unbekannt → erste vorhandene."""
        return self.machines.get(machine_id) or next(iter(self.machines.values()))

    @property
    def _choice_path(self) -> Path:
        return self.machine_dir / "auswahl.json"

    def start_machine(self) -> str:
        """Maschine für neue Projekte: die auf diesem PC zuletzt gewählte."""
        try:
            chosen = json.loads(self._choice_path.read_text(encoding="utf-8")).get("maschine")
        except (OSError, ValueError, AttributeError):
            chosen = None
        return chosen if chosen in self.machines else DEFAULT_MACHINE

    def remember_machine(self, machine_id: str) -> None:
        """Gewählte Maschine für neue Projekte auf diesem PC merken."""
        if machine_id == self.start_machine():
            return
        try:
            write_json(self._choice_path, {"format_version": 1, "maschine": machine_id})
        except OSError as exc:
            self.errors.append(str(exc))

    def put_machine(self, machine: Machine) -> None:
        """Maschine speichern."""
        save_machine(self.machines_dir, machine)
        self.machines[machine.id] = machine
        self.machines_changed.emit()

    def machine_exists(self, name: str) -> bool:
        """Ist der Dateiname für Maschinen schon vergeben (Groß/Klein egal wie in Windows)?"""
        used = {*self.machines, *OLD_IDS, *(p.stem for p in self.machines_dir.glob("*.json"))}
        return name.casefold() in {u.casefold() for u in used}

    def model_state(self, name: str) -> str:
        """3D-Modell dieses Namens: "" = frei, "shipped" = mitgeliefert, "own" = eigenes."""
        shipped = default_data_dir() / GEOMETRY_DIR / "maschinen"
        for root, state in ((shipped, "shipped"), (self.models_dir, "own")):
            if root.is_dir() and name.casefold() in {p.name.casefold() for p in root.iterdir()}:
                return state
        return ""

    # --- Fräs-Vorlagen ---------------------------------------------------------
    def set_templates(self, templates: list[Template]) -> None:
        """Vorlagen ersetzen und speichern."""
        save_templates(self.templates_path, templates)
        self.templates = list(templates)
        self.templates_changed.emit()

    def put_template(self, template: Template) -> None:
        """Vorlage speichern (gleicher Name wird ersetzt)."""
        rest = [t for t in self.templates if t.name != template.name]
        self.set_templates([*rest, template])

    def replace_template(self, old_name: str, template: Template) -> None:
        """Vorlage ändern (auch umbenennen); bleibt an ihrer Stelle in der Liste."""
        out: list[Template] = []
        placed = False
        for t in self.templates:
            if t.name == old_name and not placed:
                out.append(template)
                placed = True
            elif t.name != template.name:
                out.append(t)
        if not placed:
            out.append(template)
        self.set_templates(out)

    def remove_template(self, name: str) -> None:
        """Vorlage löschen."""
        self.set_templates([t for t in self.templates if t.name != name])
