"""Helpers for the hills-and-countryside faces, on top of landkit and lib.

- Pal: draw with hex colours; it hands out legend characters as needed.
- sky(): a multi-stop sky as a backdrop sprite, plus the colour at any row.
- contrast reports for the panel clock and date against that sky.
- cloud(): a puffy cloud that drifts by fractions of a pixel (anti-aliased).
- fill_poly(): polygons rasterised at pixel centres (sails, roofs, fields).
- CBuilder: landkit.Builder that also keeps backdrop layers out of the calm
  zone and writes an 8x zoom of chosen frames for review.
"""
import pathlib
import json
import math
import os
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, DESIGNS, SCRATCH  # noqa: E402,F401
from lib import layer_masks, render_frames  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

ZOOM_DIR = os.path.join(SCRATCH, 'countryside')
CALM = (12, 4, 52, 25)   # x0, y0, x1, y1 inclusive: scenery starts at y 26 in this band

POOL = ([chr(c) for c in range(ord('a'), ord('z') + 1)] + [chr(c) for c in range(ord('A'), ord('Z') + 1)]
        + list(string.digits) + [chr(c) for c in range(0x3B1, 0x3CA)] + [chr(c) for c in range(0x391, 0x3AA)]
        + [chr(c) for c in range(0xC0, 0x100) if c not in (0xD7, 0xF7)] + [chr(c) for c in range(0x410, 0x450)]
        + [chr(c) for c in range(0x4E00, 0x5200)])


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexc([a[i] + (b[i] - a[i]) * t for i in range(3)])


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Pal:
    """Maps hex colours to legend characters; call it with a colour to get its char."""

    def __init__(self):
        self.by_hex, self.legend = {}, {}

    def __call__(self, h):
        h = h.upper()
        if h not in self.by_hex:
            c = POOL[len(self.by_hex)]
            self.by_hex[h] = c
            self.legend[c] = h
        return self.by_hex[h]


class Sky:
    """A sky of colour stops [(y, hex), ...] drawn row by row down to y_end."""

    def __init__(self, stops, y_end=64):
        self.stops = sorted(stops)
        self.y_end = y_end

    def at(self, y):
        s = self.stops
        if y <= s[0][0]:
            return s[0][1]
        for (y0, c0), (y1, c1) in zip(s, s[1:]):
            if y <= y1:
                return mix(c0, c1, (y - y0) / (y1 - y0))
        return s[-1][1]

    def layer(self, pal):
        g = Grid()
        for y in range(self.y_end):
            g.hline(0, 63, y, pal(self.at(y)))
        return sprite(g, pal.legend)


def text_contrast(sky, clock, date):
    """Worst contrast of the clock (glyph rows 6-16) and date (rows 18-22) against the sky."""
    c = min(contrast(clock, sky.at(y)) for y in range(6, 17))
    d = min(contrast(date, sky.at(y)) for y in range(18, 23))
    return round(c, 2), round(d, 2)


def fill_poly(g, pts, ch, only=None):
    """Fill a polygon, lighting pixels whose centres fall inside."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for y in range(int(math.floor(min(ys))) - 1, int(math.ceil(max(ys))) + 2):
        for x in range(int(math.floor(min(xs))) - 1, int(math.ceil(max(xs))) + 2):
            if inside(x, y, pts) and (only is None or only(x, y)):
                g.set(x, y, ch)


def inside(px, py, pts):
    n = len(pts)
    c = False
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def cloud(g, pal, sky, puffs, dx=0.0, shades=None, sub=4):
    """A puffy cloud: union of ellipses (cx, cy, rx, ry), drawn shifted by dx px.

    Pixels the cloud covers fully take a shade by height (lit top, grey base);
    partly covered edge pixels blend with the sky, so sub-pixel drift reads smooth.
    """
    top = min(cy - ry for cx, cy, rx, ry in puffs)
    bot = max(cy + ry for cx, cy, rx, ry in puffs)
    hi, mid, lo = shades or ('#FFF8EC', '#E9E4E2', '#C7C4CF')
    x0 = int(min(cx - rx for cx, cy, rx, ry in puffs) + dx) - 1
    x1 = int(max(cx + rx for cx, cy, rx, ry in puffs) + dx) + 2

    def covered(x, y):
        return any(((x - dx - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 for cx, cy, rx, ry in puffs)

    for y in range(int(top) - 1, int(bot) + 2):
        for x in range(x0, x1 + 1):
            n = 0
            for sy in range(sub):
                for sx in range(sub):
                    if covered(x + (sx + 0.5) / sub - 0.5, y + (sy + 0.5) / sub - 0.5):
                        n += 1
            cov = n / sub / sub
            if cov < 0.2:
                continue
            # height within the cloud, and whether the pixel above is open sky
            t = (y - top) / max(1.0, bot - top)
            above = covered(x, y - 1.0)
            base = hi if (not above and t < 0.7) else mid if t < 0.62 else lo
            if cov >= 0.75:
                col = base
            else:
                col = mix(sky.at(y), base, 0.3 + 0.5 * (cov - 0.2) / 0.55)
            g.set(x, y, pal(col))


class CBuilder(Builder):
    """Builder that also checks backdrop layers against the calm zone and writes a zoom."""

    def __init__(self, name, pal):
        super().__init__(name)
        self.pal = pal
        self.sky_layers = set()

    def add(self, layer, role, sky=False, only=None):
        if sky and only != 'art':
            self.sky_layers.add(len(self.layers))
        super().add(layer, role, only=only)

    def finish(self, background, text_colors, meta, speed_ms=150, frames=FRAMES, sky=None, zoom_frames=(0, 4, 8, 12)):
        if sky is not None:
            print('text contrast (clock, date):', text_contrast(sky, *text_colors))
        path, problems, code = super().finish(background, text_colors, meta, speed_ms, frames)
        sc = json.loads(pathlib.Path(path).read_text())
        extra = []
        x0, y0, x1, y1 = CALM
        for i, layer in enumerate(sc['layers']):
            if i in self.sky_layers:
                continue
            for f, m in enumerate(layer_masks(sc, i)):
                sub = m[y0:y1 + 1, x0:x1 + 1]
                if sub.any():
                    ys, xs = np.nonzero(sub)
                    extra.append(f'layer {i} ({self.roles[i]}) above y 26 in the clock band at '
                                 f'{[(int(a) + x0, int(b) + y0) for a, b in zip(xs, ys)][:4]} frame {f}')
                    break
        print('calm band (y<=25):', extra or 'clean')
        zoom(sc, self.name, zoom_frames)
        art = os.path.join(DESIGNS, self.name, 'art', 'scene.json')
        if os.path.exists(art):
            zoom(json.loads(pathlib.Path(art).read_text()), self.name + '-art', zoom_frames)
        return path, problems + extra, code


def zoom(sc, name, frames=(0, 8), scale=8):
    os.makedirs(ZOOM_DIR, exist_ok=True)
    fr = render_frames(sc)
    ims = [Image.fromarray(fr[k % len(fr)]).resize((64 * scale, 64 * scale), Image.NEAREST) for k in frames]
    gap = 6
    sheet = Image.new('RGB', (len(ims) * 64 * scale + (len(ims) - 1) * gap, 64 * scale), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * (64 * scale + gap), 0))
    out = os.path.join(ZOOM_DIR, f'{name}-zoom.png')
    sheet.save(out)
    print('zoom:', out)
    return out


def crop_zoom(name, box, frames=(0, 4, 8, 12), scale=10):
    """Zoom of one region over several frames (for checking motion)."""
    sc = json.loads(pathlib.Path(os.path.join(DESIGNS, name, 'scene.json')).read_text())
    fr = render_frames(sc)
    x0, y0, x1, y1 = box
    w, h = x1 - x0 + 1, y1 - y0 + 1
    ims = [Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1]).resize((w * scale, h * scale), Image.NEAREST) for k in frames]
    gap = 4
    sheet = Image.new('RGB', (len(ims) * w * scale + (len(ims) - 1) * gap, h * scale), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * (w * scale + gap), 0))
    out = os.path.join(ZOOM_DIR, f'{name}-crop.png')
    sheet.save(out)
    return out


def stagger_ok(frames_a, frames_b, shift):
    """True when two frame lists, b shifted by `shift`, never come within 1 px."""
    for k in range(len(frames_a)):
        a = set(frames_a[k].lit())
        bb = set(frames_b[(k - shift) % len(frames_b)].lit())
        if any((x + dx, y + dy) in bb for (x, y) in a for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            return False
    return True


def clear_of(frames, static_pts, margin=1):
    """Frames whose lit pixels come within `margin` px of static_pts (index list)."""
    s = set(static_pts)
    bad = []
    for k, g in enumerate(frames):
        if any((x + dx, y + dy) in s for (x, y) in g.lit()
               for dx in range(-margin, margin + 1) for dy in range(-margin, margin + 1)):
            bad.append(k)
    return bad
