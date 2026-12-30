"""Gerenderte Bilder zu einer Datei packen, die OpenMill beim Start abspielt.

Aufruf:  python pack.py ORDNER_MIT_PNG     (braucht ffmpeg mit WebP)
Ergebnis: src/openmill/data/startanimation.zip (WebP-Bilder 0000.webp, 0001.webp …)
"""

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TARGET = Path(__file__).resolve().parents[2] / "src/openmill/data/startanimation.zip"
QUALITY = "82"


def main() -> None:
    source = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(source / "%04d.png"),
                        "-c:v", "libwebp", "-quality", QUALITY, "-f", "image2", "-start_number",
                        "0", f"{tmp}/%04d.webp"], check=True)
        files = sorted(Path(tmp).glob("*.webp"))
        # Ohne Kompression: WebP ist schon gepackt, und das Lesen geht schneller.
        with zipfile.ZipFile(TARGET, "w", zipfile.ZIP_STORED) as z:
            for f in files:
                z.write(f, f.name)
    print(f"{len(files)} Bilder, {TARGET.stat().st_size / 1e6:.1f} MB: {TARGET}")


if __name__ == "__main__":
    main()
