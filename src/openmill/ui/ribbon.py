"""Menüband oben im Fenster: Reiter mit Knopfgruppen.

Reiter: Datei, Projekt, Bearbeiten, Ansicht, Geometrie, NC-Pfade, Simulation.

Es gibt genau zwei Arten von Schaltflächen, jede überall gleich groß:

- groß: Symbol mit Beschriftung darunter (höchstens zwei Zeilen),
- klein: nur das Symbol, zu dritt übereinander; der Name steht im Tooltip.

Welche Art ein Befehl bekommt, legt die Einrichtung der Gruppe fest; über die
rechte Maustaste lässt sich jede Gruppe ganz auf groß oder klein stellen.

Befehle mit mehreren Varianten (Kreise, Bögen …) sind ein Knopf mit Pfeil:
Klick startet die zuletzt benutzte Variante, der Pfeil zeigt alle.

Ist das Fenster schmaler als der Reiter, werden Gruppen von rechts her zu
einem einzigen Knopf, der ihre Befehle aufklappt (:meth:`RibbonPage.fit`).
Die Größe der Schaltflächen ändert sich dabei nicht.

Farben kommen aus der Palette, damit das Band im hellen und im dunklen
Windows-Design lesbar bleibt (die Symbole schalten in :mod:`icons` um).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QFontMetrics,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QPolygonF,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QScrollArea,
    QStyleOptionToolButton,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

ICON = 40
"""Symbolgröße der großen Schaltflächen in Pixel."""
LARGE_HEIGHT = 90
"""Höhe der großen Schaltflächen: Symbol und zwei Zeilen Beschriftung."""
SMALL_ICON = 22
"""Symbolgröße der kleinen Schaltflächen."""
SMALL = 30
"""Kantenlänge der kleinen Schaltflächen: drei übereinander sind so hoch wie eine große."""
BAND_HEIGHT = 108
"""Höhe des Inhalts eines Reiters (Knöpfe + Gruppenname)."""
MODES = ("", "large", "small")
"""Einrichtung einer Gruppe: wie vorgesehen, alles groß, alles klein."""
SYLLABLES = {
    "Beispielprojekt": ("Beispiel-", "projekt"),
    "Bearbeitungen": ("Bearbei-", "tungen"),
    "Eigenschaften": ("Eigen-", "schaften"),
    "Fangfunktionen": ("Fang-", "funktionen"),
    "Projektmanager": ("Projekt-", "manager"),
    "Spiegelkopie": ("Spiegel-", "kopie"),
    "Zeichnungsvorlagen": ("Zeichnungs-", "vorlagen"),
}
"""Trennstellen langer Wörter, damit die Beschriftung in zwei Zeilen passt."""


class Variants:
    """Knopf mit Varianten (Pfeil), z. B. alle Kreis-Befehle."""

    def __init__(self, title: str, actions: Sequence[QAction]) -> None:
        self.title = title
        self.actions = list(actions)


class Small:
    """Kleine Schaltflächen (oder Eingabefelder), zu dritt übereinander."""

    def __init__(self, actions: Sequence[QAction | QWidget]) -> None:
        self.actions = list(actions)


Item = QAction | Variants | Small | QWidget | None


SOFT = "\u00ad"
"""Bedingter Trennstrich: nur am Zeilenende sichtbar."""


def _pieces(text: str) -> list[str]:
    """Beschriftung in Stücke teilen, zwischen denen umbrochen werden darf."""
    out: list[str] = []
    for word in text.replace(SOFT, "-").split():
        parts = re.findall(r"[^-/]*[-/]|[^-/]+", word)
        for i, part in enumerate(parts):
            syllables = SYLLABLES.get(part, (part,))
            out.extend(syllables)
            if i == len(parts) - 1:
                out[-1] += " "
    return out


def wrap(text: str, width: int, metrics: QFontMetrics) -> str:
    """Auf höchstens zwei Zeilen umbrechen, möglichst gleich lang."""
    # „-\n“ vor Kleinbuchstaben ist nur eine Trennstelle (Rohteil-/farbe)
    plain = re.sub(r"-\n(?=[a-zäöüß])", SOFT, text).replace("-\n", "-")
    plain = re.sub(r"&(.)", r"\1", " ".join(plain.split()))
    single = plain.replace(SOFT, "")
    if metrics.horizontalAdvance(single) <= width:
        return single
    pieces = _pieces(plain)
    if len(pieces) < 2:
        return single

    def line(part: list[str]) -> str:
        joined = "".join(part).strip()
        for word, (head, tail) in SYLLABLES.items():
            joined = joined.replace(head + tail, word)
        return joined

    options = [(line(pieces[:i]), line(pieces[i:])) for i in range(1, len(pieces))]
    best = min(options, key=lambda o: max(metrics.horizontalAdvance(t) for t in o))
    return "\n".join(best)


class RibbonButton(QToolButton):
    """Schaltfläche in einer der beiden festen Größen (:meth:`set_large`)."""

    def __init__(self, action: QAction | None = None, large: bool = True,
                 width: int = LARGE_HEIGHT) -> None:
        super().__init__()
        if action is not None:
            self.setDefaultAction(action)
        self.setAutoRaise(True)
        self.large = large
        self.set_large(large, width)

    def set_large(self, large: bool, width: int) -> None:
        self.large = large
        px = ICON if large else SMALL_ICON
        self.setIconSize(QSize(px, px))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon if large
                                else Qt.ToolButtonStyle.ToolButtonIconOnly)
        arrow = ARROW if self.menu() is not None and not large else 0
        self.setFixedSize(QSize(width, LARGE_HEIGHT) if large else QSize(SMALL + arrow, SMALL))

    def label_width(self) -> int:
        """Platz für die Beschriftung (ohne den Pfeil der Varianten)."""
        return self.width() - 4 - (ARROW if self.menu() is not None else 0)

    def label(self) -> str:
        return wrap(self.text(), self.label_width(), self.fontMetrics())

    def initStyleOption(self, option: QStyleOptionToolButton) -> None:  # Qt-Methodenname
        super().initStyleOption(option)
        if self.large:
            option.text = self.label().replace("&", "&&")


class FoldButton(RibbonButton):
    """Steht für eine eingeklappte Gruppe; der kleine Pfeil unten zeigt es an."""

    def paintEvent(self, event: QPaintEvent) -> None:  # Qt-Methodenname
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.palette().color(QPalette.ColorRole.ButtonText))
        x, y = self.width() / 2, self.height() - 7
        p.drawPolygon(QPolygonF([QPointF(x - 4, y), QPointF(x + 4, y), QPointF(x, y + 4)]))
        p.end()


ARROW = 16
"""Breite des Pfeils an Knöpfen mit Varianten."""


class RibbonGroup(QWidget):
    """Gruppe: Knöpfe nebeneinander, Überschrift darunter.

    Jede Gruppe lässt sich als eigene Werkzeugleiste
    herauslösen und frei anordnen – rechte Maustaste auf die Gruppe oder die
    Überschrift mit der Maus herausziehen.
    """

    detach_requested = Signal(object)
    """Gruppe soll als eigene Werkzeugleiste erscheinen (:class:`RibbonGroup`)."""
    mode_requested = Signal(object, str)
    """Gruppe anders einrichten (Gruppe, Eintrag aus :data:`MODES`)."""
    width_changed = Signal()
    """Platzbedarf hat sich geändert (andere Variante auf dem Knopf)."""

    def __init__(self, caption: str, items: Iterable[Item], name: str = "") -> None:
        super().__init__()
        self._drag_from: QPoint | None = None
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)
        if name:
            self.setObjectName(name)
        self.caption = caption
        self.buttons: list[RibbonButton] = []
        self.folded = False
        self.mode = ""
        self.large_width = LARGE_HEIGHT
        self._widths: dict[bool, int] = {}
        col = self._col = QVBoxLayout(self)
        col.setContentsMargins(2, 0, 2, 0)
        col.setSpacing(0)
        self.content = QWidget()
        """Alle Knöpfe der Gruppe; eingeklappt wandern sie ins Aufklappfenster."""
        self._row = QHBoxLayout(self.content)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(1)
        self._parts: list[tuple[QWidget | None, bool]] = []
        """(Bedienelement, groß?) wie vorgesehen; None = Abstand."""
        for item in items:
            if isinstance(item, Small):
                for part in item.actions:
                    if isinstance(part, QWidget):
                        part.setMaximumHeight(SMALL - 2)
                        self._parts.append((part, False))
                    else:
                        self._parts.append((self._button(part, False), False))
            elif isinstance(item, QAction):
                self._parts.append((self._button(item, True), True))
            elif isinstance(item, Variants):
                self._parts.append((self._variants(item), True))
            else:
                self._parts.append((item, True))
        self._arrange()
        col.addWidget(self.content, 1)
        self.label = QLabel(caption)
        self.label.setObjectName("ribbon_caption")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.label.setToolTip(DETACH_TIP)
        self.label.setCursor(Qt.CursorShape.OpenHandCursor)
        self.label.installEventFilter(self)
        col.addWidget(self.label)
        self.fold_button = self._fold_button()
        self.fold_button.hide()
        col.addWidget(self.fold_button, 0, Qt.AlignmentFlag.AlignTop)
        self.popup = QFrame(self, Qt.WindowType.Popup)
        self.popup.setObjectName("ribbon_popup")
        self.popup.setFrameShape(QFrame.Shape.StyledPanel)
        self._popup_box = QVBoxLayout(self.popup)
        self._popup_box.setContentsMargins(6, 6, 6, 6)

    def _button(self, action: QAction, large: bool) -> RibbonButton:
        b = RibbonButton(action, large)
        self.buttons.append(b)
        return b

    # --- Größe und Einklappen ---------------------------------------------------
    def _fold_button(self) -> FoldButton:
        """Ein Knopf für die ganze Gruppe: Symbol des ersten Befehls und ihr Name."""
        b = FoldButton()
        b.setObjectName("ribbon_fold")
        first = self.buttons[0].defaultAction() if self.buttons else None
        if first is not None:
            b.setIcon(first.icon())
        b.setText(self.caption)
        b.setToolTip(FOLD_TIP.format(name=self.caption))
        b.clicked.connect(self.open_popup)
        return b

    def _arrange(self) -> None:
        """Knöpfe nebeneinander setzen, kleine zu dritt übereinander."""
        row = self._row
        while row.count():  # leeren; die Bedienelemente bleiben am Leben
            item = row.takeAt(0)
            inner = item.layout() if item is not None else None
            while inner is not None and inner.count():
                inner.takeAt(0)
        grid: QGridLayout | None = None
        count = 0
        for part, planned in self._parts:
            large = planned
            if isinstance(part, RibbonButton):
                large = planned if not self.mode else self.mode == "large"
                part.set_large(large, self.large_width)
            if part is None:
                row.addSpacing(6)
            elif large:
                row.addWidget(part, 0, Qt.AlignmentFlag.AlignTop)
            else:
                if grid is None or count == 9 * 3:
                    grid, count = QGridLayout(), 0
                    grid.setSpacing(0)
                    grid.setRowStretch(3, 1)
                    row.addLayout(grid)
                grid.addWidget(part, count % 3, count // 3, Qt.AlignmentFlag.AlignLeft)
                count += 1
                continue
            grid = None
        self.forget_widths()

    def set_mode(self, mode: str) -> None:
        """Gruppe einrichten (:data:`MODES`)."""
        if mode in MODES and mode != self.mode:
            self.mode = mode
            self._arrange()
            self.width_changed.emit()

    def set_large_width(self, width: int) -> None:
        """Gemeinsame Breite aller großen Schaltflächen übernehmen."""
        self.large_width = width
        self.fold_button.set_large(True, width)
        self._arrange()

    def set_folded(self, folded: bool) -> None:
        """Gruppe zu einem Knopf einklappen oder wieder zeigen."""
        if folded == self.folded:
            return
        self.popup.hide()
        self.folded = folded
        if folded:
            self._popup_box.addWidget(self.content)
        else:
            self._col.insertWidget(0, self.content, 1)
        self.content.show()
        self.label.setVisible(not folded)
        self.fold_button.setVisible(folded)

    def width_when(self, folded: bool) -> int:
        """Platzbedarf ausgeklappt oder eingeklappt."""
        if folded not in self._widths:
            now = self.folded
            self.set_folded(folded)
            self._row.invalidate()
            self._col.invalidate()
            self._widths[folded] = self._col.minimumSize().width()
            self.set_folded(now)
        return self._widths[folded]

    def forget_widths(self) -> None:
        self._widths.clear()

    def open_popup(self) -> None:
        """Eingeklappte Gruppe unter ihrem Knopf aufklappen (ganz auf dem Bildschirm)."""
        for b in self.buttons:
            b.removeEventFilter(self)
            b.installEventFilter(self)
        self.popup.adjustSize()
        at = self.fold_button.mapToGlobal(QPoint(0, self.fold_button.height()))
        area = self.screen().availableGeometry()
        size = self.popup.size()
        at.setX(max(area.left(), min(at.x(), area.right() - size.width() + 1)))
        at.setY(max(area.top(), min(at.y(), area.bottom() - size.height() + 1)))
        self.popup.move(at)
        self.popup.show()

    def _popup_release(self, button: QToolButton, event: QMouseEvent) -> bool:
        """Befehl im Aufklappfenster: erst schließen, dann ausführen.

        Sonst läge die Gruppe über dem Fenster, das der Befehl öffnet.
        """
        action = button.defaultAction()
        if (event.button() != Qt.MouseButton.LeftButton or action is None
                or not button.isDown()):
            return False
        button.setDown(False)
        if button.rect().contains(event.position().toPoint()) and action.isEnabled():
            self.popup.hide()
            action.trigger()
        return True

    def _context_menu(self, pos: QPoint) -> None:
        menu = QMenu(self)
        for mode, text in zip(MODES, MODE_TEXTS, strict=True):
            act = menu.addAction(text)
            act.setCheckable(True)
            act.setChecked(mode == self.mode)
            act.triggered.connect(lambda _=False, m=mode: self.mode_requested.emit(self, m))
        menu.addSeparator()
        menu.addAction(DETACH_TEXT, lambda: self.detach_requested.emit(self))
        menu.exec(self.mapToGlobal(pos))

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # Qt-Methodenname
        """Überschrift herausziehen = als Werkzeugleiste lösen; Klicks im Aufklappfenster."""
        if (self.folded and isinstance(obj, QToolButton)
                and event.type() == QEvent.Type.MouseButtonRelease
                and isinstance(event, QMouseEvent) and self._popup_release(obj, event)):
            return True
        if obj is self.label:
            if event.type() == QEvent.Type.MouseButtonPress and isinstance(event, QMouseEvent):
                self._drag_from = event.globalPosition().toPoint()
            elif (event.type() == QEvent.Type.MouseMove and isinstance(event, QMouseEvent)
                  and self._drag_from is not None):
                moved = event.globalPosition().toPoint() - self._drag_from
                if moved.manhattanLength() > 30:
                    self._drag_from = None
                    self.detach_requested.emit(self)
                    return True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self._drag_from = None
        return super().eventFilter(obj, event)

    def _variants(self, v: Variants) -> RibbonButton:
        b = RibbonButton()
        menu = QMenu(v.title, b)
        for a in v.actions:
            menu.addAction(a)
        b.setMenu(menu)
        b.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        b.setDefaultAction(v.actions[0])
        b.setProperty("variants", v.title)
        # Zuletzt benutzte Variante liegt danach oben auf dem Knopf.
        for a in v.actions:
            a.triggered.connect(lambda _=False, act=a, btn=b: self._show_variant(btn, act))
        self.buttons.append(b)
        return b

    def _show_variant(self, button: QToolButton, action: QAction) -> None:
        if self.folded:
            self.popup.hide()
        if button.defaultAction() is not action:
            button.setDefaultAction(action)
            self.forget_widths()
            self.width_changed.emit()

    def actions_shown(self) -> list[QAction]:
        """Alle Befehle der Gruppe (auch die in Varianten-Menüs)."""
        out: list[QAction] = []
        for b in self.buttons:
            menu = b.menu()
            if menu is not None:
                out.extend(a for a in menu.actions() if not a.isSeparator())
            elif b.defaultAction() is not None:
                out.append(b.defaultAction())
        return out


MODE_TEXTS = ("Groß und klein gemischt", "Alle groß mit Beschriftung", "Alle klein")
DETACH_TEXT = "Als eigene Werkzeugleiste lösen"
DETACH_TIP = ("Überschrift mit der Maus herausziehen (oder rechte Maustaste): "
              "Gruppe als eigene Werkzeugleiste, frei verschiebbar")


FOLD_TIP = "{name}: Befehle aufklappen"


class RibbonPage(QScrollArea):
    """Inhalt eines Reiters: Gruppen nebeneinander, passt sich der Breite an."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFixedHeight(BAND_HEIGHT + 14)
        inner = QWidget()
        inner.setMinimumHeight(BAND_HEIGHT)
        self._row = QHBoxLayout(inner)
        self._row.setContentsMargins(4, 2, 4, 0)
        self._row.setSpacing(4)
        self._row.addStretch(1)
        self.setWidget(inner)
        self.groups: list[RibbonGroup] = []
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._fit_timer.timeout.connect(self.fit)

    def folds_for(self, width: int) -> list[bool]:
        """Welche Gruppen eingeklappt sein müssen, damit alles in ``width`` passt."""
        folds = [False] * len(self.groups)
        shown = [i for i, g in enumerate(self.groups) if not g.isHidden()]
        margins = self._row.contentsMargins()
        used = margins.left() + margins.right() + self._row.spacing() * self._row.count()
        used += sum(self.groups[i].width_when(False) for i in shown)
        for k in range(self._row.count()):  # Trennlinien
            item = self._row.itemAt(k)
            widget = item.widget() if item is not None else None
            if widget is not None and not isinstance(widget, RibbonGroup):
                used += widget.sizeHint().width()
        saved = {i: self.groups[i].width_when(False) - self.groups[i].width_when(True)
                 for i in shown}
        for i in reversed(shown):
            if used > width and saved[i] > 0:
                folds[i] = True
                used -= saved[i]
        for i in shown:  # was danach doch noch hineinpasst, bleibt offen
            if folds[i] and used + saved[i] <= width:
                folds[i] = False
                used += saved[i]
        return folds

    def fit(self) -> None:
        """So viele Gruppen einklappen, dass nichts aus dem Fenster ragt."""
        self.setUpdatesEnabled(False)
        try:
            folds = self.folds_for(self.viewport().width())
            for group, folded in zip(self.groups, folds, strict=True):
                group.set_folded(folded)
        finally:
            self.setUpdatesEnabled(True)

    def refit(self) -> None:
        """Nach geänderter Beschriftung neu messen (sobald Qt wieder Zeit hat)."""
        if self.isVisible():
            self._fit_timer.start()

    def resizeEvent(self, event: QResizeEvent) -> None:  # Qt-Methodenname
        super().resizeEvent(event)
        if self.isVisible():
            self.fit()

    def showEvent(self, event: QShowEvent) -> None:  # Qt-Methodenname
        super().showEvent(event)
        self.fit()

    def changeEvent(self, event: QEvent) -> None:  # Qt-Methodenname
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            for group in getattr(self, "groups", []):
                group.forget_widths()
            if hasattr(self, "_fit_timer"):
                self.refit()

    def add_group(self, caption: str, items: Iterable[Item], name: str = "") -> RibbonGroup:
        """Gruppe mit Beschriftung anhängen."""
        group = RibbonGroup(caption, items, name)
        if self.groups:
            line = QFrame()
            line.setFrameShape(QFrame.Shape.VLine)
            line.setFrameShadow(QFrame.Shadow.Sunken)
            self._row.insertWidget(self._row.count() - 1, line)
        self._row.insertWidget(self._row.count() - 1, group)
        self.groups.append(group)
        group.width_changed.connect(self.refit)
        return group

    def add_widget(self, widget: QWidget) -> None:
        """Beliebiges Bedienelement anhängen."""
        self._row.insertWidget(self._row.count() - 1, widget)


class Ribbon(QTabWidget):
    """Menüband: Reiter → :class:`RibbonPage`."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ribbon")
        self.setDocumentMode(True)
        self.setUsesScrollButtons(True)
        self.pages: dict[str, RibbonPage] = {}
        self.setStyleSheet(
            "QTabBar::tab { padding: 5px 16px; }"
            "QTabBar::tab:selected { font-weight: bold; }"
        )

    def add_page(self, key: str, title: str) -> RibbonPage:
        page = RibbonPage()
        page.setObjectName(f"ribbon_{key}")
        self.addTab(page, title)
        self.pages[key] = page
        return page

    def index_of(self, key: str) -> int:
        return self.indexOf(self.pages[key])

    def key_at(self, index: int) -> str:
        widget = self.widget(index)
        return next((k for k, p in self.pages.items() if p is widget), "")

    def set_quick_actions(self, actions: Iterable[QAction | None],
                          corner: Qt.Corner = Qt.Corner.TopLeftCorner) -> QWidget:
        """Immer sichtbare kleine Knöpfe links bzw. rechts neben den Reitern."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(4, 0, 8, 0)
        row.setSpacing(0)
        for action in actions:
            if action is None:
                row.addSpacing(6)
                continue
            row.addWidget(RibbonButton(action, large=False))
        self.setCornerWidget(box, corner)
        return box

    def all_groups(self) -> list[RibbonGroup]:
        return [g for page in self.pages.values() for g in page.groups]

    def all_actions(self) -> list[QAction]:
        """Jeder Befehl, der irgendwo im Band zu erreichen ist."""
        return [a for g in self.all_groups() for a in g.actions_shown()]

    def equalize(self) -> None:
        """Allen großen Schaltflächen dieselbe Breite geben: das breiteste Wort passt."""
        metrics = self.fontMetrics()
        widest = 0
        for group in self.all_groups():
            texts = [(a.text(), ARROW if b.menu() is not None else 0) for b in group.buttons
                     for a in (b.menu().actions() if b.menu() is not None else b.actions())]
            for text, extra in [*texts, (group.caption, 0)]:
                for line in wrap(text, 0, metrics).split("\n"):
                    widest = max(widest, metrics.horizontalAdvance(line) + extra)
        for group in self.all_groups():
            group.set_large_width(widest + 6)
        for page in self.pages.values():
            page.refit()
