"""Alte Installation „nur für mich“: nur vorhandene fremde Ordner, nie die eigene."""

from pathlib import Path

from lightchip.old_install import old_uninstallers, remove_old_install


def test_only_other_existing_installs(tmp_path: Path) -> None:
    own, old = tmp_path / "Program Files", tmp_path / "Programs"
    for folder in (own, old):
        folder.mkdir()
        (folder / "unins000.exe").write_text("")
    commands = [f'"{old / "unins000.exe"}"', f'"{own / "unins000.exe"}"',
                f'"{tmp_path / "weg" / "unins000.exe"}"']
    assert old_uninstallers(commands, own) == [old / "unins000.exe"]


def test_source_checkout_never_uninstalls() -> None:
    assert remove_old_install() == 0
