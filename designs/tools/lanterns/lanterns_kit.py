"""Lanterns and Hearts: what the series' designs share, so twelve February pictures read as one set.

The February holidays, one a weekday on the gallery: Lunar New Year (a lantern street, a
lion dance, red envelopes, a firecracker gate, the Year of the Goat), Groundhog Day, the
start of Ramadan, Mardi Gras and Valentine's Day. Every picture is lit the same way: warm
light against a deep dusk or night sky. Lanterns, candles, windows and streetlights glow
and fall on what is near them, and sway or breathe a little; nothing blinks.

Pictures are painted in materials (paint_kit.py), as Winter Nights and the Coffee Bar are: a
pixel names a ramp (a material's colours from shadow to full light), the step it sits at
in the evening's own dim light, and how squarely it faces the light. A light (a lantern,
a lit window, a candle) adds ramp steps; a tint adds a colour on top (a lantern's red-gold
on a wall, a window's gold on wet paving). A light whose strength or place changes from
frame to frame makes the pixels it changes into the `light` layer, so it never counts as
movement beside the clock.

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the date
at y 18, centred, so x 12-52, y 4-24 holds only the sky (or, indoors, a dark wall), and that
dark runs off the panel's edges rather than sitting in a box. Lanterns or a moon may hang
in the corners beside it, but nothing moves within a pixel of that space. The art version
paints that space too.

Every design in the series:
- clock in warm ivory and date in lantern gold (TEXT), the same on every design;
- 16 to 20 frames at 120-200 ms, every loop seamless;
- its sky from SKY_DUSK or SKY_NIGHT (or dusk_sky / night_sky with the horizon moved): the
  top 26 rows are the same in all of them, so the clock sits on the same colour;
- red silk, gilt, brass, paper and rose from the series' ramps; lantern light from
  LANTERN_TINT, window and candle light from WINDOW_TINT and CANDLE_TINT;
- nothing swings, breathes or flickers faster than 2 Hz (MAX_HZ): sway(), gust(), breath()
  and candle_light() refuse a speed over it when given speed_ms;
- lettering only as gold marks on red boards (signboard, couplet), never a character: a
  wrongly drawn character is worse than none.

What the kit offers, beyond paint_kit (M, C, Plane, Version, glow, flicker, spaced, emit):
- put, sprite, smoothstep: painting helpers;
- sky(): a sky painted from stops, with still stars kept away from the clock;
- Light: a lamp's light, a glow() for v.lights and the tint it casts, steady, flickering,
  breathing or moving with a swaying lantern; window_light() and candle_light() for the
  usual two;
- LANTERN_SIZES and lantern(): a round red silk lantern lit from inside, with gilt caps and
  a gold tassel, in five sizes from 'L' (9 px wide) to 'dot'; swinging_lantern() hangs one
  from a cord and swings it about the cord's top, and lantern_light() is the light it
  gives, moving with it;
- sway(), gust(), breath(): slow per-frame swings (a steady sway, or a gust that arrives,
  swings and dies away before the loop ends) and brightness, checked against MAX_HZ;
- cord(): a string sagging between two points, for a row of lanterns across a street or
  along an eave;
- signboard(), couplet(): red boards and paper strips with gold marks for lettering;
- build(slug, paint, meta, n, speed_ms): paint the face and the art version, write and check.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import NightBuilder, color_sprite, fit_palette, rgb, hexc, mix, contrast, lum  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, glow, flicker, Version,  # noqa: E402,F401
                       in_calm, near_calm, emit, spaced, register_ramps)

# Nothing in the series changes brightness faster than this (a breath, a sway, a flicker).
MAX_HZ = 2.0


def put(v, x, y, p, plane=None):
    """Set pixel (x, y) of a version's scene (or of `plane`) to p, where the version leaves it
    free and it is on the panel; anywhere else it is skipped."""
    if v.free(x, y) and 0 <= x < N and 0 <= y < N:
        (plane or v.base).put(x, y, p)


def sprite(v, x0, y0, rows, legend, plane=None):
    """Paint a character grid at (x0, y0): each character in `legend` is that pixel;
    any other character (a '.' or a space) leaves the pixel as it is."""
    pl = plane or v.base
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                pl.put(x0 + i, y0 + j, legend[ch])


def smoothstep(t):
    """0 at t <= 0, 1 at t >= 1, easing in and out between."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# Clock in warm ivory, date in lantern gold: the same on every design in the series.
TEXT = ('#FFF3E2', '#FFCB6B')

# ---- ramps: shadow .. full light

paint_kit.register_ramps({
    # red silk: lanterns and banners seen by the light falling on them (a lantern lit from
    # inside uses the fixed LANTERN colours instead)
    'silk':     ['#1C0508', '#2C080C', '#420C12', '#5A1018', '#76151E', '#941C24', '#B2242A', '#CC3230',
                 '#E2483A', '#F26448', '#FF8A5E'],
    # gilt: gold leaf on lettering, tassels, trims and caps
    'gilt':     ['#1E1206', '#33200A', '#4E330E', '#6C4A14', '#8E641A', '#B28224', '#D6A232', '#F0C044',
                 '#FFDA66', '#FFEC9E', '#FFF8D6'],
    # brass: lamps, trays, bells (the same colours as Winter Nights' brass)
    'brass':    ['#1A1208', '#2E200C', '#4A3410', '#6A4C16', '#90681E', '#B88A2A', '#DEAE40', '#FFD460',
                 '#FFE89A'],
    # paper: rice-paper screens and lanterns, envelopes' insides, letters
    'paper':    ['#1E1A16', '#2E2822', '#423930', '#5A4E40', '#766652', '#948066', '#B29C7E', '#CCB896',
                 '#E2D2B0', '#F2E6CA', '#FFF6E2'],
    # rose: Valentine's petals, ribbons and cards
    'rose':     ['#1E080E', '#300C16', '#461220', '#5E1A2C', '#7A2438', '#963046', '#B24058', '#CC546C',
                 '#E26C84', '#F28A9E', '#FFB0BE'],
    # lacquer: red-lacquered wood, pillars, shop fronts, doors
    'lacquer':  ['#140608', '#200A0C', '#300E10', '#421414', '#561A18', '#6C221C', '#842C22', '#9C382A',
                 '#B44834', '#CC5C40'],
    # teak: dark wood for shutters, frames, balconies and lattices
    'teak':     ['#0E0907', '#160E0A', '#20150F', '#2C1C14', '#3A2519', '#4A301F', '#5C3C26', '#704A2E',
                 '#875A37', '#A06C42'],
    # greybrick: the grey-blue brick of old town walls
    'greybrick': ['#0C0D14', '#13141D', '#1A1C27', '#232532', '#2D303E', '#393C4B', '#464959', '#555868',
                  '#666978', '#7A7C8A'],
    # stucco: warm plaster walls
    'stucco':   ['#120E10', '#1B1517', '#251D1E', '#302626', '#3D302E', '#4B3B37', '#5B4841', '#6D564C',
                 '#826658', '#987866', '#B08C76'],
    # tile: glazed roof tiles, blue-grey
    'tile':     ['#07080E', '#0C0E16', '#12151F', '#191D2A', '#212636', '#2B3143', '#363D51', '#434B60',
                 '#525A70', '#646C82'],
    # paving: a street's stone slabs, cool in shadow
    'paving':   ['#0C0B10', '#131118', '#1B1820', '#24202A', '#2E2934', '#3A333F', '#47404B', '#564D58',
                 '#665C66', '#7A6E76', '#908288'],
    # jade: green glaze and painted trim
    'jade':     ['#04100C', '#071812', '#0B2219', '#102E22', '#163C2C', '#1E4C37', '#285E44', '#337052',
                 '#408462', '#4E9874'],
    # ink: near-black for iron, a cat, silhouettes (use two or three steps, never one flat black)
    'ink':      ['#06060A', '#0B0B11', '#111119', '#181822', '#21212D', '#2B2B39', '#373747', '#454556',
                 '#55556A'],
})

# Fixed colours that give light rather than take it.
# A red silk lantern lit from inside, its hot core .. its darkest edge.
LANTERN = ['#FFD890', '#FFA858', '#FF7438', '#EE4A2E', '#C82C28', '#921C22', '#5E1220']
# Window light, a lamp behind paper or glass: bright .. dim.
WINDOW = ['#FFF4D2', '#FFE2A2', '#FFC970', '#F6A94A', '#DE8834', '#B2652A', '#7C4420']
FLAME = ['#FFFBE8', '#FFF0B0', '#FFD66A', '#FFAE3A', '#F2802A', '#C8521E']
TASSEL = ['#FFE07A', '#E6AA3C', '#A86E24', '#6A421A']      # a gold tassel, lit .. shadow
# The colour each kind of light adds where it falls (a tint).
LANTERN_TINT = '#6E200E'     # a red lantern's red-gold on walls and paving
WINDOW_TINT = '#5E3E12'      # a window's or shop's gold
CANDLE_TINT = '#6A4614'      # a candle's or brass lamp's amber

# Skies, top to bottom as (row, colour) stops. The top 26 rows are the same in every sky
# of the series, so the clock and date always sit on the same deep violet.
SKY_TOP = [(0, '#0A0822'), (12, '#120E30'), (26, '#1D1744')]
# Below the clock each sky runs from the shared violet to its horizon: (share of the way, colour).
_DUSK_LOW = [(0.3, '#33225C'), (0.6, '#6E3466'), (0.84, '#C05458'), (1.0, '#FF9A58')]
_NIGHT_LOW = [(0.5, '#241D50'), (1.0, '#30285E')]


def _low(stops, horizon):
    top = SKY_TOP[-1][0]
    horizon = max(top + 4, min(N - 1, horizon))
    out = [(top + max(1, int(round(t * (horizon - top)))), c) for t, c in stops]
    if horizon < N - 1:
        out.append((N - 1, stops[-1][1]))
    return out


def dusk_sky(horizon=N - 1):
    """The dusk sky's stops with its glow ending at row `horizon` (the street's end, a
    roofline, the sea): the shared violet behind the clock, then plum, rose and amber."""
    return SKY_TOP + _low(_DUSK_LOW, horizon)


def night_sky(horizon=N - 1):
    """The night sky's stops: the same violet behind the clock, a little lighter toward the
    horizon (a town's light on the haze)."""
    return SKY_TOP + _low(_NIGHT_LOW, horizon)


SKY_DUSK = dusk_sky()
SKY_NIGHT = night_sky()


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), then write and check both.
    background: the scene's own background under everything (default: the sky's top)."""
    bg = background or {"gradient": [SKY_TOP[0][1], SKY_TOP[-1][1]]}
    return paint_kit.build(slug, paint, meta, text, bg, n=n, speed_ms=speed_ms, keep=keep)


# ---- the sky

def sky(v, stops=SKY_DUSK, x0=0, x1=N - 1, y0=0, y1=N - 1, stars=0, seed=7, glow_at=None, star_y=34):
    """Paint the sky into the backdrop: the stops' gradient, `stars` dim still stars above
    row star_y (none near the clock on the face), and glow_at (x, y, radius, colour), a soft
    patch of light (the sun gone down, a town's glow) mixed in. Returns the stars' places."""
    rnd = random.Random(seed)
    for y in range(y0, y1 + 1):
        base = stops_colour(stops, y)
        for x in range(x0, x1 + 1):
            c = base
            if glow_at:
                gx, gy, gr, gc = glow_at
                d = math.hypot(x - gx, (y - gy) * 1.6)
                if d < gr:
                    c = mix(c, gc, 0.7 * (1 - d / gr) ** 1.6)
            v.back.put(x, y, C(c))
    placed = []
    tries = 0
    while len(placed) < stars and tries < stars * 40:
        tries += 1
        x, y = rnd.randint(x0, x1), rnd.randint(y0, min(y1, star_y))
        if not v.art and near_calm(x, y):
            continue
        if any(abs(x - a) < 3 and abs(y - b) < 3 for a, b in placed):
            continue
        placed.append((x, y))
        v.back.put(x, y, C(mix(stops_colour(stops, y), '#E8E0FF', 0.3 + 0.3 * rnd.random())))
    return placed


# ---- light

def _check_hz(cycles, n, speed_ms, what):
    """Refuse `cycles` swings or breaths a loop of n frames at speed_ms when that is faster
    than MAX_HZ."""
    if speed_ms is None:
        return
    hz = cycles / (n * speed_ms / 1000.0)
    if hz > MAX_HZ + 1e-9:
        raise ValueError(f'{what}: {cycles:g} cycles in {n} frames at {speed_ms} ms is {hz:.2f} Hz, '
                         f'over the series limit of {MAX_HZ} Hz')


def breath(n, depth=0.12, cycles=1, phase=0.0, speed_ms=None):
    """A slow breath of brightness, per frame: 1 +/- depth, `cycles` times a loop. Give
    speed_ms to have it refuse a breath faster than MAX_HZ."""
    _check_hz(cycles, n, speed_ms, 'breath')

    def f(k):
        return 1.0 + depth * math.sin(2 * math.pi * (cycles * k / n + phase))
    return f


class Light:
    """A light a thing gives: a glow() for v.lights (ramp steps on the materials round it) and
    the tint it casts (a colour added on top), kept off the thing itself (box x0, y0, x1, y1).
    x, y: where it is, or lists of n places for a light that moves (a swaying lantern).
    fl(k): its strength per frame (flicker(), breath(); None: steady)."""

    def __init__(self, x, y, radius, strength, fl=None, tint=1.0, colour=LANTERN_TINT, box=None,
                 squash=1.15, reach=1.2):
        self.xs = x if isinstance(x, (list, tuple)) else None
        self.ys = y if isinstance(y, (list, tuple)) else None
        self.x, self.y = x, y
        self.radius, self.strength, self.fl, self.squash = radius, strength, fl, squash
        self.tint, self.colour, self.box, self.reach = tint, colour, box, reach

    def at(self, k):
        x = self.xs[k % len(self.xs)] if self.xs else self.x
        y = self.ys[k % len(self.ys)] if self.ys else self.y
        return x, y

    def _f(self, radius, strength, squash):
        def f(x, y, k):
            cx, cy = self.at(k or 0)
            d = math.hypot(x - cx, (y - cy) * squash)
            if d >= radius:
                return 0.0
            s = strength * (1 - d / radius) ** 1.4
            if self.fl is not None and k is not None:
                s *= self.fl(k)
            return s
        return f

    def add(self):
        return self._f(self.radius, self.strength, self.squash)

    def spill(self):
        f = self._f(self.radius * self.reach, self.tint, 1.0)
        if not self.box:
            return f
        b = self.box

        def g(x, y, k):
            return 0.0 if b[0] <= x <= b[2] and b[1] <= y <= b[3] else f(x, y, k)
        return g

    def apply(self, v):
        v.lights.append(self.add())
        if self.tint:
            v.tints.append((self.spill(), self.colour))
        return self


def window_light(x, y, radius, strength=1.2, fl=None, box=None, tint=0.7):
    """A lit window's or an open shop's light: gold, steady unless fl is given."""
    return Light(x, y, radius, strength, fl, tint=tint, colour=WINDOW_TINT, box=box)


def candle_light(x, y, radius, n, seed=3, strength=1.4, depth=0.6, box=None, tint=0.9, speed_ms=None):
    """A candle's or an oil lamp's light: flicker() (a breath with a quicker waver, three
    cycles a loop at most), amber. Give speed_ms to have it refuse a waver over MAX_HZ."""
    _check_hz(3, n, speed_ms, 'candle')
    return Light(x, y, radius, strength, flicker(n, seed=seed, depth=depth), tint=tint, colour=CANDLE_TINT,
                 box=box)


# ---- lanterns

# A round red silk lantern lit from inside, top to bottom: the hanger ('h'), a gilt cap,
# the silk body (SILK: a its hot core .. j its darkest edge, ribs a step darker; letters,
# since a row of digits reads as a number to the personal-data scan), the bottom cap,
# a knot and a gold tassel (t lit, T shadow). The cord is drawn above row 0.
SILK = 'abcefij'  # the silk's steps, hot core first
LANTERN_SIZES = {
    'L': ['....h....',
          '..dgGgd..',
          '.jiifiij.',
          'jfieceifj',
          'iefbabfei',
          'iefbabfei',
          'jfieceifj',
          '.jiifiij.',
          '..dgggd..',
          '....G....',
          '...tGT...',
          '...tTT...',
          '...tTT...',
          '....T....'],
    'M': ['...h...',
          '..gGd..',
          '.jifij.',
          'jfebefj',
          'ifcacfi',
          'jfebefj',
          '.jifij.',
          '..dgd..',
          '...G...',
          '..tGT..',
          '..tTT..',
          '...T...'],
    'S': ['..h..',
          '.gGd.',
          'jfefj',
          'iebei',
          '.jfj.',
          '.dgd.',
          '..G..',
          '..t..',
          '..T..'],
    'XS': ['.G.',
           'fcf',
           'ifi',
           '.t.'],
    'dot': ['e',
            'i'],
}
_LEGEND = {'h': ('gilt', 3), 'g': ('gilt', 6), 'G': ('gilt', 8), 'd': ('gilt', 4)}
_TASSEL_ROWS = {name: next(j for j, r in enumerate(rows) if 't' in r or 'T' in r) if any(
    't' in r or 'T' in r for r in rows) else len(rows) for name, rows in LANTERN_SIZES.items()}


def lantern_size(size):
    """(width, height) of a lantern sprite, cord not counted."""
    rows = LANTERN_SIZES[size]
    return len(rows[0]), len(rows)


def _lantern_colour(ch, lit):
    if ch in SILK:
        return LANTERN[max(0, min(len(LANTERN) - 1, SILK.index(ch) - lit))]
    if ch in 'tT':
        return TASSEL[0 if ch == 't' else 2]
    ramp, step = _LEGEND[ch]
    return ramp_colour(ramp, step + lit * 0.6)


def lantern(x, y, size='M', lean=0.0, lean_tassel=None, cord=0, lit=0):
    """A lantern hanging from (x, y), the top of its cord (`cord` px long), as {(x, y): colour}.
    lean: how far it swings, as the sine of the angle its cord hangs at. The lantern keeps
    upright and moves as one piece by its middle's distance below (x, y) times lean (a
    shear would break a shape this small); the cord slants to it. lean_tassel: the lean the
    tassel follows (the swing a moment earlier, so it trails), on 'L' and 'M', kept within
    a pixel of the body. lit: 1 or 2 steps brighter (a breath), 0 as drawn."""
    rows = LANTERN_SIZES[size]
    w = len(rows[0])
    body = [j for j, r in enumerate(rows) if any(c in SILK for c in r)]
    rmid = cord + (body[0] + body[-1] + 1) / 2
    dx = int(math.floor(rmid * lean + 0.5))
    trow = _TASSEL_ROWS[size]
    tdx = dx
    if lean_tassel is not None and size in ('L', 'M'):
        # the tassel trails the body: where the body was a moment ago, never a pixel further
        tdx = max(dx - 1, min(dx + 1, int(math.floor(rmid * lean_tassel + 0.5))))
    out = {}
    for i in range(cord):
        out[(x + int(math.floor(dx * (i + 0.5) / max(1, cord) + 0.5)), y + i)] = ramp_colour('ink', 3)
    for j, row in enumerate(rows):
        sh = tdx if j >= trow else dx
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            out[(x - w // 2 + i + sh, y + cord + j)] = _lantern_colour(ch, lit)
    return out


def sway(n, amp, r, cycles=1, phase=0.0, speed_ms=None):
    """A swing's lean per frame for lantern(): the body's middle (r px below the cord's top)
    moves `amp` px each way, `cycles` times a loop, starting at `phase` (0..1). Give
    speed_ms to have it refuse a swing faster than MAX_HZ."""
    _check_hz(cycles, n, speed_ms, 'sway')
    s = max(-1.0, min(1.0, amp / max(1.0, r)))
    return [s * math.sin(2 * math.pi * (cycles * k / n + phase)) for k in range(n)]


def gust(n, start, amp, r, period=8, decay=5.0, lo=None, hi=None, speed_ms=None):
    """A gust's swing per frame for lantern(): still until frame `start`, then a swing that
    dies away, `amp` px at the body's middle (r px below the cord's top) at first, one swing
    each `period` frames. Still again for the loop's last two frames, so the seam is calm
    (a trailing tassel included): it refuses a swing that has not died down by then.
    lo, hi: the most it may move each way, in px (to keep a lantern in a corner clear of
    the clock). Give speed_ms to have it refuse a swing faster than MAX_HZ."""
    _check_hz(n / period, n, speed_ms, 'gust')
    px = []
    for k in range(n):
        t = k - start
        v = 0.0 if t <= 0 else amp * math.sin(2 * math.pi * t / period) * math.exp(-t / decay)
        if lo is not None:
            v = max(-abs(lo), v)
        if hi is not None:
            v = min(abs(hi), v)
        px.append(v)
    # still at the seam, the trailing tassel too (it follows the swing a frame or two late)
    if max(abs(v) for v in px[-2:] + px[:1]) >= 0.43:
        raise ValueError(f'gust from frame {start} has not died down by frame {n - 2}: '
                         f'{px[-2]:.2f}, {px[-1]:.2f} px')
    return [v / max(1.0, r) for v in px]


def swinging_lantern(n, x, y, size='M', cord=2, amp=1.0, cycles=1, phase=0.0, lag=0.08, breathe=None,
                     speed_ms=None, leans=None):
    """A lantern hanging from (x, y) on a cord, swinging: n frames of {(x, y): colour} for an
    `anim` layer. It sways `cycles` times a loop (sway()), or as `leans` says (one lean a
    frame, from gust() or sway()). Its tassel lags the swing by `lag` of a loop and swings a
    little wider. breathe: a list of n `lit` steps (0, 1) for a slow breath.
    Returns (frames, centres): centres[k] is the body's middle, for lantern_light()."""
    rows = LANTERN_SIZES[size]
    body = [j for j, r in enumerate(rows) if any(c in SILK for c in r)]
    rmid = cord + (body[0] + body[-1] + 1) / 2
    if leans is None:
        leans = sway(n, amp, rmid, cycles, phase, speed_ms)
    lagf = int(round(lag * n))
    tail = [1.15 * leans[(k - lagf) % n] for k in range(n)]
    frames, centres = [], []
    for k in range(n):
        lit = breathe[k] if breathe else 0
        frames.append(lantern(x, y, size, leans[k], tail[k], cord, lit))
        dx = int(math.floor(rmid * leans[k] + 0.5))
        centres.append((x + dx, y + rmid))
    return frames, centres


def lantern_rmid(size, cord):
    """How far below its cord's top a lantern's middle hangs (the r for sway() and gust())."""
    rows = LANTERN_SIZES[size]
    body = [j for j, r in enumerate(rows) if any(c in SILK for c in r)]
    return cord + (body[0] + body[-1] + 1) / 2


def lantern_light(centres, radius, strength, fl=None, tint=0.9, box=None):
    """The light a swinging lantern gives, moving with it: centres from swinging_lantern()."""
    xs = [c[0] for c in centres]
    ys = [c[1] for c in centres]
    return Light(xs, ys, radius, strength, fl, tint=tint, colour=LANTERN_TINT, box=box)


def cord(x0, y0, x1, y1, sag):
    """The pixels of a string sagging `sag` px below the straight line from (x0, y0) to
    (x1, y1) at its middle, left to right, with no gaps. Returns [(x, y)]; cord_y(x) is
    its row at a column, for hanging things from it."""
    pts = []
    for x in range(int(round(x0)), int(round(x1)) + 1):
        pts.append((x, int(round(cord_y(x, x0, y0, x1, y1, sag)))))
    out = []
    for (x, y) in pts:
        if out and abs(y - out[-1][1]) > 1:
            step = 1 if y > out[-1][1] else -1
            for yy in range(out[-1][1] + step, y, step):
                out.append((x if step > 0 else out[-1][0], yy))
        out.append((x, y))
    return out


def cord_y(x, x0, y0, x1, y1, sag):
    """The row of cord(x0, y0, x1, y1, sag) at column x (a parabola, not rounded)."""
    t = (x - x0) / max(1e-6, x1 - x0)
    return y0 + (y1 - y0) * t + 4 * sag * t * (1 - t)


# ---- lettering: gold marks on red, never a character

# Each mark fills a cell: 2 a bright stroke, 1 a dim one, '.' the board showing through.
# They are dense two-toned blobs with irregular notches, as brushed characters look from
# across a street, and deliberately not lines, rings, crosses or arrows: none is a simple
# character (one, two, three, ten, mouth, person) or a letter.
_MARKS_3x3 = [
    ['12.', '212', '.21'],
    ['.21', '221', '1.2'],
    ['211', '.12', '21.'],
    ['1.2', '221', '.11'],
    ['221', '1.2', '.21'],
    ['.12', '212', '21.'],
]
_MARKS_2x2 = [['21', '1.'], ['.2', '21'], ['12', '.2'], ['2.', '21']]


def lettering(w, h, seed=0, vertical=True):
    """Lettering marks to fill w x h: {(i, j): 1 dim or 2 bright}. Cells of 3 x 3 (2 x 2 in a
    space two wide) run down a vertical board or along a horizontal one, a row of the board
    between cells; a space one wide gets short dashes."""
    rnd = random.Random(seed)
    out = {}
    across = w if vertical else h
    length = h if vertical else w
    cell = 3 if across >= 3 else 2 if across == 2 else 1
    if cell == 1:
        for t in range(length):
            if t % 3 != 2:
                i, j = (0, t) if vertical else (t, 0)
                out[(i, j)] = 2 if (t % 3 == 0) == (rnd.random() < 0.7) else 1
        return out
    marks = _MARKS_3x3 if cell == 3 else _MARKS_2x2
    off = (across - cell) // 2
    pos = 0
    last = None
    while pos + cell <= length:
        m = rnd.randrange(len(marks))
        if m == last:
            m = (m + 1) % len(marks)
        last = m
        for a in range(cell):
            for b in range(cell):
                ch = marks[m][a][b]
                if ch != '.':
                    i, j = (off + b, pos + a) if vertical else (pos + b, off + a)
                    out[(i, j)] = int(ch)
        pos += cell + 1
    return out


def signboard(v, x0, y0, x1, y1, board='silk', board_step=4.6, frame='lacquer', frame_step=2.6, seed=0,
              vertical=None, plane=None, marks=('gilt', 7.6, 5.4)):
    """A signboard x0..x1, y0..y1 facing the viewer: a red board in a dark lacquered frame
    with gold marks for its lettering (lettering(); never a character), a row of board kept
    clear at each end. vertical: how the marks run (default: down a board taller than it is
    wide). marks: (ramp, bright step, dim step)."""
    pl = plane or v.base
    w, h = x1 - x0 + 1, y1 - y0 + 1
    vert = (h > w) if vertical is None else vertical
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                put(v, x, y, M(frame, frame_step + (0.8 if x == x0 or y == y0 else 0), 0.7), pl)
            else:
                put(v, x, y, M(board, board_step - 0.4 * (y - y0) / max(1, h), 0.7), pl)
    iw, ih = w - 2, h - 2
    if iw < 1 or ih < 1:
        return
    # a row (or column) of plain board at each end, and a column each side when there is room
    if vert:
        side = 1 if iw >= 5 else 0
        mw, mh, ox, oy = iw - 2 * side, ih - 2, x0 + 1 + side, y0 + 2
    else:
        side = 1 if ih >= 5 else 0
        mw, mh, ox, oy = iw - 2, ih - 2 * side, x0 + 2, y0 + 1 + side
    if mw < 1 or mh < 1:
        return
    ramp, bright, dim = marks
    for (i, j), val in lettering(mw, mh, seed, vert).items():
        put(v, ox + i, oy + j, M(ramp, bright if val == 2 else dim, 0.7), pl)


def couplet(v, x, y0, y1, width=2, seed=0, paper='silk', step=4.8, plane=None):
    """A spring couplet: a strip of red paper `width` px wide from y0 to y1 pasted beside a
    door, gold marks down it (never a character)."""
    pl = plane or v.base
    for y in range(y0, y1 + 1):
        for i in range(width):
            put(v, x + i, y, M(paper, step + (0.5 if i == 0 else 0) - 0.4 * (y - y0) / max(1, y1 - y0), 0.8), pl)
    for (i, j), val in lettering(width, y1 - y0 - 1, seed, True).items():
        put(v, x + i, y0 + 1 + j, M('gilt', 7.6 if val == 2 else 5.6, 0.7), pl)
