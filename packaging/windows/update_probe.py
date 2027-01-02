"""Nur für den Test auf GitHub: eine Aktualisierung so starten, wie Lightchip es tut.

Aufruf: python packaging/windows/update_probe.py <Lightchip-Setup.exe> <Ergebnisdatei>

Spielt das laufende Programm: Paket prüfen, Setup gesperrt starten, warten, bis es
übernimmt, dann beenden. Ob die Installation danach stimmt, prüft der Aufrufer mit
Prozessnummer und Pfad aus der Ergebnisdatei.
"""

import hashlib
import io
import sys
import time
import zipfile
from pathlib import Path

from lightchip import __version__, update


def main(setup: Path, result: Path) -> None:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.write(setup, f"Lightchip-{__version__}-Setup.exe")
    data = out.getvalue()
    package = update.Package("", len(data), hashlib.sha256(data).hexdigest())
    content = update.setup_from(data, update.Release(__version__, package))

    update.announce_running()
    run = update.SetupRun(update.LockedSetup(content, __version__), "ALLUSERS")
    end = time.monotonic() + 60
    while not run.ready():
        if run.ended() or time.monotonic() > end:
            sys.exit("Setup hat nicht übernommen")
        time.sleep(0.2)
    time.sleep(3)
    if run.ended():
        sys.exit("Setup hat nicht auf das Programmende gewartet")
    result.write_text(f"{run.process.pid}\n{run.setup.path}\n", encoding="utf-8")


main(Path(sys.argv[1]), Path(sys.argv[2]))
