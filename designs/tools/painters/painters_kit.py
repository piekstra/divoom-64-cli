"""Artists II: Colour and Light: what the series' designs share.

A weekday series from 2027-05-10: ten modern paintings reinterpreted at 64x64. Each is drawn by
us from the painting's composition, never copied, traced, sampled or downsampled, and keeps its
big shapes where they sit, its famous gesture and its colour chord. There is no signature, frame,
museum name or text in a picture.

The series' rules
- Loop: 40 to 48 frames at about 200 ms. One small story a loop, quiet before and after it.
- Face: the clock at y 6 and the date at y 18. x 12-52, y 4-24 stays calm and runs off the
  panel's edges with no box. Nothing changes at x 10-54 above row 28 (paint_kit.near_calm).
- Clock and date: TEXT['dark'] on a dark ground, TEXT['light'] on a light one, chosen with
  build(ground=); 4.5:1 or better on every pixel behind them.
- Texture is still. What moves, moves in close tones, slowly: see dash().

How a picture is made
A frame is a dict with a colour for every pixel, {(x, y): '#RRGGBB'}. Write frame(k, art), which
paints frame k of the face or the art version back to front, and hand it to build():

    import painters_kit as pk

    def frame(k, art):
        f = pk.ground([(0, '#16245C'), (63, '#3C6AA8')])
        pk.lay(f, {p: pk.pt('pt_gold', 8) for p in pk.disc(50, 12, 8)})
        return f

    if __name__ == '__main__':
        pk.finish(*pk.build(SLUG, frame, META, ground='dark', n=48, speed_ms=200))

build() paints both versions, fits them to one palette, runs calm(), presses them into scenes,
writes them, and runs every check. It refuses a picture that is not the same when painted twice.

What is here
- colour: TEXT; the pt_* ramps (11 steps, dark to light), pt(ramp, step) with fractional steps;
  make_ramp() and register_ramps() for a design's own (name them pt_<design>_<what>);
  stops_colour(), mix(), ease(), swell(); noise(x, y, k), 0 to 1 and the same every time, for
  any choice that should look like chance;
- painting: ground, lay, rect, sprite, line, polygon, curve, spiral;
- painters' marks:
    lanes(area, angle)      fills an area with one-pixel lanes that follow a direction field;
    strokes(lanes, lengths) cuts lanes into still strokes of 2-4 px, each with its own number;
    along(points, width)    lanes that run beside a curve: how far off it, how far along it;
    dash(i, k, n, ...)      strokes that travel along a lane slowly, with soft ends;
    touches(area, ...)      broken horizontal touches;
    dotted(x, y, colours, t) an ordered dot pattern between two or three close colours;
    disc(cx, cy, d), ring() discs that stay round at small sizes;
- finishing: calm, settle, press, build, finish;
- checks: text_faults, blink_faults, flicker_faults, jump_faults, seam_faults (all of them:
  faults()), same_twice;
- review pictures in the design's folder: key_frames, every_frame, panel_view.

Run this file on its own to see every check refuse a bad picture: python painters_kit.py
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

# (clock, date): cream and straw on a dark ground, deep blue and madder on a light one.
TEXT = {'dark': ('#FFF8E0', '#FFDC7C'), 'light': ('#16204C', '#74202A')}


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
    'pt_ultramarine': ['#0C1238', '#1A2C6C', '#2E54A0', '#6A9CC8', '#C8DED4'],
    'pt_cobalt':      ['#10204C', '#1E4488', '#3A78BC', '#7EB4D8', '#D8ECE8'],
    'pt_teal':        ['#0A2430', '#175058', '#3A8880', '#84BCA4', '#DCEED0'],
    'pt_green':       ['#0C1A18', '#1E3C2C', '#4A6C38', '#8EA650', '#DCE4A0'],
    'pt_gold':        ['#3C1C10', '#8C4A14', '#D08A1C', '#F4C43C', '#FFF4B4'],
    'pt_orange':      ['#3C1014', '#8C2C18', '#D85C20', '#F49A44', '#FFE0A4'],
    'pt_red':         ['#2C0A14', '#701824', '#B83030', '#E46C54', '#FCC8A8'],
    'pt_rose':        ['#34182C', '#744058', '#B87888', '#E4B0AC', '#FCE8D8'],
    'pt_violet':      ['#1A1234', '#3C2C64', '#6C5898', '#A898C4', '#E6DCEC'],
    'pt_earth':       ['#160E14', '#3C2824', '#70503C', '#AC8860', '#E8D0A0'],
    'pt_paper':       ['#4C4440', '#8C8070', '#C4B89C', '#E8DEC0', '#FFFAE8'],
}.items()})


def pt(ramp, step):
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


def spiral(cx, cy, r0, r1, start, turns, squash=1.0, per_turn=48):
    """A spiral's points from radius r0 to r1, from angle `start` (degrees, 0 to the right, 90 down),
    clockwise on the panel for positive `turns`. squash: its height over its width."""
    n = max(2, int(abs(turns) * per_turn))
    out = []
    for i in range(n + 1):
        u = i / n
        a, r = math.radians(start + 360 * turns * u), r0 + (r1 - r0) * u
        out.append((cx + r * math.cos(a), cy + r * squash * math.sin(a)))
    return out


# ---- painters' marks

def lanes(area, angle):
    """Fill `area` (pixels, taken in the order given) with one-pixel lanes that follow angle(x, y)
    (radians, 0 to the right, positive turning down): {(x, y): (lane, place along it)}. A pixel too
    cramped for a lane of its own joins the one beside it."""
    area = list(dict.fromkeys(area))
    inside, got, lane = set(area), {}, 0
    for seed in area:
        if seed in got:
            continue
        ends = []
        for way in (1, -1):
            x, y, path = float(seed[0]), float(seed[1]), [seed]
            for _ in range(8 * N):
                a = angle(x, y)
                x, y = x + way * 0.5 * math.cos(a), y + way * 0.5 * math.sin(a)
                q = (math.floor(x + 0.5), math.floor(y + 0.5))
                if q == path[-1]:
                    continue
                if q not in inside or q in got or q in path[:-1] or (ends and q in ends[0]):
                    break
                # cut the corner a step leaves, so that the lane is one pixel wide
                if len(path) > 1 and max(abs(q[0] - path[-2][0]), abs(q[1] - path[-2][1])) == 1:
                    path.pop()
                path.append(q)
            ends.append(path)
        run = ends[1][:0:-1] + ends[0]
        if len(run) > 2:
            for i, q in enumerate(run):
                got[q] = (lane, i)
            lane += 1
    left = [q for q in area if q not in got]
    while left:
        joined = {}
        for x, y in left:
            a = angle(x, y)
            side = [(x + i, y + j) for j in (-1, 0, 1) for i in (-1, 0, 1) if (x + i, y + j) in got]
            if side:
                # the neighbour most nearly across the stroke, so that the stroke only thickens
                q = min(side, key=lambda p: (round(abs((p[0] - x) * math.cos(a) + (p[1] - y) * math.sin(a)), 6), p))
                joined[(x, y)] = got[q]
        if not joined:      # an island: its pixels are one lane
            joined = {q: (lane, i) for i, q in enumerate(left)}
        got.update(joined)
        left = [q for q in left if q not in got]
    return {q: got[q] for q in area}


def strokes(lane_map, lengths=(2, 4), seed=1):
    """Cut lanes into still strokes of lengths[0]..lengths[1] px: {(x, y): stroke number}. Give a
    stroke its tone with noise(number, 0)."""
    last, out, cut, number = {}, {}, {}, 0
    for lane, i in lane_map.values():
        last[lane] = max(last.get(lane, 0), i)
    for lane in sorted(last):
        i = 0
        while i <= last[lane]:
            n = lengths[0] + int(noise(lane, i, seed) * (lengths[1] - lengths[0] + 1))
            if last[lane] + 1 - i - n < lengths[0]:     # no crumb at the end
                n = min(max(lengths[1], n), last[lane] + 1 - i)
            for j in range(i, i + n):
                cut[(lane, j)] = number
            number, i = number + 1, i + n
    for q, place in lane_map.items():
        out[q] = cut[place]
    return out


def along(points, width):
    """The pixels within `width` of a curve: {(x, y): (off, s)}, off its signed distance from the
    curve (positive to the right of the way it runs) and s the distance along it, in px."""
    p = np.array(points, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    out = {}
    for y in range(N):
        for x in range(N):
            d = np.hypot(p[:, 0] - x, p[:, 1] - y)
            i = int(np.argmin(d))
            if d[i] <= width:
                a, b = p[max(0, i - 1)], p[min(len(p) - 1, i + 1)]
                side = (b[0] - a[0]) * (y - p[i][1]) - (b[1] - a[1]) * (x - p[i][0])
                out[(x, y)] = (math.copysign(float(d[i]), side or 1), float(s[i]))
    return out


def dash(i, k, n, period=8, duty=0.5, trips=2, phase=0.0, soft=1.0):
    """How much of a travelling stroke is at place i of a lane in frame k of n: 0 to 1. Strokes of
    duty * period px move `trips` periods a loop towards higher i, so the loop joins. soft: px over
    which an end fades. Keep trips at 1-3 and the tones it mixes close, or the lane shimmers."""
    u = (i / period - trips * k / n + phase) % 1.0
    d = min(u, duty - u) if u <= duty else -min(u - duty, 1 - u)
    return max(0.0, min(1.0, 0.5 + d * period / soft))


def touches(area, lengths=(3, 7), seed=1):
    """Broken horizontal touches, as on water: {(x, y): touch number}. Each row is cut at places
    of its own, so that no two rows' ends line up for long."""
    out, number = {}, 0
    area = set(area)
    for y in sorted({q[1] for q in area}):
        x, left = -int(noise(y, 3, seed) * lengths[1]), 0
        while x < N:
            n = lengths[0] + int(noise(x, y, seed) * (lengths[1] - lengths[0] + 1))
            for i in range(x, x + n):
                if (i, y) in area:
                    out[(i, y)] = number
            number, x = number + 1, x + n
    return out


BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def dotted(x, y, colours, t):
    """An ordered dot pattern: at t = 0 all colours[0], at 1 all the last, dots of both between."""
    s = max(0.0, min(1.0, t)) * (len(colours) - 1)
    i = min(len(colours) - 2, int(s))
    return colours[i + 1] if s - i > (BAYER[y % 4][x % 4] + 0.5) / 16 else colours[i]


def disc(cx, cy, d):
    """The pixels of a disc d px across that stays round: for an odd d, (cx, cy) is its middle
    pixel; for an even d, the upper left of its middle four. 3 px across is a full square, as
    without its corners it is a cross. A bright disc 4 px across on a dark ground is
    near one too: half fill its corners, as starry_night.star() does."""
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


def press(v, frames, name='strokes'):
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
    print('painters checks:', found or 'clean')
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
    print('self test:', wrong or 'clean')
    return wrong


if __name__ == '__main__':
    sys.exit(1 if self_test() else 0)
