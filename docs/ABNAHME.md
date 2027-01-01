# Abnahme an der Maschine

Checkliste für die erste Fahrt mit einem Programm aus Lightchip. Ziel: ein
Shadowboard (Werkzeugtafel), das passt, ohne Alarm an der Maschine.

## Am PC

- [ ] Lightchip installiert (Windows: `Lightchip-Setup.exe`, Mint: `.deb`) und startet.
- [ ] Reiter **Projekt → Maschine & Rohteil**: Rohteilgröße und Material stimmen, Nullpunkt
      wie an der Maschine (Vorgabe: links unten, Z0 = Oberseite).
- [ ] Richtige Maschine gewählt (AL1065 oder AL1290). Bei der AL1290 unter
      **Maschine bearbeiten** noch die Höchstdrehzahl der Spindel eintragen.
- [ ] **NC-Pfade → Werkzeug definieren**: T1/T2 = verwendete Werkzeuge, Durchmesser
      nachgemessen, **Korrektur (D)** wie an der Maschine (Referenz: T1 D10, T2 D6).
- [ ] Foto des Werkzeugs → Reiter **Projekt → Bild einfügen** → aufs Werkzeug klicken (Farbe) oder
      Schwellwert → Kontur übernehmen.
- [ ] **Bearbeiten**: Kontur mit Offset +1 mm aufweiten, Griffmulden (Kreise)
      mit „Vereinigen“ anfügen.
- [ ] **NC-Pfade → Vorlagen**: Kontur wählen, erst „Tasche D10 T.. AM0.5“, dann
      „Schlichten D06 T..“ anwenden.
- [ ] **Projektmanager → Simulation** (links unten): Start, in der **3D-Simulation** zusehen
      (auch mit „Maschine sichtbar“, mit der Maus drehen); „Bis Ende“, Ergebnis
      sieht richtig aus; Prüfungen gelesen (Eilgang durch Material darf nicht vorkommen).
- [ ] **Projekt → G-Code speichern**: (`.anc`), mit einem bewährten Programm
      vergleichen (Aufbau Kopf/Werkzeugwechsel/Ende gleich).

## An der Maschine

- [ ] Programm eingelesen, keine Fehlermeldung beim Laden.
- [ ] Probelauf **in der Luft**: Werkstücknullpunkt Z um z. B. 50 mm höher,
      Eilgang reduziert, Einzelsatz. Bewegungen passen zur Simulation.
- [ ] Werkzeugwechsel T1 → T2 läuft wie bei einem bewährten Programm.
- [ ] Erster Schnitt mit reduziertem Vorschub, dann 100 %.
- [ ] Gefrästes Tablett: Werkzeuge passen hinein, Tiefe stimmt.

Gefundene Abweichungen bitte mit Zeilennummer aus dem G-Code melden.

> Die Software ersetzt die Prüfung an der Maschine nicht. Jedes neue Programm
> zuerst simulieren und mit erhöhtem Nullpunkt in der Luft fahren.
