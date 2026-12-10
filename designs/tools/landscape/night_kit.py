"""Helpers shared by the night-and-gardens faces, on top of landkit/lib.

NightBuilder adds checks Builder.finish leaves out:
- every layer not marked sky (effects and add-blend glows included) stays out
  of the calm zone in every frame, and effects keep 2 px from the text;
- clock/date contrast against what is drawn under them, every frame;
- the loop seam (frame 15 -> 0) is no bigger a change than any other step;
- a zoom sheet (two frames at 8x) and a 16-frame strip to look at.

emit_versions adds a face and its art version, as the kits that paint both in
materials make them (hearth_kit, coffee_kit), to the builder as layers.
"""
import pathlib
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from landkit import Builder, FRAMES, DESIGNS, noise, smooth  # noqa: E402,F401
from lib import Grid, render_frames, text_mask, dilate, SENTINEL  # noqa: E402,F401

CALM = (12, 4, 52, 24)


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexc([a[i] + (b[i] - a[i]) * t for i in range(3)])


def lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def held(poses, hold):
    out = []
    for p in poses:
        out += [p] * hold
    return out


def blank_frames(n=FRAMES):
    return [Grid() for _ in range(n)]


class NightBuilder(Builder):
    def __init__(self, name):
        super().__init__(name)
        self.sky = set()

    def add(self, layer, role, sky=False, only=None):
        """sky=True: a backdrop allowed to fill the calm zone (sky or water)."""
        if sky and only != 'art':
            self.sky.add(len(self.layers))
        super().add(layer, role, only=only)

    def finish(self, background, text_colors, meta, speed_ms=150, frames=FRAMES, zoom=(0, 8), art_background=None):
        path, problems, code = super().finish(background, text_colors, meta, speed_ms, frames,
                                              art_background=art_background)
        art = os.path.join(DESIGNS, self.name, 'art', 'scene.json')
        if os.path.exists(art):
            asc = json.loads(pathlib.Path(art).read_text())
            na = self.colour_count(asc)
            print(f'art colours over the loop: {na}')
            if na > 250:
                problems = problems + [f'art version has {na} colours']
            fr = render_frames(asc)
            ims = [Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST) for k in zoom]
            sheet = Image.new('RGB', (520 * len(ims) - 8, 512), (40, 40, 40))
            for i, im in enumerate(ims):
                sheet.paste(im, (i * 520, 0))
            sheet.save(os.path.join(DESIGNS, self.name, 'zoom-art.png'))
        sc = json.loads(pathlib.Path(path).read_text())
        extra = self.extra_checks(sc)
        nc = self.colour_count(sc)
        print(f'colours over the loop: {nc} (publish keeps 255)')
        if nc > 250:
            extra.append(f'{nc} colours: over the 250 budget, publishing would remap them')
        print('night checks:', extra or 'clean')
        self.contrast_report(sc)
        self.seam_report(sc)
        self.sheets(sc, zoom)
        return path, problems + extra, code

    def extra_checks(self, sc):
        out = []
        keep = [i for i in range(len(sc['layers'])) if i not in self.sky]
        s = dict(sc, background="#FF00FE", device_text=[], layers=[sc['layers'][i] for i in keep])
        fr = render_frames(s)
        x0, y0, x1, y1 = CALM
        for k, f in enumerate(fr):
            m = np.any(f != np.array(SENTINEL), axis=2)
            sub = m[y0:y1 + 1, x0:x1 + 1]
            if sub.any():
                ys, xs = np.nonzero(sub)
                out.append(f'calm zone lit in frame {k} at {[(int(x) + x0, int(y) + y0) for x, y in zip(xs, ys)][:6]}')
                break
        tm = dilate(text_mask(sc), 2)
        for i in keep:
            if sc['layers'][i].get('type') != 'effect':
                continue
            s1 = dict(sc, background="#FF00FE", device_text=[], layers=[sc['layers'][i]])
            for k, f in enumerate(render_frames(s1)):
                m = np.any(f != np.array(SENTINEL), axis=2)
                if (m & tm).any():
                    out.append(f'effect layer {i} within 2px of text, frame {k}')
                    break
        return out

    def colour_count(self, sc):
        fr = render_frames(dict(sc, device_text=[]))
        return len(np.unique(np.concatenate([f.reshape(-1, 3) for f in fr]), axis=0))

    def contrast_report(self, sc):
        s = dict(sc, device_text=[])
        fr = render_frames(s)
        for item in sc['device_text']:
            one = dict(sc, device_text=[item], layers=[], background="#000000", frames=1)
            one['device_text'] = [dict(item, color="#FFFFFF")]
            m = np.any(render_frames(one)[0] != 0, axis=2)
            m = dilate(m, 1)
            col = rgb(item['color'])
            vals = []
            for f in fr:
                for y, x in zip(*np.nonzero(m)):
                    vals.append(contrast(col, tuple(int(v) for v in f[y, x])))
            vals = np.array(vals)
            print(f"contrast {item['kind']} {item['color']}: min {vals.min():.2f}  p10 {np.percentile(vals, 10):.2f}  median {np.median(vals):.2f}")

    def seam_report(self, sc):
        fr = [f.astype(int) for f in render_frames(dict(sc, device_text=[]))]
        n = len(fr)
        diffs = [int(np.abs(fr[(k + 1) % n] - fr[k]).sum()) for k in range(n)]
        print('step diffs:', diffs, '(last is the seam 15->0)')

    def sheets(self, sc, zoom):
        out = os.path.join(DESIGNS, self.name)
        fr = render_frames(sc)
        ims = [Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST) for k in zoom]
        sheet = Image.new('RGB', (512 * len(ims) + 8 * (len(ims) - 1), 512), (40, 40, 40))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * 520, 0))
        sheet.save(os.path.join(out, 'zoom.png'))
        strip = Image.new('RGB', (8 * 196 + 7 * 4, 2 * 196 + 4), (40, 40, 40))
        for k, f in enumerate(fr):
            im = Image.fromarray(f.astype('uint8')).resize((192, 192), Image.NEAREST)
            strip.paste(im, ((k % 8) * 200, (k // 8) * 200))
        strip.save(os.path.join(out, 'strip.png'))


def twinkle(stars, n=FRAMES):
    """stars: (x, y, ramp, phase, depth): ramp is a string of chars dim..bright.
    Each star breathes once a loop between (1-depth) and full, as a cosine."""
    grids = blank_frames(n)
    for (x, y, ramp, phase, depth) in stars:
        top = len(ramp) - 1
        for t in range(n):
            v = 1 - depth * (0.5 - 0.5 * math.cos(2 * math.pi * (t / n + phase)))
            i = int(round(v * top))
            if i >= 0 and ramp[i] != '.':
                grids[t].set(x, y, ramp[i])
    return grids


def falling_snow(area, blocked, flakes, seed=5, n=FRAMES, step=1, chars="WSd", sway=0.8):
    """Flakes falling `step` px a frame through `area` (x0, y0, x1, y1 inclusive),
    one path each, fading at both ends; a flake on or beside a blocked pixel,
    or beside another flake, is hidden that frame."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    w = x1 - x0 + 1
    travel = n * step
    near = set()
    for (bx, by) in blocked:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near.add((bx + dx, by + dy))
    grids = blank_frames(n)
    for k in range(flakes):
        fx = x0 + (k * w / flakes + rnd.random() * 2) % w
        top = rnd.randint(y0 - travel // 2, max(y0 - travel // 2, y1 - travel // 2))
        phase = rnd.randrange(n)
        sp = rnd.random()
        full = chars[0] if k % 3 == 0 else chars[1]
        for t in range(n):
            s_ = (t + phase) % n
            y = int(top + s_ * step)
            x = int(round(fx + sway * math.sin(2 * math.pi * (s_ / n + sp))))
            if not (x0 <= x <= x1 and y0 <= y <= y1) or (x, y) in near:
                continue
            if any(grids[t].get(x + dx, y + dy) != '.' for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            c = chars[2] if s_ in (0, n - 1) else full
            grids[t].set(x, y, c)
    return grids


def spruce(g, cx, base_y, h, w, body='p', dark='P', snow='s', shade='S', trunk='t', snowy=0.8, k=0):
    """A snowy spruce: stacked tiers, a 1 px tip, snow on each tier's upper edge
    (lit on the left), a short trunk standing on base_y."""
    top = base_y - h
    g.set(cx, base_y, trunk)
    g.set(cx, base_y - 1, trunk)
    rows = h - 1
    for i in range(rows):
        y = top + i
        t = (i + 1) / rows
        tier = i % 3
        hw = t * w / 2 * (0.62 + 0.19 * tier) + (0.3 if i > 1 else 0)
        hw = max(hw, 0)
        xl, xr = int(round(cx - hw)), int(round(cx + hw))
        for x in range(xl, xr + 1):
            g.set(x, y, body if x <= cx else dark)
        if snowy and i > 0:
            if tier == 0:
                for x in range(xl, xr + 1):
                    if noise(x, y, k) < snowy:
                        g.set(x, y, snow if x <= cx else shade)
            elif tier == 1 and noise(xl, y, k + 1) < snowy * 0.6:
                g.set(xl, y, snow)
    if snowy:
        g.set(cx, top, snow)


def outline_lit(g, chars, lit, dirn=(-1, -1)):
    """Recolour pixels of `chars` whose neighbour in direction dirn is empty: a rim light."""
    pts = [(x, y) for (x, y) in g.lit() if g.get(x, y) in chars]
    rim = [(x, y) for (x, y) in pts if g.get(x + dirn[0], y + dirn[1]) == '.' or g.get(x, y + dirn[1]) == '.']
    for (x, y) in rim:
        g.set(x, y, lit)
    return rim


# Legend keys for colour sprites: plenty of single characters, none of them '.' or ' '.
KEYS = [chr(c) for c in range(0x100, 0x100 + 4000)]


def grad(top, bottom, y):
    """The background gradient's colour at row y (linear over 0..63)."""
    a, b = rgb(top), rgb(bottom)
    return tuple(a[i] + (b[i] - a[i]) * y / 63 for i in range(3))


def add_rgb(base, extra):
    return hexc([base[i] + extra[i] for i in range(3)])


def color_sprite(frames, quant=1):
    """frames: list of {(x, y): '#rrggbb'} (one per frame, or a single dict).
    Returns a sprite layer, posed if given several frames."""
    from lib import sprite, anim_sprite
    if isinstance(frames, dict):
        frames = [frames]

    def q(c):
        if quant == 1:
            return c
        r = rgb(c)
        return hexc([min(255, round(v / quant) * quant) for v in r])

    frames = [{p: q(c) for p, c in f.items()} for f in frames]
    colors = sorted({c for f in frames for c in f.values()})
    key = {c: KEYS[i] for i, c in enumerate(colors)}
    grids = []
    for f in frames:
        g = Grid()
        for (x, y), c in f.items():
            g.set(x, y, key[c])
        grids.append(g)
    legend = {k: c for c, k in key.items()}
    if len(grids) == 1:
        return sprite(grids[0], legend)
    return anim_sprite(grids, legend)


def grid_colors(g, legend):
    """A Grid + legend as {(x, y): colour}."""
    return {(x, y): legend[g.get(x, y)] for (x, y) in g.lit()}


def fit_palette(dicts, n, iters=12, seed=1, keep=()):
    """Map every colour used across `dicts` ({(x, y): '#rrggbb'} each, edited in
    place) onto at most n colours chosen by weighted k-means; colours in `keep`
    stay exact."""
    from collections import Counter
    cnt = Counter(c for d in dicts for c in d.values())
    cols = [c for c in cnt if c not in keep]
    if len(cols) + len(keep) <= n:
        return
    X = np.array([rgb(c) for c in cols], float)
    W = np.array([cnt[c] for c in cols], float)
    k = n - len(keep)
    rs = np.random.RandomState(seed)
    # spread the seeds: farthest-point start
    C = [X[np.argmax(W)]]
    for _ in range(k - 1):
        d = np.min(((X[:, None, :] - np.array(C)[None]) ** 2).sum(-1), axis=1)
        C.append(X[np.argmax(d * np.sqrt(W))])
    C = np.array(C)
    for _ in range(iters):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
        for j in range(k):
            m = lab == j
            if m.any():
                C[j] = (X[m] * W[m, None]).sum(0) / W[m].sum()
    lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), axis=1)
    remap = {c: hexc(C[lab[i]]) for i, c in enumerate(cols)}
    for d in dicts:
        for p in d:
            if d[p] in remap:
                d[p] = remap[d[p]]


def frames_sprite(frames):
    """A sprite layer from a layer's frames: a still one when every frame is the same."""
    if all(f == frames[0] for f in frames):
        return color_sprite(frames[0])
    return color_sprite(frames)


def emit_versions(b, face, art, max_colours=240, keep=()):
    """Add a face and its art version to the builder b, for kits that paint both
    (hearth_kit, coffee_kit). face.layers() and art.layers() give (name, role, frames)
    or (name, role, frames, sky), sky marking a face backdrop allowed to fill the calm
    zone. The colours of both are fitted to one palette of max_colours (those in keep
    stay exact); a layer the same in both is shared, one that differs goes in as a
    face layer and an art layer."""
    fl, al = face.layers(), art.layers()
    fit_palette([d for layer in fl + al for d in layer[2]], max_colours, keep=set(keep))
    names = []
    for layer in fl + al:
        if layer[0] not in names:
            names.append(layer[0])
    F = {layer[0]: (layer[1], layer[2], len(layer) > 3 and layer[3]) for layer in fl}
    A = {layer[0]: (layer[1], layer[2]) for layer in al}
    for n in names:
        if n in F and n in A and F[n][1] == A[n][1]:
            b.add(frames_sprite(F[n][1]), F[n][0], sky=F[n][2])
            continue
        if n in F:
            b.add(frames_sprite(F[n][1]), F[n][0], sky=F[n][2], only='face')
        if n in A:
            b.art(frames_sprite(A[n][1]), A[n][0])


def crop_sheet(slug, box, frames, scale=12, name='crop.png'):
    """Frames of the face cropped to box (x0, y0, x1, y1 inclusive), side by side."""
    sc = json.loads(pathlib.Path(os.path.join(DESIGNS, slug, 'scene.json')).read_text())
    fr = render_frames(dict(sc, device_text=[]))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 6), h), (60, 60, 60))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8')).resize((w, h), Image.NEAREST)
        sheet.paste(im, (i * (w + 6), 0))
    p = os.path.join(DESIGNS, slug, name)
    sheet.save(p)
    return p


def cloud(g, cx, base_y, w, h, k=0, light=1):
    """A puffy cloud with a flat underside: bumps along the top, `light` = +1 lit
    from the right, -1 from the left. Chars: H lit rim, m body, d underside."""
    pts = set()
    n = max(2, int(w // 3))
    for i in range(n):
        bx = cx - w / 2 + (i + 0.5) * w / n
        bump = h * (0.55 + 0.45 * math.sin(math.pi * (i + 0.5) / n)) * (0.8 + 0.4 * noise(i, k, 31))
        r = w / n * 0.8
        for y in range(int(base_y - bump) - 1, base_y + 1):
            for x in range(int(bx - r) - 1, int(bx + r) + 2):
                if ((x - bx) / r) ** 2 + ((y - (base_y - bump + r * 0.9)) / max(bump, 1)) ** 2 <= 1.0 or \
                        (y >= base_y - bump * 0.45 and abs(x - bx) <= r):
                    pts.add((x, y))
    for (x, y) in pts:
        g.set(x, y, 'm')
    for (x, y) in pts:
        if (x, y + 1) not in pts:
            g.set(x, y, 'd')
        elif (x, y - 1) not in pts or (x + light, y) not in pts:
            g.set(x, y, 'H')
    return pts
