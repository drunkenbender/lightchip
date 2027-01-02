"""Alle Texte der Oberfläche an einer Stelle.

So bleiben die Texte einheitlich und lassen sich später übersetzen.
Neue Texte bitte hier eintragen, nicht direkt im Oberflächen-Code.
"""

from __future__ import annotations

APP_TITLE = "Lightchip"
WINDOW_TITLE = "Lightchip"
UNTITLED = "Unbenannt"

# Reiter = Arbeitsschritte, in dieser Reihenfolge (wie im UI-Entwurf)

# Seitenleisten
DOCK_OPERATIONS = "Bearbeitungen"
DOCK_LAYERS = "Ebenen"
DOCK_PROPERTIES = "Eigenschaften"

# Menüs
MENU_FILE = "&Datei"
MENU_HELP = "&Hilfe"
ACTION_QUIT = "&Beenden"
ACTION_ABOUT = "Ü&ber Lightchip"
ACTION_EXAMPLE = "&Beispielprojekt öffnen"
ABOUT_TEXT = (
    "<b>Lightchip</b> {version}<br>"
    "CAD/CAM: Zeichnen, Bild vektorisieren, Fräsbahnen, "
    "G-Code für die HAASE-Fräsen (cncGraF).<br><br>"
    "Sicherheit: Jeder G-Code wird vor dem ersten Lauf simuliert und an der "
    "Maschine zuerst in der Luft mit reduziertem Eilgang gefahren.<br><br>"
    "Copyright (C) 2026 drunkenbender. Freie Software unter der GNU General "
    "Public License, Version 3, ohne jede Gewährleistung. Lizenztext: Datei "
    "LICENSE im Programmordner. Quellcode: github.com/drunkenbender/lightchip"
)

# Statuszeile
STATUS_READY = "Bereit"
STATUS_CURSOR = "X {x}  Y {y}"
STATUS_UNIT = "Einheit mm"
STATUS_CURSOR_REL = "Abstand {dist}  Winkel {angle}°"
STATUS_CURSOR_REL_NONE = "Abstand –  Winkel –"

# Menüs (ab M2)
MENU_EDIT = "&Bearbeiten"
MENU_VIEW = "&Ansicht"
MENU_TOOLBARS = "&Werkzeugleisten"
ACTION_TOOLBARS_RESET = "Leisten &zurücksetzen"
BAR_FILE = "Datei"
BAR_NC = "NC: Arbeitsschritte"
NC_TOOLS = "Werkzeuge"
NC_TOOLS_TIP = "Werkzeugbibliothek und Schnittdaten (nochmal klicken: zurück zur Zeichnung)"
NC_POCKET = "Tasche"
NC_POCKET_TIP = "Neue Tasche aus den ausgewählten Konturen"
NC_PROFILE = "Konturfräsen"
NC_PROFILE_TIP = "Neue Konturbearbeitung aus den ausgewählten Konturen"
NC_COMPUTE = "Berechnen"
NC_COMPUTE_TIP = "Alle veralteten Fräsbahnen neu berechnen"
NC_SIM = "Simulation"
NC_SIM_TIP = "Simulation mit Materialabtrag"
NC_GCODE = "G-Code"
NC_GCODE_TIP = "G-Code erzeugen und speichern"
ACTION_NEW = "&Neu"
ACTION_OPEN = "Ö&ffnen …"
ACTION_SAVE = "&Speichern"
ACTION_SAVE_AS = "Speichern &unter …"
ACTION_IMPORT_DXF = "DXF &importieren …"
ACTION_EXPORT_DXF = "DXF &exportieren …"
ACTION_UNDO = "&Rückgängig"
ACTION_UNDO_NAMED = "&Rückgängig: {name}"
ACTION_REDO = "&Wiederholen"
ACTION_DELETE = "&Löschen"
ACTION_SELECT_ALL = "&Alles auswählen"
ACTION_ZOOM_ALL = "&Zoom Alles"
FILTER_PROJECT = "Lightchip-Projekt (*.lightchip *.omp)"
FILTER_PROJECT_SAVE = "Lightchip-Projekt (*.lightchip)"
FILTER_DXF = "DXF-Zeichnung (*.dxf)"
TITLE_OPEN = "Projekt öffnen"
TITLE_SAVE = "Projekt speichern"
TITLE_IMPORT_DXF = "DXF importieren"
TITLE_EXPORT_DXF = "DXF exportieren"
TITLE_ERROR = "Fehler"
TITLE_UNSAVED = "Nicht gespeichert"
ASK_SAVE_CHANGES = "Die Zeichnung wurde geändert. Änderungen speichern?"
MSG_SAVED = "Gespeichert: {path}"
MSG_LOADED = "Geöffnet: {path}"
MSG_DXF_IMPORTED = "{count} Element(e) aus DXF übernommen."
MSG_DXF_EXPORTED = "{count} Element(e) als DXF gespeichert."
MSG_DELETED = "{count} Element(e) gelöscht."
MSG_SELECTED = "{count} Element(e) ausgewählt."
MSG_LAYER_LOCKED = "Die aktuelle Ebene ist gesperrt oder ausgeblendet. Bitte eine andere wählen."
MSG_CREATED = "{what} erstellt."

# Zeichenfläche und Eingabezeile
INPUT_X = "X"
INPUT_Y = "Y"
INPUT_LINE_TIP = (
    "Punkt eingeben und Enter: 30,40 absolut · @10,0 relativ · @50<90 Länge<Winkel · "
    "Rechnen erlaubt (420/3). Leere Eingabe + Enter beendet den Konturzug."
)
INPUT_OK = "OK"
TOOL_SELECT = "Auswählen"

# Zeichenbefehle: Gruppen (Knöpfe) und Varianten (Aufklappmenü)
GROUP_LINE = "Linie"
GROUP_CIRCLE = "Kreis"
GROUP_ARC = "Bogen"
GROUP_RECT = "Rechteck"
GROUP_SHAPES = "Formen"

TOOL_LINE_2P = "Linie: 2 Punkte"
TOOL_POLYLINE = "Konturzug"
TOOL_LINE_LEN_ANGLE = "Linie: Länge und Winkel"
TOOL_LINE_PARALLEL = "Linie: parallel im Abstand"
TOOL_CIRCLE_CP = "Kreis: Zentrum + Punkt"
TOOL_CIRCLE_CR = "Kreis: Zentrum + Radius"
TOOL_CIRCLE_2P = "Kreis: 2 Punkte (Durchmesser)"
TOOL_CIRCLE_3P = "Kreis: 3 Punkte"
TOOL_CIRCLE_2PR = "Kreis: 2 Punkte + Radius"
TOOL_CIRCLE_CONC = "Kreis: konzentrisch"
TOOL_ARC_CPA = "Bogen: Zentrum + Punkt + Winkel"
TOOL_ARC_3P = "Bogen: 3 Punkte"
TOOL_ARC_TAN = "Bogen: tangential anschließend"
TOOL_RECT_2P = "Rechteck: 2 Ecken"
TOOL_RECT_CENTER = "Rechteck: Mitte + Maße"
TOOL_RECT_RADIUS = "Rechteck: mit Eckenradius"
TOOL_SLOT = "Langloch"
TOOL_POLYGON = "Vieleck"

P_FIRST_POINT = "Ersten Punkt angeben"
P_NEXT_POINT = "Nächsten Punkt angeben (Esc beendet, Rechtsklick nimmt zurück)"
P_POLY_NEXT = "Nächster Punkt · Enter ohne Eingabe beendet · Klick auf Anfang schließt"
P_START_POINT = "Startpunkt angeben"
P_LENGTH = "Länge eingeben"
P_ANGLE = "Winkel in Grad eingeben (0° = +X, gegen den Uhrzeigersinn)"
P_PICK_LINE = "Linie anklicken"
P_DISTANCE = "Abstand eingeben"
P_SIDE = "Seite anklicken"
P_CENTER = "Zentrum angeben"
P_POINT_ON_CIRCLE = "Punkt auf dem Kreis angeben"
P_RADIUS = "Radius eingeben oder Punkt klicken"
P_POINT_1 = "Ersten Punkt angeben"
P_POINT_2 = "Zweiten Punkt angeben"
P_POINT_3 = "Dritten Punkt angeben"
P_PICK_CIRCLE = "Kreis oder Bogen anklicken"
P_ARC_START = "Startpunkt des Bogens angeben"
P_ARC_MID = "Punkt auf dem Bogen angeben"
P_ARC_END = "Endpunkt des Bogens angeben"
P_ARC_SWEEP = "Öffnungswinkel eingeben (+ GUZ, − UZ) oder Endrichtung klicken"
P_PICK_END = "Element nahe dem Ende anklicken, an das angeschlossen wird"
P_CORNER_1 = "Erste Ecke angeben"
P_CORNER_2 = "Gegenüberliegende Ecke angeben"
P_WIDTH = "Breite (X) eingeben"
P_HEIGHT = "Höhe (Y) eingeben"
P_CORNER_RADIUS = "Eckenradius eingeben"
P_SLOT_C1 = "Anfang: Mitte der ersten Rundung anklicken (oder X,Y eintippen)"
P_SLOT_C2 = "Mitte der zweiten Rundung anklicken oder Länge eintippen, z. B. @100<0"
P_SLOT_WIDTH = "Breite eintippen (z. B. 25) – oder auf den gewünschten Rand klicken"
P_SIDES = "Anzahl der Ecken eingeben"
P_POLY_CORNER = "Eckpunkt angeben"

ERR_NEED_POINT = "Hier wird ein Punkt erwartet."
ERR_NEED_NUMBER = "Hier wird eine Zahl erwartet."
ERR_NEED_PICK = "Bitte ein Element in der Zeichnung anklicken."
ERR_NOTHING_PICKED = "Dort liegt kein passendes Element."
ERR_WHOLE_NUMBER = "Bitte eine ganze Zahl eingeben."

# Ebenen-Panel
LAYER_COL_NAME = "Name"
LAYER_COL_VISIBLE = "Sichtbar"
LAYER_COL_LOCKED = "Gesperrt"
LAYER_COL_CONSTRUCTION = "Hilfslinien"
LAYER_NEW = "Neu"
LAYER_DELETE = "Löschen"
LAYER_NEW_NAME = "Ebene {n}"
LAYER_CURRENT_TIP = "Neue Elemente landen auf der markierten Ebene."
LAYER_COL_TIPS = (
    "Doppelklick zum Umbenennen",
    "Ebene anzeigen oder ausblenden",
    "Gesperrte Elemente lassen sich nicht wählen oder ändern",
)
LAYER_STOCK = "Rohteil"
LAYER_STOCK_TIP = "Rohteil in Zeichnung und 3D-Ansicht zeigen oder ausblenden"

# Eigenschaften-Panel
ACT_SNAP_BAR = "Fangleiste"
ACT_SNAP_BAR_TIP = "Leiste mit den Objektfängen unten ein- oder ausblenden"
PAGE_DONE = "Fertig – zurück zur Zeichnung"
PAGE_DONE_TIP = "Geänderte Werte werden vorher gespeichert."
PROP_NONE = "Nichts ausgewählt."
PROP_MANY = "{count} Elemente ausgewählt."
PROP_TYPE = {"Line": "Linie", "Arc": "Bogen", "Circle": "Kreis", "Polyline": "Polylinie"}
PROP_CLOSED_CONTOUR = "Geschlossene Kontur (ein Objekt)"
PROP_LAYER = "Ebene"
PROP_START = "Anfang"
PROP_END = "Ende"
PROP_CENTER = "Zentrum"
PROP_RADIUS = "Radius"
PROP_LENGTH = "Länge"
PROP_ANGLES = "Winkel"
PROP_DIRECTION = "Richtung"
PROP_CCW = "GUZ"
PROP_CW = "UZ"
PROP_POINTS = "Punkte"
PROP_CLOSED = "geschlossen"
PROP_OPEN = "offen"
PROP_SIZE = "Größe"
PROP_START_X = "Anfang X"
PROP_START_Y = "Anfang Y"
PROP_END_X = "Ende X"
PROP_END_Y = "Ende Y"
PROP_ANGLE = "Winkel °"
PROP_CENTER_X = "Mitte X"
PROP_CENTER_Y = "Mitte Y"
PROP_DIAMETER = "Durchmesser"
PROP_START_ANGLE = "Startwinkel °"
PROP_END_ANGLE = "Endwinkel °"
PROP_POS_X = "Lage X (links)"
PROP_POS_Y = "Lage Y (unten)"
PROP_HINT = "Werte eintippen und Enter drücken – Rückgängig geht mit Strg+Z."
MSG_GRIP_IMPOSSIBLE = "Diese Form ist so nicht möglich."

# Fangen (M3)
SNAP_BAR = "Fangen"
SNAP_NAMES = {
    "auto": "Auto",
    "ortho": "Ortho",
    "grid": "Raster",
    "end": "Endpunkt",
    "middle": "Mitte",
    "center": "Zentrum",
    "intersection": "Schnittpunkt",
    "tangent": "Tangente",
    "perpendicular": "Lot",
    "on_entity": "Auf Element",
    "distance": "Abstand",
}
SNAP_TIPS = {
    "auto": "End-, Mittel-, Zentrums-, Quadranten- und Schnittpunkte zugleich",
    "ortho": "Nur waagerecht oder senkrecht zum letzten Punkt",
    "grid": "Auf das sichtbare Raster",
    "end": "Start- oder Endpunkt einer Linie, eines Bogens oder Teilstücks",
    "middle": ("Mittelpunkt einer Linie oder eines Bogens; "
               "mit „Mitte teilen in“ auch Drittel-, Viertelpunkte …"),
    "center": "Zentrum eines Kreises oder beliebigen Bogens (Zeiger auf die Rundung)",
    "intersection": ("Schnittpunkt zweier Elemente nacheinander anklicken.\n"
                     "Sie dürfen sich auch erst in der Verlängerung treffen."),
    "tangent": ("Tangential fangen: Berührpunkt an einem Kreis oder Bogen.\n"
                "Geht auch als erster Punkt einer Linie: Der Berührpunkt steht fest,\n"
                "sobald der zweite Punkt gesetzt ist."),
    "perpendicular": ("Senkrecht auf ein Element treffen.\n"
                      "Geht auch als erster Punkt einer Linie."),
    "on_entity": "Beliebiger Punkt auf einem Element",
    "distance": "Punkt im eingestellten Abstand vom Ende eines Elements",
}
SNAP_DIVISIONS = "Mitte teilen in"
SNAP_DIVISIONS_TIP = (
    "Gehört zum Fang „Mitte“ (F7): 2 = Mittelpunkt, 3 = Drittelpunkte, 4 = Viertelpunkte …")
SNAP_DISTANCE = "Abstand auf Element"
SNAP_DISTANCE_TIP = (
    "Gehört zum Fang „Abstand“: fängt den Punkt, der so weit vom nächsten Endpunkt\n"
    "des Elements entfernt liegt (z. B. Bohrung 10 mm von der Ecke).")
REL_ZERO_SET = "Rel. Nullpunkt\nsetzen"
REL_ZERO_SET_TIP = (
    "Hilfs-Nullpunkt zum Zeichnen: Nächster Klick legt ihn fest.\n"
    "Eingaben mit @ (z. B. @10,0) zählen dann ab diesem Punkt.\n"
    "Hat nichts mit dem Nullpunkt der Maschine oder des Werkstücks zu tun.")
REL_ZERO_LOCK = "Rel. Nullpunkt\nfesthalten"
REL_ZERO_LOCK_TIP = (
    "Gesperrt: @-Eingaben beziehen sich immer auf den relativen Nullpunkt. "
    "Offen: auf den letzten Punkt."
)
MSG_REL_ZERO = "Relativer Nullpunkt: {x} | {y}"
INPUT_CAPTION = "<b>Eingabe:</b>"
INPUT_EXAMPLE_POINT = "  (klicken oder z. B. 30,40)"
INPUT_EXAMPLE_NUMBER = "  (Zahl, dann Enter)"
INPUT_PLACEHOLDER_NUMBER = "Zahl hier eintippen (z. B. 5) – dann Enter"
P_REL_ZERO = "Punkt für den relativen Nullpunkt anklicken"

# Tastenbelegung
MENU_EXTRAS = "E&xtras"
ACTION_SHORTCUTS = "&Tastenbelegung …"
SHORTCUTS_TITLE = "Tastenbelegung"
SHORTCUTS_COL_ACTION = "Funktion"
SHORTCUTS_COL_KEY = "Taste"
SHORTCUTS_DEFAULTS = "Standard"
SHORTCUTS_HINT = "Feld anklicken und neue Taste drücken. Wird beim Beenden gespeichert."
SHORTCUTS_DUPLICATE = "Die Taste {key} ist mehrfach belegt: {names}."

# Bearbeiten (M4)
MSG_DONE = "{what}: erledigt."
MSG_NEED_SELECTION = "Bitte zuerst die Elemente auswählen, dann „{what}“ wählen."
P_GATHER = "Elemente anklicken ({count} gewählt) – fertig: rechte Maustaste"
GROUP_MODIFY = "Ändern"
GROUP_TRIM = "Trimmen"
GROUP_CONTOUR = "Kontur"
GROUP_EXTRA = "Zusatz"
CORNER_RADIUS = "Radius"
CORNER_D1 = "Erster Abstand"
CORNER_D2 = "Zweiter Abstand"
CORNER_GROUP = "Ecken"
CORNER_SINGLE = "Einzeln (Ecken nacheinander anklicken)"
CORNER_ALL = "Alle (ganze Konturen wählen, wo das Testwerkzeug passt)"
CORNER_RELIEF = "Ecken ausstellen"
CORNER_RELIEF_TIP = ("Statt einer Rundung bekommt die Ecke eine Freimachung mit dem Radius, "
                     "damit z. B. eine Kiste mit scharfen Ecken in die Tasche passt.")
P_CORNER_PICK = "Ecke anklicken (Konturzug) bzw. erstes Element; rechte Maustaste beendet"
P_CORNER_SECOND = "Zweites Element anklicken"
MSG_CORNERS_DONE = "{what}: {count} Ecke(n) bearbeitet."
MSG_CORNERS_NONE = "{what}: an keiner Ecke passt das Testwerkzeug."
OP_PICK_AFTER = ("{kind}: Konturen anklicken oder mit Rahmen wählen, "
                 "rechte Maustaste legt die Bearbeitung an.")
SIM_SPINDLE_MACHINE = "Spindel X {x:.1f}  Y {y:.1f}  Z {z:.1f} (Maschine)"
SIM_SPINDLE_WORK = "Werkzeug X {x:.1f}  Y {y:.1f}  Z {z:.1f}"
SIM_TOOL_ASK_TITLE = "Werkzeugwechsel"
SIM_TOOL_ASK = "Werkzeug T{number} eingelegt?\n{name}"
SIM_TOOL_MEASURE = "Werkzeug messen"
SIM_TOOL_START = "Fräsvorgang starten"
SIM_TOOL_STOPPED = "Simulation am Werkzeugwechsel angehalten."
TOOL_EXPLODE = "Konturzug aufbrechen"
MSG_EXPLODED = "{count} Kontur(en) in {parts} Einzelelemente aufgebrochen."
TOOL_DELETE = "Löschen"
TOOL_MEASURE = "Messen"
P_MEASURE_1 = "Ersten Punkt zum Messen angeben"
P_MEASURE_2 = "Zweiten Punkt angeben (rechte Maustaste oder Esc beendet)"
MSG_MEASURE = "Abstand {d} mm   ΔX {dx} mm   ΔY {dy} mm   Winkel {a}°"
RGROUP_MEASURE = "Messen"
P_ISECT_1 = "Schnittpunkt: erstes Element anklicken"
P_ISECT_2 = "Schnittpunkt: zweites Element anklicken"
MSG_ISECT_NONE = "Die beiden Elemente schneiden sich nicht."
MSG_ISECT_NO_POINT = "Schnittpunktfang geht nur, während ein Befehl einen Punkt verlangt."
BAR_KEYS = {"Linie": "line", "Kreis": "circle", "Bogen": "arc", "Rechteck": "rect",
            "Formen": "shapes", "Ändern": "modify", "Trimmen": "trim", "Kontur": "contour"}
"""Stabile Namen der Leisten (für das Speichern der Lage)."""
BAR_TITLES = {"Linie": "Zeichnen: Linien", "Kreis": "Zeichnen: Kreise",
              "Bogen": "Zeichnen: Bögen", "Rechteck": "Zeichnen: Rechtecke",
              "Formen": "Zeichnen: Formen", "Ändern": "Ändern", "Trimmen": "Trimmen",
              "Kontur": "Kontur (Offset, boolesche Operationen)"}
KEEP_ORIGINALS_SHORT = "Originale"
TOOL_MOVE = "Verschieben"
TOOL_COPY = "Kopieren"
TOOL_ROTATE = "Drehen"
TOOL_MIRROR = "Spiegeln"
TOOL_MIRROR_COPY = "Spiegeln (Kopie)"
TOOL_SCALE = "Skalieren"
TOOL_ARRAY = "Mehrfach kopieren"
TOOL_JOIN = "Verbinden"
TOOL_REVERSE = "Richtung umkehren"
TOOL_TRIM = "Trimmen"
TOOL_TRIM_BOTH = "Beide trimmen"
TOOL_EXTEND = "Strecken"
TOOL_SPLIT = "Bruch"
TOOL_FILLET = "Abrunden"
TOOL_CHAMFER = "Fase"
TOOL_OFFSET = "Offset"
TOOL_UNION = "Vereinigen"
TOOL_DIFFERENCE = "Abziehen"
TOOL_INTERSECTION = "Schnittmenge"
TOOL_XOR = "XOR"
KEEP_ORIGINALS = "Originale behalten"
KEEP_ORIGINALS_TIP = "Boolesche Operationen: Ausgangskonturen stehen lassen"
CORNER_RADIUS = "Ecken r"
CORNER_RADIUS_TIP = "Boolesche Operationen: Ecken des Ergebnisses abrunden (0 = aus)"
P_BASE_POINT = "Basispunkt angeben"
P_TARGET_POINT = "Zielpunkt angeben"
P_ROTATE_CENTER = "Drehpunkt angeben"
P_ROTATE_ANGLE = "Drehwinkel eingeben (+ im Uhrzeigersinn) oder Richtung klicken"
P_MIRROR_1 = "Ersten Punkt der Spiegelachse angeben"
P_MIRROR_2 = "Zweiten Punkt der Spiegelachse angeben"
P_SCALE_FACTOR = "Faktor eingeben (z. B. 2 oder 0,5)"
P_ARRAY_COUNT = "Anzahl Stück insgesamt eingeben"
P_ARRAY_NEXT = "Lage des zweiten Stücks angeben (Abstand zum Basispunkt)"
P_PICK_CUTTER = "Schneidkante anklicken"
P_PICK_CUTTERS = "Schneidkanten anklicken, rechte Maustaste = fertig"
P_PICK_BOUNDARIES = "Grenzen anklicken, rechte Maustaste = fertig"
MSG_REVERSED = ("Zeichenrichtung von {count} Element(en) umgedreht – Anfang und Ende sind "
                "getauscht, die Pfeile zeigen die neue Richtung.")
TIP_REVERSE = ("Richtung umkehren: tauscht Anfang und Ende der gewählten Elemente.\n"
               "Wichtig für offene Linien: Danach fräst der Fräser in der anderen\n"
               "Richtung bzw. links und rechts sind vertauscht.")
MACHINE_SENSOR = "Werkzeuglängensensor:"
MACHINE_SPINDLE = "Spindel:"
MACHINE_SPINDLE_HINT = "z. B. HF-Spindel 2,2 kW, ER20"
MACHINE_SPINDLE_POWER = "Spindelleistung:"
FIX_TITLE = "Spannmittel"
FIX_COLUMNS = ("Art", "Name", "X", "Y", "Z unten", "Länge", "Breite", "Höhe")
FIX_KIND_NAMES = {"vacuum": "Vakuumtisch", "vise": "Maschinenschraubstock",
                  "clamp": "Spanneisen"}
FIX_ADD = "+ {name}"
FIX_REMOVE = "Entfernen"
FIX_HINT = ("X/Y = linke untere Ecke in der Zeichnung, Z unten = Unterkante "
            "(Z 0 ist die Oberseite des Rohteils). Spannmittel erscheinen in Zeichnung, "
            "3D-Ansicht und Simulation.")
ERR_EXTEND_KIND = "Verlängern geht nur mit Linien und Bögen."
P_PICK_TRIM = "Zu entfernendes Stück anklicken"
P_PICK_FIRST = "Erstes Element anklicken (Seite, die bleibt)"
P_PICK_SECOND = "Zweites Element anklicken (Seite, die bleibt)"
P_PICK_BOUNDARY = "Grenze anklicken"
P_PICK_EXTEND = "Element nahe dem Ende anklicken, das kürzer oder länger werden soll"
P_PICK_SPLIT = "Element an der Stelle anklicken, an der es geteilt wird"
P_FILLET_RADIUS = "Radius eingeben"
P_CHAMFER_1 = "Fasenlänge am ersten Element eingeben"
P_CHAMFER_2 = "Fasenlänge am zweiten Element eingeben"
P_OFFSET_DIST = "Abstand eingeben"
P_PICK_CONTOUR = "Geschlossene Kontur anklicken"
P_OFFSET_SIDE = "Seite anklicken (innen oder außen)"
P_PICK_A = "Erste Kontur anklicken"
P_PICK_B = "Zweite Kontur anklicken"
P_PICK_B_DIFF = "Kontur anklicken, die abgezogen wird"

# Bild vektorisieren (M5)
VEC_IMAGE_GROUP = "Bild"
VEC_LOAD = "Bild laden …"
VEC_LOAD_TITLE = "Bild laden"
VEC_FILTER = "Bilder (*.png *.jpg *.jpeg *.bmp *.tif *.tiff);;Alle Dateien (*)"
VEC_NO_IMAGE = "Noch kein Bild geladen."
VEC_IMAGE_INFO = "{name}: {w} × {h} Pixel = {wmm} × {hmm} mm"
VEC_SCALE = "Maßstab"
VEC_SCALE_SUFFIX = " mm/Pixel"
VEC_SCALE_2P = "Maßstab über 2 Punkte …"
VEC_SCALE_2P_TIP = (
    "Zwei Punkte im Bild anklicken, deren echten Abstand du kennst (z. B. ein Lineal)"
)
VEC_ROTATION = "Drehung"
VEC_POS_X = "Lage X"
VEC_POS_Y = "Lage Y"
VEC_VISIBLE = "Bild anzeigen"
VEC_PARAMS_GROUP = "Vektorisieren"
VEC_THRESHOLD = "Schwellwert"
VEC_INVERT = "Invertieren (helles Teil auf dunklem Grund)"
VEC_MIN_AREA = "Mindestfläche"
VEC_SMOOTH = "Glättung"
VEC_REMOVE = "Bild entfernen"
VEC_REMOVE_TIP = ("Bild aus der Zeichnung nehmen; die Konturen bleiben. "
                  "Geht auch: Rahmen anklicken und Entf.")
VEC_REMOVED = "Bild entfernt."
VEC_SIMPLIFY = "Genauigkeit"

VEC_RESULT = "{count} Kontur(en) gefunden."
VEC_APPLY = "Konturen übernehmen"
VEC_APPLY_TIP = "Die grünen Konturen kommen auf eine neue Ebene in die Zeichnung"
VEC_LAYER_NAME = "Vektorisiert {n}"
VEC_APPLIED = "{count} Kontur(en) auf Ebene „{layer}“ übernommen."
VEC_TOOL_SCALE = "Maßstab über 2 Punkte"
P_SCALE_1 = "Ersten Punkt im Bild anklicken"
P_SCALE_2 = "Zweiten Punkt im Bild anklicken"
P_SCALE_DIST = "Echten Abstand der beiden Punkte in mm eingeben"
VEC_SCALE_SET = "Maßstab: {scale} mm/Pixel"
VEC_IMAGE_MISSING = "Das Hintergrundbild wurde nicht gefunden: {path}"

# --- M6: Werkzeuge, Rohteil, Maschine ---------------------------------------------
TOOL_TYPE_NAMES = {
    "flat": "Schaftfräser (flach)",
    "ball": "Kugelfräser",
    "bull": "Torusfräser (Eckenradius)",
    "drill": "Bohrer",
    "vbit": "V-Fräser (Gravur)",
}
SPINDLE_NAMES = {"cw": "rechts (M03)", "ccw": "links (M04)"}
COOLANT_NAMES = {"none": "aus", "flood": "Kühlmittel", "mist": "Sprühnebel", "air": "Luft"}
FEED_MODE_NAMES = {"calculated": "berechnen aus vc und fz", "fixed": "feste Werte"}
ORIGIN_NAMES = {
    "top_left": "links oben",
    "bottom_left": "links unten",
    "top_right": "rechts oben",
    "bottom_right": "rechts unten",
    "center": "Mitte",
}

TOOLS_LIST = "Werkzeugbibliothek"
TOOLS_COLUMNS = ("Nr.", "Name", "Typ", "Ø mm")
TOOL_NEW = "Neu"
TOOL_COPY = "Kopieren"
TOOL_DELETE = "Löschen"
TOOL_SAVE = "Übernehmen"
TOOL_SAVE_TIP = "Änderungen in der Werkzeugbibliothek speichern"
TOOL_REVERT = "Verwerfen"
TOOL_MATERIALS = "Materialtabelle …"
TOOL_GROUP_GENERAL = "Werkzeug"
TOOL_GROUP_GEOMETRY = "Maße"
TOOL_GROUP_CUTTING = "Schnittdaten"
TOOL_GROUP_RESULT = "Ergebnis"
TOOL_NUMBER = "Nummer (T)"
TOOLLIB_OFFSET = "Korrektur (D)"
TOOL_NAME = "Name"
TOOL_TYPE = "Typ"
TOOL_DIAMETER = "Durchmesser"
TOOL_LENGTH = "Länge"
TOOL_FLUTE_LENGTH = "Schneidenlänge"
TOOL_FLUTES = "Schneiden"
TOOL_CORNER_RADIUS = "Eckenradius"
TOOL_TIP_ANGLE = "Spitzenwinkel"
TOOL_MAX_STEPDOWN = "max. Zustellung"
TOOL_MAX_DEPTH = "max. Tiefe"
TOOL_SPINDLE = "Drehrichtung"
TOOL_COOLANT = "Kühlung"
TOOL_FEED_MODE = "Schnittwerte"
TOOL_FZ = "Zahnvorschub fz"
TOOL_VC = "Schnittgeschw. vc"
TOOL_VC_EMPTY = "aus Material"
TOOL_RPM = "Drehzahl"
TOOL_FEED_XY = "Vorschub"
TOOL_FEED_Z = "Eintauchvorschub"
TOOL_FEED_Z_EMPTY = "aus Material"
TOOL_MATERIAL = "für Material"
TOOL_RESULT = "Drehzahl S{rpm} · Vorschub F{feed} · Eintauchen F{plunge} mm/min"
TOOL_RESULT_LIMITED = (
    "Achtung: Die Drehzahl wurde auf die Höchstdrehzahl der Maschine ({max} 1/min) begrenzt."
)
TOOL_RESULT_ERROR = "Schnittdaten nicht berechenbar: {error}"
TOOL_NUMBER_TAKEN = "Die Nummer T{n} ist schon vergeben ({name})."
TOOL_SAVED = "Werkzeug T{n} „{name}“ gespeichert."
TOOL_DELETED = "Werkzeug T{n} „{name}“ gelöscht."
TOOL_ASK_DELETE = "Werkzeug T{n} „{name}“ wirklich löschen?"
TOOL_UNSAVED = "Das Werkzeug wurde geändert. Änderungen übernehmen?"
TOOL_NO_SELECTION = "Kein Werkzeug gewählt. Mit „Neu“ ein Werkzeug anlegen."
TOOL_FILE_ERRORS = "Einige Werkzeugdateien konnten nicht gelesen werden: {errors}"
TOOL_DATA_DIR = "Gespeichert in: {path}"

MATERIALS_TITLE = "Materialtabelle"
MATERIALS_HINT = (
    "Richtwerte für die Schnittgeschwindigkeit vc. Der Eintauchvorschub ist "
    "Vorschub × Faktor. Werte für das eigene Werkzeug beim Hersteller nachsehen."
)
MATERIALS_COLUMNS = ("Material", "vc m/min", "Eintauchfaktor")
MATERIALS_ADD = "Material hinzufügen"
MATERIALS_REMOVE = "Material löschen"
MATERIALS_NEW_NAME = "Neues Material"
MATERIALS_INVALID = "Zeile {row}: Name fehlt oder Zahl ungültig."

PROJECT_GROUP = "Projekt"
PROJECT_NAME = "Name"
STOCK_GROUP = "Rohteil"
STOCK_LENGTH = "Länge X"
STOCK_WIDTH = "Breite Y"
STOCK_THICKNESS = "Dicke Z"
STOCK_ORIGIN = "Nullpunkt"
STOCK_ORIGIN_TIP = "Lage des Werkstücknullpunkts auf der Oberseite (Z 0 = Oberseite)"
STOCK_MATERIAL = "Material"
STOCK_HINT = (
    "Z 0 = Oberseite, Unterseite Z {bottom} mm. "
    "Das Rohteil erscheint beim Zeichnen als Rahmen."
)
MACHINE_GROUP = "Maschine"
MACHINE_EDIT = "Maschine bearbeiten …"
MACHINE_OK = "Alle Maschinenwerte sind eingetragen."
MACHINE_MISSING = "Noch nicht eingetragen: {fields}"
MACHINE_STATUS_MISSING = "⚠ Maschine „{name}“: Werte fehlen ({fields})"
MACHINE_UNKNOWN = "Maschine „{id}“ nicht gefunden, „{fallback}“ wird benutzt."

MACHINE_DIALOG_TITLE = "Maschine"
MACHINE_NAME = "Name"
MACHINE_ID = "Kennung"
MACHINE_TRAVEL = "Verfahrweg {axis}"
MACHINE_FROM = "von"
MACHINE_TO = "bis"
MACHINE_MAX_RPM = "Höchstdrehzahl"
MACHINE_MAX_FEED = "max. Vorschub"
MACHINE_RAPID = "Eilgang"
MACHINE_SLOTS = "Werkzeugplätze"
MACHINE_TC_COMMAND = "Befehl Werkzeugwechsel"
MACHINE_WORK_OFFSETS = "Nullpunkte"
MACHINE_SAFE_Z = "Sichere Höhe Z"
MACHINE_RETRACT = "Rückzug am Ende"
MACHINE_POST = "Postprozessor"
MACHINE_ARC_MODE = "Bögen"
MACHINE_DECIMALS = "Nachkommastellen"
MACHINE_PROG_DIGITS = "Stellen Programmnummer"
MACHINE_ZERO_HINT = "0 = noch nicht bekannt (Lightchip warnt dann)."
MACHINE_SAVED = "Maschine „{name}“ gespeichert."

# --- M7: Bearbeitungen -----------------------------------------------------------
OP_TYPE_NAMES = {"profile": "Kontur", "pocket": "Tasche"}
SIDE_NAMES = {"outside": "außen (geschlossene Kontur)", "inside": "innen (geschlossene Kontur)",
              "on": "auf der Linie", "left": "links (offene Linie)",
              "right": "rechts (offene Linie)"}
DIRECTION_SENSE = {
    ("outside", "climb"): "im Uhrzeigersinn",
    ("outside", "conventional"): "gegen den Uhrzeigersinn",
    ("inside", "climb"): "gegen den Uhrzeigersinn",
    ("inside", "conventional"): "im Uhrzeigersinn",
    ("left", "climb"): "in Zeichenrichtung",
    ("left", "conventional"): "gegen die Zeichenrichtung",
    ("right", "climb"): "gegen die Zeichenrichtung",
    ("right", "conventional"): "in Zeichenrichtung",
    ("on", "climb"): "in Zeichenrichtung",
    ("on", "conventional"): "gegen die Zeichenrichtung",
}
"""Umlaufsinn je Seite und Fräsrichtung (rechtslaufende Spindel)."""
SIDE_HINTS = {
    "outside": "Fräser fährt außen um die Kontur, z. B. Teil oder Inlay ausschneiden.",
    "inside": "Fräser fährt innen an der Kontur entlang.",
    "on": "Werkzeugmitte genau auf der Linie (z. B. Gravur, Nut).",
    "left": "Offene Linie: Fräser links neben der Linie (in Zeichenrichtung gesehen).",
    "right": "Offene Linie: Fräser rechts neben der Linie (in Zeichenrichtung gesehen).",
}
DIRECTION_NAMES = {"climb": "Gleichlauf", "conventional": "Gegenlauf"}
ENTRY_NAMES = {"helix": "Helix", "ramp": "Rampe", "plunge": "senkrecht"}
LEAD_NAMES = {"arc": "Bogen", "tangent": "tangential", "perpendicular": "senkrecht",
              "none": "ohne"}
OP_NEW_POCKET = "Neue Tasche"
OP_NEW_PROFILE = "Neue Kontur"
OP_DEFAULT_NAME = "{kind} {n}"
OP_EDIT = "Ändern"
OP_UPDATE = "Neu berechnen"
OP_UPDATE_ALL = "Alle neu berechnen"
OP_DELETE = "Löschen"
OP_COPY = "Kopieren"
OP_UP = "▲"
OP_DOWN = "▼"
OP_UP_TIP = "Bearbeitung nach oben schieben"
OP_DOWN_TIP = "Bearbeitung nach unten schieben"
OP_AUTO_ORDER = "Reihenfolge automatisch"
OP_AUTO_ORDER_TIP = "Nach Werkzeug sortieren, Taschen und Innenkonturen vor Außenkonturen"
OP_COPY_NAME = "{name} (Kopie)"
OP_TOOL_GROUP = "T{n} – {name}"
OP_TOOL_MISSING = "{id} (fehlt in der Werkzeugbibliothek)"
OP_STATE_OK = "✓"
OP_STATE_STALE = "veraltet"
OP_STATE_NEW = "nicht berechnet"
OP_STATE_MISSING = "Kontur gelöscht"
OP_STATE_WARN = "⚠"
OP_NO_SELECTION = (
    "Keine Bearbeitung gewählt. Konturen im Bild rechts anklicken und "
    "„Neue Tasche“ oder „Neue Kontur“ wählen."
)
OP_GROUP_GENERAL = "Bearbeitung"
OP_GROUP_DEPTH = "Tiefe"
OP_GROUP_PROFILE = "Kontur"
OP_GROUP_POCKET = "Tasche"
OP_NAME = "Name"
OP_TYPE = "Art"
OP_TOOL = "Werkzeug"
OP_GEOMETRY = "Konturen"
OP_GEOMETRY_COUNT = "{count} Element(e)"
OP_GEOMETRY_TAKE = "Auswahl übernehmen"
OP_GEOMETRY_TAKE_TIP = "Die rechts gewählten Elemente werden die Konturen dieser Bearbeitung"
OP_DEPTH = "Endtiefe Z"
OP_STEPDOWN = "Zustellung"
OP_LEAVE = "Aufmaß"
OP_DIRECTION = "Fräsrichtung"
OP_CLEARANCE = "Annäherung über Oberseite"
OP_SAFE_Z = "Sichere Höhe Z"
OP_SIDE = "Seite"
OP_LEAD = "Anfahren"
OP_LEAD_SIZE = "Anfahrradius/-länge"
OP_TABS = "Haftstellen"
OP_TAB_WIDTH = "Stegbreite"
OP_TAB_HEIGHT = "Steghöhe"
OP_STEPOVER = "Bahnabstand"
OP_ENTRY = "Eintauchen"
OP_ENTRY_RADIUS = "Helix-Radius"
OP_ENTRY_ANGLE = "Eintauchwinkel"
OP_APPLY = "Übernehmen und berechnen"
OP_WARNINGS_NONE = "Keine Hinweise."
OP_NEED_GEOMETRY = "Erst Konturen anklicken (rechts), dann „{kind}“."
OP_COMPUTED = "„{name}“ berechnet: {moves} Bewegungen."
OP_NO_PATH_TITLE = "Kein Fräspfad"
OP_NO_PATH = "Für „{name}“ gibt es keinen Fräspfad:\n\n{reasons}"
OP_NO_PATH_UNKNOWN = "Werkzeug und Konturen prüfen."
OP_STATUS = "{count} Bearbeitung(en), {stale} veraltet"

# ---------------------------------------------------------------------------
# M8: Simulation und G-Code
# ---------------------------------------------------------------------------
SIM_SOURCE_PROJECT = "Programm aus den Bearbeitungen"
SIM_SOURCE_FILE = "G-Code-Datei: {name}"
SIM_OPEN_FILE = "G-Code-Datei öffnen …"
SIM_OPEN_FILTER = "G-Code (*.anc *.nc *.mpf *.tap *.txt);;Alle Dateien (*)"
SIM_USE_PROJECT = "Bearbeitungen simulieren"
SIM_START = "Start"
SIM_PAUSE = "Pause"
SIM_STEP = "Einzelschritt"
SIM_RESET = "Zum Anfang, Spindel an den Parkpunkt"
SIM_TO_END = "Bis Ende"
SIM_STOP = "Bei Kollision anhalten"
SIM_STOP_TIP = ("Abspielen hält an jeder Kollision an, auch wenn Maschine oder Spannmittel "
                "ausgeblendet sind. Ausgeschaltet läuft es durch; die Prüfliste bleibt gleich.")
SIM_TOLERANCE = "Toleranz"
SIM_TOLERANCE_TIP = "Rastergröße der Simulation: fein = genauer, aber langsamer."
SIM_TRANSPARENCY = "Transparenz"
SIM_ALPHA_STOCK = "Rohteil"
SIM_ALPHA_PATHS = "Fräsbahnen"
SIM_ALPHA_TOOL = "Werkzeug"
SIM_ALPHA_TIP = "Links deckend, rechts unsichtbar."
SIM_SPEED = "Tempo"
SIM_RUNTIME = "Laufzeit: {time}"
SIM_RUNTIME_ASSUMED = " (Eilgang {rapid} mm/min angenommen)"
SIM_RUNTIME_DETAIL = (
    "Vorschubweg {feed} m, Eilweg {rapid} m, {changes} Werkzeugwechsel à {tc} s"
)
SIM_POSITION = "Satz {index} von {total}"
SIM_LINE = "Zeile {line}: {text}"
SIM_CHECKS = "Prüfungen"
SIM_CHECKS_NONE = "Keine Auffälligkeiten gefunden."
SIM_CHECKS_HINT = "Klick auf eine Meldung zeigt die Stelle."
SIM_EMPTY = (
    "Noch kein Programm. Lege im Reiter „NC-Pfade“ Bearbeitungen an "
    "oder öffne eine G-Code-Datei."
)
SIM_UNKNOWN_TOOLS = (
    "Werkzeug(e) {tools} stehen nicht in der Werkzeugliste; simuliert mit Ø6 mm."
)
SIM_READ_WARNINGS = "Beim Lesen: {count} Hinweis(e) – {first}"
SIM_SAFETY = (
    "Die Simulation ersetzt nicht den Probelauf: Programm an der Maschine zuerst "
    "mit erhöhtem Nullpunkt und reduziertem Eilgang fahren."
)

GC_TITLE = "G-Code"
GC_PROGRAM_NAME = "Programmname"
GC_POST = "Postprozessor"
GC_GENERATE = "G-Code erzeugen"
GC_SAVE = "Speichern unter …"
GC_SIMULATE = "In der Simulation prüfen"
GC_SAVE_FILTER = "G-Code (*{ext});;Alle Dateien (*)"
GC_SAVED = "G-Code gespeichert: {path}"
GC_SAVE_FAILED = "Speichern nicht möglich: {error}"
GC_INFO = "{lines} Zeilen · {ops} Bearbeitung(en) · Laufzeit {time}"
GC_NO_OPS = "Keine eingeschaltete, berechnete Bearbeitung – es gibt nichts auszugeben."
GC_HINTS = "Hinweise vor der Ausgabe"
GC_HINTS_NONE = "Keine Hinweise."
GC_OP_WARNING = "{name}: {text}"
GC_MACHINE_MISSING = "Maschine: Werte fehlen ({fields}) – Verfahrweg und Drehzahl ungeprüft."
GC_POST_ERROR = "Postprozessor: {error}"
GC_STALE = "Bearbeitungen haben sich geändert – „G-Code erzeugen“ drücken."

# --- Fräs-Vorlagen ----------------------------------------------------------------------
DOCK_TEMPLATES = "Vorlagen"
TPL_SEARCH = "Suchen, z. B. D06 T07"
TPL_APPLY = "Auf gewählte Konturen anwenden"
TPL_APPLY_TIP = (
    "Erst Konturen in der Zeichnung anklicken, dann Vorlage doppelklicken oder hier klicken"
)
TPL_SAVE = "Als Vorlage speichern …"
TPL_SAVE_TIP = (
    "Die unter „Bearbeitungen“ gewählte Bearbeitung (mit allen Bearbeitungen derselben "
    "Konturen) als Vorlage merken"
)
TPL_DELETE = "Löschen"
TPL_NEW = "Neu …"
TPL_NEW_TIP = "Neue Vorlage (Style) mit eigenen Schritten anlegen"
TPL_EDIT = "Öffnen / Bearbeiten …"
TPL_EDIT_TIP = "Vorlage öffnen: Name, Ordner und Schritte ändern (auch per Doppelklick)"
TPL_COPY = "Kopieren"
TPL_COPY_SUFFIX = " (Kopie)"
TPLD_TITLE = "Vorlage „{name}“"
TPLD_TITLE_NEW = "Neue Vorlage"
TPLD_NAME = "Name:"
TPLD_GROUP = "Ordner:"
TPLD_STEPS = "Schritte (werden in dieser Reihenfolge angelegt):"
TPLD_STEP = "{n}. {kind} – Fräser Ø{dia} – Tiefe {depth} mm – Aufmaß {leave} mm"
TPLD_KIND_NAMES = {"pocket": "Tasche", "profile": "Schlichten"}
TPLD_KIND = "Art:"
TPLD_DIAMETER = "Fräserdurchmesser:"
TPLD_DEPTH = "Frästiefe:"
TPLD_LEAVE = "Aufmaß:"
TPLD_MORE = "Weitere Einstellungen …"
TPLD_MORE_TIP = "Zustellung, Anfahren, Drehzahl usw. im Bearbeitungsfenster einstellen."
TPLD_ADD_STEP = "+ Schritt"
TPLD_ADD_STEP_TIP = "Weiteren Schritt anhängen (z. B. erst Tasche, dann Schlichten)."
TPLD_REMOVE = "Entfernen"
TPLD_OK = "Speichern"
TPLD_OK_TIP = "Als neue Vorlage speichern – die geöffnete bleibt unverändert."
TPLD_OVERWRITE = "Überschreiben"
TPLD_OVERWRITE_TIP = "Die geöffnete Vorlage durch diese Einstellungen ersetzen."
TPLD_HINT = ("Das Werkzeug wird beim Anwenden über den Durchmesser gesucht. "
             "Konturen wählt man erst beim Anwenden: Kontur anklicken, Vorlage anwenden.")
TPLD_INCOMPLETE = "Bitte einen Namen eingeben und mindestens einen Schritt anlegen."
TPL_GROUP_OTHER = "Sonstige"
TPL_GROUP_OWN = "Eigene"
TPL_NEED_GEOMETRY = (
    "Erst Konturen in der Zeichnung anklicken, dann die Vorlage „{name}“ doppelklicken."
)
TPL_APPLIED = "Vorlage „{name}“ angewendet: {count} Bearbeitung(en) angelegt."
TPL_TOOL_MISSING = "Kein Werkzeug mit Ø{dia} mm in der Werkzeugbibliothek. Schritt ausgelassen."
TPL_NOTHING = "Vorlage „{name}“: kein passendes Werkzeug, nichts angelegt."
TPL_SAVE_TITLE = "Als Vorlage speichern"
TPL_SAVE_LABEL = "Name der Vorlage:"
TPL_SAVE_NEED_OP = "Erst links unter „Bearbeitungen“ eine Bearbeitung anklicken."
TPL_SAVED = "Vorlage „{name}“ gespeichert."
TPL_DELETE_ASK = "Vorlage „{name}“ löschen?"

# --- Fenster „Bearbeitung“ (Reiter mit Erklärbild) ----------------------------------------
OPD_TITLE = "{kind}: {name}"
OPD_TAB_GENERAL = "Allgemein"
OPD_TAB_HEIGHTS = "Ebenen und Schnitte"
OPD_TAB_DATA = "Bearbeitungsdaten"
OPD_TAB_TOOL = "Werkzeug"
OPD_OK = "OK"
OPD_CANCEL = "Abbrechen"
OPD_APPLY = "Übernehmen"
OPD_TAKE_TIP = "Die in der Zeichnung gewählten Elemente werden die Konturen dieser Bearbeitung"
OPD_SAFE_Z = "Freifahrebene (sichere Höhe)"
OPD_CLEARANCE = "Sicherheitsebene über Oberfläche"
OPD_TOP = "Oberfläche bei"
OPD_TOP_VALUE = "Z 0 (Oberseite Rohteil)"
OPD_DEPTH = "Zustellung bis (Endtiefe)"
OPD_STEPDOWN = "Zustellung je Durchgang"
OPD_PASSES = "Anzahl Zustellungen Z"
OPD_STEPOVER = "Bahnabstand"
OPD_LEAVE = "Aufmaß"
OPD_ENTRY = "Eintauchen"
OPD_SIDE = "Seite"
OPD_LEAD = "Anfahren"
OPD_TABS = "Haftstellen"
OPD_TOOL_INFO = (
    "T{number} – {name}\n"
    "Durchmesser {dia} mm, {flutes} Schneiden\n"
    "Drehzahl {rpm} 1/min\n"
    "Vorschub {feed} mm/min, Eintauchen {feed_z} mm/min\n"
    "Größte Zustellung {stepdown} mm\n\n"
    "Werte ändern: Reiter „NC-Pfade“ → „Werkzeug definieren“."
)
OPD_NEW_HINT = "Neue {kind} angelegt. Einstellungen prüfen und mit OK berechnen."

# --- Menüband --------------------------------------------------------------
DOCK_SIDE = "Projektmanager"
PAGE_PROJECT = "Projekt && Rohteil"
PAGE_IMAGE = "Bild vektorisieren"
PAGE_DRAW = "Zeichnen"
PAGE_TOOLS = "Werkzeuge"
PAGE_SIM = "Simulation"
PAGE_GCODE = "G-Code ausgeben"
RIBBON_FILE = "Datei"
RIBBON_PROJECT = "Projekt"
RIBBON_EDIT = "Bearbeiten"
RIBBON_VIEW = "Ansicht"
RIBBON_GEOMETRY = "Geometrie"
RIBBON_NC = "NC-Pfade"
RIBBON_SIM = "Simulation"
MACHINE_MODEL = "3D-Modell:"
MACHINE_RAPID_Z = "Eilgang Z:"
MACHINE_RAPID_Z_SAME = "wie X/Y"
MACHINE_PARK = "Startpunkt (Maschinenkoord.):"
JOG_TITLE = "Maschine fahren (nur Simulation)"
JOG_HINT = ("Maschinenkoordinaten, Z 0 = unten. Bewegt nur die Maschine am "
            "Bildschirm, nicht die echte Maschine.")
JOG_STEP = "Schritt"
JOG_TARGET = "Ziel anfahren (X, Y, Z):"
JOG_RAPID = "Eilgang"
JOG_FEED = "Vorschub"
JOG_GO = "Fahren"
JOG_STOP = "Stopp"
JOG_PARK = "Startpunkt"
JOG_POS = "Position: X {x:.1f}  Y {y:.1f}  Z {z:.1f} mm"
JOG_POINTS = "Maschinenpunkte"
JOG_POINTS_HINT = ("Nur für Simulation und Anschauung – kommt nicht in den G-Code. "
                   "An der Maschine stellt cncGraF diese Punkte ein.")
JOG_POINT_ZERO = "Werkstücknullpunkt (gilt fürs Projekt)"
JOG_POINT_PARK = "Parkposition / Werkzeugwechsel"
JOG_POINT_SENSOR = "Werkzeugmesspunkt (Längensensor)"
JOG_TAKE = "← Position"
JOG_TAKE_TIP = "Aktuelle Lage der Maschine als Punkt übernehmen"
JOG_GOTO = "Anfahren"
JOG_TAKE_AXIS = "↓ {axis}"
JOG_TAKE_AXIS_TIP = "Aktuelle {axis}-Koordinate der Spindel ins Zielfeld übernehmen"
JOG_ZERO_Z_TIP = ("Z liegt immer auf der Oberseite des Werkstücks; das Werkstück liegt auf "
                  "dem T-Nutentisch. Der Wert ergibt sich aus Dicke und Ausspannlänge.")
JOG_REF = "Referenz"
JOG_REF_TIP = ("Wie die Referenzfahrt an der Maschine: X 0, Y 0, Z ganz oben (124). "
               "Bei Z 0 ragt ein eingespannter Fräser in den Tisch.")
SIM_READ_LINE = "Zeile {line}: {text}"
SIM_READ_INCOMPLETE = (
    "Programm nicht vollständig gelesen: {count} Bewegung(en) fehlen. Materialabtrag und "
    "Kollisionsprüfung sind unvollständig."
)
SIM_MODEL_ERROR = "Maschinenmodell nicht prüfbar: {error}"
MSG_SIM_COLLISION = "{text} Angehalten, weiter mit „Start“."
MSG_COLLISION = ("Kollision! {parts} – Maschine bei X {x:.1f} Y {y:.1f} Z {z:.1f}. "
                 "Angehalten, betroffene Teile sind rot.")
JOG_NEED_MODEL = "Erst im Reiter Simulation „Maschine sichtbar“ einschalten."
MACHINE_MODEL_NONE = "(keins)"
MACHINE_SAVE_AS = "Speichern unter …"
MACHINE_SAVE_AS_TIP = ("Als neue Maschine unter eigenem Dateinamen speichern.\n"
                       "Die bisherige Maschine bleibt unverändert.")
MACHINE_SAVE_AS_TITLE = "Maschine speichern unter"
MACHINE_SAVE_AS_LABEL = "Dateiname der neuen Maschine:"
MACHINE_NAME_BAD = "Dieser Name geht als Dateiname nicht. Bitte einen anderen eingeben."
MACHINE_NAME_TAKEN = "„{name}“ gibt es schon. Bitte einen anderen Namen eingeben."
MACHINE_NOT_SAVED = "Maschine konnte nicht gespeichert werden: {error}"
MACHINE_BUILD = "Maschine bauen …"
MACHINE_BUILD_TIP = "3D-Modell aus einzelnen STL-Dateien zusammensetzen"
BUILD_TITLE = "Maschine bauen"
BUILD_HINT = ("Alle Dateien müssen am Maschinennullpunkt ausgerichtet sein: gezeichnet in der "
              "Stellung X 0, Y 0, Z 0 (Z 0 = unten), die Spindelmitte über dem Nullpunkt.")
BUILD_NAME = "Name des 3D-Modells"
BUILD_ROLES = {"frame": "Maschinengestell", "x": "X-Achse", "y": "Y-Achse", "z": "Z-Achse",
               "spindle": "Spindel", "sensor": "Werkzeugsensor"}
BUILD_ROLE_TIPS = {
    "frame": "Alles, was fest steht: Tisch, Gestell, Führungen",
    "x": "Bewegt sich in X und trägt die Y- und Z-Achse",
    "y": "Bewegt sich in Y und trägt die Z-Achse",
    "z": "Bewegt sich in Z und trägt die Spindel",
    "spindle": "Spindel mit Spannzange und Mutter; die Unterkante ist die Werkzeugaufnahme",
    "sensor": "Werkzeuglängensensor, fest am Gestell",
}
BUILD_EMPTY = "keine Datei"
BUILD_LOAD = "Laden …"
BUILD_LOAD_TIP = "Eine oder mehrere STL-Dateien wählen (Strg gedrückt halten)"
BUILD_REMOVE = "Entfernen"
BUILD_CLEAR = "Alle leeren"
BUILD_FILTER = "3D-Dateien (*.stl *.STL)"
BUILD_FOLDER = "Ordner öffnen"
BUILD_FOLDER_TIP = ("Ordner „Maschinenbauteile“ für eigene STL-Dateien, gern mit einem "
                    "Unterordner je Maschine. Er gilt für alle Benutzer dieses PCs.")
BUILD_UNIT_ASK = ("„{name}“ wäre in {current} {size:.0f} mm groß, das bisherige Teil ist "
                  "{old:.0f} mm groß. Ist die Datei in {better} gezeichnet ({new:.0f} mm)?")
BUILD_WARN_PART = "⚠ {part} ist größer als das Maschinengestell. Stimmt die Einheit?"
BUILD_USE = ("Das 3D-Modell „{model}“ ist gespeichert, das Fenster „Maschine“ wurde aber "
             "abgebrochen. Soll die Maschine „{name}“ das neue Modell benutzen?\n\n"
             "Andere Änderungen aus dem Fenster werden nicht übernommen.")
BUILD_UNIT = "Einheit der Dateien"
BUILD_UNITS = (("Millimeter", 1.0), ("Zentimeter", 10.0), ("Meter", 1000.0), ("Zoll", 25.4))
BUILD_UNIT_OTHER = "Faktor {factor:g}"
BUILD_ROTATION = "Drehung um Z"
BUILD_ROTATION_TIP = "So drehen, dass der Tisch vom Nullpunkt aus nach +X und +Y liegt"
BUILD_TABLE_Z = "Höhe Tischoberfläche"
BUILD_TABLE_Z_TIP = "Z der Tischoberfläche in den gezeichneten Dateien"
BUILD_SIZE = "Größe: {x:.0f} × {y:.0f} × {z:.0f} mm"
BUILD_TIP_Z = "Werkzeugaufnahme: Z {z:.1f} mm"
BUILD_SENSOR_AT = "Werkzeugsensor: X {x:.1f}  Y {y:.1f} mm"
BUILD_WARN_SMALL = "⚠ Die Maschine ist sehr klein. Stimmt die Einheit?"
BUILD_WARN_BIG = "⚠ Die Maschine ist sehr groß. Stimmt die Einheit?"
BUILD_WARN_SPINDLE = "⚠ Die Spindel steht nicht über dem Maschinennullpunkt (X 0, Y 0)."
BUILD_WARN_TABLE = "⚠ Der Tisch liegt nicht in +X/+Y. Bitte die Drehung ändern."
BUILD_SHIPPED = ("„{name}“ ist mitgeliefert und bleibt unverändert. "
                 "Bitte einen anderen Namen eingeben.")
BUILD_REPLACE = "Das 3D-Modell „{name}“ gibt es schon. Ersetzen?"
MACHINE_MODEL_TIP = ("Ordner unter geometrie/maschinen im Datenordner mit den "
                     "STL-Baugruppen der Maschine")
ACT_GEOMETRY_FOLDER = "Ordner\nGeometrien"
ACT_GEOMETRY_FOLDER_TIP = ("Ordner mit den austauschbaren STL-Dateien öffnen "
                           "(Maschinen, Fräser, Spannmittel)")
MSG_NO_MACHINE_MODEL = ("Für die Maschine „{name}“ ist kein 3D-Modell eingetragen "
                        "(Simulation → Maschine → 3D-Modell).")
MSG_MACHINE_MODEL_FALLBACK = ("„{name}“ hat kein eigenes 3D-Modell – gezeigt wird „{model}“ "
                              "(Maschine → 3D-Modell).")
MSG_MACHINE_NO_3D = ("Die 3D-Ansicht läuft auf diesem PC nicht (OpenGL 3.3 fehlt), deshalb "
                     "kann die Maschine nicht gezeigt werden.")
MSG_MACHINE_MODEL_ERROR = "3D-Modell der Maschine nicht lesbar: {error}"
TB_BACK = "↩ Menüband"
TB_BACK_TIP = "Diese Werkzeugleiste wieder ins Menüband zurücklegen"
RGROUP_SIM = "Simulation"
RGROUP_SIM_SHOW = "Anzeige"
RGROUP_SIM_SETUP = "Einrichten"
ACT_SIM_VIEW = "Simulation"
ACT_SIM_VIEW_TIP = "Simulationsansicht zeigen (Programm aus den Bearbeitungen)"
ACT_STOCK_VISIBLE = "Rohteil\nsichtbar"
ACT_STOCK_VISIBLE_TIP = "Rohteil in Zeichnung, 3D-Ansicht und Simulation zeigen oder ausblenden"
ACT_STOCK_COLOR = "Rohteil-\nfarbe"
ACT_STOCK_COLOR_TIP = "Farbe des Rohteils wählen"
ACT_FIXTURES_VISIBLE = "Spannmittel\nsichtbar"
ACT_FIXTURES_VISIBLE_TIP = "Spannmittel zeigen oder ausblenden"
ACT_MACHINE_VISIBLE = "Maschine\nsichtbar"
ACT_MACHINE_VISIBLE_TIP = ("Maschine in der 3D-Simulation zeigen (STL-Baugruppen aus dem "
                           "Ordner Geometrien, fährt mit dem Werkzeug mit)")
ACT_FIXTURES = "Spannmittel"
ACT_FIXTURES_TIP = "Vakuumtisch, Schraubstock oder Spanneisen mit Maßen und Lage festlegen"
ACT_MACHINE_SETUP = "Maschine"
ACT_MACHINE_SETUP_TIP = ("Maschinendaten: Verfahrwege, Drehzahl, Vorschübe, "
                         "Werkzeuglängensensor, Spindel")
MSG_FIXTURES_SET = "{count} Spannmittel festgelegt."
PAGE_BACKSTAGE = "Datei"
RGROUP_FILE = "Datei"
RGROUP_DXF = "DXF"
RGROUP_HELP = "Hilfe"
RGROUP_IMAGE = "Bild vektorisieren"
RIBBON_IMAGE_TIP = "Foto oder Scan laden (PNG, JPG, BMP)"
RIBBON_IMAGE_APPLY = "Übernehmen"
RIBBON_IMAGE_APPLY_TIP = "Erkannte Konturen in die Zeichnung übernehmen"
RGROUP_TOOLS = "Werkzeuge"
RGROUP_OPS = "Bearbeitungen anlegen"
RGROUP_COMPUTE = "Fräsbahnen"
RGROUP_VIEW = "Ansicht"
RGROUP_DISPLAY = "Darstellung"
RGROUP_SIM = "Simulation"
RGROUP_GCODE = "Ausgabe"
NC_TEMPLATES = "Vorlagen"
NC_TEMPLATES_TIP = "Fräs-Vorlagen links zeigen (Kontur anklicken, Vorlage doppelklicken)"
NC_OPS_LIST = "Bearbeitungen"
NC_OPS_LIST_TIP = "Liste der Bearbeitungen links zeigen"
NC_VIEW3D = "3D-Ansicht"
NC_VIEW3D_TIP = "Rohteil mit allen Taschen in 3D ansehen (rechnet die Simulation)"
NC_BACKGROUND = "Hintergrund"
NC_BACKGROUND_TIP = "Hintergrundfarbe der Zeichnung wählen"
NC_SIM_RUN = "Neu simulieren"
NC_GCODE_MAKE = "G-Code erzeugen"
OPD_PIC_SAFE_Z = "Freifahrebene"
OPD_PIC_CLEARANCE = "Sicherheitsebene"
OPD_PIC_TOP = "Oberfläche Z 0"
OPD_PIC_STEPDOWN = "Zustellung"
OPD_PIC_DEPTH = "Endtiefe"
SIM_VIEW_TOP = "Draufsicht"
SIM_VIEW_SOLID = "3D-Simulation"
SIM_VIEWS = (("Iso", -60.0, 35.0), ("Oben", -90.0, 89.0), ("Vorne", -90.0, 8.0),
             ("Rechts", 0.0, 8.0))
"""Ansichtsknöpfe der 3D-Simulation: Text, Drehwinkel, Höhenwinkel."""
SIM_VIEW_3D = "3D-Ansicht"

# --- 0.9.3: Menüband -------------------------------------------------------
RGROUP_NC = "NC"
RGROUP_IMAGE2 = "Bild"
RGROUP_MACHINE = "Maschine"
RGROUP_SETTINGS = "Einstellungen"
RGROUP_EDIT = "Bearbeiten"
RGROUP_MOVE = "Verschieben/Kopieren"
RGROUP_BREAK = "Bruch/Verbinden"
RGROUP_AREA = "Geometrie-Erzeugung"
RGROUP_CURRENT_VIEW = "Aktuelle Ansicht"
RGROUP_SCREEN = "Bildschirm"
RGROUP_DISPLAY_OPTIONS = "Anzeige-Optionen"
RGROUP_PROJECT_MANAGER = "Projektmanager"
RGROUP_SNAPS = "Fangfunktionen"
RGROUP_SELECT = "Auswahl"
RGROUP_LINES = "Linien"
RGROUP_ARCS = "Bögen"
RGROUP_CIRCLES = "Kreise"
RGROUP_RECTS = "Rechteck"
RGROUP_SPECIAL = "Spezielle 2D-Geometrien"
RGROUP_TOOL = "Werkzeug"
RGROUP_MACHINING = "Bearbeitungen"
RGROUP_OUTPUT = "Ausgabe"
ACT_INSERT_PROJECT = "Einfügen"
ACT_INSERT_PROJECT_TIP = "Zeichnung einer anderen Projektdatei in das offene Projekt einfügen"
ACT_SHOW_NC = "NC-Code anzeigen"
ACT_SHOW_NC_TIP = "G-Code aus den Bearbeitungen erzeugen und anzeigen"
ACT_LOAD_NC = "NC-Code laden"
ACT_LOAD_NC_TIP = "G-Code-Datei öffnen und in der Simulation prüfen"
ACT_SAVE_NC = "G-Code speichern"
ACT_SAVE_NC_TIP = "G-Code erzeugen und als Datei speichern"
ACT_IMAGE_INSERT = "Bild einfügen"
ACT_IMAGE_INSERT_TIP = "Foto oder Scan laden (PNG, JPG, BMP, TIFF)"
ACT_VECTORIZE = "Vektorisieren"
ACT_VECTORIZE_TIP = "Bild in Konturen umwandeln (Farbe anklicken, rote Vorschau)"
ACT_VECTORIZE_APPLY = "Konturen übernehmen"
ACT_MACHINE = "Maschine && Rohteil"
ACT_MACHINE_TIP = "Maschine wählen, Rohteil (Werkstück) festlegen"
ACT_KEYS = "Tasten-\nbelegung"
ACT_ZOOM_IN = "Zoom rein"
ACT_ZOOM_OUT = "Zoom raus"
ACT_GRADIENT = "Farbverlauf"
ACT_GRADIENT_TIP = "Hintergrund der Zeichnung mit Farbverlauf"
ACT_THEME = {"dark": "Auf Hell\numschalten", "light": "Auf Dunkel\numschalten"}
"""Beschriftung je eingestelltem Farbschema."""
ACT_THEME_TIP = ("Farbschema von Lightchip zwischen Hell und Dunkel wechseln "
                 "(unabhängig vom Windows-Design)")
ACT_SPLASH = "Startbild"
ACT_SPLASH_TIP = "Bild beim Programmstart zeigen, während Lightchip lädt"
SPLASH_SUBTITLE = "CAD/CAM"
SPLASH_VERSION = "Version {version}"
ACT_PROJECT_MANAGER = "Projektmanager"
ACT_PROJECT_MANAGER_TIP = "Linke Leiste (Ebenen, Vorlagen, Bearbeitungen, Simulation) ein/aus"
ACT_PROPERTIES = "Eigenschaften"
ACT_PROPERTIES_TIP = "Rechte Leiste mit Maßen und Ebene der Auswahl ein/aus"
ACT_TOOL_DEFINE = "Werkzeug definieren"
ACT_STYLES = "Vorlagen"
ACT_PROFILE = "Kontur"
ACT_PROFILE_TIP = "An einer Kontur entlang fräsen (innen, außen, auf der Linie)"
ACT_POCKET = "Taschen- und Inselfräsen"
ACT_POCKET_TIP = "Tasche mit Inseln aus den ausgewählten geschlossenen Konturen"
ACT_EDIT_OP = "Bearbeitung ändern"
ACT_EDIT_OP_TIP = "Einstellungen der in der Liste gewählten Bearbeitung öffnen"
ACT_EDIT_OP_NONE = "Erst links unter „Bearbeitungen“ eine Bearbeitung wählen."
ACT_SIMULATION = "Simulation"
ACT_SIMULATION_TIP = "Simulation links im Projektmanager öffnen"
VAR_LINES = "Linien"
VAR_CIRCLES = "Kreise"
VAR_ARCS = "Bögen"
VAR_RECTS = "Rechtecke"
DOCK_SIM = "Simulation"
DOCK_MACHINE_TREE = "Maschinenkonfiguration"
MT_STATIC = "Statisch"
MT_TOOL_SIDE = "Werkzeugseite"
MT_WORK_SIDE = "Werkstückseite"
MT_CLAMPS = "Spannmittel"
MT_MACHINE = "Maschine: {name}"
MT_STOCK = "Rohteil {x} × {y} × {z} mm"
MT_TOOLS = "Werkzeuge: {count}"
MT_NONE = "noch keine"
MT_HINT = "Doppelklick öffnet Maschine & Rohteil"
STATUS_SNAP = "RASTER"
STATUS_ORTHO = "ORTHO"
STATUS_AUTO = "AUTO"
MSG_INSERTED = "{count} Elemente aus {name} eingefügt."
TITLE_INSERT_PROJECT = "Projekt einfügen"

# --- Datei-Seite (Backstage) -------------------------------------------------------------
BS_NEW = "Neu"
BS_OPEN = "Öffnen"
BS_SAVE = "Speichern"
BS_SAVE_AS = "Speichern unter"
BS_PRINT = "Drucken"
BS_PREVIEW = "Druckvorschau"
BS_INFO = "Info"
BS_RECENT = "Zuletzt verwendet"
BS_HELP = "Hilfe"
BS_OPTIONS = "Optionen"
BS_QUIT = "Beenden"
BS_RECENT_TITLE = "Zuletzt verwendete Dateien"
BS_RECENT_EMPTY = "Noch keine Dateien. Mit „Öffnen“ eine Projektdatei laden."
BS_PIN_TIP = "Anheften: bleibt oben in der Liste"
BS_MISSING = "(nicht gefunden)"
BS_HOVER_HINT = "Maus über eine Datei: Vorschau. Klick: öffnen."
BS_FILE_INFO = (
    "<b>{name}</b><br>Ordner: {folder}<br>Größe: {size} KB<br>"
    "Schreibgeschützt: {ro}<br>Geändert: {mtime}<br>Erstellt: {ctime}<br>"
    "Elemente: {entities}, Bearbeitungen: {ops}"
)
BS_PROJECT_INFO = (
    "<b>{name}</b><br>Ordner: {folder}<br>Elemente: {entities}<br>Ebenen: {layers}<br>"
    "Bearbeitungen: {ops}<br>Rohteil: {stock}<br>Maschine: {machine}"
)
BS_PROJECT_UNSAVED = "Noch nicht gespeichert"
BS_YES = "ja"
BS_NO = "nein"
BS_HELP_TEXT = (
    "<b>Lightchip {version}</b><br><br>"
    "Zeichnen: Reiter <b>Geometrie</b>. Ändern: Reiter <b>Bearbeiten</b>. "
    "Fräsen: Reiter <b>NC-Pfade</b> (Kontur anklicken, dann Vorlage oder Bearbeitung). "
    "Simulation: links im Projektmanager unten <b>Simulation</b>.<br><br>"
    "Mausrad zoomt am Mauszeiger, mittlere Maustaste verschiebt, Esc bricht ab, "
    "rechte Maustaste nimmt den letzten Punkt zurück."
)
BS_MANUAL = "Anleitung öffnen (F1)"
HELP_TITLE = "Hilfe: Bedienung von Lightchip"
ACT_HELP = "Hilfe"
ACT_HELP_TIP = "Hilfe: Anleitung öffnen (F1)"
HELP_MISSING = "Die Anleitung fehlt in dieser Installation."
BS_UPDATE = "Nach neuer Version suchen"
BS_EXAMPLE = "Beispielprojekt öffnen"
BS_BACK = "Zurück zur Zeichnung"

# --- Bild vektorisieren: Farbe, Licht, Rauschen ---------------------------
VEC_MODE = "Material erkennen nach"
VEC_MODE_NAMES = {"brightness": "Helligkeit (Schwellwert)", "color": "Farbe (ins Bild klicken)"}
VEC_EVEN_LIGHT = "Ungleichmäßiges Licht ausgleichen"
VEC_EVEN_LIGHT_TIP = "Hilft, wenn das Foto zum Rand hin dunkler wird (z. B. Leuchttisch)"
VEC_PICK = "Farbe im Bild anklicken …"
VEC_PICK_TIP = (
    "Danach ins Bild auf das Werkzeug klicken. Jeder Klick fügt eine Farbe hinzu, "
    "Esc beendet."
)
VEC_TOOL_PICK = "Farbe anklicken"
P_PICK_COLOR = "Auf das Werkzeug im Bild klicken (mehrmals für mehrere Farben, Esc: fertig)"
VEC_PICK_OUTSIDE = "Der Punkt liegt außerhalb des Bildes."
VEC_PICK_FIRST = "Noch keine Farbe gewählt: „Farbe im Bild anklicken“ und aufs Werkzeug klicken."
VEC_COLOR_ITEM = "RGB {r}, {g}, {b}"
VEC_COLOR_REMOVE = "Farbe entfernen"
VEC_COLOR_CLEAR = "Alle entfernen"
VEC_COLOR_TOL = "Farbtoleranz"
VEC_COLOR_TOL_TIP = "Weiter rechts: auch ähnlichere Farben gehören dazu"
VEC_NOISE = "Rauschfilter"
VEC_NOISE_TIP = "Krümel und kleine Löcher bis zu dieser Größe (in Bildpunkten) entfernen"
VEC_DROP_BORDER = "Flächen am Bildrand weglassen"
VEC_DROP_BORDER_TIP = "Tischkante, Schatten und alles, was den Bildrand berührt, fällt weg"
VEC_PREVIEW = "Vorschau"
VEC_PREVIEW_NAMES = {"tint": "Material rot einfärben", "photo": "Foto", "mask": "Schwarz-Weiß"}

ERR_BOOLEAN_TWO = "Bitte mindestens zwei geschlossene Konturen wählen (dann rechte Maustaste)."
PROP_DEPTH = "Tiefe"
PROP_DEPTH_TIP = ("Z-Ausdehnung der Geometrie nach unten (mm), z. B. Taschentiefe.\n"
                  "Wird in der 3D-Ansicht (Reiter Ansicht → 3D) gezeigt. 0 = keine.")
ACT_3D = "3D"
ACT_3D_TIP = ("Zeichnung räumlich als Drahtmodell zeigen, mit den festgelegten Tiefen.\n"
              "Ziehen dreht, Mausrad zoomt, Doppelklick stellt zurück. Nochmal klicken: 2D.")
ACT_DEPTH = "Tiefe"
ACT_DEPTH_TIP = ("Tiefe (Z-Ausdehnung) für die gewählten Geometrien festlegen,\n"
                 "z. B. Taschentiefe. Zu sehen unter Ansicht → 3D.")
ACT_DEPTH_NONE = "Erst Geometrien anklicken, dann „Tiefe“ wählen."
RGROUP_DEPTH = "Z-Ausdehnung"
DEPTH_TITLE = "Tiefe festlegen"
DEPTH_LABEL = "Tiefe für {count} Geometrie(n) nach unten:"
MSG_CLOSED = "Kontur geschlossen: die Linien sind jetzt ein Element."
VAR_COPY = "Kopieren"
VAR_MIRROR = "Spiegeln"
SCALE_LOCK = "X/Y verriegeln"
SCALE_LOCK_TIP = ("Skalieren: an = ein Faktor für X und Y.\n"
                  "Aus = erst Faktor für X, dann für Y abfragen.")
P_SCALE_BASE = "Basispunkt angeben"
P_SCALE_FACTOR_X = "Faktor für X eingeben (z. B. 2 oder 0,5)"
P_SCALE_FACTOR_Y = "Faktor für Y eingeben (z. B. 2 oder 0,5)"
TSD_TITLE = "Frässeite festlegen"
OP_UPDATE_TIP = "Fräsbahn der gewählten Bearbeitung neu berechnen"
STOCK_COLOR = "Farbe"
STOCK_COLOR_TIP = "Farbe des Werkstücks in Zeichnung und 3D-Ansicht"
OPD_SIDE_FROM_GEOMETRY = ("Seite und Fräsrichtung kommen von der Geometrie "
                          "(NC-Pfade → Frässeite).")
TSD_INFO = ("Einstellen, dann Geometrien in der Zeichnung anklicken: jede bekommt die "
            "Einstellung ihres Bereichs. Rechtsklick oder Esc beendet.")
TSD_SIDE = "Seite:"
TSD_DIRECTION = "Richtung:"
TSD_OPEN = "Offene Geometrien"
TSD_CLOSED = "Geschlossene Konturen"
TSD_SIDE_NAMES = {"left": "links", "on": "Mitte", "right": "rechts",
                  "outside": "außen", "inside": "innen"}
TSD_SENSE_NAMES = {"cw": "im Uhrzeigersinn", "ccw": "gegen den Uhrzeigersinn"}
TSD_TOGGLE = "Wechsel"
TSD_TOGGLE_TIP = ("Angehakt: ein Klick dreht nur die Fräsrichtung der Geometrie um,\n"
                  "die Seite bleibt.")
TSD_APPLY_SELECTION = "Auf Auswahl anwenden"
TSD_CLOSE = "Schließen"
P_TOOL_SIDE = "Geometrie anklicken"
ACT_TOOL_SIDE = "Frässeite"
ACT_TOOL_SIDE_TIP = ("Seite und Richtung festlegen: Fenster öffnen, dann Geometrien anklicken.\n"
                     "Offen: links/Mitte/rechts, geschlossen: außen/innen,\n"
                     "jeweils im oder gegen den Uhrzeigersinn.\n"
                     "Neue Konturbearbeitungen und Vorlagen übernehmen das.")
MSG_TOOL_SIDE_SET = "Frässeite für {count} Geometrie(n) festgelegt."


# --- 0.9.27: weitere Befehle, Anzeige-Optionen, Konfigurieren -------------------------
GROUP_TEXT = "Text"
P_TOUCH_NEXT = "Zweiten Punkt angeben (danach steht der Anfang fest)"
TOOL_AREA_CUT = "Bereich Schnitt"
TOOL_AREA_DELETE = "Bereich Löschen"
TOOL_AREA_TRIM = "Bereich Stutzen"
P_AREA_CUTTERS = "Schneidende Geometrien wählen, rechte Maustaste = fertig"
P_AREA_CUT = "Geometrie anklicken, die geschnitten wird"
P_AREA_BOUNDS = "Geschlossene Begrenzung wählen, rechte Maustaste = fertig"
P_AREA_DELETE = "Geometrie anklicken, deren Teil innerhalb der Begrenzung wegfällt"
P_AREA_TRIM = "Geometrie anklicken, deren Teil außerhalb der Begrenzung wegfällt"
MSG_AREA_NONE = "Hier überschneidet sich nichts."
ERR_AREA_SAME = "Bitte eine andere Geometrie als die Begrenzung anklicken."
TOOL_STRETCH = "Dehnen"
TOOL_DISTORT = "Verzerren"
P_HANDLE = "Schwarzes Quadrat ziehen (oder anklicken und neue Lage angeben)"
P_HANDLE_CORNER = "Ecke ziehen (oder anklicken und neue Lage angeben)"
P_HANDLE_TO = "Neue Lage angeben"
TOOL_GRID_ARRAY = "Reihe"
TOOL_LENGTHEN = "Verlängern"
P_LENGTHEN = "Geometrie nahe dem Ende anklicken, das sich ändert"
TOOL_SPLIT_INTERVAL = "Bruch mit Intervall"
P_SPLIT_INTERVAL = "Geometrie nahe dem Ende anklicken, ab dem gemessen wird"
TOOL_GROUP = "Gruppieren"
TOOL_UNGROUP = "Gruppieren rückgängig"
ERR_GROUP_TWO = "Zum Gruppieren mindestens zwei Elemente wählen."
ERR_NO_GROUP = "Keines der gewählten Elemente gehört zu einer Gruppe."
TOOL_CHANGE_TYPE = "Element-Typ ändern"
TYPE_NAMES = {"geometry": "Geometrie", "construction": "Konstruktion", "material": "Material",
              "text": "Text"}
TYPE_FROM = "Von"
TYPE_TO = "Nach"
TYPE_TIPS = {
    "geometry": "Normale Geometrie, die gefräst werden kann",
    "construction": "Hilfslinie, wird nie gefräst",
    "material": "Rohteil: bekommt Länge und Breite der gewählten Geometrie",
    "text": "Text: wird zu einzelnen Konturen und ist danach nicht mehr als Text bearbeitbar",
}
ERR_TYPE_NONE = "In der Auswahl ist kein Element vom Typ „{kind}“."
ERR_TYPE_STOCK = "Die Geometrie ist zu klein für ein Rohteil."
MSG_STOCK_FROM = "Rohteil: {x} × {y} mm."
MSG_STOCK_FROM_SHIFT = ("Rohteil: {x} × {y} mm. Es beginnt weiterhin am Nullpunkt; die Geometrie "
                        "liegt um X {dx} und Y {dy} daneben.")
LAYER_NAME_CONSTRUCTION = "Hilfslinien"
LAYER_NAME_GEOMETRY = "Konturen"
TOOL_BOLT_CIRCLE = "Lochkreis"
TOOL_ELLIPSE = "Ellipse"
TOOL_TEXT = "Text"
TOOL_TEXT_EDIT = "Text bearbeiten"
P_TEXT_POINT = "Lage des Textes angeben (Anfang der Grundlinie)"
P_TEXT_PATH = "Geometrie anklicken, auf der der Text läuft"
P_TEXT_EDIT = "Text anklicken, der geändert werden soll"
ERR_TEXT_EMPTY = "Der Text enthält nichts Druckbares."
ERR_NO_TEXT = "Hier ist kein Text."
F_PITCH = "Lochkreis-Durchmesser"
F_HOLE = "Bohrungs-Durchmesser"
F_COUNT = "Anzahl Bohrungen"
F_START_ANGLE = "Winkel der ersten Bohrung"
F_START_ANGLE_TIP = "0° = rechts, 90° = oben"
F_AXIS_X = "Achse in X"
F_AXIS_Y = "Achse in Y"
F_ROTATION = "Drehwinkel"
F_QUADRANTS = "Quadranten"
F_QUADRANTS_TIP = "4 = ganze Ellipse, 2 = halbe, 1 = Viertel"
F_COLUMNS = "Anzahl in X"
F_ROWS = "Anzahl in Y"
F_DX = "Abstand in X"
F_DY = "Abstand in Y"
F_DX_TIP = "Von Stück zu Stück gemessen; negativ geht es nach links bzw. unten"
F_INTERVAL = "Abstand"
F_WHOLE = "gesamte Kontur in diesem Abstand brechen"
F_EQUAL = "in gleich lange Teile brechen"
F_PARTS = "Anzahl Teile"
F_LENGTH = "Länge"
F_LENGTH_TIP = "Positiv wird die Geometrie länger, negativ kürzer"
F_PERCENT = "Angabe in Prozent der jetzigen Länge"
FIELDS_HINT = {
    "grid_array": "Die Anzahl zählt das Original mit. Nach OK die Geometrien wählen und mit der "
                  "rechten Maustaste abschließen.",
    "split_interval": "Nach OK die Geometrien anklicken, die gebrochen werden.",
    "lengthen": "Nach OK die Enden anklicken, die sich ändern.",
    "bolt_circle": "Nach OK den Mittelpunkt des Lochkreises angeben.",
    "ellipse": "Nach OK den Mittelpunkt der Ellipse angeben.",
}
TXT_PLACEHOLDER = "Text eingeben, auch mehrere Zeilen"
TXT_FONT = "Schrift"
TXT_BOLD = "Fett"
TXT_ITALIC = "Kursiv"
TXT_PLACE = "Lage"
TXT_AT_POINT = "ab einem Punkt"
TXT_ON_PATH = "auf einer Geometrie"
TXT_ON_PATH_TIP = "Der Text folgt einer Linie, einem Bogen, Kreis oder Konturzug"
TXT_SIZE = "Maße und Ausrichtung"
TXT_HEIGHT = "Höhe"
TXT_WIDTH = "Breite (Faktor)"
TXT_GAP = "Buchstabenabstand zusätzlich"
TXT_LINES = "Zeilenabstand"
TXT_ALIGN_LABEL = "Ausrichtung"
TXT_ALIGN = {"left": "links", "center": "mittig", "right": "rechts",
             "fit": "auf Länge einpassen"}
TXT_FIT = "Länge"
SNAP_QUADRANT = "Quadrant"
P_ZOOM_WINDOW = "Zoom Fenster: Rechteck aufziehen (rechte Maustaste oder Esc bricht ab)"
INPUT_END = "Beenden (Esc)"
INPUT_END_TIP = "Laufenden Befehl beenden"
UPD_TITLE = "Neue Version"
UPD_BUTTON = "Neue Version {version}"
UPD_BUTTON_TIP = "Anklicken, um die neue Version zu installieren"
UPD_TEXT = ("<b>Lightchip {new} ist da.</b> Installiert ist {old}.<br>"
            "<a href=\"{changes}\">Was ist neu?</a>")
UPD_HINT = ("Lightchip lädt die neue Version, prüft die Datei, schließt sich und startet "
            "danach neu. Projekte, Werkzeuge und Einstellungen bleiben.")
UPD_HINT_LINK = "Der Knopf öffnet die Seite zum Herunterladen im Browser."
UPD_GO = "Aktualisieren"
UPD_PAGE = "Zum Herunterladen"
UPD_LATER = "Später"
UPD_LOADING = "Neue Version wird geladen …"
UPD_CONFIRM = ("Die Datei ist geprüft. Bitte die Abfrage von Windows bestätigen; "
               "Lightchip schließt sich dann und startet neu.")
UPD_LOAD_FAILED = "Das Herunterladen hat nicht geklappt. Es wurde nichts geändert."
UPD_DAMAGED = ("Die geladene Datei ist unvollständig oder verändert. "
               "Sie wurde verworfen, es wurde nichts geändert.")
UPD_START_FAILED = "Das Setup ließ sich nicht starten. Es wurde nichts geändert."
UPD_CANCELLED = "Die Installation wurde abgebrochen. Die bisherige Version bleibt."
UPD_CURRENT = "Lightchip {version} ist die neueste Version."
UPD_OFFLINE = "Keine Verbindung zu GitHub. Lightchip läuft auch ohne Internet normal weiter."
UPD_BAD_ANSWER = "GitHub nennt gerade keine freigegebene Version. Bitte später noch einmal suchen."
CFG_TITLE = "Konfigurieren"
CFG_GENERAL = "Allgemein"
CFG_DRAWING = "Zeichenfläche"
CFG_DISPLAY = "Anzeige-Optionen"
CFG_RECENT = "Dateien in „Zuletzt verwendet“"
CFG_SPLASH = "Startbild beim Programmstart zeigen"
CFG_UPDATES = "Beim Start nach einer neuen Version suchen"
CFG_UPDATES_TIP = ("Fragt bei GitHub nach, sonst wird nichts übertragen.\n"
                   "Installiert wird nur auf Klick.")
CFG_WHEEL = "Mausrad umkehren"
CFG_WHEEL_TIP = ("Aus: Rad nach vorn (vom Körper weg) vergrößert.\n"
                 "An: Rad zum Körper hin vergrößert.")
CFG_GRADIENT = "Hintergrund mit Farbverlauf"
CFG_KEYS = "Tastenbelegung der Fänge …"
CFG_FONTS = "Schrift für neue Texte …"
CFG_BACKGROUND = "Hintergrundfarbe …"
CFG_GRID = "Raster und Ortho …"
ACT_CONFIG = "Konfigurieren"
ACT_CONFIG_TIP = "Einstellungen des Programms"
ACT_FONTS = "Schriftarten"
ACT_FONTS_TIP = "Schrift festlegen, die für neue Texte vorgewählt ist"
FONTS_LABEL = "Schrift für neue Texte:"
MSG_FONT_SET = "Neue Texte beginnen mit der Schrift „{name}“."
ACT_DRAWING_TEMPLATE_OPEN = "Vorlage\nöffnen"
ACT_DRAWING_TEMPLATE_OPEN_TIP = ("Neues Projekt aus einer Zeichnungsvorlage beginnen "
                                 "(Zeichnung, Rohteil, Maschine, Spannmittel, Bearbeitungen)")
ACT_DRAWING_TEMPLATE_SAVE = "Als Vorlage\nspeichern"
ACT_DRAWING_TEMPLATE_SAVE_TIP = "Das offene Projekt mit Rohteil und Maschine als Vorlage ablegen"
RGROUP_DRAWING_TEMPLATES = "Zeichnungsvorlagen"
MSG_TEMPLATE_SAVED = "Vorlage gespeichert: {name}"
MSG_TEMPLATE_OPENED = "Neues Projekt aus der Vorlage „{name}“."
RGROUP_TEXT = "Text"
RGROUP_EXTRA = "Zusatz"
ACT_ZOOM_WINDOW = "Fenster"
ACT_ZOOM_WINDOW_TIP = "Zoom Fenster (Strg+W): Rechteck aufziehen, das die Ansicht füllen soll"
ACT_ZOOM_PREV = "Vorher"
ACT_ZOOM_PREV_TIP = "Zoom Vorher: zurück zum letzten Ausschnitt"
MSG_NO_VIEW = "Es gibt keinen früheren Ausschnitt."
MSG_ZOOM_WINDOW_2D = "Zoom Fenster geht nur in der 2D-Ansicht."
ACT_REFRESH = "Grafik-\nRefresh"
ACT_REFRESH_TIP = "Ansicht neu zeichnen und Fräsbahnen auf den neuesten Stand bringen"
ACT_SHADING = "Shading"
ACT_SHADING_TIP = "3D-Ansicht mit schattierten Flächen statt Linien (Tiefen als Vertiefung)"
ACT_OPTIONS = "Anzeige-\nOptionen"
ACT_OPTIONS_TIP = "Festlegen, was in der Zeichnung zusätzlich gezeigt wird"
OPTION_NAMES = {
    "tool_sides": "Testwerkzeug",
    "tools": "Werkzeuge zeigen",
    "rapids": "Eilgänge zeigen",
    "path_arrows": "Pfeile an NC-Pfaden",
    "rapids_white": "Eilgänge in Weiß",
    "holder": "Werkzeughalter zeigen",
    "solid": "Material und Spannmittel als Körper",
    "break_points": "Konturbruchstellen",
    "zero_in_zoom": "Nullpunkt bei Zoom Alles mit anzeigen",
}
OPTION_TIPS = {
    "tool_sides": "Pfeil an der Seite, auf der gefräst wird; er zeigt auch die Fräsrichtung",
    "tools": "Fräser in wahrer Größe am Anfang jeder Fräsbahn",
    "rapids": "Eilgangwege gestrichelt zeichnen",
    "path_arrows": "Fahrtrichtung auf den Fräsbahnen",
    "rapids_white": "Eilgänge weiß statt rot",
    "holder": "Spannzange und Halter in der 3D-Simulation",
    "solid": "In der schattierten 3D-Ansicht Rohteil und Spannmittel als Körper zeigen",
    "break_points": "Kreuz am Anfangspunkt jeder Kontur",
    "zero_in_zoom": "Der Nullpunkt bleibt bei Zoom Alles immer im Bild",
}
ACT_GRID = "Raster\nOrtho"
ACT_GRID_TIP = "Rasterabstand in X und Y sowie Raster- und Ortho-Fang einstellen"
GRID_TITLE = "Raster und Ortho"
GRID_AUTO = "Abstand passend zum Zoom"
GRID_AUTO_TIP = "Das Raster wird beim Hineinzoomen von selbst feiner"
GRID_X = "Abstand in X"
GRID_Y = "Abstand in Y"
GRID_SNAP = "Fang Modus: auf das Raster (F5)"
GRID_ORTHO = "Ortho Modus: nur waagerecht und senkrecht (F3)"
GRID_HINT = "Fängt der Zeiger einen Punkt an einem Element, geht dieser dem Raster vor."
CTX_REPEAT = "Wiederholen: {name}"
CTX_ZOOM = "Zoom"
CTX_DESELECT = "Auswahl aufheben"
LAYER_CTX_SELECT = "Alles auf dieser Ebene auswählen"
LAYER_CTX_MOVE = "Auswahl auf diese Ebene legen"
LAYER_CTX_RENAME = "Umbenennen"
LAYER_CTX_ONLY = "Nur diese Ebene zeigen"
LAYER_CTX_ALL = "Alle Ebenen zeigen"
