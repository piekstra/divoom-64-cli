"""Wild Places: what the series' designs share, so its natural wonders read as one set.

A Sunday series from 2027-04-04: granite towers lit red at sunrise over a glacial lake
(Patagonia), sandstone pillars rising through mist, limestone islands in a bay, dead trees
on a white clay pan under orange dunes, a geyser beside steaming rainbow pools, and a
mile-wide waterfall with a rainbow in its spray. Each is a real place drawn from its shapes
and its light, never from a photograph: grand and luminous, with one clear light source,
atmospheric depth in layers (near, middle, far, sky) and the place's signature shape
readable at 1x in one glance. Calm: few things move, and by little (mist drifting, water
falling, a bird gliding, light warming).

Pictures are composed as flat colours, frame by frame, and pressed into a version
(press()): the pixels the same in every frame go into the still scene, the ones that change
into one moving layer. hexof() gives a ramp's colour at a step, so a design paints with the
series' materials (the wp_ ramps) and lights them its own way. A design may also paint in
materials with paint_kit (M, C, Plane, glow) where that suits it.

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the date
at y 18, centred, so x 12-52, y 4-24 holds only the sky (or one even, dark part of the
place, as Slot Canyon's shaded wall), running off the panel's edges with no box. Shapes stay below row 26 or in the side columns (x 0-10, 54-63), and nothing moves
within a pixel of the clock's space (paint_kit.near_calm: x 10-54, rows 0-27): press()
refuses it. Where a place's shape rises high (towers, pillars, falls), the face scales or
places it so it stays clear of the clock and still reads as itself. The art version paints
the whole panel and should feel complete.

Every design in the series:
- clock in deep ink blue and date in deep aubergine (TEXT) on the light skies:
  text_contrast() checks the pair on all three (SKY_SUNRISE, SKY_DAY, SKY_DUSK) and build()
  refuses one under MIN_TEXT_CONTRAST (4.5:1) on any of them. A design whose sky has stops
  of its own passes them as skies= to build(), which checks those instead; one whose clock
  sits on its own dark background passes that background the same way, with its own pale
  pair as text=. Any other dark part of the sky stays below row 26;
- its sky from those three, or stops of its own;
- 16 to 48 frames at 120-250 ms, every loop seamless (a 48-frame loop takes about a minute
  to upload to a panel);
- the comfort rule: nothing blinks or changes brightness faster than twice a second at any
  pixel (MAX_HZ), no full-panel flash (FLASH_SHARE), and no pixel goes on, off and on again
  (each change at least 12 in luma) in under 0.5 s. build() measures all three on the
  written scenes, after the 240-colour palette fit: blink_report() and flicker_report(),
  the second being the library's flicker.py rule, so a design that passes build() passes it;
- motion built from the kit's flicker-safe pieces, each of which changes a pixel once a pass:
  swell() for light that warms and settles, mist() / steam() / veil() for mist and steam
  that rise and fade once per pixel, streaks() for falling water that moves along its own
  line, reflection() for still water with a slow ripple, ripple_rows() for glints spaced a
  loop apart, glider() for a bird at sub-pixel places, and drift_frames() for spray and
  particles with the spacing rule;
- no people in close-up, no signs, no text, no brands: wildlife and small figures belong
  where they would be, small and natural.

What the kit offers, beyond paint_kit (M, C, Plane, Version, glow, emit):
- put, rect, sprite, line, smoothstep, phase, make_ramp, hexof, shade: painting helpers
  (shade() mixes between a ramp's steps for smooth light); vnoise() for soft patches of
  texture and peaks() for a range's skyline;
- the wp_ ramps (below);
- sky(), sky_colour(): a sky from stops into the backdrop, with an optional sun glow, and
  its colour at a row;
- aerial() and Depth: atmospheric depth, a colour pushed into the haze by how far off it is;
- bump(), swell(): a slow bump of light once a loop (alpenglow warming, a sunbeam);
- veil_alpha(), mist(), steam(), lay_veil(), veil(): soft layers whose every pixel thickens
  and thins once a loop, laid over a composed frame;
- streaks(): falling water, foam or rain running along their own lines, refused when a
  pixel would relight too soon;
- reflection(): a mirror of what stands above a waterline, softened, with a slow ripple;
- ripple_rows(): a water surface's slow glints, one per pixel a loop;
- glider(), orbit(): a small shape (a condor, a gull) drawn at sub-pixel places along a path;
- glide(), bob(): whole-pixel offsets for a boat or a junk, eased, checked against MAX_HZ;
- drift_frames(), particle_path(), spacing_problems(), lay(): drifting particles (spray,
  seeds, ash) and their spacing rule;
- still_and_moving(), over(), press(): composed frames into a version's layers;
- text_contrast(), panel_contrast(), blink_report(), flicker_report(): the checks build() runs;
- build(slug, paint, meta, n, speed_ms): paint the face and the art version, write them,
  and check them all;
- finish(problems, code): call last with build()'s results; exits 1 when a check failed, so
  regenerate.py reports the design as failed;
- key_frames(), seam_view(), panel_view(), crop_view(), review(): 8x zooms of key frames,
  the loop's seam, the 1x/2x panel view and a close-up of a moving part.

Ramps (shadow .. full light, 11 steps; a lit surface in the series' clear light sits at about
step 6-8, its shade at 2-4): wp_granite (cool grey rock, blue in shadow, warm where lit),
wp_snow (snow and firn), wp_ice (glacier ice, blue in its depths), wp_glacial (milky
turquoise glacial water), wp_deepwater (a deep lake or sea), wp_sandstone (red-gold
sandstone pillars and cliffs), wp_sand (desert sand and dunes), wp_clay (a white clay pan),
wp_jungle (wet tropical greens), wp_forest (pine and beech greens), wp_scrub (dry grass and
steppe scrub), wp_mist (mist and spray, cool white), wp_sky (sky blues for glass and
reflections), wp_bark (dead and living wood), wp_alpenglow (rock in the first or last sun:
mix it over a lit face by how warm the light is). A design adds a ramp only for a material the
kit lacks, prefixed wp_ and named for the design, with make_ramp() and register_ramps().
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
from landkit import noise, smooth, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, glow, Version,  # noqa: E402,F401
                       finish, in_calm, near_calm, emit, spaced, register_ramps)

# The comfort rule: no pixel brightens and dims faster than this.
MAX_HZ = 2.0
# The single-flicker rule (flicker.py): a pixel that goes on, off and on again, each change
# at least FLICKER_DELTA in luma (0-255), in under FLICKER_SECONDS.
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
# No more than this share of the panel may jump 20 L* in one step (a flash).
FLASH_SHARE = 0.05
# The clock and date must have at least this contrast on every series sky.
MIN_TEXT_CONTRAST = 4.5


# ---- painting helpers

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


def phase(k, n, cycles=1, offset=0.0):
    """Where frame k is in a motion that repeats `cycles` times a loop of n frames: 0..1."""
    return (cycles * k / n + offset) % 1.0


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


def hexof(ramp, step):
    """The colour of `ramp` at `step` (rounded, clamped): for composing frames in flat colours."""
    return ramp_colour(ramp, step)


def shade(ramp, step):
    """The colour of `ramp` at a fractional step, mixed between its two nearest colours rather
    than rounded: for smooth light (a swell of alpenglow) that should not jump a whole step."""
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


def peaks(x, crest):
    """The top row of a mountain range at column x: crest is a list of (x, row, half-width)
    peaks, each a sharp triangle, the range's top the highest of them (lowest row)."""
    best = None
    for (px, py, hw) in crest:
        r = py + abs(x + 0.5 - px) * (1.0 / max(0.3, hw)) * 2.0
        best = r if best is None else min(best, r)
    return best


def _luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


# Clock in deep ink blue, date in deep aubergine: the same on every design in the series.
TEXT = ('#0E1A3C', '#3E1634')

# ---- ramps: shadow .. full light, 11 steps

paint_kit.register_ramps({
    # granite: blue-grey in shadow, cool grey in daylight, a warm pale where the sun is
    'wp_granite':   make_ramp(['#141A2A', '#2E3850', '#5A6478', '#9A9A9E', '#D8D0C4']),
    # snow and firn: blue in shadow, white in the sun
    'wp_snow':      make_ramp(['#46587E', '#7E96BE', '#B8CCE6', '#E6EEF8', '#FFFFFF']),
    # glacier ice: deep blue in its crevasses, pale aqua at its surface
    'wp_ice':       make_ramp(['#163A5E', '#2E6A96', '#62A2C8', '#A6D6E8', '#E4F6FA']),
    # milky turquoise glacial water
    'wp_glacial':   make_ramp(['#0A3440', '#11606C', '#1E9498', '#5CC6BE', '#B4ECE0']),
    # a deep lake or sea: navy in the depths, blue-green near the surface
    'wp_deepwater': make_ramp(['#06142A', '#0E2C4C', '#1E5674', '#3E8496', '#8EC2C6']),
    # red-gold sandstone: pillars, cliffs, canyons
    'wp_sandstone': make_ramp(['#2C1410', '#5E2A1C', '#9A5030', '#D08A52', '#F4C890']),
    # desert sand and dunes: rust in shadow, apricot in the sun
    'wp_sand':      make_ramp(['#3A140E', '#7A2E18', '#C25A26', '#EC9246', '#FFD49A']),
    # a white clay pan, cracked
    'wp_clay':      make_ramp(['#5A4E4A', '#948680', '#C8BCB0', '#EAE2D6', '#FFFCF4']),
    # wet tropical greens
    'wp_jungle':    make_ramp(['#062018', '#0E3E26', '#1E6A34', '#4E9C40', '#A6D670']),
    # pine and southern beech greens, cooler and darker
    'wp_forest':    make_ramp(['#0A1A1A', '#183428', '#2E5236', '#5A7E46', '#A0B46E']),
    # dry grass and steppe scrub
    'wp_scrub':     make_ramp(['#2A2418', '#4E4226', '#7E6C3A', '#B49E5C', '#E2D69A']),
    # mist and spray: cool white
    'wp_mist':      make_ramp(['#6E7A8A', '#98A4B2', '#C2CCD6', '#E2E8EE', '#FAFCFE']),
    # sky blues, for what holds the sky: glass, a reflection
    'wp_sky':       make_ramp(['#22406A', '#4472A4', '#7AA6D2', '#B2D0EA', '#EEF6FC']),
    # wood, living and dead: dark brown-grey to silvered
    'wp_bark':      make_ramp(['#0E0A0A', '#2A1E1A', '#4E3C32', '#7E6C5E', '#B8AA9A']),
    # rock in the first or last sun (alpenglow): rust in its creases, red-orange, a peach crest
    'wp_alpenglow': make_ramp(['#3A1620', '#7A2A2A', '#C24A32', '#F07A44', '#FFC08C']),
})

# The sun's disc and the low sun's warm light.
SUN = ['#FFFCEC', '#FFF0C0', '#FFDC8C', '#FFC070']
ALPENGLOW = '#FF6A3A'      # the first sun on high rock: a red-orange laid over a lit face

# ---- skies, top to bottom as (row, colour) stops

# A clean dawn: a clear pale blue at the top through a soft lilac to peach and gold at the
# horizon. Light enough behind the clock and date (rows 4-25) for the dark text.
SKY_SUNRISE = [(0, '#8AAAD8'), (10, '#9CB2DA'), (22, '#B8B6D6'), (32, '#E2BCC0'), (42, '#F8CDA6'),
               (52, '#FFE0A8'), (63, '#FFEDC4')]
# A pale day sky: clear blue paling to a hazy horizon.
SKY_DAY = [(0, '#7EB0E2'), (12, '#94BEE8'), (26, '#B4D2F0'), (40, '#D4E6F4'), (63, '#EEF4F2')]
# Dusk: lavender over rose over a low amber, light enough at the top for the ink clock.
SKY_DUSK = [(0, '#A29ED4'), (12, '#B4A4D2'), (26, '#CEACC6'), (38, '#EAB0A6'), (50, '#F8BE86'),
            (63, '#FFD08C')]
SKIES = {'SKY_SUNRISE': SKY_SUNRISE, 'SKY_DAY': SKY_DAY, 'SKY_DUSK': SKY_DUSK}


def sky(v, stops=SKY_SUNRISE, x0=0, x1=N - 1, y0=0, y1=N - 1, glow_at=None):
    """Paint the sky into the backdrop from (row, colour) stops, with glow_at (x, y, radius,
    colour) a soft patch of light where the sun is (kept as a gradient, no hard disc)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v.back.put(x, y, C(sky_at(stops, x, y, glow_at)))


def sky_at(stops, x, y, glow_at=None):
    """The sky's colour at (x, y), with the sun's glow if given: for haze and reflections."""
    c = stops_colour(stops, y)
    if glow_at:
        gx, gy, gr, gc = glow_at
        d = math.hypot(x - gx, (y - gy) * 1.4)
        if d < gr:
            c = mix(c, gc, 0.7 * (1 - d / gr) ** 1.6)
    return c


def sky_colour(stops, y):
    """The sky's colour at row y (for a reflection or a haze)."""
    return stops_colour(stops, y)


# ---- atmospheric depth

def aerial(c, distance, haze, density=1.0):
    """A colour seen through `distance` of air (0 at hand, 1 at the far range): pushed toward
    the haze colour (usually the sky at the horizon) by 1 - exp(-1.6 * density * distance),
    so the near layer keeps its colour, the middle one softens and the far one nearly
    melts into the sky. A design gives each layer its distance."""
    t = 1.0 - math.exp(-1.6 * density * max(0.0, distance))
    return mix(c, haze, t)


class Depth:
    """A scene's air: the haze colour and density, and the distance at each layer, so every
    layer of a picture is hazed the same way. depth.at(c, layer) or depth(c, distance)."""

    def __init__(self, haze, density=1.0, layers=None):
        self.haze = haze
        self.density = density
        self.layers = dict(layers or {})

    def __call__(self, c, distance):
        return aerial(c, distance, self.haze, self.density)

    def at(self, c, layer):
        return aerial(c, self.layers[layer], self.haze, self.density)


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
    (alpenglow warming over high rock, a sunbeam brightening, a sky lightening). offset
    shifts it per pixel, so the warmth sweeps across (down a tower, across a valley): it
    is still one rise and one fall at each pixel, and so it never blinks. width < 1 holds it
    settled for the rest of the loop; ease rounds its foot so it starts and ends softly."""
    b = bump(k / n - offset, width)
    return smoothstep(b) if ease else b


# ---- mist and steam: every pixel rises and fades once a loop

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


def veil(n, cells, base_at, colour, alpha_at, phase_at, width=0.7):
    """A soft layer over a still ground: veil_alpha() laid over base_at(x, y). Returns n frames
    of {(x, y): colour} for every cell (still ones too: press() sorts them)."""
    al = veil_alpha(n, cells, alpha_at, phase_at, width)
    base = {(x, y): base_at(x, y) for (x, y) in cells}
    return [lay_veil(base, al[k], colour) for k in range(n)]


def mist(n, cells, alpha_at, wavelength=12.0, drift=1, seed=5, width=0.7):
    """Mist drifting sideways: veil_alpha() with a phase that runs along x (`drift` +1 rightward,
    -1 leftward), one `wavelength` of pixels a loop, broken up by noise so it drifts as wisps,
    not bars. Keep alpha_at low (0.2-0.5) and fading at the band's edges. Returns alpha frames
    for lay_veil()."""
    def ph(x, y):
        return -drift * x / wavelength + 0.35 * smooth(y * 7.0 + x * 0.6, seed, 5.0) + 0.15 * noise(x // 3, y, seed)
    return veil_alpha(n, cells, alpha_at, ph, width)


def steam(n, cells, alpha_at, wavelength=10.0, seed=7, width=0.6):
    """Steam rising: veil_alpha() with a phase that runs up the rows one `wavelength` a loop,
    wavering sideways with noise. Give alpha_at a fade with height so it thins as it rises.
    Returns alpha frames for lay_veil()."""
    def ph(x, y):
        return y / wavelength + 0.3 * smooth(x * 5.0 + y * 0.3, seed, 4.0)
    return veil_alpha(n, cells, alpha_at, ph, width)


# ---- falling water

def streaks(n, paths, base_at, light, period=8, length=3.0, cycles=1, seed=11, strength=1.0,
            speed_ms=None):
    """Falling water, foam or rain moving along its own line. paths: lists of (x, y), each
    from top to bottom (a column of a fall, a slanting rivulet). Along each path a bright
    streak `length` pixels long recurs every `period` pixels and slides down it `cycles`
    periods a loop, at sub-pixel places with soft ends, so each pixel brightens once and
    fades once as a streak passes. light: the streak's colour (or light(x, y)); base_at:
    the water between. strength (or strength(x, y)) scales it. Each path starts at its own
    offset. Given speed_ms it refuses a loop where a pixel would relight in under
    FLICKER_SECONDS (n * speed_ms / cycles); the streaks also need a period no shorter
    than length + 2. Returns n frames of {(x, y): colour}."""
    if period < length + 2:
        raise ValueError(f'streaks: period {period} is too short for length {length}')
    if speed_ms is not None:
        relight = n * speed_ms / 1000.0 / cycles
        if relight < FLICKER_SECONDS + 0.1:
            raise ValueError(f'streaks: a pixel relights every {relight:.2f} s, under {FLICKER_SECONDS + 0.1:.1f} s')
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for path in paths:
        off = rnd.random() * period
        for i, (x, y) in enumerate(path):
            base = base_at(x, y)
            lc = light(x, y) if callable(light) else light
            s = strength(x, y) if callable(strength) else strength
            for k in range(n):
                head = (off + cycles * period * k / n) % period      # where a streak's head is
                d = (head - i) % period                              # how far behind the head
                w = 0.0
                if d < length:
                    w = smoothstep(min(1.0, d * 2.0) * min(1.0, (length - d) / 1.2))
                out[k][(x, y)] = mix(base, lc, s * w)
    return out


# ---- water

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


def ripple_rows(n, rows, colour_at, glint_at, period, seed=3, density=0.45, length=(2, 4), keep=None):
    """A water surface's slow glints: for each row y in `rows` (a list of (y, x0, x1)), short
    dashes of glint_at(x, y) over colour_at(x, y) that drift down the surface one `period`
    of rows a loop. Each pixel is lit once a loop at most, so it never blinks. Returns n
    frames of {(x, y): colour} for every water pixel. period may be a callable period(y)
    (bigger nearer the viewer reads as perspective). keep(x, y): where water shows."""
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
            off = (y / per + 0.37 * noise(x // 3, y, seed)) % 1.0
            for k in range(n):
                u = (k / n - off) % 1.0
                w = 1.0 - abs(u - 0.5) * 4 if 0.25 < u < 0.75 else 0.0     # one soft bump a loop
                out[k][(x, y)] = mix(base, glint_at(x, y), 0.85 * w) if lit and w > 0.34 else base
    return out


# ---- a gliding bird and other small moving shapes

def orbit(n, cx, cy, rx, ry, cycles=1, offset=0.0, tilt=0.0):
    """Sub-pixel centres round a slow ellipse, once a loop (a condor circling on a thermal):
    n (x, y). tilt (radians) leans the ellipse."""
    out = []
    for k in range(n):
        a = 2 * math.pi * (cycles * k / n + offset)
        dx, dy = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + dx * math.cos(tilt) - dy * math.sin(tilt), cy + dx * math.sin(tilt) + dy * math.cos(tilt)))
    return out


def glider(n, shape, path, colour, behind_at, keep=None, levels=4, sub=4, snap_y=True):
    """A small shape drawn at sub-pixel places, frame by frame: a bird gliding, a distant boat.
    shape: rows of characters centred on the path's point, each character in colour (a dict
    char -> colour) a solid cell; path: n (x, y) centres (orbit() or your own). Each pixel
    takes its cover by the shape (sampled sub x sub, rounded to `levels` levels) of the
    shape's colour over behind_at(x, y), so a slow move dims one edge pixel and brightens
    the next. snap_y (default) keeps it on whole rows, moving at sub-pixel places only
    sideways: a thin shape such as a bird's wings stays crisp instead of smearing over two
    rows; it steps a row where its top row's centre crosses a half-row, so centre a small
    orbit (ry under 1) where it crosses just one: cy = 9.5 for a shape of an odd number of
    rows, cy = 9.0 for an even number. Then it steps once each way a loop. keep(x, y): where it may show.
    Returns n frames of {(x, y): colour}."""
    h, w = len(shape), max(len(r) for r in shape)
    cells = [(i - (w - 1) / 2, j - (h - 1) / 2, colour[ch]) for j, r in enumerate(shape)
             for i, ch in enumerate(r) if ch in colour]
    out = []
    for (px, py) in path:
        if snap_y:
            py = math.floor(py - (h - 1) / 2 + 0.5) + (h - 1) / 2     # its rows on whole pixel rows
        cover = {}
        for (cx, cy, col) in cells:
            for sy in range(sub):
                for sx in range(sub):
                    fx = px + cx - 0.5 + (sx + 0.5) / sub
                    fy = py + cy - 0.5 + (sy + 0.5) / sub
                    q = (math.floor(fx + 0.5), math.floor(fy + 0.5))
                    acc = cover.setdefault(q, {})
                    acc[col] = acc.get(col, 0) + 1.0 / (sub * sub)
        f = {}
        for q, acc in cover.items():
            if not (0 <= q[0] < N and 0 <= q[1] < N) or (keep and not keep(*q)):
                continue
            tot = min(1.0, sum(acc.values()))
            a = round(tot * levels) / levels
            if a <= 0:
                continue
            col = max(acc, key=acc.get)
            f[q] = mix(behind_at(*q), col, a)
        out.append(f)
    return out


def glide(n, amp=1, cycles=1, offset=0.0, speed_ms=None):
    """A slow drift there and back in whole pixels, per frame: 0 at rest, out to `amp` and
    back, `cycles` times a loop, eased so it rests at each end (a boat at anchor, a junk on
    the swell). Given speed_ms it refuses more than MAX_HZ."""
    _check_hz(cycles, n, speed_ms, 'glide')
    return [int(math.floor(amp * 0.5 * (1 - math.cos(2 * math.pi * phase(k, n, cycles, offset))) + 0.5))
            for k in range(n)]


def bob(n, amp=1, cycles=1, offset=0.0, speed_ms=None):
    """A rise and dip in whole rows: the same curve as glide(), positive down."""
    _check_hz(cycles, n, speed_ms, 'bob')
    return glide(n, amp, cycles, offset)


def _check_hz(cycles, n, speed_ms, what):
    if speed_ms is None:
        return
    hz = cycles / (n * speed_ms / 1000.0)
    if hz > MAX_HZ + 1e-9:
        raise ValueError(f'{what}: {cycles:g} cycles in {n} frames at {speed_ms} ms is {hz:.2f} Hz, '
                         f'over the series limit of {MAX_HZ:g} Hz')


# ---- drifting particles: spray, seeds, ash

def cover(c, o, size):
    """How much of pixel column (or row) o a thing centred at c, `size` across, covers (0..1)."""
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def particle_path(start, x, y, legs, colour, edge=None, size=(1.8, 1.0), fade=2, sway=None):
    """One particle for drift_frames(): it appears at frame `start` at (x, y) and moves along
    `legs`, a list of (frames, dx, dy) moved each frame of that leg, a leg with dx = dy = 0 a
    hold. It fades in over its first `fade` frames and out over its last, holding still while
    it does. sway (amp, period in frames) rocks it side to side as it falls. colour: its full
    colour; edge: the colour a half-covered pixel takes, laid over what is behind."""
    return dict(start=start, x=x, y=y, legs=legs, colour=colour, edge=edge or colour,
                size=size, fade=fade, sway=sway)


def _places(p):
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
    """Particles (particle_path()) drawn at sub-pixel places over a loop of n frames, in two
    levels (full and half) from each pixel's own cover, so a particle moving in a straight
    line brightens a pixel once and dims it once. A life longer than the loop wraps round it.
    keep(x, y): where it may show. Returns (frames, lit): n frames of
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
                cx, cy = pts[max(0, m)]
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
    form runs that rise and fall once, with at least `gap` dark frames between one run and the
    next. Returns [(pixel, what)] that break it; empty is a pass."""
    bad = []
    for q, frames in lit.items():
        if len(frames) >= n:
            continue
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
            if not (all(r[i] <= r[i + 1] for i in range(peak)) and
                    all(r[i] >= r[i + 1] for i in range(peak, len(r) - 1))):
                bad.append((q, f'lit {r}: it dims and brightens again within one visit'))
                break
        if len(runs) > 1 and min(gaps) < gap:
            bad.append((q, f'lit again {min(gaps)} frames after it went dark (needs {gap})'))
    return bad


def lay(frame, drift, edge_mix=0.6, behind=None):
    """Composite one frame of drift_frames() onto a composed frame: a full pixel is the
    particle's colour, a half one its edge colour laid `edge_mix` over what is behind, kept
    between the two in brightness so it never dips before it brightens. behind(x, y): the
    colour where the frame has none. Returns a new frame."""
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
    """Split frames ({(x, y): colour} each) into what never changes and what does."""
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
    order already flattened. Pixels the same in every frame go into the still scene as fixed
    colours; the ones that change go into one layer `name`. On the face nothing is printed in
    the clock's space, and it refuses a changing pixel beside it (paint_kit.near_calm)."""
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
    """The clock's and the date's lowest contrast with each sky's rows behind them (rows 4-25):
    {name: (clock, date)}. Prints them too."""
    skies = skies or SKIES
    out = {}
    for name, stops in skies.items():
        cs = [stops_colour(stops, y) for y in range(rows[0], rows[1] + 1)]
        cl = min(contrast(rgb(text[0]), rgb(c)) for c in cs)
        dt = min(contrast(rgb(text[1]), rgb(c)) for c in cs)
        out[name] = (cl, dt)
        print(f'text on {name}: clock {text[0]} {cl:.1f}:1, date {text[1]} {dt:.1f}:1')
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


def flicker_report(scene, frames=None, delta=FLICKER_DELTA, seconds=FLICKER_SECONDS):
    """The single-flicker rule, as the library's flicker.py measures it: every pixel whose luma
    goes on, off and on again, each change at least `delta`, in under `seconds`, round the
    loop. Returns {(x, y): its shortest such cycle in seconds}; empty is a pass."""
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


def build(slug, paint, meta, n=20, speed_ms=200, text=TEXT, background=None, keep=(),
          skies=None):
    """Paint the face and the art version with paint(version), write and check both (verify,
    pixoo check, the night checks), then the series' own: the text's contrast on every series
    sky (or on skies, when given) and on the panel as drawn, how fast each pixel blinks and
    the biggest one-step change (blink_report), the flash share, and the single-flicker rule
    (flicker_report). Returns (path, problems, code);
    problems lists every finding. background: under everything (default: the sunrise sky's
    top). keep: colours to keep exact in the 240-colour fit.
    skies: {name: stops}, checked for text contrast instead of the series skies. A design
    with its own sky, or whose clock sits on another background, passes those stops."""
    bg = background or {"gradient": [SKY_SUNRISE[0][1], SKY_SUNRISE[2][1]]}
    path, problems, code = paint_kit.build(slug, paint, meta, text, bg, n=n, speed_ms=speed_ms, keep=keep)
    found = []
    for name, (cl, dt) in text_contrast(skies, text=text).items():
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
    print('wild checks:', found or 'clean')
    return path, problems + found, code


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


def review(slug, face_keys=(0, 5, 10, 15), art_keys=(0, 5, 10, 15), scale=8):
    """Write the review images: 8x zooms of the key frames of each version, the seams, and the
    1x/2x panel view. Returns their paths."""
    out = [key_frames(slug, face_keys, 'face', scale), key_frames(slug, art_keys, 'art', scale),
           seam_view(slug, 'face', scale), seam_view(slug, 'art', scale), panel_view(slug)]
    print('review:', ', '.join(out))
    return out
