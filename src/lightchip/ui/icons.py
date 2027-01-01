"""Symbole für die Werkzeugleisten.

Die Fang- und Zeichensymbole stammen aus LibreCAD (CC0, siehe
``data/icons/librecad/QUELLE.md``); was LibreCAD nicht hat (boolesche
Operationen, Fräsen, Simulation …), ist im gleichen Stil selbst gezeichnet
(``data/icons/lightchip``). Die SVG-Dateien werden mit QtSvg in Bilder
gerechnet, damit sie auch im gepackten Programm sicher erscheinen.

Farben: Zeichnen ist blau, Ändern orange, Flächen, Fräsen und Simulation grün,
alles Übrige hellgrau. Knöpfe sind in beiden Farbschemas dunkel (siehe
:mod:`lightchip.ui.theme`), deshalb passen dieselben Symbole überall.
"""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QRect, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QIconEngine, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from lightchip.cam.datafiles import default_data_dir
from lightchip.ui import theme

ICON_DIR = default_data_dir() / "icons"

ICONS: dict[str, str] = {
    # Fangfunktionen (Schlüssel wie in snap_bar.ORDER)
    "snap_auto": "librecad/snap_visual",
    "snap_ortho": "librecad/restr_ortho",
    "snap_grid": "librecad/snap_grid",
    "snap_end": "librecad/snap_endpoints",
    "snap_middle": "librecad/snap_middle",
    "snap_center": "librecad/snap_center",
    "snap_intersection": "librecad/snap_intersection",
    "snap_tangent": "librecad/line_tangent_pc",
    "snap_perpendicular": "librecad/line_perpendicular",
    "snap_parallel": "librecad/line_parallel",
    "snap_on_entity": "librecad/snap_entity",
    "snap_distance": "librecad/snap_distance",
    # Zeichnen (Schlüssel wie ToolSpec.key)
    "select": "librecad/select",
    "line_2p": "librecad/line_2p",
    "polyline": "librecad/polylines_polyline",
    "line_len_angle": "librecad/line_angle",
    "line_parallel": "librecad/line_parallel",
    "circle_cp": "librecad/circle_center_point",
    "circle_cr": "librecad/circle_center_radius",
    "circle_2p": "librecad/circle_2_points",
    "circle_3p": "librecad/circle_3_points",
    "circle_2pr": "librecad/circle_2_points_radius",
    "circle_conc": "librecad/circle_concentric",
    "arc_cpa": "librecad/arc_center_point_angle",
    "arc_3p": "librecad/arc_3_points",
    "arc_tan": "librecad/arc_continuation",
    "rect_2p": "librecad/rectangle_2_points",
    "rect_center": "lightchip/rect_center",
    "rect_radius": "lightchip/rect_radius",
    "slot": "lightchip/slot",
    "polygon": "librecad/line_polygon_cen_cor",
    # Ändern, Trimmen, Kontur
    "move": "librecad/move_copy",
    "copy": "librecad/copy",
    "rotate": "librecad/rotate",
    "mirror": "librecad/mirror",
    "mirror_copy": "lightchip/mirror_copy",
    "scale": "librecad/scale",
    "array": "lightchip/array",
    "join": "librecad/line_join",
    "reverse": "librecad/revert_direction",
    "trim": "librecad/trim",
    "trim_both": "librecad/trim2",
    "extend": "lightchip/extend",
    "split": "librecad/divide",
    "explode": "librecad/divide",
    "fillet": "librecad/fillet",
    "chamfer": "librecad/bevel",
    "offset": "librecad/offset",
    "union": "lightchip/union",
    "difference": "lightchip/difference",
    "intersection": "lightchip/intersection",
    "xor": "lightchip/xor",
    # 0.9.27
    "area_cut": "lightchip/area_cut",
    "area_delete": "lightchip/area_delete",
    "area_trim": "lightchip/area_trim",
    "stretch": "lightchip/stretch",
    "distort": "lightchip/distort",
    "grid_array": "lightchip/grid_array",
    "lengthen": "lightchip/lengthen",
    "split_interval": "lightchip/split_interval",
    "group": "lightchip/group",
    "ungroup": "lightchip/ungroup",
    "change_type": "lightchip/change_type",
    "bolt_circle": "lightchip/bolt_circle",
    "ellipse": "lightchip/ellipse",
    "text": "lightchip/text",
    "text_edit": "lightchip/text_edit",
    "zoom_window": "lightchip/zoom_window",
    "zoom_prev": "lightchip/zoom_prev",
    "refresh": "lightchip/refresh",
    "shading": "lightchip/shading",
    "display_options": "lightchip/display_options",
    "fonts": "lightchip/fonts",
    "drawing_template_open": "lightchip/drawing_template_open",
    "drawing_template_save": "lightchip/drawing_template_save",
    "grid_setup": "lightchip/grid_setup",
    "keep_originals": "lightchip/keep_originals",
    "corner_radius": "lightchip/corner_radius",
    # Datei und Ansicht
    "new": "librecad/new",
    "open": "librecad/open",
    "save": "librecad/save",
    "undo": "librecad/undo",
    "redo": "librecad/redo",
    "zoom_all": "librecad/zoom_auto",
    # Arbeitsschritte / NC
    "project": "lightchip/project",
    "vectorize": "lightchip/vectorize",
    "tools": "lightchip/tools",
    "pocket": "lightchip/pocket",
    "profile": "lightchip/profile",
    "compute_all": "lightchip/compute_all",
    "op_up": "lightchip/op_up",
    "fixtures": "lightchip/fixtures",
    "stock_visible": "lightchip/stock_visible",
    "stock_color": "lightchip/stock_color",
    "op_down": "lightchip/op_down",
    "op_auto_order": "lightchip/op_auto_order",
    "op_update": "lightchip/op_update",
    "simulation": "lightchip/simulation",
    "gcode": "lightchip/gcode",
    # Menüband, Seitenleiste, Ansicht
    "layers": "lightchip/layers",
    "templates": "lightchip/templates",
    "operations": "lightchip/operations",
    "background": "lightchip/background",
    "view3d": "lightchip/view3d",
    "drawing3d": "lightchip/drawing3d",
    "tool_side": "lightchip/tool_side",
    "image_load": "lightchip/image_load",
    # 0.9.3: Menüband, Datei-Seite, Simulation
    "delete": "lightchip/delete",
    "measure": "lightchip/measure",
    "zoom_in": "lightchip/zoom_in",
    "zoom_out": "lightchip/zoom_out",
    "gcode_load": "lightchip/gcode_load",
    "gcode_save": "lightchip/gcode_save",
    "insert_project": "lightchip/insert_project",
    "machine": "lightchip/machine",
    "keyboard": "lightchip/keyboard",
    "gradient": "lightchip/gradient",
    "theme": "lightchip/theme",
    "splash": "lightchip/splash",
    "sidebar": "lightchip/sidebar",
    "properties": "lightchip/properties",
    "edit_op": "lightchip/edit_op",
    "print": "lightchip/print",
    "print_preview": "lightchip/print_preview",
    "info": "lightchip/info",
    "help": "lightchip/help",
    "exit": "lightchip/exit",
    "recent": "lightchip/recent",
    "pin": "lightchip/pin",
    "rel_zero": "lightchip/rel_zero",
    "rel_lock": "lightchip/rel_lock",
    "settings": "lightchip/settings",
    "sim_play": "lightchip/sim_play",
    "sim_pause": "lightchip/sim_pause",
    "sim_step": "lightchip/sim_step",
    "sim_rewind": "lightchip/sim_rewind",
    "sim_end": "lightchip/sim_end",
}

# Kurze Beschriftung unter dem Symbol (der volle Name steht im Tooltip).
SHORT: dict[str, str] = {
    "delete": "Löschen",
    "measure": "Messen",
    "line_2p": "Linie",
    "polyline": "Konturzug",
    "line_len_angle": "Länge/Winkel",
    "line_parallel": "Parallele",
    "circle_cp": "Kreis",
    "circle_cr": "Kreis R",
    "circle_2p": "Kreis 2P",
    "circle_3p": "Kreis 3P",
    "circle_2pr": "Kreis 2P+R",
    "circle_conc": "Konzentr.",
    "arc_cpa": "Bogen",
    "arc_3p": "Bogen 3P",
    "arc_tan": "Bogen tang.",
    "rect_2p": "Rechteck",
    "rect_center": "Rechteck M",
    "rect_radius": "Rechteck R",
    "slot": "Langloch",
    "polygon": "Vieleck",
    "mirror_copy": "Spiegelkopie",
    "reverse": "Umkehren",
    "trim_both": "Beide trim.",
    "extend": "Strecken",
    "split": "Bruch",
    "split_interval": "Bruch mit\nIntervall",
    "array": "Mehrfach\nkopieren",
    "area_cut": "Bereich Schnitt",
    "area_delete": "Bereich Löschen",
    "area_trim": "Bereich Stutzen",
    "change_type": "Element-Typ\nändern",
    "ungroup": "Gruppieren\nrückgängig",
    "text_edit": "Text\nbearbeiten",
    "explode": "Aufbrechen",
    "intersection": "Schnitt",
}

_cache: dict[tuple[str, bool], QIcon] = {}
_engines: list[QIconEngine] = []
"""Python-Objekte der Engines am Leben halten (QIcon kennt nur den C++-Teil)."""


# Farben der Symbole nach Aufgabe: (Linie, Akzent). Die SVG-Dateien sind mit
# schwarzen Linien und einem grünen Akzent gezeichnet, beides wird ersetzt.
DRAW = ("#8ccbff", "#ffa726")
EDIT = ("#ffb04d", "#8ccbff")
BUILD = ("#6fe3ac", "#3fae7d")
NEUTRAL = ("#dedede", "#ffa726")

_DRAW_KEYS = (
    "line_", "polyline", "circle_", "arc_", "rect_", "slot", "polygon", "ellipse",
    "bolt_circle", "text", "snap_", "measure", "fonts", "grid_setup",
)
_EDIT_KEYS = (
    "move", "copy", "rotate", "mirror", "scale", "join", "reverse", "trim", "extend", "split",
    "explode", "fillet", "chamfer", "offset", "stretch", "distort", "lengthen", "change_type",
    "corner_radius", "edit_op",
)
_BUILD_KEYS = (
    "area_", "union", "difference", "intersection", "xor", "array", "grid_array", "group",
    "ungroup", "pocket", "profile", "compute_all", "op_", "operations", "templates", "tools",
    "tool_side", "simulation", "gcode", "machine", "fixtures", "stock_", "vectorize", "view3d",
    "drawing3d", "shading", "sim_",
)

# Dunkle Farben in den Zeichnungen, die auf dunklen Knöpfen verschwinden würden
_LIFT = {
    "#405c96": "#8ccbff", "#2f7df6": "#5fa8ff", "#1e88e5": "#5fa8ff", "#2a8a3a": "#6fe3ac",
    "#3cb043": "#6fe3ac", "#43a047": "#6fe3ac", "#5d7fb8": "#8ccbff", "#e05a4f": "#ff7d72",
    "#e53935": "#ff7d72", "#1f3d1f": "#2f5a44", "#280b0b": "#000", "#333\"": "#000\"",
    "#2a8\"": "#6fe3ac\"",
}


def family(key: str) -> tuple[str, str]:
    """Linien- und Akzentfarbe zum Symbol ``key``."""
    for keys, colors in ((_DRAW_KEYS, DRAW), (_EDIT_KEYS, EDIT), (_BUILD_KEYS, BUILD)):
        if key.startswith(keys):
            return colors
    return NEUTRAL


def recolor(svg: str, line: str, accent: str) -> str:
    """Schwarze Linien und den grünen Akzent einer SVG-Zeichnung umfärben."""
    for old, new in _LIFT.items():
        svg = svg.replace(old, new)
    # Flächen ohne Farbangabe sind in SVG schwarz: Vorgabe für die ganze Zeichnung setzen
    svg = re.sub(r"<svg (?![^>]*fill=)", f'<svg fill="{line}" ', svg, count=1)
    svg = re.sub(r"#000(?:000)?(?![0-9a-fA-F])", line, svg)
    svg = re.sub(r'fill="#fff(?:fff)?"', 'fill="#3c3c3c"', svg)  # Papier: dunkle Fläche
    return svg.replace("#00ff7f", accent)


class ThemedSvgEngine(QIconEngine):
    """Malt eine SVG-Datei in den Farben ihrer Aufgabe.

    ``on_list``: Das Symbol steht auf einer Liste statt auf einem dunklen Knopf
    und richtet sich nach der Schriftfarbe des eingestellten Schemas.
    """

    def __init__(self, path: str, colors: tuple[str, str], on_list: bool = False) -> None:
        super().__init__()
        self.path = path
        self.colors = colors
        self.on_list = on_list
        svg = Path(path).read_text(encoding="utf-8")
        self._renderers = {
            False: QSvgRenderer(recolor(svg, *colors).encode()),
            True: QSvgRenderer(recolor(svg, "#1c1c1c", "#a8d8c0")
                               .replace("#3c3c3c", "#f4f4f4").encode()),
        }
        self._pix: dict[tuple[int, int, bool, int], QPixmap] = {}

    def valid(self) -> bool:
        return self._renderers[False].isValid()

    def _render(self, w: int, h: int, mode: QIcon.Mode) -> QPixmap:
        on_light = self.on_list and theme.current() == theme.LIGHT
        key = (w, h, on_light, int(mode.value))
        cached = self._pix.get(key)
        if cached is not None:
            return cached
        img = QImage(max(w, 1), max(h, 1), QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        if min(w, h) < 4:  # ausgeblendetes Symbol (schmale Reiter): kein Punkt
            return QPixmap.fromImage(img)
        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._renderers[on_light].render(painter, QRectF(0, 0, w, h))
        painter.end()
        if mode == QIcon.Mode.Disabled:
            grey = img.convertToFormat(QImage.Format.Format_ARGB32)
            faded = QImage(grey.size(), QImage.Format.Format_ARGB32_Premultiplied)
            faded.fill(Qt.GlobalColor.transparent)
            p = QPainter(faded)
            p.setOpacity(0.35)
            p.drawImage(0, 0, grey)
            p.end()
            img = faded
        pm = QPixmap.fromImage(img)
        self._pix[key] = pm
        return pm

    def pixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QPixmap:
        return self._render(size.width(), size.height(), mode)

    def scaledPixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State,
                     scale: float) -> QPixmap:
        pm = self._render(round(size.width() * scale), round(size.height() * scale), mode)
        pm = QPixmap(pm)
        pm.setDevicePixelRatio(scale)
        return pm

    def paint(self, painter: QPainter, rect: QRect, mode: QIcon.Mode,
              state: QIcon.State) -> None:
        scale = painter.device().devicePixelRatioF() if painter.device() else 1.0
        pm = self._render(round(rect.width() * scale), round(rect.height() * scale), mode)
        painter.drawPixmap(rect, pm)

    def actualSize(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QSize:
        return size

    def isNull(self) -> bool:
        return not self._renderers[False].isValid()

    def clone(self) -> QIconEngine:
        engine = ThemedSvgEngine(self.path, self.colors, self.on_list)
        _engines.append(engine)
        return engine


def icon(key: str, on_list: bool = False) -> QIcon:
    """Symbol zum Schlüssel (leer, wenn unbekannt); ``on_list`` für Listen und Bäume."""
    cached = _cache.get((key, on_list))
    if cached is not None:
        return cached
    rel = ICONS.get(key)
    result = QIcon()
    if rel is not None:
        engine = ThemedSvgEngine(str(ICON_DIR / f"{rel}.svg"), family(key), on_list)
        if engine.valid():
            _engines.append(engine)
            result = QIcon(engine)
    _cache[(key, on_list)] = result
    return result


def short_label(key: str, title: str) -> str:
    """Kurze Beschriftung für die Leiste."""
    return SHORT.get(key, title)
