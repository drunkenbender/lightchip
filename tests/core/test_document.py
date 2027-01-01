"""M1.2: Dokument mit Ebenen, Undo/Redo und Signal."""

import pytest

from lightchip.core.document import Document, Layer
from lightchip.core.entities import Circle, Line
from lightchip.core.vec import Vec2


def line(id: str) -> Line:
    return Line(id, "L1", Vec2(0, 0), Vec2(10, 0))


def test_add_add_remove_undo_redo() -> None:
    doc = Document()
    start = doc.state
    doc.add(line("a"))
    doc.add(line("b"))
    doc.remove(["a"])
    assert [e.id for e in doc.entities] == ["b"]
    for _ in range(3):
        doc.undo()
    assert doc.entities == ()
    assert doc.state == start  # exakt der Ausgangszustand
    doc.redo()
    assert [e.id for e in doc.entities] == ["a"]
    doc.redo()
    doc.redo()
    assert [e.id for e in doc.entities] == ["b"]


def test_changed_signal_fires() -> None:
    doc = Document()
    calls: list[int] = []
    doc.changed.connect(lambda: calls.append(1))
    doc.add(line("a"))
    doc.undo()
    doc.redo()
    assert len(calls) == 3


def test_new_change_clears_redo() -> None:
    doc = Document()
    doc.add(line("a"))
    doc.undo()
    doc.add(line("b"))
    assert not doc.can_redo()


def test_replace_keeps_position_and_id() -> None:
    doc = Document()
    for i in "abc":
        doc.add(line(i))
    new = Line("b", "L1", Vec2(1, 1), Vec2(2, 2))
    doc.replace(["b"], [new])
    assert [e.id for e in doc.entities] == ["a", "b", "c"]
    assert doc.find("b") == new
    doc.undo()
    assert doc.find("b") == line("b")


def test_errors() -> None:
    doc = Document()
    doc.add(line("a"))
    with pytest.raises(ValueError):
        doc.add(line("a"))
    with pytest.raises(KeyError):
        doc.remove(["x"])
    with pytest.raises(KeyError):
        doc.find("x")
    with pytest.raises(ValueError):
        doc.add(Line("z", "unbekannt", Vec2(0, 0), Vec2(1, 0)))


def test_transaction_is_one_undo_step() -> None:
    doc = Document()
    with doc.transaction("Mehrere"):
        doc.add(line("a"))
        doc.add(Circle("c", "L1", Vec2(0, 0), 5))
    assert doc.undo_name() == "Mehrere"
    doc.undo()
    assert doc.entities == ()


def test_transaction_rolls_back_on_error() -> None:
    doc = Document()
    with pytest.raises(ValueError), doc.transaction("Fehler"):
        doc.add(line("a"))
        doc.add(line("a"))
    assert doc.entities == ()
    assert not doc.can_undo()


def test_layers_undoable() -> None:
    doc = Document()
    doc.add_layer(Layer("L3", "Bohrungen"))
    doc.rename_layer("L3", "Löcher")
    assert doc.layer("L3").name == "Löcher"
    doc.undo()
    assert doc.layer("L3").name == "Bohrungen"
    doc.undo()
    with pytest.raises(KeyError):
        doc.layer("L3")


def test_cannot_remove_layer_with_entities() -> None:
    doc = Document()
    doc.add(line("a"))
    with pytest.raises(ValueError):
        doc.remove_layer("L1")


def test_groups_follow_changes_and_undo():
    from lightchip.core.document import Document
    from lightchip.core.entities import Line
    from lightchip.core.textitem import TextItem
    from lightchip.core.vec import Vec2

    doc = Document()
    for k in range(4):
        doc.add(Line(f"e{k}", "L1", Vec2(k, 0), Vec2(k, 5)))
    g = doc.group(["e0", "e1"])
    assert doc.with_groups(["e1"]) == {"e0", "e1"} and doc.group_of("e3") is None
    doc.set_text(TextItem(g, "Hallo"))
    # neues Teilstück eines Mitglieds gehört dazu
    doc.replace(["e0"], [Line("e0", "L1", Vec2(0, 0), Vec2(0, 1)),
                         Line("neu", "L1", Vec2(0, 2), Vec2(0, 5))])
    assert set(doc.group_members(g)) == {"e0", "e1", "neu"}
    doc.group(["e1", "e2"])  # wechselt die Gruppe
    assert set(doc.group_members(g)) == {"e0", "neu"}
    doc.remove(["e0", "neu"])
    assert doc.group_members(g) == () and doc.state.texts == ()
    doc.undo()
    assert doc.text_of("neu").text == "Hallo"
    assert doc.ungroup(["e1"]) == 1 and doc.group_of("e2") is None


def test_groups_and_texts_are_saved(tmp_path):
    from lightchip.core.entities import Line
    from lightchip.core.textitem import TextItem
    from lightchip.core.vec import Vec2
    from lightchip.io.project_file import Project, dumps, load_project, save_project

    project = Project()
    doc = project.document
    doc.add(Line("a", "L1", Vec2(0, 0), Vec2(9, 0)))
    doc.add(Line("b", "L1", Vec2(0, 1), Vec2(9, 1)))
    g = doc.group(["b", "a"])
    item = TextItem(g, "Ä\nB", "DejaVu Sans", True, False, 8.0, 0.9, 0.5, 1.5, 30.0, "center",
                    0.0, Vec2(1, 2), Line("p", "L1", Vec2(0, 0), Vec2(50, 0)))
    doc.set_text(item)
    path = tmp_path / "t.lightchip"
    save_project(path, project)
    again = load_project(path)
    assert again.document.state.groups == ((g, ("b", "a")),)
    assert again.document.text_of("a") == item
    assert dumps(again) == dumps(project)
