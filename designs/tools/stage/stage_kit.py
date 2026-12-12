"""Music II: Stage and Street: what the series' designs share, so they read as one set.

A weekday series from 2027-04-26: one music genre a day, each played outdoors or on a small
stage with people round it, from golden hour to early night. Every picture is lit by what is
there (string lights, a low sun, a bonfire, a neon sign, a station's lamps), warm and lively,
and differs clearly from its neighbours in place, colour and time of day.

The series' rules
- Loop: 40 to 48 frames at about 200 ms (8 to 10 s). One story happens once a loop, with quiet
  before and after it, and the last frame runs into the first without a jump.
- Layout of the face (the panel draws the time and date): the clock at y 6 and the date at
  y 18, centred. x 12-52, y 4-24 stays dark or even-toned and unchanging (a sky, a wall), and
  runs off the panel's edges with no box. The action sits below row 26, with fewer things than
  the art version. Nothing changes within a pixel of the clock's space (paint_kit.near_calm:
  x 10-54, rows 0-27); press() refuses it. The art version uses the whole panel.
- People are the heart of it: a few large ones rather than many small ones, drawn plain and
  dignified, of mixed ages and skin tones, in clear poses. Never a caricature. Real instruments,
  right in shape, strings and how they are held; no maker's badge, no real name or logo, no
  readable word beyond a generic one (OPEN).
- One bold subject that reads at 1x, then one supporting idea, then quiet surroundings.
- Motion: people move in held poses and whole-pixel steps, three or four strong poses rather
  than many weak ones, at an easy pace. Hold a playing pose for 3 frames or more.
- Comfort: no pixel blinks or changes brightness faster than twice a second (MAX_HZ), none goes
  on, off and on again in under half a second (FLICKER_SECONDS), and the panel never flashes
  (FLASH_SHARE). build() measures all three on the written scenes.
- The clock and date are TEXT on every design, at 4.5:1 or better on what is behind them.

How a picture is made
A frame is a dict of cells, {(x, y): M(ramp, step, recv)} or C('#rrggbb') (paint_kit's material
and fixed colour), painted back to front with put(), rect(), sprite() and lay(). render() lights
it: each light is (f(x, y, k) -> ramp steps, tint), where paint_kit's glow() is such an f, and a
cell takes it by its recv. settle() then fits the frames of both versions to one palette and
calms them, in that order, and press() prints them into a version:

    FITTED = settle({art: [frame(k, art) for k in range(FRAMES)] for art in (False, True)}, KEEP)
    def paint(v): press(v, FITTED[v.art])
    _, problems, code = build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP,
                              skies={'the sky': MY_STOPS})
    finish(problems, code)

What is here
- TEXT; SKY_GOLDEN, SKY_DUSK, SKY_NIGHT, WALL_INDOOR (top 26 rows suit the clock; a design may
  bring stops of its own and pass them to build() as skies=);
- ramps, prefixed st_ (11 steps; a thing in the evening's own dim light sits at 2-4, lit by a
  lamp at 5-8): wood, brass, chrome, drum, black (amplifiers, cases), denim, brick, concrete,
  sand, tile, foliage; cloth_red, _gold, _teal, _blue, _violet, _white, _green; skin_a (fair)
  to skin_e (deep); hair_black, _brown, _copper, _blond, _grey;
- painting: put, rect, line, sprite, mirror, moved, lay, outlined, shade, make_ramp, sky, ease;
- light: glow (from paint_kit: the pool round a lamp), breath and swell (slow, once a loop),
  string() and bulbs() (fairy lights on a sagging wire, and the light they throw),
  rim() (a low sun's edge on a figure), neon() (a tube and its halo), render();
- motion: pose_at() (held poses from a timeline), puff() (a little dust at a landing);
- finishing: calm, settle, press, build, finish; review pictures: key_frames, every_frame,
  panel_view.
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
from night_kit import rgb, hexc, mix, contrast, fit_palette  # noqa: E402
from landkit import noise, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, M, C, stops_colour, glow, near_calm, register_ramps, finish  # noqa: E402,F401

MAX_HZ = 2.0               # no pixel brightens and dims faster than this
FLICKER_DELTA = 12         # flicker.py's rule: a change of this much luma, back, and again,
FLICKER_SECONDS = 0.5      # in under this long, is a flicker
FLASH_SHARE = 0.10         # no more of the panel may jump 20 L* the same way in one step
MIN_TEXT_CONTRAST = 4.5

# Clock in warm white, date in marquee gold: the same on every design in the series.
TEXT = ('#FFF4DE', '#FFD27E')
INK = '#160E1C'            # the dark edge round a figure

# ---- skies and a wall, top to bottom as (row, colour) stops: dark to row 26, then the light

# The last sun: deep blue over plum, then copper and gold at the horizon.
SKY_GOLDEN = [(0, '#22305E'), (13, '#443A6A'), (26, '#7E4260'), (36, '#CC6C50'), (46, '#F2A050'), (60, '#FFD684')]
# Dusk: deep blue to violet to a rose glow low down.
SKY_DUSK = [(0, '#141C4A'), (12, '#282C66'), (24, '#54407A'), (34, '#965480'), (46, '#D87C80'), (60, '#F2A688')]
# Early night: indigo, with a little violet left at the foot.
SKY_NIGHT = [(0, '#0A0F2C'), (14, '#131A42'), (28, '#242659'), (44, '#3C3268'), (63, '#5A4070')]
# An indoor wall in shade, above a lit stage or platform.
WALL_INDOOR = [(0, '#17141F'), (14, '#211C2A'), (26, '#2E2633'), (44, '#4A3A40'), (63, '#5C4844')]
SKIES = {'SKY_GOLDEN': SKY_GOLDEN, 'SKY_DUSK': SKY_DUSK, 'SKY_NIGHT': SKY_NIGHT, 'WALL_INDOOR': WALL_INDOOR}


# ---- ramps: shadow .. full light, 11 steps

def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from shadow to full light."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


register_ramps({name: make_ramp(keys) for name, keys in {
    'st_wood':     ['#1C0F14', '#4A2820', '#8A5030', '#C88848', '#F8D088'],
    'st_brass':    ['#2A160E', '#6E4418', '#B88026', '#F0C044', '#FFF2B4'],
    'st_chrome':   ['#16182A', '#3E4662', '#7C88A4', '#C2CCDA', '#FFFFFF'],
    'st_drum':     ['#26060F', '#6A1224', '#B82834', '#EC5A48', '#FFB088'],
    'st_black':    ['#0A0810', '#1A1622', '#302A38', '#544A56', '#8E8080'],
    'st_denim':    ['#10142E', '#22305E', '#3C5690', '#6C8EC0', '#B4D0EA'],
    'st_brick':    ['#1C0E16', '#4C2226', '#8A4034', '#C06C4C', '#EEAA7C'],
    'st_concrete': ['#16162A', '#34344A', '#645F6C', '#A4968C', '#E8D4B4'],
    'st_sand':     ['#2A1C30', '#6A4448', '#B07C58', '#E2B478', '#FFE8B0'],
    'st_tile':     ['#141E2A', '#34505A', '#6C9090', '#B2CCC0', '#F2FAE8'],
    'st_foliage':  ['#08141C', '#14302C', '#2C5A38', '#649046', '#BCCC6C'],
    'st_cloth_red':    ['#2A0814', '#70142A', '#BE2E38', '#F06448', '#FFB48A'],
    'st_cloth_gold':   ['#2E160C', '#7A4412', '#C88418', '#F8C23C', '#FFEFA0'],
    'st_cloth_teal':   ['#06202C', '#0C4C58', '#148A8C', '#42CCB8', '#B4F6DC'],
    'st_cloth_blue':   ['#0C1234', '#1E2E70', '#3458B4', '#5E94E4', '#B4DCFC'],
    'st_cloth_violet': ['#180C30', '#402260', '#74409A', '#AC74C8', '#E6B8EC'],
    'st_cloth_white':  ['#2A2438', '#685E74', '#AEA0A4', '#ECDCC6', '#FFFCEC'],
    'st_cloth_green':  ['#0A1E18', '#1C4A32', '#3A804A', '#74B45C', '#CCE896'],
    'st_skin_a':   ['#3C1820', '#84463E', '#CC8464', '#F8C09A', '#FFE8CC'],
    'st_skin_b':   ['#34141A', '#743A30', '#B87048', '#E8A872', '#FFD8A8'],
    'st_skin_c':   ['#2A1016', '#602C24', '#9C5834', '#D08A54', '#F8C088'],
    'st_skin_d':   ['#200C12', '#4C201C', '#7E422A', '#B06C40', '#E4A068'],
    'st_skin_e':   ['#180A10', '#381816', '#5E2E22', '#8C5034', '#C48458'],
    'st_hair_black':  ['#0A0812', '#16101C', '#2A2030', '#4E3C48', '#8A6C68'],
    'st_hair_brown':  ['#14090E', '#301812', '#5A301C', '#945A2E', '#D69A58'],
    'st_hair_copper': ['#280A10', '#6A2014', '#B0481C', '#E88034', '#FFC474'],
    'st_hair_blond':  ['#2C1810', '#785020', '#C09038', '#ECC866', '#FFF0B4'],
    'st_hair_grey':   ['#1C1A28', '#4C4858', '#888490', '#C2BCBC', '#F6F0E4'],
}.items()})


def shade(ramp, step):
    """The colour of `ramp` at a fractional step, mixed between its two nearest colours."""
    r = paint_kit.RAMPS[ramp]
    s = max(0.0, min(len(r) - 1.0, step))
    i = min(len(r) - 2, int(s))
    return mix(r[i], r[i + 1], s - i)


# ---- painting: a frame is {(x, y): M(...) or C(...)}

def put(f, x, y, p):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = p


def rect(f, x0, y0, x1, y1, p):
    """Fill x0..x1, y0..y1 (inclusive) with a cell, or with p(x, y)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(f, x, y, p(x, y) if callable(p) else p)


def line(x0, y0, x1, y1):
    """The pixels of a straight line, ends included."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(math.floor(x0 + (x1 - x0) * i / n + 0.5), math.floor(y0 + (y1 - y0) * i / n + 0.5)) for i in range(n + 1)]


def sprite(rows, legend, x0=0, y0=0):
    """A character grid as cells, its top left at (x0, y0); characters not in legend are clear."""
    return {(x0 + i, y0 + j): legend[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch in legend}


def mirror(px, width):
    """Cells turned to face the other way, within `width` columns."""
    return {(width - 1 - x, y): p for (x, y), p in px.items()}


def moved(px, dx, dy):
    return {(x + dx, y + dy): p for (x, y), p in px.items()}


def lay(f, *layers):
    """Paint dicts of cells into a frame, the last on top."""
    for px in layers:
        for (x, y), p in px.items():
            put(f, x, y, p)


def outlined(px, edge=C(INK), corners=False):
    """Cells with a one-pixel edge round them, so a figure stands out from what is behind it."""
    near = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (corners or not (i and j))]
    out = {(x + i, y + j): edge for (x, y) in px for i, j in near}
    out.update(px)
    return out


def sky(f, stops, y0=0, y1=N - 1, x0=0, x1=N - 1):
    """Paint a sky from (row, colour) stops."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(f, x, y, C(stops_colour(stops, y)))


# ---- light

def ease(u):
    """0 at u <= 0, 1 at u >= 1, easing in and out between."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def breath(k, n, phase=0.0, low=0.0, high=1.0):
    """One slow rise and fall a loop, between low and high."""
    return low + (high - low) * (0.5 - 0.5 * math.cos(2 * math.pi * (k / n + phase)))


def swell(k, up, full, down, rest):
    """A light that answers the story once: 0 until frame `up`, 1 from `full` to `down`, 0 from `rest`."""
    return ease((k - up) / max(1, full - up)) - ease((k - down) / max(1, rest - down))


def string(points, sag=3.0, gap=5):
    """A string of lights hung from point to point, sagging between: (wire, bulbs), lists of
    (x, y). The bulbs hang `gap` columns apart, just under the wire."""
    wire = []
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        for x in range(xa, xb + 1):
            u = (x - xa) / max(1, xb - xa)
            y = round(ya + (yb - ya) * u + sag * 4 * u * (1 - u))
            if not wire or wire[-1] != (x, y):
                wire.append((x, y))
    first = wire[0][0]
    return wire, [(x, y + 1) for x, y in wire if (x - first) % gap == gap // 2]


# A bulb's colour by how bright it is, 0..1.
BULB = [(0, '#C87830'), (5, '#FFC864'), (10, '#FFF6CC')]


def bulbs(spots, level, radius=7.0, strength=2.4):
    """String lights as (cells(k), light): cells(k) draws each bulb in its small glow at level(i, k) (0..1, bulb i),
    and light is the f(x, y, k) they throw, for render(). Keep the level slow: breath(), swell()."""
    def cells(k):
        out = {}
        for i, (x, y) in enumerate(spots):
            out[(x, y)] = C(stops_colour(BULB, 10 * level(i, k)))
            for q in ((x - 1, y), (x + 1, y), (x, y + 1)):
                out[q] = C(mix('#5A3020', '#E89A48', level(i, k)))
        return out

    def light(x, y, k):
        return min(strength * 1.3, sum(strength * (0.4 + 0.6 * level(i, k)) * (1 - math.hypot(x - a, y - b) / radius) ** 1.5
                                       for i, (a, b) in enumerate(spots) if math.hypot(x - a, y - b) < radius))
    return cells, light


def rim(px, side=(-1, 0), steps=3.0):
    """A low light's edge on a figure: every material cell with nothing beside it on `side`
    (a direction towards the light) goes up by `steps` of its ramp."""
    return {(x, y): M(p[1], p[2] + steps, p[3]) if p[0] == 'm' and (x + side[0], y + side[1]) not in px else p
            for (x, y), p in px.items()}


def neon(tube, colour, radius=6.0, strength=2.0):
    """A neon tube, steady: (cells, (light, tint)) from its pixels. The tube is its colour with a
    pale core, and the light is for render(): what is near takes its glow and its colour."""
    tube = set(tube)
    cells = {(x, y): C(mix(colour, '#FFFFFF', 0.6 if (x - 1, y) in tube and (x + 1, y) in tube
                           or (x, y - 1) in tube and (x, y + 1) in tube else 0.3)) for x, y in tube}

    def light(x, y, k):
        d = min(math.hypot(x - a, y - b) for a, b in tube)
        return strength * (1 - d / radius) ** 1.5 if d < radius else 0.0
    return cells, (light, colour)


def render(cells, lights, k, warmth=0.09):
    """A frame of cells in its lights: {(x, y): '#rrggbb'}. lights: [(f(x, y, k), tint)]; f gives
    ramp steps, and the tint colours what it falls on by `warmth` a step."""
    out = {}
    for (x, y), p in cells.items():
        if p[0] == 'c':
            out[(x, y)] = p[1]
            continue
        _, ramp, step, recv = p
        falls = [(f(x, y, k) * recv, tint) for f, tint in lights] if recv else []
        c = shade(ramp, round(4 * (step + sum(a for a, _ in falls))) / 4)
        for a, tint in falls:
            if tint and a > 0:
                c = mix(c, tint, min(0.3, warmth * round(4 * a) / 4))
        out[(x, y)] = c
    return out


# ---- motion

def pose_at(timeline, k):
    """(pose, frames into it, frames it holds) at frame k of [(first frame, pose), ...], whose
    first entry is frame 0 and last entry is (frames in the loop, None)."""
    for (a, pose), (b, _) in zip(timeline, timeline[1:]):
        if a <= k < b:
            return pose, k - a, b - a
    raise ValueError(f'frame {k} is outside the timeline')


def puff(i, x0, x1, y, ramp='st_concrete', step=7.0, life=5):
    """Dust kicked out at a landing, i frames after it: two low clouds rolling out from x0 and x1
    along row y and thinning. Empty before 0 and after `life`."""
    if not 0 <= i < life:
        return {}
    shapes = [[(0, 0), (1, 0), (0, -1), (1, -1)], [(0, 0), (1, 0), (2, 0), (3, 0), (1, -1), (2, -1), (3, -1), (2, -2)],
              [(1, 0), (2, 0), (3, 0), (4, 0), (2, -1), (3, -1), (4, -1), (3, -2)], [(3, 0), (4, 0), (4, -1), (5, -1)],
              [(5, -1)]]
    cell = M(ramp, step - 0.9 * i, 0.3)
    out = {}
    for dx, dy in shapes[min(4, 5 * i // life)]:
        out[(x0 - dx, y + dy)] = out[(x1 + dx, y + dy)] = cell
    return out


# ---- finishing: one palette, then calm, then into the version

def _luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=10):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a frame
    before or after, or a neighbour's: the choice that looks most like the pixels round it, so
    that no stray dot is left. Returns how many it changed. Run it after the palette fit, which
    can turn a small step of light into one big enough to show. (From cave_explorer.py.)"""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [_luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def settle(versions, keep=(), colours=236):
    """{art: frames} of rendered frames, both versions fitted to one palette and then calmed."""
    fit_palette([f for frames in versions.values() for f in frames], colours, keep=set(keep))
    for art, frames in versions.items():
        print('art' if art else 'face', 'pixels held back:', calm(frames))
    return versions


def press(v, frames, name='stage'):
    """Print full frames into a version: every pixel's first colour into the backdrop, the pixels
    that change into one moving layer. Refuses a change beside the clock on the face."""
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            if not v.art and near_calm(*p):
                raise ValueError(f'{name}: {p} changes beside the clock on the face')
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim(name, moving, role='light', lit=False)


# ---- checks

def text_contrast(skies=None, text=TEXT, rows=(4, 25)):
    """The clock's and the date's lowest contrast with the rows behind them of each set of stops."""
    out = {}
    for name, stops in (skies or SKIES).items():
        cs = [rgb(stops_colour(stops, y)) for y in range(rows[0], rows[1] + 1)]
        out[name] = tuple(min(contrast(rgb(t), c) for c in cs) for t in text)
        print(f'text on {name}: clock {out[name][0]:.1f}:1, date {out[name][1]:.1f}:1')
    return out


def panel_contrast(sc, frames, box=(18, 5, 44, 23)):
    """The clock's and date's lowest contrast with any pixel a time or date can cover, in any frame."""
    x0, y0, x1, y1 = box
    under = np.unique(np.stack(frames)[:, y0:y1 + 1, x0:x1 + 1].reshape(-1, 3), axis=0)
    return {item['kind']: min(contrast(rgb(item['color']), tuple(int(v) for v in c)) for c in under)
            for item in sc.get('device_text', [])}


def _lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    return 116 * np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116) - 16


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


def blink_report(scene, frames, swing=8.0):
    """{'hz': the fastest any pixel blinks, 'where', 'over': pixels over MAX_HZ, 'flash': the
    biggest share of the panel that brightens, or darkens, by 20 L* in one step (a large person
    moving lights some pixels and darkens others; a flash is all one way), 'diffs': each step's summed change}."""
    n, dt, L = len(frames), scene['speed_ms'] / 1000.0, _lightness(frames)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if pk:
                rates[y, x] = 1.0 / (min([b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]) * dt)
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    return {'hz': float(rates[y, x]), 'where': (int(x), int(y)), 'over': int((rates > MAX_HZ + 1e-9).sum()),
            'flash': max(float((way * (L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n) for way in (1, -1)),
            'diffs': [int(np.abs(frames[(k + 1) % n].astype(int) - frames[k].astype(int)).sum()) for k in range(n)]}


def flicker_report(scene, frames):
    """Every pixel that goes on, off and on again (FLICKER_DELTA luma each) in under
    FLICKER_SECONDS, as the library's flicker.py measures it: {(x, y): seconds}."""
    n, dt = len(frames), scene['speed_ms'] / 1000.0
    lu = np.stack([0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames])
    steps = np.roll(lu, -1, axis=0) - lu
    out = {}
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
            out[(int(x), int(y))] = best
    return out


def build(slug, paint, meta, n=48, speed_ms=200, text=TEXT, background=None, keep=(), skies=None):
    """Paint both versions with paint(version), write and check them (verify, pixoo check, the
    night checks), then the series' own checks: the text's contrast on its sky and on the panel as
    drawn, blinks, flash and flicker. skies: {name: stops}, the stops behind the clock when they
    are the design's own (default: the kit's four). Returns (path, problems, code)."""
    bg = background or {"gradient": [SKY_DUSK[0][1], SKY_DUSK[2][1]]}
    path, problems, code = paint_kit.build(slug, paint, meta, text, bg, n=n, speed_ms=speed_ms, keep=keep)
    found = [f'text on {name}: {min(c):.1f}:1, under {MIN_TEXT_CONTRAST:g}:1'
             for name, c in text_contrast(skies, text).items() if min(c) < MIN_TEXT_CONTRAST]
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(DESIGNS, slug, rel)) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        for kind, low in panel_contrast(sc, fr).items():
            print(f'{name} {kind} on the panel: {low:.1f}:1 at its lowest')
            if low < MIN_TEXT_CONTRAST:
                found.append(f'{name}: {kind} on the panel: {low:.1f}:1')
        r, fl = blink_report(sc, fr), flicker_report(sc, fr)
        print(f"{name} blinks: fastest {r['hz']:.2f} Hz at {r['where']}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"{100 * r['flash']:.1f}% jumps 20 L* one way at most; flicker: {f'{len(fl)} px' if fl else 'none'}")
        print(f"{name} step diffs: {r['diffs']} (the last is the seam)")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz, e.g. {r['where']}")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.1f}% of the panel jumps in one step (a flash)")
        if fl:
            found.append(f'{name}: {len(fl)} px flicker in under {FLICKER_SECONDS:g} s, e.g. {min(fl, key=fl.get)}')
    print('stage checks:', found or 'clean')
    return path, problems + found, code


# ---- review pictures

def _frames(slug, version):
    with open(os.path.join(DESIGNS, slug, 'scene.json' if version == 'face' else 'art/scene.json')) as fh:
        return render_frames(json.load(fh))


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
    fr = _frames(slug, version)
    return _sheet([fr[k] for k in keys], cols, scale, 4, os.path.join(DESIGNS, slug, f'zoom-moments-{version}.png'))


def every_frame(slug, version='face', scale=3, cols=8):
    """Every frame in order, as frames-<version>.png."""
    return _sheet(_frames(slug, version), cols, scale, 3, os.path.join(DESIGNS, slug, f'frames-{version}.png'))


def panel_view(slug, keys):
    """The listed frames of the face, then of the art, at the panel's own size and at 2x: panel.png."""
    ims = [_frames(slug, v)[k] for v in ('face', 'art') for k in keys]
    w = len(ims) * (2 * N + 12) + 12
    sheet = Image.new('RGB', (w, 3 * N + 36), (12, 12, 12))
    for i, im in enumerate(ims):
        im = Image.fromarray(im.astype('uint8'))
        sheet.paste(im, (12 + i * (2 * N + 12), 12))
        sheet.paste(im.resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    out = os.path.join(DESIGNS, slug, 'panel.png')
    sheet.save(out)
    return out
