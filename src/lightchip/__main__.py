"""Programmstart: ``python -m lightchip`` oder der Befehl ``lightchip``.

Aufruf::

    lightchip                      Programm starten
    lightchip teil.lightchip       Programm starten und Projekt öffnen
                                  (so öffnet auch ein Doppelklick auf die Datei)
    lightchip --smoke-test x.anc   Selbsttest ohne Fenster: Beispielprojekt
                                  öffnen, G-Code nach x.anc schreiben, Ende
    lightchip --alte-version-entfernen
                                  nur Windows, ruft das Setup auf: alte Installation
                                  im Benutzerordner entfernen, Ende
    lightchip --version            Versionsnummer ausgeben
"""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    """Startet die Oberfläche und gibt den Rückgabewert der Qt-Ereignisschleife zurück."""
    args = list(sys.argv if argv is None else argv)
    if "--version" in args[1:]:
        from lightchip import __version__

        if sys.stdout is not None:
            print(__version__)
        return 0
    if "--smoke-test" in args[1:]:
        i = args.index("--smoke-test")
        out = args[i + 1] if i + 1 < len(args) else "lightchip-selbsttest.anc"
        # Qt erst hier importieren: so bleibt ``import lightchip`` ohne Oberfläche nutzbar.
        from lightchip.ui.app import smoke_test

        return smoke_test(out)
    from lightchip.old_install import remove_old_install

    if "--alte-version-entfernen" in args[1:]:
        remove_old_install(wait=True)
        return 0
    remove_old_install()
    from lightchip.ui.app import run

    return run(args)


if __name__ == "__main__":
    sys.exit(main())
