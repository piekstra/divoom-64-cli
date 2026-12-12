"""Cities after Dark: what the series' designs share, so twelve cities read as one set.

A city at blue hour or at night, one a week: a Tokyo side street, Paris rooftops,
harbour lights, water towers, canal houses, a Bosphorus ferry, a night market, the
Havana seawall, a Lisbon tram, an elevated train, a lantern river, a cable car to the
Rock. Each is one place that reads as itself in a second (its rooftops, its stairs,
its trams, its water), cozy and lived in rather than a skyline, with one clear subject
and one small story in its loop. Every picture is lit the same way: a deep blue sky,
warm windows and street lamps, cool shop light, a little neon, and wet streets that
catch all of it.

Pictures are painted in materials (paint_kit.py), as Winter Nights and the Coffee Bar
are: a pixel names a ramp (a material's colours from shadow to full light), the step it
sits at in the night's own dim light, and how squarely it faces the light. A light (a
window, a lamp, a lantern) adds ramp steps; a tint adds a colour on top (a window's gold
on a wall, a vending machine's white on wet asphalt). A light whose strength or place
changes from frame to frame makes the pixels it changes into the `light` layer, so it
never counts as movement beside the clock.

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the
date at y 18, centred, so x 12-52, y 4-24 holds only the sky, and that sky runs off the
panel's edges rather than sitting in a box. Rooftops, eaves, a lantern, a pole or a moon
may sit in the corners beside it; nothing moves within a pixel of that space. Scenery
starts about y 26 under the text. The art version paints that space too and should feel
complete.

Every design in the series:
- clock in mint white and date in neon mint (TEXT), the same on every design;
- 16 to 48 frames at 120-200 ms, every loop seamless (a 48-frame loop takes about a minute
  to upload to a panel);
- its sky from SKY_BLUE_HOUR or SKY_NIGHT (or blue_hour_sky() / night_sky() with the
  horizon moved): the top 26 rows are the same blue in all of them, so the clock sits on
  the same colour;
- walls, roofs and streets from the series' ramps; window light from WINDOW, street
  lamps from LAMP, shop and vending light from COOL, neon from NEON, each with its tint;
- nothing swings, hums, breathes or blinks faster than 2 Hz (MAX_HZ): sway(), breath()
  and hum() refuse a speed over it when given speed_ms, and build() measures the
  finished loop and reports its fastest change. Neon hums; it never sputters or dies;
- no real shop, brand, logo or sign: signs carry no readable words, or only generic ones
  a street has (OPEN, BAR, CAFE, HOTEL), and no characters of other scripts.

What the kit offers, beyond paint_kit (M, C, Plane, Version, glow, flicker, spaced, emit):
- put, rect, sprite, smoothstep: painting helpers; make_ramp() and register_ramps() for a
  design's own material, lit the series' way (cool shadow, warm light);
- sky(), moon(): a sky painted from stops with a few still stars kept off the clock, and a
  full or crescent moon with its halo;
- Light: a light a thing gives, a glow() for v.lights and the tint it casts, steady,
  breathing, humming or moving with a swaying lantern; window_light(), lamp_light(),
  cool_light() and neon_light() for the usual kinds, and pool(), a lamp's or a
  doorway's pool of light lying flat on the ground;
- lit_window(): a window lit from inside, warm or cool, with a frame, muntins, a blind
  or curtains; street_lamp(): a lamp on a pole or a wall bracket, its head and its light;
- wet_ground() and wet_reflection(): wet asphalt or cobbles, with puddles, that hold only
  the lights above them, as broken vertical streaks that fade fast (wet ground, not water:
  no bands across). It mirrors what is above (a lamp, a sign), or with look= runs each
  column's lights down the ground as one glow (a doorway, a lit shop front); puddles hold
  them twice as strongly. cobbles() lays setts;
- breath(), hum(), sway(): slow per-frame brightness and swings, checked against MAX_HZ;
- neon(): a neon tube's pixels and halo, humming with hum();
- LANTERN_SIZES and paper_lantern(): a paper lantern (red, white or amber) with lacquered
  caps, in sizes from 'L' (7 px wide) to 'dot'; swinging_lantern() hangs one on a cord and
  swings it, lantern_light() is the light it gives, moving with it, and halo() a soft ring
  of its light on the sky round it (kept off the clock);
- catenary() and cable(): overhead wires that sag between two points, drawn two pixels
  thick with a lit underside so they never read as scratches on the sky;
- build(slug, paint, meta, n, speed_ms): paint the face and the art version, write and
  check them, and report the fastest blink of each (blink_report(): every pixel's swings
  in brightness over the loop, movement included, against MAX_HZ).

Ramps here: plaster, brick, wood, stone, zinc, slate, terracotta, asphalt, cobbles, glass,
metal, ink, leaf, water. A design adds its own for what is only its (a cat's fur, a tram's
paint) with make_ramp() and register_ramps(), in its own file.
"""
import json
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
                       finish, in_calm, near_calm, emit, spaced, register_ramps)

# Nothing in the series swings, hums or changes brightness faster than this.
MAX_HZ = 2.0


# ---- painting helpers

def put(v, x, y, p, plane=None):
    """Set pixel (x, y) of a version's scene (or of `plane`) to p, where the version leaves it
    free and it is on the panel; anywhere else it is skipped."""
    x, y = int(round(x)), int(round(y))
    if 0 <= x < N and 0 <= y < N and v.free(x, y):
        (plane or v.base).put(x, y, p)


def rect(v, x0, y0, x1, y1, p, plane=None):
    """Fill x0..x1, y0..y1 (inclusive) with p, where the version leaves it free. p may be a
    function (x, y) -> pixel for a fill that varies."""
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            put(v, x, y, p(x, y) if callable(p) else p, plane)


def sprite(v, x0, y0, rows, legend, plane=None):
    """Paint a character grid at (x0, y0): each character in `legend` is that pixel;
    any other character (a '.' or a space) leaves the pixel as it is."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                put(v, x0 + i, y0 + j, legend[ch], plane)


def smoothstep(t):
    """0 at t <= 0, 1 at t >= 1, easing in and out between."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from shadow to full light:
    give three or four (a near-black shadow, the night's dim, the lit colour, its brightest)
    and keep the series' look: cool in shadow, warm in light."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


# Clock in mint white, date in neon mint: the same on every design in the series.
TEXT = ('#F0FFF8', '#7EF2C4')

# ---- ramps: shadow .. full light, 11 steps; the night's dim light sits at about step 2-3

paint_kit.register_ramps({
    # walls: warm cream plaster, red-brown brick, weathered timber boards, grey stone
    'plaster':  make_ramp(['#0C0B11', '#29242E', '#6C5D5A', '#B49C86', '#E6D4BA']),
    'brick':    make_ramp(['#0D0809', '#2A1516', '#73392C', '#B4644A', '#DA8C68']),
    'wood':     make_ramp(['#0B0807', '#22160F', '#5E3D25', '#A06C40', '#D09458']),
    'stone':    make_ramp(['#0A0A0E', '#202029', '#52515A', '#8C8890', '#C0BAB8']),
    # roofs: blue-grey zinc (Paris), dark slate and glazed tile (Tokyo), terracotta (Lisbon)
    'zinc':     make_ramp(['#090C11', '#1C2430', '#465566', '#7C90A2', '#B4C4D0']),
    'slate':    make_ramp(['#07080D', '#161A26', '#343C50', '#5E6880', '#8E98AE']),
    'terracotta': make_ramp(['#0E0706', '#2C1510', '#7C3E28', '#BE6A44', '#E89466']),
    # the street: wet asphalt cool and dark until a light lands on it; setts a little warmer
    'asphalt':  make_ramp(['#05060A', '#10131B', '#30353F', '#5C6370', '#959CAA']),
    'cobbles':  make_ramp(['#09080B', '#1B191E', '#433E44', '#78706E', '#ACA29A']),
    # glass and metal: dark window glass that holds the sky; painted steel, iron, poles
    'glass':    make_ramp(['#070B11', '#132030', '#33506A', '#6E92AE', '#B4CEDE']),
    'metal':    make_ramp(['#06070A', '#16191F', '#3C434E', '#6E7682', '#A8AFB8']),
    # ink: near-black for silhouettes, cats, iron in shadow (use two or three steps, a lit edge)
    'ink':      make_ramp(['#040509', '#0C0E16', '#1C1F2C', '#323648', '#4E5468']),
    # leaf: potted plants, street trees, window boxes
    'leaf':     make_ramp(['#030806', '#0B1C13', '#22482C', '#467A42', '#7CA862']),
    # water: a harbour, a canal or a river at night, for a design that has one
    'water':    make_ramp(['#03070D', '#0A1626', '#1C3852', '#3E6A8A', '#7EA6BE']),
})

# ---- lights: fixed colours that give light rather than take it, bright .. dim

# A window or a doorway lit from inside: lamplight behind paper, glass or a curtain.
WINDOW = ['#FFF4D6', '#FFE3A6', '#FFCB76', '#F6AA52', '#DA8838', '#AE6428', '#74421E']
# A street lamp's warm bulb (sodium and old filament): its hot centre .. its rim.
LAMP = ['#FFF6DC', '#FFE2A0', '#FFC468', '#F49E46', '#C8762E', '#8A4C20']
# Cool shop light: a vending machine, a kiosk, a convenience store's window, an LED lamp.
COOL = ['#F8FCFF', '#E2F0FF', '#BED8F2', '#92B6D8', '#6488B0', '#3E5A80']
# Neon, each colour: its white-hot core, the tube, its glow, and the halo on what is behind.
NEON = {
    'pink':  ['#FFE6F4', '#FF5EB4', '#D42C8A', '#5C1440'],
    'red':   ['#FFE4E2', '#FF4A58', '#D0203C', '#5A0E20'],
    'teal':  ['#E2FFFA', '#3CF0DE', '#14B0AE', '#0A4446'],
    'amber': ['#FFF4D8', '#FFB63C', '#D67816', '#583008'],
    'blue':  ['#E4EEFF', '#5C9CFF', '#2A62D8', '#102A5E'],
    'green': ['#E6FFE6', '#5CF078', '#22B046', '#0C4A1E'],
}
# The colour each kind of light adds where it falls (a tint).
WINDOW_TINT = '#5E3E12'
LAMP_TINT = '#6A4416'
COOL_TINT = '#1E3450'
NEON_TINT = {'pink': '#7A1450', 'red': '#7A1020', 'teal': '#0A5C5A', 'amber': '#7A4A0C', 'blue': '#14306E',
             'green': '#145A24'}
MOON = ['#FFFCEC', '#F0ECD8', '#D8D4C2', '#B8B4A6']

# ---- skies, top to bottom as (row, colour) stops

# The top 26 rows are the same in every sky of the series, so the clock and date always sit
# on the same deep blue.
SKY_TOP = [(0, '#050D25'), (12, '#0A1939'), (26, '#122858')]
# Below the clock each sky runs from the shared blue to its horizon: (share of the way, colour).
_BLUE_LOW = [(0.3, '#183A78'), (0.62, '#28589C'), (0.86, '#4C78B4'), (1.0, '#8A92C0')]
_NIGHT_LOW = [(0.55, '#162E5E'), (0.85, '#20325E'), (1.0, '#323A62')]


def _low(stops, horizon):
    top = SKY_TOP[-1][0]
    horizon = max(top + 4, min(N - 1, horizon))
    out = [(top + max(1, int(round(t * (horizon - top)))), c) for t, c in stops]
    if horizon < N - 1:
        out.append((N - 1, stops[-1][1]))
    return out


def blue_hour_sky(horizon=N - 1):
    """The blue hour's stops with its light ending at row `horizon` (the roofline, the sea):
    the shared blue behind the clock, then cobalt, a paler blue, and lavender at the horizon."""
    return SKY_TOP + _low(_BLUE_LOW, horizon)


def night_sky(horizon=N - 1):
    """The night's stops: the same blue behind the clock, deep navy below, a little greyer and
    warmer toward the horizon (the city's light on the haze)."""
    return SKY_TOP + _low(_NIGHT_LOW, horizon)


SKY_BLUE_HOUR = blue_hour_sky()
SKY_NIGHT = night_sky()


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), then write and check both, and
    report each one's fastest blink (blink_report()). background: the scene's own background
    under everything (default: the sky's top)."""
    bg = background or {"gradient": [SKY_TOP[0][1], SKY_TOP[-1][1]]}
    out = paint_kit.build(slug, paint, meta, text, bg, n=n, speed_ms=speed_ms, keep=keep)
    for name, path in (('face', os.path.join(DESIGNS, slug, 'scene.json')),
                       ('art', os.path.join(DESIGNS, slug, 'art', 'scene.json'))):
        if os.path.exists(path):
            hz, at = blink_report(path)
            print(f'fastest blink ({name}): {hz:.2f} Hz at {at}' + ('' if hz <= MAX_HZ else f'  OVER {MAX_HZ} Hz'))
    return out


def blink_report(path, delta=12):
    """The fastest any pixel of the scene at `path` brightens and dims, in Hz, and where:
    each pixel's brightness over the loop, its swings of at least `delta` (0-255) counted,
    over the loop's length. A thing passing over a pixel counts as a swing, so this is the
    most any spot flickers, movement included."""
    from lib import render_frames
    with open(path) as f:
        sc = json.load(f)
    fr = render_frames(dict(sc, device_text=[]))
    n = len(fr)
    secs = n * sc.get('speed_ms', 150) / 1000.0
    best, at = 0, None
    for y in range(N):
        for x in range(N):
            s = [0.299 * f[y, x, 0] + 0.587 * f[y, x, 1] + 0.114 * f[y, x, 2] for f in fr]
            if max(s) - min(s) < delta:
                continue
            c = _swings(s, delta)
            if c > best:
                best, at = c, (x, y)
    return best / secs, at


def _swings(s, delta):
    """How many times a looping series rises and falls by at least delta."""
    i0 = min(range(len(s)), key=lambda i: s[i])
    seq = s[i0:] + s[:i0] + [s[i0]]
    count, rising, ref = 0, True, seq[0]
    for v in seq[1:]:
        if rising:
            if v > ref:
                ref = v
            elif ref - v >= delta:
                count, rising, ref = count + 1, False, v
        else:
            if v < ref:
                ref = v
            elif v - ref >= delta:
                rising, ref = True, v
    return count


# ---- the sky

def sky(v, stops=SKY_NIGHT, x0=0, x1=N - 1, y0=0, y1=N - 1, stars=0, seed=7, glow_at=None, star_y=30):
    """Paint the sky into the backdrop: the stops' gradient, `stars` dim still stars above
    row star_y (none near the clock on the face; a city shows few), and glow_at (x, y,
    radius, colour), a soft patch of light (the last of the sun, a district's glow) mixed
    in. Returns the stars' places."""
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
        v.back.put(x, y, C(mix(stops_colour(stops, y), '#E4ECFF', 0.3 + 0.3 * rnd.random())))
    return placed


def moon(v, cx, cy, r, crescent=0.0, plane=None, halo=3):
    """A moon at (cx, cy), radius r, with a halo fading into the sky behind it. crescent 0 is a
    full moon; toward 1 a disc of sky eats it from the left, leaving a crescent lit on the
    right. On the face keep it in a corner, clear of the clock."""
    pl = plane or v.back
    for y in range(int(cy - r - halo - 1), int(cy + r + halo + 2)):
        for x in range(int(cx - r - halo - 1), int(cx + r + halo + 2)):
            d = math.hypot(x - cx, y - cy)
            behind = pl.get(x, y) or v.back.get(x, y)
            if d <= r:
                if crescent and math.hypot(x - (cx - 2 * r * (1 - crescent) - 0.2 * r), y - cy + 0.1 * r) < r * 0.98:
                    continue
                m = noise(x * 2, y * 2, 41)
                c = MOON[0] if d < r * 0.55 and m > 0.35 else MOON[1] if m > 0.3 else MOON[2]
                if d > r - 0.7:
                    c = MOON[1]
                pl.put(x, y, C(c))
            elif d <= r + halo and behind and behind[0] == 'c':
                pl.put(x, y, C(mix(behind[1], '#C8D0EC', 0.26 * (1 - (d - r) / halo) ** 1.5)))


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


def breath(n, depth=0.1, cycles=1, phase=0.0, speed_ms=None):
    """A slow breath of brightness, per frame: 1 +/- depth, `cycles` times a loop (a lamp on a
    long flex, a lit sign). Give speed_ms to have it refuse a breath faster than MAX_HZ."""
    _check_hz(cycles, n, speed_ms, 'breath')

    def f(k):
        return 1.0 + depth * math.sin(2 * math.pi * (cycles * k / n + phase))
    return f


def hum(n, depth=0.1, cycles=1, phase=0.0, speed_ms=None):
    """A light that is always on and not quite steady (a neon tube, a vending machine's panel,
    a fluorescent tube): its strength per frame as a list, between 1 - depth and 1, `cycles`
    smooth swells a loop. It never sputters or dies: depth is at most 0.3, and given speed_ms
    it refuses a hum faster than MAX_HZ."""
    if not 0 <= depth <= 0.3:
        raise ValueError(f'hum depth {depth}: a hum stays between 0 and 0.3 (it never goes dark)')
    _check_hz(cycles, n, speed_ms, 'hum')
    return [1.0 - depth * (0.5 + 0.5 * math.cos(2 * math.pi * (cycles * k / n + phase))) for k in range(n)]


class Light:
    """A light a thing gives: a glow() for v.lights (ramp steps on the materials round it) and
    the tint it casts (a colour added on top), kept off the thing itself (box x0, y0, x1, y1).
    x, y: where it is, or lists of n places for a light that moves (a swaying lantern).
    fl: its strength per frame, a function of k (breath()) or a list (hum()); None: steady.
    where(x, y): the pixels it may reach (a lamp's pool lies only on the ground)."""

    def __init__(self, x, y, radius, strength, fl=None, tint=1.0, colour=WINDOW_TINT, box=None,
                 squash=1.15, reach=1.2, where=None):
        self.xs = x if isinstance(x, (list, tuple)) else None
        self.ys = y if isinstance(y, (list, tuple)) else None
        self.x, self.y = x, y
        self.radius, self.strength, self.squash = radius, strength, squash
        self.fl = (lambda k, L=list(fl): L[k % len(L)]) if isinstance(fl, (list, tuple)) else fl
        self.tint, self.colour, self.box, self.reach, self.where = tint, colour, box, reach, where

    def at(self, k):
        x = self.xs[k % len(self.xs)] if self.xs else self.x
        y = self.ys[k % len(self.ys)] if self.ys else self.y
        return x, y

    def _f(self, radius, strength, squash):
        def f(x, y, k):
            if self.where is not None and not self.where(x, y):
                return 0.0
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


def window_light(x, y, radius, strength=1.2, fl=None, box=None, tint=0.7, where=None):
    """A lit window's or an open doorway's light: gold, steady unless fl is given."""
    return Light(x, y, radius, strength, fl, tint=tint, colour=WINDOW_TINT, box=box, where=where)


def lamp_light(x, y, radius, strength=1.6, fl=None, box=None, tint=0.9, where=None):
    """A street lamp's light: warm, wide."""
    return Light(x, y, radius, strength, fl, tint=tint, colour=LAMP_TINT, box=box, where=where)


def cool_light(x, y, radius, strength=1.2, fl=None, box=None, tint=0.8, where=None):
    """Cool shop light: a vending machine, a kiosk, a shop window, an LED lamp."""
    return Light(x, y, radius, strength, fl, tint=tint, colour=COOL_TINT, box=box, where=where)


def neon_light(x, y, radius, colour, levels, strength=1.0, box=None, tint=0.8, where=None):
    """A neon sign's light on the bricks and the street round it, humming with its tubes
    (levels: hum())."""
    return Light(x, y, radius, strength, levels, tint=tint, colour=NEON_TINT[colour], box=box, where=where)


def pool(cx, cy, rx, ry, strength, fl=None, where=None):
    """A pool of light lying flat on the ground (under a lamp, before a doorway): an ellipse
    rx wide and ry deep, strongest at (cx, cy), for v.lights. where(x, y): the ground's
    pixels (default: everywhere). fl: strength per frame, a function or a list."""
    flf = (lambda k, L=list(fl): L[k % len(L)]) if isinstance(fl, (list, tuple)) else fl

    def f(x, y, k):
        if where is not None and not where(x, y):
            return 0.0
        d = math.hypot((x - cx) / rx, (y - cy) / ry)
        if d >= 1:
            return 0.0
        s = strength * (1 - d) ** 1.2
        if flf is not None and k is not None:
            s *= flf(k)
        return s
    return f


# ---- windows and lamps

def lit_window(v, x0, y0, x1, y1, frame='wood', light=WINDOW, muntins=True, blind=None, curtains=None,
               sill='stone', plane=None):
    """A window lit from inside, seen from the street: light (WINDOW or COOL) brightest at
    the middle of the pane, a frame, a cross of muntins when it is big enough, a blind drawn
    down `blind` rows (a ramp step a shade darker than the light) or curtains (a ramp)
    either side, and a sill. Returns (cx, cy) for its window_light()."""
    pl = plane or v.base
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            mid = muntins and (x1 - x0 >= 4) and (x == int(cx) or (y1 - y0 >= 5 and y == int(cy)))
            if edge or mid:
                put(v, x, y, M(frame, 3.4 if edge else 4.2, 0.6), pl)
                continue
            if curtains and x in (x0 + 1, x1 - 1):
                put(v, x, y, M(curtains, 5.0, 0.6), pl)
                continue
            if blind and y < y0 + 1 + blind:
                put(v, x, y, C(light[4]) if y == y0 + blind else C(light[3]), pl)
                continue
            d = math.hypot((x - cx) / max(1, x1 - x0), (y - cy) / max(1, y1 - y0))
            put(v, x, y, C(light[1] if d < 0.18 else light[2] if d < 0.34 else light[3]), pl)
    if sill:
        for x in range(x0 - 1, x1 + 2):
            put(v, x, y1 + 1, M(sill, 4.6, 0.9), pl)
    return cx, cy


def street_lamp(v, x, top, ground, arm=0, head=3, pole='metal', light=LAMP, plane=None):
    """A street lamp: a pole from `ground` up to row `top` at column x (pole=None: on a wall
    bracket, no pole), an arm `arm` px long (negative: to the left) and a head `head` px wide
    hanging from its end, its bulb lit. Returns (bx, by), the bulb, for lamp_light() or
    cool_light() and a pool() on the street below."""
    pl = plane or v.base
    if pole:
        for y in range(top, ground + 1):
            put(v, x, y, M(pole, 2.6, 0.8), pl)
            put(v, x + 1, y, M(pole, 1.6, 0.8), pl)
    s = 1 if arm >= 0 else -1
    for i in range(abs(arm) + 1):
        put(v, x + s * i + (1 if s > 0 else 0), top, M(pole or 'metal', 3.0, 0.8), pl)
    hx = x + arm + (1 if s > 0 else 0)
    for i in range(head):
        put(v, hx - head // 2 + i, top + 1, M(pole or 'metal', 3.6, 0.8), pl)
    for i in range(max(1, head - 2)):
        put(v, hx - (head - 2) // 2 + i, top + 2, C(light[0] if i == (head - 2) // 2 else light[1]), pl)
    return hx, top + 2


# ---- the street

def wet_ground(v, region, ramp='asphalt', step=2.2, fall=0.0, seed=21, puddles=(), plane=None):
    """Paint wet ground over the pixels of `region` (a set): `ramp` at `step`, a step lighter
    `fall` per row nearer the viewer, with a faint grain (never bands), and puddles, darker
    and glassier, at each (cx, cy, rx, ry). Returns the puddles' pixels, which mirror the
    lights more strongly (wet_reflection(gloss=...))."""
    pl = plane or v.base
    top = min((y for _, y in region), default=0)
    wet = set()
    for (cx, cy, rx, ry) in puddles:
        for (x, y) in region:
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                wet.add((x, y))
    for (x, y) in region:
        st = step + fall * (y - top) + 0.5 * (noise(x, y, seed) - 0.5)
        if (x, y) in wet:
            st -= 0.8
        put(v, x, y, M(ramp, st, 1.0), pl)
    return wet


def cobbles(v, region, ramp='cobbles', step=2.4, w=3, h=2, seed=31, plane=None):
    """Lay setts over the pixels of `region`: stones w x h in staggered courses, each a little
    lighter or darker than the next, with a darker joint round it."""
    pl = plane or v.base
    for (x, y) in region:
        row = y // h
        xo = (x + (row % 2) * (w // 2 + 1)) % (w + 1)
        joint = xo == w or y % h == h - 1
        stone = noise((x + (row % 2) * 2) // (w + 1), row, seed)
        put(v, x, y, M(ramp, step - 1.2 if joint else step + 0.9 * (stone - 0.5), 1.0), pl)


def wet_reflection(v, n, region, axis_y, strength=0.75, stretch=2.0, reach=14, floor=0.42, gloss=(),
                   streak=0.5, seed=8, source=None, look=None, axis=None):
    """Wet ground holding the lights above it: each pixel of `region` (below row axis_y) takes
    the colour mirrored about axis_y, stretched `stretch` times downward, but only where that
    colour is a light (brighter than `floor` in its strongest channel: a lit window, a lamp, a
    lantern, a sign), broken into vertical streaks (streak 0: even; 1: all streaks), fading
    out by `reach` rows below the axis. Walls and roofs leave the ground as it is, so it reads
    as wet asphalt, not water: no bands across, only the lights. Pixels in `gloss` (puddles)
    hold the lights twice as strongly. source(k, x, y): the colour to mirror (default: the
    picture's own that frame). look: instead of mirroring, each column holds the brightest
    light within `look` rows above the axis, as a streak running down from it (a doorway or a
    machine as a long glow on the asphalt; the usual look of a wet street at night).
    axis(x): the row the ground starts at in column x, where it is not axis_y everywhere
    (a lane running back). Other frames' layers (a swaying lantern) are not in the picture
    here: give source() to add them. Returns n frames of {(x, y): colour} for a `light` layer."""
    gloss = set(gloss)
    weight = {}
    out = []

    def seen(k, x, sy):
        if source:
            return source(k, x, sy)
        p = v.base.get(x, sy) or v.back.get(x, sy)
        return v.colour(p, x, sy, k) if p else None

    for k in range(n):
        f = {}
        column = {}
        for (x, y) in region:
            ay = axis(x) if axis else axis_y
            d = y - ay
            if d < 0 or d >= reach:
                continue
            if look:
                if x not in column:
                    # the lights in the column, mixed by how bright each is: a machine's
                    # cans run together into its glow, a doorway into its warmth
                    acc, wsum, top = [0.0, 0.0, 0.0], 0.0, 0.0
                    for j in range(look):
                        c = seen(k, x, ay - 1 - j)
                        g = max(rgb(c)) / 255.0 if c is not None else 0.0
                        if g > floor:
                            w = g - floor
                            acc = [a + w * b for a, b in zip(acc, rgb(c))]
                            wsum += w
                            top = max(top, g)
                    column[x] = hexc([a / wsum * (top / max(1e-6, max(acc) / wsum / 255.0)) for a in acc]) \
                        if wsum else None
                c = column[x]
            else:
                c = seen(k, x, ay - 1 - int(d / stretch))
            if c is None:
                continue
            g = max(rgb(c)) / 255.0
            if g <= floor:
                continue
            if (x, y) not in weight:
                col = noise(x // 2, 3, seed)                            # each pair of columns its own strength
                dash = noise(x // 2, d // 3, seed + 1) > 0.25           # broken into dashes down it
                weight[(x, y)] = (1 - streak) + streak * (0.45 + 0.55 * col) * (1.0 if dash else 0.35)
            gp = v.base.get(x, y) or v.back.get(x, y)
            under = v.colour(gp, x, y, k) if gp else '#000000'
            d = y - (axis(x) if axis else axis_y)
            fade = (1 - d / reach) ** 1.3
            a = strength * fade * weight[(x, y)] * ((g - floor) / (1 - floor)) ** 0.7
            if (x, y) in gloss:
                a *= 2.0
            f[(x, y)] = mix(under, c, min(0.92, a))
        out.append(f)
    return out


# ---- neon

def neon(v, n, tubes, colour, levels, halo=1, core=False, shown=None):
    """A neon sign's tubes and their halo, frame by frame: the tube colour at full strength
    (core: a white-hot fleck every third pixel, for tubes big enough to carry it), the glow
    colour as it hums lower, and a halo mixed over whatever is behind it. levels: hum() (it
    never goes dark). shown: the pixels it may draw on. Returns n frames for a `light` layer."""
    nc = NEON[colour]
    tubes = set(tubes)
    ring = {(x + dx, y + dy) for (x, y) in tubes for dx in range(-halo, halo + 1) for dy in range(-halo, halo + 1)
            if abs(dx) + abs(dy) <= halo + (1 if halo > 1 else 0)} - tubes
    out = []
    for k in range(n):
        lv = levels[k % len(levels)]
        f = {}
        for (x, y) in tubes:
            hot = core and lv >= 0.97 and (x + y) % 3 == 0
            f[(x, y)] = nc[0] if hot else mix(nc[2], nc[1], max(0.0, min(1.0, (lv - 0.7) / 0.3)))
        for (x, y) in ring:
            p = v.base.get(x, y) or v.back.get(x, y)
            under = v.colour(p, x, y, k) if p else '#000000'
            f[(x, y)] = mix(under, nc[3] if lv < 0.85 else nc[2], 0.5 * lv)
        if shown is not None:
            f = {p: c for p, c in f.items() if p in shown}
        out.append(f)
    return out


# ---- paper lanterns

# A paper lantern lit from inside, top to bottom: the hanger ('h'), a lacquered cap ('k',
# 'K' its lit edge), the paper body (0 its hot middle .. 6 its darkest edge; the ribs show as
# a row a step darker), the bottom cap. The cord is drawn above row 0.
LANTERN_SIZES = {
    'L': ['...h...',
          '..kKk..',
          '.54445.',
          '5321235',
          '4210124',
          '5321235',
          '4210124',
          '5321235',
          '.54445.',
          '..kKk..'],
    'M': ['..h..',
          '.kKk.',
          '53335',
          '42124',
          '53135',
          '42124',
          '.535.',
          '.kKk.'],
    'S': ['.h.',
          'kKk',
          '424',
          '313',
          '424',
          'kKk'],
    'XS': ['k',
           '2',
           '4'],
    'dot': ['3'],
}
# Lantern colours, lit from inside: hot middle .. darkest edge.
LANTERN = {
    'red':   ['#FFDA9A', '#FFAC6A', '#FF7442', '#EC4632', '#C42C28', '#8C1C22', '#58121E'],
    'white': ['#FFFBEC', '#FFF0CA', '#FFDFA4', '#F2C47E', '#D4A062', '#A27648', '#6A4E36'],
    'amber': ['#FFF2C2', '#FFD47E', '#FFB04A', '#EE8C2E', '#C66A22', '#8E4A1C', '#5A3016'],
}
LANTERN_TINT = {'red': '#6E220E', 'white': '#5E4418', 'amber': '#6A4210'}
_CAPS = {'k': ('ink', 2.0), 'K': ('ink', 4.4), 'h': ('ink', 3.0)}


def lantern_size(size):
    """(width, height) of a lantern sprite, cord not counted."""
    rows = LANTERN_SIZES[size]
    return len(rows[0]), len(rows)


def lantern_rmid(size, cord):
    """How far below its cord's top a lantern's middle hangs (the r for sway())."""
    rows = LANTERN_SIZES[size]
    body = [j for j, r in enumerate(rows) if any(c.isdigit() for c in r)]
    return cord + (body[0] + body[-1] + 1) / 2


def paper_lantern(x, y, size='M', colour='red', lean=0.0, cord=0, lit=0):
    """A paper lantern hanging from (x, y), the top of its cord (`cord` px long), as
    {(x, y): colour}. lean: how far it swings, as the sine of the angle its cord hangs at;
    the lantern keeps upright and moves as one piece by its middle's distance below (x, y)
    times lean (a shear would break a shape this small), and the cord slants to it.
    lit: 1 or 2 steps brighter (a breath), 0 as drawn."""
    rows = LANTERN_SIZES[size]
    pal = LANTERN[colour]
    w = len(rows[0])
    dx = int(math.floor(lantern_rmid(size, cord) * lean + 0.5))
    out = {}
    for i in range(cord):
        out[(x + int(math.floor(dx * (i + 0.5) / max(1, cord) + 0.5)), y + i)] = ramp_colour('ink', 3)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            if ch.isdigit():
                c = pal[max(0, min(len(pal) - 1, int(ch) - lit))]
            else:
                ramp, step = _CAPS[ch]
                c = ramp_colour(ramp, step + 0.6 * lit)
            out[(x - w // 2 + i + dx, y + cord + j)] = c
    return out


def sway(n, amp, r, cycles=1, phase=0.0, speed_ms=None):
    """A swing's lean per frame for paper_lantern(): the body's middle (r px below the cord's
    top) moves `amp` px each way, `cycles` times a loop, starting at `phase` (0..1). Give
    speed_ms to have it refuse a swing faster than MAX_HZ."""
    _check_hz(cycles, n, speed_ms, 'sway')
    s = max(-1.0, min(1.0, amp / max(1.0, r)))
    return [s * math.sin(2 * math.pi * (cycles * k / n + phase)) for k in range(n)]


def swinging_lantern(n, x, y, size='M', colour='red', cord=2, amp=1.0, cycles=1, phase=0.0, breathe=None,
                     speed_ms=None, leans=None):
    """A lantern hanging from (x, y) on a cord, swinging: n frames of {(x, y): colour} for an
    `anim` layer. It sways `cycles` times a loop (sway()), or as `leans` says (one lean a
    frame). breathe: a list of n `lit` steps (0, 1) for a slow breath.
    Returns (frames, centres): centres[k] is the body's middle, for lantern_light()."""
    rmid = lantern_rmid(size, cord)
    if leans is None:
        leans = sway(n, amp, rmid, cycles, phase, speed_ms)
    frames, centres = [], []
    for k in range(n):
        lit = breathe[k] if breathe else 0
        frames.append(paper_lantern(x, y, size, colour, leans[k], cord, lit))
        dx = int(math.floor(rmid * leans[k] + 0.5))
        centres.append((x + dx, y + rmid))
    return frames, centres


def halo(v, frames, colour, strength=0.25, floor=0.6):
    """A soft ring of light round a moving lit thing (a lantern against the sky): for each
    frame, the pixels touching its lit pixels (brighter than `floor` in their strongest
    channel, so not its cord or caps) mixed toward `colour` over what is beneath them, half
    as much on the diagonals. On the face no ring pixel comes within a pixel of the clock's
    space. Returns the frames with their rings, for the same `anim` layer."""
    x0, y0, x1, y1 = CALM
    out = []
    for k, f in enumerate(frames):
        g = dict(f)
        lit = [p for p, c in f.items() if max(rgb(c)) / 255.0 > floor]
        for (x, y) in lit:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    p = (x + dx, y + dy)
                    if p in g or not (0 <= p[0] < N and 0 <= p[1] < N):
                        continue
                    if not v.art and x0 - 1 <= p[0] <= x1 + 1 and y0 - 1 <= p[1] <= y1 + 1:
                        continue
                    q = v.base.get(*p) or v.back.get(*p)
                    under = v.colour(q, p[0], p[1], k) if q else '#000000'
                    g[p] = mix(under, colour, strength * (0.5 if dx and dy else 1.0))
        out.append(g)
    return out


def lantern_light(centres, radius, strength, colour='red', fl=None, tint=0.9, box=None, where=None):
    """The light a swinging lantern gives, moving with it: centres from swinging_lantern()
    (or one (x, y) for a still one)."""
    if isinstance(centres, tuple):
        centres = [centres]
    xs = [c[0] for c in centres]
    ys = [c[1] for c in centres]
    return Light(xs, ys, radius, strength, fl, tint=tint, colour=LANTERN_TINT[colour], box=box, where=where)


# ---- overhead wires

def catenary(x0, y0, x1, y1, sag):
    """The pixels of a wire sagging `sag` px below the straight line from (x0, y0) to
    (x1, y1) at its middle, left to right, with no gaps. Returns [(x, y)]."""
    if x1 < x0:
        x0, y0, x1, y1 = x1, y1, x0, y0
    pts = []
    for x in range(int(round(x0)), int(round(x1)) + 1):
        t = (x - x0) / max(1e-6, x1 - x0)
        pts.append((x, int(round(y0 + (y1 - y0) * t + 4 * sag * t * (1 - t)))))
    out = []
    for (x, y) in pts:
        if out and abs(y - out[-1][1]) > 1:
            step = 1 if y > out[-1][1] else -1
            for yy in range(out[-1][1] + step, y, step):
                out.append((x if step > 0 else out[-1][0], yy))
        out.append((x, y))
    return out


def cable(v, pts, ramp='metal', step=1.2, lit=4.2, thick=2, plane=None):
    """Draw a wire along pts (catenary()) `thick` px deep: a dark core on top and a lit
    underside below it, catching the street's light, so it reads as a cable and not a
    scratch on the sky. In materials, so a lamp or a lantern beside it lights it more.
    Returns the pixels it covers."""
    pl = plane or v.base
    out = set()
    for (x, y) in pts:
        for t in range(thick):
            p = M(ramp, step if t < thick - 1 else lit, 1.0)
            put(v, x, y + t, p, pl)
            out.add((x, y + t))
    return out
