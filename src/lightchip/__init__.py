"""Lightchip: CAD/CAM.

Aufbau (siehe README.md):

* ``core``  – Geometriekern ohne Qt (Elemente, Dokument, Koordinaten, Konturen)
* ``cam``   – Werkzeuge, Rohteil, Maschine, Fräsbahnen
* ``post``  – Postprozessor (HAASE / cncGraF)
* ``sim``   – G-Code lesen, Materialabtrag, Prüfungen
* ``io``    – Projektdatei und DXF
* ``image`` – Bild vektorisieren
* ``ui``    – Oberfläche mit PySide6 (einziges Paket mit Qt-Import)
"""

__version__ = "0.9.32"
APP_NAME = "Lightchip"
"""Name des Programms, auch für Datenordner und Einstellungen."""
OLD_DATA_NAME = "OpenMill"
"""Datenordner und Einstellungen bis 0.9.31; siehe :mod:`lightchip.ui.takeover`."""
