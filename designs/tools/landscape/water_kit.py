"""Helpers for the water-and-hills faces, on top of landkit and lib.

- paint / paint_frames: a sprite from a per-pixel colour function, so a
  backdrop or a soft glow can be computed in Python and still ship as a
  sprite (one legend character per distinct colour).
- canopy: round leafy clusters lit from one side (from the autumn faces).
- zoom: frames of a finished face side by side at 8x, for review.
- report: the clock and date contrast on what is under them, and any
  effect layer's pixels in the calm zone or near the text.
"""
import io
import pathlib
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from landkit import DESIGNS, FRAMES, noise, scratch_dir  # noqa: E402
from lib import layer_masks, text_mask, dilate, render_frames  # noqa: E402

KEYS = ('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        '!#$%&()*+,-/:;<=>?Ń[]^_{|}~'
        'ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿ'
        'ĀāĂăĄąĆćĈĉĊċČčĎďĐđĒēĔĕĖėĘęĚěĜĝĞğĠġĢģĤĥĦħĨĩĪīĬĭĮįİıĲĳĴĵĶķĸĹĺĻļĽľĿŀŁł')


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, v))


def hexc(rgb):
    return '#%02X%02X%02X' % tuple(int(round(clamp(c))) for c in rgb)


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a = rgb(a) if isinstance(a, str) else a
    b = rgb(b) if isinstance(b, str) else b
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def ramp(stops, t):
    """Colour at t (0..1) along [(t0, colour), (t1, colour), …]."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, (t - t0) / max(t1 - t0, 1e-9))
    return mix(stops[-1][1], stops[-1][1], 0)


BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def bayer(x, y):
    return (BAYER4[y % 4][x % 4] + 0.5) / 16.0


def _quant(c, step):
    return tuple(int(clamp(round(v / step) * step)) for v in c)


def paint_frames(fn, nframes=FRAMES, step=1, opacity=None, max_colors=96):
    """A sprite whose pixel (x, y) in frame k is fn(x, y, k): an RGB tuple, a hex string or None.

    More than max_colors distinct colours are reduced by median cut, without dithering."""
    raw = []
    for k in range(nframes):
        g = {}
        for y in range(64):
            for x in range(64):
                c = fn(x, y, k)
                if c is None:
                    continue
                if isinstance(c, str):
                    c = rgb(c)
                g[(x, y)] = _quant(c, step)
        raw.append(g)
    distinct = sorted({c for g in raw for c in g.values()})
    if len(distinct) > max_colors:
        allc = [c for g in raw for c in g.values()]
        side = int(math.ceil(math.sqrt(len(allc))))
        im = Image.new('RGB', (side, side))
        im.putdata(allc + [allc[0]] * (side * side - len(allc)))
        q = im.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal = q.getpalette()
        idx = list(q.getdata())
        mapping = {}
        for c, i in zip(allc, idx):
            mapping.setdefault(c, tuple(pal[3 * i:3 * i + 3]))
        raw = [{p: mapping[c] for p, c in g.items()} for g in raw]
    colours = {}
    grids = []
    for g in raw:
        out = {}
        for p, c in g.items():
            h = hexc(c)
            if h not in colours:
                colours[h] = KEYS[len(colours)]
            out[p] = colours[h]
        grids.append(out)
    pts = [p for g in grids for p in g]
    x0 = min(p[0] for p in pts)
    y0 = min(p[1] for p in pts)
    x1 = max(p[0] for p in pts)
    y1 = max(p[1] for p in pts)
    draws = [[''.join(g.get((x, y), '.') for x in range(x0, x1 + 1)) for y in range(y0, y1 + 1)] for g in grids]
    legend = {v: k for k, v in colours.items()}
    out = {"type": "sprite", "x": x0, "y": y0, "rows": draws[0], "legend": legend}
    if nframes > 1:
        out["poses"] = draws[1:]
    if opacity is not None:
        out["opacity"] = opacity
    return out


def paint(fn, step=1, opacity=None):
    """A still sprite whose pixel (x, y) is fn(x, y)."""
    return paint_frames(lambda x, y, k: fn(x, y), 1, step, opacity)


def canopy(g, blobs, light=(-0.7, -0.7), chars='kdmoy', hi='h', seed=0, squash=1.15):
    """Overlapping round clusters, darker underneath and lit from `light`.

    chars run dark to light; hi is a sparse highlight. Returns the cells."""
    cells = {}
    for cx, cy, r in blobs:
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                d = math.hypot(x - cx, (y - cy) * squash)
                if d <= r + 0.25:
                    lit = ((x - cx) * light[0] + (y - cy) * light[1]) / max(r, 1) - d / r * 0.25
                    cells[(x, y)] = max(cells.get((x, y), -9), lit)
    cuts = [-0.7, -0.3, 0.1, 0.45]
    for (x, y), lit in cells.items():
        v = lit + noise(x // 2, y // 2, seed) * 0.5 + noise(x, y, seed + 2) * 0.3 - 0.4
        i = sum(v >= c for c in cuts)
        g.set(x, y, chars[min(i, len(chars) - 1)])
    if hi:
        for (x, y), lit in cells.items():
            if lit > 0.35 and noise(x, y, seed + 5) < 0.18:
                g.set(x, y, hi)
    return cells


def tri(u):
    """0 → 1 → 0 over one loop, smooth (u in 0..1)."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * u)


def wave(u, phase=0.0, n=1):
    return math.sin(2 * math.pi * (n * u + phase))


# ---------------------------------------------------------------- review


def _frames(path):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'z.gif')
        subprocess.run(['pixoo', '-q', 'preview', path, '-o', out, '--scale', '1'], check=True,
                       stdout=subprocess.DEVNULL)
        im = Image.open(io.BytesIO(pathlib.Path(out).read_bytes()))
        frames = []
        try:
            while True:
                frames.append(im.convert('RGB').copy())
                im.seek(im.tell() + 1)
        except EOFError:
            pass
    return frames


def zoom(slug, frames=(0, 8), scale=8, crop=None):
    """frames of the face side by side at `scale`, saved in the scratch folder under zoom/."""
    path = os.path.join(DESIGNS, slug, 'scene.json')
    fr = _frames(path)
    tiles = []
    for k in frames:
        im = fr[k % len(fr)]
        if crop:
            im = im.crop(crop)
        tiles.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    w = sum(t.width for t in tiles) + 6 * (len(tiles) - 1)
    sheet = Image.new('RGB', (w, tiles[0].height), (40, 40, 40))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width + 6
    name = os.path.join(scratch_dir('zoom'), f"{slug}-{'-'.join(map(str, frames))}{'-crop' if crop else ''}.png")
    sheet.save(name)
    return name


def _lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def report(slug, effects=(), calm=(12, 4, 52, 24)):
    """Median and worst-decile contrast of clock and date; effect layers kept out of the calm zone."""
    path = os.path.join(DESIGNS, slug, 'scene.json')
    sc = json.loads(pathlib.Path(path).read_text())
    bare = dict(sc, device_text=[])
    fr = render_frames(bare)
    for d in sc['device_text']:
        one = dict(sc, layers=[], background='#000000', frames=1,
                   device_text=[dict(d, color='#FFFFFF')])
        m = np.any(render_frames(one)[0] != 0, axis=2)
        ink = rgb(d['color'])
        rs = []
        for f in fr:
            for c in f[m]:
                rs.append(contrast(ink, tuple(int(v) for v in c)))
        rs.sort()
        print(f"  {d['kind']:9s} {d['color']}: median {rs[len(rs) // 2]:.1f}:1, 10th pct {rs[len(rs) // 10]:.1f}:1, "
              f"min {rs[0]:.1f}:1")
    tm = dilate(text_mask(sc), 2)
    x0, y0, x1, y1 = calm
    for i in effects:
        ms = layer_masks(sc, i)
        bad = [k for k, m in enumerate(ms) if m[y0:y1 + 1, x0:x1 + 1].any() or (m & tm).any()]
        print(f"  effect layer {i}: {'clear of calm zone and text' if not bad else 'IN CALM ZONE frames ' + str(bad)}")
