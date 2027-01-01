"""Bilder der Bedienungsanleitung und der README neu aufnehmen.

Die 3D-Simulation braucht OpenGL, ohne Bildschirm deshalb unter Linux so::

    QT_SCALE_FACTOR=2 xvfb-run -a -s "-screen 0 3840x2160x24" \\
        python packaging/bilder.py docs/bilder [Ordner mit Schriftdateien]

Bei einem Ordner mit Schriften gilt deren erste Familie für das ganze Programm.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QLocale, QPoint, QSettings, QSize
from PySide6.QtGui import QCursor, QFont, QFontDatabase
from PySide6.QtWidgets import QDialog, QWidget

from lightchip.core.construct import rectangle
from lightchip.core.entities import Circle
from lightchip.core.shape import ellipse
from lightchip.core.textitem import TextItem
from lightchip.core.vec import Vec2
from lightchip.ui import texts, theme
from lightchip.ui.app import _app

OUT = Path(sys.argv[1])
QLocale.setDefault(QLocale(QLocale.Language.German))  # Komma in Zahlenfeldern
app = _app(["lightchip"])
FAMILY = ""
if len(sys.argv) > 2:
    for file in sorted(Path(sys.argv[2]).iterdir()):
        number = QFontDatabase.addApplicationFont(str(file))
        FAMILY = FAMILY or QFontDatabase.applicationFontFamilies(number)[0]
    app.setFont(QFont(FAMILY, 9))

from lightchip.cam.machine_model import list_models  # noqa: E402
from lightchip.ui.dialogs.build_machine_dialog import BuildMachineDialog  # noqa: E402
from lightchip.ui.dialogs.fields_dialog import FieldsDialog  # noqa: E402
from lightchip.ui.dialogs.machine_dialog import MachineDialog  # noqa: E402
from lightchip.ui.dialogs.settings_dialog import GridDialog, SettingsDialog  # noqa: E402
from lightchip.ui.dialogs.text_dialog import TextDialog  # noqa: E402
from lightchip.ui.dialogs.type_dialog import TypeDialog  # noqa: E402
from lightchip.ui.main_window import EXAMPLE_PROJECT, MainWindow  # noqa: E402
from lightchip.ui.text_outline import outlines  # noqa: E402
from lightchip.ui.tools.catalog import tool_by_key  # noqa: E402


def settle(seconds: float = 0.4) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def save(widget: QWidget, name: str) -> None:
    settle()
    widget.grab().save(str(OUT / f"{name}.png"))


def dialog(window: QDialog, name: str) -> None:
    window.show()
    save(window, name)
    window.close()


def main_window(folder: Path, size: QSize) -> MainWindow:
    settings = QSettings(str(folder / "einstellungen.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings, data_dir=folder / "daten")
    window.ask_before_close = False
    window.resize(size)
    window.show()
    window.project.machine = "haase_al1065"
    settle()
    return window


def draw_plate(window: MainWindow) -> list[str]:
    """Platte mit Taschen, Lochkreis und Schriftzug; liefert die Teile des Textes."""
    doc = window.project.document
    layer = doc.layers[0].id
    plate = rectangle(Vec2(10, 10), Vec2(290, 190), layer)
    oval = ellipse(Vec2(70, 90), 60, 40, 0, layer)
    holes = [Circle(f"loch{i}", layer, Vec2.from_polar(45, 60 * i, Vec2(70, 90)), 5)
             for i in range(6)]
    pockets = [rectangle(Vec2(140, 70), Vec2(270, 115), layer),
               rectangle(Vec2(140, 25), Vec2(270, 55), layer)]
    item = TextItem("", "Lightchip", font=FAMILY, height=18, position=Vec2(140, 145))
    letters = outlines(item, layer)
    for e in (plate, oval, *holes, *pockets, *letters):
        doc.add(e)
    doc.set_depth([oval.id, *(p.id for p in pockets)], 12)
    doc.set_depth([h.id for h in holes], 20)
    ids = [e.id for e in letters]
    group = doc.group(ids)
    doc.set_text(TextItem(group, item.text, font=FAMILY, height=18, position=item.position))
    doc.set_depth(ids, 2)
    return ids


def ribbon(window: MainWindow, key: str, name: str) -> None:
    r = window.ribbon
    r.setCurrentIndex(r.index_of(key))
    save(r, name)


def drawing_pictures(folder: Path) -> None:
    w = main_window(folder, QSize(1900, 1000))
    w.project_page.set_project(w.project)
    w.project_page.machine_changed.emit()
    w.project_page.length.setValue(300)
    w.project_page.width_.setValue(200)
    w.project_page.thickness.setValue(25)
    letters = draw_plate(w)
    w.zoom_all()
    w.draw_page.start_tool("line_2p")
    w.statusBar().clearMessage()
    w.ribbon.setCurrentIndex(w.ribbon.index_of("geometry"))
    save(w, "fenster")
    w.toggle_theme()
    settle()
    save(w, "fenster-hell")
    w.toggle_theme()
    w.draw_page.select_mode()
    for key, name in (("project", "projekt"), ("geometry", "geometrie"),
                      ("edit", "bearbeiten"), ("view", "ansicht")):
        ribbon(w, key, f"reiter-{name}")

    w.canvas.set_selection(set(letters))
    menu = w.build_context_menu()
    menu.popup(QPoint(400, 200))
    save(menu, "rechtsklick")
    menu.close()
    w.canvas.set_selection(set())
    w.options_menu.popup(QPoint(400, 200))
    save(w.options_menu, "anzeige-optionen")
    w.options_menu.close()

    dialog(GridDialog((10.0, 10.0), True, False, w), "raster-ortho")
    dialog(FieldsDialog(tool_by_key("bolt_circle"), None, w), "lochkreis")
    dialog(TextDialog(TextItem("", "Lightchip", font=FAMILY, height=20), None, w), "text")
    dialog(TypeDialog("geometry", w), "element-typ")
    dialog(SettingsDialog(w.config(), {
        "general": [(texts.CFG_KEYS, lambda: None), (texts.CFG_FONTS, lambda: None)],
        "drawing": [(texts.CFG_BACKGROUND, lambda: None), (texts.CFG_GRID, lambda: None)],
    }, w), "konfigurieren")

    w.set_shading(True)
    save(w.draw_page.wire_view, "shading")
    w.close()


def milling_pictures(folder: Path) -> None:
    w = main_window(folder, QSize(1600, 950))
    w.load(EXAMPLE_PROJECT)
    w.project.machine = "haase_al1065"
    w.project_page.set_project(w.project)
    w.project_page.machine_changed.emit()
    w.ribbon.setCurrentIndex(w.ribbon.index_of("nc"))
    w.show_operations()
    w.zoom_all()
    w.statusBar().clearMessage()
    settle(1)
    save(w, "fraesbahnen")
    page = w.simulation_page
    if page.solid is None:
        print("Kein OpenGL 3.3: simulation.png und maschine.png bleiben, wie sie sind")
        return
    machine = w.project_page.machine()
    dialog(MachineDialog(machine, w, list_models(w.store.models_dir), w.store),
           "fenster-maschine")
    dialog(BuildMachineDialog(w.store, machine.model, machine.name, w), "maschine-bauen")
    w.show_simulation()
    page.load_gcode(w.gcode_page.generate())
    page.to_end()
    w.statusBar().clearMessage()
    settle(2)
    save(w, "simulation")
    w.set_machine_visible(True)
    settle(2)
    save(w, "maschine")
    w.close()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    QCursor.setPos(5, 2000)  # kein Knopf unter dem Mauszeiger
    with tempfile.TemporaryDirectory() as tmp:
        drawing_pictures(Path(tmp) / "a")
        milling_pictures(Path(tmp) / "b")
    print("Farbschema:", theme.current())
