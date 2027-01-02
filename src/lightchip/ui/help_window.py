"""Hilfe: die Bedienungsanleitung in einem eigenen Fenster, ohne Internet.

Text und Bilder sind dieselben wie auf GitHub (``docs/BEDIENUNG.md``). Die
Pakete bringen sie unter ``data/anleitung`` mit, im Quellordner liegen sie
unter ``docs``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import (
    QImage,
    QResizeEvent,
    QTextBlock,
    QTextCursor,
    QTextDocument,
    QTextLength,
    QTextTable,
)
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QTextBrowser,
    QWidget,
)

from lightchip.cam.datafiles import default_data_dir
from lightchip.ui import texts

MANUAL = "BEDIENUNG.md"


def manual_path() -> Path | None:
    """Anleitung im Programmordner bzw. im Quellordner; None = nicht vorhanden."""
    data = default_data_dir()
    for folder in (data / "anleitung", data.parents[2] / "docs"):
        if (folder / MANUAL).is_file():
            return folder / MANUAL
    return None


class ManualView(QTextBrowser):
    """Text der Anleitung; Bilder passen sich der Breite an."""

    MARGIN = 24
    INDENT = 44
    """Platz für Bilder, die in einer Aufzählung eingerückt stehen."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("manual_view")
        self.setOpenLinks(False)
        # Feste Textbreite: nichts läuft seitlich hinaus, nichts springt beim Umbruch
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.document().setDocumentMargin(self.MARGIN)
        self._path: Path | None = None
        self._width = 0
        self._images: dict[str, QImage] = {}
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._fit)

    def show_manual(self, path: Path) -> None:
        self._path = path
        self._width = self._room()
        self.setMarkdown(path.read_text(encoding="utf-8"))
        cursor = QTextCursor(self.document())
        cursor.beginEditBlock()
        for frame in self.document().rootFrame().childFrames():
            if isinstance(frame, QTextTable):
                fmt = frame.format()
                fmt.setCellPadding(5)
                fmt.setCellSpacing(0)
                fmt.setBorder(1)
                fmt.setBorderCollapse(True)
                fmt.setBorderBrush(self.palette().mid())
                fmt.setWidth(QTextLength(QTextLength.Type.PercentageLength, 100))
                fmt.setBottomMargin(10)
                frame.setFormat(fmt)
        cursor.endEditBlock()

    def headings(self) -> list[tuple[int, str, int]]:
        """Überschriften: Ebene, Text, Blocknummer."""
        out = []
        block = self.document().begin()
        while block.isValid():
            level = block.blockFormat().headingLevel()
            if level:
                out.append((level, block.text(), block.blockNumber()))
            block = block.next()
        return out

    def _top(self, block: QTextBlock) -> int:
        return int(self.document().documentLayout().blockBoundingRect(block).top())

    def go_to(self, number: int) -> None:
        """Abschnitt an den oberen Rand holen."""
        top = self._top(self.document().findBlockByNumber(number))
        self.verticalScrollBar().setValue(max(top - 8, 0))

    def block_at_top(self) -> int:
        """Nummer des Absatzes am oberen Rand."""
        # Nach der Höhe suchen: cursorForPosition liefert direkt nach einem großen
        # Sprung noch die alte Stelle.
        y = self.verticalScrollBar().value() + 14
        low, high = 0, self.document().blockCount() - 1
        while low < high:
            mid = (low + high + 1) // 2
            if self._top(self.document().findBlockByNumber(mid)) <= y:
                low = mid
            else:
                high = mid - 1
        return low

    # --- Bilder ---------------------------------------------------------------
    def _room(self) -> int:
        return max(self.viewport().width() - 2 * self.MARGIN - self.INDENT, 200)

    def loadResource(self, kind: int, name: QUrl | str) -> Any:  # Qt-Methodenname
        if kind != int(QTextDocument.ResourceType.ImageResource.value) or self._path is None:
            return None
        key = name if isinstance(name, str) else name.toString()
        if key not in self._images:
            self._images[key] = QImage(str(self._path.parent / key))
        image = self._images[key]
        if image.isNull():
            return None
        # Die Bilder sind doppelt so fein aufgenommen, wie sie gezeigt werden.
        ratio = self.devicePixelRatioF()
        width = round(min(image.width() / 2, self._room()) * ratio)
        small = image.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)
        small.setDevicePixelRatio(ratio)
        return small

    def resizeEvent(self, event: QResizeEvent) -> None:  # Qt-Methodenname
        super().resizeEvent(event)
        if self._path is not None and self._room() != self._width:
            self._timer.start()

    def _fit(self) -> None:
        """Nach dem Ändern der Fensterbreite: Bilder neu einpassen, Stelle behalten."""
        if self._path is None or self._room() == self._width:
            return
        number = self.block_at_top()
        self.show_manual(self._path)
        self.go_to(number)


class HelpWindow(QDialog):
    """Anleitung: links die Kapitel, rechts der Text. Bleibt neben dem Programm offen."""

    def __init__(self, path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(texts.HELP_TITLE)
        self.setWindowFlag(Qt.WindowType.WindowMinMaxButtonsHint, True)
        self.chapters = QListWidget()
        self.chapters.setObjectName("help_chapters")
        self.view = ManualView()
        split = QSplitter()
        split.addWidget(self.chapters)
        split.addWidget(self.view)
        split.setStretchFactor(1, 1)
        split.setSizes([230, 870])
        layout = QHBoxLayout(self)
        layout.addWidget(split)
        room = self.screen().availableGeometry()
        self.resize(min(1120, room.width() - 40), min(860, room.height() - 60))
        self.view.show_manual(path)
        for level, title, number in self.view.headings():
            if level == 1:
                continue
            item = QListWidgetItem("    " * (level - 2) + title)
            item.setData(Qt.ItemDataRole.UserRole, number)
            self.chapters.addItem(item)
        self.chapters.itemClicked.connect(self._chosen)
        self.chapters.itemActivated.connect(self._chosen)
        self.view.verticalScrollBar().valueChanged.connect(self._mark)

    def _chosen(self, item: QListWidgetItem) -> None:
        self.view.go_to(int(item.data(Qt.ItemDataRole.UserRole)))
        self.chapters.setCurrentItem(item)  # am Textende steht das Kapitel nicht ganz oben

    def _mark(self) -> None:
        """Kapitel markieren, das gerade zu lesen ist."""
        number = self.view.block_at_top()
        row = -1
        for i in range(self.chapters.count()):
            if int(self.chapters.item(i).data(Qt.ItemDataRole.UserRole)) <= number:
                row = i
        self.chapters.setCurrentRow(row)
