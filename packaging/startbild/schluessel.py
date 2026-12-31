"""Maul-Ringschlüssel SW 19 als fein aufgelöstes Netz (Maße in cm).

Die Form entsteht wie ein Gesenkschmiedeteil aus weich ineinander laufenden
Körpern (Abstandsfunktionen auf einem Raster), dazu eingelassene Felder und
erhabene Schrift im Schaft. Aufruf:  python schluessel.py ZIEL.npz [Rasterweite]
"""

import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes

JAW_X, RING_X = -7.2, 7.6
SW = 1.9
JAW_ANGLE = math.radians(15)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F = np.float32


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def slab(d2, z, half, r):
    """2D-Abstand d2 zu einer Platte mit gerundeten Kanten machen."""
    a, b = d2 + r, np.abs(z) - half + r
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def box2(x, y, cx, hx, hy, r):
    a, b = np.abs(x - cx) - hx + r, np.abs(y) - hy + r
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def text_mask(xs, ys, items):
    """Schrift als vorzeichenbehafteter Abstand auf dem xy-Raster (innen negativ)."""
    step = xs[1] - xs[0]
    img = Image.new("L", (len(xs), len(ys)), 0)
    for text, cx, height, spread in items:
        font = ImageFont.truetype(FONT, round(height / step / 0.73))
        widths = [font.getlength(c) + spread / step for c in text]
        px = (cx - xs[0]) / step - (sum(widths) - spread / step) / 2
        for c, w in zip(text, widths, strict=True):
            ImageDraw.Draw(img).text((px, len(ys) / 2), c, 255, font=font, anchor="lm")
            px += w
    on = np.asarray(img)[::-1].T > 127
    return ((distance_transform_edt(~on) - distance_transform_edt(on)) * step).astype(F)


def build(step):
    xs = np.arange(-9.7, 9.5, step, dtype=F)
    ys = np.arange(-2.4, 2.4, step, dtype=F)
    zs = np.arange(-0.75, 0.95, step, dtype=F)
    x, y = xs[:, None, None], ys[None, :, None]
    z = zs[None, None, :]

    # Maulkopf: rund, Backen laufen zu schräg abgesetzten Spitzen aus
    c, s = math.cos(JAW_ANGLE), math.sin(JAW_ANGLE)
    u = -((x - JAW_X) * c + y * s)  # in Öffnungsrichtung
    v = -(x - JAW_X) * s + y * c
    head = np.hypot(u * 0.97 + 0.1, v) - 2.08
    head = smax(head, 0.86 * u + 0.51 * np.abs(v) - 2.10, 0.25)
    head = smax(head, u - 1.78, 0.12)
    d = slab(head, z, 0.43, 0.10)

    # Schaft: zum Ring hin schmaler, seitlich gerundet, sanft in die Köpfe verlaufend
    half = 0.80 - (x + 5) * 0.0125
    shaft2 = np.maximum(np.abs(y) - half, np.maximum(-6.6 - x, x - 6.9))
    shaft = slab(shaft2, z, 0.33, 0.20)
    d = smin(d, shaft, 0.95)

    # Ring: etwas dicker und leicht gekröpft
    t = math.radians(9)
    xr = (x - RING_X) * math.cos(t) + (z - 0.06) * math.sin(t)
    zr = -(x - RING_X) * math.sin(t) + (z - 0.06) * math.cos(t)
    rr = np.hypot(xr, y)
    ring = slab(rr - 1.46, zr, 0.54, 0.16)
    d = smin(d, ring, 0.60)

    # Maulöffnung
    slot = np.maximum(np.abs(v) - SW / 2, -u - 0.35)
    slot = smin(slot, np.hypot(u + 0.05, v * 0.98) - SW / 2 - 0.0, 0.2)
    slot = np.where(u > 0.2, np.abs(v) - SW / 2, slot)
    d = smax(d, -slot, 0.05)

    # Zwölfkant mit Einführfase
    a = np.arctan2(y, xr)
    hexes = [rr * np.cos((a + o + math.pi / 6) % (math.pi / 3) - math.pi / 6)
             for o in (0, math.pi / 6)]
    bore = np.minimum(*hexes) - SW / 2
    bore = np.minimum(bore, (rr - 1.13 - (np.abs(zr) - 0.54)) * 0.7071)
    d = smax(d, -bore, 0.03)

    # Eingelassene Felder mit erhabener Schrift, auf beiden Seiten
    x2, y2 = xs[:, None], ys[None, :]
    hh = 0.80 - (x2 + 5) * 0.0125 - 0.19
    fields = np.minimum.reduce([
        np.maximum(box2(x2, y2, cx, hx, 5, 0.0), np.abs(y2) - hh) for cx, hx in
        ((-4.32, 0.42), (0.35, 4.05), (5.02, 0.42))])
    letters = text_mask(xs, ys, [("19", -4.32, 0.40, 0.02), ("CHROM", -2.82, 0.28, 0.05),
                                 ("LIGHTCHIP", 0.13, 0.42, 0.045), ("VANADIUM", 3.30, 0.25, 0.03),
                                 ("19", 5.02, 0.38, 0.02)])

    def ramp(q, w):
        t = np.clip(0.5 - q / w, 0, 1)
        return t * t * (3 - 2 * t)
    depth = 0.085 * ramp(fields, 0.07) * (1 - 0.75 * ramp(letters, 0.035))
    d = np.maximum(d, (np.abs(z) - (0.33 - depth[:, :, None]))
                   * np.where(depth[:, :, None] > 1e-3, 1, 0)
                   - np.where(depth[:, :, None] > 1e-3, 0, 9))
    d = gaussian_filter(d.astype(F), 0.9)
    verts, faces, _normals, _ = marching_cubes(d, 0.0, spacing=(step,) * 3)
    verts += (xs[0], ys[0], zs[0])
    return verts.astype(F), faces[:, ::-1].astype(np.int32)


if __name__ == "__main__":
    v, f = build(float(sys.argv[2]) if len(sys.argv) > 2 else 0.0125)
    np.savez(sys.argv[1], v=v, f=f)
    print(len(v), "Punkte", len(f), "Dreiecke", v.min(0), v.max(0))
