"""Anwendung starten: QApplication anlegen, Startanimation und Hauptfenster zeigen."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import QEventLoop, QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from openmill import APP_NAME, __version__
from openmill.cam.datafiles import default_data_dir
from openmill.ui.splash import SplashScreen, splash_enabled

# main_window erst beim Start laden (dauert auf langsamen Rechnern Sekunden):
# so steht die Startanimation sofort auf dem Bildschirm.

ICON = default_data_dir() / "icons" / "openmill.png"


def _app(argv: list[str]) -> QApplication:
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(argv)
    # Organisation und Name bestimmen, wo QSettings speichert.
    QApplication.setOrganizationName(APP_NAME)
    QApplication.setApplicationName(APP_NAME)
    QApplication.setApplicationVersion(__version__)
    if ICON.exists():
        app.setWindowIcon(QIcon(str(ICON)))
    return app


def _play_splash(app: QApplication) -> SplashScreen:
    """Startanimation abspielen und nebenher das Hauptprogramm laden.

    Kehrt zurück, wenn die Animation zu Ende (oder weggeklickt) und das Laden
    fertig ist. Das Fenster zeigt dann noch das Schlussbild.
    """
    splash = SplashScreen()

    def load() -> None:
        try:
            importlib.import_module("openmill.ui.main_window")
        except Exception:
            # Der Import im Hauptteil läuft gleich noch einmal und zeigt den Fehler richtig an.
            return

    loader = threading.Thread(target=load, name="laden", daemon=True)
    splash.start()
    app.processEvents()  # erstes Bild zeigen, bevor das Laden den Rechner beschäftigt
    loader.start()
    while not splash.done:
        app.processEvents(QEventLoop.ProcessEventsFlag.WaitForMoreEvents, 50)
    while loader.is_alive():
        app.processEvents()
        loader.join(0.02)
    return splash


def run(argv: list[str]) -> int:
    """Startet die Oberfläche; Rückgabewert = Exit-Code.

    Ein Pfad zu einer ``.omp``-Datei als Argument wird gleich geöffnet
    (Doppelklick im Explorer bzw. Dateimanager).
    """
    app = _app(argv)
    splash = _play_splash(app) if splash_enabled(QSettings()) else None
    from openmill.ui.main_window import MainWindow

    window = MainWindow()
    window.show()
    if splash is not None:
        splash.close()
        splash.deleteLater()
        window.activateWindow()
    files = [a for a in argv[1:] if not a.startswith("-") and a.lower().endswith(".omp")]
    if files and Path(files[0]).exists():
        window.load(Path(files[0]))
    return int(app.exec())


def smoke_test(out: str) -> int:
    """Selbsttest für die Pakete (M9): Start, Beispielprojekt öffnen, G-Code ausgeben.

    Läuft ohne Bildschirm (Qt „offscreen“) und ohne die Einstellungen oder
    Werkzeugdateien des Benutzers anzufassen. Exit-Code 0 = alles in Ordnung.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = _app(["openmill"])
    from openmill.ui.main_window import EXAMPLE_PROJECT, MainWindow

    splash = SplashScreen()
    splash.show_time(splash.duration)
    splash_ok = splash.frame_ok()
    with tempfile.TemporaryDirectory(prefix="openmill-selbsttest-") as tmp:
        settings = QSettings(str(Path(tmp) / "einstellungen.ini"), QSettings.Format.IniFormat)
        window = MainWindow(settings, data_dir=Path(tmp) / "daten")
        window.ask_before_close = False
        window.show()
        ok = window.load(EXAMPLE_PROJECT) and splash_ok
        text = window.gcode_page.generate() if ok else ""
        ok = ok and text.startswith("N10 ") and window.gcode_page.save_to(Path(out))
        if ok:
            window.simulation_page.load_gcode(text)
            ok = window.simulation_page.sim is not None and window.simulation_page.sim.done
        window.close()
        app.processEvents()
    if sys.stdout is not None:  # Fensterprogramm unter Windows hat keine Konsole
        print(f"OpenMill {__version__} Selbsttest: {'OK' if ok else 'FEHLER'} ({out})")
    return 0 if ok else 1
