# Versionsverlauf

## 0.9.34 (unveröffentlicht)
- Hinweis in der Statusleiste, wenn es auf GitHub eine neue freigegebene Version
  gibt. Unter Windows lädt, prüft und installiert „Aktualisieren“ sie und startet
  Lightchip neu; unter Linux öffnet der Knopf die Seite zum Herunterladen
- Ohne Klick wird nichts geladen oder installiert, ohne Internet läuft alles wie
  bisher. Die Suche beim Start lässt sich unter „Konfigurieren“ abschalten und
  unter Datei → Hilfe von Hand starten

## 0.9.33 (02.01.2027)
- Simulation: Kollisionen mit Tisch, Spannmitteln und Werkzeugsensor werden auf dem
  ganzen Fahrweg gerechnet und stehen vor dem Start in der Prüfliste. Das Abspielen
  hält bei jedem Tempo genau an der Stelle an, „Start“ fährt weiter; abschaltbar mit
  „Bei Kollision anhalten“
- Fräser gegen Tisch und Spannmittel wird auch für Maschinen ohne 3D-Modell geprüft;
  Treffer, die nur ein Ersatzmodell findet, sind so gekennzeichnet
- Ausgeblendete Spannmittel zählen bei Kollisionen mit
- Prüfliste rechnet nach geänderten Spannmitteln, neuem Nullpunkt oder anderer
  Maschine sofort neu und fasst gleiche Meldungen zusammen
- Schieber in der Simulation: Ganz zurückgezogen steht die Maschine am Startpunkt statt
  mit der Spindel auf dem Tisch. Läuft gerade eine Fahrt zum Werkzeugwechsel, hält sie an
- Das neue Werkzeug ist direkt nach dem Wechsel zu sehen, auch beim Messen und Anfahren;
  der Einzelschritt hält dort an
- Verfahrweg: Bögen zählen mit ihrer ganzen Ausdehnung
- G-Code öffnen: Vollkreise ohne X/Y werden gelesen. Nicht verstandene Bewegungen
  (Bögen mit R, Bohrzyklen, G53, Zoll) werden einzeln gemeldet, danach wird nicht
  vom falschen Ort weitergerechnet
- „Maschine bauen“: Ordner `Maschinenbauteile` für eigene STL-Dateien, die
  Dateiauswahl beginnt dort. Wird das Fenster „Maschine“ danach abgebrochen, fragt
  Lightchip, ob das neue Modell gelten soll. Teile in einer anderen Einheit werden
  erkannt
- „Maschine sichtbar“ und die zuletzt gewählte Maschine bleiben nach einem Neustart
- Windows: Maschinen, 3D-Modelle und Bauteile gehören jetzt zum PC
  (`C:\ProgramData\Lightchip`). Vorhandene werden beim ersten Start übernommen, die
  alten Dateien bleiben als Sicherung stehen
- Hilfe: Das markierte Kapitel stimmt auch nach einem großen Sprung im Text
- Windows: Installation standardmäßig für alle Benutzer unter `C:\Program Files`,
  auf Wunsch weiter nur für den eigenen Benutzer. Eine vorhandene Installation im
  Benutzerordner wird ersetzt; Einstellungen, Werkzeuge und Projekte bleiben

## 0.9.32 (01.01.2027)
- Ein Name für alles: Programmdatei, Installer, Ordner, Pakete und Quellcode
  heißen jetzt Lightchip, der frühere Name OpenMill entfällt
- Einstellungen, Werkzeuge, Maschinen und Vorlagen werden beim ersten Start
  übernommen; der alte Ordner bleibt als Sicherung stehen
- Der Installer entfernt die alte Installation; das Desktop-Symbol bleibt
- Projekte haben die Endung `.lightchip`; `.omp` lässt sich weiter öffnen und
  speichern
- Kontur „links“ oder „rechts“ an offenen Linien: Die Bahn schneidet an Stufen,
  Kerben und Rundungen, die kleiner als der Fräser sind, nicht mehr ins Teil.
  G-Code mit solchen Bahnen aus älteren Versionen neu erzeugen
- Windows: kleinerer Installer, weil ungenutzte Teile für Videos fehlen
- Anleitung: richtiger Ort des Benutzerordners unter Windows

## 0.9.31 (01.01.2027)
- „Maschine bauen“ im Fenster „Maschine“: Gestell, X-, Y-, Z-Achse, Spindel und
  Werkzeugsensor als STL-Dateien laden; alle sind am Maschinennullpunkt
  ausgerichtet und sitzen sofort richtig
- „Speichern unter …“ im Fenster „Maschine“: eingerichtete Maschine unter eigenem
  Dateinamen speichern, vorhandene Maschinen bleiben unverändert
- Simulation: Ein Werkzeugsensor im 3D-Modell zählt bei Kollisionen mit, das
  Messen hält auf ihm an
- Hilfe-Knopf rechts neben den Reitern (F1) öffnet die Anleitung im Programm,
  auch ohne Internet
- Eingabezeile bleibt leer, solange kein Befehl läuft
- Anzeige-Optionen zeigen auch bei ausgeschalteten Einträgen ein Kästchen
- Linux: OK und Abbrechen ohne fremde Symbole
- Bilder der Bedienungsanleitung im neuen Aussehen; `packaging/bilder.py` nimmt
  sie neu auf

## 0.9.30 (01.01.2027)
- Eigenes helles und dunkles Farbschema, unabhängig von den Farben des
  Betriebssystems; umschalten unter „Ansicht“
- Abgerundete Knöpfe, Reiter und Eingabefelder
- Symbole nach Aufgabe gefärbt: Zeichnen blau, Bearbeiten orange, Flächen,
  Fräsen und Simulation grün
- Hinweise, Warnungen und Beschriftungen in Skizzen in beiden Schemas gut lesbar

## 0.9.29 (01.01.2027)
- Menüband mit zwei einheitlichen Größen: große Schaltflächen mit Beschriftung,
  kleine ohne; je Gruppe umstellbar (rechte Maustaste). Der Schalter
  „Beschriftung“ entfällt
- In schmalen Fenstern klappen Gruppen des Menübands zu einem Knopf ein
- Mehr Platz zum Zeichnen auf kleinen Bildschirmen; die Leiste „Eigenschaften“
  lässt sich unter „Ansicht“ ein- und ausblenden
- „Maschine bearbeiten“ scrollt, OK und Abbrechen bleiben sichtbar
- Eingabezeile zeigt die ganze Anweisung, auch wenn sie schmal ist
- Größere Schrift an Linealen und Gruppennamen
- Knöpfe und Hinweise von Qt auf Deutsch
- „Schruppen/Schlichten“ heißt jetzt „Kontur“
- Kontur: Öffnet man beim Wählen der Konturen das Fenster „Frässeite“, geht es
  danach mit der Kontur weiter; bisher brach der Befehl ab und es entstand kein
  Fräspfad
- Kontur: Geometrien mit verschiedenen Frässeiten werden jeweils auf ihrer eigenen
  Seite gefräst, innen vor außen
- Entsteht kein Fräspfad, nennt ein Fenster den Grund
- Simulation: „Zum Anfang“ stellt die Spindel sofort an den Parkpunkt

## 0.9.28 (01.01.2027)
- 3D-Simulation: senkrechte Fräsflächen durchgehend in der Farbe des Werkzeugs,
  auch an Bögen, an Durchbrüchen und nach dem Schlichten mit einem zweiten Werkzeug
- Zahlenfelder einheitlich mit Pfeilen übereinander
- Ziehen an den Pfeilen wirkt bei beiden Pfeilen und läuft am Bildschirmrand weiter
- Lizenz festgelegt: GNU General Public License, Version 3 (nur diese Version);
  der Lizenztext liegt im Programmordner

## 0.9.27 (31.12.2026)
- Text und Text bearbeiten, Lochkreis, Ellipse
- Reihe, Dehnen, Verzerren, Bruch mit Intervall, Verlängern um ein Maß
- Bereich Schnitt, Löschen und Stutzen; Gruppieren; Element-Typ ändern
- Zoom Fenster und Vorher, Grafik-Refresh, Shading, Anzeige-Optionen
- Menü der rechten Maustaste in Zeichnung und Ebenen
- Raster mit eigenem Abstand in X und Y; Quadrantenfang in Auto; Tangente und
  Lot ab dem ersten Punkt; gedachter Schnittpunkt
- Zeichnungsvorlagen, Fenster „Konfigurieren“, Schriftarten
- Strg+A zeigt alles, Strg+Umschalt+A wählt alles aus; Strg + linke Maustaste
  verschiebt die Ansicht
- Fang „Parallel“ (F12) entfernt
- Bedienungsanleitung mit Bildern

## 0.9.26 (30.12.2026)
- Auswahl per Klick oder Rahmen in jedem Befehl
- Fenster für Abrunden und Fase, auch für ganze Konturen; „Ecken ausstellen“
- Konturzug aufbrechen
- Tasche und Kontur: erst einstellen, dann Geometrie wählen
- Taschen tauchen voreingestellt senkrecht ein
- Simulation mit Ablauf für Werkzeugwechsel und Werkzeugmessung

## 0.9.25 (30.12.2026)
- Neuer Name Lightchip, bisher OpenMill; Dateien und Einstellungen bleiben
- Startbild beim Programmstart, abschaltbar
- Löschen und Messen als Befehle; Esc beendet jeden Befehl
- Bild mit Rahmen zum Verschieben und Entfernen, Glättung mit Schieberegler
- Tangenten- und Schnittpunktfang überarbeitet

## 0.9.23 (29.12.2026)
- Fahren und Abspielen in Echtzeit, Eilgang je Achse
- Anfahrreihenfolge wie an der Maschine
- Fräser ragen um den Freischliff aus der Spannzange

## 0.9.22 (29.12.2026)
- Kollisionsanzeige mit Stopp für Tisch und Spannmittel

## 0.9.21 (29.12.2026)
- AL1065 mit Frässpindel und Spannzangenmutter
- Werkstücknullpunkt, Parkposition und Werkzeugmesspunkt in der Simulation
- Schaumstofffräser vhf DS-FO mit 3, 6 und 10 mm

## 0.9.18 bis 0.9.20 (29.12.2026)
- Maschinenprofil HAASE AL1065 Profi mit beweglichem 3D-Modell
- Austauschbare STL-Modelle im Benutzerordner
- Maschine in der Simulation von Hand fahren

## 0.9.17 (29.12.2026)
- Maschinenname durchgängig HAASE; alte Projekte werden umgestellt

## 0.9.16 (29.12.2026)
- Reiter Simulation, Spannmittel (Vakuumtisch, Schraubstock, Spanneisen)
- Trimmen und Verlängern mit mehreren Grenzen
- Gruppen des Menübands als eigene Werkzeugleisten

## 0.9.15 (25.12.2026)
- **Fehler behoben:** Sehr kleine Bögen konnten im G-Code zum Vollkreis werden.
  G-Code aus älteren Versionen neu erzeugen.
- Projekte werden sicher gespeichert
- Skalieren mit verschiedenen Faktoren für X und Y erzeugt Ellipsen aus Bögen

## 0.9.9 bis 0.9.14 (25.12.2026)
- Lineale, 3D-Drahtmodell mit Tiefe je Geometrie, Bearbeiten in der 3D-Ansicht
- Frässeite und Richtung je Geometrie
- Vorlagen mit Durchmesser, Tiefe und Aufmaß direkt änderbar
- Anfahren in der Luft, Eintauchen erst am Konturanfang
- Kreismenü mit Strg + rechter Maustaste

## 0.9.6 bis 0.9.8 (24.12.2026)
- Alle Befehle im Menüband, hell/dunkel wie Windows
- Vorlagen öffnen, ändern und neu anlegen
- Fangen beim Berühren eines Elements

## 0.9.4 und 0.9.5 (22.12.2026)
- Erst Befehl, dann Auswahl; Befehle bleiben aktiv
- 3D-Simulation mit OpenGL
- Eigenschaften zum Eintippen, automatische Neuberechnung der Bahnen
- Maschinenprofil HAASE AL1290 Profi

## 0.9.1 bis 0.9.3 (18. bis 20.12.2026)
- Menüband, Projektmanager, Datei-Seite
- Fräsvorlagen, Vektorisieren nach Farbe mit roter Vorschau
- Boolesche Operationen mit Auswahl

## 0.9.0 (18.12.2026)
- Erste vollständige Fassung: Zeichnen, Vektorisieren, Fräsbahnen, G-Code,
  Simulation, Installer für Windows und Linux
