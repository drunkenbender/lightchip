"""Windows: ältere Installation „nur für mich“ entfernen.

Das Setup für alle Benutzer läuft mit Administratorrechten. Der Pfad des alten
Deinstallierers steht aber in der Registry des Benutzers, und die kann jedes
Programm dieses Benutzers ändern. Deshalb startet ihn nicht das Setup, sondern
Lightchip selbst, als der angemeldete Benutzer und ohne erhöhte Rechte: am Ende
des Setups (``--alte-version-entfernen``) und bei jedem normalen Start.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

_UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
IDS = (
    "{6B1D2E57-4C1E-4E1F-9B6A-0A3F5D2C8E11}_is1",  # OpenMill, bis 0.9.31
    "{C0E3B7A4-52D9-4F6E-8A1B-7D94E26F3C58}_is1",  # Lightchip
)
SILENT = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")


def old_uninstallers(commands: list[str], own_folder: Path) -> list[Path]:
    """Vorhandene Deinstallierer außer dem der laufenden Installation."""
    out = []
    for command in commands:
        exe = Path(command.strip().strip('"'))
        if exe.is_file() and exe.parent.resolve() != own_folder.resolve():
            out.append(exe)
    return out


def remove_old_install(wait: bool = False) -> int:
    """Alte Installationen dieses Benutzers still entfernen; liefert ihre Anzahl."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return 0
    folder = Path(sys.executable).parent
    if not _for_all_users(folder) or _elevated():
        return 0
    found = old_uninstallers(_user_commands(), folder)
    for exe in found:
        try:
            process = subprocess.Popen([str(exe), *SILENT])
            if wait:
                process.wait(timeout=120)
                for _ in range(120):  # arbeitet aus einer Kopie weiter
                    if not exe.exists():
                        break
                    time.sleep(0.25)
        except (OSError, subprocess.TimeoutExpired):
            continue  # beim nächsten Start noch einmal
    return len(found)


def install_mode() -> str | None:
    """Art der Installation als Setup-Parameter: ``ALLUSERS``, ``CURRENTUSER`` oder None."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    import winreg

    folder = Path(sys.executable).parent
    if _for_all_users(folder):
        return "ALLUSERS"
    return "CURRENTUSER" if _installed_at(winreg.HKEY_CURRENT_USER, folder) else None


def _for_all_users(folder: Path) -> bool:
    """Gehört dieser Ordner zur Installation für alle Benutzer?"""
    if sys.platform != "win32":
        return False
    import winreg

    return _installed_at(winreg.HKEY_LOCAL_MACHINE, folder)


def _installed_at(root: int, folder: Path) -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(root, rf"{_UNINSTALL}\{IDS[1]}", 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            place = str(winreg.QueryValueEx(key, "InstallLocation")[0])
    except OSError:
        return False
    return Path(place).resolve() == folder.resolve()


def _user_commands() -> list[str]:
    if sys.platform != "win32":
        return []
    import winreg

    out = []
    for name in IDS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{_UNINSTALL}\{name}") as key:
                out.append(str(winreg.QueryValueEx(key, "UninstallString")[0]))
        except OSError:
            continue
    return out


def _elevated() -> bool:
    """Läuft das Programm mit über die Windows-Abfrage erhöhten Rechten?

    Ohne Benutzerkontensteuerung gibt es keine Trennung; dann ist nichts erhöht.
    """
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    token_query, elevation_type, full = 0x0008, 18, 2
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    advapi32.OpenProcessToken.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi32.GetTokenInformation.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), token_query,
                                     ctypes.byref(token)):
        return True  # im Zweifel nichts starten
    try:
        value, size = wintypes.DWORD(), wintypes.DWORD()
        ok = advapi32.GetTokenInformation(token, elevation_type, ctypes.byref(value),
                                          ctypes.sizeof(value), ctypes.byref(size))
        return not ok or value.value == full
    finally:
        kernel32.CloseHandle(token)
