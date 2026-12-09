"""Helpers for the deserts-and-places faces: colour ramps, row-graded skies,
zoomed frame sheets for review, and a few shared drawing bits.

Built on landkit/lib (which this file does not change)."""
import io
import pathlib
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from landkit import Grid, sprite, anim_sprite, noise, smooth, FRAMES, DESIGNS, scratch_dir  # noqa: E402,F401

from PIL import Image  # noqa: E402

CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&*+-/:;<=>?@^_~"


def rgb(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def hexs(v):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(x)))) for x in v)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexs([a[i] + (b[i] - a[i]) * t for i in range(3)])


def ramp(stops, t):
    """Colour at t along [(pos, hex), ...] (positions ascending)."""
    if t <= stops[0][0]:
        return stops[0][1]
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return mix(c0, c1, (t - p0) / max(p1 - p0, 1e-9))
    return stops[-1][1]


def sky(stops, y0=0, y1=63, x0=0, x1=63):
    """A bg sprite: every row its own colour along stops given in y."""
    g = Grid()
    legend = {}
    for i, y in enumerate(range(y0, y1 + 1)):
        ch = CHARS[i]
        legend[ch] = ramp(stops, y)
        g.hline(x0, x1, y, ch)
    return sprite(g, legend)


def legend_ramp(prefix_chars, stops):
    """Map each char in prefix_chars to a colour spaced evenly along stops (0..1)."""
    n = len(prefix_chars)
    return {c: ramp(stops, i / max(n - 1, 1)) for i, c in enumerate(prefix_chars)}


def render(slug, as_published=False):
    """All frames of a built face as RGB images at scale 1 (panel text approximated)."""
    src = os.path.join(DESIGNS, slug, 'scene.json')
    out = os.path.join(scratch_dir(), f"{slug.replace('/', '-')}-z.gif")
    args = ['pixoo', '-q', 'preview', src, '-o', out, '--scale', '1']
    if as_published:
        args.append('--as-published')
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
    im = Image.open(io.BytesIO(pathlib.Path(out).read_bytes()))
    frames = []
    try:
        while True:
            frames.append(im.convert('RGB').copy())
            im.seek(im.tell() + 1)
    except EOFError:
        pass
    return frames


def zoom(slug, which=(0, 8), scale=8, name='zoom.png', as_published=False):
    """Frames side by side at `scale`x, written to the scratch folder as <slug>-<name>."""
    fr = render(slug, as_published)
    w = 64 * scale
    sheet = Image.new('RGB', (len(which) * (w + 8) - 8, w), (30, 30, 30))
    for i, k in enumerate(which):
        sheet.paste(fr[k % len(fr)].resize((w, w), Image.NEAREST), (i * (w + 8), 0))
    path = os.path.join(scratch_dir(), f'{slug}-{name}')
    sheet.save(path)
    return path


def crop_zoom(slug, box, which=tuple(range(0, 16, 2)), scale=10, name='crop.png'):
    """A small region (x0, y0, x1, y1) across several frames, for checking motion."""
    fr = render(slug)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(which) * (w + 4) - 4, h), (30, 30, 30))
    for i, k in enumerate(which):
        sheet.paste(fr[k % len(fr)].crop((x0, y0, x1 + 1, y1 + 1)).resize((w, h), Image.NEAREST), (i * (w + 4), 0))
    path = os.path.join(scratch_dir(), f'{slug}-{name}')
    sheet.save(path)
    return path


def tri(u):
    """0 -> 1 -> 0 over one loop (u in 0..1), smooth."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * u)


def boulder(g, cx, cy, rx, ry, light=(0.7, -0.7), chars="dmhH", floor=63, rough=0.25, k=0):
    """A shaded rock: an ellipse lit from `light` (x, y), shade chars dark..bright, cut at `floor`."""
    lx, ly = light
    n = math.hypot(lx, ly)
    lx, ly = lx / n, ly / n
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            if dx * dx + dy * dy > 1.0 or y > floor:
                continue
            dz = math.sqrt(max(0.0, 1 - dx * dx - dy * dy))
            v = dx * lx + dy * ly + 0.35 * dz + rough * (noise(x, y, k) - 0.5)
            i = 0 if v < -0.2 else 1 if v < 0.25 else 2 if v < 0.65 else 3
            g.set(x, y, chars[min(i, len(chars) - 1)])


def art_png(grids, legend, path, scale=14, bg='#303040'):
    """Draw Grids (or row lists) side by side, big, for checking a small sprite."""
    from PIL import ImageDraw
    rows_list = [g if isinstance(g, list) else [''.join(r) for r in g.g] for g in grids]
    if not isinstance(grids[0], list):
        boxes = [g.bbox() for g in grids if g.bbox()]
        x0 = min(b[0] for b in boxes) - 1
        y0 = min(b[1] for b in boxes) - 1
        x1 = max(b[2] for b in boxes) + 1
        y1 = max(b[3] for b in boxes) + 1
        rows_list = [[r[x0:x1 + 1] for r in rows[y0:y1 + 1]] for rows in rows_list]
    h = max(len(r) for r in rows_list)
    w = max(len(r[0]) for r in rows_list)
    im = Image.new('RGB', (len(rows_list) * (w + 1) * scale, h * scale), rgb(bg))
    d = ImageDraw.Draw(im)
    for i, rows in enumerate(rows_list):
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c in legend:
                    X = (i * (w + 1) + x) * scale
                    d.rectangle([X, y * scale, X + scale - 1, y * scale + scale - 1], fill=rgb(legend[c]))
    im.save(path)
    return path


def cloud(g, blobs, chars="kcC", flat_bottom=True):
    """A soft cloud from (cx, cy, rx, ry) ellipses: chars shade..base..lit, lit on top, flat-ish base."""
    shade, base, lit = chars
    bottom = max(cy + ry for _, cy, _, ry in blobs) - (0.6 if flat_bottom else -1)
    tmp = Grid()
    for cx, cy, rx, ry in blobs:
        tmp.ellipse(cx, cy, rx, ry, base, only=lambda x, y: y <= bottom)
    for (x, y) in tmp.lit():
        if tmp.get(x, y - 1) == '.':
            g.set(x, y, lit)
        elif tmp.get(x, y + 1) == '.':
            g.set(x, y, shade)
        else:
            g.set(x, y, base)


def flap_bird(g, x, y, k, phase=0, period=8, ch='b'):
    """A distant bird with a slow wing beat: wings up, level, down, level over `period` frames."""
    p = ((k + phase) % period) / period
    if p < 0.25:
        g.blit([f"{ch}...{ch}", f".{ch}.{ch}.", f"..{ch}.."], x - 2, y - 1)
    elif p < 0.5 or p >= 0.75:
        g.blit([f"{ch}{ch}.{ch}{ch}", f"..{ch}.."], x - 2, y)
    else:
        g.blit([f"..{ch}..", f".{ch}.{ch}.", f"{ch}...{ch}"], x - 2, y)


def art_sheet(slugs, frame=0, scale=6, path=None):
    """Frame `frame` of each slug's art version side by side."""
    path = path or os.path.join(scratch_dir(), 'art-sheet.png')
    w = 64 * scale
    sheet = Image.new('RGB', (len(slugs) * (w + 8) - 8, w), (30, 30, 30))
    for i, s in enumerate(slugs):
        fr = render(s + '/art')
        sheet.paste(fr[frame % len(fr)].resize((w, w), Image.NEAREST), (i * (w + 8), 0))
    sheet.save(path)
    return path


def band_check(slug, sky_layers=(0,), x0=12, x1=52, y0=4, y1=25):
    """Every layer except the named sky layers: pixels lit in the clock band (x0..x1, y0..y1) in any frame.
    verify() skips bg layers; this catches scenery drawn as bg that strays up into the text area."""
    import json
    from lib import layer_masks
    sc = json.loads(pathlib.Path(os.path.join(DESIGNS, slug, 'scene.json')).read_text())
    bad = []
    for i, layer in enumerate(sc['layers']):
        if i in sky_layers:
            continue
        for f, m in enumerate(layer_masks(sc, i)):
            sub = m[y0:y1 + 1, x0:x1 + 1]
            if sub.any():
                import numpy as np
                ys, xs = np.nonzero(sub)
                bad.append((i, layer.get('type'), f, [(int(x) + x0, int(y) + y0) for x, y in zip(xs, ys)][:5]))
                break
    return bad
