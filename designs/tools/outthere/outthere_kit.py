"""Film III: Out There: what the series' designs share.

A weekday series from 2027-05-24: science-fiction film scenes of our own at 64x64. The genre, never
a franchise: no ship, robot, monster, city, logo or prop that belongs to a film, series or game, and
no readable words.

The series' rules
- A film still: one bold subject, strong light from one side, deep space or weather behind it, a
  clear foreground, middle and background. Few things, large.
- Loop: 40 to 48 frames at about 200 ms. One story a loop, quiet before and after it.
- Face: the clock at y 6 and the date at y 18. x 12-52, y 4-24 stays calm and runs off the panel's
  edges with no box. Nothing changes at x 10-54 above row 28 (paint_kit.near_calm); press() refuses it.
- Clock and date: TEXT['dark'] on a dark ground, TEXT['light'] on a light one, chosen with
  build(ground=); 4.5:1 or better on every pixel behind them.
- Beams, engines, neon and rain move in close tones with soft edges, and swell over 5 frames or more.

How a picture is made
A frame is a dict with a colour for every pixel, {(x, y): '#RRGGBB'}. Write frame(k, art), which
paints frame k of the face or the art version back to front, and hand it to build():

    import outthere_kit as ok

    def frame(k, art):
        f = ok.ground([(0, '#060A20'), (63, '#101C48')])
        ok.stars(f, 24, seed=3, avoid=lambda x, y: not art and ok.near_calm(x, y))
        spots = ok.ball(32, 60, 24, sun=(0.7, -0.6, 0.4), turn=ok.turn_of(k, 48, 6))
        ok.paint_ball(f, spots, lambda lon, lat: ok.mix('#2868B0', '#F0F6F8', ok.wrapped(lon, lat, 6)))
        return f

    if __name__ == '__main__':
        ok.finish(*ok.build(SLUG, frame, META, ground='dark', n=48, speed_ms=200))

build() paints both versions, fits them to one palette, runs calm(), presses them into scenes,
writes them, and runs every check. It refuses a picture that is not the same when painted twice, so
use noise(), never random or the clock, and never let the order of a set choose anything.

What is here
- colour: TEXT; the ot_* ramps (11 steps, dark to light), ot(ramp, step) with fractional steps;
  make_ramp() and register_ramps() for a design's own (name them ot_<design>_<what>);
  stops_colour(), mix(); noise(x, y, k), 0 to 1 and the same every time;
- time: ease(u); swell(k, up, full, down, rest), a light that answers the story once;
  held(k, steps), the pose or value in force at frame k;
- painting: ground, lay, rect, sprite, line, polygon, curve; disc, ring, which stay round when small;
- soft painting, for what moves by less than a pixel a frame:
    cover(lo, hi, i)       how much of pixel i lies between two places;
    glaze(f, q, colour, s) mixes a share of a colour into one pixel, in 24 even steps;
    shine(f, q, colour, s) lets light fall on one pixel: for lamps, the sun, glows and beams;
    soft_disc(f, ...)      a disc at any place and size, with an edge as soft as you like;
    dash(i, k, n, ...)     long streaks that travel along a line slowly (rain, a light on a rail);
- turned(cx, cy, angle, shape, reach) draws shape(u, v) at any angle, with crisp pixels;
- space:
    ball(cx, cy, r, sun, roll, pitch, turn) is a ball's pixels, each with its longitude, latitude,
    daylight (0 to 1) and edge cover; paint_ball() paints it, with a day side and a night
    side, and air() adds a thin glowing edge outside it;
    wrapped(lon, lat, folds, ...) is cloudy noise that repeats `folds` times round the ball, and
    turn_of(k, n, folds) turns the ball by one repeat a loop, so that the loop joins;
    stars(f, count, seed, avoid) is a still field of round stars in four sizes;
- light and smoke: beam(), soft at its sides and its far end; puffs(), slow round puffs, each of
  which makes its whole journey once a loop;
- finishing: calm, settle, press, build, finish;
- checks: text_faults, blink_faults, flicker_faults, jump_faults, seam_faults (all of them:
  faults()), same_twice;
- review pictures in the design's folder: key_frames, every_frame, panel_view.

Run this file on its own to see every check refuse a bad picture: python outthere_kit.py
"""
import hashlib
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

MAX_HZ = 2.0               # no pixel brightens and dims faster than this
FLICKER_DELTA = 12         # flicker.py's rule: a change of this much luma, back, and again,
FLICKER_SECONDS = 0.5      # in under this long, is a flicker
JUMP_SHARE = 0.06          # no more of the panel may jump 20 L* the same way in one step
SEAM_RATIO = 1.25          # the last frame runs into the first in a step no bigger than the others
MIN_TEXT_CONTRAST = 4.5
TEXT_BOX = (14, 5, 49, 24)  # where a time or a date can be

# (clock, date): starlight and lamp gold on a dark ground, midnight and oxblood on a light one.
TEXT = {'dark': ('#F2F7FF', '#FFD88A'), 'light': ('#141C3C', '#6A1E2C')}


# ---- colour

def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from dark to light."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


register_ramps({name: make_ramp(keys) for name, keys in {
    'ot_space':  ['#03050F', '#0A1030', '#16224E', '#2C3E78', '#5870A8'],
    'ot_ocean':  ['#071236', '#12387C', '#2470B8', '#5CAEDC', '#D4F0F4'],
    'ot_steel':  ['#10141E', '#343E50', '#6A7888', '#A8B4BC', '#F0F4F0'],
    'ot_cream':  ['#2A222C', '#665A5C', '#A89884', '#DACAA8', '#FFF6DC'],
    'ot_slate':  ['#141A2C', '#30405A', '#566C88', '#8CA2B4', '#D0DEE0'],
    'ot_amber':  ['#2C120E', '#7C3614', '#CC7A1E', '#F8BC50', '#FFF2C0'],
    'ot_red':    ['#2A0812', '#701420', '#C42C2C', '#EC6450', '#FFCCB0'],
    'ot_leaf':   ['#0A1A1C', '#1C4034', '#3C7848', '#80B45C', '#DCEEA4'],
    'ot_brass':  ['#1E120E', '#5A3A1C', '#A47430', '#DCB45C', '#FFF0B8'],
    'ot_neon':   ['#1C0830', '#5C1468', '#C02C94', '#F070B8', '#FFD4EC'],
    'ot_walnut': ['#140A0C', '#3A2018', '#6E4228', '#A8714A', '#E4BC90'],
}.items()})


def ot(ramp, step):
    """The colour of `ramp` at a step from 0 (dark) to 10 (light), mixed between its two nearest."""
    r = paint_kit.RAMPS[ramp]
    s = max(0.0, min(len(r) - 1.0, step))
    i = min(len(r) - 2, int(s))
    return mix(r[i], r[i + 1], s - i)


def ease(u):
    """0 at u <= 0, 1 at u >= 1, easing in and out between."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def swell(k, up, full, down, rest):
    """A light that answers the story once: 0 until frame `up`, 1 from `full` to `down`, 0 from `rest`."""
    return ease((k - up) / max(1, full - up)) - ease((k - down) / max(1, rest - down))


def held(k, steps):
    """The value in force at frame k of [(from frame, value), ...], the first from frame 0."""
    return [v for at, v in steps if at <= k][-1]


# ---- painting: a frame is {(x, y): '#RRGGBB'}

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


def disc(cx, cy, d):
    """The pixels of a disc d px across that stays round: for an odd d, (cx, cy) is its middle
    pixel; for an even d, the upper left of its middle four. 3 px across is a full square, as
    without its corners it is a cross. A bright disc 4 px across on a dark ground is
    near one too: half fill its corners, as stars() does."""
    if d < 1:
        return []
    half = (d - 1) // 2
    mid, r2 = (d - 1) / 2.0, d * d / 4.0
    px = [(i, j) for j in range(d) for i in range(d) if d <= 3 or (i - mid) ** 2 + (j - mid) ** 2 <= r2]
    return [(cx - half + i, cy - half + j) for i, j in px]


def ring(cx, cy, d, thick=1):
    """The edge of a disc, `thick` px wide."""
    inner = set(disc(cx, cy, d - 2 * thick))
    return [q for q in disc(cx, cy, d) if q not in inner]


# ---- soft painting, for slow drift

def cover(lo, hi, i):
    """How much of pixel i (0 to 1) lies between two places on its axis. Drawn with this share, an
    edge drifts smoothly when it moves by less than a pixel a frame."""
    return max(0.0, min(hi, i + 0.5) - max(lo, i - 0.5))


def glaze(f, q, colour, share):
    """Mix `share` of a colour into pixel q of a frame, in steps of 1/24, which keep the palette small."""
    share = round(min(1.0, share) * 24) / 24
    if share > 0 and q in f:
        f[q] = mix(f[q], colour, share)


def shine(f, q, colour, share, haze=0.0):
    """Let light of a colour fall on pixel q, in steps of 1/24. A surface (haze 0) keeps its own colour and
    grows brighter; haze 1 is light in the air, which shows on black as well. Mixing a lamp's
    colour in with glaze() turns dark things brown; this does not."""
    share = round(min(1.0, share) * 24) / 24
    if share > 0 and q in f:
        f[q] = hexc([min(255, c + share * w / 255 * ((1 - haze) * c + haze * (255 - c)))
                     for c, w in zip(rgb(f[q]), rgb(colour))])


def soft_disc(f, cx, cy, r, colour, share=1.0, soft=1.0):
    """A disc at any place and size. soft: px over which its edge fades, outwards and inwards alike."""
    reach = r + soft / 2
    for y in range(math.floor(cy - reach), math.ceil(cy + reach) + 1):
        for x in range(math.floor(cx - reach), math.ceil(cx + reach) + 1):
            glaze(f, (x, y), colour, share * max(0.0, min(1.0, 0.5 + (r - math.hypot(x - cx, y - cy)) / soft)))


def dash(i, k, n, period=8, duty=0.5, trips=2, phase=0.0, soft=1.0):
    """How much of a travelling stroke is at place i of a lane in frame k of n: 0 to 1. Strokes of
    duty * period px move `trips` periods a loop towards higher i, so the loop joins. soft: px over
    which an end fades. Keep trips at 1-3 and the tones it mixes close, or the lane shimmers."""
    u = (i / period - trips * k / n + phase) % 1.0
    d = min(u, duty - u) if u <= duty else -min(u - duty, 1 - u)
    return max(0.0, min(1.0, 0.5 + d * period / soft))


def turned(cx, cy, angle, shape, reach):
    """Draw shape(u, v) -> colour or None at any angle: u runs along a line from (cx, cy), turned
    up (anticlockwise) by `angle` degrees, v down across it. (cx, cy) is a pixel's middle and reach the
    furthest the shape goes from it. Turn a thing in held poses: at every frame its edges crawl."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    out = {}
    for y in range(math.floor(cy - reach), math.ceil(cy + reach) + 1):
        for x in range(math.floor(cx - reach), math.ceil(cx + reach) + 1):
            dx, dy = x - cx, y - cy
            colour = shape(dx * c - dy * s, dx * s + dy * c)
            if colour:
                out[(x, y)] = colour
    return out


# ---- space

def ball(cx, cy, r, sun=(0.6, -0.5, 0.6), roll=0.0, pitch=0.0, turn=0.0, dusk=0.35):
    """A lit ball's pixels: {(x, y): (lon, lat, day, part)}. lon and lat are in radians, lat positive
    to the north; day is 0 on the night side and 1 in full light, and passes between them over `dusk`
    of the way; part is how much of the pixel the ball covers. sun points at the light: x to the
    right, y down, z towards the viewer. roll (degrees) leans the north pole to the right, pitch
    tips it away from the viewer, and turn (radians) carries the surface to the right."""
    size = math.sqrt(sum(v * v for v in sun))
    sx, sy, sz = (v / size for v in sun)
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    out = {}
    for y in range(max(0, math.floor(cy - r - 1)), min(N, math.ceil(cy + r + 2))):
        for x in range(max(0, math.floor(cx - r - 1)), min(N, math.ceil(cx + r + 2))):
            d = math.hypot(x - cx, y - cy)
            part = min(1.0, r + 0.5 - d)
            if part <= 0:
                continue
            over = max(1.0, d / (r * 0.999))
            nx, ny = (x - cx) / r / over, (y - cy) / r / over
            nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
            lit = nx * sx + ny * sy + nz * sz
            ax, up = nx * cr + ny * sr, nx * sr - ny * cr
            north, front = up * cp - nz * sp, up * sp + nz * cp
            out[(x, y)] = (math.atan2(ax, front) - turn, math.asin(max(-1.0, min(1.0, north))),
                           ease(0.5 + lit / (2 * dusk)), part)
    return out


def paint_ball(f, spots, skin, night='#060C24', dark=0.85):
    """Paint ball()'s pixels into a frame. skin(lon, lat) is the colour in daylight; the night side
    is mixed towards `night` by as much as `dark`."""
    for q, (lon, lat, day, part) in spots.items():
        glaze(f, q, mix(skin(lon, lat), night, round(dark * (1 - day) * 24) / 24), part)


def air(f, cx, cy, r, colour, share=0.6, deep=3.0, sun=None):
    """A thin glowing edge of air outside a ball, gone `deep` px out. sun (x, y): brighter that way."""
    size = math.hypot(*sun) if sun else 1
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - cx, y - cy)
            if r - 0.5 < d < r + deep:
                side = 0.5 + 0.5 * ((x - cx) * sun[0] + (y - cy) * sun[1]) / (d * size) if sun else 1.0
                glaze(f, (x, y), colour, share * side * (1 - max(0.0, d - r) / deep) ** 1.6 * min(1.0, d - r + 0.5))


def turn_of(k, n, folds):
    """The turn for ball() at frame k of n: one of `folds` repeats a loop. Near the middle of a ball
    of radius r that is 6.28 * r / folds / n px a frame: keep it under 1."""
    return 2 * math.pi * k / (folds * n)


def wrapped(lon, lat, folds=6, cells=3, tall=5.0, octaves=3, seed=1):
    """Soft cloudy noise on a ball, 0 to 1, that repeats `folds` times round it. cells: how many
    lumps there are in one repeat; tall: lumps per radian of latitude (more: flatter streaks)."""
    total = weight = 0.0
    for o in range(octaves):
        wide, w = cells * 2 ** o, 0.55 ** o
        u, v = lon * folds / (2 * math.pi) * wide, lat * tall * 2 ** o + 50
        i, j = math.floor(u), math.floor(v)
        a, b = ease(u - i), ease(v - j)
        at = [[noise(m % wide, n, seed + 7 * o) for m in (i, i + 1)] for n in (j, j + 1)]
        total += w * ((at[0][0] * (1 - a) + at[0][1] * a) * (1 - b) + (at[1][0] * (1 - a) + at[1][1] * a) * b)
        weight += w
    return total / weight


def stars(f, count, seed=1, box=(0, 0, 63, 63), avoid=None, colours=('#FFFFFF', '#CFE2FF', '#FFE9C4'), apart=4):
    """A still star field. Most stars are one pixel, dim or bright, some two across and a few three,
    with soft corners: no star has arms. avoid(x, y) True keeps stars (and their edges) out of a
    place; `apart` is the least distance between two. Returns their middles."""
    x0, y0, x1, y1 = box
    put = []
    for i in range(count * 12):
        if len(put) == count:
            break
        x = x0 + int(noise(i, 1, seed) * (x1 - x0 + 1))
        y = y0 + int(noise(i, 2, seed) * (y1 - y0 + 1))
        if any(math.hypot(x - a, y - b) < apart for a, b in put):
            continue
        if avoid and any(avoid(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
            continue
        colour, size = colours[int(noise(i, 3, seed) * len(colours))], len(put) % 12
        if size == 0:
            px = {(x + a, y + b): 0.95 if not a and not b else 0.6 if not a or not b else 0.34
                  for a in (-1, 0, 1) for b in (-1, 0, 1)}
        elif size in (4, 8):
            px = {(x, y): 0.85, (x + 1, y): 0.55, (x, y + 1): 0.55, (x + 1, y + 1): 0.3}
        else:
            px = {(x, y): 0.8 if size % 3 == 1 else 0.42}
        for q, share in px.items():
            glaze(f, q, colour, share)
        put.append((x, y))
    return put


# ---- light and smoke

def beam(f, x, y, angle, length, near, far, colour, share=0.5, soft=2.0, where=None):
    """A soft beam from (x, y): angle in degrees, 0 to the right and 90 down; its half width runs from
    `near` to `far`; it fades over `soft` px at its sides and evenly to nothing at its end.
    where(x, y) False keeps it off a pixel. Sweep it slowly: under 1 px a frame at its far end is calm."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for py in range(N):
        for px in range(N):
            u, v = (px - x) * c + (py - y) * s, abs((py - y) * c - (px - x) * s)
            if 0 <= u < length and (where is None or where(px, py)):
                half = near + (far - near) * u / length
                shine(f, (px, py), colour, share * (1 - u / length) * max(0.0, min(1.0, 0.5 + (half - v) / soft)), 0.7)


def puffs(k, n, x, y, count=6, rise=20.0, lean=4.0, size=(1.5, 5.0), sway=1.0, seed=1):
    """Slow puffs of smoke or steam from (x, y): [(cx, cy, radius, strength)], the oldest first, for
    soft_disc(). Each rises `rise` px and leans `lean` px once a loop, grows from size[0] to size[1],
    fades in as it leaves and out as it ends. A rise over n px a loop is more than 1 px a frame."""
    out = []
    for i in range(count):
        u = (k / n + i / count) % 1.0
        wander = sway * math.sin(2 * math.pi * (u + noise(i, 1, seed))) * u
        out.append((u, x + lean * u ** 1.3 + wander, y - rise * u, size[0] + (size[1] - size[0]) * u ** 0.7,
                    ease(u / 0.15) * (1 - ease((u - 0.35) / 0.65))))
    return [p[1:] for p in sorted(out, reverse=True)]


# ---- finishing: one palette, then calm, then into the scene

def _luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=10):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    steps running, by `step` luma or more each time, one of the frames takes the colour it has
    a frame before or after, or a neighbour's: the choice most like the pixels round it. Returns
    how many it changed. Run it after the palette fit, which can make a small step of light big
    enough to show."""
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
            now = bad(seq) if len(set(seq)) > 1 else []
            if not now:
                break
            k, best = now[0], None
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
    """{art: frames}: both versions fitted to one palette, then calmed, in that order."""
    fit_palette([f for frames in versions.values() for f in frames], colours, keep=set(keep))
    for art, frames in versions.items():
        print('art' if art else 'face', 'pixels held back:', calm(frames))
    return versions


def press(v, frames, name='moving'):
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
    differs (it used the clock, a random number or what an earlier frame left behind) or that
    leaves a pixel bare."""
    first = [frame(k, art) for k in range(n)]
    again = {k: frame(k, art) for k in reversed(range(n))}
    for k, f in enumerate(first):
        if len(f) != N * N:
            raise ValueError(f'frame {k} paints {len(f)} pixels, not {N * N}')
        if f != again[k]:
            raise ValueError(f'frame {k} is not the same when painted again')
    order = [(x, y) for y in range(N) for x in range(N)]
    return [{p: f[p].upper() for p in order} for f in first]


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


def jump_faults(frames):
    """A step in which too much of the panel brightens, or darkens, by 20 L*: a flash."""
    L, n = lightness(frames), len(frames)
    most = max(float((way * (L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n) for way in (1, -1))
    print(f'  jumps 20 L* one way in one step: {100 * most:.2f}% of the panel at most')
    return [f'{100 * most:.1f}% of the panel jumps in one step (a flash)'] if most > JUMP_SHARE else []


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
            + flicker_faults(frames, speed_ms) + jump_faults(frames) + seam_faults(frames))


def build(slug, frame, meta, ground='dark', n=48, speed_ms=200, keep=()):
    """Paint both versions with frame(k, art), settle them, then write and check them: the shared
    checks (verify, pixoo check, the night checks), then the series' own on the scenes as written.
    ground: 'dark' or 'light', which clock and date colours read on the sky behind them. Returns
    (problems, code) for finish()."""
    text = TEXT[ground]
    fitted = settle({art: same_twice(frame, n, art) for art in (False, True)}, keep)
    under = {'gradient': [fitted[False][0][(0, 0)], fitted[False][0][(0, N - 1)]]}
    _, problems, code = paint_kit.build(slug, lambda v: press(v, fitted[v.art]), meta, text, under,
                                        n=n, speed_ms=speed_ms, keep=keep)
    found = []
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(DESIGNS, slug, rel), 'rb') as fh:
            raw = fh.read()
        print(f'{name}: scene {hashlib.sha256(raw).hexdigest()[:8]}')
        shown = render_frames(dict(json.loads(raw), device_text=[]))
        found += [f'{name}: {p}' for p in faults(shown, speed_ms, text if name == 'face' else None)]
    print('out there checks:', found or 'clean')
    return problems + found, code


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


# ---- every check refuses a bad picture

def self_test():
    """Feed each check a good picture, which it must pass, and a bad one, which it must refuse."""
    n, ms = 48, 200
    still = np.zeros((n, N, N, 3), int) + np.array(rgb('#182858'))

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

    sheet = {(x, y): '#182858' for y in range(N) for x in range(N)}
    ticks = []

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

    cases = [
        ('text contrast, dark ground', text_faults(list(still), TEXT['dark']), text_faults(changed((20, 10, 20, 10), lambda k: 110), TEXT['dark'])),
        ('text contrast, light ground', text_faults(changed((0, 0, 63, 63), lambda k: 160), TEXT['light']), text_faults(list(still), TEXT['light'])),
        ('blink', blink_faults(changed((5, 40, 5, 40), lambda k: 60 * (k % 24 < 12)), ms), blink_faults(changed((5, 40, 5, 40), lambda k: 60 * (k % 2)), ms)),
        ('flicker', flicker_faults(changed((5, 40, 5, 40), lambda k: 60 * (k % 24 < 12)), ms),
         flicker_faults(changed((5, 40, 5, 40), lambda k: 60 * (k in (20, 22))), ms)),
        ('one-step jump', jump_faults(changed((0, 40, 63, 63), lambda k: 5 * min(k, n - k))), jump_faults(changed((0, 40, 63, 63), lambda k: 100 * (k >= 20)))),
        ('seam', seam_faults(changed((0, 40, 9, 49), lambda k: 2 * min(k, n - k))), seam_faults(changed((0, 40, 9, 49), lambda k: 2 * k))),
        ('press beside the clock', pressed((5, 10)), pressed((30, 20))),
        ('painted twice', refused(lambda: same_twice(lambda k, art: dict(sheet), n, False)), refused(lambda: same_twice(drifts, n, False))),
        ('bare pixel', [], refused(lambda: same_twice(lambda k, art: {(0, 0): '#000000'}, n, False))),
        ('calm', restless(True), restless(False)),
    ]
    print()
    wrong = []
    for name, good, bad in cases:
        ok = not good and bool(bad)
        print(f"{'ok  ' if ok else 'FAIL'} {name}: good picture {good or 'passes'}; bad picture {bad or 'PASSES'}")
        wrong += [] if ok else [name]
    for d in range(2, 25):    # a round thing has no one-pixel arms
        rows = [sum(1 for q in disc(30, 30, d) if q[1] == y) for y in sorted({q[1] for q in disc(30, 30, d)})]
        if (rows != rows[::-1] or min(rows) < max(2, d // 4) or max(rows) != d):
            wrong.append(f'disc {d}')
    r, folds = 24, 6      # a turn of one repeat brings back the same ball
    first, last = (ball(32, 32, r, turn=turn_of(k, n, folds)) for k in (0, n))
    if max(abs(wrapped(*first[q][:2], folds) - wrapped(*last[q][:2], folds)) for q in first) > 1e-6:
        wrong.append('wrapped')
    a, b = puffs(0, n, 30, 50), puffs(n, n, 30, 50)
    if any(abs(i - j) > 1e-9 for p, q in zip(a, b) for i, j in zip(p, q)):
        wrong.append('puffs')
    fields = [dict(sheet), dict(sheet)]
    if stars(fields[0], 30, avoid=near_calm) != stars(fields[1], 30, avoid=near_calm) or fields[0] != fields[1] \
            or any(near_calm(*q) and fields[0][q] != sheet[q] for q in sheet):
        wrong.append('stars')
    print('self test:', wrong or 'clean')
    return wrong


if __name__ == '__main__':
    sys.exit(1 if self_test() else 0)
