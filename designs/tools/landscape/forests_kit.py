"""Helpers shared by the forests-and-fresh-water faces (redwood forest, covered
bridge, bamboo grove, rainforest waterfall, lake cabin, bayou evening, marsh
sunrise). Builds on landkit/lib; never edits them.
"""
import io
import pathlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from landkit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, ridge,  # noqa: E402,F401
                     FRAMES, DESIGNS, scratch_dir)

from PIL import Image  # noqa: E402


def hx(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    """Blend two hex colours, t=0 gives a, t=1 gives b."""
    t = max(0.0, min(1.0, t))
    pa, pb = hx(a), hx(b)
    return '#%02X%02X%02X' % tuple(int(round(pa[i] + (pb[i] - pa[i]) * t)) for i in range(3))


def bg_at(top, bottom, y):
    """The colour a vertical gradient background has at row y (0..63)."""
    return lerp(top, bottom, y / 63)


def zoom(slug, frames=(0, 8), scale=8, crop=None, out=None, art=False):
    """Write an enlarged side-by-side of chosen frames of a face's (or its art version's) preview.gif."""
    src = os.path.join(DESIGNS, slug, 'art' if art else '', 'preview.gif')
    im = Image.open(io.BytesIO(pathlib.Path(src).read_bytes()))
    picked = []
    for k in frames:
        im.seek(k)
        f = im.convert('RGB')
        if f.width != 64:
            n = f.width // 64
            f = f.resize((64, 64), Image.NEAREST)
        if crop:
            f = f.crop(crop)
        picked.append(f.resize((f.width * scale, f.height * scale), Image.NEAREST))
    gap = 4
    w = sum(p.width for p in picked) + gap * (len(picked) - 1)
    sheet = Image.new('RGB', (w, picked[0].height), (40, 40, 40))
    x = 0
    for p in picked:
        sheet.paste(p, (x, 0))
        x += p.width + gap
    out = out or os.path.join(scratch_dir(), f'{slug}{"-art" if art else ""}-zoom.png')
    sheet.save(out)
    return out


def canopy(g, blobs, light=(-0.7, -0.7), chars='kdmoyh', k=0, hi=0.18, squash=1.15):
    """Overlapping round leaf clusters, darker underneath and lit from `light`.
    chars run darkest..lightest; the last is a sparse highlight."""
    cells = {}
    for cx, cy, r in blobs:
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                d = math.hypot(x - cx, (y - cy) * squash)
                if d <= r + 0.25:
                    lit = ((x - cx) * light[0] + (y - cy) * light[1]) / max(r, 1) - d / r * 0.25
                    cells[(x, y)] = max(cells.get((x, y), -9), lit)
    a, b, c, d, e, h = chars
    for (x, y), lit in cells.items():
        v = lit + noise(x // 2, y // 2, k) * 0.5 + noise(x, y, 2 + k) * 0.3 - 0.4
        ch = a if v < -0.7 else b if v < -0.3 else c if v < 0.1 else d if v < 0.45 else e
        g.set(x, y, ch)
    for (x, y), lit in cells.items():
        if lit > 0.35 and noise(x, y, 5 + k) < hi:
            g.set(x, y, h)
    return cells


def ring(g, cx, cy, rx, ry, ch, gaps=()):
    """An ellipse outline, one pixel thick, skipping quadrants listed in gaps (by angle sector 0..7)."""
    pts = set()
    steps = max(24, int(8 * (rx + ry)))
    for i in range(steps):
        a = 2 * math.pi * i / steps
        sector = int((a / (2 * math.pi)) * 8) % 8
        if sector in gaps:
            continue
        pts.add((int(round(cx + rx * math.cos(a))), int(round(cy + ry * math.sin(a)))))
    for x, y in pts:
        g.set(x, y, ch)


def ripple_rows(g, cx, y, k, period=FRAMES, max_r=7, chars='rR', phase=0.0, n=2):
    """Flat ripple lines on water spreading from (cx, y): pairs of dashes either side that
    move outward over the loop and fade; n rings evenly staggered, seamless."""
    for i in range(n):
        u = ((k / period) + phase + i / n) % 1.0
        r = 2 + u * (max_r - 2)
        ch = chars[0] if u > 0.55 else chars[-1]
        if u > 0.9:
            continue
        for s in (-1, 1):
            x = int(round(cx + s * r))
            g.set(x, y, ch)
            g.set(x + s, y, ch)


def sway_off(y, base_y, top_y, amp):
    """Horizontal offset of a stalk at row y when its tip sways by amp; zero at the base."""
    t = (base_y - y) / max(1, base_y - top_y)
    t = max(0.0, min(1.0, t))
    return amp * t * t


def fade_up(color, bgtop, bgbot, y, y_fade0, y_fade1):
    """Fade a colour into the background as it rises from y_fade0 (solid) to y_fade1 (gone)."""
    if y >= y_fade0:
        return color
    t = (y_fade0 - y) / max(1, y_fade0 - y_fade1)
    return lerp(color, bg_at(bgtop, bgbot, y), t)


class Palette:
    """Assigns one-character legend keys to hex colours on demand."""
    KEYS = ('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!À$%^&*()-_=+[]{};:,<>/?|~`'
            + ''.join(chr(c) for c in range(0x100, 0x250))
            + ''.join(chr(c) for c in range(0x391, 0x3CA) if c != 0x3A2)
            + ''.join(chr(c) for c in range(0x410, 0x450))
            + ''.join(chr(c) for c in range(0x4E00, 0x5200)))

    def __init__(self, q=1):
        self.key_of, self.legend = {}, {}
        self.q = q

    def __call__(self, color):
        color = color.upper()
        if self.q > 1:
            color = '#%02X%02X%02X' % tuple(min(255, int(round(v / self.q) * self.q)) for v in hx(color))
        if color not in self.key_of:
            k = self.KEYS[len(self.key_of)]
            self.key_of[color] = k
            self.legend[k] = color
        return self.key_of[color]


def calm_audit(scene, x0=12, x1=52, y_end=25):
    """Every layer, backdrop included, must leave the column band x0..x1 above y_end+1 empty,
    so the clock sits on the smooth background alone. Returns offending (x, y, frame) samples."""
    import json
    import subprocess
    import tempfile
    import numpy as np
    s = dict(scene, background="#FF00FE", device_text=[])
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, 's.json'), os.path.join(d, 'o.gif')
        with open(src, 'w') as f:
            json.dump(s, f)
        subprocess.run(['pixoo', '-q', 'preview', src, '-o', out, '--scale', '1'], check=True,
                       stdout=subprocess.DEVNULL)
        im = Image.open(io.BytesIO(pathlib.Path(out).read_bytes()))
        bad = []
        k = 0
        try:
            while True:
                a = np.array(im.convert('RGB'))[0:y_end + 1, x0:x1 + 1].astype(int)
                off = np.abs(a - np.array([255, 0, 254])).sum(axis=2) > 24
                if off.any():
                    ys, xs = np.nonzero(off)
                    bad += [(int(x) + x0, int(y), k) for x, y in zip(xs[:3], ys[:3])]
                k += 1
                im.seek(k)
        except EOFError:
            pass
    return bad


def done(b, background, text_colors, meta, speed_ms=150, zoom_frames=(0, 8), art_background=None):
    path, problems, code = b.finish(background, text_colors, meta, speed_ms=speed_ms,
                                    art_background=art_background)
    import json
    with open(path) as f:
        sc = json.load(f)
    bad = calm_audit(sc)
    print('calm band:', 'clear' if not bad else bad[:6])
    print('zoom:', zoom(b.name, zoom_frames))
    if os.path.exists(os.path.join(DESIGNS, b.name, 'art', 'preview.gif')):
        print('art zoom:', zoom(b.name, zoom_frames, art=True))
    return path, problems, code, bad


def render_now(b, background, frame=0, art=False):
    """Render the layers added so far (no panel text) and return frame `frame` as an RGB array,
    for lighting effects composited onto what is underneath (sprites ignore `blend`).
    art=True renders the art version's layers instead of the face's.

    Read from the PNG contact sheet, which keeps every colour: a GIF holds at most 256 per
    frame, so colours sampled from one depend on how the encoder reduced them."""
    import json
    import subprocess
    import tempfile
    import numpy as np
    layers = [l for l, _, o in b.items if o != 'face'] if art else b.layers
    s = {"schema": "pixoo-scene/v1", "background": background, "frames": FRAMES, "speed_ms": 150,
         "layers": layers}
    # The sheet shows 8 frames spread evenly (frame i * FRAMES // 8), 4 to a row, 6 px apart.
    shown = [i * FRAMES // 8 for i in range(8)]
    if frame not in shown:
        raise ValueError(f'render_now reads frames {shown}, not {frame}')
    k = shown.index(frame)
    x, y = (k % 4) * 70, (k // 4) * 70
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, 's.json'), os.path.join(d, 'o.png')
        with open(src, 'w') as f:
            json.dump(s, f)
        subprocess.run(['pixoo', '-q', 'preview', src, '-o', out, '--scale', '1'], check=True,
                       stdout=subprocess.DEVNULL)
        im = Image.open(io.BytesIO(pathlib.Path(out).read_bytes())).convert('RGB')
        return np.array(im)[y:y + 64, x:x + 64].astype(int)


def light_sprite(under, alpha, tint, gain=1.0):
    """A sprite of `under` brightened toward `tint` by alpha[y][x] (0..1) where alpha > 0.02."""
    g = Grid()
    p = Palette(q=3)
    tr, tg, tb = hx(tint)
    for y in range(64):
        for x in range(64):
            a = alpha[y][x] * gain
            if a <= 0.02:
                continue
            r, gg, bb = under[y][x]
            c = (min(255, int(r + (tr - r) * a)), min(255, int(gg + (tg - gg) * a)), min(255, int(bb + (tb - bb) * a)))
            g.set(x, y, p('#%02X%02X%02X' % c))
    return g, p.legend


def peek(frames_rows, legend, path=None, scale=14, bg='#5A6A58'):
    """Render a list of sprite drawings (rows) side by side, enlarged, for iterating on a figure."""
    path = path or os.path.join(scratch_dir(), 'peek.png')
    h = max(len(r) for r in frames_rows)
    w = max(len(r[0]) for r in frames_rows)
    sheet = Image.new('RGB', ((w + 1) * len(frames_rows) * scale, h * scale), hx(bg))
    for i, rows in enumerate(frames_rows):
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c not in '. ':
                    col = hx(legend[c])
                    x0 = (i * (w + 1) + x) * scale
                    sheet.paste(col, (x0, y * scale, x0 + scale, (y + 1) * scale))
    sheet.save(path)
    return path
