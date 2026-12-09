"""Helpers for the coasts group of landscape faces.

- Pal / Canvas: paint a lib.Grid with hex colours; the legend is built for you.
- layer() / anim_layer(): Canvas -> sprite layer; fn(cv, k, u) per frame -> posed sprite.
- CoastBuilder: landkit.Builder plus checks verify leaves out (bg scenery in the
  calm zone or near the text), the clock/date contrast, and 8x zooms for review.
- colour maths, multi-stop gradients, and the recurring coastal animals.
"""
import io
import pathlib
import json
import math
import os
import string
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from landkit import Builder, FRAMES, DESIGNS, SCRATCH, noise, smooth  # noqa: E402,F401
from lib import Grid, sprite, anim_sprite, layer_masks, render_frames, dilate  # noqa: E402

TAU = 2 * math.pi
CALM = (12, 4, 52, 24)
ZOOMS = os.path.join(SCRATCH, 'coasts')

# ---------------------------------------------------------------- colour


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    ra, rb = rgb(a), rgb(b)
    t = max(0.0, min(1.0, t))
    return hexc([ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def scale(a, f):
    return hexc([v * f for v in rgb(a)])


def ramp(stops, t):
    """stops: [(pos 0..1, hex), ...] sorted by pos."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return mix(c0, c1, (t - p0) / max(1e-9, p1 - p0))
    return stops[-1][1]


def luminance(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(c) if isinstance(c, str) else c
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------- painting

CHARS = string.ascii_letters + string.digits + '!#$%&()*+,-/:;<=>?À[]^_{|}~"\'`\\'


class Pal:
    def __init__(self):
        self.map = {}

    def ch(self, col):
        col = col.upper()
        if col not in self.map:
            assert len(self.map) < len(CHARS), 'palette full'
            self.map[col] = CHARS[len(self.map)]
        return self.map[col]

    def legend(self):
        return {c: col for col, c in self.map.items()}


class Canvas(Grid):
    """A Grid painted with hex colours."""

    def __init__(self, pal=None):
        super().__init__()
        self.pal = pal or Pal()

    def put(self, x, y, col):
        if col:
            self.set(x, y, self.pal.ch(col))

    def erase(self, x, y):
        self.set(x, y, '.')

    def col(self, x, y):
        c = self.get(x, y)
        return None if c == '.' else self.pal.legend()[c]

    def has(self, x, y):
        return self.get(x, y) != '.'

    def rect_c(self, x, y, w, h, col):
        self.rect(x, y, w, h, self.pal.ch(col))

    def hline_c(self, x0, x1, y, col):
        self.hline(x0, x1, y, self.pal.ch(col))

    def vline_c(self, x, y0, y1, col):
        self.vline(x, y0, y1, self.pal.ch(col))

    def line_c(self, x0, y0, x1, y1, col):
        self.line(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)), self.pal.ch(col))

    def ellipse_c(self, cx, cy, rx, ry, col, only=None):
        self.ellipse(cx, cy, rx, ry, self.pal.ch(col), only)

    def stamp(self, rows, x0, y0, legend):
        """Blit char art whose chars map through `legend` (char -> hex)."""
        for ry, row in enumerate(rows):
            for rx, c in enumerate(row):
                if c not in '. ' and legend.get(c):
                    self.put(x0 + rx, y0 + ry, legend[c])


def layer(cv, opacity=None, blend=None):
    out = sprite(cv, cv.pal.legend(), opacity)
    if blend:
        out['blend'] = blend
    return out


def anim_layer(fn, opacity=None, blend=None, frames=FRAMES):
    """fn(cv, k, u) paints frame k (u = k / frames) on a fresh Canvas."""
    pal = Pal()
    out = []
    for k in range(frames):
        cv = Canvas(pal)
        fn(cv, k, k / frames)
        out.append(cv)
    lay = anim_sprite(out, pal.legend(), opacity)
    if blend:
        lay['blend'] = blend
    return lay


def vgrad(cv, y0, y1, stops, x0=0, x1=63, only=None):
    """Fill rows y0..y1 with a vertical multi-stop gradient."""
    for y in range(y0, y1 + 1):
        c = ramp(stops, (y - y0) / max(1, y1 - y0))
        for x in range(x0, x1 + 1):
            if only is None or only(x, y):
                cv.put(x, y, c)


# ---------------------------------------------------------------- animals


def gull_flying(cv, x, y, pose, body='#F2F2EE', wing='#B9BEC6', tip='#2A2C33', shade='#8E949E'):
    """A gull seen from the front/side, about 7x3; (x, y) is the body. pose 0 up, 1 level, 2 down."""
    if pose == 0:
        art = ["t.....t",
               ".w...w.",
               "..wbw.."]
    elif pose == 1:
        art = [".......",
               "tww.wwt",
               "..sbs.."]
    else:
        art = [".......",
               "..wbw..",
               "tw...wt"]
    cv.stamp(art, x - 3, y - 2, {'t': tip, 'w': wing, 'b': body, 's': shade})


# A brown pelican perched, facing left, 12x11; feet on the bottom row at columns 6 and 8.
# Legend keys: h head, c crown, e eye, b bill, p pouch, n neck, B body, L wing lit, D wing dark,
# k tail/primaries, f feet.
PELICAN_REST = ["............",
        ".....hhc....",
        "....hehh....",
        "...bbhh.....",
        "..bpnhh.....",
        "..bpnnLL....",
        "...bnBLLBB..",
        "....nBBBBBBk",
        ".....BDDDDkk",
        "......DDDk..",
        "......f.f..."]
PELICAN_HALF = [".....hhc....",
        "....hehh....",
        "..bbbhh.....",
        ".bpp.hh.....",
        ".pp..nn.....",
        ".....nLL....",
        "....nBLLBB..",
        "....nBBBBBBk",
        ".....BDDDDkk",
        "......DDDk..",
        "......f.f..."]
PELICAN_LOOK = [".....hhc....",
        "....hehh....",
        "bbbbbhh.....",
        ".pppphh.....",
        ".....nn.....",
        ".....nLL....",
        "....nBLLBB..",
        "....nBBBBBBk",
        ".....BDDDDkk",
        "......DDDk..",
        "......f.f..."]
PELICAN_SEQ = [PELICAN_REST] * 6 + [PELICAN_HALF] + [PELICAN_LOOK] * 5 + [PELICAN_HALF] + [PELICAN_REST] * 3


def bob(u, amp=1.0, phase=0.0, cycles=1):
    return amp * math.sin(TAU * (cycles * u + phase))


# ---------------------------------------------------------------- builder


class CoastBuilder(Builder):
    """Builder that also keeps bg scenery (not the sky) out of the calm zone,
    reports the text contrast and writes 8x zooms of the face and the art version."""

    def __init__(self, name):
        super().__init__(name)
        self.sky = []

    def add(self, layer, role, only=None, sky=False):
        super().add(layer, role, only)
        self.sky.append(sky)

    def finish(self, background, text_colors, meta, speed_ms=150, frames=FRAMES, art_background=None):
        path, problems, code = super().finish(background, text_colors, meta, speed_ms, frames,
                                              art_background=art_background)
        with open(path) as f:
            sc = json.load(f)
        sky = [s for (_, _, o), s in zip(self.items, self.sky) if o != 'art']
        extra = scenery_check(sc, self.roles, sky)
        print('scenery:', extra or 'clean')
        for line in text_contrast(sc):
            print(line)
        zoom(self.name)
        if os.path.exists(os.path.join(DESIGNS, self.name, 'art', 'scene.json')):
            zoom(self.name, art=True)
        return path, problems + extra, code


def scenery_check(sc, roles, sky, margin=2):
    """bg layers that are not sky must stay out of the calm zone and the text margin."""
    from lib import text_mask
    tm = dilate(text_mask(sc), margin)
    x0, y0, x1, y1 = CALM
    out = []
    for i, (r, s) in enumerate(zip(roles, sky)):
        if r != 'bg' or s:
            continue
        for f, m in enumerate(layer_masks(sc, i)):
            sub = m[y0:y1 + 1, x0:x1 + 1]
            if sub.any() or (m & tm).any():
                ys, xs = np.nonzero(sub)
                out.append(f'bg layer {i} in calm zone / text margin frame {f} at '
                           f'{[(int(a) + x0, int(b) + y0) for a, b in zip(xs, ys)][:4]}')
                break
    return out


def text_contrast(sc):
    """Median and worst WCAG contrast of each panel text over its footprint."""
    frames = render_frames(dict(sc, device_text=[]))
    out = []
    for d in sc['device_text']:
        s = {"schema": "pixoo-scene/v1", "background": "#000000", "frames": 1, "layers": [],
             "device_text": [dict(d, color="#FFFFFF")]}
        m = np.any(render_frames(s)[0] != 0, axis=2)
        ratios = []
        for fr in frames:
            for p in fr[m]:
                ratios.append(contrast(d['color'], tuple(int(v) for v in p)))
        ratios.sort()
        out.append(f"contrast {d['kind']:9s} {d['color']}: median {ratios[len(ratios) // 2]:.1f}  "
                   f"worst {ratios[0]:.1f}")
    return out


def zoom(slug, picks=(0, 4, 8, 12), z=8, art=False):
    """8x zooms of single frames, side by side, with the panel text, for review."""
    os.makedirs(ZOOMS, exist_ok=True)
    src = os.path.join(DESIGNS, slug, 'art' if art else '', 'scene.json')
    if art:
        slug = slug + '-art'
    gif = os.path.join(ZOOMS, f'{slug}.gif')
    subprocess.run(['pixoo', '-q', 'preview', src, '-o', gif,
                    '--scale', '1'], check=True, stdout=subprocess.DEVNULL)
    im = Image.open(io.BytesIO(pathlib.Path(gif).read_bytes()))
    fr = []
    try:
        while True:
            fr.append(im.convert('RGB').copy())
            im.seek(im.tell() + 1)
    except EOFError:
        pass
    for name, sel in (('a', picks[:2]), ('b', picks[2:])):
        sheet = Image.new('RGB', (64 * z * len(sel) + 8 * (len(sel) - 1), 64 * z), (40, 40, 40))
        for i, k in enumerate(sel):
            sheet.paste(fr[k % len(fr)].resize((64 * z, 64 * z), Image.NEAREST), (i * (64 * z + 8), 0))
        sheet.save(os.path.join(ZOOMS, f'{slug}-zoom-{name}.png'))
    return fr


def crop_zoom(slug, box, picks=(0, 4, 8, 12), z=12):
    """A tighter zoom of a box (x0, y0, x1, y1) over several frames, to judge an animal."""
    gif = os.path.join(ZOOMS, f'{slug}.gif')
    im = Image.open(io.BytesIO(pathlib.Path(gif).read_bytes()))
    fr = []
    try:
        while True:
            fr.append(im.convert('RGB').copy())
            im.seek(im.tell() + 1)
    except EOFError:
        pass
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * z, (y1 - y0 + 1) * z
    sheet = Image.new('RGB', (w * len(picks) + 6 * (len(picks) - 1), h), (40, 40, 40))
    for i, k in enumerate(picks):
        sheet.paste(fr[k].crop((x0, y0, x1 + 1, y1 + 1)).resize((w, h), Image.NEAREST), (i * (w + 6), 0))
    out = os.path.join(ZOOMS, f'{slug}-crop.png')
    sheet.save(out)
    return out


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'crop':
    slug = sys.argv[2]
    box = tuple(int(v) for v in sys.argv[3].split(','))
    picks = tuple(int(v) for v in sys.argv[4].split(',')) if len(sys.argv) > 4 else (0, 4, 8, 12)
    print(crop_zoom(slug, box, picks))
