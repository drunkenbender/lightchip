"""Neue Version: Antwort von GitHub, Prüfung der Datei, gesperrtes Setup."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

from lightchip import update
from lightchip.update import LockedSetup, Release, UpdateError, is_newer, parse_release, setup_from

ROOT = Path(__file__).resolve().parents[1]


def package(version: str = "9.9.9", content: bytes = b"MZ setup") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr(f"Lightchip-{version}-Setup.exe", content)
    return out.getvalue()


def answer(data: bytes = b"x", tag: str = "v9.9.9", **asset: object) -> dict[str, object]:
    return {"tag_name": tag, "draft": False, "prerelease": False, "assets": [{
        "name": update.PACKAGE, "size": len(data),
        "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
        "browser_download_url":
            f"https://github.com/{update.REPO}/releases/download/{tag}/{update.PACKAGE}",
        **asset}]}


def read(data: dict[str, object]) -> Release:
    return parse_release(json.dumps(data).encode())


def test_good_release_gives_setup() -> None:
    data = package()
    release = read(answer(data))
    assert release.version == "9.9.9"
    assert setup_from(data, release) == b"MZ setup"


@pytest.mark.parametrize("bad", [
    b"", b"<html>", b"[]", b"{}", b'{"message": "API rate limit exceeded"}',
    json.dumps(answer(tag="testversion")).encode(),
    json.dumps({**answer(), "prerelease": True}).encode(),
])
def test_other_answers_are_refused(bad: bytes) -> None:
    with pytest.raises(UpdateError):
        parse_release(bad)


@pytest.mark.parametrize("asset", [
    {"digest": None}, {"digest": "md5:1"}, {"size": 0}, {"size": update.MAX_PACKAGE + 1},
    {"browser_download_url": "https://example.com/Lightchip-Windows.zip"},
    {"name": "anders.zip"},
])
def test_incomplete_package_leaves_only_the_link(asset: dict[str, object]) -> None:
    assert read(answer(**asset)).package is None


def test_damaged_or_wrong_file_is_refused() -> None:
    data = package()
    release = read(answer(data))
    for wrong in (data[:-1], data[:-1] + b"!", b""):
        with pytest.raises(UpdateError):
            setup_from(wrong, release)
    for content in (package("9.9.8"), b"keine ZIP"):  # Prüfsumme stimmt, Inhalt nicht
        with pytest.raises(UpdateError):
            setup_from(content, read(answer(content)))


def test_only_higher_numbers_are_newer() -> None:
    assert is_newer("0.10.0", "0.9.34")
    assert is_newer("1.0.0", "0.99.99")
    assert not is_newer("0.9.34", "0.9.34")
    assert not is_newer("0.9.9", "0.9.34")


def test_setup_is_locked_until_discarded() -> None:
    setup = LockedSetup(b"MZ setup", "9.9.9")
    assert setup.path.read_bytes() == b"MZ setup"
    if sys.platform == "win32":
        with pytest.raises(OSError):
            setup.path.write_bytes(b"anders")
        with pytest.raises(OSError):
            setup.path.unlink()
        with pytest.raises(OSError):
            setup.path.rename(setup.path.with_name("weg.exe"))
        with pytest.raises(OSError):
            setup.path.parent.rename(setup.path.parent.with_name("lightchip-update-weg"))
        update.remove_leftovers()  # fasst ein laufendes Setup nicht an
        assert setup.path.exists()
    setup.discard()
    assert not setup.path.parent.exists()


def test_exchanged_setup_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    original = update._open_locked

    def exchanged(path: Path) -> int:
        path.write_bytes(b"fremd")
        return original(path)

    monkeypatch.setattr(update, "_open_locked", exchanged)
    with pytest.raises(UpdateError):
        LockedSetup(b"MZ setup", "9.9.9")


def test_names_agree_with_installer_and_release() -> None:
    script = (ROOT / "packaging/windows/lightchip.iss").read_text(encoding="utf-8")
    assert f"CheckForMutexes('{update.RUNNING_MUTEX}')" in script
    assert f"CreateMutex('{update.READY_MUTEX}' + UpdateToken)" in script
    assert "{param:lightchipupdate}" in script
    release = (ROOT / "packaging/release.sh").read_text(encoding="utf-8")
    assert update.PACKAGE in release and "Lightchip-$VERSION-Setup.exe" in release
