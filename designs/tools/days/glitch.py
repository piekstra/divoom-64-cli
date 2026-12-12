"""glitch: Glitch, Days to Mark (April Fools' Day).

A calm, pretty lake at sunset in classic warm pixel-art colours: a violet sky warming to
peach and gold at the horizon, the sun setting into a notch between hazy mauve mountains,
a darker ridge and a far treeline along the water, and the lake holding all of it upside
down, with a column of gold glitter under the sun. On the left shore tall pines catch the
sunset on their right edges; on the right a log cabin with a lit window, a stone chimney
and a short dock, two more pines behind it, and grass in front with reeds at the water.

The loop's small story (32 frames at 170 ms, 5.4 s): the landscape holds clean for twelve
frames (2 s). Then it glitches, gently: three bands of rows slide sideways a few pixels (the
far treeline left, the lake's glitter right, the dock and the cabin's door right), one band
of sky above the mountains shifts its palette to magenta and cyan, and a handful of 2x2 and
3x3 tiles show the wrong colour or a patch of the picture from somewhere else (a piece of the
sun on the grass, the cabin's window on the ground). Each fades in over two to four frames,
holds, and fades out the same way, once a loop; everything is back by frame 25 and the
landscape holds clean again for seven frames before the loop starts over, as if nothing
happened.

The comfort rule is the design's: nothing blinks or changes brightness faster than twice a
second at any pixel, and no flash. A slide is drawn as a crossfade between the band where it
was and where it goes (a sub-pixel slide: a pixel never passes through the colours between),
with its top and bottom rows at half strength for soft edges, so every pixel changes once
going out and once coming back, at least 0.68 s apart. No two effects share a pixel. No
strobing, no noise snow, no inversion. build() measures the written scenes for both rules
(blink_report() and flicker_report(), the library's flicker.py rule) and for a flash.

The face keeps x 12-52, y 4-24 for the sky alone, with the clock (cream) and the date
(warm gold) on its deep violet, and nothing changes within a pixel of it (moving pixels stay
below row 27, or in the side columns). The art version raises the far range into two
snow-capped peaks in that sky, adds clouds across it, and glitches there too: a second
magenta and cyan band in the high sky, a slice through the peaks and two more tiles.

Everything is composed as flat colours per frame and pressed into the scene (still pixels)
and one moving layer, the way Spring Arrives' kit does it; the flicker guards, press() and the
review views are copied from it (this series has no kit of its own yet).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, hexc, mix, contrast  # noqa: E402
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, CALM, C, near_calm  # noqa: E402

SLUG = 'glitch'
FRAMES = 32
SPEED = 170
META = {"title": "Glitch", "category": "creative",
        "description": "A calm lake at sunset, with pines and a log cabin on the shore, glitches for a moment "
                       "and then snaps back as if nothing happened. #aprilfools #glitch #pixelart"}

# Clock in cream, date in warm gold, on the deep violet of the upper sky.
TEXT = ('#FFF3DC', '#FFD27E')
MIN_TEXT_CONTRAST = 4.5

# The comfort rule (as Spring Arrives' kit): no pixel brightens and dims faster than this; no
# pixel goes on, off and on again (each change >= FLICKER_DELTA luma) in under FLICKER_SECONDS;
# no more than FLASH_SHARE of the panel jumps 20 L* in one step.
MAX_HZ = 2.0
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
FLASH_SHARE = 0.05

# ---- layout

SUN = (32, 35, 5)       # centre x, y and radius
WATER = 40              # the lake's first row


def shore(x):
    """The ground's first row at column x: a bank on the left, a low beach, the cabin's rise."""
    if x < 18:
        return 52 + (x >= 8)
    if x < 30:
        return 54 + (x >= 24)
    if x < 42:
        return 56 - (x >= 38)
    return 53


# ---- colour helpers

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def stops_at(stops, y):
    if y <= stops[0][0]:
        return stops[0][1]
    for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
        if y0 <= y <= y1:
            return mix(c0, c1, (y - y0) / max(1, y1 - y0))
    return stops[-1][1]


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def hashf(*a):
    """A steady pseudo-random 0..1 from integers (no state, so every frame agrees)."""
    h = 2166136
    for v in a:
        h = ((h ^ (int(v) & 0xFFFF)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 15
    h = (h * 73244475) & 0xFFFFFFFF
    h ^= h >> 16
    return (h & 0xFFFFFF) / float(1 << 24)


def ridge(keys, x):
    """A ridge's top row at column x, between (x, y) key points."""
    for (x0, y0), (x1, y1) in zip(keys, keys[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)
    return keys[-1][1]


# ---- the picture, as flat colours

SKY = [(0, '#221C4C'), (8, '#2E2258'), (16, '#432866'), (22, '#5C2E6E'), (26, '#7E3872'),
       (29, '#B04C6E'), (32, '#DA6A62'), (35, '#F28E58'), (38, '#FDB660'), (40, '#FFCC74')]
SUN_RAMP = ['#FFF8DC', '#FFEBB0', '#FFD688']


def sky(pic, art):
    sx, sy, _ = SUN
    for y in range(N):
        for x in range(N):
            c = stops_at(SKY, y)
            d = math.hypot(x - sx, (y - sy) * 1.3)
            g = max(0.0, 1 - d / 17) ** 2 * 0.5
            if g > 0:
                c = mix(c, '#FFD890', g)
            pic[(x, y)] = c
    clouds = [(0, 9, 5, 6), (55, 63, 8, 9), (56, 61, 11, 12)]
    if art:
        clouds += [(14, 30, 11, 12), (19, 26, 13, 14), (36, 50, 8, 9), (40, 47, 10, 11), (24, 40, 20, 21)]
    for x0, x1, y0, y1 in clouds:
        for x in range(x0, x1 + 1):
            for y in (y0, y1):
                if y == y1 and (x == x0 or x == x1):
                    continue
                lit = y == y1
                base = pic[(x, y)]
                pic[(x, y)] = mix(base, '#F4A08A' if lit else '#9A5482', 0.7 if lit else 0.55)


def sun(pic):
    sx, sy, r = SUN
    for y in range(sy - r, sy + r + 1):
        for x in range(sx - r, sx + r + 1):
            d = math.hypot(x - sx, y - sy)
            if d <= r - 0.3:
                pic[(x, y)] = SUN_RAMP[0] if d < r - 2.2 else SUN_RAMP[1] if d < r - 1.0 else SUN_RAMP[2]


FAR_FACE = [(0, 31), (8, 29), (18, 27), (26, 33), (31, 37), (35, 37), (39, 33), (45, 28), (52, 30),
            (58, 27), (63, 29)]
FAR_ART = [(0, 31), (8, 26), (18, 15), (24, 23), (28, 31), (31, 37), (35, 37), (39, 31), (46, 20),
           (52, 27), (58, 25), (63, 28)]
MID = [(0, 30), (6, 32), (14, 35), (22, 38), (28, 39), (38, 39), (44, 37), (50, 34), (56, 31), (63, 29)]


def mountains(pic, art):
    far = FAR_ART if art else FAR_FACE
    for x in range(N):
        top = int(round(ridge(far, x)))
        for y in range(top, WATER):
            c = mix('#B65E7C', '#7E4272', min(1.0, (y - top) / 9))
            if y == top:
                c = '#E08A84' if x < SUN[0] + 2 else '#C87082'       # the sunset on its crest
            if art and y < 25 and y - top < 3 + (x % 3 == 0):
                c = '#F6D2CC' if y - top < 2 else '#C898B4'            # snow on the high peaks
            pic[(x, y)] = c
    for x in range(N):
        top = int(round(ridge(MID, x)))
        for y in range(top, WATER):
            c = mix('#64305E', '#3E2050', min(1.0, (y - top) / 6))
            if y == top:
                c = '#9A4E6C'
            pic[(x, y)] = c
    # the far shore's treeline along the water: little pine tips
    tall = [0] * N
    c = 1
    while c < N:
        h = 2 + int(hashf(c, 5) * 3)
        for x in range(c - 2, c + 3):
            if 0 <= x < N:
                tall[x] = max(tall[x], h - 2 * abs(x - c) + (abs(x - c) == 1))
        c += 3 + int(hashf(c, 9) * 3)
    for x in range(N):
        for y in range(WATER - max(1, tall[x]), WATER):
            pic[(x, y)] = '#2C1A3A'


def lake(pic):
    sx = SUN[0]
    for y in range(WATER, N):
        src = 2 * WATER - 1 - y
        depth = (y - WATER) / 14
        for x in range(N):
            # each other row a pixel off: a calm ripple breaks the reflection a little
            ox = x + (1 if (y - WATER) % 4 == 2 else 0)
            c = pic.get((min(N - 1, ox), src), '#2A1E48')
            pic[(x, y)] = mix(c, '#2A1E4A', 0.30 + 0.25 * depth)
    # the sun's glitter on the water, in dashes that narrow toward us
    for y in range(WATER + 1, 54):
        if (y - WATER) % 2 == 0:
            continue
        w = 4.5 - 0.22 * (y - WATER)
        off = int(round((hashf(y, 3) - 0.5) * 2))
        for x in range(int(sx - w) + off, int(sx + w) + off + 1):
            edge = abs(x - sx - off) > w - 1.5
            pic[(x, y)] = mix(pic[(x, y)], '#FFE6A8', 0.45 if edge else 0.8)
    # a few pale ripple lines of sky
    for y, x0, n in ((43, 8, 5), (45, 46, 4), (47, 14, 4), (49, 50, 3), (51, 6, 4), (44, 22, 3)):
        for x in range(x0, x0 + n):
            pic[(x, y)] = mix(pic[(x, y)], '#F0A8A0', 0.35)


def pine(pic, cx, top, base, halfw, lit):
    """A pine in silhouette at sunset, tiered, its edge toward the sun (lit=+1 right, -1 left)
    warm, with a trunk at its foot."""
    h = base - top - 2
    for y in range(top, base - 1):
        f = (y - top + 1) / h
        tier = ((y - top) % 4) / 3.0
        w = halfw * f * (0.62 + 0.38 * tier) + 0.3
        x0, x1 = int(round(cx - w)), int(round(cx + w))
        for x in range(x0, x1 + 1):
            c = '#1C3230' if (x - cx) * lit >= 0 else '#142428'
            edge = x1 if lit > 0 else x0
            if x == edge:
                c = '#B0844E' if y < top + h * 0.55 else '#6E6A40'
            elif x == edge - lit:
                c = '#3E5238'
            if 0 <= x < N:
                pic[(x, y)] = c
    for y in range(base - 1, base + 1):
        for x in (cx, cx + (1 if lit < 0 else -1)):
            pic[(x, y)] = '#3A2420'


def ground(pic):
    for x in range(N):
        s = shore(x)
        for y in range(s, N):
            c = mix('#3E4A2C', '#232C20', min(1.0, (y - s) / 7))
            if y == s:
                c = '#8C7A48' if 24 <= x < 42 else '#6E6A3C'        # a pebbly beach, a lit grass edge
            elif hashf(x, y, 2) > 0.88:
                c = '#4E5A34'
            pic[(x, y)] = c
    # reeds at the water on the left
    for x, h in ((18, 4), (19, 3), (21, 5), (22, 3), (24, 4)):
        s = shore(x)
        for y in range(s - h, s):
            pic[(x, y)] = '#3C4428' if y > s - h else '#A08A4A'


def cabin(pic):
    # chimney
    for y in range(39, 44):
        for x in (53, 54):
            pic[(x, y)] = '#8C7C82' if y == 39 else ('#5C5064' if x == 54 else '#76666E')
    # roof
    for y, (x0, x1) in zip(range(43, 47), ((47, 54), (46, 55), (45, 56), (44, 57))):
        for x in range(x0, x1 + 1):
            c = '#4A2630' if y > 43 else '#C8705A'
            if x == x0 and y > 43:
                c = '#A85A50'                         # its end toward the sun
            pic[(x, y)] = c
    # log walls
    for y in range(47, 53):
        for x in range(45, 57):
            c = '#7E4C30' if y % 2 else '#62392A'
            if x == 45:
                c = '#C07A4A' if y % 2 else '#9A5E3A'   # the end toward the sun
            pic[(x, y)] = c
    # window, lit
    for y in range(48, 51):
        for x in range(47, 50):
            pic[(x, y)] = '#FFE09A' if (x, y) != (48, 49) else '#FFC870'
    for x in range(46, 51):
        pic[(x, 47)] = '#3A2018'
        pic[(x, 51)] = '#3A2018'
    for y in range(48, 51):
        pic[(46, y)] = '#3A2018'
        pic[(50, y)] = '#3A2018'
    # door
    for y in range(48, 53):
        for x in (52, 53, 54):
            pic[(x, y)] = '#3E2216' if x != 54 else '#2C1810'
    pic[(53, 50)] = '#C8A060'
    # the window's light on the grass below
    for x in range(45, 52):
        pic[(x, 53)] = mix(pic[(x, 53)], '#FFD080', 0.4 if 46 <= x <= 50 else 0.2)


def dock(pic):
    for x in range(34, 46):
        pic[(x, 50)] = '#B07650' if x % 3 else '#8E5C40'
        pic[(x, 51)] = '#5A3828'
    for x in (35, 39, 43):
        for y in (52, 53):
            pic[(x, y)] = '#2E1C1C'
    # its dark reflection under it
    for x in range(34, 46):
        pic[(x, 52)] = mix(pic.get((x, 52), '#2A1E4A'), '#1E1430', 0.5) if x not in (35, 39, 43) else pic[(x, 52)]


def picture(art):
    """The clean landscape: {(x, y): '#rrggbb'} for every pixel."""
    pic = {}
    sky(pic, art)
    sun(pic)
    mountains(pic, art)
    lake(pic)
    ground(pic)
    pine(pic, 58, 26, 53, 4, -1)
    pine(pic, 61, 15, 54, 4, -1)
    cabin(pic)
    dock(pic)
    pine(pic, 1, 22, 58, 3, 1)
    pine(pic, 5, 11, 60, 5, 1)
    pine(pic, 11, 30, 57, 4, 1)
    return pic


# ---- the glitch

def env(k, a, b, c, d):
    """0 before frame a, easing up to 1 by b, holding to c, easing down to 0 by d."""
    if k <= a or k >= d:
        return 0.0
    if k < b:
        return smoothstep((k - a) / (b - a))
    if k <= c:
        return 1.0
    return smoothstep((d - k) / (d - c))


def wrong_palette(c):
    """The colour in the glitch's palette: dark to violet, middle to magenta, light to cyan."""
    t = min(1.0, luma(c) / 230)
    if t < 0.5:
        return mix('#3C1470', '#FF38B8', t * 2)
    return mix('#FF38B8', '#64F4FF', (t - 0.5) * 2)


# (rows, strength per row for soft edges, envelope)
BANDS_FACE = [((28, 34), (0.5, 1, 1, 1, 1, 1, 0.5), (12, 16, 20, 24))]
BANDS_ART = BANDS_FACE + [((11, 17), (0.5, 1, 1, 1, 1, 1, 0.5), (13, 17, 20, 24))]
# (rows, shift in pixels, strength per row, envelope)
SLICES_FACE = [((36, 39), -3, (0.5, 1, 1, 0.5), (14, 16, 21, 23)),
               ((42, 46), 4, (0.5, 1, 1, 1, 0.5), (13, 15, 20, 22)),
               ((49, 52), 2, (0.5, 1, 1, 0.5), (15, 17, 21, 23))]
SLICES_ART = SLICES_FACE + [((19, 24), -3, (0.5, 1, 1, 1, 1, 0.5), (14, 17, 20, 23))]
# (x, y, size, a colour or a source corner to copy from, envelope)
TILES_FACE = [(2, 25, 3, '#4CF0F0', (13, 15, 19, 21)),
              (58, 7, 2, '#FF40C0', (14, 16, 20, 22)),
              (21, 57, 3, (30, 32), (16, 18, 22, 24)),
              (40, 40, 2, '#30E0A0', (15, 17, 21, 23)),
              (59, 56, 3, (47, 48), (17, 19, 22, 24)),
              (8, 61, 2, '#FF40C0', (14, 16, 20, 22))]
TILES_ART = TILES_FACE + [(30, 7, 3, '#4CF0F0', (15, 17, 21, 23)),
                          (50, 7, 2, (47, 48), (13, 15, 19, 21))]


def frames_of(art, n=FRAMES):
    pic = picture(art)
    bands = BANDS_ART if art else BANDS_FACE
    slices = SLICES_ART if art else SLICES_FACE
    tiles = TILES_ART if art else TILES_FACE
    owner = {}

    def claim(p, what):
        assert owner.setdefault(p, what) == what, (p, owner[p], what)

    out = []
    for k in range(n):
        f = dict(pic)
        for (y0, y1), rows, e in bands:
            s = env(k, *e)
            for y in range(y0, y1 + 1):
                for x in range(N):
                    claim((x, y), ('band', y0))
                    if s:
                        f[(x, y)] = mix(pic[(x, y)], wrong_palette(pic[(x, y)]), s * rows[y - y0])
        for (y0, y1), dx, rows, e in slices:
            s = env(k, *e)
            for y in range(y0, y1 + 1):
                for x in range(N):
                    claim((x, y), ('slice', y0))
                    if s:
                        src = pic[(max(0, min(N - 1, x - dx)), y)]
                        f[(x, y)] = mix(pic[(x, y)], src, s * rows[y - y0])
        for (tx, ty, size, what, e) in tiles:
            s = env(k, *e)
            for j in range(size):
                for i in range(size):
                    p = (tx + i, ty + j)
                    claim(p, ('tile', tx, ty))
                    if s:
                        c = what if isinstance(what, str) else pic[(what[0] + i, what[1] + j)]
                        f[p] = mix(pic[p], c, s)
        out.append(f)
    return out


# ---- composed frames into a version (from Spring Arrives' kit)

def still_and_moving(frames):
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def press(v, frames, name='motion', role='anim'):
    """Pixels the same in every frame go into the still scene as fixed colours, the ones that
    change into one layer `name`. On the face nothing is printed in the clock's space, and a
    changing pixel beside it (paint_kit.near_calm) is refused."""
    still, moving = still_and_moving(frames)
    for (x, y), c in still.items():
        if v.free(x, y):
            v.base.put(x, y, C(c))
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    if any(moving):
        v.anim(name, moving, role=role, lit=False)
    return still, moving


def paint(v):
    """The face's backdrop is the plain sky over the whole panel (the clock's space shows only
    it); the scene and the glitch are pressed over it. The art version has no backdrop."""
    frames = frames_of(v.art)
    if not v.art:
        plain = {}
        sky(plain, False)
        for (x, y), c in plain.items():
            v.back.put(x, y, C(c))
        for (x, y), c in frames[0].items():
            if paint_kit.in_calm(x, y):
                assert c == plain[(x, y)] and all(f[(x, y)] == c for f in frames), (x, y)
    press(v, frames, name='glitch')


# ---- checks (from Spring Arrives' kit)

def lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def _peaks(seq, swing):
    n = len(seq)
    if seq.max() - seq.min() < swing:
        return []
    i0 = int(np.argmin(seq))
    peaks = []
    rising, ext, ext_s = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if rising:
            if val > ext:
                ext, ext_s = val, s
            elif val < ext - swing:
                peaks.append(ext_s)
                rising, ext, ext_s = False, val, s
        else:
            if val < ext:
                ext, ext_s = val, s
            elif val > ext + swing:
                rising, ext, ext_s = True, val, s
    return peaks


def blink_report(scene, frames, swing=8.0):
    """How fast the pixels blink (one over the shortest time between two peaks of `swing` L*),
    how many are over MAX_HZ, and the biggest share of the panel that jumps 20 L* in a step."""
    n = len(frames)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(frames)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if len(pk) >= 2:
                gaps = [b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]
                rates[y, x] = 1.0 / (min(gaps) * step)
            elif pk:
                rates[y, x] = 1.0 / (n * step)
    jumps = [float((np.abs(L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n)]
    changes = [float(np.any(frames[(k + 1) % n] != frames[k], axis=2).mean()) for k in range(n)]
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > MAX_HZ + 1e-9).sum()), 'flash': max(jumps), 'step': max(changes)}


def flicker_report(scene, frames, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The library's flicker.py rule: every pixel whose luma goes on, off and on again, each
    change at least `delta`, in under `seconds`, round the loop. Empty is a pass."""
    dt = scene.get('speed_ms', 150) / 1000.0
    lum_ = [0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames]
    n = len(lum_)
    steps = np.stack([lum_[(k + 1) % n] - lum_[k] for k in range(n)])
    out = {}
    ys, xs = np.nonzero(np.abs(steps).max(axis=0) >= delta)
    for y, x in zip(ys, xs):
        turns = []
        for k in range(n):
            d = steps[k, y, x]
            if abs(d) >= delta and (not turns or turns[-1][1] != np.sign(d)):
                turns.append((k, np.sign(d)))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < seconds:
            out[(int(x), int(y))] = best
    return out


def text_contrast(text=TEXT):
    """The clock's and the date's lowest contrast with the face's sky behind them (x 12-52,
    rows 4-25)."""
    pic = picture(False)
    cs = {pic[(x, y)] for x in range(CALM[0], CALM[2] + 1) for y in range(CALM[1], CALM[3] + 2)}
    return (min(contrast(rgb(text[0]), rgb(c)) for c in cs), min(contrast(rgb(text[1]), rgb(c)) for c in cs))


def build(n=FRAMES, speed_ms=SPEED):
    bg = {"gradient": [SKY[0][1], SKY[2][1]]}
    path, problems, code = paint_kit.build(SLUG, paint, META, TEXT, bg, n=n, speed_ms=speed_ms)
    found = []
    cl, dt = text_contrast()
    print(f'text on the sky: clock {TEXT[0]} {cl:.2f}:1, date {TEXT[1]} {dt:.2f}:1')
    if min(cl, dt) < MIN_TEXT_CONTRAST:
        found.append(f'text contrast {min(cl, dt):.2f}:1 under {MIN_TEXT_CONTRAST}:1')
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        r = blink_report(sc, fr)
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz at {r['where']}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"biggest step {100 * r['step']:.1f}% of the panel changes, {100 * r['flash']:.1f}% jumps 20 L*")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
        fl = flicker_report(sc, fr)
        if fl:
            worst = min(fl, key=fl.get)
            found.append(f'{name}: {len(fl)} px flicker on-off-on in under {FLICKER_SECONDS:g} s, worst {worst}')
        print(f'{name} flicker:', f'{len(fl)} px' if fl else 'none')
    print('glitch checks:', found or 'clean')
    return path, problems + found, code


# ---- review views (from Spring Arrives' kit)

def _frames(version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, SLUG, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(keys, version='face', scale=8, name=None, frames=None):
    """The listed frames side by side at `scale`, numbered, as keys-<version>.png."""
    fr = frames or _frames(version)
    side = N * scale
    sheet = Image.new('RGB', (len(keys) * (side + 8) - 8, side + 16), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i * (side + 8), 16))
        _label(sheet, f'{version} frame {k % len(fr)}', i * (side + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'keys-{version}.png')
    sheet.save(out)
    return out


def seam_view(version='face', scale=8):
    fr = _frames(version)
    n = len(fr)
    return key_frames([n - 2, n - 1, 0, 1], version, scale, f'seam-{version}.png', fr)


def panel_view(frames=(0, 18)):
    """The face and the art version at 1x and 2x on a dark ground, clean and mid-glitch."""
    face, art = _frames('face'), _frames('art')
    rows = len(frames)
    w = 2 * (N + 16) + 2 * (2 * N + 16) + 16
    sheet = Image.new('RGB', (w, rows * (2 * N + 24) + 24), (24, 24, 24))
    for r, k in enumerate(frames):
        x, top = 16, 24 + r * (2 * N + 24)
        for scale in (1, 2):
            for im in (face[k], art[k]):
                sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, top))
                x += N * scale + 16
        _label(sheet, f'frame {k}', 16, top - 12)
    _label(sheet, '1x face, art   2x face, art', 16, 2)
    out = os.path.join(DESIGNS, SLUG, 'panel.png')
    sheet.save(out)
    return out


def crop_view(box, frames, version='face', scale=8, name=None):
    fr = _frames(version)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k % len(fr)][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        _label(sheet, f'{version} {k % len(fr)}', i * (w + 8) + 2, 2)
    out = os.path.join(DESIGNS, SLUG, name or f'crop-{version}.png')
    sheet.save(out)
    return out


def review():
    out = [key_frames((0, 14, 18, 26), 'face'), key_frames((0, 14, 18, 26), 'art'),
           seam_view('face'), seam_view('art'), panel_view(),
           crop_view((26, 34, 63, 53), range(12, 26), 'face', 6, 'crop-slices-face.png')]
    print('review:', ', '.join(out))
    return out


if __name__ == '__main__':
    _, problems, code = build()
    review()
    if problems or code:
        print('PROBLEMS:', problems, 'check exit', code)
        sys.exit(1)
