# Bedienung von Lightchip

Stand: Version 0.9.26

## Fenster

Oben liegt das Menüband. Jede Gruppe lässt sich an ihrer Überschrift als
eigene Werkzeugleiste herausziehen und mit „↩ Menüband“ zurücklegen.

| Reiter | Inhalt |
|---|---|
| Datei | Neu, Öffnen, Speichern, Drucken, Info, Hilfe, zuletzt verwendete Dateien mit Vorschau |
| Projekt | Projekt einfügen, DXF, NC-Code anzeigen/laden/speichern, Bild einfügen, Maschine & Rohteil, Tastenbelegung, Beispielprojekt |
| Geometrie | Objektfänge, Linien, Bögen, Kreise, Rechtecke, Langloch, Vieleck, Tiefe |
| Bearbeiten | Rückgängig, Löschen, Messen, Verschieben/Kopieren, Bruch/Verbinden, Vereinigen/Abziehen/Schnittmenge |
| Ansicht | Zoom, 3D-Drahtmodell, Hintergrund, Beschriftung, Startbild, Projektmanager |
| NC-Pfade | Werkzeug definieren, Frässeite, Vorlagen, Schruppen/Schlichten, Taschen- und Inselfräsen, Berechnen, Ausgabe |
| Simulation | Simulation öffnen, Rohteil/Spannmittel/Maschine sichtbar, Spannmittel und Maschine einrichten |

Links sitzt der **Projektmanager** mit den Seiten Ebenen, Vorlagen,
Bearbeitungen und Simulation, rechts stehen die **Eigenschaften** des gewählten
Elements zum Eintippen. Unten liegen Eingabezeile, Fangleiste und Statuszeile.
Strg + rechte Maustaste öffnet ein Kreismenü mit allen Reitern und Befehlen.

## Grundregeln

- **Erst der Befehl, dann die Elemente.** Befehl wählen, Elemente anklicken
  oder mit einem Rahmen wählen, mit der rechten Maustaste abschließen. Ist
  schon etwas ausgewählt, verwendet der Befehl die Auswahl.
- Der Befehl bleibt aktiv, bis **Esc** oder die rechte Maustaste ohne
  begonnene Eingabe ihn beendet. Während einer Eingabe nimmt die rechte
  Maustaste den letzten Schritt zurück.
- **Rahmen** von links nach rechts wählt nur, was ganz innen liegt; von rechts
  nach links alles, was berührt wird. Umschalt + Klick ergänzt die Auswahl.
- Mausrad zoomt am Mauszeiger, die mittlere Maustaste verschiebt, **Strg+0**
  zeigt alles.
- **Strg+Z** macht jede Änderung rückgängig, **Strg+Y** wiederholt sie,
  **Entf** löscht die Auswahl.
- Leuchtet das Eingabefeld gelb, wartet der Befehl auf eine Zahl.

## Koordinaten und Zahlen

| Eingabe | Bedeutung |
|---|---|
| `30,40` | absoluter Punkt |
| `@10,0` | relativ zum letzten Punkt |
| `@50<90` | relativ: Länge 50, Winkel 90° |
| `12,5;40` | Semikolon trennt die Achsen, Komma ist Dezimalzeichen |
| `420/3`, `35-2*0,5`, `sqrt(2)` | Rechnen in Zahlenfeldern |

## Objektfänge

| Taste | Fang | Taste | Fang |
|---|---|---|---|
| F2 | Auto (End-, Mittel-, Zentrums-, Schnittpunkt) | F8 | Zentrum |
| F3 | Ortho | F9 | Schnittpunkt |
| F5 | Raster | F10 | Tangente |
| F6 | Endpunkt | F11 | Lot |
| F7 | Mitte | F12 | Parallel |

Es genügt, das Element irgendwo zu berühren; gefangen wird der passende Punkt,
der entlang des Elements am nächsten liegt. Der Start- und Endpunkt eines
Vollkreises liegt oben. Der Schnittpunktfang gilt einmal: beide Elemente
nacheinander anklicken, danach schaltet er sich aus. Auto ist beim Start
ausgeschaltet. Die Tasten lassen sich unter **Projekt → Tastenbelegung** ändern.

## Zeichnen und Bearbeiten

- Ein geschlossener Linienzug wird automatisch zu einem Element. „Konturzug
  aufbrechen“ zerlegt ihn wieder in einzelne Linien und Bögen.
- **Abrunden** und **Fase** öffnen zuerst ein Fenster für die Maße. Bearbeitet
  werden einzelne Ecken oder alle passenden Ecken einer Kontur. „Ecken
  ausstellen“ erzeugt stattdessen Freimachungen.
- **Vereinigen, Abziehen, Schnittmenge, XOR:** alle geschlossenen Konturen
  anklicken, rechte Maustaste rechnet.
- **Drehen** zählt im Uhrzeigersinn.
- **Skalieren:** Das Häkchen „X/Y verriegeln“ in der Eingabeleiste bestimmt,
  ob ein gemeinsamer Faktor oder je einer für X und Y gilt.
- **Tiefe** gibt einer Geometrie eine Ausdehnung in Z. Sichtbar wird sie unter
  Ansicht → 3D.
- Neue Elemente landen auf der markierten Ebene. Gesperrte Ebenen lassen sich
  nicht wählen, Hilfslinien werden nie gefräst.

## Bild vektorisieren

1. **Projekt → Bild einfügen** (PNG, JPG, BMP, TIFF). Die linke untere Ecke
   liegt im Nullpunkt; am Rahmen lässt sich das Bild verschieben.
2. **Maßstab über 2 Punkte:** zwei Punkte mit bekanntem Abstand anklicken, zum
   Beispiel auf einem Lineal, und das Maß eintippen.
3. Material nach **Farbe** (ins Bild klicken, mehrere Farben möglich) oder
   nach **Helligkeit** erkennen. Für Fotos vom Leuchttisch hilft
   „Ungleichmäßiges Licht ausgleichen“. Rauschfilter, Mindestfläche und
   Glättung nach Bedarf einstellen; die Vorschau färbt das Material rot.
4. **Konturen übernehmen** legt das Ergebnis auf eine neue Ebene.

Die Projektdatei speichert nur Pfad, Maßstab und Lage des Bildes, nicht das
Bild selbst.

## Rohteil, Maschine und Werkzeuge

- **Projekt → Maschine & Rohteil:** Länge, Breite, Dicke, Nullpunkt und
  Material. Der Nullpunkt liegt voreingestellt links unten auf der Oberseite
  (Z 0).
- **NC-Pfade → Werkzeug definieren:** Werkzeugbibliothek mit berechneten
  Schnittdaten (n = vc · 1000 / (π · d), F = fz · z · n).
- Werkzeuge, Materialien, Vorlagen und Maschinen gelten für alle Projekte und
  liegen im Benutzerordner: Windows `%APPDATA%\OpenMill`, Linux
  `~/.local/share/OpenMill`. Ein Update überschreibt eigene Änderungen nicht.

## Fräsbahnen

**Mit Vorlage:** Konturen wählen und links unter Vorlagen die passende
anwenden. Der Name nennt Fräserdurchmesser (D), Tiefe (T) und Aufmaß (AM), zum
Beispiel „Tasche D10 T20 AM0.5“. Das Werkzeug wird über den Durchmesser
gefunden. Ein Doppelklick öffnet eine Vorlage zum Ändern.

**Von Hand:**

1. „Taschen- und Inselfräsen“ oder „Schruppen/Schlichten“ wählen.
2. Werkzeug, Ebenen, Zustellung und Bearbeitungsdaten einstellen.
3. Konturen wählen, rechte Maustaste legt die Bearbeitung an. Innere Konturen
   einer Tasche bleiben als Inseln stehen.

**Frässeite** legt fest, auf welcher Seite und in welche Richtung eine Kontur
gefräst wird. Voreingestellt sind geschlossene Konturen innen und im
Uhrzeigersinn. Taschen tauchen voreingestellt senkrecht ein.

Bahnen erscheinen blau, Eilgänge rot gestrichelt. Nach Änderungen an der
Geometrie werden sie von selbst neu berechnet. Reihenfolge und Auswahl für den
G-Code stehen links unter Bearbeitungen.

## Simulation

Simuliert wird der erzeugte G-Code selbst oder eine geladene G-Code-Datei, auch
aus CAM. Die 3D-Ansicht zeigt den Materialabtrag in der Farbe des
Werkzeugs; ohne OpenGL 3.3 erscheint eine einfachere Darstellung.

Mit **Maschine sichtbar** fahren alle Achsen mit. Die Simulation beginnt am
Werkzeugwechselpunkt, fragt nach dem eingelegten Werkzeug und kehrt bei jedem
Wechsel und am Ende dorthin zurück. Stößt der Fräser oder die Z-Achse an den
Tisch oder der Fräser an ein sichtbares Spannmittel, hält sie an und färbt die
beteiligten Teile rot. Unter „Maschine fahren“ lassen sich die Achsen von Hand
bewegen.

Geprüft werden Verfahrweg, Schneidenlänge, senkrechtes Eintauchen, Eilgang
durch Material sowie Drehzahl und Vorschub gegen die Werte der Maschine. Ein
Klick auf eine Meldung springt an die Stelle.

Eigene 3D-Modelle von Maschinen liegen als STL im Benutzerordner unter
`geometrie/maschinen`; der Aufbau steht dort in `LIESMICH.txt`.

## G-Code

```
N10 G53 G71
N20 G40 G90
N30 T1 D10
N40 M03 S11000
N50 M08
N60 G00 Z10
N70 G00 X100.5 Y40.25
N80 G00 Z3
N90 G01 Z-15 F500
N100 G02 J-1.5 X102 Y38.75 F1000
…
N2480 M05 M09
N2490 M30
```

- Satznummern in Zehnerschritten, jeder Bewegungssatz mit G-Befehl
- Bögen mit I/J vor X/Y, Vollkreise als zwei Halbkreise
- Zahlen mit höchstens drei Nachkommastellen, Vorschub nur bei Änderung
- Werkzeugwechsel `T<Nummer> D<Korrektur>` ohne M06, Programmende `M30`
- Dateiendung `.anc`, Windows-Zeilenenden

Das Format steht in der Vorlage `post/templates/haase_cncgraf.j2`. Für eine
andere Steuerung wird sie kopiert, angepasst und in der Maschine unter
„Postprozessor“ eingetragen.

## DXF

Gelesen werden LINE, ARC, CIRCLE, LWPOLYLINE, POLYLINE, SPLINE und ELLIPSE;
Splines und Ellipsen werden mit höchstens 0,01 mm Abweichung in Bögen
umgewandelt, Blöcke aufgelöst. Geschrieben werden LINE, ARC, CIRCLE und
LWPOLYLINE in mm.
