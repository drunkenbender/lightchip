"""M0.2: Hauptfenster."""

from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QDockWidget
from pytestqt.qtbot import QtBot

from lightchip.ui import texts
from lightchip.ui.main_window import MainWindow


def make_settings(tmp_path: Path) -> QSettings:
    return QSettings(str(tmp_path / "einstellungen.ini"), QSettings.Format.IniFormat)


def test_window_opens_with_pages_and_ribbon(qtbot: QtBot, tmp_path: Path) -> None:
    window = MainWindow(make_settings(tmp_path))
    qtbot.addWidget(window)
    window.show()
    assert window.isVisible()
    assert window.tabs.count() == 7
    assert window.tabs.tabText(0) == "Projekt && Rohteil"
    assert window.tabs.tabText(5) == "G-Code ausgeben"
    assert window.tabs.tabText(6) == texts.PAGE_BACKSTAGE
    assert texts.WINDOW_TITLE in window.windowTitle()
    assert len(window.findChildren(QDockWidget)) == 2
    assert window.statusBar().currentMessage() == texts.STATUS_READY


def test_geometry_is_saved_and_restored(qtbot: QtBot, tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    first = MainWindow(settings)
    qtbot.addWidget(first)
    first.show()
    # Größe innerhalb des Test-Bildschirms (1920×1080) und über der Mindestgröße,
    # die je nach System-Schrift unterschiedlich ausfällt.
    first.resize(1500, 820)
    saved = first.size()
    assert saved.width() > 1000  # Größe wurde wirklich geändert (Standard 1440×900)
    first.close()  # speichert in closeEvent

    second = MainWindow(make_settings(tmp_path))
    qtbot.addWidget(second)
    second.show()
    assert second.size() == saved


def test_classic_menu_bar_hidden_but_keys_work(qtbot: QtBot, tmp_path: Path) -> None:
    """Oben keine zweite Leiste „Datei, Bearbeiten …“, alles im Menüband."""
    window = MainWindow(make_settings(tmp_path), data_dir=tmp_path / "daten")
    qtbot.addWidget(window)
    window.show()
    window.ask_before_close = False
    assert window.classic_menu.isHidden()
    for action in (window.save_action, window.undo_action, window.delete_action,
                   window.select_all_action):
        assert window in action.associatedObjects()  # Tasten wirken ohne Menü
    edit = window.ribbon.pages["edit"]
    assert window.select_all_action in [a for g in edit.groups for a in g.actions_shown()]
