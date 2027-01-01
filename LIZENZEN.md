# Lizenzen

Lightchip selbst steht unter der GNU General Public License, Version 3 (nur
diese Version, `GPL-3.0-only`), Copyright (C) 2026 drunkenbender. Der Text
liegt in [LICENSE](LICENSE). Die folgenden Pakete und Symbole behalten ihre
eigene Lizenz.

Stand: 01.01.2027. Alle Pakete sind
quelloffen, laufen offline und senden keine Daten.

Prüfen mit: `pip install -e ".[dev]"` und danach `pip show <paket>` bzw.
`pip-licenses` (nicht Teil des Projekts).

## Laufzeit (werden mit dem Programm ausgeliefert)

| Paket | Zweck | Lizenz | Ab |
|---|---|---|---|
| PySide6, shiboken6 | Oberfläche (Qt 6) | LGPL-3.0 (wahlweise GPL-2.0/3.0) | M0 |
| numpy | Zahlenfelder, Bilddaten, Höhenbild | BSD-3-Clause | M0 |
| ezdxf | DXF lesen und schreiben | MIT | M1 |
| ↳ pyparsing | von ezdxf benötigt | MIT | M1 |
| ↳ fonttools | von ezdxf benötigt | MIT | M1 |
| ↳ typing_extensions | von ezdxf benötigt | PSF-2.0 | M1 |
| Jinja2 | Postprozessor-Vorlagen | BSD-3-Clause | M8 |
| ↳ MarkupSafe | von Jinja2 benötigt | BSD-3-Clause | M8 |
| opencv-python-headless | Bild laden, Schwellwert, Filter | Apache-2.0 (enthält weitere Bibliotheken, siehe Paket-Lizenzdateien) | M5 |
| pyclipr (Clipper2) | Offset, boolesche Operationen | Boost Software License 1.0 | M4 |

## Nur zum Entwickeln (werden nicht ausgeliefert)

| Paket | Zweck | Lizenz |
|---|---|---|
| pytest | Tests | MIT |
| pytest-qt | Oberflächentests | MIT |
| ruff | Lint und Formatierung | MIT |
| pytest-cov | Testabdeckung | MIT |
| mypy | Typprüfung | MIT |

## Symbole

| Quelle | Lizenz |
|---|---|
| LibreCAD-Symbole (`data/icons/librecad`) | CC0 (gemeinfrei), siehe `QUELLE.md` |
| Eigene Symbole (`data/icons/lightchip`) | wie Lightchip |

## Verträglichkeit mit der GPL 3

* **Qt (PySide6, shiboken6)** wird unter LGPL-3.0 oder GPL-3.0 angeboten;
  beides passt zur GPL 3.
* **MIT, BSD, Boost, PSF und CC0** sind freizügig und mit der GPL 3 verträglich.
* **Apache-2.0 (OpenCV)** ist mit der GPL 3 verträglich, mit der GPL 2 nicht.
  Das mit OpenCV gelieferte FFmpeg steht unter LGPL-2.1.
* **PyInstaller** (baut die Programmordner) steht unter GPL-2.0 oder neuer mit
  einer Ausnahme, die das Weitergeben der gebauten Programme frei erlaubt.
* Neue Abhängigkeiten müssen mit der GPL 3 verträglich sein. Nicht möglich sind
  zum Beispiel Pakete, die nur unter GPL-2.0 stehen.
