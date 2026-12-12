"""Film II: Frontier and Adventure: what the series' designs share, so ten adventure stills read as one set.

A weekday series from 2027-03-29: adventure film genres, each a scene of our own in the
genre's spirit. A western main street at noon, a cattle drive at sunset, two tall ships
trading cannon smoke, jungle ruins, a duel in the grass, a mountain temple in mist, a
caravan crossing moonlit dunes, an open desert road, a castle siege. Every still is
lit like wide-screen cinema: one clear light source (a hard sun, a low sun, the moon,
a lantern), long cast shadows, strong silhouettes, and atmosphere (dust, haze, mist,
smoke) worked in soft layers. Big warm skies: sunset oranges, dusty golds, moonlit blues.
Calm: few things move, and by little.

Genre, never franchise: no film's characters, costumes, shots, logos, title cards or
music; no readable text anywhere (signs carry marks, never letters); violence stays
off-panel (a standoff, smoke, a stone in flight, never wounds).

Pictures are painted in materials (paint_kit.py) or, more often in this series, composed
frame by frame as flat colours (hexof() gives a ramp's colour at a step) and press()ed:
the pixels the same in every frame go into the still scene, the ones that change into
one moving layer. That is the simple way for a picture whose motion is small soft things
over what is behind them (dust, haze, smoke, a tumbleweed, a swinging door).

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the
date at y 18, centred, so x 12-52, y 4-24 holds only the sky, running off the panel's
edges with no box. Shapes stay below row 26 or in the side columns (x 0-10, 54-63), and
nothing moves within a pixel of the clock's space (paint_kit.near_calm: x 10-54, rows
0-27); press() refuses it. The art version paints that space too and should feel
complete.

Every design in the series:
- clock in warm white and date in pale sun-gold (TEXT), the same on every design. The
  text is light, so the skies are deep where it sits (rows 4-25): text_contrast() checks
  both colours on all three skies and build() refuses a pair under MIN_TEXT_CONTRAST
  (4.5:1) on any of them. A design's own sky keeps rows 4-25 at least as deep as these;
  pale horizons and the sun's glow go below row 26 or in the art version;
- its sky from SKY_SUNSET, SKY_DAY or SKY_MOON (sky() paints one, with an optional glow);
- 16 to 20 frames at 120-200 ms, every loop seamless; a design whose one slow crossing
  (a tumbleweed, a rider) needs it may run to MAX_FRAMES (48), at about 1.4 s of upload
  a frame;
- the comfort rule: nothing blinks or changes brightness faster than twice a second at
  any pixel (MAX_HZ); no pixel goes on, off and on again (each change at least 12 in
  luma) in under 0.5 s; no more than FLASH_SHARE of the panel jumps 20 L* in one step.
  build() measures all three on the written scenes after the 240-colour palette fit:
  blink_report() and flicker_report(). The second is the library's flicker.py rule, so a
  design that passes build() passes flicker.py;
- motion in held poses (held()): a swinging door, a rolling tumbleweed, a galloping leg,
  a flag, each pose held long enough that a pixel cannot blink (min_hold());
- atmosphere from veil_frames() (dust(), haze(), mist(), smoke()): soft puffs that rise
  and fade once per pixel, checked by veil_problems();
- drifting particles (sparks, petals of ash, spray) from drift_frames(), checked by
  spacing_problems();
- long cast shadows from cast_shadow() on a GroundView: worked out in 3D from the sun's
  direction, so the shadows of everything standing on the ground agree, run parallel
  or converge on the horizon as real ones do, and stretch with a low sun; or, where the
  genre's image matters more than the geometry (two duellists' shadows reaching for each
  other along the ground), flat_shadow(): a figure's silhouette laid flat on the ground
  from its feet, long and slim, in any direction.

What the kit offers, beyond paint_kit (M, C, Plane, Version, glow, flicker, spaced, emit):
- put, rect, sprite, line, smoothstep, phase, make_ramp, hexof, shade: painting helpers;
- the fr_ ramps (below), the light colours SUN, MOON and LANTERN, and SHADOW_TINT;
- SKY_SUNSET, SKY_DAY, SKY_MOON (SKIES), sky(), sky_colour();
- GroundView, sun_dir(), cast_shadow(), flat_shadow(), lay_shadow(): long shadows on the ground;
- held(), min_hold(): poses held so nothing blinks;
- puff(), veil_frames(), veil_problems(), lay_veil() and the presets dust(), haze(),
  mist(), smoke(): soft atmosphere;
- particle_path(), drift_frames(), spacing_problems(), lay(): drifting particles;
- still_and_moving(), over(), press(): composed frames into a version's layers;
- text_contrast(), blink_report(), flicker_report(): the checks build() runs;
- build(slug, paint, meta, n, speed_ms): paint the face and the art version, write them,
  and check them all;
- key_frames(), seam_view(), panel_view(), crop_view(), review(): 8x zooms of key frames,
  the loop's seam, the 1x/2x panel view and a close-up of a moving part.

Ramps (shadow .. full light, 11 steps; hard daylight sits at about step 6-8, a moonlit
scene at 2-4): fr_sand (desert sand, dusty streets, dunes), fr_adobe (adobe and
terracotta walls, red rock), fr_wood (weathered, sun-greyed wood: false fronts,
boardwalks, ships' timbers), fr_gold (sky golds: sunlit haze, dust in low light, brass),
fr_sunset (sunset oranges and reds: clouds, glowing dust, a red sky's lit edges),
fr_moon (moonlit blues: night ground, shadowed walls, night water), fr_sea (open sea and
lagoon), fr_jungle (jungle greens: leaves, vines, moss), fr_stone (grey stone: temples,
castle walls, mountains), fr_hide (leather, saddles, horses, camels), fr_cloth (canvas,
sails, linen, dusters in the sun), fr_iron (iron and dark metal: rails, cannon, kettles),
fr_skin (people seen small). A design adds a ramp only for a material the kit lacks,
prefixed fr_ and named for the design.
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
                       in_calm, near_calm, emit, spaced, register_ramps)

# ---- the comfort rule

# No pixel brightens and dims faster than this.
MAX_HZ = 2.0
# The single-flicker rule (flicker.py): a pixel that goes on, off and on again, each change at
# least FLICKER_DELTA in luma (0-255), in under FLICKER_SECONDS.
FLICKER_DELTA = 12
FLICKER_SECONDS = 0.5
# No more than this share of the panel may jump 20 L* in one step (a flash).
FLASH_SHARE = 0.05
# The most frames a design may have (a slow crossing); most use 16-20.
MAX_FRAMES = 48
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
    """Paint a character grid at (x0, y0) into a composed frame f ({(x, y): colour}): each
    character in `legend` is that colour; any other character ('.', ' ') leaves the pixel."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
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
    Give five: a deep shadow, the shade, the material in soft light, its lit side, its
    brightest. Keep the series' look: shadows cool and deep (never black), light warm."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


def hexof(ramp, step):
    """The colour of `ramp` at `step` (rounded, clamped): for composing frames in flat colours."""
    return ramp_colour(ramp, step)


# Clock in warm white, date in pale sun-gold: the same on every design in the series.
TEXT = ('#FFF8EC', '#FFE0A0')

# ---- ramps: shadow .. full light, 11 steps

register_ramps({
    # desert sand and dusty streets: violet-brown in shadow, bleached cream in the sun
    'fr_sand':   make_ramp(['#3A2A30', '#7A5A46', '#B98E60', '#DDB886', '#F6E4BC']),
    # adobe, terracotta and red rock
    'fr_adobe':  make_ramp(['#3A1E20', '#76402E', '#AE6A48', '#D69A6C', '#F2C8A0']),
    # weathered wood, greyed by the sun: false fronts, boardwalks, wagons, ships' timbers
    'fr_wood':   make_ramp(['#261E24', '#52423E', '#86705E', '#B49E84', '#E2CEB0']),
    # sky golds: sunlit haze, dust in a low sun, brass, straw
    'fr_gold':   make_ramp(['#4A3014', '#9A6A1E', '#DCA636', '#F6D074', '#FFF2C6']),
    # sunset oranges and reds: clouds, glowing dust, a red sky's lit edges
    'fr_sunset': make_ramp(['#3E1220', '#8A2A2C', '#D05A30', '#F49446', '#FFD28A']),
    # moonlit blues: night ground, shadowed walls, night water
    'fr_moon':   make_ramp(['#080C20', '#1A284C', '#344E7E', '#6A88B4', '#C6D8EE']),
    # the open sea and a lagoon
    'fr_sea':    make_ramp(['#081E2C', '#123C54', '#1E687E', '#4AA0AC', '#B6E2DC']),
    # jungle greens: leaves, vines, moss
    'fr_jungle': make_ramp(['#0A1A14', '#163A24', '#2A6A30', '#5E9E3A', '#B8D86C']),
    # grey stone: temples, castle walls, mountains
    'fr_stone':  make_ramp(['#22202A', '#46424C', '#787270', '#A8A096', '#DCD4C4']),
    # leather and hide: saddles, holsters, horses, camels
    'fr_hide':   make_ramp(['#1E1014', '#462620', '#7A4A30', '#A87650', '#D8AC80']),
    # canvas, sails, linen; a pale duster in the sun
    'fr_cloth':  make_ramp(['#36323E', '#6A6470', '#A29A96', '#D2CABE', '#FAF4E6']),
    # iron and dark metal: rails, cannon, kettles, a gun-metal sheen
    'fr_iron':   make_ramp(['#101216', '#242830', '#3E444E', '#687078', '#A6ACB2']),
    # people seen small: faces and hands
    'fr_skin':   make_ramp(['#2A1614', '#5A3226', '#8E5A40', '#BC8462', '#E6B896']),
})

# Fixed colours that give light rather than take it, brightest first: the sun's disc and
# glare, the moon, a lantern's flame.
SUN = ['#FFFDF0', '#FFF2C4', '#FFDC8A', '#FFC060']
MOON = ['#FAF6E6', '#E6E2CE', '#C8C6B6', '#8E8E88']
LANTERN = ['#FFF4D0', '#FFD27A', '#F2A040', '#C26A22', '#6E3416']
# What a shadow on sunlit ground turns toward: the open sky's cool violet-blue.
SHADOW_TINT = '#2C2A4E'


def shade(c, depth=0.5, tint=SHADOW_TINT):
    """A colour in shadow: pushed `depth` of the way toward the sky-lit shadow tint, so a
    shadow on warm sand reads cool and deep, not grey."""
    return mix(c, tint, depth)


# ---- skies, top to bottom as (row, colour) stops; rows 4-25 deep enough for TEXT

# A sunset: deep violet at the top, plum and crimson behind the text, then fire orange and
# a gold horizon below row 26.
SKY_SUNSET = [(0, '#24183E'), (10, '#3A1E4E'), (25, '#742C4C'), (31, '#BC4438'), (40, '#EC7A3A'),
              (50, '#F8AE54'), (63, '#FFD88A')]
# A hard dusty day: deep cobalt at the zenith (the noon sky is deepest straight up), a
# clean blue behind the text, bleaching to dusty ochre at the horizon.
SKY_DAY = [(0, '#123A78'), (12, '#1A4A8E'), (25, '#24589C'), (30, '#5482AE'), (38, '#9CAEB2'),
           (48, '#D6C49E'), (63, '#E8D4A8')]
# A moonlit night: near-black navy at the top, moonlit blue toward the horizon.
SKY_MOON = [(0, '#060A1C'), (14, '#0C1430'), (25, '#16224A'), (36, '#26386A'), (50, '#3A5486'),
            (63, '#4A6698')]
SKIES = {'SKY_SUNSET': SKY_SUNSET, 'SKY_DAY': SKY_DAY, 'SKY_MOON': SKY_MOON}


def sky(v, stops=SKY_DAY, x0=0, x1=N - 1, y0=0, y1=N - 1, glow_at=None):
    """Paint the sky into the version's backdrop from (row, colour) stops. glow_at (x, y,
    radius, colour): a soft patch of light where the sun or moon is, as a gradient (paint a
    disc over it with SUN or MOON if it shows). On the face, keep the glow out of rows 4-25
    over x 12-52 or check the text on it."""
    for y in range(y0, y1 + 1):
        base = stops_colour(stops, y)
        for x in range(x0, x1 + 1):
            c = base
            if glow_at:
                gx, gy, gr, gc = glow_at
                d = math.hypot(x - gx, (y - gy) * 1.3)
                if d < gr:
                    c = mix(c, gc, 0.75 * (1 - d / gr) ** 1.6)
            v.back.put(x, y, C(c))


def sky_colour(stops, y):
    """The sky's colour at row y (for haze, a reflection, distant hills fading into it)."""
    return stops_colour(stops, y)


def aerial(c, stops, y, t):
    """A far thing's colour faded `t` (0..1) toward the sky at row y: the further, the paler."""
    return mix(c, sky_colour(stops, y), t)


# ---- long shadows: a ground plane seen in perspective, lit by the sun

def sun_dir(azimuth, elevation):
    """A unit vector pointing toward the sun, in GroundView's axes (X right, Y up, Z away from
    the viewer). azimuth, in degrees: 0 the sun straight behind the viewer (shadows run away
    from us and meet on the horizon), 90 the sun at the viewer's left (shadows run right),
    -90 at the right, 180 ahead of us (backlit: shadows come toward us). elevation: degrees
    above the horizon; the lower, the longer the shadows (a shadow is 1/tan(elevation)
    times as long as what casts it: 2x at 27 deg, 4x at 14 deg)."""
    a, e = math.radians(azimuth), math.radians(elevation)
    return (-math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e))


class GroundView:
    """A camera looking level along +Z over flat ground: the horizon on panel row `horizon`,
    the point straight ahead at column `cx`, f pixels for one metre at one metre's
    distance, the eye `eye` metres above the ground. Units are metres."""

    def __init__(self, horizon, cx, f, eye):
        self.horizon, self.cx, self.f, self.eye = horizon, cx, f, eye

    @classmethod
    def from_figure(cls, horizon, cx, foot_y, height_px, height_m=1.8, f=64.0):
        """The view in which a figure `height_m` tall standing on row foot_y is height_px
        pixels tall (the eye height follows)."""
        z = f * height_m / height_px
        return cls(horizon, cx, f, (foot_y - horizon) * z / f)

    def project(self, X, Y, Z):
        """Panel (x, y) of a point in the world."""
        return self.cx + self.f * X / Z, self.horizon + self.f * (self.eye - Y) / Z

    def ground(self, x, y):
        """The point on the ground (X, 0, Z) seen at panel (x, y), which must be below the horizon."""
        Z = self.f * self.eye / (y - self.horizon)
        return ((x - self.cx) * Z / self.f, 0.0, Z)

    def scale(self, foot_y):
        """Pixels per metre for something standing on row foot_y."""
        return (foot_y - self.horizon) / self.eye

    def upright(self, x, y, foot_y):
        """The world point of panel pixel (x, y) on an upright thing standing on row foot_y
        (a figure, a post): it is as far away as its foot."""
        Z = self.f * self.eye / (foot_y - self.horizon)
        return ((x - self.cx) * Z / self.f, self.eye - (y - self.horizon) * Z / self.f, Z)

    def vanishing(self, sun):
        """Where shadows cast away from the sun meet on the panel (None if they run parallel
        to the panel's plane)."""
        dx, dy, dz = (-sun[0], 0.0, -sun[2])
        if dz <= 1e-9:
            return None
        return (self.cx + self.f * dx / dz, self.horizon)


def cast_shadow(view, pixels, foot_y, sun, sub=4, clip=None):
    """The shadow an upright thing casts on the ground: `pixels` its panel pixels (a figure, a
    post, a barrel), standing on row foot_y, lit by the sun from direction `sun`
    (sun_dir()). Each pixel is sampled sub x sub, lifted to its place in the world, sent
    along the sun's rays to the ground and seen again: so the shadow joins at the foot,
    stretches with a low sun and converges on the horizon with every other shadow.
    clip(x, y): where the ground is (not behind a boardwalk, not off the street).
    Returns the set of shadowed panel pixels."""
    sx, sy, sz = sun
    out = set()
    for (x, y) in pixels:
        for i in range(sub):
            for j in range(sub):
                px, py = x + (i + 0.5) / sub, y + (j + 0.5) / sub
                if py > foot_y + 1:
                    continue
                X, Y, Z = view.upright(px, min(py, foot_y + 0.999), foot_y + 0.5)
                Y = max(0.0, Y)
                t = Y / sy
                gX, gZ = X - sx * t, Z - sz * t
                if gZ <= 0.1:
                    continue
                qx, qy = view.project(gX, 0.0, gZ)
                q = (int(math.floor(qx)), int(math.floor(qy)))
                if 0 <= q[0] < N and 0 <= q[1] < N and (clip is None or clip(*q)):
                    out.add(q)
    return out


def flat_shadow(pixels, foot_x, foot_y, toward=1, length=24.0, rise=1.0, squash=0.3, sub=4, clip=None):
    """The genre's long shadow, not the geometry's: an upright thing's silhouette (`pixels`,
    standing on row foot_y, its middle at column foot_x) laid flat on the ground from its
    feet and stretched along the row, toward +x (toward=1) or -x (-1). A pixel h rows above
    the feet lands h / height * `length` px along; the shadow climbs `rise` rows over its
    whole length (a hint of the ground running away), and the thing's width becomes the
    shadow's thickness, `squash` times as much, so it is long and slim: legs apart at the
    feet, then the coat, then the hat's brim at the tip. clip(x, y): where the ground is.
    Returns the set of shadowed panel pixels."""
    top = min(y for _, y in pixels)
    height = foot_y + 1 - top
    out = set()
    for (x, y) in pixels:
        for i in range(sub):
            for j in range(sub):
                px, py = x + (i + 0.5) / sub, y + (j + 0.5) / sub
                h = foot_y + 1 - py
                along = h / height * length
                sx = foot_x + toward * along
                sy = foot_y + 0.5 - rise * h / height + squash * (px - foot_x) * toward
                q = (int(math.floor(sx)), int(math.floor(sy)))
                if 0 <= q[0] < N and 0 <= q[1] < N and (clip is None or clip(*q)):
                    out.add(q)
    return out


def lay_shadow(f, shadow, depth=0.5, tint=SHADOW_TINT, keep=None):
    """Darken a composed frame where a shadow falls: each pixel pushed `depth` toward the cool
    shadow tint (shade()). keep(x, y): where it may fall (not on the thing that casts it)."""
    for q in shadow:
        if q in f and (keep is None or keep(*q)):
            f[q] = shade(f[q], depth, tint)


# ---- held poses: motion in steps, each held so nothing blinks

def min_hold(speed_ms, seconds=FLICKER_SECONDS):
    """The fewest frames a pose must be held so that a pixel going A, B, A takes at least
    `seconds`: two holds must span it."""
    return max(1, math.ceil(seconds / 2 / (speed_ms / 1000.0) - 1e-9))


def held(n, poses, holds, offset=0, speed_ms=None):
    """Which pose shows at each of n frames: `poses` in turn, pose i held holds[i] frames
    (or `holds` frames each), the sequence looping and shifted `offset` frames. The holds
    must add up to n. Given speed_ms it refuses a hold shorter than min_hold(speed_ms)."""
    hs = list(holds) if isinstance(holds, (list, tuple)) else [holds] * len(poses)
    if sum(hs) != n:
        raise ValueError(f'held: holds {hs} add up to {sum(hs)}, not {n}')
    if speed_ms is not None and min(hs) < min_hold(speed_ms):
        raise ValueError(f'held: a hold of {min(hs)} frames at {speed_ms} ms is under '
                         f'{min_hold(speed_ms)}, so a pixel could blink')
    seq = [p for p, h in zip(poses, hs) for _ in range(h)]
    return [seq[(k - offset) % n] for k in range(n)]


# ---- atmosphere: soft veils of dust, haze, mist and smoke

def puff(start, x, y, life, rx, ry=None, vx=0.0, vy=0.0, grow=0.0, peak=0.5, colour='#FFFFFF', wave=None):
    """One soft puff of a veil: born at frame `start` at (x, y), it lives `life` frames,
    moving (vx, vy) px a frame and growing `grow` px a frame across (rx, ry its radii; a
    flat band of haze has a big rx and a small ry). Its strength rises and falls once over
    its life, a half sine peaking at `peak` (0..1, the share of its colour laid over what
    is behind). wave (amp, wavelength): its centre row waves along x (a band of heat haze)."""
    return dict(start=start, x=x, y=y, life=life, rx=rx, ry=ry if ry is not None else rx, vx=vx, vy=vy,
                grow=grow, peak=peak, colour=colour, wave=wave)


def veil_frames(puffs, n, levels=6, keep=None):
    """A veil's frames from its puffs: n frames of {(x, y): (alpha, colour)}. Each puff's
    alpha at a pixel is its strength that frame times a soft round falloff; where puffs
    overlap the strongest wins. Alphas are rounded to `levels` steps (so a pixel holds a
    level for a few frames rather than creeping), and a pixel under half a step is left
    out. keep(x, y): where the veil may show. A life longer than the loop wraps round it."""
    out = [dict() for _ in range(n)]
    for p in puffs:
        for i in range(p['life']):
            env = p['peak'] * math.sin(math.pi * (i + 0.5) / p['life'])
            cx, cy = p['x'] + p['vx'] * i, p['y'] + p['vy'] * i
            rx = p['rx'] + p['grow'] * i
            ry = p['ry'] + p['grow'] * i * p['ry'] / max(0.1, p['rx'])
            k = (p['start'] + i) % n
            amp, wl = p['wave'] or (0.0, 1.0)
            pad = int(abs(amp)) + 2
            for y in range(int(math.floor(cy - ry - pad)), int(math.ceil(cy + ry + pad)) + 1):
                for x in range(int(math.floor(cx - rx - 1)), int(math.ceil(cx + rx + 1)) + 1):
                    if not (0 <= x < N and 0 <= y < N) or (keep and not keep(x, y)):
                        continue
                    yc = cy + amp * math.sin(2 * math.pi * x / wl)
                    d2 = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - yc) / ry) ** 2
                    if d2 >= 1.0:
                        continue
                    a = env * (1 - d2) ** 1.5
                    a = round(a * levels) / levels
                    if a <= 0:
                        continue
                    if a > out[k].get((x, y), (0, None))[0]:
                        out[k][(x, y)] = (a, p['colour'])
    return out


def veil_problems(frames, n=None, gap=3):
    """The veil rule: each pixel's alpha round the loop must rise and fall once per visit (no
    up, down, up again inside a visit), with at least `gap` clear frames between one visit
    and the next. Returns [(pixel, what)] that break it; empty is a pass."""
    n = n or len(frames)
    seqs = {}
    for k, f in enumerate(frames):
        for q, (a, _) in f.items():
            seqs.setdefault(q, [0.0] * n)[k] = a
    bad = []
    for q, s in seqs.items():
        if all(a > 0 for a in s):
            # never clear: it must still rise and fall only once round the loop
            lo = min(range(n), key=lambda k: s[k])
            r = [s[(lo + j) % n] for j in range(n)]
            pk = r.index(max(r))
            if not (all(r[i] <= r[i + 1] for i in range(pk)) and all(r[i] >= r[i + 1] for i in range(pk, n - 1))):
                bad.append((q, f'{r}: it rises and falls more than once a loop'))
            continue
        dark = next(k for k in range(n) if s[k] == 0)
        order = [s[(dark + j) % n] for j in range(n)]
        runs, cur, gaps, since = [], [], [], 0
        for a in order:
            if a > 0:
                if not cur and runs:
                    gaps.append(since)
                cur.append(a)
                since = 0
            else:
                if cur:
                    runs.append(cur)
                    cur = []
                since += 1
        if cur:
            runs.append(cur)
        if len(runs) > 1:
            gaps.append(since + next(i for i, a in enumerate(order) if a > 0))
        for r in runs:
            pk = r.index(max(r))
            if not (all(r[i] <= r[i + 1] for i in range(pk)) and all(r[i] >= r[i + 1] for i in range(pk, len(r) - 1))):
                bad.append((q, f'{r}: it dims and brightens again within one visit'))
                break
        if len(runs) > 1 and min(gaps) < gap:
            bad.append((q, f'shown again {min(gaps)} frames after it cleared (needs {gap})'))
    return bad


def lay_veil(f, veil, behind=None):
    """Lay one frame of a veil over a composed frame: each pixel its colour mixed `alpha` over
    what is there (or behind(x, y), the sky in the backdrop, where the frame has nothing).
    Returns a new frame."""
    out = dict(f)
    for q, (a, c) in veil.items():
        under = out.get(q) or (behind(*q) if behind else None)
        if under:
            out[q] = mix(under, c, a)
    return out


def _even(count, n, seed):
    """`count` start frames spread evenly round a loop of n, from a seeded offset."""
    off = random.Random(seed).random() * n / max(1, count)
    return [int(off + j * n / count) % n for j in range(count)]


def dust(n, area, count, colour, seed=1, peak=0.35, size=(2.5, 1.5), rise=0.12, wind=0.2, grow=0.08, life=None):
    """Dust lifting off the ground: `count` puffs born along the foot of `area` (x0, y0, x1,
    y1 inclusive) at evenly spread times, each rising `rise` px a frame and drifting `wind`
    px a frame, growing as it thins. colour: sunlit dust (fr_sand or fr_gold light), glowing
    dust in a low sun (fr_sunset). Returns puffs for veil_frames()."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    life = life or max(4, int(n * 0.75))
    out = []
    for j, s in enumerate(_even(count, n, seed)):
        x = x0 + (j + rnd.random()) * (x1 - x0 + 1) / count
        y = y1 - rnd.random() * max(0, (y1 - y0) * 0.3)
        out.append(puff(s, x, y, life, size[0], size[1], vx=wind, vy=-rise, grow=grow, peak=peak, colour=colour))
    return out


def haze(n, x0, x1, y_bottom, y_top, count, colour, seed=2, peak=0.18, thick=1.2, wave=(0.6, 9.0), width=None):
    """Heat haze: thin wavering bands of pale light rising slowly from row y_bottom to row
    y_top over hot ground, each living the whole loop, at evenly spread times. The bands
    sit side by side across x0..x1, each `width` px wide (default: the span shared out, so
    no two cross the same pixel; a wider band overlaps its neighbours and veil_problems()
    may refuse it). Keep peak low (0.1-0.25): a shimmer, not a fog. Returns puffs for
    veil_frames()."""
    rnd = random.Random(seed)
    span = x1 - x0 + 1
    width = width or span / count
    out = []
    for j, s in enumerate(_even(count, n, seed)):
        cx = x0 + (j + 0.5) * span / count
        out.append(puff(s, cx, y_bottom, n, width / 2, thick, vy=-(y_bottom - y_top) / n, peak=peak,
                        colour=colour, wave=(wave[0], wave[1] * (0.8 + 0.4 * rnd.random()))))
    return out


def mist(n, area, count, colour, seed=3, peak=0.3, size=(7.0, 2.0), drift=0.25, rise=0.03):
    """Mist lying in a valley or over water: wide low puffs drifting `drift` px a frame across
    `area` (x0, y0, x1, y1) and lifting a little, each living the whole loop. Returns puffs
    for veil_frames()."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    out = []
    for j, s in enumerate(_even(count, n, seed)):
        x = x0 + (j + rnd.random()) * (x1 - x0 + 1) / count
        y = y0 + rnd.random() * (y1 - y0)
        out.append(puff(s, x, y, n, size[0], size[1], vx=drift, vy=-rise, grow=0.05, peak=peak, colour=colour))
    return out


def smoke(n, x, y, count, colour, seed=4, peak=0.5, size=1.2, rise=0.45, drift=0.15, grow=0.12, life=None):
    """Smoke from a source at (x, y) (a chimney, a campfire, a cannon's mouth, a train): puffs
    leaving it at evenly spread times, rising `rise` px a frame, leaning `drift` px a frame
    downwind, swelling `grow` px a frame as they thin. A cannon's shot is a slow bloom: one
    big puff with a short rise, never a white frame. Returns puffs for veil_frames()."""
    life = life or n
    return [puff(s, x, y, life, size, size, vx=drift, vy=-rise, grow=grow, peak=peak, colour=colour)
            for s in _even(count, n, seed)]


# ---- drifting particles: sparks, spray, ash, petals

def cover(c, o, size):
    """How much of pixel column (or row) o a thing centred at c, `size` across, covers (0..1)."""
    return max(0.0, min(c + size / 2, o + 1) - max(c - size / 2, o))


def particle_path(start, x, y, legs, colour, edge=None, size=(1.8, 1.0), fade=2, sway=None):
    """One particle for drift_frames(): it appears at frame `start` at (x, y) and moves along
    `legs`, a list of (frames, dx, dy) moved each frame of that leg, a leg with dx = dy = 0
    a hold. It fades in over its first `fade` frames and out over its last, holding still
    while it does. sway (amp, period in frames) rocks it side to side while it falls.
    colour: its full colour; edge: the colour a half-covered pixel takes (default colour)."""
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
    """Particles (particle_path()) drawn at sub-pixel places over a loop of n frames, each
    covering a small box (its size). A pixel it covers by 0.6 of the most a pixel can be is
    its full colour, by 0.2 its half level (the edge colour over what is behind): two levels
    only, so it keeps its hue and a particle moving straight brightens a pixel once and dims
    it once. keep(x, y): where it may show. Returns (frames, lit): n frames of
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
    form runs that rise and fall once, with at least `gap` dark frames between one run and
    the next. Returns [(pixel, what)] that break it; empty is a pass."""
    frames = [dict() for _ in range(n)]
    for q, ks in lit.items():
        for k, lv in ks.items():
            frames[k][q] = (lv, None)
    return veil_problems(frames, n, gap)


def _luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def lay(frame, drift, edge_mix=0.6, behind=None):
    """Composite one frame of drift_frames() onto a composed frame: a full pixel is the
    particle's colour, a half one its edge colour laid `edge_mix` over what is behind,
    kept between the two in brightness so a pixel never dips before it brightens.
    behind(x, y): the colour where the frame has none. Returns a new frame."""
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


def press(v, frames, name='scene', role='anim', plane=None):
    """Print a composed picture into a version: n frames of {(x, y): '#rrggbb'}, flattened.
    Pixels the same in every frame go into the still scene (or `plane`) as fixed colours;
    the ones that change go into one layer `name` with `role`. On the face nothing is
    printed in the clock's space, and a changing pixel beside it (paint_kit.near_calm) is
    refused."""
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


# ---- the build and its checks

def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), write and check both (verify,
    pixoo check, the night checks), then the series' own: the text's contrast on every
    series sky and on the panel as drawn, how fast each pixel blinks and the flash share (blink_report), and the
    single-flicker rule (flicker_report). Prints 'frontier checks: clean' when all pass.
    Returns (path, problems, code); problems lists every finding. background: under
    everything (default: the day sky's top). keep: colours kept exact in the 240-colour fit."""
    if not 16 <= n <= MAX_FRAMES or not 120 <= speed_ms <= 200:
        raise ValueError(f'{n} frames at {speed_ms} ms: the series uses 16-{MAX_FRAMES} frames at 120-200 ms')
    bg = background or {"gradient": [SKY_DAY[0][1], SKY_DAY[2][1]]}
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
        for kind, low in panel_contrast(sc, fr).items():
            print(f'{name} {kind} on the panel: {low:.1f}:1 at its lowest')
            if low < MIN_TEXT_CONTRAST:
                found.append(f'{name}: {kind} on the panel: {low:.1f}:1, under {MIN_TEXT_CONTRAST:g}:1')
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
    print('frontier checks:', found or 'clean')
    return path, problems + found, code


def finish(problems, code):
    """End a generator: exit 1 when build() found a problem or `pixoo check` failed, so
    regenerate.py reports the design as failed instead of finishing it."""
    if problems or code:
        print('PROBLEMS:', problems, 'check exit', code)
        sys.exit(1)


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


def panel_contrast(sc, frames):
    """The clock's and the date's lowest contrast with the pixels drawn under and beside their
    strokes, over every frame: {kind: contrast}. frames: the scene rendered without its text."""
    out = {}
    for item in sc.get('device_text', []):
        alone = dict(sc, device_text=[dict(item, color='#FFFFFF')], layers=[], background='#000000', frames=1)
        ink = np.any(render_frames(alone)[0] != 0, axis=2)
        near = np.pad(ink, 1)
        near = np.any([np.roll(near, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)[1:-1, 1:-1]
        under = np.unique(np.stack(frames)[:, near].reshape(-1, 3), axis=0)
        out[item['kind']] = min(contrast(rgb(item['color']), tuple(int(v) for v in c)) for c in under)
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
    two of its peaks of `swing` L*, or one a loop when it peaks once."""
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
    """The single-flicker rule, as the library's flicker.py measures it: every pixel whose luma
    (0.299 R + 0.587 G + 0.114 B) goes on, off and on again, each change at least `delta`,
    in under `seconds`, round the loop. Returns {(x, y): its shortest such cycle in
    seconds}; empty is a pass."""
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
    """The listed frames of a version side by side at `scale` (8: a panel pixel is 8 px), each
    numbered, as keys-<version>.png (or `name`) in the design's folder."""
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
    side by side: a door swinging or a tumbleweed rolling, too small to follow in the full
    zooms. Writes crop-<version>.png (or `name`)."""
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
