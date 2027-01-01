# Review-Entwurf: Sicherheits- und Architekturkorrekturen

Basis: main, Commit e05c4307241bd4b1a0213077c837f8b84eb63b68.
Kein freigegebenes NC-Produkt; keine reale Maschinenabnahme.

## Änderungen

- NC-Strecken gegen das vereinfachte Maschinenmodell und alle Spannmittel
  vor Wiedergabe prüfen. Zwischenpositionen auf Geraden werden analytisch,
  XY-Bögen über konservativ gepolsterte Sehnen geprüft. Keine Abhängigkeit
  von Sichtbarkeit oder Bildrate. Bei einem Treffer verweigert die automatische
  Wiedergabe (auch „Bis Ende“); Warnungspositionen bleiben inspizierbar.
- Keine 3D-Modell-Prüfung mit einem ersatzweise angezeigten Modell;
  fehlendes Modell/Werkzeug deutlich als unvollständige Prüfung melden.
- Reine Jog-Bewegungsberechnung in sim/machine_motion.py, Vorprüfung in
  sim/machine_checks.py. Noch kein kompletter Umbau der Maschinensteuerung.
- Vollkreise mit I/J ohne XY-Endpunkt lesen, unsichere G53-/R-/unbekannte
  Bewegungen nicht erfinden; Parserwarnungen in die Prüfliste aufnehmen.
- Verfahrwegprüfung um Kreisbogenextrema erweitern (weiterhin Programmgröße,
  keine vollständige absolute Achshub-/Maschinenraumprüfung).
- Windows-Installer standardmäßig systemweit, optional weiterhin pro Benutzer;
  CI prüft die systemweite Installation und Registry-Dateizuordnungen.
- Review-Branches erzeugen isolierte CI-Artefakte; keine Überschreibung des
  gemeinsamen Test-Releases. Stabile Release-Tags und Assets bleiben unverändert.

## Grenzen / folgende Aufgaben für die Hauptentwicklung

1. Einen vollständigen Maschinenzustandsautomaten (Werkzeugwechsel, Anfahren,
   Sensor, Parken) und Projekt-/Operationsverwaltung aus MainWindow, JogPanel,
   OperationsModel und DataStore in eine Qt-unabhängige Anwendungsschicht ziehen.
2. Modellgrenzen: Maschinenkollisionen sind kein STL-Mesh-zu-Mesh-Test.
   Spannmittel und Sensor sind Quader; Halter/Spindel gegen Spannmittel,
   absolute Verfahrwege, dynamische Werkzeugwechsel und Handfahrt benötigen
   gesonderte Prüfung. NC-Vorprüfung und Materialabtrag ersetzen nicht die
   reale Freigabe. Die Darstellung eines Warnpunktes entspricht nicht
   zwingend der exakten ersten Kontaktposition.
3. Fremde G-Code-Dialekte brauchen eine verifizierte Semantik der Steuerung
   (Nullpunkte, Einheiten, Korrekturen, Zyklen, R-Bögen). Warnungen bedeuten:
   Vorschau unvollständig; keine Freigabe. Keine stillen Annahmen im Export.
4. Windows-Moduswechsel (pro Benutzer <-> alle Benutzer) mit echtem
   Nicht-Administrator-Konto und vorhandenem Profil testen; vorher alte
   Installation deinstallieren, Daten sichern. Start der Anwendung ohne UAC.
5. Tests/CI prüfen, Performance auf realen Shadowboards vergleichen, dann
   gesonderte reale Abnahme nach docs/ABNAHME.md.

## Review

- Mehrere LLMs prüfen den konkreten PR-Diff unabhängig; Befunde mit Datei,
  Zeile und Reproduktion. Kein Merge ohne manuelle Entscheidung.
- Die Testversion aus Actions ist ausschließlich ein Review-Build. Einen
  stabilen Release erst nach Freigabe mit neuer Versionsnummer erstellen.
