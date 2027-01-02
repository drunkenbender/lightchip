# Lightchip

Lightchip ist ein CAD/CAM-Programm. Es führt in einem einzigen Programm vom
Foto oder von der Zeichnung bis zum fertigen G-Code:
**zeichnen, Bild vektorisieren, Fräsbahnen anlegen, simulieren, G-Code
ausgeben**. Typische Werkstücke sind Schaumstoffeinlagen, in denen jedes
Werkzeug seine passend gefräste Tasche hat (Shadowboards).

Das Programm arbeitet in 2D und 2,5D, läuft ohne Internet und ohne Cloud auf
Windows 11 und Linux Mint 22.3 und liegt vollständig als Quellcode vor
(Python, Qt). Der frühere Name war OpenMill.

![Fräsbahnen einer Werkzeugtafel](docs/bilder/fraesbahnen.png)

## Merkmale

- **Ein Programm statt mehrerer.** Vektorisieren, Konstruieren, Fräsbahnen
  und Prüfen brauchen keinen Wechsel zwischen verschiedenen Anwendungen.
- **Bedienung.** Erst den Befehl wählen, dann die Elemente anklicken, mit der
  rechten Maustaste abschließen.
- **Simulation.** Sie zeigt die Maschine mit allen Achsen und hält
  bei einer Kollision an. Fehler werden am Bildschirm sichtbar, nicht an der
  Fräse.
- **Offen und anpassbar.** Werkzeuge, Materialien, Vorlagen, Maschinen und das
  G-Code-Format liegen in lesbaren Dateien.

## Ablauf von der Zeichnung zum G-Code

1. **Vorlage laden:** Foto oder Scan einfügen, Maßstab über zwei Punkte
   festlegen, Material nach Farbe oder Helligkeit erkennen und die Konturen
   übernehmen. Alternativ zeichnen oder eine DXF-Datei öffnen.
2. **Konstruieren:** Konturen ergänzen, aufweiten, vereinigen, abrunden.
3. **Rohteil und Maschine** festlegen.
4. **Fräsbahnen anlegen:** eine Vorlage anwenden oder Tasche und Kontur von
   Hand einstellen.
5. **Simulieren und prüfen:** Materialabtrag in 3D, Laufzeit, Warnungen.
6. **G-Code speichern** (`.anc`) und an der Maschine mit cncGraF ausführen.

## Funktionen

| Bereich | Umfang |
|---|---|
| Zeichnen | Linien, Konturzüge, Kreise, Bögen, Rechtecke, Langloch, Vieleck, Lochkreis, Ellipse, Text; Eingabe per Maus oder Koordinaten; Ebenen; Objektfänge mit Tasten |
| Bearbeiten | Verschieben, Kopieren, Drehen, Spiegeln, Skalieren, Dehnen, Verzerren, Reihe, Trimmen, Strecken, Verlängern, Bruch, Abrunden, Fase, Offset, Konturzug aufbrechen, Vereinigen/Abziehen/Schnittmenge/XOR, Bereiche schneiden und stutzen, Gruppieren, Element-Typ ändern, Messen; alles rückgängig machbar |
| Ansicht | Zoom, 3D-Drahtmodell, schattierte Ansicht, Anzeige-Optionen, einstellbares Raster |
| Bild vektorisieren | PNG, JPG, BMP, TIFF; Erkennung nach Farbe oder Helligkeit, Ausgleich für ungleichmäßiges Licht, Rauschfilter, Glättung, rote Vorschau |
| Fräsbahnen | Konturparallele Taschen mit Inseln; Konturfräsen innen, außen oder auf der Linie mit Aufmaß, Anfahrbogen und Haftstellen; 27 mitgelieferte Vorlagen, eigene Vorlagen |
| Werkzeuge | Bibliothek mit Schnittdaten je Material; Schaumstofffräser vhf DS-FO mit 3, 6 und 10 mm |
| Simulation | Materialabtrag in 3D, bewegte Maschine, Werkzeugwechsel-Ablauf, Spannmittel, Kollisionsstopp, Laufzeit, Handfahren |
| G-Code | DIN-Format für cncGraF; vorhandene Programme lassen sich laden und simulieren |
| Dateien | Projekt `.lightchip` (früher `.omp`), Zeichnungsvorlagen, DXF lesen und schreiben, G-Code `.anc` |

![Simulation mit der HAASE AL1065](docs/bilder/maschine.png)

## Unterstützte Maschinen

| Maschine | Verfahrweg X × Y × Z | Stand |
|---|---|---|
| HAASE AL1065 Profi | 1055 × 660 × 124 mm | vollständiges Profil mit 3D-Modell |
| HAASE AL1290 Profi | 1270 × 925 × 124 mm | Profil ohne 3D-Modell, Höchstdrehzahl noch offen |

Beide Maschinen werden über cncGraF gesteuert, die Werkzeuge von Hand
gewechselt. Werkstücknullpunkt, Parkposition und Werkzeugmesspunkt dienen in
Lightchip nur der Simulation. Der G-Code enthält ausschließlich die
Bearbeitung des Werkstücks, das Einrichten übernimmt cncGraF.

## Stand

Aktuelle Version: **0.9.34**. Der Weg vom Foto bis zum G-Code ist durchgängig
nutzbar. Gefräst wurde mit einem Programm aus Lightchip noch nicht; die
[Abnahme an der Maschine](docs/ABNAHME.md) steht aus.

Noch nicht enthalten:

- Bohren als eigene Bearbeitung, einstrichige Gravurschriften
- Zwischenablage
- mitgelieferte Fräsvorlagen unter 3 mm und über 30 mm Tiefe
- 3D-Modell und Höchstdrehzahl der AL1290, Höhenraster der Z-Achse

Der Verlauf aller Versionen steht in [CHANGELOG.md](CHANGELOG.md).

## Installieren

| System | Herunterladen | Vorgehen |
|---|---|---|
| Windows 11 | [Lightchip-Windows.zip](https://github.com/drunkenbender/lightchip/releases/latest/download/Lightchip-Windows.zip) | ZIP öffnen, Setup-Datei doppelklicken. Standard: für alle Benutzer unter `C:\Program Files\Lightchip` (Administratorrechte/UAC); alternativ nur für mich. |
| Linux Mint 22.3 | [Lightchip-Linux.zip](https://github.com/drunkenbender/lightchip/releases/latest/download/Lightchip-Linux.zip) | ZIP entpacken, `.deb`-Datei doppelklicken, „Paket installieren“ |

Die Links führen immer zur aktuellen Version. Alle Versionen stehen unter
[Releases](https://github.com/drunkenbender/lightchip/releases). Die
„Testversion“ dort ist ein Zwischenstand aus der Entwicklung; sie enthält auch
Pakete ohne Installation (`Lightchip-Windows.zip`, AppImage).

Liegt Lightchip bis 0.9.32 im Benutzerordner, ersetzt das neue Setup diese
Installation. Projekte, Werkzeuge und Einstellungen bleiben erhalten. Zum Starten
des Programms sind keine Administratorrechte nötig.

Wer noch eine Version mit dem früheren Namen OpenMill hat (bis 0.9.31),
installiert einfach darüber: Die alte Installation wird entfernt, Einstellungen,
Werkzeuge und Maschinen werden übernommen, Projekte mit der Endung `.omp` lassen
sich weiter öffnen.

Zum Ausprobieren: Reiter **Projekt → Beispielprojekt öffnen**. Die Bedienung
beschreibt [docs/BEDIENUNG.md](docs/BEDIENUNG.md).

Ab 0.9.34 meldet Lightchip beim Start, wenn es eine neue Version gibt, und
installiert sie unter Windows auf Klick. Die Suche fragt bei GitHub nach und lässt
sich abschalten: **Projekt → Konfigurieren → Allgemein**.

## Entwickeln

Voraussetzung ist Python 3.12, unter Linux Mint zusätzlich
`sudo apt install python3-venv libxcb-cursor0`.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux:    source .venv/bin/activate
pip install -e ".[dev]"
python -m lightchip        # Programm starten
pytest                    # Tests
ruff check src tests      # Stil
mypy                      # Typen (alles außer der Oberfläche strikt)
pytest --cov              # Tests mit Testabdeckung
```

Für einen Rechner ohne Internet die Pakete vorher auf einem gleichen System
laden (`pip download -d pakete setuptools wheel ".[dev]"`) und dort mit
`pip install --no-index --find-links pakete -e ".[dev]"` installieren.

```
src/lightchip/
  core/      Geometriekern ohne Qt: Elemente, Dokument mit Rückgängig, Fangen
  cam/       Werkzeuge, Rohteil, Maschine, Vorlagen, Fräsbahnen
  post/      Postprozessor: Bahnen zu G-Code (Vorlagen in post/templates)
  sim/       G-Code lesen, Materialabtrag, Prüfungen, Laufzeit
  io/        Projektdatei (.lightchip) und DXF
  image/     Bild vektorisieren
  ui/        Oberfläche; nur hier wird Qt (PySide6) importiert
  data/      Vorgaben: Werkzeuge, Materialien, Vorlagen, Maschinen, 3D-Modelle
packaging/   Installer für Windows, Pakete für Linux, Startbild
tests/       gegliedert wie src/
```

Alle Maße sind in mm, Winkel in Grad, Y zeigt nach oben. Die Texte der
Oberfläche stehen in `src/lightchip/ui/texts.py`. Installer und Pakete baut
`.github/workflows/tests.yml` für jeden Stand auf `main` und prüft sie mit
einem Selbsttest (`Lightchip --smoke-test datei.anc`); danach veröffentlicht
`packaging/release.sh` sie als Release. Andere Branches werden nur getestet.
Eine Testversion mit Installern entsteht dort auf Wunsch, siehe
[CONTRIBUTING.md](CONTRIBUTING.md).


## Sicherheit an der Maschine

Jedes neue Programm zuerst simulieren, dann mit erhöhtem Werkstücknullpunkt
und reduziertem Eilgang in der Luft fahren. Lightchip ersetzt diese Prüfung
nicht. G-Code aus Versionen vor 0.9.15 muss neu erzeugt werden, weil sehr
kleine Bögen dort als Vollkreis ausgegeben werden konnten.

## Lizenz

Copyright (C) 2026 drunkenbender

Lightchip ist freie Software unter der GNU General Public License, Version 3
(nur diese Version, `GPL-3.0-only`). Jeder darf das Programm benutzen,
untersuchen, ändern und weitergeben. Wer es weitergibt, auch verändert, muss
das unter derselben Lizenz tun und den Quellcode mitliefern oder anbieten. Es
gibt keine Gewährleistung. Es gilt der englische Text in [LICENSE](LICENSE).

Die Lizenzen der verwendeten Pakete und Symbole stehen in
[LIZENZEN.md](LIZENZEN.md).
