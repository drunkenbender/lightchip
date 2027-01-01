#!/usr/bin/env bash
# Veröffentlicht die Installationsdateien der aktuellen Version auf GitHub.
#
# Aufruf: packaging/release.sh <ordner mit den gebauten Paketen> <commit>
# Erwartet im Ordner: Lightchip-Setup.exe und lightchip_<version>_amd64.deb
# Ergebnis: Release v<version> mit Lightchip-Windows.zip und Lightchip-Linux.zip.
# Gibt es das Release schon, werden seine Dateien ersetzt. Die Namen der
# ZIP-Dateien bleiben gleich, damit die Links im README immer stimmen.
# Mit NUR_PACKEN=1 entstehen nur die ZIP-Dateien im aktuellen Ordner.
set -euo pipefail

PAKETE="$1"
COMMIT="$2"
# Die Pakete können in Unterordnern liegen (im CI: pakete/dist/).
SETUP="$(find "$PAKETE" -name Lightchip-Setup.exe | head -1)"
DEB="$(find "$PAKETE" -name 'lightchip_*_amd64.deb' | head -1)"
[ -f "$SETUP" ] || { echo "Fehlt: Lightchip-Setup.exe"; exit 1; }
[ -f "$DEB" ] || { echo "Fehlt: lightchip_<version>_amd64.deb"; exit 1; }
VERSION="$(basename "$DEB")"
VERSION="${VERSION#lightchip_}"
VERSION="${VERSION%_amd64.deb}"
TAG="v$VERSION"

ARBEIT="$(mktemp -d)"
trap 'rm -rf "$ARBEIT"' EXIT
cp "$SETUP" "$ARBEIT/Lightchip-$VERSION-Setup.exe"
cp "$DEB" "$ARBEIT/Lightchip-$VERSION.deb"
rm -f Lightchip-Windows.zip Lightchip-Linux.zip
# -0: Die Pakete sind schon gepackt, nochmal packen bringt nichts.
zip -0 -j -q Lightchip-Windows.zip "$ARBEIT/Lightchip-$VERSION-Setup.exe"
zip -0 -j -q Lightchip-Linux.zip "$ARBEIT/Lightchip-$VERSION.deb"
[ -z "${NUR_PACKEN:-}" ] || exit 0

cat > "$ARBEIT/text.md" <<TEXT
**Windows 11:** \`Lightchip-Windows.zip\` herunterladen, öffnen und \`Lightchip-$VERSION-Setup.exe\` doppelklicken. Administratorrechte sind nicht nötig. Meldet Windows einen unbekannten Herausgeber: „Weitere Informationen“, dann „Trotzdem ausführen“.

**Linux Mint 22.3:** \`Lightchip-Linux.zip\` herunterladen, entpacken, \`Lightchip-$VERSION.deb\` doppelklicken und „Paket installieren“ wählen.

Was neu ist, steht im [Versionsverlauf](https://github.com/$GH_REPO/blob/$TAG/CHANGELOG.md). Der Quellcode dieser Version liegt unten als „Source code“ bei. Lizenz: GPL-3.0-only.
TEXT

if gh api "repos/$GH_REPO/releases/tags/$TAG" >/dev/null 2>&1; then
  gh api -X PATCH "repos/$GH_REPO/git/refs/tags/$TAG" -f sha="$COMMIT" -F force=true >/dev/null
  gh release upload "$TAG" Lightchip-Windows.zip Lightchip-Linux.zip --clobber
  gh release edit "$TAG" --title "Lightchip $VERSION" --notes-file "$ARBEIT/text.md" --latest
else
  gh release create "$TAG" Lightchip-Windows.zip Lightchip-Linux.zip --target "$COMMIT" \
    --title "Lightchip $VERSION" --notes-file "$ARBEIT/text.md" --latest
fi
