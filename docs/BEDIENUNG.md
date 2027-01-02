# Bedienung von Lightchip

Stand: Version 0.9.34

## Fenster

![Programmfenster mit laufendem Befehl Linie](bilder/fenster.png)

Oben liegt das Menüband. Jede Gruppe lässt sich an ihrer Überschrift als
eigene Werkzeugleiste herausziehen und mit „↩ Menüband“ zurücklegen.
Es gibt große Schaltflächen mit Beschriftung und kleine ohne; alle großen und
alle kleinen sind jeweils gleich groß. Der Name einer kleinen erscheint, wenn
die Maus darauf steht. Mit der rechten Maustaste lässt sich eine Gruppe ganz
auf groß oder klein stellen. Ist das Fenster schmal, klappen Gruppen zu einem
Knopf mit Pfeil ein, der sich per Klick öffnet.

| Reiter | Inhalt |
|---|---|
| Datei | Neu, Öffnen, Speichern, Drucken, Info, Hilfe, zuletzt verwendete Dateien mit Vorschau |
| Projekt | Projekt einfügen, DXF, NC-Code anzeigen/laden/speichern, Bild einfügen, Maschine & Rohteil, Zeichnungsvorlagen, Konfigurieren, Schriftarten, Tastenbelegung, Beispielprojekt |
| Geometrie | Objektfänge, Linien, Bögen, Kreise, Rechtecke, Langloch, Vieleck, Lochkreis, Ellipse, Text, Tiefe |
| Bearbeiten | Rückgängig, Löschen, Messen, Verschieben/Kopieren, Bruch/Verbinden, Bereiche, Vereinigen/Abziehen/Schnittmenge, Element-Typ, Gruppieren |
| Ansicht | Zoom, Grafik-Refresh, 3D-Drahtmodell, Shading, Anzeige-Optionen, Hintergrund, Startbild, Projektmanager, Eigenschaften |
| NC-Pfade | Werkzeug definieren, Frässeite, Vorlagen, Kontur, Taschen- und Inselfräsen, Berechnen, Ausgabe |
| Simulation | Simulation öffnen, Rohteil/Spannmittel/Maschine sichtbar, Spannmittel und Maschine einrichten |

Links sitzt der **Projektmanager** mit den Seiten Ebenen, Vorlagen,
Bearbeitungen und Simulation, rechts stehen die **Eigenschaften** des gewählten
Elements zum Eintippen. Unten liegen Eingabezeile, Fangleiste und Statuszeile.
Die Eingabezeile sagt, was der Befehl als Nächstes braucht. Punkte lassen sich
anklicken, in die Zeile tippen oder in die Felder **X** und **Y** eintragen und
mit **OK** bestätigen. **Beenden (Esc)** schließt den Befehl. Läuft kein Befehl,
bleibt die Zeile leer.

Das Fragezeichen rechts neben den Reitern oder **F1** öffnet diese Anleitung im
Programm. Links stehen die Kapitel; das Fenster kann beim Arbeiten offen bleiben.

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
- Leuchtet das Eingabefeld gelb, wartet der Befehl auf eine Zahl.

## Maus und Tastatur

| Maus | Wirkung |
|---|---|
| Linke Taste | Punkt setzen, Element wählen, Rahmen aufziehen |
| Rechte Taste im Befehl | Auswahl abschließen, letzten Schritt zurück oder Befehl beenden |
| Rechte Taste ohne Befehl | Menü mit den passenden Befehlen |
| Mausrad | Zoom am Mauszeiger |
| Mittlere Taste oder Strg + linke Taste, ziehen | Ansicht verschieben |
| Strg + rechte Taste | Kreismenü |

Das Mausrad lässt sich unter **Projekt → Konfigurieren → Zeichenfläche**
umkehren.

| Taste | Wirkung | Taste | Wirkung |
|---|---|---|---|
| Strg+A, Strg+0 | Zoom Alles | Strg+Z | Rückgängig |
| Strg+W | Zoom Fenster | Strg+Y | Wiederholen |
| Strg+G | Testwerkzeug ein/aus | Entf, Strg+Entf | Auswahl löschen |
| Strg+Umschalt+A | Alles auswählen | Esc | Befehl beenden |
| F1 | Hilfe | | |

![Menü der rechten Maustaste bei ausgewähltem Text](bilder/rechtsklick.png)

Das Menü der rechten Maustaste wiederholt den letzten Befehl und bietet an, was
mit der Auswahl geht. Auch die Ebenen links im Projektmanager haben eines:
alles auf der Ebene auswählen, die Auswahl dorthin legen, nur diese Ebene
zeigen, umbenennen, löschen.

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
| F2 | Auto (End-, Mittel-, Zentrums-, Schnitt- und Quadrantenpunkt) | F8 | Zentrum |
| F3 | Ortho | F9 | Schnittpunkt |
| F5 | Raster | F10 | Tangente |
| F6 | Endpunkt | F11 | Lot |
| F7 | Mitte | | |

Es genügt, das Element irgendwo zu berühren; gefangen wird der passende Punkt,
der entlang des Elements am nächsten liegt. Der Start- und Endpunkt eines
Vollkreises liegt oben. Auto ist beim Start ausgeschaltet. Die Tasten lassen
sich unter **Projekt → Tastenbelegung** ändern.

- **Schnittpunkt** gilt einmal: beide Elemente nacheinander anklicken, danach
  schaltet er sich aus. Treffen sich die Elemente nicht, zählt der Punkt, an
  dem sich ihre Verlängerungen schneiden.
- **Tangente** und **Lot** gelten auch für den ersten Punkt einer Linie. Das
  Element anklicken, dann den zweiten Punkt angeben; der Berührpunkt ergibt
  sich daraus.
- **Raster Ortho** öffnet das Fenster für den Rasterabstand in X und Y und die
  Schalter für Raster und Ortho.

![Fenster Raster und Ortho](bilder/raster-ortho.png)

## Zeichnen

![Reiter Geometrie](bilder/reiter-geometrie.png)

- Zahlenfelder: Auf einen der beiden Pfeile klicken ändert den Wert um einen Schritt.
  Mit gedrückter linker Maustaste auf einem Pfeil nach oben oder unten ziehen ändert
  ihn fortlaufend, auch über den Bildschirmrand hinaus.
- Ein Pfeil neben einem Knopf öffnet die Varianten, zum Beispiel alle Arten,
  einen Kreis zu zeichnen. Die zuletzt benutzte liegt danach auf dem Knopf.
- Ein geschlossener Linienzug wird automatisch zu einem Element. „Aufbrechen“
  im Reiter Bearbeiten zerlegt ihn wieder in einzelne Linien und Bögen.
- **Lochkreis** und **Ellipse** öffnen ein Fenster mit Vorschau. Nach OK den
  Mittelpunkt angeben. Die Ellipse besteht aus Bögen und lässt sich dadurch
  ohne Umwandlung fräsen.
- **Tiefe** gibt einer Geometrie eine Ausdehnung in Z. Sichtbar wird sie unter
  Ansicht → 3D.
- Neue Elemente landen auf der markierten Ebene. Gesperrte Ebenen lassen sich
  nicht wählen, Hilfslinien werden nie gefräst.

![Fenster Lochkreis](bilder/lochkreis.png)

### Text

![Fenster Text](bilder/text.png)

Text eingeben, Schrift, Höhe und Ausrichtung wählen, nach OK den Bezugspunkt
anklicken. Die Höhe gilt für Großbuchstaben. Bei „auf Länge einpassen“ füllt
die Zeile genau das angegebene Maß. Auf Wunsch läuft der Text an einer Linie,
einem Bogen oder einer Kontur entlang.

Gezeichnet werden die Umrisse der Buchstaben, also gewöhnliche Konturen, die
eine Gruppe bilden. **Text bearbeiten** ändert Wortlaut und Schrift
nachträglich; Lage und Größe nach Verschieben, Drehen oder Skalieren bleiben
erhalten. Einstrichige Gravurschriften gibt es nicht.

## Bearbeiten

![Reiter Bearbeiten](bilder/reiter-bearbeiten.png)

| Befehl | Wirkung |
|---|---|
| Mehrfach kopieren | mehrere Kopien mit gleichem Versatz |
| Reihe | Kopien in Spalten und Zeilen |
| Dehnen | am umschließenden Rechteck ziehen, Breite oder Höhe ändern |
| Verzerren | einzelne Ecken des umschließenden Rechtecks ziehen |
| Bruch | an einem Punkt teilen |
| Bruch mit Intervall | in Stücke mit festem Abstand oder in gleiche Teile zerlegen |
| Trimmen | an der nächsten Kreuzung abschneiden |
| Strecken | bis zu einer anderen Geometrie führen |
| Verlängern | ein Ende um ein Maß oder um Prozent länger oder kürzer machen |
| Bereich Schnitt | Geometrien an anderen Geometrien zerschneiden |
| Bereich Löschen | entfernen, was innerhalb einer Begrenzung liegt |
| Bereich Stutzen | entfernen, was außerhalb einer Begrenzung liegt |
| Gruppieren | ein Klick wählt alle Teile der Gruppe |

- **Abrunden** und **Fase** öffnen zuerst ein Fenster für die Maße. Bearbeitet
  werden einzelne Ecken oder alle passenden Ecken einer Kontur. „Ecken
  ausstellen“ erzeugt stattdessen Freimachungen.
- **Vereinigen, Abziehen, Schnittmenge, XOR:** alle geschlossenen Konturen
  anklicken, rechte Maustaste rechnet.
- **Drehen** zählt im Uhrzeigersinn.
- **Skalieren:** Das Häkchen „X/Y verriegeln“ in der Eingabeleiste bestimmt,
  ob ein gemeinsamer Faktor oder je einer für X und Y gilt.
- **Bereich Schnitt, Löschen, Stutzen:** zuerst die schneidenden Geometrien
  oder die Begrenzung wählen, rechte Maustaste, dann anklicken, was geändert
  werden soll.
- **Element-Typ ändern** macht aus Geometrie Konstruktion (Hilfslinien) und
  umgekehrt. „Nach Material“ setzt Länge und Breite des Rohteils auf die
  gewählte Fläche, „Von Material“ zeichnet den Umriss des Rohteils. „Von Text“
  macht aus einem Text gewöhnliche Konturen.

![Fenster Element-Typ ändern](bilder/element-typ.png)

## Ansicht

![Reiter Ansicht](bilder/reiter-ansicht.png)

- **Zoom Alles** zeigt die ganze Zeichnung, **Fenster** ein aufgezogenes
  Rechteck, **Vorher** den letzten Ausschnitt. Ein laufender Befehl geht danach
  weiter.
- **Grafik-Refresh** zeichnet neu und berechnet veraltete Fräsbahnen.
- **3D** zeigt Linien und Tiefen räumlich, **Shading** füllt die Flächen.
- **Auf Hell umschalten / Auf Dunkel umschalten** wechselt das Farbschema.
  Lightchip merkt sich die Wahl und richtet sich nicht nach den Farben des
  Betriebssystems.

  ![Programmfenster im hellen Farbschema](bilder/fenster-hell.png)

- **Anzeige-Optionen** bleiben eingeschaltet, bis man sie wieder abwählt, auch
  nach einem Neustart.

![Schattierte Ansicht mit Tiefen](bilder/shading.png)

| Anzeige-Option | Zeigt |
|---|---|
| Testwerkzeug | Pfeil an der Seite, auf der gefräst wird |
| Werkzeuge zeigen | Fräser in wahrer Größe am Anfang der Bahn |
| Eilgänge zeigen | Eilgangwege gestrichelt |
| Pfeile an NC-Pfaden | Fahrtrichtung auf den Fräsbahnen |
| Eilgänge in Weiß | Eilgänge weiß statt rot |
| Werkzeughalter zeigen | Spannzange und Halter in der 3D-Simulation |
| Material und Spannmittel als Körper | Rohteil und Spannmittel bei Shading |
| Konturbruchstellen | Kreuz am Anfangspunkt jeder Kontur |
| Nullpunkt bei Zoom Alles mit anzeigen | Nullpunkt bleibt immer im Bild |

## Vorlagen und Einstellungen

![Reiter Projekt](bilder/reiter-projekt.png)

- **Als Vorlage speichern** legt das offene Projekt mit Zeichnung, Rohteil,
  Maschine, Spannmitteln und Bearbeitungen als Zeichnungsvorlage ab. **Vorlage
  öffnen** beginnt daraus ein neues Projekt; die Vorlage bleibt unverändert.
- **Konfigurieren** fasst die Einstellungen des Programms zusammen: Länge der
  Dateiliste, Startbild, Suche nach neuen Versionen, Richtung des Mausrads,
  Hintergrund, Raster und Anzeige-Optionen.
- **Schriftarten** legt fest, mit welcher Schrift neue Texte beginnen.

![Fenster Konfigurieren](bilder/konfigurieren.png)

### Neue Version installieren

Beim Start fragt Lightchip bei GitHub nach, ob es eine neue freigegebene Version
gibt. Dann steht unten in der Statusleiste **Neue Version**. Ohne Internet
erscheint nichts, und alles läuft normal weiter.

1. **Neue Version** anklicken, dann **Aktualisieren**. Ohne diesen Klick wird
   nichts geladen und nichts installiert.
2. Ist das Projekt nicht gespeichert, fragt Lightchip nach.
3. Die Abfrage von Windows bestätigen. Ist Lightchip für alle Benutzer
   installiert, sind dafür Administratorrechte nötig.
4. Lightchip schließt sich, wird ersetzt und startet neu. Projekte, Werkzeuge,
   Maschinen und Einstellungen bleiben.

Unter Linux öffnet der Knopf die Seite zum Herunterladen.

Vor dem Installieren wird die Datei mit Größe und Prüfsumme verglichen, die
GitHub zu dieser Version nennt. So fällt eine unvollständige oder unterwegs
veränderte Datei auf. Wer die Version auf GitHub abgelegt hat, prüft das nicht;
Windows meldet deshalb weiter einen unbekannten Herausgeber.

Von Hand suchen: **Datei → Hilfe → Nach neuer Version suchen**. Abschalten, zum
Beispiel für einen PC, der nicht ins Internet soll: **Projekt → Konfigurieren →
Allgemein**. Die Einstellung gilt für den angemeldeten Benutzer.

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
- Werkzeuge, Materialien und Vorlagen gelten für alle Projekte und liegen im
  Benutzerordner: Windows `%LOCALAPPDATA%\Lightchip`, Linux
  `~/.local/share/Lightchip`. Ein Update überschreibt eigene Änderungen nicht.
- Maschinen, 3D-Modelle und eigene Bauteile gehören zum PC: Unter Windows liegen
  sie in `C:\ProgramData\Lightchip` und gelten für alle Benutzer dieses PCs. Sie
  werden nicht auf andere PCs übertragen, auch nicht bei gleichem Benutzernamen.
  Unter Linux liegen sie im Benutzerordner.
- Neue Projekte beginnen mit der Maschine, die auf diesem PC zuletzt gewählt war.
- Bis Version 0.9.31 hieß dieser Ordner `OpenMill`. Lightchip kopiert ihn beim
  ersten Start samt allen Einstellungen; der alte Ordner bleibt als Sicherung
  stehen und kann gelöscht werden, wenn alles da ist.
- Projekte haben die Endung `.lightchip`. Ältere Projekte mit `.omp` lassen sich
  weiter öffnen und speichern.

### Eigene Maschine anlegen

![Fenster Maschine](bilder/fenster-maschine.png)

**Simulation → Maschine** zeigt alle Werte der Maschine. **OK** ändert die
Maschine, die gerade eingestellt ist. **Speichern unter …** legt daraus eine neue
Maschine mit eigenem Dateinamen an und lässt die bisherige unverändert. Alle
gespeicherten Maschinen stehen unter **Projekt → Maschine & Rohteil** zur Auswahl.

### Maschine bauen

![Fenster Maschine bauen](bilder/maschine-bauen.png)

**Maschine bauen …** neben „3D-Modell“ setzt das Modell für die Simulation aus
einzelnen STL-Dateien zusammen:

1. Die Maschine fertig zusammengebaut zeichnen: in der Stellung X 0, Y 0, Z 0
   (Z 0 = unten), die Spindelmitte über dem Maschinennullpunkt, der Tisch nach
   +X und +Y.
2. Jede Baugruppe einzeln als STL speichern, ohne sie zu verschieben, am besten
   in den Ordner `Maschinenbauteile`. **Ordner öffnen** zeigt ihn. Unterordner je
   Maschine sind möglich.
3. Maschinengestell, X-, Y-, Z-Achse, Spindel und Werkzeugsensor laden. Ein Feld
   nimmt auch mehrere Dateien auf. Fehlt ein Teil, bleibt das Feld leer.
4. **Einheit der Dateien** wählen. Die angezeigte Größe muss zur Maschine passen.
   Zeigt der Tisch in die falsche Richtung, hilft **Drehung um Z**.
5. **OK** drücken, danach im Fenster „Maschine“ noch einmal **OK**. Die Maschine
   erscheint in der Simulation und ist auch nach einem Neustart wieder da.

Die Unterkante der Spindel gilt als Werkzeugaufnahme. Hat die Maschine schon ein
3D-Modell, stehen dessen Teile in den Feldern und lassen sich einzeln tauschen.
Hat ein neues Teil eine andere Einheit als die bisherigen, fragt Lightchip nach.
Die Dateien werden kopiert, die Originale bleiben liegen.

## Fräsbahnen

**Mit Vorlage:** Konturen wählen und links unter Vorlagen die passende
anwenden. Der Name nennt Fräserdurchmesser (D), Tiefe (T) und Aufmaß (AM), zum
Beispiel „Tasche D10 T20 AM0.5“. Das Werkzeug wird über den Durchmesser
gefunden. Ein Doppelklick öffnet eine Vorlage zum Ändern.

**Von Hand:**

1. „Taschen- und Inselfräsen“ oder „Kontur“ wählen.
2. Werkzeug, Ebenen, Zustellung und Bearbeitungsdaten einstellen.
3. Konturen wählen, rechte Maustaste legt die Bearbeitung an. Innere Konturen
   einer Tasche bleiben als Inseln stehen.

**Frässeite** legt fest, auf welcher Seite und in welche Richtung eine Kontur
gefräst wird. Voreingestellt sind geschlossene Konturen innen und im
Uhrzeigersinn. Das Fenster lässt sich auch öffnen, während man die Konturen
einer neuen Bearbeitung wählt; danach geht es dort weiter. Taschen tauchen voreingestellt senkrecht ein.

Bahnen erscheinen blau, Eilgänge rot gestrichelt. Nach Änderungen an der
Geometrie werden sie von selbst neu berechnet. Reihenfolge und Auswahl für den
G-Code stehen links unter Bearbeitungen.

## Simulation

Simuliert wird der erzeugte G-Code selbst oder eine geladene
G-Code-Datei. Die 3D-Ansicht zeigt den Materialabtrag in der Farbe des
Werkzeugs; ohne OpenGL 3.3 erscheint eine einfachere Darstellung.

Mit **Maschine sichtbar** fahren alle Achsen mit. Die Simulation beginnt am
Werkzeugwechselpunkt, fragt nach dem eingelegten Werkzeug und kehrt bei jedem
Wechsel und am Ende dorthin zurück. Der Knopf **Zum Anfang** stellt das
unbearbeitete Rohteil wieder her und die Spindel sofort an den Parkpunkt.

Stößt der Fräser oder die Z-Achse an den Tisch oder der Fräser an den
Werkzeugsensor oder ein Spannmittel, hält die Simulation genau dort an, bei jedem
Tempo, und färbt die beteiligten Teile rot. **Start** fährt weiter. Alle Kollisionen
des Programms stehen schon vorher in der Prüfliste, auch bei ausgeblendeter
Maschine oder ausgeblendeten Spannmitteln. Wer nur den Materialabtrag sehen will,
schaltet **Bei Kollision anhalten** aus.

Hat die gewählte Maschine kein 3D-Modell, prüft Lightchip nur den Fräser gegen
Tisch und Spannmittel und sagt das in der Liste. Kollisionen, die nur das gezeigte
Ersatzmodell findet, tragen den Zusatz „(Ersatzmodell)“.

Nicht geprüft werden die Spindel gegen Spannmittel, die Fahrt zum Werkzeugwechsel
und die Achsgrenzen. Unter „Maschine fahren“ lassen sich die Achsen von Hand
bewegen.

Geprüft werden Verfahrweg, Schneidenlänge, senkrechtes Eintauchen, Eilgang
durch Material sowie Drehzahl und Vorschub gegen die Werte der Maschine. Ein
Klick auf eine Meldung springt an die Stelle.

Bei G-Code aus anderen Programmen meldet die Liste jeden Satz, der nicht simuliert
werden kann, zum Beispiel Bögen mit R, Bohrzyklen, Fahrten mit G53 oder ein anderer
Nullpunkt mitten im Programm. Der Ort danach gilt als unbekannt, bis neue Koordinaten kommen; dazwischen wird kein
Material abgetragen und nichts auf Kollision geprüft.

Eigene 3D-Modelle von Maschinen entstehen mit **Maschine bauen** (siehe oben).
**Ordner Geometrien** öffnet ihren Ordner (`geometrie/maschinen`); der Aufbau der Dateien
steht dort in `LIESMICH.txt`.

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
