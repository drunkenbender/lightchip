"""Anwendung starten: QApplication anlegen, Startbild und Hauptfenster zeigen."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QLibraryInfo, QSettings, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtNetwork import QSslSocket
from PySide6.QtWidgets import QApplication

from lightchip import APP_NAME, __version__, update
from lightchip.cam.datafiles import default_data_dir
from lightchip.io.project_file import PROJECT_SUFFIXES
from lightchip.ui.splash import SplashScreen, splash_enabled
from lightchip.ui.takeover import take_over_old_data

# main_window erst beim Start laden (dauert auf langsamen Rechnern Sekunden):
# so steht das Startbild sofort auf dem Bildschirm.

ICON = default_data_dir() / "icons" / "lightchip.png"


def install_german(app: QApplication) -> bool:
    """Qt-eigene Texte deutsch („Abbrechen“ statt „Cancel“); False = Datei fehlt."""
    translator = QTranslator(app)
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    return translator.load("qtbase_de", folder) and app.installTranslator(translator)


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
    if not app.property("german"):
        app.setProperty("german", install_german(app))
    return app


def _show_splash(app: QApplication) -> SplashScreen:
    """Startbild zeigen und nebenher das Hauptprogramm laden.

    Kehrt zurück, wenn das Laden fertig und die Mindestzeit vorbei ist. Das
    Bild bleibt stehen, bis das Hauptfenster da ist.
    """
    splash = SplashScreen()

    def load() -> None:
        try:
            importlib.import_module("lightchip.ui.main_window")
        except Exception:
            # Der Import im Hauptteil läuft gleich noch einmal und zeigt den Fehler richtig an.
            return

    loader = threading.Thread(target=load, name="laden", daemon=True)
    splash.start()
    app.processEvents()  # Bild zeigen, bevor das Laden den Rechner beschäftigt
    loader.start()
    while loader.is_alive() or not splash.done:
        app.processEvents()
        loader.join(0.02)
        time.sleep(0.01)
    return splash


def run(argv: list[str]) -> int:
    """Startet die Oberfläche; Rückgabewert = Exit-Code.

    Ein Pfad zu einer Projektdatei als Argument wird gleich geöffnet
    (Doppelklick im Explorer bzw. Dateimanager).
    """
    app = _app(argv)
    update.announce_running()  # das Setup wartet, bis Lightchip zu ist
    take_over_old_data()  # vor dem ersten Lesen der Einstellungen
    splash = _show_splash(app) if splash_enabled(QSettings()) else None
    from lightchip.ui.main_window import MainWindow

    window = MainWindow()
    window.show()
    if splash is not None:
        splash.close()
        splash.deleteLater()
        window.activateWindow()
    files = [a for a in argv[1:]
             if not a.startswith("-") and a.lower().endswith(PROJECT_SUFFIXES)]
    if files and Path(files[0]).exists():
        window.load(Path(files[0]))
    update.remove_leftovers()
    window.updater.check_at_start()
    code = int(app.exec())
    window.updater.stop()
    return code


def smoke_test(out: str) -> int:
    """Selbsttest für die Pakete (M9): Start, Beispielprojekt öffnen, G-Code ausgeben.

    Läuft ohne Bildschirm (Qt „offscreen“) und ohne die Einstellungen oder
    Werkzeugdateien des Benutzers anzufassen. Exit-Code 0 = alles in Ordnung.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = _app(["lightchip"])
    from lightchip.image.vectorize import VectorizeParams, vectorize
    from lightchip.ui.help_window import HelpWindow, manual_path
    from lightchip.ui.main_window import EXAMPLE_PROJECT, MainWindow

    manual = manual_path()
    guide = HelpWindow(manual) if manual is not None else None
    parts_ok = (SplashScreen().image_ok() and bool(app.property("german"))
                and manual is not None and guide is not None
                and guide.chapters.count() > 0
                and (manual.parent / "bilder" / "fenster.png").is_file())
    parts_ok = parts_ok and QSslSocket.supportsSsl()  # für die Suche nach neuen Versionen
    # OpenCV mitprüfen: Schwarzes Quadrat auf Weiß ergibt genau eine Kontur
    image = np.full((60, 60), 255, dtype=np.uint8)
    image[20:40, 20:40] = 0
    parts_ok = parts_ok and len(vectorize(image, VectorizeParams(mm_per_px=1.0))) == 1
    with tempfile.TemporaryDirectory(prefix="lightchip-selbsttest-") as tmp:
        settings = QSettings(str(Path(tmp) / "einstellungen.ini"), QSettings.Format.IniFormat)
        window = MainWindow(settings, data_dir=Path(tmp) / "daten")
        window.ask_before_close = False
        window.show()
        ok = window.load(EXAMPLE_PROJECT) and parts_ok
        text = window.gcode_page.generate() if ok else ""
        ok = ok and text.startswith("N10 ") and window.gcode_page.save_to(Path(out))
        if ok:
            window.simulation_page.load_gcode(text)
            window.simulation_page.to_end()
            ok = window.simulation_page.sim is not None and window.simulation_page.sim.done
        window.close()
        app.processEvents()
    if sys.stdout is not None:  # Fensterprogramm unter Windows hat keine Konsole
        print(f"{APP_NAME} {__version__} Selbsttest: {'OK' if ok else 'FEHLER'} ({out})")
    return 0 if ok else 1
