"""Hauptfenster: Menüband, Seiten, linke Leiste, Menüs, Statuszeile.

Oben ein Menüband mit den Reitern Datei, Projekt,
Bearbeiten, Ansicht, Geometrie und NC-Pfade (große Symbole, Gruppen mit
Überschrift). „Datei“ zeigt eine eigene Seite mit den zuletzt verwendeten
Dateien. Links der Projektmanager auf allen Reitern: Ebenen (darunter die
Maschinenkonfiguration), Vorlagen, Bearbeitungen und Simulation. Unten die
Eingabezeile und die Statusleiste mit X/Y und RASTER/ORTHO/AUTO.

Fenstergröße, -position und die Lage der Seitenleisten werden beim Beenden in
den Einstellungen gespeichert (Windows: Registry, Linux: ~/.config/Lightchip)
und beim nächsten Start wiederhergestellt.

Ab M2 ist der Reiter „3 Zeichnen“ belegt (:class:`DrawPage`), dazu Ebenen-
und Eigenschaften-Panel sowie Datei-Menü (Projekt öffnen/speichern, DXF) und
Rückgängig/Wiederholen.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QPoint, QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QColor,
    QCursor,
    QDesktopServices,
    QKeySequence,
    QPageLayout,
    QPainter,
    QResizeEvent,
)
from PySide6.QtPrintSupport import QPrintDialog, QPrinter, QPrintPreviewDialog
from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from lightchip import __version__
from lightchip.cam.datafiles import DataFileError, default_data_dir
from lightchip.cam.fixtures import Fixture
from lightchip.cam.machine import Machine
from lightchip.cam.machine_model import MachineModel, list_models, load_model
from lightchip.cam.operations import Operation
from lightchip.cam.stock import DEFAULT_STOCK_COLOR, ORIGINS, stock_rect
from lightchip.cam.templates import Template, template_from_ops
from lightchip.core.document import Document, Layer
from lightchip.core.entities import is_closed, with_layer
from lightchip.core.units import new_id
from lightchip.core.vec import Vec2
from lightchip.io.dxf_io import DxfError, export_dxf, read_dxf
from lightchip.io.project_file import (
    FILE_SUFFIX,
    PROJECT_SUFFIXES,
    Project,
    ProjectFileError,
    load_project,
    save_project,
)
from lightchip.sim.checks import CheckWarning
from lightchip.sim.machine_checks import INCOMPLETE, check_machine_program, part_label
from lightchip.ui import spin_drag, texts, theme
from lightchip.ui.backstage import KEY_LIMIT, BackstagePage, add_recent, recent_limit
from lightchip.ui.data_store import DataStore
from lightchip.ui.dialogs.depth_dialog import DepthDialog
from lightchip.ui.dialogs.fixtures_dialog import FixturesDialog
from lightchip.ui.dialogs.operation_dialog import OperationDialog
from lightchip.ui.dialogs.settings_dialog import OPTION_ORDER, Config, GridDialog, SettingsDialog
from lightchip.ui.dialogs.shortcuts_dialog import ShortcutsDialog
from lightchip.ui.dialogs.template_dialog import TemplateDialog, unique_name
from lightchip.ui.dialogs.text_dialog import KEY_FONT, FontDialog
from lightchip.ui.dialogs.tool_change_dialog import ToolChangeDialog
from lightchip.ui.dialogs.tool_side_dialog import ToolSideDialog, flipped
from lightchip.ui.draw_page import DrawPage
from lightchip.ui.gcode_page import GcodePage
from lightchip.ui.help_window import HelpWindow, manual_path
from lightchip.ui.icons import icon
from lightchip.ui.operations_model import OperationsModel
from lightchip.ui.panels.jog_panel import JogPanel
from lightchip.ui.panels.layers import LayersPanel
from lightchip.ui.panels.machine_tree import MachineTree
from lightchip.ui.panels.operations import OperationsPanel
from lightchip.ui.panels.properties import PropertiesPanel
from lightchip.ui.panels.templates import TemplatesPanel
from lightchip.ui.pie_menu import PieMenu
from lightchip.ui.project_page import ProjectPage
from lightchip.ui.ribbon import ICON as RIBBON_ICON
from lightchip.ui.ribbon import (
    SMALL,
    SMALL_ICON,
    Ribbon,
    RibbonButton,
    RibbonGroup,
    Small,
    Variants,
)
from lightchip.ui.shortcuts import load_keys, save_keys
from lightchip.ui.simulation_page import SimulationPage
from lightchip.ui.splash import KEY_SPLASH, splash_enabled
from lightchip.ui.tools.base import GatherTool, PickTool
from lightchip.ui.tools.catalog import GROUPS, tool_by_key
from lightchip.ui.tools_page import ToolsPage
from lightchip.ui.updater import KEY_CHECK, Updater, check_enabled
from lightchip.ui.vectorize_page import VectorizePage

EXAMPLE_PROJECT = default_data_dir() / "examples" / "Beispiel_Shadowboard.lightchip"
"""Mitgeliefertes Beispiel (Hilfe → Beispielprojekt öffnen, Selbsttest)."""
_KEY_GEOMETRY = "main_window/geometry"
_KEY_STATE = "main_window/state_v2"
_KEY_DETACHED = "ribbon/detached"
"""Ab 0.9.2 (Menüband statt Werkzeugleisten) unter neuem Namen, alte Lage passt nicht mehr."""
_KEY_BG = "view/background"
_KEY_LAST_DIR = "files/last_dir"
_KEY_BUTTONS = "ribbon/buttons/"
PROJECT_TAB = 0
"""Platzhalter: „Maschine & Rohteil“ ist seit 0.9.14 ein eigenes Fenster."""
"""Index des Reiters „1 Projekt & Rohteil“."""
VECTORIZE_TAB = 1
"""Index des Reiters „2 Bild vektorisieren“."""
DRAW_TAB = 2
"""Index des Reiters „3 Zeichnen“."""
TOOLS_TAB = 3
"""Index der Seite „Werkzeuge“ (aus dem Menüband „Fräsen“)."""
SIM_TAB = 4
"""Index der Seite „Simulation“."""
GCODE_TAB = 5
"""Index der Seite „G-Code ausgeben“."""
BACKSTAGE_TAB = 6
"""Index der Datei-Seite (Reiter „Datei“)."""
PAGE_RIBBON = {PROJECT_TAB: "project", VECTORIZE_TAB: "project", TOOLS_TAB: "nc", SIM_TAB: "sim",
               GCODE_TAB: "project", BACKSTAGE_TAB: "file"}
"""Welcher Reiter des Menübands zu einer Seite gehört (Zeichnung: Reiter bleibt)."""
_KEY_GRADIENT = "view/gradient"
_KEY_OPTION = "display/"
_KEY_WHEEL = "view/wheel_inverted"
_KEY_STOP = "simulation/stop_at_collision"
_KEY_MACHINE = "simulation/machine_visible"
_KEY_GRID = "view/grid_spacing"


NARROW_SCREEN = 1600
"""Schmaler nutzbarer Bildschirm (Pixel nach Windows-Skalierung, z. B. Full HD mit 125 %)."""
TITLE_BAR = 32
"""Platz für die Titelleiste beim ersten Öffnen."""


class SideTabs(QTabWidget):
    """Projektmanager: schmal gezogen nur Namen ohne Symbole, damit alle Reiter passen."""

    FULL_WIDTH = 420
    ICON_PX = 18

    def resizeEvent(self, event: QResizeEvent) -> None:  # Qt-Methodenname
        px = self.ICON_PX if event.size().width() >= self.FULL_WIDTH else 0
        if self.iconSize().width() != px:
            self.setIconSize(QSize(px, px))
        super().resizeEvent(event)


def _scrollable(page: QWidget) -> QScrollArea:
    """Hohe Seiten scrollen statt das Fenster zu vergrößern (kleine Bildschirme)."""
    area = QScrollArea()
    area.setWidget(page)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    return area


class DonePage(QWidget):
    """Seite mit Leiste oben: „Fertig – zurück zur Zeichnung“.

    So führt auch aus der Werkzeugbibliothek ein sichtbarer Weg heraus.
    """

    def __init__(self, inner: QWidget, title: str, done: Callable[[], None]) -> None:
        super().__init__()
        self.inner = inner
        bar = QHBoxLayout()
        bar.setContentsMargins(8, 6, 8, 0)
        caption = QLabel(f"<b style='font-size:13pt'>{title}</b>")
        self.done_button = QPushButton(icon("exit"), texts.PAGE_DONE)
        self.done_button.setObjectName("page_done")
        self.done_button.setToolTip(texts.PAGE_DONE_TIP)
        self.done_button.setMinimumHeight(34)
        self.done_button.setStyleSheet("QPushButton { font-weight: bold; padding: 4px 14px; }")
        self.done_button.clicked.connect(done)
        bar.addWidget(caption)
        bar.addStretch(1)
        bar.addWidget(self.done_button)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.addLayout(bar)
        col.addWidget(inner, 1)


def page_widget(tabs: QTabWidget, index: int) -> QWidget | None:
    """Seite ohne Fertig-Leiste und Scroll-Hülle."""
    widget = tabs.widget(index)
    if isinstance(widget, DonePage):
        widget = widget.inner
    return widget.widget() if isinstance(widget, QScrollArea) else widget


def _fmt(value: float) -> str:
    return f"{value:.3f}".replace(".", ",")


class MainWindow(QMainWindow):
    """Hauptfenster von Lightchip."""

    def __init__(self, settings: QSettings | None = None, data_dir: Path | None = None) -> None:
        super().__init__()
        app = QApplication.instance()
        if isinstance(app, QApplication):
            spin_drag.install(app)  # Zahlen durch Ziehen an den Pfeilen
        # Tests übergeben eigene Einstellungen, damit nichts beim Benutzer landet.
        self._settings = settings if settings is not None else QSettings()
        theme.apply(theme.saved(self._settings))
        self.project = Project()
        self.path: Path | None = None
        self._saved_state = self.project.document.state
        self.updater = Updater(self, self._settings, self._ask_save, self._leave_for_update)
        self.ask_before_close = True
        """Bei ungespeicherten Änderungen fragen (Tests schalten das ab)."""
        area = self.screen().availableGeometry()
        self._narrow = area.width() < NARROW_SCREEN
        """Laptop oder starke Skalierung: Leisten schmaler, damit Platz zum Zeichnen bleibt."""
        self.resize(min(1440, area.width()), min(900, area.height() - TITLE_BAR))

        self.draw_page = DrawPage(self.project.document, self._settings)
        self.canvas = self.draw_page.canvas
        self.vectorize_page = VectorizePage(self.project.document)
        self.store = DataStore(data_dir)
        self.machine_model: MachineModel | None = None
        """3D-Modell, solange die Maschine in der Simulation sichtbar ist."""
        self.project.machine = self.store.start_machine()
        self.project_page = ProjectPage(self.store)
        self.project_page.set_project(self.project)
        self.tools_page = ToolsPage(
            self.store, self.project_page.machine, lambda: self.project.stock.material
        )
        self.ops_model = OperationsModel(self.project, self.store, self.project_page.machine)
        self.operations_panel = OperationsPanel(self.ops_model)
        self.gcode_page = GcodePage(
            self.ops_model, self.project_page.machine, lambda: self.project.name, self._last_dir
        )
        self.simulation_page = SimulationPage(
            lambda: self.store.tools, lambda: self.project.stock, self.project_page.machine
        )
        # Maschine in der Simulation von Hand fahren
        self.jog_panel = JogPanel()
        self.jog_panel.setEnabled(False)
        self.jog_panel.setToolTip(texts.JOG_NEED_MODEL)
        self.jog_panel.moved.connect(self._jog_moved)
        self.jog_panel.point_changed.connect(self._point_changed)
        self.simulation_page.machine_check = self._check_machine_program
        stop = self.simulation_page.stop_box
        stop.setChecked(str(self._settings.value(_KEY_STOP, True)).lower() in ("true", "1"))
        stop.toggled.connect(lambda on: self._settings.setValue(_KEY_STOP, on))
        self.simulation_page.machine_pos = self._sim_machine_pos
        self.simulation_page.sequence = self._sim_sequence
        self.jog_panel.arrived.connect(self._jog_arrived)
        self._after_travel: Callable[[], None] | None = None
        self.simulation_page.rewound.connect(self._sim_to_park)
        self.simulation_page.interrupted.connect(self._stop_travel)
        self._gathering: tuple[Operation, GatherTool] | None = None
        """Neue Bearbeitung, deren Konturen gerade gewählt werden."""
        self._after_tool_side: tuple[Operation, set[str]] | None = None
        """Neue Bearbeitung, die nach dem Fenster „Frässeite“ weitergeht."""
        self.measure_tool = True
        """Letzte Wahl „Werkzeug messen“ im Werkzeugwechsel-Fenster."""
        self.simulation_page.collision_found.connect(self._collision_found)
        panel_layout = self.simulation_page.panel.layout()
        if isinstance(panel_layout, QVBoxLayout):
            panel_layout.insertWidget(5, self.jog_panel)
        self._dock_before_backstage: list[bool] | None = None
        self._extra_modified = False
        """Bild, Rohteil oder Maschine seit dem Speichern geändert (nicht im Undo der Zeichnung)."""

        # Seiten in der Mitte; gewechselt wird über das Menüband (Reiterleiste verborgen).
        self.tabs = QTabWidget()
        self.tabs.setObjectName("tabs")
        self.tabs.tabBar().hide()
        self.tabs.setDocumentMode(True)
        # Maschine & Rohteil als eigenes Fenster obendrüber,
        # mit Kreuz bzw. „Schließen“. Der Platz in der Seitenleiste bleibt leer.
        self.project_window = QDialog(self)
        self.project_window.setObjectName("project_window")
        self.project_window.setWindowTitle(texts.PAGE_PROJECT.replace("&&", "&"))
        self.project_window.setModal(False)
        pw_layout = QVBoxLayout(self.project_window)
        pw_layout.addWidget(self.project_page, 1)
        pw_close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        pw_close.button(QDialogButtonBox.StandardButton.Close).setText(texts.TSD_CLOSE)
        pw_close.rejected.connect(self.project_window.close)
        pw_layout.addWidget(pw_close)
        self.project_window.resize(900, 560)
        for page, title in (
            (QWidget(), texts.PAGE_PROJECT), (self.vectorize_page, texts.PAGE_IMAGE),
            (self.draw_page, texts.PAGE_DRAW),
            (DonePage(_scrollable(self.tools_page), texts.PAGE_TOOLS, self._tools_done),
             texts.PAGE_TOOLS),
            (_scrollable(self.simulation_page), texts.PAGE_SIM),
            (self.gcode_page, texts.PAGE_GCODE),
        ):
            self.tabs.addTab(page, title)
        self.backstage = BackstagePage(self._settings, {
            "new": self.new_project, "open": self.open_project, "save": self.save,
            "save_as": self.save_as, "print": self.print_drawing,
            "preview": self.print_preview, "options": self.configure,
            "quit": self.close, "example": self.open_example, "manual": self.show_help,
            "update": self.updater.check_now,
        }, self.project_info)
        self.tabs.addTab(_scrollable(self.backstage), texts.PAGE_BACKSTAGE)
        self.tabs.setCurrentIndex(DRAW_TAB)  # Zeichnen ist der Hauptarbeitsplatz
        # Fenster ließ sich nicht verkleinern. Feste
        # Mindestbreiten statt der (unter Windows breiteren) Inhaltsbreiten.
        self.tabs.setMinimumWidth(480)
        self.setCentralWidget(self.tabs)

        self.layers_panel = LayersPanel(self.project.document)
        self.properties_panel = PropertiesPanel()
        self.templates_panel = TemplatesPanel(self.store)
        # Linke Seitenleiste: unten umschalten zwischen Ebenen,
        # Vorlagen und Bearbeitungen.
        self.side_tabs = SideTabs()
        self.side_tabs.setObjectName("side_tabs")
        self.side_tabs.setTabPosition(QTabWidget.TabPosition.South)
        self.side_tabs.setDocumentMode(True)
        self.machine_tree = MachineTree()
        layers_split = QSplitter(Qt.Orientation.Vertical)
        layers_split.setObjectName("layers_split")
        layers_split.addWidget(self.layers_panel)
        layers_split.addWidget(self.machine_tree)
        layers_split.setStretchFactor(0, 3)
        layers_split.setStretchFactor(1, 1)
        sim_scroll = _scrollable(self.simulation_page.panel)
        # Unten Symbol und Name: Symbole allein sind nicht eindeutig.
        self.side_tabs.setIconSize(QSize(18, 18))
        self.side_tabs.tabBar().setExpanding(True)
        self.side_tabs.tabBar().setUsesScrollButtons(True)  # schmales Fenster: blättern
        self.side_tabs.setStyleSheet("QTabBar::tab { padding: 4px 5px; }")
        for widget, key, name in (
            (layers_split, "layers", texts.DOCK_LAYERS),
            (self.templates_panel, "templates", texts.DOCK_TEMPLATES),
            (self.operations_panel, "operations", texts.DOCK_OPERATIONS),
            (sim_scroll, "simulation", texts.DOCK_SIM),
        ):
            i = self.side_tabs.addTab(widget, icon(key), name)
            self.side_tabs.setTabToolTip(i, name)
            self.side_tabs.tabBar().setTabData(i, name)
        self.sim_side = sim_scroll
        self.layers_side = layers_split
        self.dock_side = self._add_dock(
            texts.DOCK_SIDE, Qt.DockWidgetArea.LeftDockWidgetArea, self.side_tabs
        )
        # Startbreite 430 (Reiter mit Symbol und Name), schmaler ziehen geht bis 300
        self.dock_side.setMinimumWidth(300)
        self.resizeDocks([self.dock_side], [360 if self._narrow else 430],
                         Qt.Orientation.Horizontal)
        self.dock_operations = self.dock_layers = self.dock_side
        self.dock_properties = self._add_dock(
            texts.DOCK_PROPERTIES, Qt.DockWidgetArea.RightDockWidgetArea, self.properties_panel
        )
        self.dock_properties.setVisible(not self._narrow)

        # Nach dem Wechsel des Farbschemas einmal alles neu zeichnen
        self._theme_timer = QTimer(self)
        self._theme_timer.setSingleShot(True)
        self._theme_timer.setInterval(50)
        self._theme_timer.timeout.connect(self.refresh_theme)
        self._recompute_timer = QTimer(self)
        self._recompute_timer.setSingleShot(True)
        self._recompute_timer.setInterval(300)
        self._recompute_timer.timeout.connect(self._recompute)
        self._build_menus()
        self._build_toolbars()
        self._build_status_bar()
        self._connect()
        self._restore_settings()
        self._restore_machine()
        bg = self._settings.value(_KEY_BG)
        if bg:
            self.set_background_color(str(bg))
        self._doc_changed()

    # --- Aufbau ------------------------------------------------------------
    def _add_dock(self, title: str, area: Qt.DockWidgetArea, widget: QWidget) -> QDockWidget:
        dock = QDockWidget(title, self)
        dock.setObjectName(f"dock_{title}")  # nötig, damit saveState die Lage speichert
        dock.setWidget(widget)
        dock.setMinimumWidth(180)
        self.addDockWidget(area, dock)
        return dock

    def _action(
        self, text: str, slot: object, shortcut: QKeySequence | QKeySequence.StandardKey | None,
        icon_key: str = "",
    ) -> QAction:
        action = QAction(icon(icon_key), text, self) if icon_key else QAction(text, self)
        if shortcut is not None:
            action.setShortcut(shortcut)
        action.triggered.connect(slot)
        return action

    def _build_menus(self) -> None:
        sk = QKeySequence.StandardKey
        self.classic_menu = self.menuBar()
        """Alte Menüleiste: nur noch Halter der Aktionen, ausgeblendet."""
        file_menu = self.file_menu = self.menuBar().addMenu(texts.MENU_FILE)
        self.new_action = self._action(texts.ACTION_NEW, self.new_project, sk.New, "new")
        self.open_action = self._action(texts.ACTION_OPEN, self.open_project, sk.Open, "open")
        self.save_action = self._action(texts.ACTION_SAVE, self.save, sk.Save, "save")
        file_menu.addAction(self.new_action)
        file_menu.addAction(self.open_action)
        file_menu.addAction(self.save_action)
        self.save_as_action = self._action(texts.ACTION_SAVE_AS, self.save_as, sk.SaveAs, "save")
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        self.import_action = self._action(texts.ACTION_IMPORT_DXF, self.import_dxf, None, "open")
        self.export_action = self._action(texts.ACTION_EXPORT_DXF, self.export_dxf, None, "save")
        file_menu.addAction(self.import_action)
        file_menu.addAction(self.export_action)
        file_menu.addSeparator()
        file_menu.addAction(self._action(texts.ACTION_QUIT, self.close, sk.Quit))

        edit_menu = self.menuBar().addMenu(texts.MENU_EDIT)
        self.undo_action = self._action(texts.ACTION_UNDO, self.undo, sk.Undo, "undo")
        self.redo_action = self._action(texts.ACTION_REDO, self.redo, None, "redo")
        # Strg+Y ist unter Windows üblich, Strg+Umschalt+Z unter Linux: beide gehen.
        self.redo_action.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        edit_menu.addSeparator()
        self.delete_action = self._action(texts.ACTION_DELETE, self.delete_selected, None)
        self.delete_action.setShortcuts([QKeySequence(Qt.Key.Key_Delete),
                                         QKeySequence("Ctrl+Del")])
        edit_menu.addAction(self.delete_action)
        self.select_all_action = self._action(texts.ACTION_SELECT_ALL, self.canvas.select_all,
                                              QKeySequence("Ctrl+Shift+A"), "select")
        edit_menu.addAction(self.select_all_action)

        view_menu = self.menuBar().addMenu(texts.MENU_VIEW)
        self.zoom_action = self._action(texts.ACTION_ZOOM_ALL, self.zoom_all, None, "zoom_all")
        # Strg+A wie im gewohnten CAM-Programm; „Alles auswählen“ liegt auf Strg+Umschalt+A
        self.zoom_action.setShortcuts([QKeySequence("Ctrl+A"), QKeySequence("Ctrl+0")])
        view_menu.addAction(self.zoom_action)
        view_menu.addSeparator()
        self.toolbars_menu = view_menu.addMenu(texts.MENU_TOOLBARS)
        self.reset_toolbars_action = self._action(texts.ACTION_TOOLBARS_RESET,
                                                  self.reset_toolbars, None, "settings")
        view_menu.addAction(self.reset_toolbars_action)

        extras_menu = self.menuBar().addMenu(texts.MENU_EXTRAS)
        extras_menu.addAction(self._action(texts.ACTION_SHORTCUTS, self.edit_shortcuts, None))

        help_menu = self.menuBar().addMenu(texts.MENU_HELP)
        self.example_action = self._action(texts.ACTION_EXAMPLE, self.open_example, None,
                                           "project")
        self.help_action = self._action(texts.ACT_HELP, self.show_help, QKeySequence("F1"),
                                        "help")
        self.help_action.setObjectName("help_action")
        self.help_action.setToolTip(texts.ACT_HELP_TIP)
        self.help_window: HelpWindow | None = None
        help_menu.addAction(self.help_action)
        help_menu.addAction(self.example_action)
        help_menu.addAction(self._action(texts.ACTION_ABOUT, self._show_about, None))

    def _hide_menu_bar(self) -> None:
        """Klassische Menüleiste ausblenden: alles steht im Menüband.

        Die Aktionen hängen danach direkt am Fenster, damit ihre Tasten
        (Strg+S, Strg+Z, Entf …) weiter wirken.
        """
        def collect(actions: list[QAction]) -> None:
            for a in actions:
                menu = a.menu()
                if isinstance(menu, QMenu):
                    collect(menu.actions())
                elif not a.isSeparator():
                    self.addAction(a)

        collect(self.classic_menu.actions())
        self.classic_menu.hide()

    def _nc_action(self, key: str, text: str, tip: str, slot: object,
                   icon_key: str | None = None) -> QAction:
        action = QAction(icon(icon_key or key), text, self)
        action.setObjectName(f"nc_{key}")
        action.setToolTip(tip)
        action.triggered.connect(slot)
        self.nc_actions[key] = action
        return action

    def _build_toolbars(self) -> None:
        """Menüband: Datei, Projekt, Bearbeiten, Ansicht, Geometrie, NC-Pfade.

        „Datei“ zeigt die Datei-Seite, alle anderen Reiter arbeiten auf der
        Zeichnung. Unten bleibt die Fangleiste (Objektfänge).
        """
        self.nc_actions: dict[str, QAction] = {}
        nc = self._nc_action
        dp = self.draw_page
        ta = dp.tool_actions
        g = dp.action_groups
        snap = dp.snap_bar.actions_by_name
        r = self.ribbon = Ribbon()
        r.set_quick_actions([self.new_action, self.open_action, self.save_action, None,
                             self.undo_action, self.redo_action])
        r.set_quick_actions([self.help_action], Qt.Corner.TopRightCorner)
        r.add_page("file", texts.RIBBON_FILE)

        # Projekt
        page = r.add_page("project", texts.RIBBON_PROJECT)
        page.add_group(texts.RGROUP_FILE, [
            nc("insert_project", texts.ACT_INSERT_PROJECT, texts.ACT_INSERT_PROJECT_TIP,
               self.insert_project),
            self.import_action, self.export_action,
        ], "grp_file")
        page.add_group(texts.RGROUP_NC, [
            nc("show_nc", texts.ACT_SHOW_NC, texts.ACT_SHOW_NC_TIP, self.show_gcode, "gcode"),
            nc("load_nc", texts.ACT_LOAD_NC, texts.ACT_LOAD_NC_TIP, self.load_nc, "gcode_load"),
            nc("save_nc", texts.ACT_SAVE_NC, texts.ACT_SAVE_NC_TIP, self.save_nc, "gcode_save"),
        ], "grp_nc")
        page.add_group(texts.RGROUP_IMAGE2, [
            nc("image_load", texts.ACT_IMAGE_INSERT, texts.ACT_IMAGE_INSERT_TIP,
               self.insert_image),
            # „Vektorisieren“ und „Konturen übernehmen“ waren doppelt;
            # übernommen wird nur noch mit dem Knopf unten im Bild-Fenster.
        ], "grp_image")
        page.add_group(texts.RGROUP_MACHINE, [
            nc("machine", texts.ACT_MACHINE, texts.ACT_MACHINE_TIP, self.show_machine),
            nc("view3d", texts.NC_VIEW3D, texts.NC_VIEW3D_TIP, self.show_3d),
        ], "grp_machine")
        page.add_group(texts.RGROUP_DRAWING_TEMPLATES, [
            nc("drawing_template_open", texts.ACT_DRAWING_TEMPLATE_OPEN,
               texts.ACT_DRAWING_TEMPLATE_OPEN_TIP, self.open_drawing_template),
            nc("drawing_template_save", texts.ACT_DRAWING_TEMPLATE_SAVE,
               texts.ACT_DRAWING_TEMPLATE_SAVE_TIP, self.save_drawing_template),
        ], "grp_drawing_templates")
        page.add_group(texts.RGROUP_SETTINGS, [
            nc("configure", texts.ACT_CONFIG, texts.ACT_CONFIG_TIP, self.configure, "settings"),
            nc("fonts", texts.ACT_FONTS, texts.ACT_FONTS_TIP, self.choose_font),
            nc("keys", texts.ACT_KEYS, texts.ACT_KEYS.replace("-\n", ""), self.edit_shortcuts,
               "keyboard"),
            self.example_action,
        ], "grp_settings")

        # Geometrie
        page = r.add_page("geometry", texts.RIBBON_GEOMETRY)
        # die wichtigen Fangarten als eigene Knöpfe; Hilfsnullpunkt weg
        page.add_group(texts.RGROUP_SNAPS, [
            *(snap[k] for k in ("end", "middle", "center", "intersection", "tangent")),
            Small([snap["auto"], snap["ortho"], snap["grid"], snap["perpendicular"],
                   nc("grid_setup", texts.ACT_GRID, texts.ACT_GRID_TIP, self.edit_grid)]),
        ], "grp_snaps")
        page.add_group(texts.RGROUP_LINES, g[texts.GROUP_LINE], "grp_lines")
        page.add_group(texts.RGROUP_ARCS, [Variants(texts.VAR_ARCS, g[texts.GROUP_ARC])],
                       "grp_arcs")
        page.add_group(texts.RGROUP_CIRCLES, [Variants(texts.VAR_CIRCLES,
                                                       g[texts.GROUP_CIRCLE])], "grp_circles")
        page.add_group(texts.RGROUP_RECTS, [Variants(texts.VAR_RECTS, g[texts.GROUP_RECT])],
                       "grp_rects")
        page.add_group(texts.RGROUP_SPECIAL, g[texts.GROUP_SHAPES], "grp_special")
        page.add_group(texts.RGROUP_TEXT, g[texts.GROUP_TEXT], "grp_text")
        # Tiefe (Z-Ausdehnung) für Geometrien festlegen
        self.depth_action = nc("depth", texts.ACT_DEPTH, texts.ACT_DEPTH_TIP,
                               self.edit_depth, "view3d")
        page.add_group(texts.RGROUP_DEPTH, [self.depth_action], "grp_depth")

        # Bearbeiten
        page = r.add_page("edit", texts.RIBBON_EDIT)
        self.delete_action.setIcon(icon("delete"))
        # Löschen wie jeder Befehl: erst Löschen, dann die Konturen
        # anklicken, rechte Maustaste löscht. Mit Auswahl löscht es sofort.
        page.add_group(texts.RGROUP_EDIT, [
            Small([self.undo_action, self.redo_action, self.select_all_action]), ta["delete"],
        ], "grp_edit")
        # Auswählen gehört hierher; Reihe unter Kopieren,
        # Spiegelkopie unter Spiegeln. Das Achsen-Häkchen fürs
        # Skalieren sitzt in der Eingabeleiste.
        # kein eigener Knopf „Auswählen“ mehr; ausgewählt wird immer,
        # ohne Befehl wie in jedem Befehl, per Klick oder Rahmen (Esc = ohne Befehl).
        # Messen gehört zu Bearbeiten
        page.add_group(texts.RGROUP_MEASURE, [ta["measure"]], "grp_measure")
        page.add_group(texts.RGROUP_MOVE, [
            ta["move"],
            ta["copy"], ta["rotate"],
            Variants(texts.VAR_MIRROR, [ta["mirror"], ta["mirror_copy"]]),
            Small([ta[k] for k in ("array", "grid_array", "scale", "stretch", "distort")]),
        ], "grp_move")
        page.add_group(texts.RGROUP_BREAK, [
            *(ta[k] for k in ("explode", "trim", "join", "fillet", "chamfer", "offset")),
            Small([ta[k] for k in ("split", "split_interval", "extend", "lengthen",
                                   "trim_both", "reverse")]),
        ], "grp_break")
        page.add_group(texts.RGROUP_AREA, [
            *(ta[k] for k in ("union", "difference", "intersection")),
            Small([*(ta[k] for k in ("xor", "area_cut", "area_delete", "area_trim")),
                   dp.keep_originals, dp.corner_radius]),
        ], "grp_area")
        page.add_group(texts.RGROUP_EXTRA,
                       [ta["change_type"], Small([ta["group"], ta["ungroup"]])], "grp_extra")

        # Ansicht
        page = r.add_page("view", texts.RIBBON_VIEW)
        self.zoom_window_action = nc("zoom_window", texts.ACT_ZOOM_WINDOW,
                                     texts.ACT_ZOOM_WINDOW_TIP, self.zoom_window)
        self.zoom_window_action.setShortcut(QKeySequence("Ctrl+W"))
        self.addAction(self.zoom_window_action)
        self.zoom_prev_action = nc("zoom_prev", texts.ACT_ZOOM_PREV, texts.ACT_ZOOM_PREV_TIP,
                                   self.zoom_previous)
        page.add_group(texts.RGROUP_CURRENT_VIEW, [
            self.zoom_action, self.zoom_window_action, self.zoom_prev_action,
            nc("zoom_in", texts.ACT_ZOOM_IN, texts.ACT_ZOOM_IN, lambda: self.zoom(1.5)),
            nc("zoom_out", texts.ACT_ZOOM_OUT, texts.ACT_ZOOM_OUT, lambda: self.zoom(1 / 1.5)),
        ], "grp_current_view")
        # „3D“ zeigt die Konstruktion selbst räumlich, nicht die Simulation
        self.view3d_action = nc("drawing3d", texts.ACT_3D, texts.ACT_3D_TIP, self.set_3d)
        self.view3d_action.setCheckable(True)
        self.shading_action = nc("shading", texts.ACT_SHADING, texts.ACT_SHADING_TIP,
                                 self.set_shading)
        self.shading_action.setCheckable(True)
        page.add_group(texts.RGROUP_SCREEN, [
            nc("refresh", texts.ACT_REFRESH, texts.ACT_REFRESH_TIP, self.refresh_view),
            self.view3d_action, self.shading_action,
        ], "grp_screen")
        self._build_display_options()
        self.gradient_action = nc("gradient", texts.ACT_GRADIENT, texts.ACT_GRADIENT_TIP,
                                  self.set_gradient)
        self.gradient_action.setCheckable(True)
        self.theme_action = nc("theme", texts.ACT_THEME[theme.current()], texts.ACT_THEME_TIP,
                               self.toggle_theme)
        self.splash_action = nc("splash", texts.ACT_SPLASH, texts.ACT_SPLASH_TIP,
                                lambda on: self._settings.setValue(KEY_SPLASH, on))
        self.splash_action.setCheckable(True)
        self.splash_action.setChecked(splash_enabled(self._settings))
        page.add_group(texts.RGROUP_DISPLAY_OPTIONS, [
            self.theme_action,
            nc("display_options", texts.ACT_OPTIONS, texts.ACT_OPTIONS_TIP,
               lambda: self.options_menu.popup(QCursor.pos())),
            nc("background", texts.NC_BACKGROUND, texts.NC_BACKGROUND_TIP,
               self.choose_background),
            self.gradient_action, self.splash_action,
        ], "grp_display")
        pm = self.dock_side.toggleViewAction()
        pm.setIcon(icon("sidebar"))
        pm.setText(texts.ACT_PROJECT_MANAGER)
        pm.setToolTip(texts.ACT_PROJECT_MANAGER_TIP)
        props = self.dock_properties.toggleViewAction()
        props.setIcon(icon("properties"))
        props.setText(texts.ACT_PROPERTIES)
        props.setToolTip(texts.ACT_PROPERTIES_TIP)
        snap_toggle = dp.snap_bar.toggleViewAction()
        snap_toggle.setIcon(icon("snap_end"))
        snap_toggle.setText(texts.ACT_SNAP_BAR)
        snap_toggle.setToolTip(texts.ACT_SNAP_BAR_TIP)
        page.add_group(texts.RGROUP_PROJECT_MANAGER,
                       [pm, props, snap_toggle, self.reset_toolbars_action], "grp_pm")

        # NC-Pfade
        page = r.add_page("nc", texts.RIBBON_NC)
        page.add_group(texts.RGROUP_TOOL, [
            nc("tools", texts.ACT_TOOL_DEFINE, texts.NC_TOOLS_TIP, self.show_tools),
            # Seite und Richtung der Kontur festlegen
            nc("tool_side", texts.ACT_TOOL_SIDE, texts.ACT_TOOL_SIDE_TIP, self.edit_tool_side),
        ], "grp_tool")
        page.add_group(texts.RGROUP_MACHINING, [
            nc("templates", texts.ACT_STYLES, texts.NC_TEMPLATES_TIP, self.show_templates),
            nc("profile", texts.ACT_PROFILE, texts.ACT_PROFILE_TIP,
               lambda: self.new_operation("profile")),
            nc("pocket", texts.ACT_POCKET, texts.ACT_POCKET_TIP,
               lambda: self.new_operation("pocket")),
            nc("edit_op", texts.ACT_EDIT_OP, texts.ACT_EDIT_OP_TIP, self.edit_current_operation),
        ], "grp_machining")
        page.add_group(texts.RGROUP_COMPUTE, [
            nc("compute_all", texts.NC_COMPUTE, texts.NC_COMPUTE_TIP,
               self.ops_model.compute_stale),
            nc("ops_list", texts.NC_OPS_LIST, texts.NC_OPS_LIST_TIP, self.show_operations,
               "operations"),
        ], "grp_compute")
        page.add_group(texts.RGROUP_OUTPUT, [
            nc("simulation", texts.ACT_SIMULATION, texts.ACT_SIMULATION_TIP,
               self.show_simulation),
            self.nc_actions["show_nc"], self.nc_actions["save_nc"],
        ], "grp_output")

        # Simulation: eigener Reiter oben
        page = r.add_page("sim", texts.RIBBON_SIM)
        page.add_group(texts.RGROUP_SIM, [
            nc("sim_view", texts.ACT_SIM_VIEW, texts.ACT_SIM_VIEW_TIP, self.show_sim_view,
               "simulation"),
        ], "grp_sim")
        self.stock_visible_action = nc("stock_visible", texts.ACT_STOCK_VISIBLE,
                                       texts.ACT_STOCK_VISIBLE_TIP, self.set_stock_visible)
        self.stock_visible_action.setCheckable(True)
        self.stock_visible_action.setChecked(True)
        self.fixtures_visible_action = nc("fixtures_visible", texts.ACT_FIXTURES_VISIBLE,
                                          texts.ACT_FIXTURES_VISIBLE_TIP,
                                          self.set_fixtures_visible, "fixtures")
        self.fixtures_visible_action.setCheckable(True)
        self.fixtures_visible_action.setChecked(True)
        machine_visible = self.machine_visible_action = nc(
            "machine_visible", texts.ACT_MACHINE_VISIBLE, texts.ACT_MACHINE_VISIBLE_TIP,
            self.set_machine_visible, "machine")
        machine_visible.setCheckable(True)
        page.add_group(texts.RGROUP_SIM_SHOW, [
            self.stock_visible_action,
            nc("stock_color", texts.ACT_STOCK_COLOR, texts.ACT_STOCK_COLOR_TIP,
               self.project_page.choose_color),
            self.fixtures_visible_action, machine_visible,
        ], "grp_sim_show")
        page.add_group(texts.RGROUP_SIM_SETUP, [
            nc("fixtures", texts.ACT_FIXTURES, texts.ACT_FIXTURES_TIP, self.edit_fixtures),
            nc("machine_setup", texts.ACT_MACHINE_SETUP, texts.ACT_MACHINE_SETUP_TIP,
               self.project_page.edit_machine, "machine"),
            nc("geometry_folder", texts.ACT_GEOMETRY_FOLDER, texts.ACT_GEOMETRY_FOLDER_TIP,
               self.open_geometry_folder, "open"),
        ], "grp_sim_setup")
        assert all(a in r.all_actions() for grp in GROUPS for a in g[grp] if grp in (
            texts.GROUP_LINE, texts.GROUP_CIRCLE, texts.GROUP_ARC, texts.GROUP_RECT,
            texts.GROUP_SHAPES))

        r.setCurrentIndex(r.index_of("geometry"))
        r.currentChanged.connect(self._ribbon_changed)
        r.tabBarClicked.connect(lambda i: self._ribbon_changed(i, force=True))
        # Menüleiste und Menüband zusammen über der ganzen Fensterbreite
        top = QWidget()
        col = QVBoxLayout(top)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addWidget(self.classic_menu)
        col.addWidget(r)
        self.setMenuWidget(top)
        self._hide_menu_bar()

        snap_bar = dp.snap_bar
        snap_bar.setIconSize(QSize(SMALL_ICON, SMALL_ICON))
        for action in snap_bar.actions_by_name.values():
            button = snap_bar.widgetForAction(action)
            if button is not None:
                button.setFixedSize(SMALL, SMALL)
        self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, snap_bar)
        self.toolbars = [snap_bar]
        self.toolbars_menu.addAction(snap_bar.toggleViewAction())
        self.draw_page.activated.connect(self._drawing_activated)
        self._default_state = self.saveState()
        self.detached: dict[str, QToolBar] = {}
        for group in self.ribbon.all_groups():
            group.set_mode(str(self._settings.value(_KEY_BUTTONS + group.objectName(), "") or ""))
            group.detach_requested.connect(self.detach_group)
            group.mode_requested.connect(self.set_group_mode)
        self.ribbon.equalize()
        saved = self._settings.value(_KEY_DETACHED, [])
        names = [saved] if isinstance(saved, str) else (
            [str(n) for n in saved] if isinstance(saved, (list, tuple)) else [])
        for group in self.ribbon.all_groups():
            if group.objectName() in names:
                self.detach_group(group, remember=False)
        gradient = self._settings.value(_KEY_GRADIENT, True)
        self.gradient_action.setChecked(str(gradient).lower() in ("true", "1"))
        self.set_gradient(self.gradient_action.isChecked())

    def _ribbon_changed(self, index: int, force: bool = False) -> None:
        """Reiter im Menüband gewählt: „Datei“ zeigt die Datei-Seite, sonst die Zeichnung."""
        key = self.ribbon.key_at(index)
        if key == "file":
            self.show_backstage()
            return
        if self.tabs.currentIndex() == BACKSTAGE_TAB or force or key in ("edit", "geometry"):
            self.tabs.setCurrentIndex(DRAW_TAB)
        if key == "sim":
            self.show_sim_view()
            return
        if self.tabs.currentIndex() == SIM_TAB:
            self.tabs.setCurrentIndex(DRAW_TAB)
        if key == "nc" and force:
            self.side_tabs.setCurrentWidget(self.templates_panel)
        elif key in ("edit", "geometry") and self.side_tabs.currentWidget() is self.sim_side:
            self.side_tabs.setCurrentWidget(self.layers_side)

    def _page_changed(self, index: int) -> None:
        """Seite gewechselt (z. B. „In Simulation prüfen“): Menüband und Leiste nachziehen."""
        # Die Datei-Seite nutzt die ganze Fläche; danach kommen Leisten und Band wieder.
        hideable: tuple[QWidget, ...] = (self.dock_side, self.dock_properties,
                                         self.draw_page.snap_bar)
        if index == BACKSTAGE_TAB:
            if self._dock_before_backstage is None:
                self._dock_before_backstage = [not w.isHidden() for w in hideable]
            for w in hideable:
                w.hide()
            self.ribbon.setMaximumHeight(self.ribbon.tabBar().sizeHint().height())
        elif self._dock_before_backstage is not None:
            for w, visible in zip(hideable, self._dock_before_backstage, strict=True):
                w.setVisible(visible)
            self._dock_before_backstage = None
            self.ribbon.setMaximumHeight(16777215)
        if index == SIM_TAB and self.side_tabs.currentWidget() is not self.sim_side:
            self.side_tabs.blockSignals(True)
            self.side_tabs.setCurrentWidget(self.sim_side)
            self.side_tabs.blockSignals(False)
        target = PAGE_RIBBON.get(index)
        if target is None or self.ribbon.key_at(self.ribbon.currentIndex()) == target:
            return
        self.ribbon.blockSignals(True)
        self.ribbon.setCurrentIndex(self.ribbon.index_of(target))
        self.ribbon.blockSignals(False)

    def _side_changed(self, index: int) -> None:
        """Projektmanager unten umgeschaltet.

        Der Reiter „Simulation“ unten zeigt nur die
        Steuerelemente; die große Ansicht wechselt über den Reiter oben.
        """

    def _drawing_activated(self) -> None:
        """Zeichenbefehl gewählt: Zeichnung zeigen (Reiter bleibt, wenn er schon passt)."""
        if self.tabs.currentIndex() != DRAW_TAB:
            self.tabs.setCurrentIndex(DRAW_TAB)

    def set_group_mode(self, group: RibbonGroup, mode: str) -> None:
        """Gruppe auf große oder kleine Schaltflächen stellen und das merken."""
        group.set_mode(mode)
        self._settings.setValue(_KEY_BUTTONS + group.objectName(), mode)

    def detach_group(self, group: RibbonGroup, remember: bool = True) -> QToolBar:
        """Gruppe des Menübands als eigene, frei verschiebbare Werkzeugleiste."""
        name = group.objectName()
        if name in self.detached:
            return self.detached[name]
        bar = QToolBar(group.caption, self)
        bar.setObjectName(f"tb_{name}")
        bar.setIconSize(QSize(RIBBON_ICON, RIBBON_ICON))
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        bar.setMovable(True)
        bar.setFloatable(True)
        for b in group.buttons:
            menu = b.menu()
            action = b.defaultAction()
            if menu is not None:
                tb = RibbonButton(None, b.large, group.large_width)
                tb.setMenu(menu)
                tb.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
                tb.setDefaultAction(action)
                tb.set_large(b.large, group.large_width)
                for a in menu.actions():
                    a.triggered.connect(lambda _=False, act=a, btn=tb: btn.setDefaultAction(act))
                bar.addWidget(tb)
            elif action is not None:
                bar.addWidget(RibbonButton(action, b.large, group.large_width))
        bar.addSeparator()
        back = bar.addAction(texts.TB_BACK)
        back.setToolTip(texts.TB_BACK_TIP)
        back.triggered.connect(lambda: self.attach_group(name))
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        group.hide()
        self._refit_ribbon()
        self.detached[name] = bar
        self.toolbars_menu.addAction(bar.toggleViewAction())
        if remember:
            self._settings.setValue(_KEY_DETACHED, list(self.detached))
        return bar

    def attach_group(self, name: str) -> None:
        """Gelöste Werkzeugleiste wieder ins Menüband."""
        bar = self.detached.pop(name, None)
        if bar is None:
            return
        self.toolbars_menu.removeAction(bar.toggleViewAction())
        self.removeToolBar(bar)
        bar.deleteLater()
        group = next((g for g in self.ribbon.all_groups() if g.objectName() == name), None)
        if group is not None:
            group.show()
            self._refit_ribbon()
        self._settings.setValue(_KEY_DETACHED, list(self.detached))

    def _refit_ribbon(self) -> None:
        for page in self.ribbon.pages.values():
            page.refit()

    def reset_toolbars(self) -> None:
        """Seitenleisten und Fangleiste wieder an ihren Anfangsplatz und einblenden."""
        for name in list(self.detached):
            self.attach_group(name)
        self.restoreState(self._default_state)
        for bar in self.toolbars:
            bar.setVisible(True)

    # --- Anzeige-Optionen, Konfigurieren ------------------------------------
    def _build_display_options(self) -> None:
        """Menü „Anzeige-Optionen“: jede Option bleibt an, bis man sie abschaltet."""
        self.options_menu = QMenu(texts.CFG_DISPLAY, self)
        self.options_menu.setToolTipsVisible(True)
        self.option_actions: dict[str, QAction] = {}
        for key in OPTION_ORDER:
            default = getattr(self.canvas.options, key)
            stored = self._settings.value(_KEY_OPTION + key, default)
            action = QAction(texts.OPTION_NAMES[key], self)
            action.setObjectName(f"option_{key}")
            action.setToolTip(texts.OPTION_TIPS[key])
            action.setCheckable(True)
            action.setChecked(str(stored).lower() in ("true", "1"))
            action.toggled.connect(lambda on, k=key: self.set_option(k, on))
            self.option_actions[key] = action
            self.options_menu.addAction(action)
            setattr(self.canvas.options, key, action.isChecked())
        self.option_actions["tool_sides"].setShortcut(QKeySequence("Ctrl+G"))
        self.addAction(self.option_actions["tool_sides"])
        self._apply_options()
        self.canvas.wheel_inverted = str(
            self._settings.value(_KEY_WHEEL, False)).lower() in ("true", "1")
        self.vectorize_page.canvas.wheel_inverted = self.canvas.wheel_inverted
        try:
            x, y = (float(v) for v in str(self._settings.value(_KEY_GRID, "")).split(";"))
            self.canvas.grid_spacing = (x, y) if x > 0 and y > 0 else None
        except ValueError:
            self.canvas.grid_spacing = None

    def set_option(self, key: str, on: bool) -> None:
        """Eine Anzeige-Option ein- oder ausschalten (wird gemerkt)."""
        setattr(self.canvas.options, key, on)
        self._settings.setValue(_KEY_OPTION + key, on)
        if self.option_actions[key].isChecked() != on:
            self.option_actions[key].setChecked(on)
        self._apply_options()

    def _apply_options(self) -> None:
        solid = self.simulation_page.solid
        if solid is not None:
            solid.show_holder = self.canvas.options.holder
            solid.update()
        self.canvas.update()
        self.draw_page.wire_view.update()

    def configure(self) -> None:
        """Fenster „Konfigurieren“."""
        dialog = SettingsDialog(self.config(), {
            "general": [(texts.CFG_KEYS, self.edit_shortcuts), (texts.CFG_FONTS,
                                                                self.choose_font)],
            "drawing": [(texts.CFG_BACKGROUND, self.choose_background),
                        (texts.CFG_GRID, self.edit_grid)],
        }, self)
        if dialog.exec():
            self.set_config(dialog.value())

    def config(self) -> Config:
        """Jetzige Einstellungen."""
        return Config(recent_limit(self._settings), self.splash_action.isChecked(),
                      self.canvas.wheel_inverted,
                      self.gradient_action.isChecked(),
                      {k: a.isChecked() for k, a in self.option_actions.items()},
                      check_enabled(self._settings))

    def set_config(self, config: Config) -> None:
        """Einstellungen übernehmen und merken."""
        self._settings.setValue(KEY_LIMIT, config.recent)
        self._settings.setValue(KEY_SPLASH, config.splash)
        self._settings.setValue(KEY_CHECK, config.updates)
        self.splash_action.setChecked(config.splash)
        self._settings.setValue(_KEY_WHEEL, config.wheel_inverted)
        for canvas in (self.canvas, self.vectorize_page.canvas):
            canvas.wheel_inverted = config.wheel_inverted
        self.gradient_action.setChecked(config.gradient)
        self.set_gradient(config.gradient)
        for key, on in config.options.items():
            self.set_option(key, on)

    def edit_grid(self) -> None:
        """Fenster „Raster und Ortho“."""
        snap = self.draw_page.snap_bar.actions_by_name
        dialog = GridDialog(self.canvas.grid_spacing, snap["grid"].isChecked(),
                            snap["ortho"].isChecked(), self)
        if dialog.exec():
            self.set_grid(dialog.spacing())
            snap["grid"].setChecked(dialog.grid_on.isChecked())
            snap["ortho"].setChecked(dialog.ortho_on.isChecked())

    def set_grid(self, spacing: tuple[float, float] | None) -> None:
        """Rasterabstand in X und Y; None = passend zum Zoom."""
        self.canvas.grid_spacing = spacing
        self._settings.setValue(_KEY_GRID, "" if spacing is None else f"{spacing[0]};{spacing[1]}")
        self.canvas.update()

    def choose_font(self) -> None:
        """Schrift wählen, mit der neue Texte beginnen."""
        dialog = FontDialog(str(self._settings.value(KEY_FONT, "") or ""), self)
        if dialog.exec():
            self._settings.setValue(KEY_FONT, dialog.name())
            self.statusBar().showMessage(texts.MSG_FONT_SET.format(name=dialog.name()), 6000)

    # --- Kontextmenü --------------------------------------------------------
    def build_context_menu(self) -> QMenu:
        """Rechte Maustaste ohne Befehl: was mit der Auswahl bzw. der Ansicht geht."""
        menu = QMenu(self)
        ta = self.draw_page.tool_actions
        last = self.draw_page.last_key
        if last:
            title = tool_by_key(last).title
            menu.addAction(ta[last].icon(), texts.CTX_REPEAT.format(name=title),
                           lambda: self.draw_page.start_tool(last))
            menu.addSeparator()
        if self.canvas.selected:
            ids = self.canvas.selected
            doc = self.project.document
            keys = ["move", "copy", "rotate", "mirror", "scale", None, "change_type"]
            if len(ids) > 1:
                keys.append("group")
            if any(doc.group_of(i) for i in ids):
                keys.append("ungroup")
            for key in keys:
                if key is None:
                    menu.addSeparator()
                else:
                    menu.addAction(ta[key].icon(), tool_by_key(key).title, ta[key].trigger)
            item = next((t for i in ids if (t := doc.text_of(i)) is not None), None)
            if item is not None:
                menu.addAction(ta["text_edit"].icon(), texts.TOOL_TEXT_EDIT,
                               lambda: self.draw_page.edit_text(item))
            menu.addAction(self.depth_action)
            menu.addSeparator()
            menu.addAction(texts.CTX_DESELECT, lambda: self.canvas.set_selection(set()))
            menu.addAction(self.delete_action)
        else:
            for action in (self.undo_action, self.redo_action, self.select_all_action):
                menu.addAction(action)
        menu.addSeparator()
        zoom = menu.addMenu(texts.CTX_ZOOM)
        for action in (self.zoom_action, self.zoom_window_action, self.zoom_prev_action):
            zoom.addAction(action)
        menu.addAction(self.view3d_action)
        return menu

    def open_context_menu(self, at: QPoint) -> None:
        self.build_context_menu().popup(at)

    def _select_layer(self, layer_id: str) -> None:
        self.canvas.set_selection({e.id for e in self.project.document.entities_on(layer_id)})

    def _selection_to_layer(self, layer_id: str) -> None:
        doc = self.project.document
        chosen = [e for e in doc.entities if e.id in self.canvas.selected]
        if chosen:
            with doc.transaction(texts.LAYER_CTX_MOVE):
                for e in chosen:
                    doc.replace([e.id], [with_layer(e, layer_id)])

    # --- Zeichnungsvorlagen --------------------------------------------------
    def drawing_templates_dir(self) -> Path:
        """Ordner der Zeichnungsvorlagen im Benutzerordner."""
        folder = self.store.dir / "zeichnungsvorlagen"
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def open_drawing_template(self) -> None:
        """Vorlage wählen und als neues Projekt öffnen."""
        if not self._ask_save():
            return
        name, _ = QFileDialog.getOpenFileName(
            self, texts.ACT_DRAWING_TEMPLATE_OPEN.replace("\n", " "),
            str(self.drawing_templates_dir()), texts.FILTER_PROJECT)
        if name:
            self.load_drawing_template(Path(name))

    def load_drawing_template(self, path: Path) -> bool:
        """Neues, ungespeichertes Projekt mit dem Inhalt der Vorlage."""
        try:
            project = load_project(path)
        except (OSError, ProjectFileError) as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return False
        self._set_project(project, path)
        self.path = None  # Speichern darf die Vorlage nicht überschreiben
        self._extra_modified = True
        self._update_title()
        self.statusBar().showMessage(texts.MSG_TEMPLATE_OPENED.format(name=path.stem), 6000)
        return True

    def save_drawing_template(self) -> None:
        """Offenes Projekt als Vorlage ablegen."""
        name, _ = QFileDialog.getSaveFileName(
            self, texts.ACT_DRAWING_TEMPLATE_SAVE.replace("\n", " "),
            str(self.drawing_templates_dir()), texts.FILTER_PROJECT_SAVE)
        if name:
            self.store_drawing_template(Path(name))

    def store_drawing_template(self, path: Path) -> bool:
        """Vorlage schreiben; das offene Projekt behält seinen eigenen Dateinamen."""
        if path.suffix.lower() not in PROJECT_SUFFIXES:
            path = path.with_name(path.name + FILE_SUFFIX)
        try:
            save_project(path, self.project)
        except OSError as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return False
        self.statusBar().showMessage(texts.MSG_TEMPLATE_SAVED.format(name=path.stem), 6000)
        return True

    def stock_from(self, lo: Vec2, hi: Vec2) -> None:
        """Rohteil bekommt Länge und Breite dieser Fläche (Element-Typ „Material“)."""
        old = self.project.stock
        new = replace(old, size=(round(hi.x - lo.x, 3), round(hi.y - lo.y, 3), old.size[2]))
        fitting = [o for o in (old.origin, *ORIGINS)
                   if stock_rect(replace(new, origin=o))[0].distance_to(lo) < 0.01]
        if fitting:
            new = replace(new, origin=fitting[0])
        self.project.stock = new
        self.project_page.set_project(self.project)
        self._stock_changed()
        start = stock_rect(new)[0]
        text = texts.MSG_STOCK_FROM if fitting else texts.MSG_STOCK_FROM_SHIFT
        self.statusBar().showMessage(text.format(
            x=_fmt(new.size[0]), y=_fmt(new.size[1]), dx=_fmt(lo.x - start.x),
            dy=_fmt(lo.y - start.y)), 10000)

    # --- Fräsen ------------------------------------------------------------
    def show_tools(self) -> None:
        """Werkzeugbibliothek zeigen (nochmal klicken: zurück zur Zeichnung)."""
        self.tabs.setCurrentIndex(DRAW_TAB if self.tabs.currentIndex() == TOOLS_TAB
                                  else TOOLS_TAB)

    def _tools_done(self) -> None:
        """Werkzeugbibliothek verlassen; Änderungen am Werkzeug vorher speichern."""
        if self.tools_page.dirty and not self.tools_page.save():
            return
        self.tabs.setCurrentIndex(DRAW_TAB)

    def show_simulation(self) -> None:
        """Simulation öffnen: Reiter oben, Ansicht in der Mitte, Steuerung links."""
        self.ribbon.setCurrentIndex(self.ribbon.index_of("sim"))
        self.show_sim_view()

    def show_sim_view(self) -> None:
        self.dock_side.show()
        self.side_tabs.setCurrentWidget(self.sim_side)
        if self.tabs.currentIndex() != SIM_TAB:
            self.tabs.setCurrentIndex(SIM_TAB)

    def set_fixtures_visible(self, on: bool) -> None:
        self.canvas.show_fixtures = on
        self.canvas.update()
        self.draw_page.wire_view.update()
        self._show_fixtures_in_sim()

    def edit_fixtures(self) -> FixturesDialog:
        """Fenster „Spannmittel“ (Vakuumtisch, Schraubstock, Spanneisen)."""
        lo, _hi = stock_rect(self.project.stock)
        dialog = FixturesDialog(self.project.fixtures, self.project.stock.size,
                                (lo.x, lo.y), self)
        self.fixtures_dialog = dialog
        dialog.accepted.connect(lambda: self.set_fixtures(dialog.fixtures()))
        dialog.show()
        return dialog

    def set_fixtures(self, fixtures: list[Fixture]) -> None:
        self.project.fixtures = list(fixtures)
        self.simulation_page.pause()
        self._show_stock()
        self.simulation_page.refresh_machine_checks()
        self._mark_modified()
        self.statusBar().showMessage(texts.MSG_FIXTURES_SET.format(count=len(fixtures)), 6000)

    def set_machine_visible(self, on: bool, go_to: bool = True) -> None:
        """Maschine in der 3D-Simulation zeigen (Modell aus dem Ordner Geometrien).

        ``go_to=False`` bleibt auf der aktuellen Seite (Programmstart, Projekt öffnen).
        """
        self._settings.setValue(_KEY_MACHINE, on)
        self.machine_model = None
        if on:
            machine = self.project_page.machine()
            name = machine.model
            available = list_models(self.store.models_dir)
            if not name and available:
                # Knopf ging bei der AL1290 nicht an – dann das
                # vorhandene Modell zeigen und sagen, welches es ist
                name = available[0]
                if go_to:
                    self.statusBar().showMessage(
                        texts.MSG_MACHINE_MODEL_FALLBACK.format(name=machine.name, model=name),
                        10000)
            if not name:
                self.statusBar().showMessage(
                    texts.MSG_NO_MACHINE_MODEL.format(name=machine.name), 10000)
            else:
                try:
                    self.machine_model = load_model(self.store.models_dir / name)
                except (OSError, DataFileError) as exc:
                    self.statusBar().showMessage(
                        texts.MSG_MACHINE_MODEL_ERROR.format(error=exc), 15000)
            if self.machine_model is not None and self.simulation_page.solid is None:
                self.statusBar().showMessage(texts.MSG_MACHINE_NO_3D, 10000)
        self.machine_visible_action.setChecked(self.machine_model is not None)
        self._show_machine_in_sim()
        self.jog_panel.setEnabled(self.machine_model is not None)
        self.simulation_page.set_machine_shown(self.machine_model is not None)
        if self.machine_model is not None:
            self._setup_jog(self.project_page.machine(), name)
        if self.machine_model is not None and go_to:
            self.show_sim_view()
            if self.simulation_page.solid is not None:
                self.simulation_page.views.setCurrentWidget(self.simulation_page.solid)

    def _setup_jog(self, machine: Machine, model: str, keep_position: bool = False) -> None:
        """Fahrfeld auf die Maschine einstellen: Startpunkt, Verfahrweg, Eilgang."""
        park = machine.park
        if park == (0.0, 0.0, 0.0):  # eigenes Profil ohne Startpunkt: den des Modells
            park = next((m.park for m in self.store.machines.values()
                         if m.model == model and m.park != (0.0, 0.0, 0.0)), park)
        spans = [abs(hi - lo) for lo, hi in (machine.travel_x, machine.travel_y,
                                             machine.travel_z)]
        limits = ((0.0, 0.0, 0.0), (spans[0], spans[1], spans[2])) if any(spans) else None
        if keep_position:
            self.jog_panel.limits = limits
            self.jog_panel.rapid = machine.rapid_feed or self.jog_panel.rapid
            self.jog_panel.rapid_z = machine.rapid_feed_z or self.jog_panel.rapid
        else:
            self.jog_panel.setup(park, limits, machine.rapid_feed, machine.rapid_feed_z)
        self.jog_panel.set_point("zero", self.sim_work_zero())
        self.jog_panel.set_point("park", park)
        self.jog_panel.set_point("sensor", (*machine.tool_sensor, machine.tool_sensor_z))

    def _zero_xy(self) -> tuple[float, float] | None:
        z = self.project.sim_work_zero
        return None if z is None else (z[0], z[1])

    def sim_work_zero(self) -> tuple[float, float, float]:
        """Werkstücknullpunkt der Simulation (Maschinenkoordinaten); Z = Oberseite
        Werkstück, das auf dem T-Nutentisch liegt."""
        if self.machine_model is not None:
            return self.machine_model.work_zero_at(self._zero_xy(), self.project.stock.size[2],
                                                   self._sim_stickout())
        return (0.0, 0.0, self.project.stock.size[2])

    def _sim_stickout(self) -> float:
        """Ausspannlänge des Werkzeugs, das die Simulation gerade zeigt."""
        tool = self.simulation_page.current_tool()
        return tool.stickout if tool is not None else 0.0

    def _point_changed(self, key: str, pos: tuple[float, float, float]) -> None:
        """Maschinenpunkt aus dem Fahrfeld übernehmen (nur Simulation, nie G-Code)."""
        if key == "zero":
            self.simulation_page.pause()
            self.project.sim_work_zero = pos  # Z wird aus Werkstück und Tisch berechnet
            self._mark_modified()
            self._show_machine_in_sim()
            self.jog_panel.set_point("zero", self.sim_work_zero())
            self.simulation_page.refresh_machine_checks()
            return
        machine = self.project_page.machine()
        if key == "park":
            machine = replace(machine, park=pos)
        else:
            machine = replace(machine, tool_sensor=(pos[0], pos[1]), tool_sensor_z=pos[2])
        self.project_page.save_machine(machine)

    def _jog_moved(self, pos: tuple[float, float, float]) -> None:
        solid = self.simulation_page.solid
        if solid is not None:
            solid.set_machine_pos(pos)
        message = self.collision_message(pos)
        if message:
            self.jog_panel.stop()
            self._collision_found(message)

    def _check_machine_program(self) -> list[CheckWarning]:
        """Programm gegen die gewählte Maschine prüfen, auch wenn sie ausgeblendet ist.

        Hat sie kein eigenes Modell, gilt das gezeigte Ersatzmodell, entsprechend
        gekennzeichnet.
        """
        machine = self.project_page.machine()
        model = self.machine_model
        if machine.model and (model is None or model.folder.name != machine.model):
            try:
                model = load_model(self.store.models_dir / machine.model)
            except (OSError, DataFileError) as exc:
                return [CheckWarning(INCOMPLETE, texts.SIM_MODEL_ERROR.format(error=exc))]
        return check_machine_program(
            self.simulation_page.program.moves, model,
            self.simulation_page.tools_by_number(), self._zero_xy(),
            self.project.stock.size[2], self.project.fixtures, substitute=not machine.model,
        )

    def collision_message(self, pos: tuple[float, float, float] | None = None) -> str:
        """Meldung, wenn Fräser, Spannzangenmutter oder Spindel anstoßen (sonst "").

        ``pos`` = Maschinenlage beim Handfahren; ohne ``pos`` gilt die Lage des
        Werkzeugs in der laufenden Simulation.
        """
        model = self.machine_model
        if model is None:
            return ""
        zero = self.sim_work_zero()
        sim = self.simulation_page.sim
        tool = self.simulation_page.current_tool()
        if pos is None:
            work = getattr(sim, "pos", None) if sim is not None else None
            if work is None:
                return ""
            pos = model.work_to_machine(work, zero)
        stickout = tool.stickout if tool is not None else 0.0
        radius = tool.radius if tool is not None else 0.0
        fixtures = [(f.name, f.box()) for f in self.project.fixtures]
        hits = model.collisions(pos, zero, stickout, radius, fixtures)
        if not hits:
            return ""
        parts = ", ".join(f"{part_label(a)} ↔ {b}" for a, b in hits)
        return texts.MSG_COLLISION.format(parts=parts, x=pos[0], y=pos[1], z=pos[2])

    # --- Ablauf an der Maschine (nur Simulation) ------------------------
    def _sim_machine_pos(self, work: tuple[float, float, float]
                         ) -> tuple[float, float, float] | None:
        model = self.machine_model
        if model is None:
            return None
        pos = model.work_to_machine(work, self.sim_work_zero())
        self.jog_panel.sync_pos(pos)
        return pos

    def _travel(self, goal: tuple[float, float, float], then: Callable[[], None],
                z_last: bool = False) -> None:
        """Im Eilgang hinfahren (Z frei, X/Y, Z), danach ``then``."""
        self._after_travel = then
        self.jog_panel.move_to(goal, z_last=z_last, rapid=True)
        if self.jog_panel.motion is not None and self.jog_panel.motion.done:
            self.jog_panel.stop()
            self._jog_arrived()

    def _stop_travel(self) -> None:
        """Laufende Fahrt zum Wechselpunkt oder zurück abbrechen."""
        self._after_travel = None
        self.jog_panel.stop()

    def _sim_to_park(self) -> None:
        """Simulation „Zum Anfang“: laufende Fahrt abbrechen, Spindel an den Parkpunkt."""
        self._stop_travel()
        if self.machine_model is None:
            return
        self.jog_panel.jump_to_park()
        self.simulation_page.show_machine_spindle(self.jog_panel.position)

    def _jog_arrived(self) -> None:
        then, self._after_travel = self._after_travel, None
        if then is not None:
            then()

    def ask_tool_change(self, number: int, name: str) -> tuple[bool, bool]:
        """(starten?, messen?) – Fenster am Werkzeugwechselpunkt (Tests ersetzen das)."""
        dialog = ToolChangeDialog(number, name, self.measure_tool, self)
        ok = dialog.exec() == QDialog.DialogCode.Accepted
        self.measure_tool = dialog.measure.isChecked()
        return ok, self.measure_tool

    def _probe_point(self, machine: Machine) -> tuple[float, float, float]:
        """Am Längenmesstaster so weit absenken, bis das Werkzeug ihn berührt.

        Wie an der Maschine: über dem Taster nach unten fahren, bis er schaltet.
        Hier: bis kurz vor der ersten Berührung (Tisch bzw. Messhöhe), damit der
        Ablauf nicht als Kollision anhält.
        """
        x, y = machine.tool_sensor
        top = self.jog_panel.safe_z()
        floor = max(machine.tool_sensor_z, 0.0)
        z = top
        step = 1.0
        while z - step >= floor and not self.collision_message((x, y, z - step)):
            z -= step
        return (x, y, z)

    def _sim_sequence(self, event: str, number: int, go_on: Callable[[], None]) -> None:
        """Wie an der Maschine: zum Werkzeugwechselpunkt, Werkzeug einlegen (fragen),
        auf Wunsch messen, den ersten Punkt anfahren; am Ende zurück zum Wechselpunkt."""
        model = self.machine_model
        sim = self.simulation_page.sim
        if model is None or sim is None:
            go_on()
            return
        if sim.pos is not None:
            self.jog_panel.sync_pos(model.work_to_machine(sim.pos, self.sim_work_zero()))
        machine = self.project_page.machine()
        park = self.jog_panel.park
        if event == "end":
            self._travel(park, go_on)
            return
        tool = self.simulation_page.tools_by_number().get(number)
        name = tool.name if tool is not None else ""

        def approach() -> None:
            first = sim.next_point()
            if first is None:
                go_on()
                return
            stickout = tool.stickout if tool is not None else self._sim_stickout()
            zero = model.work_zero_at(self._zero_xy(), self.project.stock.size[2], stickout)
            self._travel(model.work_to_machine(first, zero), go_on)

        def at_park() -> None:
            ok, measure = self.ask_tool_change(number, name)
            if not ok:
                self.simulation_page.toggle_play()  # anhalten
                self.statusBar().showMessage(texts.SIM_TOOL_STOPPED, 6000)
                return
            self.simulation_page.insert_tool()
            if measure and machine.tool_sensor != (0.0, 0.0):
                self._travel(self._probe_point(machine), approach, z_last=True)
            else:
                approach()

        self._travel(park, at_park)

    def _collision_found(self, message: str) -> None:
        self.statusBar().showMessage(message, 15000)

    def _show_machine_in_sim(self) -> None:
        solid = self.simulation_page.solid
        if solid is not None:
            if solid.tool is None and self.store.tools:  # Fräser in der Spannzange zeigen
                solid.set_tool(next(iter(self.store.tools.values())), solid.tool_pos)
            solid.set_machine(self.machine_model, self._zero_xy(), self.project.stock.size[2])

    def open_geometry_folder(self) -> None:
        """Ordner mit den austauschbaren STL-Dateien im Explorer öffnen."""
        folder = self.store.geometry_dir
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _show_fixtures_in_sim(self) -> None:
        solid = self.simulation_page.solid
        if solid is None:
            return
        on = self.canvas.show_fixtures
        solid.set_fixtures([f.box() for f in self.project.fixtures], on)
        solid.set_machine(self.machine_model, self._zero_xy(), self.project.stock.size[2])
        c = self.canvas.stock_color
        solid.set_wood((c.redF(), c.greenF(), c.blueF()))

    def edit_current_operation(self) -> None:
        op_id = self.operations_panel.current_id()
        if not op_id:
            self.show_operations()
            self.statusBar().showMessage(texts.ACT_EDIT_OP_NONE, 6000)
            return
        self.open_operation_dialog(op_id)

    def show_templates(self) -> None:
        self.dock_side.show()
        self.side_tabs.setCurrentWidget(self.templates_panel)

    def show_operations(self) -> None:
        self.dock_side.show()
        self.side_tabs.setCurrentWidget(self.operations_panel)

    def selected_geometry(self) -> list[str]:
        """Gewählte Elemente der Zeichnung in Zeichnungsreihenfolge."""
        return [e.id for e in self.project.document.entities if e.id in self.canvas.selected]

    def set_stock_visible(self, on: bool) -> None:
        """Rohteil in Zeichnung und 3D-Drahtmodell zeigen oder ausblenden."""
        self.canvas.show_stock = on
        self.canvas.update()
        self.draw_page.wire_view.update()
        if self.simulation_page.solid is not None:  # gilt auch in der 3D-Simulation
            self.simulation_page.solid.set_stock_visible(on)
        if hasattr(self, "stock_visible_action") and self.stock_visible_action.isChecked() != on:
            self.stock_visible_action.setChecked(on)
        if self.layers_panel.stock_visible != on:
            self.layers_panel.stock_visible = on
            self.layers_panel.refresh()

    def open_pie_menu(self, global_pos: QPoint) -> PieMenu:
        """Kreismenü mit allen Reitern (Strg + rechte Maustaste)."""
        file_actions = [a for a in self.file_menu.actions() if not a.isSeparator()]
        menu = PieMenu(self.ribbon, {"file": [(texts.RIBBON_FILE, file_actions)]}, self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.pie_menu = menu
        menu.open_at(global_pos)
        return menu

    def edit_tool_side(self) -> ToolSideDialog:
        """Fenster „Frässeite“ öffnen; angeklickte Geometrien bekommen die Einstellung.

        Keine Auswahl vorher nötig, das Fenster bleibt
        offen, „Wechsel“ dreht beim Anklicken nur die Richtung um.
        """
        dialog = getattr(self, "tool_side_dialog", None)
        if dialog is None:
            dialog = ToolSideDialog(self)
            dialog.apply_selection.connect(
                lambda: self.apply_tool_side_dialog(self.selected_geometry()))
            dialog.finished.connect(lambda _r: self._tool_side_closed())
            self.tool_side_dialog = dialog
        if self._gathering is not None and self.canvas.tool is self._gathering[1]:
            # mitten in einer neuen Bearbeitung: danach dort weitermachen
            self._after_tool_side = (self._gathering[0], set(self.canvas.selected))
        self.draw_page.start_custom(PickTool(
            self.draw_page.context(), texts.ACT_TOOL_SIDE, texts.P_TOOL_SIDE,
            self.tool_side_picked, dialog.close))
        dialog.show()
        dialog.raise_()
        return dialog

    def _tool_side_closed(self) -> None:
        pending, self._after_tool_side = self._after_tool_side, None
        if not isinstance(self.canvas.tool, PickTool):
            return  # inzwischen läuft ein anderer Befehl
        self.draw_page.select_mode()
        if pending is not None:
            # erst wenn Rechtsklick bzw. Esc fertig verarbeitet ist
            QTimer.singleShot(0, lambda: self._resume_draft(*pending))

    def _resume_draft(self, draft: Operation, ids: set[str]) -> None:
        """Neue Bearbeitung nach „Frässeite“ fortsetzen, die Konturen sind schon gewählt."""
        if self.canvas.tool is None:
            self._pick_for_draft(draft)
            self.canvas.set_selection(ids)
            self.canvas.tool_state_changed.emit()

    def tool_side_picked(self, entity_id: str) -> None:
        """Klick auf eine Geometrie bei offenem Frässeite-Fenster."""
        dialog = self.tool_side_dialog
        doc = self.project.document
        closed = is_closed(doc.find(entity_id))
        side, direction = dialog.choice_for(closed)
        if dialog.toggle.isChecked():
            current = doc.tool_side_of(entity_id)
            if current is not None:
                side, direction = current
            direction = flipped(direction)
        self._set_tool_side([entity_id], side, direction)
        if self._after_tool_side is not None:
            self._after_tool_side[1].update(doc.with_groups([entity_id]))

    def apply_tool_side_dialog(self, ids: list[str]) -> None:
        """Einstellungen des Fensters auf mehrere Geometrien (offen/geschlossen getrennt)."""
        dialog = self.tool_side_dialog
        doc = self.project.document
        for closed in (True, False):
            part = [i for i in ids if is_closed(doc.find(i)) == closed]
            if part:
                self._set_tool_side(part, *dialog.choice_for(closed))

    def apply_tool_side(self, side: str, direction: str) -> None:
        """Frässeite für die Auswahl übernehmen; passende Konturbearbeitungen ziehen mit."""
        ids = self.selected_geometry()
        if ids:
            self._set_tool_side(ids, side, direction)

    def _set_tool_side(self, ids: list[str], side: str, direction: str) -> None:
        self.project.document.set_tool_side(ids, side, direction)
        # Bahnen der betroffenen Konturbearbeitungen sind jetzt veraltet;
        # „Berechnen“ bzw. „Aktualisieren“ in der Liste holt sie nach.
        self.ops_model.changed.emit()
        self.canvas.update()
        self.statusBar().showMessage(texts.MSG_TOOL_SIDE_SET.format(count=len(ids)), 6000)

    def new_operation(self, kind: str) -> Operation | None:
        """Tasche/Kontur anlegen.

        Mit Auswahl: sofort anlegen und das Einstellfenster öffnen. Ohne Auswahl:
        erst das Fenster, nach OK die Geometrie anklicken
        oder mit Rahmen wählen, rechte Maustaste legt die Bearbeitung an.
        """
        ids = self.selected_geometry()
        if not ids:
            self.new_operation_first(kind)
            return None
        op = self.ops_model.new(kind, ids)
        self.operations_panel.select(op.id)
        self.show_operations()
        self.statusBar().showMessage(
            texts.OPD_NEW_HINT.format(kind=texts.OP_TYPE_NAMES[kind]), 6000)
        self.open_operation_dialog(op.id)
        return op

    def new_operation_first(self, kind: str) -> OperationDialog:
        """Fenster für eine neue Bearbeitung ohne Geometrie; OK startet die Auswahl."""
        draft = self.ops_model.draft(kind)
        dialog = OperationDialog(draft, self.ops_model, parent=self, template_mode=True)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.accepted.connect(lambda: self._pick_for_draft(dialog.op))
        self.operation_dialog = dialog
        dialog.show()
        return dialog

    def _pick_for_draft(self, draft: Operation) -> None:
        name = texts.OP_TYPE_NAMES[draft.type]
        self.statusBar().showMessage(texts.OP_PICK_AFTER.format(kind=name), 10000)

        def done(ids: list[str]) -> None:
            if not ids:
                return
            op = self.ops_model.add_draft(draft, ids)
            self.operations_panel.select(op.id)
            self.show_operations()
            self._report_op(op)

        self.draw_page.gather(name, done)
        tool = self.canvas.tool
        if isinstance(tool, GatherTool):
            self._gathering = (draft, tool)

    def open_operation_dialog(self, op_id: str) -> OperationDialog | None:
        """Einstellfenster einer Bearbeitung öffnen (nicht blockierend)."""
        op = self.ops_model.find(op_id)
        if op is None:
            return None
        dialog = OperationDialog(op, self.ops_model, self.selected_geometry, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.accepted.connect(lambda: self._report_op(dialog.op))
        self.operation_dialog = dialog
        dialog.show()
        return dialog

    def _report_op(self, op: Operation) -> None:
        path = self.ops_model.paths.get(op.id)
        if path is None or not path.motions():
            self._show_no_path(op)
        else:
            self.statusBar().showMessage(
                texts.OP_COMPUTED.format(name=op.name, moves=len(path.motions())), 6000)

    def _show_no_path(self, op: Operation) -> None:
        """Ohne Fräspfad deutlich sagen, woran es liegt (nicht blockierend)."""
        reasons = self.ops_model.warnings(op) or [texts.OP_NO_PATH_UNKNOWN]
        box = QMessageBox(QMessageBox.Icon.Warning, texts.OP_NO_PATH_TITLE,
                          texts.OP_NO_PATH.format(name=op.name, reasons="\n".join(reasons)),
                          QMessageBox.StandardButton.Ok, self)
        box.setObjectName("no_path_box")
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.open()

    def apply_template(self, template: Template) -> list[Operation]:
        """Fräs-Vorlage auf die gewählten Konturen anwenden."""
        ids = self.selected_geometry()
        if not ids:
            self.statusBar().showMessage(texts.TPL_NEED_GEOMETRY.format(name=template.name), 8000)
            return []
        ops, missing = self.ops_model.from_template(template, ids)
        notes = [texts.TPL_TOOL_MISSING.format(dia=f"{d:g}") for d in missing]
        if ops:
            notes.insert(0, texts.TPL_APPLIED.format(name=template.name, count=len(ops)))
            self.operations_panel.select(ops[-1].id)
        else:
            notes.insert(0, texts.TPL_NOTHING.format(name=template.name))
        self.statusBar().showMessage(" ".join(notes), 10000)
        return ops

    def save_template(self, name: str | None = None) -> Template | None:
        """Gewählte Bearbeitung (bzw. alle mit derselben Kontur) als Vorlage speichern."""
        op = self.ops_model.find(self.operations_panel.current_id() or "")
        if op is None:
            self.statusBar().showMessage(texts.TPL_SAVE_NEED_OP, 6000)
            return None
        ops = [o for o in self.ops_model.ops if o.geometry == op.geometry] or [op]
        if name is None:
            tool = self.store.tools.get(op.tool)
            suggestion = f"{op.name} D{tool.diameter:02g} T{abs(op.depth):02g}" if tool else op.name
            name, ok = QInputDialog.getText(self, texts.TPL_SAVE_TITLE, texts.TPL_SAVE_LABEL,
                                            text=suggestion)
            if not ok or not name.strip():
                return None
        try:
            template = template_from_ops(name.strip(), texts.TPL_GROUP_OWN, ops, self.store.tools)
            self.store.put_template(template)
        except (DataFileError, OSError) as exc:
            QMessageBox.warning(self, texts.TITLE_ERROR, str(exc))
            return None
        self.templates_panel.select(template.name)
        self.statusBar().showMessage(texts.TPL_SAVED.format(name=template.name), 6000)
        return template

    def template_dialog(self, name: str | None) -> TemplateDialog:
        """Fenster zum Bearbeiten (Name) bzw. Neuanlegen (None) einer Vorlage."""
        template = self.templates_panel.template(name) if name else None
        return TemplateDialog(template, self.ops_model, self.templates_panel.groups(), self)

    def edit_template(self, name: str | None) -> Template | None:
        """Vorlage öffnen und nach „Speichern“ übernehmen."""
        dialog = self.template_dialog(name)
        if dialog.exec() != TemplateDialog.DialogCode.Accepted or dialog.template is None:
            return None
        return self.store_dialog_result(name, dialog)

    def store_dialog_result(self, name: str | None, dialog: TemplateDialog) -> Template | None:
        """„Speichern“ legt eine neue Vorlage an, die alte bleibt."""
        template = dialog.template
        if template is None:
            return None
        if dialog.as_new or not name:
            taken = {t.name for t in self.store.templates}
            return self.store_template(None, replace(
                template, name=unique_name(template.name, taken)))
        return self.store_template(name, template)

    def store_template(self, old_name: str | None, template: Template) -> Template | None:
        try:
            if old_name:
                self.store.replace_template(old_name, template)
            else:
                self.store.put_template(template)
        except (DataFileError, OSError) as exc:
            QMessageBox.warning(self, texts.TITLE_ERROR, str(exc))
            return None
        self.templates_panel.select(template.name)
        self.statusBar().showMessage(texts.TPL_SAVED.format(name=template.name), 6000)
        return template

    def copy_template(self, name: str) -> Template | None:
        template = self.templates_panel.template(name)
        if template is None:
            return None
        names = {t.name for t in self.store.templates}
        new_name = template.name + texts.TPL_COPY_SUFFIX
        while new_name in names:
            new_name += texts.TPL_COPY_SUFFIX
        return self.store_template(None, replace(template, name=new_name))

    def delete_template(self, name: str) -> None:
        answer = QMessageBox.question(self, texts.TPL_DELETE,
                                      texts.TPL_DELETE_ASK.format(name=name))
        if answer == QMessageBox.StandardButton.Yes:
            self.store.remove_template(name)

    # --- Bild --------------------------------------------------------------
    def show_vectorize(self) -> None:
        self.tabs.setCurrentIndex(VECTORIZE_TAB)

    def insert_image(self) -> None:
        self.tabs.setCurrentIndex(VECTORIZE_TAB)
        self.vectorize_page.choose_image()

    def show_machine(self) -> None:
        """Fenster „Maschine & Rohteil“ öffnen (nochmal klicken: schließen)."""
        if self.project_window.isVisible():
            self.project_window.close()
            return
        self.project_window.show()
        self.project_window.raise_()
        self.project_window.activateWindow()

    def show_backstage(self) -> None:
        self.backstage.refresh()
        self.tabs.setCurrentIndex(BACKSTAGE_TAB)

    def leave_backstage(self) -> None:
        """Datei-Seite verlassen: zurück zur Zeichnung, Reiter Projekt."""
        self.tabs.setCurrentIndex(DRAW_TAB)
        self.ribbon.blockSignals(True)
        self.ribbon.setCurrentIndex(self.ribbon.index_of("project"))
        self.ribbon.blockSignals(False)

    def _open_recent(self, name: str) -> None:
        path = Path(name)
        if not path.exists():
            QMessageBox.warning(self, texts.TITLE_ERROR, f"{path}\n{texts.BS_MISSING}")
            return
        if self._ask_save() and self.load(path):
            self.leave_backstage()

    def project_info(self) -> str:
        """Text für Datei → Info."""
        doc = self.project.document
        x, y, z = self.project.stock.size
        return texts.BS_PROJECT_INFO.format(
            name=self.path.name if self.path else texts.UNTITLED,
            folder=self.path.parent if self.path else texts.BS_PROJECT_UNSAVED,
            entities=len(doc.entities), layers=len(doc.layers),
            ops=len(self.project.operations), stock=f"{x:g} × {y:g} × {z:g} mm",
            machine=self.project_page.machine().name,
        )

    # --- NC ----------------------------------------------------------------
    def load_nc(self) -> None:
        """G-Code-Datei öffnen und in der Simulation prüfen."""
        self.show_simulation()
        self.simulation_page.open_file()

    def save_nc(self) -> None:
        self.gcode_page.generate()
        self.gcode_page.save_as()

    # --- Drucken -----------------------------------------------------------
    def _printer(self) -> QPrinter:
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageOrientation(QPageLayout.Orientation.Landscape)
        return printer

    def _print_to(self, printer: QPrinter) -> None:
        painter = QPainter(printer)
        page = printer.pageRect(QPrinter.Unit.DevicePixel)
        pm = self.canvas.grab()
        scaled = pm.scaled(int(page.width()), int(page.height()),
                           Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
        painter.drawPixmap(0, 0, scaled)
        painter.end()

    def print_drawing(self) -> None:
        """Zeichnung drucken (so wie sie gerade zu sehen ist)."""
        printer = self._printer()
        dialog = QPrintDialog(printer, self)
        if dialog.exec():
            self._print_to(printer)

    def print_preview(self) -> None:
        dialog = QPrintPreviewDialog(self._printer(), self)
        dialog.paintRequested.connect(self._print_to)
        dialog.exec()

    # --- Projekt einfügen --------------------------------------------------
    def insert_project(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, texts.TITLE_INSERT_PROJECT, self._last_dir(), texts.FILTER_PROJECT
        )
        if name:
            self.insert_project_file(Path(name))

    def insert_project_file(self, path: Path) -> int:
        """Zeichnung einer anderen Projektdatei einfügen (Ebenen nach Namen, ein Undo-Schritt)."""
        try:
            other = load_project(path)
        except (OSError, ProjectFileError) as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return 0
        doc = self.project.document
        names = {layer.id: layer.name for layer in other.document.layers}
        with doc.transaction(texts.TITLE_INSERT_PROJECT):
            by_name = {layer.name: layer.id for layer in doc.layers}
            sides = {k: (a, b) for k, a, b in other.document.state.tool_sides}
            depths = dict(other.document.state.depths)
            copies: list[str] = []
            for e in other.document.entities:
                lname = names.get(e.layer, e.layer)
                if lname not in by_name:
                    layer = Layer(new_id(), lname)
                    doc.add_layer(layer)
                    by_name[lname] = layer.id
                new = replace(with_layer(e, by_name[lname]), id=new_id())
                doc.add(new)
                copies.append(new.id)
                if e.id in depths:
                    doc.set_depth([new.id], depths[e.id])
                if e.id in sides:
                    doc.set_tool_side([new.id], *sides[e.id])
            new_ids = dict(zip((e.id for e in other.document.entities), copies, strict=True))
            for group, members in other.document.state.groups:
                name = doc.group([new_ids[m] for m in members])
                for item in other.document.state.texts:
                    if item.group == group:
                        doc.set_text(replace(item, group=name))
        count = len(other.document.entities)
        self.statusBar().showMessage(texts.MSG_INSERTED.format(count=count, name=path.name), 6000)
        return count

    # --- Ansicht -----------------------------------------------------------
    def choose_background(self) -> None:
        """Hintergrundfarbe der Zeichnung wählen (wird gespeichert)."""
        color = QColorDialog.getColor(self.canvas.bg_color, self, texts.NC_BACKGROUND)
        if color.isValid():
            self.set_background_color(color.name())

    def toggle_theme(self) -> None:
        """Zwischen hellem und dunklem Farbschema wechseln (wird gespeichert)."""
        name = theme.LIGHT if theme.current() == theme.DARK else theme.DARK
        self._settings.setValue(theme.KEY_THEME, name)
        theme.apply(name)
        self.theme_action.setText(texts.ACT_THEME[name])
        self.refresh_theme()

    def set_background_color(self, name: str) -> None:
        for canvas in (self.canvas, self.vectorize_page.canvas):
            canvas.set_bg_color(name)
        self._settings.setValue(_KEY_BG, name)

    def zoom_all(self) -> None:
        """Zoom Alles in der Zeichnung bzw. der 3D-Ansicht."""
        if self.draw_page.is_3d():
            self.draw_page.wire_view.reset_view()
        else:
            self.canvas.zoom_all()

    def zoom_window(self) -> None:
        """Zoom Fenster: Rechteck aufziehen."""
        self.tabs.setCurrentIndex(DRAW_TAB)
        if self.draw_page.is_3d():
            self.statusBar().showMessage(texts.MSG_ZOOM_WINDOW_2D, 6000)
            return
        self.canvas.arm_zoom_window()

    def zoom_previous(self) -> None:
        """Zoom Vorher: zurück zum letzten Ausschnitt."""
        if not self.canvas.zoom_previous():
            self.statusBar().showMessage(texts.MSG_NO_VIEW, 4000)

    def refresh_view(self) -> None:
        """Grafik-Refresh: alles neu zeichnen, veraltete Bahnen neu rechnen."""
        self._recompute()
        for w in (self.canvas, self.draw_page.wire_view, self.draw_page.ruler_x,
                  self.draw_page.ruler_y):
            w.update()

    def set_shading(self, on: bool) -> None:
        """Schattierte 3D-Ansicht; schaltet bei Bedarf auf 3D um."""
        self.draw_page.wire_view.shaded = on
        if on and not self.draw_page.is_3d():
            self.set_3d(True)
        self.draw_page.wire_view.update()

    def zoom(self, factor: float) -> None:
        wire = self.draw_page.wire_view
        if self.draw_page.is_3d():
            wire.zoom = max(0.05, min(50.0, wire.zoom * factor))
            wire.update()
            return
        self.canvas.remember_view()
        self.canvas.view.zoom_at(factor, self.canvas.width() / 2, self.canvas.height() / 2)
        self.canvas.update()

    def set_gradient(self, on: bool) -> None:
        for canvas in (self.canvas, self.vectorize_page.canvas):
            canvas.gradient = on
            canvas.update()
        self._settings.setValue(_KEY_GRADIENT, on)

    def set_3d(self, on: bool) -> None:
        """Ansicht → 3D: Zeichnung als Drahtmodell mit Tiefen (oder zurück zu 2D)."""
        self.tabs.setCurrentIndex(DRAW_TAB)
        if self.view3d_action.isChecked() != on:
            self.view3d_action.setChecked(on)
        st = self.project.stock
        self.draw_page.wire_view.set_stock(stock_rect(st), st.size[2])
        self.draw_page.wire_view.depth_fallback = self._operation_depth
        self.draw_page.set_3d(on)

    def _operation_depth(self, entity_id: str) -> float | None:
        """Tiefe aus der tiefsten Bearbeitung, die das Element benutzt."""
        best: float | None = None
        for op in self.project.operations:
            if entity_id in op.geometry and op.depth < 0:
                best = max(best or 0.0, -op.depth)
        return best

    def edit_depth(self) -> None:
        """Tiefe für die gewählten Geometrien eingeben."""
        ids = sorted(self.canvas.selected)
        if not ids:
            self.statusBar().showMessage(texts.ACT_DEPTH_NONE, 8000)
            self.draw_page.select_mode()
            return
        doc = self.project.document
        values = {doc.depth_of(i) or 0.0 for i in ids}
        dialog = DepthDialog(values.pop() if len(values) == 1 else 0.0, len(ids), self)
        if dialog.exec():
            self.apply_depth(dialog.value())

    def apply_depth(self, depth: float) -> None:
        """Tiefe für die Auswahl übernehmen (ein Schritt für „Rückgängig“)."""
        ids = sorted(self.canvas.selected)
        if ids:
            self.project.document.set_depth(ids, depth)
            self.properties_panel.show_selection(self.project.document, set(ids))
            self.draw_page.wire_view.update()

    def show_3d(self) -> None:
        """Schnelle 3D-Ansicht: Taschentiefen am Rohteil (Simulation ohne Werkzeugweg)."""
        self.show_simulation()
        if self.simulation_page.stale:
            self.simulate_project()
        self.simulation_page.show_3d()

    def _build_status_bar(self) -> None:
        bar = self.statusBar()
        self.cursor_label = QLabel(texts.STATUS_CURSOR.format(x="–", y="–"))
        self.cursor_label.setObjectName("cursor_label")
        self.cursor_label.setMinimumWidth(170)
        self.rel_label = QLabel(texts.STATUS_CURSOR_REL_NONE)
        self.rel_label.setObjectName("rel_label")
        self.rel_label.setMinimumWidth(200)
        self.unit_label = QLabel(texts.STATUS_UNIT)
        self.machine_warning = QLabel()
        self.machine_warning.setObjectName("machine_warning")
        self.machine_warning.setStyleSheet(
            "background: #fff3b0; color: #5c4400; padding: 1px 6px; border-radius: 3px;"
        )
        # lange Warnung darf das Fenster nicht breit halten (ließ sich nicht verkleinern)
        self.machine_warning.setMinimumWidth(80)
        self.machine_warning.setSizePolicy(QSizePolicy.Policy.Preferred,
                                           QSizePolicy.Policy.Preferred)
        bar.addPermanentWidget(self.updater.button)
        bar.addPermanentWidget(self.machine_warning)
        bar.setMinimumWidth(400)
        self.status_buttons: dict[str, QToolButton] = {}
        snaps = self.draw_page.snap_bar.actions_by_name
        for key, text in (("grid", texts.STATUS_SNAP), ("ortho", texts.STATUS_ORTHO),
                          ("auto", texts.STATUS_AUTO)):
            b = QToolButton()
            b.setObjectName(f"status_{key}")
            b.setCheckable(True)
            b.setChecked(snaps[key].isChecked())
            b.setText(text)
            b.setToolTip(snaps[key].toolTip() or snaps[key].text())
            b.setAutoRaise(True)
            b.toggled.connect(snaps[key].setChecked)
            snaps[key].toggled.connect(b.setChecked)
            bar.addPermanentWidget(b)
            self.status_buttons[key] = b
        zoom = QToolButton()
        zoom.setDefaultAction(self.zoom_action)
        zoom.setAutoRaise(True)
        bar.addPermanentWidget(zoom)
        bar.addPermanentWidget(self.cursor_label)
        bar.addPermanentWidget(self.rel_label)
        bar.addPermanentWidget(self.unit_label)
        bar.showMessage(texts.STATUS_READY)

    def _connect(self) -> None:
        self.canvas.cursor_moved.connect(self.show_cursor)
        self.canvas.selection_changed.connect(self._selection_changed)
        self.draw_page.message.connect(lambda text: self.statusBar().showMessage(text, 6000))
        self.vectorize_page.message.connect(lambda text: self.statusBar().showMessage(text, 6000))
        self.vectorize_page.background_changed.connect(self._background_changed)
        for canvas in (self.canvas, self.vectorize_page.canvas):
            canvas.image_moved.connect(self.vectorize_page.move_image)
        for page in (self.project_page, self.tools_page, self.gcode_page, self.simulation_page):
            page.message.connect(lambda text: self.statusBar().showMessage(text, 6000))
        self.project_page.stock_changed.connect(self._stock_changed)
        self.project_page.machine_changed.connect(self._machine_changed)
        self.project_page.model_built.connect(self._model_built)
        self.project_page.name_changed.connect(self._mark_modified)
        self.store.machines_changed.connect(self._show_machine_warning)
        self.ops_model.modified.connect(self._mark_modified)
        self.ops_model.changed.connect(self._show_toolpaths)
        self.ops_model.changed.connect(self._program_changed)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.tabs.currentChanged.connect(self._page_changed)
        self.side_tabs.currentChanged.connect(self._side_changed)
        self.backstage.open_requested.connect(self._open_recent)
        self.backstage.back_requested.connect(self.leave_backstage)
        self.machine_tree.open_requested.connect(self.show_machine)
        self.store.tools_changed.connect(self._show_setup)
        self.canvas.pie_requested.connect(self.open_pie_menu)
        self.canvas.context_requested.connect(self.open_context_menu)
        self.canvas.tool_radius = self._tool_radius
        self.draw_page.set_stock = self.stock_from
        self.layers_panel.select_requested.connect(self._select_layer)
        self.layers_panel.move_requested.connect(self._selection_to_layer)
        self.templates_panel.apply_requested.connect(self.apply_template)
        self.templates_panel.save_requested.connect(self.save_template)
        self.templates_panel.delete_requested.connect(self.delete_template)
        self.templates_panel.edit_requested.connect(self.edit_template)
        self.templates_panel.new_requested.connect(lambda: self.edit_template(None))
        self.templates_panel.copy_requested.connect(self.copy_template)
        self.gcode_page.simulate_requested.connect(self.simulate_gcode)
        self.simulation_page.project_requested.connect(self.simulate_project)
        self.store.tools_changed.connect(self.operations_panel.refresh)
        self.store.tools_changed.connect(self._program_changed)
        self.operations_panel.edit_requested.connect(self.edit_operation)
        self.operations_panel.current_changed.connect(self._operation_chosen)
        self._show_stock()
        self._show_machine_warning()
        if self.store.errors:
            self.statusBar().showMessage(
                texts.TOOL_FILE_ERRORS.format(errors=" ".join(self.store.errors)), 15000
            )
        self.layers_panel.current_changed.connect(self.draw_page.set_layer)
        self.layers_panel.stock_visible_changed.connect(self.set_stock_visible)
        self.project.document.changed.connect(self._doc_changed)

    def show_help(self) -> None:
        """Anleitung öffnen; ein schon offenes Fenster nach vorne holen."""
        if self.help_window is None:
            path = manual_path()
            if path is None:
                QMessageBox.warning(self, texts.TITLE_ERROR, texts.HELP_MISSING)
                return
            self.help_window = HelpWindow(path, self)
        self.help_window.show()
        self.help_window.raise_()
        self.help_window.activateWindow()

    def _show_about(self) -> None:
        QMessageBox.about(
            self, texts.ACTION_ABOUT.replace("&", ""), texts.ABOUT_TEXT.format(version=__version__)
        )

    # --- Anzeige -----------------------------------------------------------
    def show_cursor(self, world: Vec2) -> None:
        """Statuszeile: Cursor X/Y mit 3 Nachkommastellen, Abstand und Winkel zum letzten Punkt."""
        self.cursor_label.setText(texts.STATUS_CURSOR.format(x=_fmt(world.x), y=_fmt(world.y)))
        last = self.draw_page.last_point()
        if last is None:
            self.rel_label.setText(texts.STATUS_CURSOR_REL_NONE)
            return
        d = world - last
        angle = d.angle_deg() if d.length() > 0 else 0.0
        self.rel_label.setText(
            texts.STATUS_CURSOR_REL.format(dist=_fmt(d.length()), angle=_fmt(angle))
        )

    def _selection_changed(self) -> None:
        self.properties_panel.show_selection(self.project.document, self.canvas.selected)

    def _doc_changed(self) -> None:
        doc = self.project.document
        self.undo_action.setEnabled(doc.can_undo())
        # Name des Schritts im Tooltip, damit der große Knopf seine Breite behält
        self.undo_action.setToolTip(
            texts.ACTION_UNDO_NAMED.format(name=doc.undo_name()).replace("&", "")
            if doc.can_undo() else texts.ACTION_UNDO.replace("&", "")
        )
        self.redo_action.setEnabled(doc.can_redo())
        self._selection_changed()
        self.operations_panel.refresh()  # Kontur geändert → Bahn „veraltet“
        # Bahnen sollen von selbst nachziehen, ohne „Alle neu berechnen“
        self._recompute_timer.start()
        self._program_changed()
        self._update_title()

    def _recompute(self) -> None:
        self.ops_model.compute_stale()
        self._show_toolpaths()
        self.operations_panel.refresh()

    def is_modified(self) -> bool:
        """Wurde die Zeichnung (oder das Hintergrundbild) seit dem Speichern geändert?"""
        return self._extra_modified or self.project.document.state != self._saved_state

    def _tool_radius(self, tool_id: str) -> float:
        tool = self.store.tools.get(tool_id)
        return tool.radius if tool is not None else 0.0

    def _show_toolpaths(self) -> None:
        self.canvas.toolpaths = self.ops_model.visible_paths()
        self.canvas.update()

    def _program_changed(self) -> None:
        """Bearbeitungen, Rohteil oder Maschine geändert: G-Code und Simulation veraltet."""
        self.gcode_page.mark_stale()
        self.simulation_page.pause()
        self.simulation_page.mark_stale()
        if not self.simulation_page.stale:  # geöffnete Datei: wird nicht neu erzeugt
            self.simulation_page.refresh_machine_checks()

    def _tab_changed(self, index: int) -> None:
        if index == GCODE_TAB:
            self.gcode_page.refresh_if_stale()
        elif index == SIM_TAB and self.simulation_page.stale:
            self.simulate_project()

    def simulate_project(self) -> None:
        """G-Code aus den Bearbeitungen erzeugen und simulieren."""
        text = self.gcode_page.generate()
        self.simulation_page.load_gcode(text)

    def simulate_gcode(self, text: str) -> None:
        """Erzeugten G-Code im Reiter „6 Simulation“ prüfen."""
        self.simulation_page.load_gcode(text)
        self.tabs.setCurrentIndex(SIM_TAB)

    def _operation_chosen(self, op_id: str) -> None:
        """Bearbeitung in der Seitenleiste gewählt: Bahn und Konturen hervorheben."""
        self.canvas.active_op = op_id
        op = self.ops_model.find(op_id)
        if op is not None:
            self.canvas.set_selection(set(op.geometry)
                                      & {e.id for e in self.project.document.entities})
        self.canvas.update()

    def edit_operation(self, op_id: str) -> None:
        """Einstellfenster der Bearbeitung öffnen (Doppelklick oder „Ändern“)."""
        self.open_operation_dialog(op_id)

    def show_gcode(self) -> None:
        """G-Code erzeugen und zeigen."""
        self.tabs.setCurrentIndex(GCODE_TAB)
        self.gcode_page.generate()

    def _mark_modified(self) -> None:
        self._extra_modified = True
        self._update_title()

    def _show_setup(self) -> None:
        """Maschinenkonfiguration links unten aktualisieren."""
        self.machine_tree.show_setup(self.project_page.machine(), self.project.stock,
                                     len(self.store.tools), self.project.fixtures)

    def _show_stock(self) -> None:
        self._show_setup()
        rect = stock_rect(self.project.stock)
        self.canvas.stock_color = QColor(self.project.stock.color)
        if not self.canvas.stock_color.isValid():
            self.canvas.stock_color = QColor(DEFAULT_STOCK_COLOR)
        self.draw_page.wire_view.update()
        self.canvas.fixtures = list(self.project.fixtures)
        self._show_fixtures_in_sim()
        self.canvas.set_stock_rect(rect)
        self.vectorize_page.canvas.set_stock_rect(rect)

    def _stock_changed(self) -> None:
        """Rohteil geändert: Rahmen neu zeichnen, Material für die Schnittdaten vorwählen."""
        self._show_stock()
        self.tools_page.set_material(self.project.stock.material)
        self.operations_panel.refresh()
        self._program_changed()
        self._mark_modified()

    def _restore_machine(self) -> None:
        """Maschine des Projekts zeigen, wenn „Maschine sichtbar“ eingeschaltet war."""
        if str(self._settings.value(_KEY_MACHINE, False)).lower() in ("true", "1"):
            self.set_machine_visible(True, go_to=False)

    def _model_built(self, used: bool) -> None:
        """3D-Modell gebaut: gleich zeigen, ein schon sichtbares neu laden."""
        if used or self.machine_visible_action.isChecked():
            self.set_machine_visible(True)

    def _machine_changed(self) -> None:
        if self.machine_visible_action.isChecked():
            machine = self.project_page.machine()
            if self.machine_model is not None and (
                    not machine.model or machine.model == self.machine_model.folder.name):
                # nur Punkte/Werte geändert: Maschine bleibt, wo sie steht
                self._setup_jog(machine, self.machine_model.folder.name, keep_position=True)
            else:
                self.set_machine_visible(True)  # anderes Modell
        self._show_setup()
        self._show_machine_warning()
        self._program_changed()
        self.operations_panel.refresh()
        self.tools_page.update_result()
        self._mark_modified()

    def _show_machine_warning(self) -> None:
        """Gelbe Warnung in der Statuszeile, solange Maschinenwerte fehlen."""
        machine = self.project_page.machine()
        missing = machine.missing()
        self.machine_warning.setVisible(bool(missing))
        if missing:
            self.machine_warning.setText(
                texts.MACHINE_STATUS_MISSING.format(name=machine.name, fields=", ".join(missing))
            )
        tip = self.machine_warning.text() + "\n" if missing else ""
        self.machine_warning.setToolTip(tip + texts.MACHINE_EDIT)

    def _background_changed(self) -> None:
        """Bild oder Lage geändert: ins Projekt übernehmen und auch beim Zeichnen zeigen."""
        self.project.background_image = self.vectorize_page.bg
        self.canvas.background = self.vectorize_page.drawable_background()
        if self.canvas.background is None:
            self.canvas.image_selected = False
        self.canvas.update()
        self._extra_modified = True
        self._update_title()

    def _update_title(self) -> None:
        name = self.path.name if self.path else texts.UNTITLED
        star = "*" if self.is_modified() else ""
        self.setWindowTitle(f"{name}{star} – {texts.WINDOW_TITLE}")

    # --- Bearbeiten --------------------------------------------------------
    def undo(self) -> None:
        """Letzte Änderung zurücknehmen."""
        self.project.document.undo()

    def redo(self) -> None:
        """Zurückgenommene Änderung wiederholen."""
        self.project.document.redo()

    def delete_selected(self) -> None:
        """Entf: Bild (Rahmen angeklickt) bzw. Auswahl löschen, sonst Befehl Löschen."""
        for canvas in (self.canvas, self.vectorize_page.canvas):
            if canvas.image_selected and canvas.isVisible():
                canvas.image_selected = False
                self.vectorize_page.remove_image()
                return
        if not self.canvas.selected:
            self.draw_page.start_tool("delete")
            return
        count = self.canvas.delete_selected()
        if count:
            self.statusBar().showMessage(texts.MSG_DELETED.format(count=count), 4000)

    def edit_shortcuts(self) -> None:
        """Dialog Tastenbelegung; Änderungen gelten sofort und werden gespeichert."""
        dialog = ShortcutsDialog(load_keys(self._settings), self)
        if dialog.exec():
            self.set_shortcuts(dialog.keys())

    def set_shortcuts(self, keys: dict[str, str]) -> None:
        """Neue Tastenbelegung übernehmen und speichern."""
        save_keys(self._settings, keys)
        self.draw_page.snap_bar.apply_keys(keys)

    # --- Dateien -----------------------------------------------------------
    def _set_project(self, project: Project, path: Path | None) -> None:
        self.project.document.changed.disconnect(self._doc_changed)
        self.project = project
        self.path = path
        self._saved_state = project.document.state
        project.document.changed.connect(self._doc_changed)
        self.draw_page.select_mode()
        self.canvas.set_document(project.document)
        self.vectorize_page.set_document(project.document)
        bg = project.background_image
        if bg is not None and path is not None and not Path(bg.path).is_absolute():
            # relativer Bildpfad: bezogen auf den Ordner der Projektdatei
            bg = replace(bg, path=str(path.parent / bg.path))
            project.background_image = bg
        self.vectorize_page.set_background(bg)
        self.canvas.background = self.vectorize_page.drawable_background()
        self.project_page.set_project(project)
        self._restore_machine()
        self.tools_page.set_material(project.stock.material)
        self.ops_model.set_project(project)
        self._recompute_timer.start()  # Bahnen des geladenen Projekts gleich anzeigen
        self._show_stock()
        self._show_machine_warning()
        self._extra_modified = False
        self.gcode_page.reset()
        self.vectorize_page.canvas.zoom_all()
        self.layers_panel.set_document(project.document)
        self.canvas.zoom_all()
        self._doc_changed()
        if self.tabs.currentIndex() == GCODE_TAB:
            self.gcode_page.generate()

    def _ask_save(self) -> bool:
        """Bei Änderungen fragen. False = Vorgang abbrechen."""
        if not self.is_modified():
            return True
        answer = QMessageBox.question(
            self,
            texts.TITLE_UNSAVED,
            texts.ASK_SAVE_CHANGES,
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save()
        return answer == QMessageBox.StandardButton.Discard

    def _leave_for_update(self) -> None:
        """Beenden, damit das Setup die Dateien ersetzen kann; gespeichert ist schon."""
        self.ask_before_close = False
        self.close()
        QApplication.quit()

    def _last_dir(self) -> str:
        value = self._settings.value(_KEY_LAST_DIR)
        return str(value) if value else str(Path.home())

    def _remember_dir(self, path: Path) -> None:
        self._settings.setValue(_KEY_LAST_DIR, str(path.parent))

    def new_project(self) -> None:
        """Neues, leeres Projekt."""
        if self._ask_save():
            self._set_project(Project(machine=self.store.start_machine()), None)

    def open_project(self) -> None:
        """Projektdatei wählen und öffnen."""
        if not self._ask_save():
            return
        name, _ = QFileDialog.getOpenFileName(
            self, texts.TITLE_OPEN, self._last_dir(), texts.FILTER_PROJECT
        )
        if name:
            self.load(Path(name))

    def open_example(self) -> bool:
        """Mitgeliefertes Beispielprojekt öffnen (als neues, ungespeichertes Projekt)."""
        if not self._ask_save():
            return False
        if not self.load(EXAMPLE_PROJECT):
            return False
        self.path = None  # nicht in den Programmordner zurückspeichern
        self._extra_modified = True
        self._update_title()
        return True

    def load(self, path: Path) -> bool:
        """Projektdatei laden. Fehler werden angezeigt."""
        try:
            project = load_project(path)
        except (OSError, ProjectFileError) as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return False
        self._remember_dir(path)
        add_recent(self._settings, path)
        self._set_project(project, path)
        self.statusBar().showMessage(texts.MSG_LOADED.format(path=path), 5000)
        return True

    def save(self) -> bool:
        """Speichern; ohne Dateinamen wie „Speichern unter“."""
        if self.path is None:
            return self.save_as()
        return self.save_to(self.path)

    def save_as(self) -> bool:
        """Dateinamen wählen und speichern."""
        name, _ = QFileDialog.getSaveFileName(
            self, texts.TITLE_SAVE, self._last_dir(), texts.FILTER_PROJECT_SAVE
        )
        if not name:
            return False
        path = Path(name)
        if path.suffix.lower() not in PROJECT_SUFFIXES:
            path = path.with_suffix(FILE_SUFFIX)
        return self.save_to(path)

    def save_to(self, path: Path) -> bool:
        """Projekt in ``path`` speichern."""
        try:
            save_project(path, self.project)
        except OSError as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return False
        self.path = path
        self._saved_state = self.project.document.state
        self._extra_modified = False
        self._remember_dir(path)
        add_recent(self._settings, path)
        self._update_title()
        self.statusBar().showMessage(texts.MSG_SAVED.format(path=path), 5000)
        return True

    def import_dxf(self) -> None:
        """DXF-Datei wählen und in die Zeichnung übernehmen."""
        name, _ = QFileDialog.getOpenFileName(
            self, texts.TITLE_IMPORT_DXF, self._last_dir(), texts.FILTER_DXF
        )
        if name:
            self.import_dxf_file(Path(name))

    def import_dxf_file(self, path: Path) -> int:
        """DXF lesen; jede DXF-Ebene wird zu einer Ebene (gleichnamige werden benutzt)."""
        try:
            result = read_dxf(path)
        except DxfError as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return 0
        doc: Document = self.project.document
        with doc.transaction(texts.ACTION_IMPORT_DXF.replace("&", "").rstrip(" …")):
            by_name = {layer.name: layer.id for layer in doc.layers}
            for e in result.entities:
                if e.layer not in by_name:
                    layer = Layer(new_id(), e.layer)
                    doc.add_layer(layer)
                    by_name[e.layer] = layer.id
                doc.add(with_layer(e, by_name[e.layer]))
        self._remember_dir(path)
        self.canvas.zoom_all()
        text = texts.MSG_DXF_IMPORTED.format(count=len(result.entities))
        if result.warnings:
            text += " " + " ".join(result.warnings)
        self.statusBar().showMessage(text, 8000)
        return len(result.entities)

    def export_dxf(self) -> None:
        """Sichtbare Zeichnung als DXF speichern (DXF-Ebenen = Ebenennamen)."""
        name, _ = QFileDialog.getSaveFileName(
            self, texts.TITLE_EXPORT_DXF, self._last_dir(), texts.FILTER_DXF
        )
        if not name:
            return
        path = Path(name)
        if path.suffix.lower() != ".dxf":
            path = path.with_suffix(".dxf")
        doc = self.project.document
        names = {layer.id: layer.name for layer in doc.layers}
        entities = [with_layer(e, names[e.layer]) for e in doc.visible_entities()]
        try:
            export_dxf(path, entities)
        except OSError as exc:
            QMessageBox.critical(self, texts.TITLE_ERROR, str(exc))
            return
        self._remember_dir(path)
        self.statusBar().showMessage(texts.MSG_DXF_EXPORTED.format(count=len(entities)), 5000)

    # --- Einstellungen -----------------------------------------------------
    def _restore_settings(self) -> None:
        # Erst die Seitenleisten, dann die Fenstergröße – sonst verschiebt
        # restoreState die Breite wieder.
        state = self._settings.value(_KEY_STATE)
        if isinstance(state, QByteArray):
            self.restoreState(state)
        geometry = self._settings.value(_KEY_GEOMETRY)
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)

    def save_settings(self) -> None:
        """Fenstergröße, -position und Lage der Seitenleisten speichern."""
        self._settings.setValue(_KEY_GEOMETRY, self.saveGeometry())
        self._settings.setValue(_KEY_STATE, self.saveState())
        self._settings.sync()

    def showEvent(self, event: object) -> None:  # Qt-Methodenname
        super().showEvent(event)  # type: ignore[arg-type]
        if not getattr(self, "_shown_once", False):
            self._shown_once = True
            self.canvas.zoom_all()

    def changeEvent(self, event: QEvent) -> None:  # Qt-Methodenname
        if event.type() in (QEvent.Type.ThemeChange, QEvent.Type.ApplicationPaletteChange):
            self._theme_timer.start()
        super().changeEvent(event)

    def refresh_theme(self) -> None:
        """Alles neu nach dem eingestellten Farbschema zeichnen.

        Bedienelemente mit eigenem Stylesheet (Menüband, Projektmanager-Reiter,
        Eingabefeld …) behalten sonst die Farben vom Programmstart: nach
        dem Umschalten auf „hell“ blieben Teile dunkel. Stylesheets neu setzen
        zwingt Qt, die Farben neu zu holen; die Symbole malen sich passend neu.
        """
        app = QApplication.instance()
        if not isinstance(app, QApplication):
            return
        for w in app.allWidgets():
            sheet = w.styleSheet()
            if sheet:
                w.setStyleSheet("")
                w.setStyleSheet(sheet)
        self.operations_panel.refresh()  # Warnfarben der Einträge
        for w in app.allWidgets():
            w.update()

    def closeEvent(self, event: QCloseEvent) -> None:  # Qt-Methodenname
        if self.ask_before_close and not self._ask_save():
            event.ignore()
            return
        self.save_settings()
        super().closeEvent(event)
