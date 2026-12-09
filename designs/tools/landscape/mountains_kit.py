"""Helpers for the mountains group, on top of landkit/lib.

Drawing happens on a Canvas of hex colours; `layer()` turns one canvas (or a
list of per-frame canvases) into a sprite layer with an automatic legend.
"""
import io
import pathlib
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from landkit import (Builder, Grid, sprite, anim_sprite, noise, smooth, FRAMES, DESIGNS, scratch_dir)  # noqa: E402,F401
from lib import render_frames  # noqa: E402
from landkit import FRAMES as _F  # noqa: E402,F401

TAU = 2 * math.pi
CALM = (12, 4, 52, 25)  # x0, y0, x1, y1 inclusive: nothing but sky here (y 25 kept as a buffer)

POOL = ("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$%&*+-=@^~:;!?<>()[]{}|/_"
        + ''.join(chr(c) for c in range(0x3B1, 0x3CA))  # greek lower
        + ''.join(chr(c) for c in range(0x391, 0x3AA) if c != 0x3A2)
        + ''.join(chr(c) for c in range(0x430, 0x450))  # cyrillic lower
        + ''.join(chr(c) for c in range(0x410, 0x430)))


# ---------------------------------------------------------------- colour

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexc([a[i] + (b[i] - a[i]) * t for i in range(3)])


def mul(a, f):
    return hexc([v * f for v in rgb(a)])


def grad(top, bottom, y):
    """The colour a background gradient gives row y."""
    return mix(top, bottom, y / 63)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self):
        self.px = {}

    def set(self, x, y, col):
        x, y = int(round(x)), int(round(y))
        if col and 0 <= x < 64 and 0 <= y < 64:
            self.px[(x, y)] = col

    def get(self, x, y):
        return self.px.get((int(round(x)), int(round(y))))

    def clear(self, x, y):
        self.px.pop((int(round(x)), int(round(y))), None)

    def hline(self, x0, x1, y, col):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, col)

    def vline(self, x, y0, y1, col):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, col)

    def rect(self, x, y, w, h, col):
        for yy in range(y, y + h):
            self.hline(x, x + w - 1, yy, col)

    def line(self, x0, y0, x1, y1, col):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.set(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, col)

    def ellipse(self, cx, cy, rx, ry, col, only=None):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and (only is None or only(x, y)):
                    self.set(x, y, col)

    def blit(self, rows, x0, y0, legend, flip=False):
        for ry, row in enumerate(rows):
            if flip:
                row = row[::-1]
            for rx, ch in enumerate(row):
                if ch not in '. ':
                    self.set(x0 + rx, y0 + ry, legend[ch])

    def paste(self, other):
        self.px.update(other.px)

    def copy(self):
        c = Canvas()
        c.px = dict(self.px)
        return c

    def lit(self):
        return set(self.px)

    def bbox(self):
        xs = [p[0] for p in self.px]
        ys = [p[1] for p in self.px]
        return min(xs), min(ys), max(xs), max(ys)


def layer(canvases, opacity=None):
    """A sprite layer from one canvas, or an animated one from a list (one per frame)."""
    many = isinstance(canvases, (list, tuple))
    frames = list(canvases) if many else [canvases]
    cols = sorted({c for f in frames for c in f.px.values()})
    assert len(cols) <= len(POOL), f"{len(cols)} colours"
    key = {c: POOL[i] for i, c in enumerate(cols)}
    legend = {POOL[i]: c for i, c in enumerate(cols)}
    grids = []
    for f in frames:
        g = Grid()
        for (x, y), c in f.px.items():
            g.set(x, y, key[c])
        grids.append(g)
    if many:
        return anim_sprite(grids, legend, opacity)
    return sprite(grids[0], legend, opacity)


def frames_of(fn, n=FRAMES):
    out = []
    for k in range(n):
        c = Canvas()
        fn(c, k, k / n)
        out.append(c)
    return out


def calm_violations(*canvases, calm=CALM):
    x0, y0, x1, y1 = calm
    bad = []
    for c in canvases:
        fl = c if isinstance(c, (list, tuple)) else [c]
        for f in fl:
            bad += [p for p in f.px if x0 <= p[0] <= x1 and y0 <= p[1] <= y1]
    return sorted(set(bad))


def assert_calm(*canvases):
    bad = calm_violations(*canvases)
    assert not bad, f"calm zone: {bad[:8]} ({len(bad)})"


# ---------------------------------------------------------------- mountains

def tent_top(peaks, x):
    """Highest skyline over tents (px, py, slope_left, slope_right); returns (top, index)."""
    best, bi = 999.0, -1
    for i, p in enumerate(peaks):
        px, py, sl, sr = p[:4]
        t = py + (px - x) * sl if x < px else py + (x - px) * sr
        if t < best:
            best, bi = t, i
    return best, bi


def massif(c, peaks, base_y, pal, light=-1, snow_y=99, k=0, jag=1.2, jag_scale=3.0, cap=1, fingers=6,
           x0=0, x1=63, lean=None, haze=None, haze_rows=0, cracks=0.06, outcrops=0.006, ledges=0.0, slant=0.0, keep=None):
    """Jagged mountains filled down to base_y.

    peaks: (px, py, slope_left, slope_right) summits; the skyline is the highest tent plus noise.
    pal: keys W (snow highlight), S (lit snow), s (shadow snow), R (lit rock), r (shadow rock), k (dark rock).
    light: -1 lit from the left, +1 from the right.  Each summit has a ridge running down
    (lean px per row, per peak) that divides its lit face from its shadow face.
    snow_y: snowline (absolute y); fingers: length of snow runs in gullies below it.
    haze: blend the lowest haze_rows rows toward this colour.  keep(x, y) may veto pixels.
    Returns {x: top}.
    """
    tops = {}
    for x in range(x0, x1 + 1):
        t, i = tent_top(peaks, x)
        px, py = peaks[i][0], peaks[i][1]
        damp = min(1.0, abs(x - px) / 2.5)
        t += damp * jag * ((smooth(x, k, jag_scale) - 0.5) * 2 + 0.6 * (smooth(x, k + 3, jag_scale / 2.2) - 0.5))
        top = int(round(t))
        tops[x] = top
        ln = (lean[i] if lean else 0.0)
        line_snow = snow_y + 2.2 * (smooth(x, k + 5, 2.6) - 0.5) * 2
        run = max(0.0, smooth(x, k + 9, 1.6) - 0.52) * 2.2 * fingers
        for y in range(top, base_y + 1):
            if keep and not keep(x, y):
                continue
            ridge_x = px + ln * (y - py) + 0.8 * (smooth(y, k + 11 + i, 3.0) - 0.5)
            lit = (x - ridge_x) * light > 0 if abs(x - ridge_x) > 0.3 else light > 0
            d = y - top
            if slant:
                # gullies radiate from the summit: follow each streak outward as it descends
                gx = x - (y - py) * slant * (1 if x >= px else -1)
                run = max(0.0, smooth(gx, k + 9, 1.6) - 0.52) * 2.2 * fingers
            snowy = (y < line_snow) or (y < line_snow + run) or (d < cap and top < snow_y + 3)
            if not snowy and ledges and y < base_y - 4:
                # snow lying on ledges: short slanting dashes, more of them on the lit face
                on_line = (y + 0.5 * x * light + 64) % 4 < 1
                snowy = on_line and smooth(x, k + 31 + y, 1.8) < (ledges if lit else ledges * 0.45)
            if snowy:
                if lit:
                    col = pal['W'] if (d == 0 or (d == 1 and noise(x, y, k) < 0.4)) else pal['S']
                else:
                    col = pal['s']
                # a rock outcrop or two inside the snow
                if d > 1 and noise(x, y, k + 21) < outcrops:
                    col = pal['R'] if lit else pal['r']
            else:
                if lit:
                    col = pal['R']
                    if noise(x, y // 2, k + 13) < cracks:
                        col = pal['r']
                else:
                    col = pal['r']
                    if noise(x, y, k + 17) < cracks * 0.8 or y >= base_y - 1:
                        col = pal['k']
            if haze and y > base_y - haze_rows:
                col = mix(col, haze, (y - (base_y - haze_rows)) / (haze_rows + 1) * 0.8)
            c.set(x, y, col)
    return tops


# ---------------------------------------------------------------- trees

def pine(c, x, base_y, h, dark, mid, light=None, trunk=None, lit_side=-1):
    """A conifer of height h whose lowest boughs end at base_y (trunk below if given)."""
    top = base_y - h + 1
    for i in range(h):
        y = top + i
        half = int((i + 1) * 0.42)
        if i > 2 and i % 3 == 0:
            half = max(0, half - 1)
        for dx in range(-half, half + 1):
            col = mid
            if dx * lit_side > 0 and abs(dx) >= half - 0 and half > 0:
                col = light or mid
            elif dx * lit_side < 0 and abs(dx) == half:
                col = dark
            if i == 0:
                col = light or mid
            c.set(x + dx, y, col)
    if trunk:
        c.set(x, base_y + 1, trunk)


def treeline(c, x0, x1, base_y, hmin, hmax, k, dark, mid, light=None, step=2, fill=None, hfn=None, keep=None):
    """A row of pines on base_y; fill paints solid forest under their skirts down to base_y."""
    xs = list(range(x0, x1 + 1, step))
    for j, x in enumerate(xs):
        xx = x + (1 if noise(j, 1, k) > 0.7 else 0)
        h = hfn(xx) if hfn else hmin + int(noise(j, 2, k) * (hmax - hmin + 1))
        if keep and not keep(xx, base_y - h + 1):
            continue
        pine(c, xx, base_y, h, dark, mid, light)
    if fill:
        for x in range(x0 - 1, x1 + 2):
            for y in range(base_y - 1, base_y + 1):
                c.set(x, y, fill)


# ---------------------------------------------------------------- composites and water

def composite(background, layers, frames=1):
    """Render layers over the background with pixoo preview; returns a list of HxWx3 arrays."""
    sc = {"schema": "pixoo-scene/v1", "background": background, "frames": frames, "speed_ms": 150,
          "layers": layers}
    return render_frames(sc)


def reflection(img, water_y, y_end, water, k, tint=0.35, dim=0.85, amp=0.55, streaks=(), x0=0, x1=63,
               keep=None, n=FRAMES):
    """Frame k of a still-water mirror of img (rows above water_y) drawn on rows water_y..y_end.

    Rows shimmer sideways by at most a pixel; streaks are (y, x, length, drift) light lines.
    """
    c = Canvas()
    u = k / n
    for y in range(water_y, y_end + 1):
        sy = 2 * water_y - 1 - y
        if sy < 0:
            continue
        depth = y - water_y
        a = amp * min(1.0, 0.4 + depth / 10)
        dx = int(round(a * math.sin(TAU * u + y * 1.7) + 0.25 * math.sin(TAU * 2 * u + y * 0.6)))
        for x in range(x0, x1 + 1):
            if keep and not keep(x, y):
                continue
            sx = min(63, max(0, x + dx))
            src = hexc(img[sy][sx])
            col = mul(mix(src, water, tint + min(0.25, depth * 0.012)), dim)
            c.set(x, y, col)
    for (sy, sx, ln, drift, col) in streaks:
        off = drift * math.sin(TAU * u)
        for i in range(ln):
            x = int(round(sx + off)) + i
            if c.get(x, sy) and (not keep or keep(x, sy)):
                c.set(x, sy, mix(c.get(x, sy), col, 0.55 if i in (0, ln - 1) else 0.8))
    return c


# ---------------------------------------------------------------- sky things

def stack(b, version):
    """The layers of a Builder as the face or the art version will draw them."""
    skip = 'art' if version == 'face' else 'face'
    return [l for l, _, o in b.items if o != skip]


def cloud(c, cx, cy, parts, body, top=None, bottom=None):
    """A soft cloud of ellipses (dx, dy, rx, ry): lit top row, shaded bottom row."""
    blob = Canvas()
    for dx, dy, rx, ry in parts:
        blob.ellipse(cx + dx, cy + dy, rx, ry, body)
    for (x, y) in list(blob.lit()):
        if top and (x, y - 1) not in blob.px:
            blob.set(x, y, top)
        elif bottom and (x, y + 1) not in blob.px:
            blob.set(x, y, bottom)
    c.paste(blob)
    return blob


def flap(c, x, y, k, phase, col, period=8):
    """A distant bird beating its wings slowly: up, level, down, level."""
    p = ((k + phase) % period) * 4 // period
    if p == 0:
        c.blit(["b.b", ".b."], x - 1, y - 1, {"b": col})
    elif p == 2:
        c.blit([".b.", "b.b"], x - 1, y - 1, {"b": col})
    else:
        c.blit(["bbb"], x - 1, y, {"b": col})


# ---------------------------------------------------------------- review

def _frames(scene_path, want):
    with tempfile.TemporaryDirectory() as d:
        g = os.path.join(d, 'o.gif')
        subprocess.run(['pixoo', '-q', 'preview', scene_path, '-o', g, '--scale', '1'], check=True,
                       stdout=subprocess.DEVNULL)
        im = Image.open(io.BytesIO(pathlib.Path(g).read_bytes()))
        fr = {}
        i = 0
        try:
            while True:
                if i in want:
                    fr[i] = im.convert('RGB').copy()
                i += 1
                im.seek(i)
        except EOFError:
            pass
    return [fr[i] for i in want if i in fr]


def zoom(slug, frames=(0, 8), scale=8, out=None):
    """Face (top row) and art version (bottom row) frames, upscaled, for a close look."""
    rows = [_frames(os.path.join(DESIGNS, slug, 'scene.json'), frames)]
    art = os.path.join(DESIGNS, slug, 'art', 'scene.json')
    if os.path.exists(art):
        rows.append(_frames(art, frames))
    W = 64 * scale
    sheet = Image.new('RGB', (len(frames) * (W + 8) - 8, len(rows) * (W + 8) - 8), (30, 30, 30))
    for r, fr in enumerate(rows):
        for j, f in enumerate(fr):
            sheet.paste(f.resize((W, W), Image.NEAREST), (j * (W + 8), r * (W + 8)))
    out = out or os.path.join(scratch_dir(), f'{slug}-zoom.png')
    sheet.save(out)
    return out


if __name__ == '__main__':
    slug = sys.argv[1]
    frs = tuple(int(v) for v in sys.argv[2].split(',')) if len(sys.argv) > 2 else (0, 8)
    print(zoom(slug, frs))
