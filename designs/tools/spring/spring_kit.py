"""Spring Arrives: what the series' designs share, so its spring pictures read as one set.

A weekday series from mid to late March: a boat under cherry blossom, kites on a windy
hill, a pub session on St Patrick's Day, lambs by a dry-stone wall, a robin's nest,
a Nowruz table, the equinox, Holi, a sugar shack, a spring shower, a window box, an egg hunt. Every
picture is lit the same way: fresh, soft spring light. Pale greens, blossom pinks and
daffodil yellows under a soft blue morning sky, or a warm low sun for the evening
pieces. Calm: few things move, and by little.

Pictures are painted in materials (paint_kit.py), as Winter Nights and the Lanterns are:
a pixel names a ramp (a material's colours from shadow to full light) and the step it
sits at. A design may also compose each frame as flat colours (hexof() gives a ramp's
colour at a step) and press() them: the pixels the same in every frame go into the
still scene, the ones that change into one moving layer. That is the simpler way for a
picture whose motion is many small soft things (petals, ripples, powder, rain), which
must be composited over what is behind them.

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the
date at y 18, centred, so x 12-52, y 4-24 holds only the sky (or, indoors, the wall),
and that runs off the panel's edges rather than sitting in a box. Shapes stay below
row 26 or in the side columns (x 0-10, 54-63), and nothing moves within a pixel of the
clock's space (paint_kit.near_calm: x 10-54, rows 0-27). The art version paints that
space too and should feel complete.

Every design in the series:
- clock in deep navy ink and date in deep plum (TEXT), the same on every design. Spring
  skies are pale, so the text is dark: text_contrast() checks it on every series sky,
  and build() refuses a pair under MIN_TEXT_CONTRAST on any of them;
- its sky from SKY_MORNING, SKY_MIDDAY or SKY_DUSK. The dusk sky is a pastel early
  evening (lavender over peach), light enough at the top for the ink clock; a design
  that wants a darker dusk keeps it below row 26;
- 16 to 48 frames at 120-200 ms, every loop seamless (a 48-frame loop takes about a minute
  to upload to a panel);
- the comfort rule: nothing blinks or changes brightness faster than twice a second at
  any pixel (MAX_HZ), and no pixel goes on, off and on again (each change at least 12
  in luma) in under 0.5 s. build() measures both on the written scenes, after the
  240-colour palette fit, and reports them: blink_report() and flicker_report(). The
  second is the library's flicker.py rule, so a design that passes build() passes it;
- falling and drifting things (petals, powder, rain, seeds) drawn with drift_frames():
  sub-pixel places and soft weights, so each pixel a particle crosses brightens once
  and fades once, and spacing_problems() refuses a loop in which a pixel is lit again
  too soon after it went dark;
- no text, brands or logos anywhere: signs carry marks, not letters.

What the kit offers, beyond paint_kit (M, C, Plane, Version, glow, flicker, spaced, emit):
- put, rect, sprite, line, smoothstep, phase: painting helpers; make_ramp() and
  hexof() for a design's own material and for a ramp's colour at a step;
- the sp_ ramps (below) and the light colours SUN and SUN_TINT;
- sky(): a sky painted from stops into the backdrop, with an optional sun glow;
- glide() and bob(): whole-pixel offsets per frame for a boat, a kite, a lamb, eased and
  held so a thing rests between moves; checked against MAX_HZ;
- ripple_rows(): a water surface's slow glints, one per pixel a loop;
- drift_frames(), spacing_problems(), lay(): the drifting particle and its spacing rule;
- still_and_moving(), over(), press(): composed frames into a version's layers;
- text_contrast(), blink_report(), flicker_report(): the checks build() runs;
- build(slug, paint, meta, n, speed_ms): paint the face and the art version, write them,
  and check them all;
- finish(problems, code): call last with build()'s results; exits 1 when a check failed, so
  regenerate.py reports the design as failed;
- key_frames(), seam_view(), panel_view(), crop_view(), review(): 8x zooms of key frames,
  the loop's seam, the 1x/2x panel view and a close-up of a moving part.

Ramps (shadow .. full light, 11 steps; soft daylight sits at about step 5-7):
sp_leaf (fresh leaves, hedges), sp_grass (meadow and banks), sp_blossom (cherry and
apple blossom), sp_rose (deeper pinks: tulips, buds, painted eggs), sp_daffodil
(daffodils, primroses, yellow paint), sp_sky (sky blues for a reflection, a painted
shutter, glass), sp_water (a blue-green river or pond), sp_wood (warm wood: boats,
fences, tables), sp_bark (dark trunks and branches), sp_stone (warm grey stone:
bridges, walls), sp_soil (earth and pots), sp_wool (fleece and linen). A design adds
a ramp only for a material the kit lacks, prefixed sp_ and named for the design.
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
from night_kit import rgb, hexc, mix, contrast, lum  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, glow, flicker, Version,  # noqa: E402,F401
                       finish, in_calm, near_calm, emit, spaced, register_ramps)

# The comfort rule: no pixel brightens and dims faster than this.
MAX_HZ = 2.0
# The single-flicker rule (flicker.py): a pixel that goes on, off and on again, each change
# at least FLICKER_DELTA in luma (0-255), in under FLICKER_SECONDS.
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
# No more than this share of the panel may jump 20 L* in one step (a flash).
FLASH_SHARE = 0.05
# The clock and date must have at least this contrast on every series sky (pixoo check's
# own floor is 2:1; the series asks for more, as the panel's text is thin).
MIN_TEXT_CONTRAST = 3.0


def put(v, x, y, p, plane=None):
    """Set pixel (x, y) of a version's scene (or of `plane`) to p, where the version leaves it
    free and it is on the panel; anywhere else it is skipped."""
    if v.free(x, y) and 0 <= x < N and 0 <= y < N:
        (plane or v.base).put(x, y, p)


def rect(v, x0, y0, x1, y1, p, plane=None):
    """Fill x0..x1, y0..y1 (inclusive) with p, where the version leaves it free."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(v, x, y, p, plane)


def sprite(v, x0, y0, rows, legend, plane=None):
    """Paint a character grid at (x0, y0): each character in `legend` is that pixel;
    any other character (a '.' or a space) leaves the pixel as it is."""
    pl = plane or v.base
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                pl.put(x0 + i, y0 + j, legend[ch])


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


def phase(k, n, cycles=1, offset=0.0):
    """Where frame k is in a motion that repeats `cycles` times a loop of n frames: 0..1."""
    return (cycles * k / n + offset) % 1.0


def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from shadow to full light.
    Give four or five: a deep shadow, the shade, the material in soft daylight, its lit
    side, its brightest. Keep the series' look: shadows cool and soft (never black),
    light a little warm."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


def hexof(ramp, step):
    """The colour of `ramp` at `step` (rounded, clamped): for composing frames in flat colours."""
    return ramp_colour(ramp, step)


# Clock in deep navy ink, date in deep plum: the same on every design in the series.
TEXT = ('#16234A', '#6A1A44')

# ---- ramps: shadow .. full light, 11 steps

paint_kit.register_ramps({
    # fresh leaves and hedges: blue-green in shadow, yellow-green where the sun is
    'sp_leaf':     make_ramp(['#0E2218', '#24482A', '#4E8034', '#8EBE4A', '#D6F08A']),
    # meadow grass and river banks, a little softer and paler than leaves
    'sp_grass':    make_ramp(['#1A3024', '#3A5E36', '#6A9A4A', '#A6CC6A', '#E0F2A8']),
    # cherry and apple blossom: mauve in shadow, pale pink, almost white in the sun
    'sp_blossom':  make_ramp(['#5C3450', '#A0607E', '#DC98B0', '#F6C8D6', '#FFF4F6']),
    # deeper pinks and reds: tulips, buds, painted eggs, a scarf
    'sp_rose':     make_ramp(['#3A1028', '#7A1E40', '#C23C5C', '#EE7088', '#FFC0C8']),
    # daffodils and primroses
    'sp_daffodil': make_ramp(['#4A3A10', '#9A7414', '#E6B422', '#FFDC4A', '#FFF6B4']),
    # sky blues, for what holds the sky: a reflection, glass, painted shutters
    'sp_sky':      make_ramp(['#2A4466', '#4A74A0', '#7EAAD6', '#B4D4EE', '#EEF6FC']),
    # a blue-green river or pond
    'sp_water':    make_ramp(['#0C2830', '#1E4E56', '#3A7C80', '#74B0AC', '#C4E6DC']),
    # warm wood: boats, fences, tables, window boxes
    'sp_wood':     make_ramp(['#24140E', '#523020', '#8A5634', '#C08A54', '#EAC48C']),
    # dark trunks and branches: plum-brown, a grey sheen where lit
    'sp_bark':     make_ramp(['#140C12', '#2C1C22', '#4A3436', '#74605A', '#A6968A']),
    # warm grey stone: bridges, dry-stone walls, steps
    'sp_stone':    make_ramp(['#2A282E', '#545058', '#8A8486', '#BCB4AC', '#ECE4D8']),
    # earth and terracotta pots
    'sp_soil':     make_ramp(['#1E120E', '#432A1E', '#74482E', '#AA6E44', '#D8A06C']),
    # fleece, linen, a white coat in daylight
    'sp_wool':     make_ramp(['#4A4650', '#7E7A80', '#B4AEAA', '#E2DCD2', '#FFFCF4']),
})

# Fixed colours that give light rather than take it: the sun's disc and the warm tint
# its low light adds (an evening piece adds SUN_TINT to v.tints where it falls).
SUN = ['#FFFCEC', '#FFF0C0', '#FFDC8C', '#FFC070']
SUN_TINT = '#5A3A10'

# ---- skies, top to bottom as (row, colour) stops

# A soft blue morning: a clear mid blue at the top paling to a hazy, faintly warm horizon.
SKY_MORNING = [(0, '#86B8E4'), (12, '#98C6EA'), (26, '#B6D8F0'), (40, '#D6E8F0'), (63, '#EEF0E6')]
# Midday: a deeper, cleaner blue, still pale at the horizon.
SKY_MIDDAY = [(0, '#6EA8E0'), (12, '#82B6E6'), (26, '#A4CCEE'), (40, '#C8E2F4'), (63, '#E4F0F6')]
# Early dusk: pastel lavender at the top (light enough for the ink clock), rose, then a
# warm peach where the low sun is.
SKY_DUSK = [(0, '#A8A6D6'), (12, '#B8AAD6'), (26, '#D0B0CC'), (38, '#ECB8B0'), (50, '#FCCB98'),
            (63, '#FFDE9E')]
SKIES = {'SKY_MORNING': SKY_MORNING, 'SKY_MIDDAY': SKY_MIDDAY, 'SKY_DUSK': SKY_DUSK}


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), write and check both
    (verify, pixoo check, the night checks), then the series' own: the text's contrast on
    every series sky, how fast each pixel blinks (blink_report) and the single-flicker
    rule (flicker_report). Returns (path, problems, code); problems lists every finding.
    background: under everything (default: the morning sky's top). keep: colours to keep
    exact in the 240-colour fit."""
    bg = background or {"gradient": [SKY_MORNING[0][1], SKY_MORNING[2][1]]}
    path, problems, code = paint_kit.build(slug, paint, meta, text, bg, n=n, speed_ms=speed_ms, keep=keep)
    found = []
    for name, (cl, dt) in text_contrast(text=text).items():
        if min(cl, dt) < MIN_TEXT_CONTRAST:
            found.append(f'text on {name}: {min(cl, dt):.1f}:1, under {MIN_TEXT_CONTRAST:g}:1')
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        f = os.path.join(DESIGNS, slug, rel)
        if not os.path.exists(f):
            continue
        with open(f) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        r = blink_report(sc, fr)
        where = f" at {r['where']}" if r['where'] else ''
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz{where}, {r['over']} px over {MAX_HZ:g} Hz; "
              f"biggest step {100 * r['step']:.1f}% of the panel changes ({r['step_at']}->"
              f"{(r['step_at'] + 1) % len(fr)}), {100 * r['flash']:.1f}% jumps 20 L*")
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
    print('spring checks:', found or 'clean')
    return path, problems + found, code


# ---- the sky

def sky(v, stops=SKY_MORNING, x0=0, x1=N - 1, y0=0, y1=N - 1, glow_at=None):
    """Paint the sky into the backdrop from (row, colour) stops, with glow_at (x, y, radius,
    colour) a soft patch of light where the sun is (kept as a gradient, no hard disc;
    paint a disc over it with SUN if the sun shows). Returns nothing."""
    for y in range(y0, y1 + 1):
        base = stops_colour(stops, y)
        for x in range(x0, x1 + 1):
            c = base
            if glow_at:
                gx, gy, gr, gc = glow_at
                d = math.hypot(x - gx, (y - gy) * 1.4)
                if d < gr:
                    c = mix(c, gc, 0.7 * (1 - d / gr) ** 1.6)
            v.back.put(x, y, C(c))


def sky_colour(stops, y):
    """The sky's colour at row y (for a reflection or a haze)."""
    return stops_colour(stops, y)


# ---- slow motion: whole-pixel offsets, checked against the comfort rule

def _check_hz(cycles, n, speed_ms, what):
    if speed_ms is None:
        return
    hz = cycles / (n * speed_ms / 1000.0)
    if hz > MAX_HZ + 1e-9:
        raise ValueError(f'{what}: {cycles:g} cycles in {n} frames at {speed_ms} ms is {hz:.2f} Hz, '
                         f'over the series limit of {MAX_HZ:g} Hz')


def glide(n, amp=1, cycles=1, offset=0.0, speed_ms=None):
    """A slow drift there and back in whole pixels, per frame: 0 at rest, out to `amp` and
    back, `cycles` times a loop, eased so it rests at each end (a boat on a mooring, a
    kite in the wind, a goldfish's turn). Given speed_ms it refuses more than MAX_HZ."""
    _check_hz(cycles, n, speed_ms, 'glide')
    return [int(math.floor(amp * 0.5 * (1 - math.cos(2 * math.pi * phase(k, n, cycles, offset))) + 0.5))
            for k in range(n)]


def bob(n, amp=1, cycles=1, offset=0.0, speed_ms=None):
    """A rise and dip in whole rows: the same curve as glide(), for up and down (a lamb's
    bounce, a boat on a swell). Positive is down."""
    _check_hz(cycles, n, speed_ms, 'bob')
    return glide(n, amp, cycles, offset)


def ripple_rows(n, rows, colour_at, glint_at, period, seed=3, density=0.45, length=(2, 4), keep=None):
    """A water surface's slow glints: for each row y in `rows` (a list of (y, x0, x1)), short
    dashes of glint_at(x, y) over colour_at(x, y) that drift down the surface one `period`
    of rows a loop (a current coming toward the viewer). Each pixel is lit once a loop at
    most, so it never blinks. Returns n frames of {(x, y): colour} for every water pixel.
    period: rows between ripples (bigger nearer the viewer reads as perspective; give a
    callable period(y) for that). keep(x, y): where water shows (behind a boat it does not)."""
    rnd = random.Random(seed)
    dash = {}
    for (y, x0, x1) in rows:
        x = x0 + rnd.randint(0, 3)
        while x <= x1:
            ln = rnd.randint(*length)
            if rnd.random() < density:
                for i in range(ln):
                    dash[(x + i, y)] = True
            x += ln + rnd.randint(1, 3)
    out = [dict() for _ in range(n)]
    for (y, x0, x1) in rows:
        per = period(y) if callable(period) else period
        for x in range(x0, x1 + 1):
            if keep and not keep(x, y):
                continue
            base = colour_at(x, y)
            lit = dash.get((x, y), False)
            # where this pixel sits in the ripple's cycle, offset by its own place on the river
            off = (y / per + 0.37 * noise(x // 3, y, seed)) % 1.0
            for k in range(n):
                u = (k / n - off) % 1.0
                w = 1.0 - abs(u - 0.5) * 4 if 0.25 < u < 0.75 else 0.0     # one soft bump a loop
                out[k][(x, y)] = mix(base, glint_at(x, y), 0.85 * w) if lit and w > 0.34 else base
    return out


# ---- the drifting particle: petals, powder, rain, seeds

def cover(c, o, size):
    """How much of pixel column (or row) o a thing centred at c, `size` across, covers (0..1)."""
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def particle_path(start, x, y, legs, colour, edge=None, size=(1.8, 1.0), fade=2, sway=None):
    """One particle for drift_frames(): it appears at frame `start` at (x, y) and moves along
    `legs`, a list of (frames, dx, dy) moved each frame of that leg (fall, then float...),
    a leg with dx = dy = 0 a hold. It fades in over its first `fade` frames and out over its
    last, holding still while it does (a petal leaving a blossom; a petal sinking). sway
    (amp, period in frames) rocks it side to side as it falls. colour: its full colour;
    edge: the colour a half-covered pixel takes, laid over what is behind (default colour)."""
    return dict(start=start, x=x, y=y, legs=legs, colour=colour, edge=edge or colour,
                size=size, fade=fade, sway=sway)


def _places(p):
    """A particle's centre at each frame of its life. A leg is (frames, dx, dy) or
    (frames, dx, dy, sway): sway rocks it side to side on that leg; by default a leg sways
    when it moves faster than 0.3 px a frame (falling), not when it floats or holds."""
    pts = []
    x, y = p['x'], p['y']
    i = 0
    for leg in p['legs']:
        frames, dx, dy = leg[:3]
        swaying = leg[3] if len(leg) > 3 else math.hypot(dx, dy) > 0.3
        for _ in range(frames):
            sx = 0.0
            if p['sway'] and swaying:
                amp, per = p['sway']
                sx = amp * math.sin(2 * math.pi * i / per)
            pts.append((x + sx, y))
            x, y = x + dx, y + dy
            i += 1
    return pts


def drift_frames(particles, n, keep=None):
    """Particles (particle_path()) drawn at sub-pixel places over a loop of n frames: each
    covers a small box (its size). A pixel it covers by at least 0.6 of the most a pixel
    can be covered is printed in its own colour, by at least 0.2 in its half level (edge
    colour laid over what is behind): two levels only, so it keeps its hue on any ground
    and never fades through grey. The levels come from each pixel's own cover, not from
    how the particle's other pixels compare, so a particle moving in a straight line
    brightens a pixel once and dims it once. While it fades in and out only its middle pixel shows, at half and then full.
    A life longer than the loop wraps round it, so the same particle may show twice in a
    frame, at different places. keep(x, y): where it may show (hidden behind a trunk; on
    the face, not beside the clock). Returns (frames, lit): n frames of
    {(x, y): (level, colour, edge)}, and lit {(x, y): {frame: level}} for spacing_problems()."""
    out = [dict() for _ in range(n)]
    lit = {}
    for p in particles:
        pts = _places(p)
        life = len(pts)
        sw, sh = p['size']
        fade = max(1, p['fade'])
        for i, (cx, cy) in enumerate(pts):
            env = min(1.0, (i + 1) / (fade + 1), (life - i) / (fade + 1))
            m = min(max(i, fade), life - 1 - fade)
            if env < 1.0:
                cx, cy = pts[max(0, m)]        # hold still while fading
            k = (p['start'] + i) % n
            cells = {}
            for ox in range(math.floor(cx - sw / 2), math.floor(cx + sw / 2) + 1):
                for oy in range(math.floor(cy - sh / 2), math.floor(cy + sh / 2) + 1):
                    w = cover(cx, ox, sw) * cover(cy, oy, sh)
                    if w > 0:
                        cells[(ox, oy)] = w
            if not cells:
                continue
            top = max(cells.values())
            most = min(1.0, sw) * min(1.0, sh)
            for q, w in cells.items():
                if env < 1.0:
                    level = (1.0 if env >= 0.66 else 0.5) if w == top else 0.0
                else:
                    a = w / most
                    level = 1.0 if a >= 0.6 else 0.5 if a >= 0.2 else 0.0
                if not level or not (0 <= q[0] < N and 0 <= q[1] < N) or (keep and not keep(*q)):
                    continue
                if level > out[k].get(q, (0, None, None))[0]:
                    out[k][q] = (level, p['colour'], p['edge'])
                    lit.setdefault(q, {})[k] = max(level, lit.get(q, {}).get(k, 0))
    return out, lit


def spacing_problems(lit, n, gap=4):
    """The spacing rule for drifting particles: each pixel's lit frames, round the loop, must
    form runs that rise and fall once (no full, half, full inside a run), with at least
    `gap` dark frames between one run and the next. Returns [(pixel, what)] that break it:
    an empty list is a loop where every pixel brightens once and fades once per visit.
    With 200 ms frames a gap of 3 keeps any on-off-on to 0.6 s or more; 4 is the series'
    default, which leaves room for the palette fit."""
    bad = []
    for q, frames in lit.items():
        if len(frames) >= n:
            continue                         # lit every frame: it never goes dark
        # start at a dark frame so runs do not split at the seam
        dark = next(k for k in range(n) if k not in frames)
        order = [(dark + j) % n for j in range(n)]
        runs, cur, gaps, since = [], [], [], 0
        for k in order:
            if k in frames:
                if not cur and runs:
                    gaps.append(since)
                cur.append(frames[k])
                since = 0
            else:
                if cur:
                    runs.append(cur)
                    cur = []
                since += 1
        if cur:
            runs.append(cur)
        if len(runs) > 1:
            gaps.append(since + next(i for i, k in enumerate(order) if k in frames))
        for r in runs:
            peak = r.index(max(r))
            rises = all(r[i] <= r[i + 1] for i in range(peak))
            falls = all(r[i] >= r[i + 1] for i in range(peak, len(r) - 1))
            if not (rises and falls):
                bad.append((q, f'lit {r}: it dims and brightens again within one visit'))
                break
        if len(runs) > 1 and min(gaps) < gap:
            bad.append((q, f'lit again {min(gaps)} frames after it went dark (needs {gap})'))
    return bad


def _luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def lay(frame, drift, edge_mix=0.6, behind=None):
    """Composite one frame of drift_frames() onto a composed frame {(x, y): colour}: a full
    pixel is the particle's colour, a half one its edge colour laid `edge_mix` over what is
    behind. A half pixel always sits between what is behind and the full colour in
    brightness (where the edge colour would not, on a ground paler than it, it is the two
    mixed half and half), so a pixel never dips before it brightens: that dip and rise is
    a flicker. behind(x, y): the colour where the frame has none (the sky in the
    backdrop); without it a half pixel there is left out. Returns a new frame."""
    f = dict(frame)
    for q, (level, colour, edge) in drift.items():
        under = f.get(q) or (behind(*q) if behind else None)
        if level >= 1.0:
            f[q] = colour
        elif under:
            c = mix(under, edge, edge_mix)
            lo, hi = sorted((_luma(under), _luma(colour)))
            if not lo - 1 <= _luma(c) <= hi + 1:
                c = mix(under, colour, 0.5)
            f[q] = c
    return f


# ---- composed frames into layers

def still_and_moving(frames):
    """Split frames ({(x, y): colour} each) into what never changes and what does: a dict
    to paint as the still picture and n frames of only the changing pixels."""
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def over(*layers):
    """Stack lists of frames (the first at the back): n frames of the topmost colour a pixel."""
    n = len(layers[0])
    out = []
    for k in range(n):
        f = {}
        for L in layers:
            f.update(L[k])
        out.append(f)
    return out


def press(v, frames, name='motion', role='anim', plane=None):
    """Print a composed picture into a version: frames, n of {(x, y): '#rrggbb'} in painter's
    order already flattened. Pixels the same in every frame go into the still scene (or
    `plane`) as fixed colours; the ones that change go into one layer `name` with `role`.
    On the face nothing is printed in the clock's space, and it refuses a changing pixel
    beside it (paint_kit.near_calm), which would move next to the clock."""
    still, moving = still_and_moving(frames)
    for (x, y), c in still.items():
        put(v, x, y, C(c), plane)
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    if any(moving):
        v.anim(name, moving, role=role, lit=False)
    return still, moving


# ---- checks

def text_contrast(skies=None, text=TEXT, rows=(4, 25)):
    """The clock's and the date's lowest contrast with each sky's rows behind them (rows 4-25,
    where the text sits): {name: (clock, date)}. Prints them too."""
    skies = skies or SKIES
    out = {}
    for name, stops in skies.items():
        cs = [stops_colour(stops, y) for y in range(rows[0], rows[1] + 1)]
        cl = min(contrast(rgb(text[0]), rgb(c)) for c in cs)
        dt = min(contrast(rgb(text[1]), rgb(c)) for c in cs)
        out[name] = (cl, dt)
        print(f'text on {name}: clock {text[0]} {cl:.1f}:1, date {text[1]} {dt:.1f}:1')
    return out


def lightness(frames):
    """Each frame's CIE L* (0 black .. 100 white), as an array n x 64 x 64."""
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def _peaks(seq, swing):
    """The frames at which a looping series peaks: a peak counts when it rises and falls at
    least `swing`."""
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
    'over' (pixels over MAX_HZ), 'flash' (the biggest share of the panel whose lightness
    jumps 20 L* or more in one step), 'step' and 'step_at' (the biggest share of the panel
    that changes at all in one step, k meaning k -> k+1), 'diffs' (each step's summed colour
    difference, the last the seam)}. A pixel's rate is one over the shortest time between
    two of its peaks of `swing` L*, or one a loop when it peaks once. Movement counts."""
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
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    big = int(np.argmax(changes))
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > MAX_HZ + 1e-9).sum()), 'flash': max(jumps),
            'step': changes[big], 'step_at': big, 'diffs': diffs}


def flicker_report(scene, frames=None, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The single-flicker rule, as the library's flicker.py measures it: every pixel whose
    luma (0.299 R + 0.587 G + 0.114 B) goes on, off and on again, each change at least
    `delta`, in under `seconds`, round the loop. Returns {(x, y): its shortest such cycle
    in seconds}; empty is a pass."""
    fr = frames if frames is not None else render_frames(dict(scene, device_text=[]))
    dt = scene.get('speed_ms', 150) / 1000.0
    lum_ = [0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in fr]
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


# ---- review: what the panel shows, larger and at its own size

def _frames(slug, version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, slug, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    ImageDraw.Draw(im).text((x, y), text, fill=(200, 200, 200))


def key_frames(slug, keys, version='face', scale=8, name=None, frames=None):
    """The listed frames of a version side by side at `scale` (8: a panel pixel is 8 px),
    each numbered, as keys-<version>.png (or `name`) in the design's folder."""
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


def panel_view(slug, frame=0, name='panel.png'):
    """The face and the art version at the panel's own size and at 2x, side by side on a dark
    ground, as panel.png: how the picture reads from across a room."""
    face, art = _frames(slug, 'face'), _frames(slug, 'art')
    ims = [face[frame % len(face)], art[frame % len(art)]]
    w = 2 * (N + 16) + 2 * (2 * N + 16) + 16
    sheet = Image.new('RGB', (w, 2 * N + 40), (24, 24, 24))
    x = 16
    for scale in (1, 2):
        for im in ims:
            sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, 24))
            x += N * scale + 16
    _label(sheet, '1x face, art   2x face, art', 16, 4)
    out = os.path.join(DESIGNS, slug, name)
    sheet.save(out)
    return out


def crop_view(slug, box, frames, version='face', scale=8, name=None):
    """A part of a version (box: x0, y0, x1, y1 inclusive) over the listed frames at `scale`,
    side by side: petals falling or a boat gliding, too small to follow in the full zooms.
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


def review(slug, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15), scale=8):
    """Write the review images: 8x zooms of the key frames of each version, the seams, and
    the 1x/2x panel view. Returns their paths."""
    out = [key_frames(slug, face_keys, 'face', scale), key_frames(slug, art_keys, 'art', scale),
           seam_view(slug, 'face', scale), seam_view(slug, 'art', scale), panel_view(slug)]
    print('review:', ', '.join(out))
    return out
