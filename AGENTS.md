# Lightchip: Entwicklungs- und Review-Regeln für Menschen und LLMs

## Zusammenarbeit

- Der Projektinhaber entscheidet über Merge und Freigabe. Kein Agent veröffentlicht
  aus eigener Initiative eine stabile Version oder pusht Änderungen direkt nach main.
- Vor Änderungen: aktuellen Commit und Branch prüfen, bestehenden Code und Tests lesen.
  Pro abgegrenztem Auftrag ein eigener Branch (z. B. review/auri-simulation).
  Keine parallelen Änderungen mehrerer Agenten an denselben Dateien.
- Änderungen als Draft Pull Request gegen main vorschlagen. Beschreiben: Ziel,
  geänderte Module, Tests, Risiken, offene Fragen und genaue Commit-SHA.
- Andere LLMs prüfen bevorzugt den Diff und die Tests, nicht nur den bisherigen
  Chatverlauf. Weitere Änderungen als nachvollziehbare Commits auf dem Review-Branch.
- Review-Branches erzeugen CI-Artefakte, aber überschreiben keine Testversion
  oder stabilen Releases. Veröffentlichte Tags/Assets sind unveränderlich.
  Neue stabile Veröffentlichung = neue Versionsnummer.

## Architektur

- core: Geometrie, Dokument, Operationen an Geometrie; Qt-unabhängig.
- cam: Bearbeitungen, Werkzeuge und NC-Pfade; keine UI-Abhängigkeiten.
- post: Postprozessor / NC-Export, getrennt von Darstellung und Simulation.
- sim: G-Code-Interpretation, Materialabtrag und Maschinenprüfung ohne Qt.
- ui: Darstellung, Eingaben, Dialoge; Fachregeln gehören in testbare Kerne.
- Anwendungssteuerung schrittweise aus MainWindow, DataStore und OperationsModel
  auslagern. Keine neue Qt-Abhängigkeit in fachlichen Modulen.

## Sicherheit und Tests

- Sichtbarkeit und Wiedergabegeschwindigkeit dürfen nie fachliche Prüfergebnisse ändern.
- Geprüfte NC-Bahnen, unbekannte NC-Befehle, fehlendes Maschinenmodell und
  fehlende Werkzeugdaten klar unterscheiden. Simulation ist keine Maschinenfreigabe.
- Regressionstests für jede Fehlerkorrektur. Tests auf Windows und Linux;
  lokal soweit verfügbar: ruff check src tests, mypy, pytest.
- Bestehende CNCgraF-Referenzprogramme, Projektdateikompatibilität und
  Werkzeugdaten bewahren. G-Code-Änderungen an Goldreferenzen prüfen.
- Vor Maschinenbetrieb Freigabe durch den Projektinhaber und dokumentierte
  reale Abnahme gemäß docs/ABNAHME.md; keine ungetestete Änderung produktiv einsetzen.

## Windows

- Standard: Program Files / alle Benutzer; UAC bei Installation, Anwendung
  startet ohne Adminrechte. Benutzerdaten bleiben pro Windows-Benutzer.
- Installation ohne Adminrechte optional. Moduswechsel ausdrücklich
  dokumentieren und testen. Keine stillen Löschungen von Projekten oder Benutzerprofilen.
