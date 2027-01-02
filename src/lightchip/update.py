"""Neue Version von GitHub: erkennen, prüfen, unter Windows das Setup starten.

Hier steht alles ohne Qt; Netz und Fenster sind in :mod:`lightchip.ui.updater`.

Was die Prüfung sagt: Die Datei ist genau die, die GitHub zu dieser Version
anzeigt, also vollständig und unterwegs nicht verändert. Sie sagt nicht, wer sie
dort abgelegt hat; dafür bräuchte es eine Signatur mit eigenem Zertifikat.

Das Setup fordert Administratorrechte an. Damit niemand die Datei zwischen Prüfung
und Start austauscht, ist sie ab der Prüfung gegen Ändern, Löschen und Umbenennen
gesperrt (:class:`LockedSetup`). Das Setup sperrt sich als Erstes selbst und meldet
das über einen benannten Mutex; erst danach beendet sich Lightchip und gibt seine
Sperre frei. Gegenstück: ``InitializeSetup`` in ``packaging/windows/lightchip.iss``.
Das gestartete Setup gehört zur neuen Version, ältere Versionen starten es: Der
Parameter ``/LIGHTCHIPUPDATE`` und die Mutex-Namen müssen deshalb gleich bleiben.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO = "drunkenbender/lightchip"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
"""Neueste freigegebene Version; Vorab-Versionen („testversion“) liefert GitHub hier nicht."""
PACKAGE = "Lightchip-Windows.zip"
MAX_ANSWER = 2_000_000
MAX_PACKAGE = 500_000_000
RUNNING_MUTEX = "Lightchip-laeuft"
READY_MUTEX = "Lightchip-Update-"
_FOLDER = "lightchip-update-"


class UpdateError(Exception):
    """Antwort oder Datei passt nicht; es wird nichts installiert."""


@dataclass(frozen=True)
class Package:
    """Windows-Paket einer Version, so wie GitHub es beschreibt."""

    url: str
    size: int
    sha256: str


@dataclass(frozen=True)
class Release:
    version: str
    package: Package | None

    @property
    def page(self) -> str:
        return f"https://github.com/{REPO}/releases/tag/v{self.version}"

    @property
    def changes(self) -> str:
        return f"https://github.com/{REPO}/blob/v{self.version}/CHANGELOG.md"


def parse_release(answer: bytes) -> Release:
    """Antwort von GitHub lesen; :class:`UpdateError`, wenn sie nicht passt."""
    try:
        data = json.loads(answer)
        tag = str(data["tag_name"])
        assets = list(data["assets"])
        draft = bool(data["draft"] or data["prerelease"])
        package = next((_package(a, tag) for a in assets if a["name"] == PACKAGE), None)
    except (ValueError, KeyError, TypeError) as error:
        raise UpdateError("unverständliche Antwort") from error
    if draft or not re.fullmatch(r"v\d{1,6}\.\d{1,6}\.\d{1,6}", tag, re.ASCII):
        raise UpdateError("keine freigegebene Version")
    return Release(tag[1:], package)


def _package(asset: dict[str, object], tag: str) -> Package | None:
    """None, wenn Adresse, Größe oder Prüfsumme fehlt: dann bleibt nur der Link."""
    url, size = asset.get("browser_download_url"), asset.get("size")
    digest = re.fullmatch(r"sha256:([0-9a-f]{64})", str(asset.get("digest")))
    if (url != f"https://github.com/{REPO}/releases/download/{tag}/{PACKAGE}"
            or not isinstance(size, int) or not 0 < size <= MAX_PACKAGE or digest is None):
        return None
    return Package(str(url), size, digest[1])


def is_newer(version: str, installed: str) -> bool:
    def numbers(text: str) -> tuple[int, ...]:
        return tuple(int(n) for n in text.split("."))

    return numbers(version) > numbers(installed)


def setup_from(data: bytes, release: Release) -> bytes:
    """Heruntergeladene ZIP prüfen und das Setup herausholen, alles im Speicher."""
    package = release.package
    if (package is None or len(data) != package.size
            or hashlib.sha256(data).hexdigest() != package.sha256):
        raise UpdateError("Prüfsumme stimmt nicht")
    name = f"Lightchip-{release.version}-Setup.exe"
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if archive.getinfo(name).file_size > MAX_PACKAGE:
                raise UpdateError("Setup zu groß")
            return archive.read(name)
    except (KeyError, zipfile.BadZipFile) as error:
        raise UpdateError("Setup fehlt im Paket") from error


class LockedSetup:
    """Setup in einem eigenen neuen Ordner, gegen Austauschen gesperrt."""

    def __init__(self, content: bytes, version: str) -> None:
        # Echter Pfad: eine umgebogene Verknüpfung auf dem Weg dorthin zählt nicht mehr
        folder = Path(tempfile.mkdtemp(prefix=_FOLDER)).resolve()
        self.path = folder / f"Lightchip-{version}-Setup.exe"
        self._fd = -1
        try:
            self.path.write_bytes(content)
            # Zwischen Schreiben und Sperren ist eine Lücke: danach noch einmal prüfen
            self._fd = _open_locked(self.path)
            with os.fdopen(os.dup(self._fd), "rb") as file:
                same = hashlib.file_digest(file, "sha256").digest()
            if same != hashlib.sha256(content).digest():
                raise UpdateError("Setup wurde verändert")
        except BaseException:
            self.discard()
            raise

    def discard(self) -> None:
        """Sperre lösen und Ordner löschen."""
        if self._fd >= 0:
            os.close(self._fd)
            self._fd = -1
        shutil.rmtree(self.path.parent, ignore_errors=True)


class SetupRun:
    """Gestartetes Setup. Es fragt selbst nach Administratorrechten."""

    def __init__(self, setup: LockedSetup, mode: str) -> None:
        self.setup = setup  # hält die Sperre
        self._token = secrets.token_hex(8)
        # Kindprozesse dürfen sich nicht für einen Teil dieses Programms halten (PyInstaller)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))}
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        self.process = subprocess.Popen(
            [str(setup.path), "/SP-", "/SILENT", "/NORESTART", f"/{mode}",
             f"/LIGHTCHIPUPDATE={self._token}"],
            env=env, cwd=setup.path.parent)

    def ready(self) -> bool:
        """Hat das Setup sich selbst gesperrt? Dann darf Lightchip sich beenden."""
        return _mutex_exists(READY_MUTEX + self._token)

    def ended(self) -> bool:
        return self.process.poll() is not None


def remove_leftovers() -> None:
    """Setups früherer Aktualisierungen löschen; ein noch laufendes ist gesperrt und bleibt."""
    for folder in Path(tempfile.gettempdir()).glob(f"{_FOLDER}*"):
        shutil.rmtree(folder, ignore_errors=True)


def _open_locked(path: Path) -> int:
    """Zum Lesen öffnen; unter Windows kann niemand die Datei ändern, solange sie offen ist."""
    if sys.platform != "win32":
        return os.open(path, os.O_RDONLY)
    import ctypes
    import msvcrt
    from ctypes import wintypes

    generic_read, share_read, open_existing = 0x80000000, 0x1, 3
    create = ctypes.WinDLL("kernel32", use_last_error=True).CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    handle = create(str(path), generic_read, share_read, None, open_existing, 0, None)
    if handle is None or handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)


def announce_running() -> None:
    """Das Setup wartet, solange ein Lightchip offen ist. Gilt bis zum Programmende."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    class Attributes(ctypes.Structure):
        _fields_ = (("length", wintypes.DWORD), ("descriptor", ctypes.c_void_p),
                    ("inherit", wintypes.BOOL))

    # Auch ein Setup, das unter einem anderen Administratorkonto läuft, darf nachsehen.
    sddl = "D:(A;;GA;;;OW)(A;;0x00100000;;;WD)"
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    convert = advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
                        ctypes.c_void_p]
    attributes = Attributes(ctypes.sizeof(Attributes), None, False)
    descriptor = ctypes.c_void_p()
    if convert(sddl, 1, ctypes.byref(descriptor), None):
        attributes.descriptor = descriptor
    create = ctypes.WinDLL("kernel32", use_last_error=True).CreateMutexW
    create.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    create(ctypes.byref(attributes), False, RUNNING_MUTEX)  # Windows gibt ihn am Ende frei


def _mutex_exists(name: str) -> bool:
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    synchronize, access_denied = 0x00100000, 5
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.OpenMutexW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenMutexW(synchronize, False, name)
    if handle:
        kernel32.CloseHandle(handle)
        return True
    return ctypes.get_last_error() == access_denied  # da, aber einem anderen Konto
