"""Summer Postcards: what the series' designs share, so nine summer towns and shores read as one set.

A weekend series from 2027-05-22, one picture each, like the card you would send home: a
seaside boardwalk at sunset, a lighthouse in the evening fog, five villages on sea cliffs,
narrowboats at a lock, a blue-washed town, huts over a lagoon, a painted harbour, a steep
street as fog rolls in, and a walled city by the sea.

Every design in the series:
- is sunny, warm and cheerful: strong clean colours, crisp light and shade, a clear sky, and
  one bold subject that reads at 1x in one glance;
- is drawn from a place's shapes and light, never from a photograph, with no protected
  modern building, artwork or ride design, and no sign, word, number, flag, logo or brand;
- shows people only small, and animals as a small part of the scene;
- has no window bars, rigging or spokes that make a cross or a leaning cross (give a wheel
  many even spokes), and no accident that reads as something else: look at 1x, 2x and 8x;
- tells one small story a loop, in 48 frames at 200 ms, quiet before and after it, seamless;
- keeps the clock's space: the clock at y 6 and the date at y 18, centred, so on the face
  x 12-52, y 4-24 holds only a still ground with no box. Shapes stay below row 26 or in the
  side columns (x 0-10, 54-63), and nothing changes within a pixel of that space
  (paint_kit.near_calm: x 10-54, rows 0-27): press() refuses it. The art version paints the
  whole panel;
- has the clock in ink navy and the date in deep plum (TEXT), which read at MIN_TEXT_CONTRAST
  (4.5:1) or better on all the series' skies. A design whose clock sits on its own ground
  passes build() that ground as skies={'name': stops}, and another pair as text= if it must;
- follows the comfort rule: no pixel blinks faster than MAX_HZ, none goes on, off and on
  again (12 or more in luma each time) in under 0.5 s, and no full-panel flash. build()
  measures this on the written scenes, after the 240-colour fit, by flicker.py's own rule.

How a design is painted: compose n frames of flat colour, {(x, y): '#rrggbb'}, back to
front, and press() them into the version: the first frame whole as the backdrop, and what
changes as one moving layer over it. Name that layer for its subject: press() refuses the names
paint_kit uses itself (RESERVED), because a second layer of the same name silently drops the
still picture while every check passes.

What the kit offers, beyond paint_kit (M, C, Plane, Version, glow, emit):
- fill, sprite, line, vnoise, make_ramp, shade: painting helpers;
- the sp_ ramps, TEXT, and the skies (SKY_DAY, SKY_GOLDEN, SKY_CANDY, SKY_FOG) with sky_at();
- smoothstep, swell, hold: slow light. hold() is the story's envelope: up, held, eased off;
- part_cover, lay_part: a small sprite at a sub-pixel place (a cabin, a boat, a duck, a ray);
- bob, sway: a smooth rise and dip or a slow drift, in pixels, refused above MAX_HZ;
- glints: short dashes of light on water, each lit once a loop;
- sun_path: the sun's broken column of light on the water, shifting slowly;
- reflection: a mirror of what stands above a waterline, with a slow ripple;
- veil_alpha, fog, lay_veil: soft layers (fog, steam) that thicken and thin once a pixel;
- beam: a lighthouse's slow sweep, crossing each pixel once a loop;
- still_and_moving, press: composed frames into a version's layers;
- text_contrast, panel_contrast, blink_report, flicker_report: the checks build() runs;
- settle: calms the odd pixel that still flickers after the colour fit (build() runs it);
- build, finish: write and check both versions, then exit 1 on any finding;
- key_frames, seam_view, panel_view, crop_view, sheet_view, review: what to look at.

Ramps (shadow .. full light, 11 steps; a sunlit surface sits at about step 7-9, its shade at
3-4) are listed below. A design adds one only for a material the kit lacks, prefixed sp_ and
named for the design, with make_ramp() and register_ramps().
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, hexc, mix, contrast, fit_palette, NightBuilder  # noqa: E402,F401
from landkit import noise, smooth, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import (N, M, C, stops_colour, Plane, glow, Version, in_calm, near_calm,  # noqa: E402,F401
                       register_ramps)

FRAMES = 48
SPEED = 200
# The comfort rule: no pixel brightens and dims faster than this.
MAX_HZ = 2.0
# The single-flicker rule (flicker.py): a pixel that goes on, off and on again, each change
# at least FLICKER_DELTA in luma (0-255), in under FLICKER_SECONDS.
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
# More pixels than this for settle() to calm means the motion itself is too fast or too hard.
MAX_SETTLED = 60
# No more than this share of the panel may jump 20 L* in one step (a flash).
FLASH_SHARE = 0.05
# The clock and date must have at least this contrast on the ground behind them.
MIN_TEXT_CONTRAST = 4.5
# Layer names paint_kit gives its own layers.
RESERVED = ('backdrop', 'scene', 'light', 'glow')


# ---- painting helpers

def fill(f, x0, y0, x1, y1, colour):
    """Fill x0..x1, y0..y1 (inclusive) of a composed frame with a colour, or colour(x, y)."""
    for y in range(max(0, y0), min(N - 1, y1) + 1):
        for x in range(max(0, x0), min(N - 1, x1) + 1):
            f[(x, y)] = colour(x, y) if callable(colour) else colour


def sprite(f, x0, y0, rows, legend):
    """Paint a character grid at (x0, y0) into a composed frame f {(x, y): colour}: each
    character in `legend` is that pixel's colour; any other character leaves it as it is."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend and 0 <= x0 + i < N and 0 <= y0 + j < N:
                f[(x0 + i, y0 + j)] = legend[ch]


def line(x0, y0, x1, y1):
    """The pixels of a straight line from (x0, y0) to (x1, y1), ends included."""
    x0, y0, x1, y1 = (int(round(c)) for c in (x0, y0, x1, y1))
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    out = []
    for i in range(steps + 1):
        p = (int(round(x0 + (x1 - x0) * i / steps)), int(round(y0 + (y1 - y0) * i / steps)))
        if not out or out[-1] != p:
            out.append(p)
    return out


def smoothstep(t):
    """0 at t <= 0, 1 at t >= 1, easing in and out between."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from shadow to full light.
    Give four or five: a deep shadow, the shade, the material in clear daylight, its lit
    side, its brightest. Keep the series' look: shadows cool and clear (never black), light
    a little warm."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


def shade(ramp, step):
    """The colour of `ramp` at a fractional step, mixed between its two nearest colours rather
    than rounded: for smooth light that should not jump a whole step."""
    r = paint_kit.RAMPS[ramp]
    s = max(0.0, min(len(r) - 1.0, step))
    i = min(len(r) - 2, int(s))
    return mix(r[i], r[i + 1], s - i)


def vnoise(x, y, scale=4.0, seed=0):
    """Smooth 2-D value noise in 0..1 at (x, y), features about `scale` pixels across: for rock
    and snow that varies in soft patches rather than single-pixel speckle."""
    fx, fy = x / scale, y / scale
    x0, y0 = math.floor(fx), math.floor(fy)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b = noise(x0, y0, seed), noise(x0 + 1, y0, seed)
    c, d = noise(x0, y0 + 1, seed), noise(x0 + 1, y0 + 1, seed)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


# Clock in ink navy, date in deep plum: the same on every design in the series.
TEXT = ('#0B1238', '#34082E')

# ---- ramps: shadow .. full light, 11 steps

register_ramps({
    # painted white (walls, rails, boats): lilac in shade, cream in the sun
    'sp_white':      make_ramp(['#4E4A78', '#8E88B4', '#C8C0D8', '#F2E8E6', '#FFFDF4']),
    # the open sea, teal: deep green-blue to a pale crest
    'sp_sea':        make_ramp(['#06304A', '#0C5670', '#178A96', '#4CBDB8', '#BFEDE0']),
    # shallow lagoon: bright turquoise over sand
    'sp_lagoon':     make_ramp(['#0A5C7C', '#1290A8', '#2CC4C4', '#7EE4D4', '#E0FBEC']),
    # canals and harbour basins: bottle green
    'sp_canal':      make_ramp(['#0E2A30', '#1C4A4A', '#36706A', '#6A9C88', '#BCD4B4']),
    # beach sand: mauve in shade, pale gold in the sun
    'sp_sand':       make_ramp(['#6A4A5A', '#A87A6C', '#DEB080', '#F6D8A0', '#FFF2CC']),
    # planks and decks, sun-bleached
    'sp_plank':      make_ramp(['#3A2238', '#6E4244', '#A86C54', '#D8A070', '#F8D4A0']),
    # tarred timber: piles, jetties, lock beams
    'sp_timber':     make_ramp(['#1A1428', '#34243A', '#584048', '#86665C', '#BC9A80']),
    # dressed stone: quays, walls, steps
    'sp_stone':      make_ramp(['#4A4664', '#7E7890', '#B4A8A8', '#DCCFBC', '#FAF0DA']),
    # sea cliffs and rocks, warm brown-grey
    'sp_rock':       make_ramp(['#262038', '#4C3E50', '#7E6868', '#B09684', '#E2CCAC']),
    # roof tiles
    'sp_terracotta': make_ramp(['#4A1A30', '#8C3434', '#CC5A3C', '#EC8C58', '#FFC890']),
    # painted fronts, boats and awnings
    'sp_coral':      make_ramp(['#5A1638', '#A42C4A', '#EC5450', '#FF8A72', '#FFC6AC']),
    'sp_pink':       make_ramp(['#6A2A58', '#B05080', '#EC86A4', '#FFB4BE', '#FFE0DC']),
    'sp_lemon':      make_ramp(['#7A4420', '#C08028', '#F8C434', '#FFE070', '#FFF6BC']),
    'sp_ochre':      make_ramp(['#5C2C28', '#A05A30', '#DC943C', '#F4BC68', '#FFE4A8']),
    'sp_mint':       make_ramp(['#0E4850', '#1C8078', '#48BC9C', '#90DCB8', '#DCF8DC']),
    'sp_blue':       make_ramp(['#142A6C', '#2450A4', '#4084D4', '#80B6EC', '#D2EAFA']),
    # leaves and lawns
    'sp_leaf':       make_ramp(['#0C3038', '#1A5840', '#3A8A44', '#80B850', '#D0E080']),
    # fog and spray, with the evening's lilac in its shade
    'sp_fog':        make_ramp(['#7A7CA0', '#A0A2C0', '#C6C6D8', '#E6E2E6', '#FCF8F2']),
})

# Lamplight and bulbs: white-hot, full, dim.
BULB = ['#FFF8D8', '#FFD970', '#F0A050']
SUN = ['#FFFBE0', '#FFF0B0', '#FFD488']

# ---- skies, top to bottom as (row, colour) stops, light enough behind the text for TEXT

# A clear summer's day: strong blue paling to a warm haze at the horizon.
SKY_DAY = [(0, '#58A6EA'), (14, '#78BAF0'), (28, '#A2D2F4'), (42, '#CEE8F2'), (63, '#F2F4E4')]
# Late afternoon: soft blue over cream over honey.
SKY_GOLDEN = [(0, '#86AEE0'), (14, '#A8C0E0'), (26, '#D6D0D0'), (38, '#FADCAE'), (50, '#FFD08A'), (63, '#FFC478')]
# A candy sunset: lilac over pink over peach.
SKY_CANDY = [(0, '#9C8CDC'), (10, '#B296DC'), (20, '#D2A0D4'), (30, '#F0A6BE'), (40, '#FFB6A0'),
             (50, '#FFCE9C'), (63, '#FFDCA8')]
# An evening of fog: grey-blue over lilac over a faint rose.
SKY_FOG = [(0, '#8CA0CC'), (14, '#A2AED2'), (28, '#C0BCD4'), (42, '#DCCCD2'), (63, '#EEDCD2')]
SKIES = {'SKY_DAY': SKY_DAY, 'SKY_GOLDEN': SKY_GOLDEN, 'SKY_CANDY': SKY_CANDY, 'SKY_FOG': SKY_FOG}


def sky_at(stops, x, y, glow_at=None):
    """The sky's colour at (x, y), with the sun's glow if given: for haze and reflections."""
    c = stops_colour(stops, y)
    if glow_at:
        gx, gy, gr, gc = glow_at
        d = math.hypot(x - gx, (y - gy) * 1.4)
        if d < gr:
            c = mix(c, gc, 0.7 * (1 - d / gr) ** 1.6)
    return c


# ---- slow light

def bump(u, width=1.0):
    """A raised-cosine bump over phase u in 0..1: 0 at u = 0, 1 at u = width / 2, back to 0
    at u = width and 0 after it. One bump a loop is one rise and one fall at each pixel."""
    u = u % 1.0
    if u >= width:
        return 0.0
    return 0.5 - 0.5 * math.cos(2 * math.pi * u / width)


def swell(k, n, offset=0.0, width=1.0, ease=True):
    """How strong a slow light is at frame k of n, 0..1: it rises once a loop and settles
    (a sunbeam brightening, a sky lightening, a window warming). offset
    shifts it per pixel, so the warmth sweeps across (down a tower, across a valley): it
    is still one rise and one fall at each pixel, and so it never blinks. width < 1 holds it
    settled for the rest of the loop; ease rounds its foot so it starts and ends softly."""
    b = bump(k / n - offset, width)
    return smoothstep(b) if ease else b


def hold(k, n, rise, fall):
    """The story's envelope at frame k of n, 0..1: up over rise = (first, last frame), held,
    and eased off over fall = (first, last frame). Both lie inside the loop, which starts and
    ends at 0. Stagger rise for lamps that come on one after another."""
    (a, b), (c, d) = rise, fall
    if not 0 <= a < b <= c < d <= n:
        raise ValueError(f'hold: {rise} then {fall} does not fit a loop of {n}')
    return min(smoothstep((k - a) / (b - a)), 1.0 - smoothstep((k - c) / (d - c)))


# ---- small things at sub-pixel places

def part_cover(rows, legend, x, y, levels=8):
    """A small sprite whose top-left pixel's corner is at the sub-pixel place (x, y): each
    panel pixel takes the sprite pixels it overlaps by area, so a slow move dims one edge and
    brightens the next, and nothing pops. rows: character rows; legend: {character: colour}.
    Returns {(x, y): (colour, alpha)} for lay_part(). Whole-number places stay crisp."""
    x0, y0 = math.floor(x), math.floor(y)
    tx = round((x - x0) * levels) / levels
    ty = round((y - y0) * levels) / levels
    acc = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in legend:
                continue
            c = rgb(legend[ch])
            for dx, dy, w in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)),
                              (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
                q = (x0 + i + dx, y0 + j + dy)
                if w > 0 and 0 <= q[0] < N and 0 <= q[1] < N:
                    a = acc.setdefault(q, [0.0, 0.0, 0.0, 0.0])
                    for m in range(3):
                        a[m] += c[m] * w
                    a[3] += w
    return {q: (hexc([a[m] / a[3] for m in range(3)]), min(1.0, a[3])) for q, a in acc.items()}


def lay_part(f, cover, strength=1.0, keep=None):
    """Lay part_cover() over a composed frame, in place. keep(x, y): where it may show."""
    for q, (c, a) in cover.items():
        if q in f and (keep is None or keep(*q)):
            f[q] = mix(f[q], c, a * strength)


def bob(n, amp=1.0, cycles=1, offset=0.0, speed_ms=SPEED):
    """A boat's or a carousel horse's smooth rise and dip: n offsets in rows, -amp..amp,
    `cycles` times a loop. Round them for a crisp whole-pixel bob of a large boat, or give
    them to part_cover() as they are. Refused above half of MAX_HZ."""
    if cycles / (n * speed_ms / 1000.0) > MAX_HZ / 2:
        raise ValueError(f'bob: {cycles} cycles in {n} frames at {speed_ms} ms is too fast')
    return [amp * math.sin(2 * math.pi * (cycles * k / n + offset)) for k in range(n)]


def sway(n, dx, rise, fall):
    """A drift out by dx pixels and back, held in between: hold() as an offset."""
    return [dx * hold(k, n, rise, fall) for k in range(n)]


# ---- water

def glints(n, rows, seed=3, density=0.4, length=(2, 4), period=9.0, width=0.5, keep=None):
    """Short dashes of light on water. rows: [(y, x0, x1)]. Each dash comes up and goes once a
    loop, in an order that moves down the surface one `period` of rows a loop, so it never
    blinks. Returns n alpha frames {(x, y): 0..1} for lay_veil()."""
    rnd = random.Random(seed)
    phase = {}
    for (y, x0, x1) in rows:
        x = x0 + rnd.randint(0, 3)
        while x <= x1:
            ln = rnd.randint(*length)
            if rnd.random() < density:
                ph = y / period + 0.5 * rnd.random()
                for i in range(x, min(x + ln, x1 + 1)):
                    if keep is None or keep(i, y):
                        phase[(i, y)] = ph
            x += ln + rnd.randint(1, 3)
    return veil_alpha(n, sorted(phase), lambda x, y: 1.0, lambda x, y: phase[(x, y)], width)


def sun_path(n, cx, y0, y1, half=(2.0, 6.0), drift=1.0, seed=5, gaps=0.35):
    """The sun's path on the water: a broken column of light below the sun at column cx, rows
    y0..y1, widening from half[0] to half[1], each row a dash whose ends slide `drift` pixels
    side to side once a loop, each row at its own phase. Returns n alpha frames for
    lay_veil(); soft ends, so a pixel brightens once and dims once a loop."""
    out = [dict() for _ in range(n)]
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        h = half[0] + (half[1] - half[0]) * t
        h *= 1.0 if y == y0 else 0.55 + 0.6 * noise(y, seed, 1)
        ph = noise(y, seed, 2)
        off = (noise(y, seed, 3) - 0.5) * h * 0.8
        if y > y0 and noise(y, seed, 4) < gaps:
            continue                              # dark water between the dashes
        for k in range(n):
            c = cx + 0.5 + off + drift * math.sin(2 * math.pi * (k / n + ph))
            for x in range(max(0, int(c - h - 2)), min(N, int(c + h + 3))):
                a = min(1.0, max(0.0, h + 0.5 - abs(x + 0.5 - c)))
                if a > 0.02:
                    out[k][(x, y)] = a
    return out


def reflection(n, src, waterline, cells, base_at, strength=0.6, squash=1.0, fade=None, amp=0.5,
               wavelength=5.0, cycles=1, blur=True, fallback=None):
    """A still water's mirror of what stands above `waterline` (the first row of water), with a
    slow ripple. src: the picture above, {(x, y): colour}; cells: the water's (x, y).
    A water pixel j rows below the waterline mirrors row waterline - 1 - j / squash (squash
    above 1 shortens the reflection, as from above the water), sampled with a sideways sway
    amp * sin(2 pi (cycles k / n + j / wavelength)), so the reflection wavers in slow bands
    moving down. src may also be a list of n such pictures, one a frame, when what stands
    above changes (light warming on a peak). Each source is softened (a 1-2-1 blur along the row) so the sway mixes
    neighbours smoothly and a pixel's colour rises and falls once a cycle. It is laid over
    base_at(x, y) by strength, times fade(j) (default: fading over 24 rows). fallback(x, y)
    is the colour where src has nothing (the sky). Returns n frames of {(x, y): colour}."""
    fade = fade or (lambda j: max(0.0, 1.0 - j / 24.0))
    srcs = src if isinstance(src, (list, tuple)) else [src] * n
    cur = {}

    def at(x, y):
        c = cur['src'].get((x, y))
        if c is None and fallback:
            c = fallback(x, y)
        return c

    def soft(x, y):
        c = at(x, y)
        if c is None or not blur:
            return c
        l_, r_ = at(x - 1, y) or c, at(x + 1, y) or c
        return mix(mix(l_, r_, 0.5), c, 0.5)

    caches = [dict() for _ in range(n)] if isinstance(src, (list, tuple)) else [dict()] * n

    def sample(fx, y):
        cache = cur['cache']
        x0 = math.floor(fx)
        t = fx - x0
        for q in ((x0, y), (x0 + 1, y)):
            if q not in cache:
                cache[q] = soft(*q)
        a, b = cache[(x0, y)], cache[(x0 + 1, y)]
        if a is None or b is None:
            return a or b
        return mix(a, b, t)

    out = [dict() for _ in range(n)]
    for k in range(n):
        cur['src'], cur['cache'] = srcs[k], caches[k]
        for (x, y) in cells:
            j = y - waterline
            sy = waterline - 1 - j / squash
            y0 = math.floor(sy)
            ty = sy - y0
            base = base_at(x, y)
            s = strength * fade(j)
            dx = amp * math.sin(2 * math.pi * (cycles * k / n + j / wavelength))
            c0, c1 = sample(x + dx, y0), sample(x + dx, y0 + 1)
            c = c0 if c1 is None else c1 if c0 is None else mix(c0, c1, ty)
            out[k][(x, y)] = mix(base, c, s) if c else base
    return out


# ---- fog and steam: every pixel rises and fades once a loop

def veil_alpha(n, cells, alpha_at, phase_at, width=0.7):
    """How thick a soft layer (mist, steam, a sunbeam's haze) is at each of `cells` in each frame:
    alpha_at(x, y) times a bump that rises and fades once a loop, starting at phase_at(x, y)
    (0..1). A phase that grows along x makes it drift sideways, one that falls with y makes
    it rise. Each pixel thickens once and thins once a loop, so no pixel flickers, however
    the phases fall. Returns n frames of {(x, y): alpha}, only where alpha > 0; lay it over
    composed frames with lay_veil()."""
    out = [dict() for _ in range(n)]
    for (x, y) in cells:
        a = alpha_at(x, y)
        if a <= 0:
            continue
        ph = phase_at(x, y)
        for k in range(n):
            w = a * bump(k / n - ph, width)
            if w > 0.004:
                out[k][(x, y)] = w
    return out


def fog(n, cells, alpha_at, wavelength=24.0, drift=1, seed=5, width=0.8):
    """Fog drifting sideways: veil_alpha() with a phase that runs along x (drift +1 rightward,
    -1 leftward), one `wavelength` of pixels a loop, broken into wisps by noise. Keep alpha_at
    low (0.2-0.6) and fading at the bank's edges. Returns alpha frames for lay_veil()."""
    def ph(x, y):
        return -drift * x / wavelength + 0.3 * smooth(y * 5.0 + x * 0.5, seed, 5.0)
    return veil_alpha(n, cells, alpha_at, ph, width)


def lay_veil(frame, alphas, colour, behind=None):
    """Lay one frame of veil_alpha() over a composed frame: colour (or colour(x, y)) mixed over
    what is there by its alpha. behind(x, y): the colour where the frame has none (the sky).
    Returns a new frame."""
    f = dict(frame)
    for q, a in alphas.items():
        under = f.get(q) or (behind(*q) if behind else None)
        if under is None:
            continue
        f[q] = mix(under, colour(*q) if callable(colour) else colour, min(1.0, a))
    return f


# ---- a slow sweep of light

def beam(n, x0, y0, angle, half=0.16, reach=60.0, strength=0.6, soft=0.5, keep=None):
    """A lighthouse's beam from its lamp at (x0, y0): a wedge `half` radians either side of
    angle(k) (radians, 0 rightward, positive down; None: the beam points away from us),
    fading over `reach` pixels, its edges soft over `soft` of its half-width. Turn it one way
    only and slowly, at most half a wedge a frame, so it crosses a pixel once: refused
    otherwise. Returns n alpha frames for lay_veil()."""
    angles = [angle(k) for k in range(n)]
    for k in range(n - 1):
        if None not in (angles[k], angles[k + 1]) and abs(angles[k + 1] - angles[k]) > half + 1e-9:
            raise ValueError(f'beam: it turns {abs(angles[k + 1] - angles[k]):.2f} rad at frame {k}, over {half:.2f}')
    out = [dict() for _ in range(n)]
    for k, a0 in enumerate(angles):
        if a0 is None:
            continue
        for y in range(N):
            for x in range(N):
                dx, dy = x + 0.5 - x0, y + 0.5 - y0
                d = math.hypot(dx, dy)
                if d < 1 or d >= reach or (keep and not keep(x, y)):
                    continue
                off = abs((math.atan2(dy, dx) - a0 + math.pi) % (2 * math.pi) - math.pi)
                w = smoothstep((half - off) / (half * soft)) * (1 - d / reach)
                if w > 0.01:
                    out[k][(x, y)] = strength * w
    return out


# ---- composed frames into layers

def still_and_moving(frames):
    """Split frames ({(x, y): colour} each) into what never changes and what does."""
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def press(v, frames, name):
    """Print a composed picture into a version: frames, n of {(x, y): '#rrggbb'}, flattened.
    The first frame goes in whole as the backdrop, and the pixels that ever change go over it
    in one layer `name`, which must not be a name paint_kit uses itself (RESERVED) or one
    this version already has. On the face it refuses a pixel that changes beside the clock
    (paint_kit.near_calm). A backdrop may fill the clock's space, so no check sees a still
    shape there but the text's contrast: paint only sky or wall there."""
    if name in RESERVED or name in [a[0] for a in v.anims]:
        raise ValueError(f'press: a layer may not be named {name!r}: it would drop another layer')
    still, moving = still_and_moving(frames)
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    for q, c in frames[0].items():
        v.back.put(*q, C(c))          # whole, so the panel's backdrop has no holes
    if any(moving):
        v.anim(name, moving, lit=False)
    return still, moving


# ---- checks

def text_contrast(skies=None, text=TEXT, rows=(4, 25)):
    """The clock's and the date's lowest contrast with each ground's rows behind them:
    {name: (clock, date)}. skies: {name: (row, colour) stops}, the series' own by default."""
    out = {}
    for name, stops in (skies or SKIES).items():
        cs = [stops_colour(stops, y) for y in range(rows[0], rows[1] + 1)]
        out[name] = tuple(min(contrast(rgb(t), rgb(c)) for c in cs) for t in text)
        print(f'text on {name}: clock {text[0]} {out[name][0]:.1f}:1, date {text[1]} {out[name][1]:.1f}:1')
    return out


def panel_contrast(sc, frames, box=(18, 5, 44, 23)):
    """The clock's and the date's lowest contrast with any pixel in box (x0, y0, x1, y1), over
    every frame: {kind: contrast}. The box is every pixel that any time or date can cover, plus
    one each side, so the result does not depend on when it runs. frames: the scene rendered
    without its text."""
    x0, y0, x1, y1 = box
    under = np.unique(np.stack(frames)[:, y0:y1 + 1, x0:x1 + 1].reshape(-1, 3), axis=0)
    return {item['kind']: min(contrast(rgb(item['color']), tuple(int(v) for v in c)) for c in under)
            for item in sc.get('device_text', [])}


def lightness(frames):
    """Each frame's CIE L* (0 black .. 100 white), as an array n x 64 x 64."""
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


def blink_report(scene, frames=None, swing=8.0):
    """How fast the scene's pixels blink, its panel text left out: {'fastest_hz', 'where',
    'over' (pixels over MAX_HZ), 'flash' (the biggest share of the panel whose lightness jumps
    20 L* or more in one step), 'step' and 'step_at' (the biggest share that changes at all in
    one step), 'big' (the biggest one-step change of any pixel, in luma) and 'big_at', 'diffs'
    (each step's summed colour difference, the last the seam)}."""
    fr = frames if frames is not None else render_frames(dict(scene, device_text=[]))
    n = len(fr)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(fr)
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
    changes = [float(np.any(fr[(k + 1) % n] != fr[k], axis=2).mean()) for k in range(n)]
    diffs = [int(np.abs(fr[(k + 1) % n].astype(int) - fr[k].astype(int)).sum()) for k in range(n)]
    lu = np.stack([0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in fr])
    dl = np.abs(np.roll(lu, -1, axis=0) - lu)
    bk, by, bx = np.unravel_index(int(np.argmax(dl)), dl.shape)
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    big = int(np.argmax(changes))
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > MAX_HZ + 1e-9).sum()), 'flash': max(jumps),
            'step': changes[big], 'step_at': big, 'diffs': diffs,
            'big': float(dl[bk, by, bx]), 'big_at': (int(bx), int(by), int(bk))}


def _flickers(lum, dt, delta, seconds):
    """flicker.py's rule on n frames of luma (an array n x h x w): {(x, y): shortest cycle}."""
    n = len(lum)
    steps = np.roll(lum, -1, axis=0) - lum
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
        if best < seconds - 1e-9:
            out[(int(x), int(y))] = best
    return out


def flicker_report(scene, frames=None, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The single-flicker rule, as the library's flicker.py measures it: every pixel whose luma
    goes on, off and on again, each change at least `delta`, in under `seconds`, round the
    loop. Returns {(x, y): its shortest such cycle in seconds}; empty is a pass."""
    fr = frames if frames is not None else render_frames(dict(scene, device_text=[]))
    lum = np.stack([f.astype(float) @ np.array([0.299, 0.587, 0.114]) for f in fr])
    return _flickers(lum, scene.get('speed_ms', 150) / 1000.0, delta, seconds)


def settle(v, speed_ms, rounds=60):
    """Calm the last stray pixels of a pressed version whose colours are already fitted: one
    that breaks the single-flicker rule (a turning edge grazes it twice) has its colour
    averaged over time, 1-2-1 round the loop, in the version's own colours, until it passes.
    Only those pixels change. Returns them."""
    n = v.n
    fr = np.zeros((n, N, N, 3))
    for (x, y), p in v.back.px.items():
        fr[:, y, x] = rgb(p[1])
    for _, frames, _ in v.anims:
        for k, f in enumerate(frames):
            for (x, y), c in f.items():
                fr[k, y, x] = rgb(c)
    palette = np.unique(fr.reshape(-1, 3), axis=0)
    weights = np.array([0.299, 0.587, 0.114])
    want, touched = {}, set()
    for _ in range(rounds):
        bad = _flickers(fr @ weights, speed_ms / 1000.0, FLICKER_DELTA, FLICKER_SECONDS)
        if not bad:
            break
        touched |= set(bad)
        for (x, y) in bad:
            s = want.get((x, y), fr[:, y, x].copy())
            want[(x, y)] = s = (np.roll(s, 1, axis=0) + 2 * s + np.roll(s, -1, axis=0)) / 4
            d = ((s[:, None] - palette[None]) ** 2 * (weights + 0.2)).sum(-1)
            fr[:, y, x] = palette[np.argmin(d, axis=1)]
    for (x, y) in touched:
        top = [frames for _, frames, _ in v.anims if any((x, y) in f for f in frames)][-1]
        for k in range(n):
            top[k][(x, y)] = hexc(fr[k, y, x])
    return touched


def build(slug, paint, meta, n=FRAMES, speed_ms=SPEED, text=TEXT, skies=None, background=None, keep=()):
    """Paint the face and the art version with paint(version), write and check both (verify,
    pixoo check, the night checks), then the series' own: the text's contrast on the ground
    behind it, how fast each pixel blinks, the flash share and the single-flicker rule.
    Returns (path, problems, code) for finish(). skies: the design's own ground behind the
    clock, {name: stops}; the series' skies when left out. background: under everything
    (default: that ground's first and last colour). keep: colours kept exact in the
    240-colour fit."""
    ground = next(iter((skies or SKIES).values()))
    bg = background or {"gradient": [ground[0][1], ground[-1][1]]}
    face, art = Version(False, n), Version(True, n)
    paint(face)
    paint(art)
    # fit both versions' colours first, so that settle() sees what the panel will
    backs = [{q: p[1] for q, p in v.back.px.items()} for v in (face, art)]
    fit_palette(backs + [f for v in (face, art) for _, frames, _ in v.anims for f in frames], 240, keep=set(keep))
    found = []
    for v, back, name in ((face, backs[0], 'face'), (art, backs[1], 'art')):
        v.back.px = {q: C(c) for q, c in back.items()}
        calmed = settle(v, speed_ms)
        print(f'{name} settled: {len(calmed)} px')
        if len(calmed) > MAX_SETTLED:
            found.append(f'{name}: {len(calmed)} px needed settling, over {MAX_SETTLED}: slow or soften the motion')
    b = NightBuilder(slug)
    paint_kit.emit(b, face, art, keep=keep)
    path, problems, code = b.finish(bg, text, meta, speed_ms=speed_ms, frames=n, zoom=(0, n // 2))
    for name, (cl, dt) in text_contrast(skies, text).items():
        if min(cl, dt) < MIN_TEXT_CONTRAST:
            found.append(f'text on {name}: {min(cl, dt):.1f}:1, under {MIN_TEXT_CONTRAST:g}:1')
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        f = os.path.join(DESIGNS, slug, rel)
        if not os.path.exists(f):
            continue
        with open(f) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        for kind, low in panel_contrast(sc, fr).items():
            print(f'{name} {kind} on the panel: {low:.1f}:1 at its lowest')
            if low < MIN_TEXT_CONTRAST:
                found.append(f'{name}: {kind} on the panel: {low:.1f}:1, under {MIN_TEXT_CONTRAST:g}:1')
        r = blink_report(sc, fr)
        where = f" at {r['where']}" if r['where'] else ''
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz{where}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"biggest step {100 * r['step']:.1f}% of the panel changes ({r['step_at']}->"
              f"{(r['step_at'] + 1) % len(fr)}), {100 * r['flash']:.1f}% jumps 20 L*; "
              f"biggest one-pixel step {r['big']:.0f} luma at {r['big_at'][:2]} frame {r['big_at'][2]}")
        print(f"{name} step diffs: {r['diffs']} (the last is the seam, {len(fr) - 1}->0)")
        if r['over']:
            found.append(f"{name}: {r['over']} px blink faster than {MAX_HZ:g} Hz, fastest "
                         f"{r['fastest_hz']:.2f} Hz{where}")
        if r['flash'] > FLASH_SHARE:
            found.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
        fl = flicker_report(sc, fr)
        if fl:
            worst = min(fl, key=fl.get)
            print(f'{name} flicker: {len(fl)} px under {FLICKER_SECONDS:g} s; worst {worst} {fl[worst]:.2f} s')
            found.append(f'{name}: {len(fl)} px flicker on-off-on in under {FLICKER_SECONDS:g} s, worst {worst}')
        else:
            print(f'{name} flicker: none')
    print('postcard checks:', found or 'clean')
    return path, problems + found, code


def finish(problems, code):
    """End a generator: exit 1 when build() found a problem or `pixoo check` failed, so
    regenerate.py reports the design as failed instead of finishing it."""
    if problems or code:
        print('PROBLEMS:', problems, 'check exit', code)
        sys.exit(1)


# ---- review: what the panel shows, larger and at its own size

def _frames(slug, version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, slug, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(slug, keys, version='face', scale=8, name=None, frames=None):
    """The listed frames of a version side by side at `scale`, each numbered, as
    keys-<version>.png (or `name`) in the design's folder."""
    fr = frames or _frames(slug, version)
    side = N * scale
    sheet = Image.new('RGB', (len(keys) * (side + 8) - 8, side + 16), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i * (side + 8), 16))
        _label(sheet, f'{version} frame {k % len(fr)}', i * (side + 8) + 2, 2)
    out = os.path.join(DESIGNS, slug, name or f'keys-{version}.png')
    sheet.save(out)
    return out


def seam_view(slug, version='face', scale=8, name=None):
    """The loop's seam at `scale`: its last two frames and its first two, as seam-<version>.png."""
    fr = _frames(slug, version)
    n = len(fr)
    return key_frames(slug, [n - 2, n - 1, 0, 1], version, scale, name or f'seam-{version}.png', fr)


def panel_view(slug, frames=(0, 24), name='panel.png'):
    """The face and the art version at the panel's own size and at 2x, a row for each of
    `frames`, on a dark ground: how the picture reads from across a room."""
    face, art = _frames(slug, 'face'), _frames(slug, 'art')
    row = 2 * N + 16
    sheet = Image.new('RGB', (2 * (N + 16) + 2 * (2 * N + 16) + 16, len(frames) * row + 24), (24, 24, 24))
    for j, k in enumerate(frames):
        x = 16
        for scale in (1, 2):
            for im in (face[k % len(face)], art[k % len(art)]):
                sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST),
                            (x, 24 + j * row))
                x += N * scale + 16
    _label(sheet, '1x face, art   2x face, art; frames ' + ', '.join(map(str, frames)), 16, 4)
    out = os.path.join(DESIGNS, slug, name)
    sheet.save(out)
    return out


def crop_view(slug, box, frames, version='face', scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`,
    side by side: a bird gliding or mist drifting, too small to follow in the full zooms.
    Writes crop-<version>.png (or `name`)."""
    fr = _frames(slug, version)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 8) - 8, h + 16), (36, 36, 36))
    for i, k in enumerate(frames):
        crop = Image.fromarray(fr[k % len(fr)][y0:y1 + 1, x0:x1 + 1].astype('uint8'))
        sheet.paste(crop.resize((w, h), Image.NEAREST), (i * (w + 8), 16))
        _label(sheet, f'{version} {k % len(fr)}', i * (w + 8) + 2, 2)
    out = os.path.join(DESIGNS, slug, name or f'crop-{version}.png')
    sheet.save(out)
    return out


def sheet_view(slug, version='face', scale=3, cols=8):
    """Every frame of a version in order, as sheet-<version>.png."""
    fr = _frames(slug, version)
    side = N * scale + 4
    sheet = Image.new('RGB', (cols * side, math.ceil(len(fr) / cols) * side), (36, 36, 36))
    for k, f in enumerate(fr):
        sheet.paste(Image.fromarray(f.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST),
                    (k % cols * side, k // cols * side))
    out = os.path.join(DESIGNS, slug, f'sheet-{version}.png')
    sheet.save(out)
    return out


def review(slug, keys=(0, 12, 24, 40), scale=8):
    """Write the review images: 8x zooms of the key frames of each version, the seams, every
    frame, and the 1x/2x panel view. Returns their paths."""
    out = []
    for version in ('face', 'art'):
        out += [key_frames(slug, keys, version, scale), seam_view(slug, version, scale), sheet_view(slug, version)]
    out.append(panel_view(slug, (keys[0], keys[len(keys) // 2])))
    print('review:', ', '.join(out))
    return out
