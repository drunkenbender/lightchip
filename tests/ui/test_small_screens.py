"""0.9.29: Lesbarkeit auf kleinen Bildschirmen (Menüband, Fenster, Eingabezeile)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QToolButton
from pytestqt.qtbot import QtBot

from lightchip.ui import texts
from lightchip.ui.app import install_german
from lightchip.ui.dialogs import machine_dialog
from lightchip.ui.dialogs.machine_dialog import MachineDialog
from lightchip.ui.draw_page import PromptEdit
from lightchip.ui.main_window import MainWindow
from lightchip.ui.ribbon import RibbonGroup


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> Iterator[MainWindow]:
    settings = QSettings(str(tmp_path / "e.ini"), QSettings.Format.IniFormat)
    w = MainWindow(settings, data_dir=tmp_path / "daten")
    qtbot.addWidget(w)
    w.show()
    qtbot.waitExposed(w)
    w.ask_before_close = False
    yield w


def show(window: MainWindow, key: str, width: int) -> None:
    window.ribbon.setCurrentIndex(window.ribbon.index_of(key))
    window.resize(width, 700)
    QApplication.processEvents()


def laptop(window: MainWindow, width: int) -> int:
    """Fensterbreite, bei sehr breiter Ersatzschrift (Windows-CI) entsprechend größer.

    Große Schaltflächen sind mit üblicher Schrift um 85 px breit; bis 130 px gilt
    die Breite unverändert.
    """
    large = max(b.width() for g in window.ribbon.all_groups() for b in g.buttons)
    return width if large <= 130 else width * large // 85


def group(window: MainWindow, name: str) -> RibbonGroup:
    return next(g for g in window.ribbon.all_groups() if g.objectName() == name)


@pytest.mark.parametrize("key", ["project", "geometry", "edit", "view", "nc", "sim"])
def test_ribbon_never_scrolls_on_a_laptop(window: MainWindow, key: str) -> None:
    show(window, key, laptop(window, 1280))
    page = window.ribbon.pages[key]
    assert page.horizontalScrollBar().maximum() == 0
    before = {a.text() for g in page.groups for a in g.actions_shown()}
    show(window, key, 4000)
    assert {a.text() for g in page.groups for a in g.actions_shown()} == before


def test_folding_never_changes_button_sizes(window: MainWindow) -> None:
    page = window.ribbon.pages["edit"]
    sizes = {b: b.size() for g in page.groups for b in g.buttons}
    show(window, "edit", laptop(window, 1000))
    assert any(g.folded for g in page.groups)
    assert page.horizontalScrollBar().maximum() == 0
    assert all(b.size() == size for b, size in sizes.items())
    show(window, "edit", 4000)
    assert not any(g.folded for g in page.groups)
    assert all(b.size() == size and b.isVisible() for b, size in sizes.items())


def test_folded_group_runs_command_and_closes(window: MainWindow, qtbot: QtBot) -> None:
    show(window, "edit", 1000)
    g = group(window, "grp_area")
    assert g.folded and g.fold_button.isVisible()
    qtbot.mouseClick(g.fold_button, Qt.MouseButton.LeftButton)
    assert g.popup.isVisible()
    union = window.draw_page.tool_actions["union"]
    button = next(b for b in g.buttons if b.defaultAction() is union)
    count: list[bool] = []
    union.triggered.connect(lambda: count.append(g.popup.isVisible()))
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert count == [False]  # genau einmal, und das Aufklappfenster ist schon zu
    window.draw_page.escape()


def test_detached_group_leaves_room(window: MainWindow) -> None:
    show(window, "edit", 1900)
    page = window.ribbon.pages["edit"]
    # knapp zu schmal für alle Gruppen, gleich welche Schrift der Rechner hat
    width = next(w for w in range(6000, 0, -10) if any(page.folds_for(w)))
    window.detach_group(group(window, "grp_break"))
    assert not any(page.folds_for(width))  # ohne die gelöste Gruppe passt alles
    window.attach_group("grp_break")
    assert any(page.folds_for(width))


def test_machine_dialog_fits_small_screen(window: MainWindow, qtbot: QtBot,
                                          monkeypatch: pytest.MonkeyPatch) -> None:
    height = window.screen().availableGeometry().height()
    monkeypatch.setattr(machine_dialog, "FRAME", height - 640)  # tut so, als wären 640 px frei
    dlg = MachineDialog(window.store.machines["haase_al1290"], window)
    qtbot.addWidget(dlg)
    dlg.show()
    box = dlg.findChild(QDialogButtonBox)
    assert box is not None
    assert dlg.height() <= 640 and box.geometry().bottom() < dlg.height()
    assert dlg.fields_area.verticalScrollBar().maximum() > 0
    assert dlg.fields_area.horizontalScrollBar().maximum() == 0


def test_prompt_is_never_cut(window: MainWindow) -> None:
    field = window.draw_page.input
    assert isinstance(field, PromptEdit)
    field.setMaximumWidth(330)
    field.setFixedWidth(330)
    field.set_prompt("Elemente anklicken, fertig: rechte Maustaste, oder Esc", "  (Beispiel)")
    assert "Beispiel" not in field.placeholderText() and field.property("tight")
    field.setText("5")
    assert not field.property("tight")  # getippte Zahlen groß
    field.clear()
    assert "<" not in texts.P_GATHER


def test_properties_can_be_switched_in_the_ribbon(window: MainWindow) -> None:
    action = window.dock_properties.toggleViewAction()
    assert any(isinstance(b, QToolButton) and b.defaultAction() is action
               for b in group(window, "grp_pm").buttons)
    assert action.text() == texts.ACT_PROPERTIES


def test_standard_buttons_are_german(qtbot: QtBot) -> None:
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    assert install_german(app)
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    qtbot.addWidget(box)
    assert box.button(QDialogButtonBox.StandardButton.Cancel).text() == "Abbrechen"
