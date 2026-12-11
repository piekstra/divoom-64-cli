"""Music I: Late Night Radio: what the series' designs share, so ten pictures read as one set.

One music genre a night, each drawn as the place that music lives, late, and lit by the
music's own light: a synthwave highway at dusk, a smoky jazz club, a blues porch, a record
player by a rainy window, a record shop, a disco floor, a radio booth's ON AIR light over
the city, a piano bar, an empty pastel mall, a karaoke booth. Each shows its genre's
setting, era, instruments and lighting in a second, has one clear subject and one small
story in the loop (a record turns, a bass sways, a car drives on), and loops seamlessly.

Light. Every picture is lit by what plays the music or glows beside it, in two families:
- warm: a lamp, a spotlight, a stage, candlelight (LAMP, SPOT; tints LAMPLIGHT, SPOTLIGHT);
- neon: magenta, cyan and violet first, with pink, red and amber for signs (NEON, TINT).
Neon may hum slowly (hum()); it never sputters or dies, which reads as a fault.

Pictures are painted in materials (paint_kit.py), as Winter Nights, Film and Games are: a
pixel names a ramp (a material's colours from shadow to full light), the step it sits at in
the room's own dim light, and how squarely it faces the light. A light adds ramp steps (a
lamp, a spotlight, light()), and a tint adds a colour on top (lamplight's amber, a neon
sign's magenta). A light whose strength changes from frame to frame makes the pixels it
changes into the `light` layer, so it never counts as movement next to the clock. Fixed
colours, C('#rrggbb'), give light rather than take it: a sky, a sun, a tube, a bulb.

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the date
at y 18, centred, so x 12-52, y 4-24 holds only the calm dark: the top of a sky or of a
wall, the same in every design (SKY_TOP: every sky and WALL starts with it). Run that dark
off the panel's edges: a hard-edged dark shape round the clock reads as a caption box. A
lamp, a speaker or a palm may sit in the corners beside it; nothing there moves within a
pixel of the clock's space (the kit's helpers keep out of it on the face). The art version
paints that space too and should feel complete.

Layers, bottom first: the backdrop (sky or wall; bg, may fill the clock's space), the
still picture (bg), the pixels the light changes (light: a humming tube, a breathing
lamp, a spotlight's pool), then each moving thing (anim: a record, a dancer, smoke, rain;
a scrolling backdrop is an anim with role 'bg').

Every design in the series:
- clock in lamp white and date in orchid (TEXT), on the calm dark;
- 16 frames (at most 20) at 120-200 ms, every loop seamless (the seam step diff no bigger
  than the others);
- nothing blinks or changes brightness faster than twice a second at any pixel, and no
  flash of the whole panel: build() measures every pixel of both versions and fails a
  design that does (blink check);
- its sky from SKY_NIGHT, SKY_DUSK or SKY_EVENING, or its wall from WALL;
- genre, never franchise: no real musician, band, album cover, label, logo, instrument
  maker's badge, car model or station; signs carry only generic words (OPEN, BAR, ON AIR,
  RECORDS); people small, plain and dignified, often in silhouette.

What is here:
- TEXT; ramps (wood, brass, vinyl, chrome, wall, brick, velvet, leather, cloth, three
  skins, asphalt, glass, ivory, lacquer); NEON, TINT; LAMP, SPOT, LAMPLIGHT, SPOTLIGHT;
  skies SKY_TOP, SKY_NIGHT, SKY_DUSK, SKY_EVENING, WALL;
- painting: put(), fill(), rows(), backdrop(), sky(), halo(), smoothstep();
- light: light() (a warm or coloured glow on the materials round it), hum() (a tube's
  slow breath), neon() (a tube shape and its halo, as a light layer), cone() and
  spotlight() (a beam in the air and its light on what it reaches);
- motion: phase(), twinkle(), scroll() (a seamless wrap-round scroll), still_and_moving(),
  meteor() (a shooting star once a loop), strokes() (anti-aliased lines that glide as they
  move) and palm() (a palm silhouette at any size, drawn with them);
- checking: blink_report() (each pixel's fastest blink, and the biggest share of the panel
  that jumps in one step), which build() runs on the face and the art version;
- build(slug, paint, meta, n, speed_ms): paint both versions, write and check them.
"""
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import NightBuilder, color_sprite, fit_palette, rgb, hexc, mix, contrast, lum  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, glow, flicker, Version,  # noqa: E402,F401
                       in_calm, near_calm, emit, spaced, register_ramps)

# Clock in lamp white, date in orchid: the same on every design in the series. Both read on
# the calm dark (17.7 and 10.4 to 1), on a lamp-lit wall (#3A2418: 13.3, 7.9) and in a
# neon haze (#5A1A6A: 10.8, 6.4): warm enough for a club, cool enough for a neon sign.
TEXT = ('#FFF3EA', '#E9A6FF')

# Nothing may blink faster than this at any pixel (Hz), and no step may jump this share of
# the panel at once (a flash).
BLINK_LIMIT_HZ = 2.0
FLASH_SHARE = 0.25

# ---- ramps: shadow .. full light, 11 steps; a late room's own dim light sits at about step 2-3

paint_kit.register_ramps({
    # wood: a walnut bar, a guitar's back, record bins, a porch, a radio cabinet
    'wood':     ['#0C0706', '#160D0A', '#20130E', '#2B1A12', '#382217', '#4A2D1D', '#5E3A24', '#74492C',
                 '#8E5B36', '#AA6F42', '#C88850'],
    # brass: a saxophone, a trumpet's bell, a bar rail, lamp bases
    'brass':    ['#120B05', '#21160A', '#33220E', '#4A3313', '#644719', '#825E20', '#A27828', '#C49634',
                 '#E0B448', '#F4D274', '#FFF0B0'],
    # vinyl: a record, a piano's lacquer, a speaker's cloth: black with a cool sheen
    'vinyl':    ['#050508', '#09090E', '#0E0E15', '#14141D', '#1B1B26', '#252532', '#323242', '#444456',
                 '#5C5C70', '#7C7C92', '#A4A4BA'],
    # chrome: a microphone, a car's bumper, a mirror ball's frame, a tonearm
    'chrome':   ['#08080E', '#111320', '#1C1F30', '#2A2E44', '#3E4460', '#58607E', '#78809E', '#9CA4BE',
                 '#C2C8DA', '#E2E6F0', '#FFFFFF'],
    # walls and rooms
    'wall':     ['#08060C', '#0E0A14', '#15101C', '#1C1524', '#251B2E', '#30233A', '#3E2D48', '#503A58',
                 '#664A6A', '#7E5E7E', '#987494'],
    'brick':    ['#0E0708', '#190B0C', '#241010', '#301614', '#3E1C18', '#50251E', '#663026', '#7E3C2E',
                 '#984C38', '#B25E44', '#CA7252'],
    'velvet':   ['#0C0306', '#18050B', '#250811', '#330B17', '#420F1E', '#561428', '#6E1A33', '#88223F',
                 '#A42E4E', '#C03E60', '#DA5474'],
    'leather':  ['#0A0505', '#140A08', '#1E0F0C', '#2A1510', '#381C14', '#48241A', '#5C2E20', '#723A28',
                 '#8C4A32', '#A65C3E', '#C0704C'],
    'asphalt':  ['#06060C', '#0B0B14', '#11111C', '#171726', '#1E1E30', '#28283C', '#34344A', '#42425A',
                 '#54546C', '#6A6A82', '#82829A'],
    'glass':    ['#080C14', '#0E141E', '#141C28', '#1C2634', '#263242', '#324052', '#425266', '#56687C',
                 '#6E8296', '#8CA0B2', '#B0C2D0'],
    # ivory: piano keys, a record's label, paper sleeves, a lampshade
    'ivory':    ['#1A1814', '#2A2620', '#3C362E', '#504840', '#665C52', '#7E7366', '#988C7C', '#B2A694',
                 '#CCC0AC', '#E4DAC6', '#FAF2E0'],
    # lacquer: a cherry-red gloss (a guitar's body, a jukebox, a booth)
    'lacquer':  ['#100406', '#1E070B', '#2E0A10', '#400E16', '#54121C', '#6C1824', '#86202C', '#A22A36',
                 '#BE3844', '#D84C54', '#F06868'],
    # people: dark clothes, and three skins, drawn plainly
    'cloth':    ['#060609', '#0B0B10', '#111118', '#171720', '#1F1F2A', '#292936', '#353545', '#444456',
                 '#56566A', '#6C6C82', '#84849C'],
    'skin_deep': ['#0C0605', '#160C09', '#20120D', '#2B1811', '#361E15', '#45271B', '#563222', '#683E2A',
                  '#7E4E36', '#966042', '#AE7450'],
    'skin_warm': ['#120A08', '#1E110D', '#2B1913', '#3A2219', '#4A2D21', '#5E3A2B', '#744A37', '#8C5C45',
                  '#A67056', '#C08669', '#D89E7E'],
    'skin_fair': ['#160E0C', '#241814', '#34221C', '#462E26', '#5A3C32', '#704C40', '#885E50', '#A27262',
                  '#BC8876', '#D4A08C', '#ECBAA4'],
})
RAMPS = paint_kit.RAMPS

# ---- light: fixed colours that give light rather than take it

# A neon tube, brightest first: its white-hot core, the tube, its glow, the halo it throws
# on what is behind it, and the unlit glass (for a letter that is not part of the sign).
NEON = {
    'magenta': ['#FFE4FA', '#FF4CD2', '#C8209E', '#4E0E48', '#2E1630'],
    'cyan':    ['#E4FEFF', '#36E6FF', '#0C9CC8', '#0C3A4E', '#142A34'],
    'violet':  ['#F2E6FF', '#A874FF', '#6A34D4', '#2A1650', '#221A34'],
    'pink':    ['#FFE8F0', '#FF7AAE', '#D0406E', '#4C1428', '#301A24'],
    'red':     ['#FFE6E2', '#FF4650', '#CC1C32', '#4E0C16', '#301618'],
    'amber':   ['#FFF6DA', '#FFB83C', '#D47A16', '#4E2C0A', '#30241A'],
}
# The colour each light adds to the materials it falls on, at full strength.
TINT = {'magenta': '#C81C96', 'cyan': '#0C90C4', 'violet': '#6430CC', 'pink': '#C8406E',
        'red': '#C0182C', 'amber': '#C0680C', 'lamp': '#7A4A14', 'spot': '#8A7A5A'}
# A warm bulb (a table lamp, a porch light, a radio dial), bright .. dim.
LAMP = ['#FFF6DE', '#FFE6AA', '#FFD07A', '#F8B058', '#E08C3C', '#B4682C', '#7A4420']
# A stage spotlight: whiter than a lamp, bright .. dim.
SPOT = ['#FFFFF4', '#FFF8DC', '#FFEDB8', '#F6D894', '#DEB874', '#B48E58', '#7C6040']
LAMPLIGHT = TINT['lamp']    # the tint lamplight adds on a wall, a table, a face
SPOTLIGHT = TINT['spot']    # the tint a spotlight adds where its beam lands

# ---- skies and walls, top to bottom as (row, colour) stops

# The calm dark behind the clock: every sky and wall starts with these rows, so the clock
# and date sit on the same colour in every design of the series.
SKY_TOP = [(0, '#0A0716'), (12, '#100A22'), (26, '#1A1034')]
# Night over a city: the dark deepens to a violet glow low down.
SKY_NIGHT = SKY_TOP + [(40, '#261848'), (52, '#331F58'), (63, '#3E2866')]
# Neon dusk: violet, then magenta, to a hot pink and coral where the sun went down.
SKY_DUSK = SKY_TOP + [(29, '#2A1450'), (33, '#4A1A66'), (36, '#7A2276'), (39, '#B8307E'), (44, '#E8527E'),
                      (63, '#FF946C')]
# A softer evening: the blue hour going rose and amber at the horizon (a porch, a rooftop).
SKY_EVENING = SKY_TOP + [(34, '#2A2458'), (44, '#54386C'), (54, '#9A586E'), (63, '#D8886A')]
# A room's wall in shadow, under the same top: plum dark going a little warmer low down.
WALL = SKY_TOP + [(40, '#1E1430'), (63, '#24182E')]
BACKGROUND = {"gradient": [SKY_TOP[0][1], SKY_TOP[-1][1]]}


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), write and check both
    (verify, pixoo check, the night checks), then measure how fast every pixel blinks.
    Returns (path, problems, code): problems lists every finding, blinks included.
    keep: colours that must stay exact when the picture is fitted to its 240 colours."""
    path, problems, code = paint_kit.build(slug, paint, meta, text, background or BACKGROUND, n=n,
                                           speed_ms=speed_ms, keep=keep)
    blinks = []
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        f = os.path.join(DESIGNS, slug, rel)
        if not os.path.exists(f):
            continue
        with open(f) as fh:
            sc = json.load(fh)
        r = blink_report(sc)
        where = f" at {r['where']}" if r['where'] else ''
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz{where}, "
              f"{r['over']} px over {BLINK_LIMIT_HZ:g} Hz; biggest jump {100 * r['flash']:.1f}% of the panel")
        if r['over']:
            blinks.append(f"{name}: {r['over']} px blink faster than {BLINK_LIMIT_HZ:g} Hz, "
                          f"fastest {r['fastest_hz']:.2f} Hz{where}")
        if r['flash'] > FLASH_SHARE:
            blinks.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
    print('blink check:', blinks or 'clean')
    return path, problems + blinks, code


# ---- painting the still picture

def put(v, x, y, p, plane=None):
    """Set pixel (x, y) of the scene (or of `plane`) to p, where the version leaves it free
    and it is on the panel; anywhere else it is skipped."""
    if v.free(x, y) and 0 <= x < N and 0 <= y < N:
        (plane or v.base).put(x, y, p)


def fill(v, x0, y0, x1, y1, p, plane=None):
    """Fill a rectangle (inclusive) with p, or with p(x, y)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(v, x, y, p(x, y) if callable(p) else p, plane)


def rows(v, x0, y0, grid, legend, plane=None):
    """Paint a character grid at (x0, y0): legend maps a character to M(...) or C(...); any
    other character ('.', ' ') leaves the pixel as it is. Use letters for steps: never a
    row of nine or more digits (the repository's personal-data scan refuses them)."""
    for j, row in enumerate(grid):
        for i, ch in enumerate(row):
            if ch in legend:
                put(v, x0 + i, y0 + j, legend[ch], plane)


def smoothstep(t):
    """0 at t <= 0, 1 at t >= 1, easing in and out between."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def backdrop(v, stops=WALL, x0=0, x1=N - 1, y0=0, y1=N - 1):
    """Paint a gradient of (row, colour) stops into the backdrop: a wall or a plain sky."""
    for y in range(y0, y1 + 1):
        c = C(stops_colour(stops, y))
        for x in range(x0, x1 + 1):
            v.back.put(x, y, c)


def sky(v, stops=SKY_NIGHT, x0=0, x1=N - 1, y0=0, y1=N - 1, stars=0, seed=7, ymax=40):
    """Paint a sky into the backdrop: the stops' gradient and `stars` dim still stars above
    row ymax (on the face none in or beside the clock's space). Returns the stars' places,
    for twinkle()."""
    backdrop(v, stops, x0, x1, y0, y1)
    rnd = random.Random(seed)
    placed = []
    tries = 0
    while len(placed) < stars and tries < stars * 60:
        tries += 1
        x, y = rnd.randint(x0, x1), rnd.randint(y0, min(y1, ymax))
        if not v.art and near_calm(x, y):
            continue
        if any(abs(x - a) < 4 and abs(y - b) < 3 for a, b in placed):
            continue
        placed.append((x, y))
        v.back.put(x, y, C(mix(stops_colour(stops, y), '#E8DEFF', 0.35 + 0.3 * rnd.random())))
    return placed


def halo(v, x0, y0, radius, colour, strength=0.5, squash=1.0, plane=None, calm=False):
    """A still soft glow round a light (a lamp, a sun, a sign), mixed into the fixed colours
    already painted round (x0, y0): `strength` at its centre, gone at `radius`. On the face it
    leaves the clock's space alone unless calm."""
    pl = plane or v.back
    for y in range(int(y0 - radius) - 1, int(y0 + radius) + 2):
        for x in range(int(x0 - radius) - 1, int(x0 + radius) + 2):
            d = math.hypot(x - x0, (y - y0) * squash)
            if d >= radius or not (0 <= x < N and 0 <= y < N):
                continue
            if not v.art and not calm and near_calm(x, y):
                continue
            p = pl.get(x, y)
            if p and p[0] == 'c':
                pl.put(x, y, C(mix(p[1], colour, strength * (1 - d / radius) ** 1.6)))


# ---- light

def light(v, x0, y0, radius, strength, tint=LAMPLIGHT, tint_share=0.18, levels=None, squash=1.15):
    """A glow on the materials round (x0, y0): up to `strength` ramp steps at its centre, gone
    at `radius`, with `tint` (a colour, or a NEON name) added on top, tint_share of the light.
    levels: its strength each frame (hum(), a lamp's breath; None: steady). On the face it
    never changes beside the clock."""
    hue = TINT.get(tint, tint)
    f = glow(x0, y0, radius, strength, squash=squash)

    def at(x, y, k):
        s = f(x, y, None)
        if s and levels is not None and k is not None:
            s *= levels[k]
        return s
    v.lights.append(at)
    if hue:
        v.tints.append((lambda x, y, k: min(0.7, tint_share * at(x, y, k)), hue))
    return at


def hum(n, depth=0.12, cycles=1, seed=0, speed_ms=150):
    """A neon tube's (or a lamp's) slow breath: its strength each frame, 1 at brightest and
    1 - depth at dimmest, `cycles` smooth breaths a loop with a faint second harmonic so two
    tubes with different seeds are not in step. It never drops near off: a sign that
    sputters or dies reads as a fault. Refuses a breath faster than twice a second."""
    assert cycles * 1000.0 / (n * speed_ms) <= BLINK_LIMIT_HZ, 'hums faster than 2 Hz'
    assert 0 <= depth <= 0.4, 'a hum deeper than 0.4 reads as a failing tube'
    out = []
    for k in range(n):
        u = k / n
        w = 0.5 + 0.38 * math.cos(2 * math.pi * (cycles * u + seed * 0.29)) \
            + 0.12 * math.cos(2 * math.pi * (2 * cycles * u + seed * 0.53))
        out.append(1 - depth * (1 - max(0.0, min(1.0, w))))
    return out


def under(v, x, y, k=0):
    """The colour of the still picture at (x, y) in frame k (black where nothing is painted)."""
    p = v.base.get(x, y) or v.back.get(x, y)
    return v.colour(p, x, y, k) if p else '#000000'


def neon(v, n, tubes, colour, levels=None, halo_strength=0.45, hot=(), unlit=()):
    """A neon tube shape: `tubes` its pixels, lit in NEON[colour], with a one-pixel glow mixed
    `halo_strength` strong into what is behind it. hot: pixels drawn white-hot (a bend, a
    letter's crossing); unlit: pixels drawn as dark glass. levels: its strength each frame
    (hum(); None: steady). Returns n frames for a `light` layer: v.anim(name, frames,
    role='light', lit=False). On the face keep tubes out of x 10-54, y 0-27."""
    core, tube, glow_, halo_c, dead = NEON[colour]
    tubes, unlit = set(tubes), set(unlit)
    if not v.art:
        assert not any(near_calm(*p) for p in tubes | unlit), 'a neon tube beside the clock'
    near = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    ring = {(x + dx, y + dy) for (x, y) in tubes for dx, dy in near} - tubes - unlit
    ring = {(x, y) for (x, y) in ring if v.free(x, y) and 0 <= x < N and 0 <= y < N
            and (v.art or not near_calm(x, y))}
    out = []
    for k in range(n):
        lv = levels[k] if levels else 1.0
        f = {}
        for (x, y) in ring:
            f[(x, y)] = mix(under(v, x, y, 0), mix(halo_c, glow_, 0.5), halo_strength * lv)
        for p in unlit:
            f[p] = dead
        for p in tubes:
            f[p] = core if p in hot else mix(glow_, tube, lv)
        out.append(f)
    return out


def cone(apex, foot_y, half_top, half_bottom, soft=1.5, lean=0.0):
    """A spotlight's beam: {(x, y): 0..1} from apex (x, y) down to row foot_y, `half_top` wide
    either side at the top and `half_bottom` at the foot, its edges soft over `soft` px and
    fading a little toward the foot. lean: px across per row (a beam slanting right)."""
    ax, ay = apex
    out = {}
    for y in range(max(0, int(ay)), min(N, int(foot_y) + 1)):
        t = (y - ay) / max(1, foot_y - ay)
        cx = ax + lean * (y - ay)
        hw = half_top + (half_bottom - half_top) * t
        for x in range(N):
            d = abs(x - cx) - hw
            s = 1.0 if d <= 0 else max(0.0, 1 - d / soft)
            if s > 0:
                out[(x, y)] = s * (1 - 0.35 * t)
    return out


def spotlight(v, cover, colour=SPOT[2], strength=0.35, steps=3.0, tint=SPOTLIGHT, levels=None):
    """Light what a cone() reaches: the beam in the air mixed `strength` into the backdrop
    wherever nothing stands in front of it, and the materials in it raised up to `steps`
    ramp steps with `tint` added on top. levels: its strength each frame (None: steady; a
    changing beam's air goes in the returned frames for a `light` layer, else it is painted
    still and the frames are empty). On the face it stays out of the clock's space."""
    hue = TINT.get(tint, tint)

    def share(x, y, k):
        if not v.art and near_calm(x, y):
            return 0.0
        s = cover.get((x, y), 0.0)
        return s * (levels[k] if (levels and k is not None) else 1.0)
    v.lights.append(lambda x, y, k: steps * share(x, y, k))
    v.tints.append((lambda x, y, k: 0.5 * share(x, y, k), hue))
    air = [(x, y) for (x, y) in cover if v.base.get(x, y) is None and v.back.get(x, y)
           and v.back.get(x, y)[0] == 'c' and (v.art or not near_calm(x, y))]
    out = [dict() for _ in range(v.n)]
    for (x, y) in air:
        b = v.back.get(x, y)[1]
        if levels is None:
            v.back.put(x, y, C(mix(b, colour, strength * cover[(x, y)])))
        else:
            for k in range(v.n):
                out[k][(x, y)] = mix(b, colour, strength * cover[(x, y)] * levels[k])
    return out


# ---- motion

def phase(k, n, cycles=1, offset=0.0):
    """Where frame k is in a motion that repeats `cycles` times a loop of n frames: 0..1."""
    return (cycles * k / n + offset) % 1.0


def twinkle(n, points, seed=11, colours=('#FFFFFF', '#E0D8FF', '#9C90D0'), period=1):
    """Stars that breathe: points [(x, y)], each brightening and dimming `period` times a
    loop (one is slow; keep period * 1000 / (n * speed_ms) under 2), out of step with each
    other. Returns n frames for a `light` layer."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for (x, y) in points:
        ph = rnd.random()
        for k in range(n):
            w = 0.5 + 0.5 * math.cos(2 * math.pi * (period * k / n + ph))
            out[k][(x, y)] = colours[0] if w > 0.75 else colours[1] if w > 0.35 else colours[2]
    return out


def scroll(n, px, size, velocity, area=None):
    """A tile of scenery `size` (w, h) px (its pixels px, from (0, 0)) repeated across the
    panel and moving `velocity` (dx, dy) px a frame (whole px), coming round again: dx * n
    must be a whole number of w and dy * n of h, so the loop is seamless. area (x0, y0, x1,
    y1): the part of the panel it shows in. Returns n frames: an anim with role 'bg'."""
    w, h = size
    dx, dy = velocity
    assert (dx * n) % w == 0 and (dy * n) % h == 0, f'{velocity} x {n} frames does not close the loop on {size}'
    x0, y0, x1, y1 = area or (0, 0, N - 1, N - 1)
    out = []
    for k in range(n):
        f = {}
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                c = px.get(((x - dx * k) % w, (y - dy * k) % h))
                if c:
                    f[(x, y)] = c
        out.append(f)
    return out


def still_and_moving(frames):
    """Split frames into what never changes ({(x, y): colour}, to paint into the still picture)
    and what does (n frames of the changing pixels only), so a big layer that moves in
    places costs only its moving pixels."""
    n = len(frames)
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    assert len(moving) == n
    return still, moving


def meteor(n, start, head, velocity, length=4, life=4, colours=('#FFFFFF', '#F4D8FF', '#B08CE0', '#5A3C8A')):
    """A shooting star once a loop: from frame `start` its head runs from `head` (x, y) at
    `velocity` (dx, dy) px a frame for `life` frames, a tail `length` px long fading behind
    it through colours. Returns n frames (an anim; on the face keep it out of the corners
    beside the clock: it is for the art version)."""
    out = [dict() for _ in range(n)]
    dx, dy = velocity
    sp = math.hypot(dx, dy)
    for i in range(life):
        f = out[(start + i) % n]
        hx, hy = head[0] + dx * i, head[1] + dy * i
        dim = 1 if i == life - 1 else 0          # its last frame a shade fainter, burning out
        for j in range(length + 1):
            x = int(round(hx - dx / sp * j))
            y = int(round(hy - dy / sp * j))
            c = colours[min(len(colours) - 1, int(j * len(colours) / (length + 1)) + dim)]
            if 0 <= x < N and 0 <= y < N and (x, y) not in f:
                f[(x, y)] = c
    return out


def strokes(segments, ss=4):
    """Anti-aliased strokes: segments [(x0, y0, x1, y1, r)], each a line r px either side of
    its centre, as {(x, y): coverage 0..1} measured on an ss x ss grid in each pixel. A
    shape drawn this way glides as it moves or grows instead of popping a pixel at a time."""
    if not segments:
        return {}
    S = np.array(segments, float)
    x0 = int(math.floor((np.minimum(S[:, 0], S[:, 2]) - S[:, 4]).min())) - 1
    x1 = int(math.ceil((np.maximum(S[:, 0], S[:, 2]) + S[:, 4]).max())) + 1
    y0 = int(math.floor((np.minimum(S[:, 1], S[:, 3]) - S[:, 4]).min())) - 1
    y1 = int(math.ceil((np.maximum(S[:, 1], S[:, 3]) + S[:, 4]).max())) + 1
    x0, y0, x1, y1 = max(x0, -2), max(y0, -2), min(x1, N + 1), min(y1, N + 1)
    if x1 < x0 or y1 < y0:
        return {}
    off = (np.arange(ss) + 0.5) / ss - 0.5
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    shape = gx.shape + (ss, ss)
    px = np.broadcast_to(gx[..., None, None] + off[None, None, None, :], shape).reshape(-1)
    py = np.broadcast_to(gy[..., None, None] + off[None, None, :, None], shape).reshape(-1)
    inside = np.zeros(px.shape, bool)
    for chunk in range(0, len(S), 64):
        seg = S[chunk:chunk + 64]
        ax, ay, bx, by, r = (seg[:, i][None, :] for i in range(5))
        dx, dy = bx - ax, by - ay
        ll = np.maximum(dx * dx + dy * dy, 1e-9)
        t = np.clip(((px[:, None] - ax) * dx + (py[:, None] - ay) * dy) / ll, 0, 1)
        qx, qy = ax + t * dx - px[:, None], ay + t * dy - py[:, None]
        inside |= ((qx * qx + qy * qy) <= r * r).any(axis=1)
    cov = inside.reshape(gy.shape[0], gy.shape[1], ss * ss).mean(axis=2)
    return {(int(gx[j, i]), int(gy[j, i])): float(cov[j, i])
            for j in range(cov.shape[0]) for i in range(cov.shape[1]) if cov[j, i] > 0}


# A palm's fronds: (angle in degrees from pointing right, counter-clockwise; length as a share
# of the palm's height; how hard it bends down): a starburst whose upper leaves arch over and
# whose side leaves hang.
FRONDS = [(204, 0.44, 1.5), (170, 0.54, 1.2), (134, 0.46, 1.1), (98, 0.32, 1.0), (58, 0.46, 1.1),
          (14, 0.54, 1.2), (-22, 0.44, 1.5)]


def palm(x, y, h, lean=0.2, fronds=FRONDS, spread=1.0, jitter=None):
    """A palm's silhouette standing at (x, y) (the foot of its trunk), `h` px tall, at any size
    and anti-aliased (strokes()): a trunk curving `lean` of its height sideways (negative: to
    the left), thicker at its foot, and a crown of fronds (FRONDS) arching out from its top,
    `spread` times as long, each tapering to its tip and widest where its leaflets hang.
    jitter: a random.Random to vary the fronds a little (keep it the same for a palm in every
    frame). Returns {(x, y): coverage 0..1}; for a lit edge along the crown's top use
    coverage minus the coverage of the pixel above."""
    segs = []
    tx, ty = x + lean * h, y - h
    n = max(3, int(h / 2))
    pts = [(x + lean * h * (t ** 1.6), y - h * t) for t in (i / n for i in range(n + 1))]
    for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
        segs.append((ax, ay, bx, by, max(0.42, h / 34.0) * (1.15 - 0.35 * i / n)))
    for (deg, share, bend) in fronds:
        a = math.radians(deg + (jitter.uniform(-6, 6) if jitter else 0))
        ln = h * share * spread * (jitter.uniform(0.92, 1.06) if jitter else 1.0)
        m = max(4, int(ln))
        prev = (tx, ty)
        for s in range(1, m + 1):
            u = s / m
            fx = tx + math.cos(a) * ln * u
            fy = ty - math.sin(a) * ln * u + bend * 0.5 * ln * u * u
            r = max(0.38, min(1.4, h / 26.0) * (1.0 - 0.6 * u) * (1.25 if 0.2 < u < 0.7 else 1.0))
            segs.append((prev[0], prev[1], fx, fy, r))
            prev = (fx, fy)
    segs.append((tx - 0.4, ty + 0.3, tx + 0.4, ty + 0.3, max(0.5, h / 24.0)))
    return strokes(segs)


# ---- checking

def lightness(frames):
    """Each frame's CIE L* (0 black .. 100 white), as an array n x 64 x 64."""
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def pixel_blinks(seq, swing=8.0):
    """The frames at which a pixel's lightness peaks, round its loop: a peak counts when it
    rises and falls at least `swing` L* (a change the eye sees as a blink)."""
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


def blink_report(scene, swing=8.0):
    """How fast the scene's pixels blink, its panel text left out: {'fastest_hz', 'where',
    'over' (pixels over BLINK_LIMIT_HZ), 'flash' (the biggest share of the panel whose
    lightness jumps 20 L* or more in one step), 'rates' (64 x 64 array of Hz)}. A pixel's rate
    is one over the shortest time between two of its peaks, or its peaks per loop when it has
    fewer than two."""
    fr = render_frames(dict(scene, device_text=[]))
    n = len(fr)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(fr)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = pixel_blinks(L[:, y, x], swing)
            if len(pk) >= 2:
                gaps = [b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]
                rates[y, x] = 1.0 / (min(gaps) * step)
            elif pk:
                rates[y, x] = 1.0 / (n * step)
    jumps = [float((np.abs(L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n)]
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > BLINK_LIMIT_HZ + 1e-9).sum()), 'flash': max(jumps), 'rates': rates}
