"""OpenMill: CAD/CAM.

Aufbau (siehe README.md):

* ``core``  – Geometriekern ohne Qt (Elemente, Dokument, Koordinaten, Konturen)
* ``cam``   – Werkzeuge, Rohteil, Maschine, Fräsbahnen
* ``post``  – Postprozessor (HAASE / cncGraF)
* ``sim``   – G-Code lesen, Materialabtrag, Prüfungen
* ``io``    – Projektdatei und DXF
* ``image`` – Bild vektorisieren
* ``ui``    – Oberfläche mit PySide6 (einziges Paket mit Qt-Import)
"""

__version__ = "0.9.18"
APP_NAME = "OpenMill"
