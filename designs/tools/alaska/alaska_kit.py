"""Alaska: what the series' fourteen landscapes share.

A daily series from 2027-06-28, in midsummer, when the sun barely sets and the salmon run. The
place is the subject: water, mountain, forest and light. An animal gives it life, whole, seen
from a distance and doing something, at most about a third of the panel wide and high.

The series' rules
- One light: the long gold of the midnight sun from the left, over blue water, ice and spruce
  green. No noon glare and no black night.
- Loop: 48 frames at 200 ms. One story a loop, quiet before and after it, and an honest join.
- Face: the clock at y 6 and the date at y 18, on sky that runs off the panel's edges with no
  box. Nothing changes at x 10-54 above row 28 (paint_kit.near_calm); press() refuses it.
- Clock and date: TEXT['dark'] on a light sky, TEXT['light'] on a deep one, as SKY_TEXT says;
  4.5:1 or better on every pixel behind them.
- No crosses, in any frame: look at masts, struts, window bars, poles and birds seen head on.
- The surest way past the flicker checks: figures change on even frames only, even(k), and what
  flows or drifts moves between tones close together.

How a picture is made
A frame is a dict with a colour for every pixel, {(x, y): '#rrggbb'}. Write frame(k, art), which
paints frame k of the face or the art version back to front, and hand it to build():

    import alaska_kit as ak

    def frame(k, art):
        f, worth = ak.ground(ak.SKIES['gold morning']), {}
        ak.lay(f, ak.far_range([(10, 14), (34, 8), (52, 16)], 30))
        ak.lay(f, ak.spruces(0, 63, 32, 4, 8, floor=3))
        ak.still_water(f, k, 33, 63, lambda x, y: ak.tone('ak_water', 7 - (y - 33) / 8))
        ak.place(f, worth, MOOSE, LEGEND, 20, 34, eyes='e', head='hn')
        return f, worth         # worth: how dear each pixel is to calm(); or return f alone

    if __name__ == '__main__':
        problems, code = ak.build(SLUG, frame, META, text='dark', keep=KEEP)
        ak.review(SLUG, KEYS)
        ak.finish(problems, code)

build() paints every frame twice, fits both versions to one palette, runs calm(), presses them
into scenes, writes them and runs every check on the scenes as written. Paint what never changes
once and copy it: frame() is called four times for each frame.

What is here
- colour: TEXT; SKIES and SKY_TEXT (gold morning, open sea, pale fog, ice blue, evening gold,
  midnight rose, and the pair that reads on each); the ak_* ramps, 11 steps from dark to light,
  and tone(ramp, step) with fractional steps; make_ramp() and register_ramps() for a design's own
  ramps (name them ak_<design>_<what>); mix(), stops_colour(), noise() and vnoise() (soft patches);
- painting: ground, lay, rect, sprite, mirror, moved, line, polygon, curve, thick, disc, outlined,
  rim (a low light's edge on a figure), shrunk (a sprite without chosen rows and columns);
- land: hazed (distance), far_range (lit and shaded faces, with snow), spruce, spruces (a row);
- water and air: still_water (a slow reflection), falling (a waterfall), mist, spray (each pixel
  lit once), lay_light (either of them laid over a frame);
- animals: place, which lays a whole sprite and tells calm() to spare it, its eyes first;
- motion: ease, even, at_frame (a timeline of held poses);
- finishing: calm, settle, press, build, finish;
- checks: text, blink, flicker, flash, seam (all of them: faults()), eyes_lost, same_twice;
- review pictures in the design's folder: review(), or key_frames, every_frame, panel_view.

salmon_falls.py is the model: falls, mist, spray, and animals at three distances.
Run this file on its own to see every check refuse a bad picture: python alaska_kit.py
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, hexc, mix, contrast, fit_palette  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, C, stops_colour, near_calm, register_ramps, finish  # noqa: E402,F401

FRAMES = 48
MAX_HZ = 2.0                # no pixel brightens and dims faster than this
FLICKER_DELTA = 12          # flicker.py's rule: a change of this much luma, back, and again,
FLICKER_SECONDS = 0.5       # in under this long, is a flicker
FLASH_SHARE = 0.10          # no more of the panel may jump 20 L* the same way in one step
SEAM_RATIO = 1.25           # the last frame runs into the first in a step no bigger than the others
MIN_TEXT_CONTRAST = 4.5
TEXT_BOX = (14, 5, 49, 24)  # where a time or a date can be
INK = '#1E1830'             # the dark edge round a figure: violet, not black


# ---- colour

# (clock, date): navy and plum on a light sky, cream and straw on a deep one.
TEXT = {'dark': ('#0A1840', '#5C0A38'), 'light': ('#FFF8E0', '#FFDC7C')}

# Skies, top to bottom as (row, colour) stops, with no step where the clock's space ends.
SKIES = {
    'gold morning': [(0, '#C4D4D4'), (9, '#DEDCC2'), (19, '#F8DFA8'), (29, '#FFD68C'), (63, '#FFD68C')],
    'open sea': [(0, '#8EC4E4'), (12, '#A4D2E8'), (26, '#C2E2E8'), (38, '#E6EEDC'), (63, '#F4EED0')],
    'pale fog': [(0, '#C6D4D8'), (12, '#D4DCD8'), (26, '#E6E4D4'), (40, '#F4E8CC'), (63, '#F4E8CC')],
    'ice blue': [(0, '#9CC8E8'), (12, '#B0D6EE'), (26, '#CAE6F2'), (40, '#E6F4F2'), (63, '#E6F4F2')],
    'evening gold': [(0, '#C8C4D4'), (12, '#E2CCBE'), (26, '#FAD49A'), (40, '#FFC878'), (63, '#FFC070')],
    'midnight rose': [(0, '#2C3468'), (12, '#40396F'), (26, '#6A4478'), (38, '#B0647E'), (50, '#EE9C80'),
                      (63, '#FFC88C')],
}
SKY_TEXT = {name: 'light' if name == 'midnight rose' else 'dark' for name in SKIES}


def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from dark to light."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


# In the series' light a sunlit surface sits at about step 7-9 and its shade at 2-4.
register_ramps({name: make_ramp(keys) for name, keys in {
    'ak_spruce':   ['#0C1F2C', '#16383A', '#2A5844', '#5C8448', '#BCBC60'],
    'ak_tundra':   ['#2C2430', '#5E4A34', '#94803C', '#C8B458', '#F2E698'],
    'ak_grass':    ['#14302E', '#2E5A38', '#5C8A3C', '#A0B850', '#E6E288'],
    'ak_fireweed': ['#4A1444', '#8C2464', '#CC4488', '#F080AC', '#FFC4D0'],
    'ak_rock':     ['#1E2034', '#40445A', '#72727E', '#B0A698', '#F0DCB4'],
    'ak_far':      ['#4A5C88', '#6C7EA4', '#98A2BA', '#CCC4C4', '#F8E0C0'],     # a range through miles of air
    'ak_snow_sun': ['#A48C9C', '#D8AC9C', '#F8CC98', '#FFE6B8', '#FFF8E0'],
    'ak_snow_shade': ['#33466E', '#566C98', '#7E96BC', '#A8BEDA', '#D4E2F0'],
    'ak_ice':      ['#0C2C5C', '#1C66A0', '#48A4D4', '#98D8EC', '#F0FCFC'],
    'ak_deep':     ['#081A34', '#103454', '#1C5674', '#3C8498', '#9CC8C4'],
    'ak_water':    ['#0E3448', '#1C6474', '#409A9C', '#94CCB8', '#FAECC0'],
    'ak_foam':     ['#5C88A0', '#8CB4C0', '#BCD6D4', '#E8ECDC', '#FFFCEC'],
    'ak_fur':      ['#1E1018', '#4A2820', '#804A28', '#BC7C3C', '#FCD07C'],
    'ak_wood':     ['#281C28', '#5C3C34', '#946444', '#CC9C60', '#FCE0A4'],
    'ak_red':      ['#3C0C1C', '#841C20', '#CC3C28', '#F47C50', '#FFCC9C'],
    'ak_yellow':   ['#4C2C1C', '#A06420', '#E0A430', '#F8D060', '#FFF0B0'],
    'ak_blue':     ['#101C44', '#20447C', '#3C7CB4', '#80B8DC', '#D4ECF4'],
    'ak_green':    ['#0C2C2C', '#1C5C4C', '#3C9470', '#88C898', '#DCF4CC'],
    'ak_white':    ['#4C4C6C', '#8C90A8', '#C8C8CC', '#F4ECD8', '#FFFCF0'],
}.items()})


def tone(ramp, step):
    """The colour of `ramp` at a step from 0 (dark) to 10 (light), mixed between its two nearest."""
    r = paint_kit.RAMPS[ramp]
    s = max(0.0, min(len(r) - 1.0, step))
    i = min(len(r) - 2, int(s))
    return mix(r[i], r[i + 1], s - i)


def vnoise(x, y, scale=4.0, seed=0):
    """Soft noise in 0..1 with features about `scale` px across (a number, or one for x and one
    for y), for rock, foam and mist that vary in patches and not in specks."""
    sx, sy = scale if isinstance(scale, tuple) else (scale, scale)
    fx, fy = x / sx, y / sy
    x0, y0 = math.floor(fx), math.floor(fy)
    tx, ty = ease(fx - x0), ease(fy - y0)
    a, b, c, d = (noise(x0 + i, y0 + j, seed) for j in (0, 1) for i in (0, 1))
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


# ---- painting: a frame is {(x, y): '#rrggbb'}

def ground(stops):
    """A whole frame from (row, colour) stops."""
    return {(x, y): stops_colour(stops, y) for y in range(N) for x in range(N)}


def lay(f, *layers):
    """Paint dicts of pixels into a frame, the last on top; what falls off the panel is dropped."""
    for px in layers:
        for (x, y), c in px.items():
            if 0 <= x < N and 0 <= y < N:
                f[(x, y)] = c


def rect(x0, y0, x1, y1, c):
    """The pixels of x0..x1, y0..y1 (inclusive) in one colour, or in c(x, y)."""
    return {(x, y): c(x, y) if callable(c) else c for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def sprite(rows, legend, x0=0, y0=0):
    """A character grid as pixels, its top left at (x0, y0); characters not in legend are clear."""
    return {(x0 + i, y0 + j): legend[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch in legend}


def mirror(px, width):
    """Pixels turned to face the other way, within `width` columns."""
    return {(width - 1 - x, y): c for (x, y), c in px.items()}


def moved(px, dx, dy):
    return {(x + dx, y + dy): c for (x, y), c in px.items()}


def line(x0, y0, x1, y1):
    """The pixels of a straight line, ends included."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(math.floor(x0 + (x1 - x0) * i / n + 0.5), math.floor(y0 + (y1 - y0) * i / n + 0.5)) for i in range(n + 1)]


def polygon(pts):
    """The pixels whose centres lie in a polygon of (x, y) corners, in reading order."""
    out = []
    for y in range(N):
        for x in range(N):
            inside = False
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                    inside = not inside
            if inside:
                out.append((x, y))
    return out


def curve(pts, per=12):
    """A smooth curve through points (Catmull-Rom), `per` samples between each two."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(per):
            t = i / per
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out + [tuple(map(float, pts[-1]))]


def thick(points, c, w=2.0):
    """A limb: every pixel within w / 2 of the line through the points."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        dx, dy = xb - xa, yb - ya
        far = dx * dx + dy * dy or 1
        for y in range(math.floor(min(ya, yb) - w), math.ceil(max(ya, yb) + w) + 1):
            for x in range(math.floor(min(xa, xb) - w), math.ceil(max(xa, xb) + w) + 1):
                u = max(0, min(1, ((x - xa) * dx + (y - ya) * dy) / far))
                if math.hypot(x - xa - u * dx, y - ya - u * dy) <= w / 2:
                    out[(x, y)] = c
    return out


def disc(cx, cy, d):
    """The pixels of a disc d px across that stays round. 3 px across is a full square: without
    its corners it would be a cross. For an even d, (cx, cy) is the upper left of its middle four."""
    half, mid, r2 = (d - 1) // 2, (d - 1) / 2.0, d * d / 4.0
    return [(cx - half + i, cy - half + j) for j in range(d) for i in range(d)
            if d <= 3 or (i - mid) ** 2 + (j - mid) ** 2 <= r2]


def outlined(px, edge=INK, corners=False):
    """Pixels with a one-pixel edge round them, so a figure stands out from what is behind it."""
    near = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (corners or not (i and j))]
    out = {(x + i, y + j): edge for (x, y) in px for i, j in near}
    out.update(px)
    return out


def rim(px, light='#FFF0B8', side=(-1, 0), amount=0.35, spare=()):
    """A low light's edge on a figure: pixels with nothing beside them on `side` turn towards
    `light`, but for the colours in `spare`. Use it before outlined()."""
    return {(x, y): mix(c, light, amount) if (x + side[0], y + side[1]) not in px and c not in spare else c
            for (x, y), c in px.items()}


def shrunk(rows, drop_rows=(), drop_cols=()):
    """A sprite's grid without the rows and columns named: a smaller figure with crisp edges."""
    return [''.join(ch for i, ch in enumerate(row) if i not in drop_cols)
            for j, row in enumerate(rows) if j not in drop_rows]


# ---- motion

def ease(u):
    """0 at u <= 0, 1 at u >= 1, easing in and out between."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def at_frame(timeline, k):
    """The last entry of [(first frame, value), ...] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


def even(k):
    """The even frame a figure's pose is held from: every pose lasts two frames."""
    return k // 2 * 2


# ---- land

def hazed(c, distance, haze='#F4DCB4'):
    """A colour seen through air: distance 0 (near) to 1 (lost in the haze)."""
    return mix(c, haze, max(0.0, min(1.0, distance)))


def far_range(summits, base, snowline=None, slope=0.75, haze='#F4DCB4', air=(0.1, 0.6), rock='ak_far',
              snow='ak_snow_sun', shade='ak_snow_shade', seed=1):
    """A mountain range from its summits, [(x, row), ...], down to row `base`. The sun is on the
    left: each summit's ridge wanders down and parts a lit face from a shaded one. Snow lies above
    `snowline` (a row; None for no snow), and the air thickens from air[0] at the top to air[1] at
    the base. slope: rows down for each column out. Returns its pixels."""
    top, out = min(y for _, y in summits), {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 1.6 * vnoise(x, s[0], 2.5, seed) - 0.8 * (x != s[0])
    for x in range(N):
        own = min(summits, key=lambda s: crest(s, x))
        for y in range(max(0, round(crest(own, x))), base + 1):
            down = y - own[1]
            ridge = own[0] + (vnoise(down, own[0], 3.5, seed + 3) - 0.35) * min(7.0, 0.8 * down)
            rib = vnoise(x + 0.8 * down * (-1 if x > ridge else 1), y * 0.3, 2.4, seed + 5)    # gullies down the face
            lit = x <= ridge
            white = snowline is not None and y + 5 * (rib - 0.5) < snowline + (0 if lit else 1.5)
            if white:
                c = tone(snow, 5.0 + 5.5 * rib) if lit else tone(shade, 3.2 + 5.0 * rib)
            else:
                c = tone(rock, (6.0 if lit else 2.0) + 2.4 * rib)
            out[(x, y)] = hazed(c, air[0] + (air[1] - air[0]) * (y - top) / max(1, base - top), haze)
    return out


def spruce(x, base, h, tones=(1.2, 4.2), far=0.0, haze='#F4DCB4', seed=0):
    """One spruce `h` px high, its foot at (x, base): a narrow spire of drooping boughs, its left
    side in the sun. tones: ramp steps in shade and in sun; far: how hazed it is."""
    out = {(x, base - h + 1): hazed(tone('ak_spruce', sum(tones) / 2), far, haze)}
    for i in range(1, h):
        half = min(h / 4.2, 0.45 + i * 0.2 + 0.75 * ((i + seed) % 3) / 2)
        for dx in range(-int(half + 0.4), int(half) + 1):
            sun = max(0.0, min(1.0, 0.45 - dx / (half + 0.8))) * (0.55 + 0.45 * ((i + seed) % 3 == 1))
            out[(x + dx, base - h + 1 + i)] = hazed(tone('ak_spruce', tones[0] + (tones[1] - tones[0]) * sun), far, haze)
    return out


def spruces(x0, x1, base, low, high, gap=3, seed=2, floor=0, **how):
    """A row of spruces from x0 to x1, `low` to `high` px tall and about `gap` apart, their feet at
    row `base` (or base(x)). floor: so many rows at their feet are filled, so that no sky shows
    between the trunks. how: what spruce() takes. Returns its pixels."""
    dark = hazed(tone('ak_spruce', how.get('tones', (1.2, 4.2))[0] + 0.5), how.get('far', 0.0), how.get('haze', '#F4DCB4'))
    out = {(c, (base(c) if callable(base) else base) - j): dark for c in range(x0, x1 + 1) for j in range(floor)}
    x, i = x0, 0
    while x <= x1:
        foot = base(x) if callable(base) else base
        h = low + (high - low) * noise(x, i, seed)
        out.update(spruce(x, foot, max(2, round(h)), seed=i, **how))
        x, i = x + max(1, round(gap * (0.6 + 0.8 * noise(i, x, seed + 1)))), i + 1
    return out


# ---- water and air

def still_water(f, k, top, bottom, base, strength=0.6, n=FRAMES, sway=0.7, wave=6.0, squash=1.0, fade=26.0,
                where=None, src=None):
    """Still water over rows top..bottom of a frame, changed in place: base(x, y) with what stands
    above row `top` mirrored in it, softened, and wavering once a loop in slow bands. squash above 1
    shortens the reflection; where(x, y) says which pixels are water; src is the picture to
    mirror, if not this frame."""
    src = src or dict(f)

    def soft(x, y):
        near = [src.get((min(N - 1, max(0, x + i)), y)) for i in (-1, 0, 1)]
        return mix(mix(near[0], near[2], 0.5), near[1], 0.5)
    for y in range(top, min(N - 1, bottom) + 1):
        j = y - top
        up = max(0, top - 1 - round(j / squash))
        dx = sway * min(1.0, 0.3 + j / 6) * math.sin(2 * math.pi * (k / n + j / wave))
        for x in range(N):
            if where is None or where(x, y):
                a, b = soft(math.floor(x + dx), up), soft(math.floor(x + dx) + 1, up)
                f[(x, y)] = mix(base(x, y), mix(a, b, (x + dx) % 1), strength * max(0.0, 1 - j / fade))


def falling(k, columns, ramp='ak_foam', n=FRAMES, bright=7.6, lanes=2.6, drift=0.9, length=9.0, cycles=4, seed=4):
    """Falling water that never flickers: steady pale lanes, and in each lane slow light that slides
    down it between tones close together. columns: {x: (lip row, foot row)}. lanes: how unlike the
    lanes are; drift: how far a pixel moves either way, in ramp steps; length: px from one light to
    the next; cycles: how many pass in a loop. Returns its pixels."""
    out = {}
    for x, (lip, foot) in columns.items():
        lane = vnoise(x, 0, 1.7, seed) - 0.5
        off = noise(x // 2, 7, seed)
        for y in range(lip, foot + 1):
            u = (y - lip) / max(1, foot - lip)
            wave = math.sin(2 * math.pi * ((y - lip) / length - cycles * k / n + off))
            fray = (vnoise(x, y, (1.6, 5.0), seed + 2) - 0.5) * 1.6
            out[(x, y)] = tone(ramp, bright + 2 * lanes * lane * (0.35 + 0.9 * math.sin(math.pi * min(1, u + 0.15)))
                               + fray + drift * wave + 1.2 * (y == lip))
    return out


def mist(k, thick, n=FRAMES, size=(9.0, 5.0), breath=0.45, seed=6):
    """Mist as {(x, y): 0..1}: each pixel thickens and thins once a loop, later the higher it is, so
    that the whole of it seems to rise. thick: {(x, y): its greatest strength}."""
    out = {}
    for (x, y), a in thick.items():
        turn = k / n + y / 26.0 + vnoise(x, y, size, seed)
        out[(x, y)] = a * (1 - breath + breath * math.sin(2 * math.pi * turn)) * (0.7 + 0.6 * vnoise(x, y, size, seed + 1))
    return out


def spray(bursts, n=FRAMES, seed=8, apart=5):
    """Drops thrown up and falling back, as n frames of {(x, y): 1..0}. bursts: [(first frame, x, y,
    drops, reach, height), ...]. A drop keeps each place for two frames, and no pixel is lit twice
    within `apart` frames, nor by two drops of one burst, so nothing flickers."""
    out, seen = [dict() for _ in range(n)], {}
    for b, (start, x0, y0, drops, reach, height) in enumerate(bursts):
        own = set()
        for i in range(drops):
            way = (2 * (i + 0.5) / drops - 1) * (0.6 + 0.4 * noise(i, b, seed))
            high, life = height * (0.5 + 0.5 * noise(i, b, seed + 1)), 3 + int(2 * noise(i, b, seed + 2))
            for s in range(life):
                u = (s + 1) / (life + 1)
                p = (round(x0 + way * reach * u), round(y0 - high * 4 * u * (1 - u)))
                at = even(start) + 2 * s
                if p in own or any(min((at - t) % n, (t - at) % n) < apart + 2 for t in seen.get(p, ())):
                    continue
                own.add(p)
                seen.setdefault(p, []).append(at)
                for h in (0, 1):
                    out[(at + h) % n][p] = 1 - 0.55 * u
    return out


def lay_light(f, strengths, c, share=1.0, where=None):
    """Lay mist or spray, {(x, y): 0..1}, over a frame in colour c."""
    for p, a in strengths.items():
        if p in f and a > 0 and (where is None or where(*p)):
            f[p] = mix(f[p], c, min(1.0, a * share))


# ---- animals

def place(f, worth, rows, legend, x, y, eyes='', head='', flip=False, where=None):
    """Lay a whole sprite, a character grid, with its top left at (x, y), whole pixels only, and note
    in `worth` how dear each of its pixels is to calm(): the characters in `eyes` first, then those
    in `head`, then the rest. flip: facing the other way; where(x, y): which pixels show (what
    stands in water shows above its line). Returns the pixels it lies on."""
    chars = sprite(rows, {ch: ch for ch in legend})
    if flip:
        chars = mirror(chars, max(len(row) for row in rows))
    at = {}
    for (i, j), ch in chars.items():
        p = (x + i, y + j)
        if p in f and (where is None or where(*p)):
            f[p] = at[p] = legend[ch]
            worth[p] = EYES if ch in eyes else HEAD if ch in head else BODY
    return at


# ---- finishing: one palette, then calm, then into the scene

EYES, HEAD, BODY, BEHIND = 12, 5, 2, 1      # how dear a pixel is to calm()


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def _unlike(a, b):
    return sum(abs(i - j) for i, j in zip(rgb(a), rgb(b)))


def calm(frames, worth=None, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three steps
    running, by `step` luma or more each, one frame takes the colour it has a frame before or after,
    or a neighbour's: the choice nearest its own colour that leaves no speck, and cheapest in
    `worth`, for each frame {pixel: EYES, HEAD or BODY} (BEHIND where not named), so that faces give
    way last. Returns how many it changed: many means it is breaking up a figure. Run it after the
    palette fit, which can make a small step of light big enough to show. (First made for skate_park.py.)"""
    n, held = len(frames), 0
    worth = worth or [{}] * n
    around = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        if len({f[p] for f in frames}) == 1:
            continue
        for _ in range(16):
            seq = [f[p] for f in frames]
            now, best = bad(seq), None
            for a in {(k + to) % n for k in now for to in range(4)}:
                beside = [frames[a][q] for q in ((p[0] + i, p[1] + j) for i, j in around) if q in frames[a]]
                lost = sum(_unlike(seq[a], q) < 60 for q in beside)
                for c in {seq[(a - 1) % n], seq[(a + 1) % n], *beside} - {seq[a]}:
                    left = len(bad(seq[:a] + [c] + seq[a + 1:]))
                    kin = sum(_unlike(c, q) < 60 for q in beside)
                    score = ((_unlike(seq[a], c) + 60) * worth[a].get(p, BEHIND) + 250 * left + 12 * lost
                             + 350 * (max(0, 3 - kin) + 7 * (kin < 2))), a, c
                    if left < len(now) and (best is None or score < best):
                        best = score
            if best is None:
                break
            frames[best[1]][p] = best[2]
            held += 1
    return held


def eyes_lost(before, after, worth):
    """Frames in which calm() or the palette changed an eye or a mouth, worth EYES, by a lot."""
    hurt = {k: sum(_unlike(before[k][p], after[k][p]) > 90 for p, w in worth[k].items() if w >= EYES and p in after[k])
            for k in range(len(after))}
    hurt = {k: v for k, v in hurt.items() if v}
    return [f'eyes or mouths are lost in frames {sorted(hurt)}'] if hurt else []


def settle(versions, worths, keep=(), colours=236):
    """Fit both versions ({art: frames}, changed in place) to one palette, then calm each, in that
    order. Returns what is wrong with the faces."""
    drawn = {art: [dict(f) for f in frames] for art, frames in versions.items()}
    fit_palette([f for frames in versions.values() for f in frames], colours, keep=set(keep))
    found = []
    for art, frames in versions.items():
        name = 'art' if art else 'face'
        print(name, 'pixels held back:', calm(frames, worths[art]))
        found += [f'{name}: {p}' for p in eyes_lost(drawn[art], frames, worths[art])]
    return found


def press(v, frames, name='alaska'):
    """Print full frames into a version: every pixel's first colour into the backdrop, the pixels
    that change into one moving layer. Refuses any change beside the clock on the face."""
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            if not v.art and near_calm(*p):
                raise ValueError(f'{name}: {p} changes beside the clock on the face')
            for k, c in enumerate(cs):
                moving[k][p] = c
    if any(moving):
        v.anim(name, moving, role='light', lit=False)


def same_twice(frame, n, art):
    """Paint every frame, then every frame again in the other order, and refuse a picture that
    differs or leaves a pixel bare. Returns (frames, worths)."""
    def paint(k):
        got = frame(k, art)
        return got if isinstance(got, tuple) else (got, {})
    first = [paint(k) for k in range(n)]
    again = {k: paint(k) for k in reversed(range(n))}
    for k, (f, _) in enumerate(first):
        if len(f) != N * N:
            raise ValueError(f'frame {k} paints {len(f)} pixels, not {N * N}')
        if f != again[k][0]:
            raise ValueError(f'frame {k} is not the same when painted again')
    order = [(x, y) for y in range(N) for x in range(N)]
    return [{p: f[p].upper() for p in order} for f, _ in first], [w for _, w in first]


# ---- checks: each takes rendered frames (n, 64, 64, 3) and returns what is wrong, [] when nothing

def lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    return 116 * np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116) - 16


def text_faults(frames, text, box=TEXT_BOX):
    """The clock's and the date's lowest contrast with any pixel they can cover, in any frame."""
    x0, y0, x1, y1 = box
    under = np.unique(np.stack(frames)[:, y0:y1 + 1, x0:x1 + 1].reshape(-1, 3), axis=0)
    out = []
    for kind, colour in zip(('clock', 'date'), text):
        low = min(contrast(rgb(colour), tuple(int(v) for v in c)) for c in under)
        print(f'  {kind} {colour}: {low:.1f}:1 at its lowest')
        if low < MIN_TEXT_CONTRAST:
            out.append(f'{kind}: {low:.1f}:1, under {MIN_TEXT_CONTRAST:g}:1')
    return out


def _peaks(seq, swing):
    """The frames at which a looping sequence peaks, ignoring waves under `swing`."""
    n, i0, peaks = len(seq), int(np.argmin(seq)), []
    if seq.max() - seq.min() < swing:
        return peaks
    rising, ext, at = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if (val > ext) if rising else (val < ext):
            ext, at = val, s
        elif abs(val - ext) > swing:
            if rising:
                peaks.append(at)
            rising, ext, at = not rising, val, s
    return peaks


def blink_faults(frames, speed_ms, swing=8.0):
    """Pixels that brighten and dim by `swing` L* faster than MAX_HZ."""
    n, dt, L = len(frames), speed_ms / 1000.0, lightness(frames)
    fastest, where, over = 0.0, None, 0
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if pk:
                hz = 1.0 / (min([b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]) * dt)
                over += hz > MAX_HZ + 1e-9
                if hz > fastest:
                    fastest, where = hz, (x, y)
    print(f'  fastest blink: {fastest:.2f} Hz at {where}')
    return [f'{over} px blink faster than {MAX_HZ:g} Hz, e.g. {where}'] if over else []


def flicker_faults(frames, speed_ms):
    """Pixels that go on, off and on again (FLICKER_DELTA luma each) in under FLICKER_SECONDS, as
    the library's flicker.py measures it."""
    n, dt = len(frames), speed_ms / 1000.0
    lu = np.stack([0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames])
    steps, found = np.roll(lu, -1, axis=0) - lu, {}
    for y, x in zip(*np.nonzero(np.abs(steps).max(axis=0) >= FLICKER_DELTA)):
        turns = []
        for k in range(n):
            d = steps[k, y, x]
            if abs(d) >= FLICKER_DELTA and (not turns or turns[-1][1] != np.sign(d)):
                turns.append((k, np.sign(d)))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < FLICKER_SECONDS:
            found[(int(x), int(y))] = best
    print(f"  flicker: {f'{len(found)} px' if found else 'none'}")
    return [f'{len(found)} px flicker in under {FLICKER_SECONDS:g} s, e.g. {min(found, key=found.get)}'] if found else []


def flash_faults(frames):
    """A step in which too much of the panel brightens, or darkens, by 20 L*. A large person moving
    lights some pixels and darkens others; a flash is all one way."""
    L, n = lightness(frames), len(frames)
    most = max(float((way * (L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n) for way in (1, -1))
    print(f'  jumps 20 L* one way in one step: {100 * most:.2f}% of the panel at most')
    return [f'{100 * most:.1f}% of the panel jumps in one step (a flash)'] if most > FLASH_SHARE else []


def seam_faults(frames):
    """A last step, back into frame 0, that changes more than any other step does."""
    n = len(frames)
    d = [int(np.abs(frames[(k + 1) % n].astype(int) - frames[k].astype(int)).sum()) for k in range(n)]
    print(f'  step changes: {min(d[:-1])} to {max(d[:-1])}, the seam {d[-1]}')
    return [f'the loop jumps: its seam changes {d[-1]}, the biggest other step {max(d[:-1])}'] \
        if d[-1] > SEAM_RATIO * max(d[:-1]) else []


def faults(frames, speed_ms, text=None):
    """Every check on a version's rendered frames; text: the (clock, date) colours on a face."""
    return ((text_faults(frames, text) if text else []) + blink_faults(frames, speed_ms)
            + flicker_faults(frames, speed_ms) + flash_faults(frames) + seam_faults(frames))


def build(slug, frame, meta, text='dark', n=48, speed_ms=200, keep=()):
    """Paint both versions with frame(k, art), settle them, then write and check them: the shared
    checks (verify, pixoo check, the night checks), then the series' own on the scenes as written.
    text: 'dark' or 'light', the TEXT pair that reads on the sky. keep: colours the palette fit may
    not touch. Returns (problems, code) for finish()."""
    pair, frames, worths = TEXT[text], {}, {}
    for art in (False, True):
        frames[art], worths[art] = same_twice(frame, n, art)
    found = settle(frames, worths, {c.upper() for c in keep})
    under = {'gradient': [frames[False][0][(0, 0)], frames[False][0][(0, N - 1)]]}
    _, problems, code = paint_kit.build(slug, lambda v: press(v, frames[v.art]), meta, pair, under,
                                        n=n, speed_ms=speed_ms, keep={c.upper() for c in keep})
    for name in ('face', 'art'):
        print(f'{name}:')
        found += [f'{name}: {p}' for p in faults(_frames(slug, name), speed_ms, pair if name == 'face' else None)]
    print('alaska checks:', found or 'clean')
    return problems + found, code


# ---- review pictures

def _frames(slug, version):
    with open(os.path.join(DESIGNS, slug, 'scene.json' if version == 'face' else 'art/scene.json')) as fh:
        return render_frames(dict(json.load(fh), device_text=[]))


def _preview(slug, version):
    """The frames as the panel shows them: the face with its clock and date, from its preview."""
    with Image.open(os.path.join(DESIGNS, slug, 'preview.gif' if version == 'face' else 'art/preview.gif')) as gif:
        out = []
        for i in range(gif.n_frames):
            gif.seek(i)
            out.append(np.array(gif.convert('RGB').resize((N, N), Image.NEAREST)))
        return out


def _sheet(ims, cols, scale, gap, out):
    side, rows = N * scale, -(-len(ims) // cols)
    sheet = Image.new('RGB', (cols * (side + gap) - gap, rows * (side + gap) - gap), (36, 36, 36))
    for i, im in enumerate(ims):
        im = Image.fromarray(im.astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i % cols * (side + gap), i // cols * (side + gap)))
    sheet.save(out)
    return out


def key_frames(slug, keys, version='face', scale=8, cols=4):
    """The listed frames at `scale`, as zoom-moments-<version>.png in the design's folder."""
    fr = _preview(slug, version)
    return _sheet([fr[k] for k in keys], cols, scale, 4, os.path.join(DESIGNS, slug, f'zoom-moments-{version}.png'))


def every_frame(slug, version='face', scale=3, cols=8):
    """Every frame in order, as frames-<version>.png."""
    return _sheet(_preview(slug, version), cols, scale, 3, os.path.join(DESIGNS, slug, f'frames-{version}.png'))


def panel_view(slug, keys):
    """The listed frames of the face, then of the art, at the panel's own size and at 2x: panel.png."""
    ims = [_preview(slug, v)[k] for v in ('face', 'art') for k in keys]
    w = len(ims) * (2 * N + 12) + 12
    sheet = Image.new('RGB', (w, 3 * N + 36), (12, 12, 12))
    for i, im in enumerate(ims):
        im = Image.fromarray(im.astype('uint8'))
        sheet.paste(im, (12 + i * (2 * N + 12), 12))
        sheet.paste(im.resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    out = os.path.join(DESIGNS, slug, 'panel.png')
    sheet.save(out)
    return out


def review(slug, keys):
    """All the review pictures: eight key moments at 8x, every frame, and the panel's own size."""
    for version in ('face', 'art'):
        key_frames(slug, keys, version)
        every_frame(slug, version)
    panel_view(slug, [keys[0], keys[len(keys) // 2]])


# ---- every check refuses a bad picture

def self_test():
    """Feed each check a good picture, which it must pass, and a bad one, which it must refuse."""
    n, ms = 48, 200
    still = np.zeros((n, N, N, 3), int) + np.array(rgb('#182858'))
    sheet = {(x, y): '#182858' for y in range(N) for x in range(N)}
    ticks = []

    def changed(box, values):
        a = still.copy()
        x0, y0, x1, y1 = box
        for k in range(n):
            a[k, y0:y1 + 1, x0:x1 + 1] += values(k)
        return list(a)

    def refused(call):
        try:
            call()
        except ValueError as e:
            return [str(e)]
        return []

    def drifts(k, art):     # a picture that depends on how often it was painted
        ticks.append(k)
        return dict(sheet) | {(5, 5): hexc((len(ticks) % 255, 0, 0))}

    def pressed(p):
        frames = [dict(sheet) | {p: '#FFFFFF' if 10 <= k < 30 else '#182858'} for k in range(n)]
        return refused(lambda: press(paint_kit.Version(False, n), frames))

    def restless(calmed):   # one pixel on, off, on and off again in four frames running
        f = [dict(sheet) | {(30, 40): '#50609C' if k in (20, 22) else '#182858'} for k in range(n)]
        if calmed:
            calm(f)
        a = still.copy()
        a[:, 40, 30] = [rgb(g[(30, 40)]) for g in f]
        return flicker_faults(list(a), ms)

    def winks(dear):        # an eye that comes for one frame among restless ones: calm() must spare it
        f = [dict(sheet) | {(30, 40): '#F0F0F0' if k in (20, 22) else '#182858'} for k in range(n)]
        w = [{(30, 40): EYES} if k == 22 else {} for k in range(n)]
        before = [dict(g) for g in f]
        calm(f, w if dear else None)
        return eyes_lost(before, f, w if dear else [{(30, 40): EYES}] * n)

    def pictures(paint):    # rendered frames of paint(k), pixels over an even ground
        a = still.copy()
        for k in range(n):
            for (x, y), c in paint(k).items():
                a[k, y, x] = rgb(c)
        return flicker_faults(list(a), ms)

    def splash(rested):     # drops over dark water, as the kit spaces them, then shown every other frame
        drops = spray([(at, 30, 50, 8, 9, 10) for at in (10, 12, 14)], apart=5 if rested else -9)
        return pictures(lambda k: {p: mix('#182858', '#FFFFFF', a) for p, a in drops[k].items() if rested or k % 2})

    river = {x: (34, 46) for x in range(10, 50)}
    spot = (5, 40, 5, 40)
    cases = [
        ('text, light pair', text_faults(list(still), TEXT['light']),
         text_faults(changed((20, 10, 20, 10), lambda k: 110), TEXT['light'])),
        ('text, dark pair', text_faults(changed((0, 0, 63, 63), lambda k: 160), TEXT['dark']),
         text_faults(list(still), TEXT['dark'])),
        ('blink', blink_faults(changed(spot, lambda k: 60 * (k % 24 < 12)), ms),
         blink_faults(changed(spot, lambda k: 60 * (k % 2)), ms)),
        ('flicker', flicker_faults(changed(spot, lambda k: 60 * (k % 24 < 12)), ms),
         flicker_faults(changed(spot, lambda k: 60 * (k in (20, 22))), ms)),
        ('flash', flash_faults(changed((0, 40, 63, 63), lambda k: 5 * min(k, n - k))),
         flash_faults(changed((0, 40, 63, 63), lambda k: 100 * (k >= 20)))),
        ('seam', seam_faults(changed((0, 40, 9, 49), lambda k: 2 * min(k, n - k))),
         seam_faults(changed((0, 40, 9, 49), lambda k: 2 * k))),
        ('press beside the clock', pressed((5, 10)), pressed((30, 20))),
        ('painted twice', refused(lambda: same_twice(lambda k, art: dict(sheet), n, False)),
         refused(lambda: same_twice(drifts, n, False))),
        ('bare pixel', [], refused(lambda: same_twice(lambda k, art: {(0, 0): '#000000'}, n, False))),
        ('calm', restless(True), restless(False)),
        ('eyes', winks(True), winks(False)),
        ('falling water', pictures(lambda k: falling(k, river)), pictures(lambda k: falling(k, river, drift=5, cycles=24))),
        ('spray', splash(True), splash(False)),
    ]
    print()
    wrong = []
    for name, good, bad in cases:
        ok = not good and bool(bad)
        print(f"{'ok  ' if ok else 'FAIL'} {name}: good picture {good or 'passes'}; bad picture {bad or 'PASSES'}")
        wrong += [] if ok else [name]
    for name, stops in SKIES.items():
        low = [min(contrast(rgb(t), rgb(stops_colour(stops, y))) for y in range(4, 26)) for t in TEXT[SKY_TEXT[name]]]
        print(f"{'ok  ' if min(low) >= MIN_TEXT_CONTRAST else 'FAIL'} sky '{name}': {SKY_TEXT[name]} pair, "
              f'clock {low[0]:.1f}:1, date {low[1]:.1f}:1')
        wrong += [] if min(low) >= MIN_TEXT_CONTRAST else [name]
    for d in range(2, 25):  # a round thing has no one-pixel arms
        rows = [sum(1 for q in disc(30, 30, d) if q[1] == y) for y in sorted({q[1] for q in disc(30, 30, d)})]
        if rows != rows[::-1] or min(rows) < max(2, d // 4) or max(rows) != d:
            wrong.append(f'disc {d}')
    print('self test:', wrong or 'clean')
    return wrong


if __name__ == '__main__':
    sys.exit(1 if self_test() else 0)
