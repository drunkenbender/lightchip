# Mitarbeiten

Fehler und Wünsche bitte als [Issue](https://github.com/drunkenbender/lightchip/issues)
melden. Hilfreich sind Version, Betriebssystem, die Schritte bis zum Fehler und,
wenn möglich, die Projektdatei.

## Änderungen

1. Umgebung einrichten wie im [README](README.md#entwickeln) beschrieben.
2. Eigenen Branch anlegen, Änderung mit Test schreiben.
3. Vor dem Pull Request müssen diese Befehle ohne Fehler laufen:

   ```bash
   ruff check src tests
   mypy
   pytest
   ```

Dabei gilt:

- Die Ordner `core`, `cam`, `post`, `sim`, `io` und `image` kommen ohne Qt aus und
  sind strikt typisiert.
- Wer Fräsbahnen oder G-Code ändert, belegt das Ergebnis mit einem Test. Die
  Testabdeckung dieser Teile wird gemessen und hat eine Untergrenze.
- Texte der Oberfläche stehen auf Deutsch in `src/lightchip/ui/texts.py`.
- Neue Abhängigkeiten müssen mit der GPL 3 verträglich sein und gehören in
  [LIZENZEN.md](LIZENZEN.md).

## Installer

Auf `main` entstehen Installer und Release von selbst, wenn die Versionsnummer neu
ist; veröffentlichte Versionen werden nie ersetzt. Auf anderen Branches gibt
es sie auf Wunsch: unter **Actions → Tests → Run workflow** den Branch wählen oder
`[testversion]` in die letzte Commit-Nachricht schreiben. Mit `[installerprobe]`
werden sie nur gebaut und geprüft, die veröffentlichte Testversion bleibt.

## Lizenz

Beiträge stehen wie das ganze Programm unter der GNU GPL, nur Version 3.
