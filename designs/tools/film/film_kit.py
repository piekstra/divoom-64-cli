"""Film I: After Dark: what the series' designs share, so ten film stills read as one set.

Ten stills from film genres at night: noir (an office, an alley), the heist, the
mystery train, the spy, the haunted house, the drive-in, the gothic castle, the
laboratory, the speakeasy. Every still is lit the same way: deep shadow, cool in
the dark and warm where wood and skin catch what light there is, and one strong
light that moves (a blinking neon sign, a streetlamp in the rain, a searchlight,
a projector beam, lightning, a lamp swinging). It falls hard: through blinds as
stripes, in a cone, in the shape of a window; on wet ground it doubles as a
reflection. Rain runs through most of them.

Pictures are painted in materials (paint_kit.py), as Winter Nights and the
Coffee Bar are: a pixel names a ramp (a material's colours from shadow to full
light), the step it sits at in the night's own dim light, and how squarely it
faces the light. Two kinds of light act on it: a light adds ramp steps, and a
tint adds a colour on top (a neon sign's red on everything it reaches). A light
whose strength changes from frame to frame (a sign that blinks) makes the
pixels it changes into the `light` layer, so it never counts as movement next
to the clock.

A hard light that falls through something (blinds, a window's panes, a cone) is
worked out in 3D, so its pattern follows the surfaces it lands on: it slants on
a wall and bends over the edge of a desk. A Camera turns the panel into a view
of a room (X right, Y up, Z toward the viewer, in any unit), the room's
surfaces are axis-aligned rectangles (room(), box()), and a PointLight shining
through Apertures (an opening with slats() or panes()) and past occluders gives
each pixel the share of it that it gets (cover()). projected() turns that into
a light and a tint that follow a blink(). Where a picture wants the graphic look
(a few bold bars, flat colour on each surface) bands() draws them straight on the
panel instead, and projected() lights them the same way.

Layout every face keeps (the panel draws the time and date): the clock at y 6
and the date at y 18, centred, so x 12-52, y 4-24 holds only the backdrop: a
night sky, a dark wall, the shadow of a room. The moving light never reaches
it. The art version paints that space too.

Layers, bottom first: the backdrop (sky or wall, which may fill the clock's
space; bg), the still picture (bg), the pixels the light changes (light: the
striped neon, a lamp), then each moving thing (anim: rain, smoke, a figure;
a neon tube's own pixels are a `light` layer too).

Every design in the series:
- clock in silver-screen white and date in neon rose (TEXT), on a dark backdrop;
- 16 frames (at most 20) at 120-200 ms;
- its night from the ramps here; its moving light from NEON (a sign), LAMP (a
  bulb, a streetlamp) or a projector's white, with the tint in GLOW;
- rain from rain_on_glass(), rainfall(), splashes() and ripples(), drawn over
  the picture with over(); wet ground from reflection(); smoke from smoke().
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import NightBuilder, color_sprite, fit_palette, rgb, hexc, mix, contrast  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, glow, flicker, Version,  # noqa: E402,F401
                       in_calm, near_calm, emit, spaced)

# Clock in silver-screen white, date in neon rose: the same on every design in the series.
TEXT = ('#EEF0F6', '#FF7A8A')

# ---- ramps: shadow .. full light, 11 steps; a night's dim light sits at about step 2-3

paint_kit.register_ramps({
    # walls and rooms
    'plaster':   ['#0A0A10', '#131219', '#1C1A22', '#24212A', '#2C2832', '#423A40',
                  '#564B4E', '#6A5C5C', '#8B7C76', '#AA9B90', '#C8B8A8'],
    'panelling': ['#080608', '#110B0C', '#1A100F', '#221513', '#2A1A16', '#3E271D',
                  '#513424', '#63402A', '#7F5536', '#9A6A42', '#B47E4E'],
    'oak':       ['#0A0808', '#150F0D', '#1F1511', '#291C16', '#33221A', '#4C3322',
                  '#63432A', '#7A5232', '#9A6E45', '#BA8A57', '#D8A468'],
    'brick':     ['#0E0809', '#1A0D0D', '#251212', '#301716', '#3A1C1A', '#532921',
                  '#6B3428', '#82402E', '#9A5139', '#B16044', '#C8704E'],
    'stone':     ['#09090C', '#111115', '#18181D', '#1F1F24', '#26262C', '#38373E',
                  '#49484F', '#5A5860', '#78747C', '#949096', '#B0AAB0'],
    # the street: wet asphalt is cool and dark until a light lands on it
    'asphalt':   ['#06070B', '#0C0E14', '#12151C', '#181C24', '#1E222C', '#2D323D',
                  '#3C414E', '#4A505E', '#666D7B', '#808897', '#9AA2B2'],
    'iron':      ['#050608', '#090A0E', '#0D0F13', '#121419', '#16181E', '#23252D',
                  '#2F323B', '#3A3E48', '#555964', '#6E737E', '#868C98'],
    # metals and glass
    'brass':     ['#100A06', '#1F1509', '#2D1E0D', '#3A2810', '#5C4118', '#7C5920',
                  '#9A7028', '#BE933D', '#E0B450', '#F0D286', '#FFF0B8'],
    'chrome':    ['#07080C', '#12141A', '#1C1F27', '#262A34', '#3F4450', '#565D6B',
                  '#6C7484', '#9199A8', '#B4BCCA', '#D7DBE5', '#F8FAFF'],
    'steel':     ['#08090A', '#101212', '#181A1A', '#1F2221', '#262A28', '#3A3E3C',
                  '#4C524E', '#5E6460', '#7B817A', '#979D94', '#B2B8AC'],
    'glass':     ['#0A0E14', '#11181F', '#192129', '#1F2933', '#26323C', '#3E4D58',
                  '#546773', '#6A808C', '#95A6AF', '#BDCBD1', '#E4EEF2'],
    'amber':     ['#100604', '#1F0D05', '#2D1307', '#3A1A08', '#5C2F0D', '#7C4213',
                  '#9A5418', '#BE7326', '#E09034', '#F0B561', '#FFD88A'],
    'banker':    ['#03100A', '#051B10', '#072616', '#09301C', '#0C3A22', '#145633',
                  '#1B7143', '#228A52', '#48AB73', '#6BCB92', '#8CEAB0'],
    # things people own
    'bakelite':  ['#040406', '#08080B', '#0D0D11', '#111117', '#16161C', '#24252D',
                  '#31333D', '#3E404C', '#626571', '#848794', '#A4A8B6'],
    'paper':     ['#101016', '#1C1B21', '#27262C', '#323036', '#3C3A40', '#5D5A59',
                  '#7C7771', '#9A9488', '#BAB4A7', '#DAD4C5', '#F8F2E2'],
    'manila':    ['#100A06', '#1C140B', '#281E10', '#332715', '#3E301A', '#614E2D',
                  '#816B3F', '#A08650', '#BDA36A', '#DABF82', '#F6DA9A'],
    'leather':   ['#0A0506', '#140809', '#1D0C0C', '#26100F', '#2E1412', '#441E19',
                  '#5A2720', '#6E3026', '#894232', '#A3533D', '#BC6448'],
    'velvet':    ['#0C0408', '#18060D', '#240812', '#2F0A17', '#3A0C1C', '#561226',
                  '#711830', '#8A1E3A', '#A83350', '#C44764', '#E05A78'],
    # what people wear, and people in shadow
    'felt':      ['#090809', '#120F10', '#1A1617', '#221D1E', '#2A2424', '#3C3432',
                  '#4D433F', '#5E524C', '#796C61', '#938476', '#AC9C8A'],
    'gabardine': ['#0C0A08', '#18140F', '#241E15', '#2F271C', '#3A3022', '#564832',
                  '#715E41', '#8A7450', '#A8926A', '#C6B084', '#E2CC9C'],
    'suit':      ['#07070A', '#0D0D12', '#13141A', '#181A21', '#1E2028', '#2D2F3A',
                  '#3B3E4B', '#484C5C', '#606476', '#767C8E', '#8C92A6'],
    'skin':      ['#100A0A', '#1B1111', '#261717', '#301E1E', '#3A2424', '#563832',
                  '#714A3F', '#8A5C4C', '#AC7C66', '#CC9B80', '#ECB898'],
})
RAMPS = paint_kit.RAMPS

# ---- lights: fixed colours that give light rather than take it

# A neon tube, brightest first: its core, the tube, its glow, the halo on what is
# behind it, and the dead glass when it is off.
NEON = {
    'red':     ['#FFE4E2', '#FF4658', '#D21E3C', '#5E0E20', '#3A1A20'],
    'teal':    ['#E2FFFA', '#3CF2E2', '#12B4B4', '#0A4648', '#1A3234'],
    'amber':   ['#FFF4D8', '#FFB838', '#D87A14', '#5A3008', '#3A2A18'],
    'magenta': ['#FFE2F8', '#FF4AD2', '#C2209E', '#4E0C46', '#361C32'],
}
# The tint each light adds to the materials it falls on, at full strength.
GLOW = {'red': '#C4142E', 'teal': '#0C9C9E', 'amber': '#B4600C', 'magenta': '#A0168A',
        'lamp': '#8A5A1A', 'moon': '#2A3A5A', 'projector': '#9A9AA4'}
# A warm bulb (a desk lamp, a streetlamp), bright .. dim.
LAMP = ['#FFF6DC', '#FFE6A6', '#FFCC76', '#F2A450', '#C87A34', '#8A4E22', '#4E2C16']

# The night behind the clock: a dark room's wall and a city sky, top to bottom as
# (row, colour) stops. The top 26 rows are dark in all of them, so the clock and
# date sit on the same dark.
WALL_TOP = [(0, '#0B0A10'), (26, '#121118')]
SKY_CITY = [(0, '#05060C'), (12, '#0A0C18'), (26, '#121628'), (44, '#1E2034'), (63, '#2C2638')]
SKY_STORM = [(0, '#06060C'), (14, '#0C0E1A'), (26, '#141A2A'), (44, '#1E2636'), (63, '#283040')]
BACKGROUND = {"gradient": [WALL_TOP[0][1], WALL_TOP[-1][1]]}


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), then write and check both.
    background: the scene's own background under everything (default: the dark wall)."""
    return paint_kit.build(slug, paint, meta, text, background or BACKGROUND, n=n, speed_ms=speed_ms, keep=keep)


def backdrop(v, stops, x0=0, x1=N - 1, y0=0, y1=N - 1):
    """Paint a gradient of (row, colour) stops into the backdrop (a dark wall, the sky)."""
    for y in range(y0, y1 + 1):
        c = stops_colour(stops, y)
        for x in range(x0, x1 + 1):
            v.back.put(x, y, C(c))


# ---- blinking: a light's strength each frame, 0..1

def blink(n, pattern='########.+...###'):
    """A sign's strength per frame from a pattern of '#' (on), '+' (half), '-' (a
    quarter) and '.' (off), stretched or cut to n frames. The default stays on,
    stutters (off, half on, off) and goes dark a beat before it comes back."""
    lv = {'#': 1.0, '+': 0.5, '-': 0.25, '.': 0.0}
    return [lv[pattern[int(k * len(pattern) / n)]] for k in range(n)]


def hum(n, depth=0.08, seed=1):
    """A light that is always on but not quite steady (a tube's buzz, a bulb on a
    long wire): strength per frame, looping."""
    return [1.0 - depth * (0.5 + 0.5 * math.sin(2 * math.pi * (k / n + seed * 0.37))) for k in range(n)]


# ---- a room in 3D, for light that falls through things

AX = {'x': 0, 'y': 1, 'z': 2}


class Camera:
    """A pinhole camera looking along -Z: the eye at `eye` (X right, Y up, Z toward the
    viewer, in any unit), the vanishing point of everything running away from the
    viewer at panel pixel `vp`, and f pixels for one unit at one unit's distance."""

    def __init__(self, eye, vp, f):
        self.eye = eye
        self.vx, self.vy = vp
        self.f = f

    def project(self, X, Y, Z):
        ex, ey, ez = self.eye
        d = ez - Z
        return self.vx + self.f * (X - ex) / d, self.vy - self.f * (Y - ey) / d

    def scale(self, Z):
        """Pixels per unit at depth Z."""
        return self.f / (self.eye[2] - Z)

    def ray(self, x, y):
        """The ray through panel point (x, y) (a pixel's centre is x + 0.5)."""
        return self.eye, ((x - self.vx) / self.f, -(y - self.vy) / self.f, -1.0)

    def on(self, x, y, axis, at):
        """The point where the ray through (x, y) meets the plane `axis` = at, or None."""
        o, d = self.ray(x, y)
        a = AX[axis]
        if abs(d[a]) < 1e-9:
            return None
        t = (at - o[a]) / d[a]
        return None if t <= 0 else tuple(o[i] + d[i] * t for i in range(3))


class Rect:
    """An axis-aligned rectangle in the room: the plane `axis` = at, between lo and hi on
    the other two axes (in x, y, z order), facing `normal` (+1 or -1 along its axis)."""

    def __init__(self, name, axis, at, lo, hi, normal):
        self.name, self.axis, self.at, self.lo, self.hi, self.normal = name, AX[axis], at, lo, hi, normal

    def hit(self, o, d, t_max=None):
        a = self.axis
        if abs(d[a]) < 1e-12:
            return None
        t = (self.at - o[a]) / d[a]
        if t <= 1e-6 or (t_max is not None and t >= t_max):
            return None
        p = [o[i] + d[i] * t for i in range(3)]
        for j, i in enumerate(i for i in range(3) if i != a):
            if not (self.lo[j] - 1e-9 <= p[i] <= self.hi[j] + 1e-9):
                return None
        return t, p

    def facing(self, d):
        """Does a ray running along d strike this rectangle's front?"""
        return d[self.axis] * self.normal < 0


def box(name, x0, x1, y0, y1, z0, z1):
    """A solid box as six rectangles named name:left, :right, :bottom, :top, :back, :front."""
    return [Rect(name + ':left', 'x', x0, (y0, z0), (y1, z1), -1), Rect(name + ':right', 'x', x1, (y0, z0), (y1, z1), 1),
            Rect(name + ':bottom', 'y', y0, (x0, z0), (x1, z1), -1), Rect(name + ':top', 'y', y1, (x0, z0), (x1, z1), 1),
            Rect(name + ':back', 'z', z0, (x0, y0), (x1, y1), -1), Rect(name + ':front', 'z', z1, (x0, y0), (x1, y1), 1)]


def room(w, h, d):
    """The inside of a room from X 0..w, Y 0..h (floor to ceiling), Z 0..d (the back wall
    to behind the viewer): back, floor, ceiling, left and right, facing in."""
    return [Rect('back', 'z', 0, (0, 0), (w, h), 1), Rect('floor', 'y', 0, (0, 0), (w, d), 1),
            Rect('ceiling', 'y', h, (0, 0), (w, d), -1), Rect('left', 'x', 0, (0, 0), (h, d), 1),
            Rect('right', 'x', w, (0, 0), (h, d), -1)]


class Scene3D:
    """What the camera sees: the nearest rectangle along each pixel's ray."""

    def __init__(self, cam, rects):
        self.cam, self.rects = cam, list(rects)

    def hit(self, x, y):
        o, d = self.cam.ray(x, y)
        best = None
        for r in self.rects:
            if not r.facing(d):
                continue
            h = r.hit(o, d)
            if h and (best is None or h[0] < best[0]):
                best = (h[0], h[1], r)
        return best

    def surfaces(self):
        """{(x, y): (rect name, (X, Y, Z))} at each pixel's centre."""
        out = {}
        for y in range(N):
            for x in range(N):
                h = self.hit(x + 0.5, y + 0.5)
                if h:
                    out[(x, y)] = (h[2].name, tuple(h[1]))
        return out


def slats(period, width, top, bottom=None):
    """Venetian blinds hung from `top`: a slat `width` deep every `period` units down to
    `bottom` (None: all the way), below which the glass is clear (blinds part raised).
    The bars of an Aperture: True where a point (X, Y, Z) is on a slat."""
    def f(q):
        if bottom is not None and q[1] < bottom:
            return False
        return (top - q[1]) % period < width
    return f


def panes(axis_u, u0, pw, axis_v, v0, ph, bar):
    """A window's glazing bars: panes pw x ph from (u0, v0) along axes axis_u and axis_v
    ('x', 'y' or 'z'), bars `bar` wide. The bars of an Aperture."""
    iu, iv = AX[axis_u], AX[axis_v]

    def f(q):
        du, dv = (q[iu] - u0) % pw, (q[iv] - v0) % ph
        return du < bar / 2 or du > pw - bar / 2 or dv < bar / 2 or dv > ph - bar / 2
    return f


class Aperture:
    """An opening in the plane `axis` = at that light passes through: from lo to hi on
    the other two axes (in x, y, z order), less its bars(point)."""

    def __init__(self, axis, at, lo, hi, bars=None):
        self.axis, self.at, self.lo, self.hi, self.bars = AX[axis], at, lo, hi, bars

    def passes(self, p, s):
        """Does the segment from p to s cross the plane inside the opening, off its bars?
        None if it does not cross the plane at all."""
        a = self.axis
        if (p[a] - self.at) * (s[a] - self.at) > 0:
            return None
        t = (self.at - p[a]) / (s[a] - p[a])
        q = [p[i] + (s[i] - p[i]) * t for i in range(3)]
        u, v = (q[i] for i in range(3) if i != a)
        if not (self.lo[0] <= u <= self.hi[0] and self.lo[1] <= v <= self.hi[1]):
            return False
        return not (self.bars and self.bars(q))


class PointLight:
    """A light at `source` that reaches the room only through its apertures (the walls
    hold the rest back) and not past the occluders (rectangles in the way)."""

    def __init__(self, source, apertures, occluders=()):
        self.s, self.apertures, self.occluders = source, apertures, list(occluders)

    def reaches(self, p, rect=None, skip=None):
        s = self.s
        d = [s[i] - p[i] for i in range(3)]
        if rect is not None and d[rect.axis] * rect.normal <= 0:
            return False      # the light is behind this surface
        crossed = False
        for ap in self.apertures:
            r = ap.passes(p, s)
            if r is False:
                return False
            crossed = crossed or bool(r)
        if not crossed:
            return False
        for o in self.occluders:
            if o is rect or (rect is not None and o.name.split(':')[0] == rect.name.split(':')[0]):
                continue
            if skip and o.name.split(':')[0] == skip:
                continue
            if o.hit(p, d, 1.0):
                return False
        return True

    def facing(self, p, rect, shade):
        """How squarely the light strikes rect at p, to the power `shade` (0: all alike)."""
        if not shade:
            return 1.0
        d = [self.s[i] - p[i] for i in range(3)]
        ln = math.sqrt(sum(c * c for c in d)) or 1.0
        return max(0.0, d[rect.axis] * rect.normal / ln) ** shade

    def cover(self, scene, pixels=None, sub=2, shade=0.0, soft=0.5):
        """{(x, y): 0..1}: how much of the light each pixel gets, from sub x sub rays. A pixel
        the light only partly covers keeps `soft` of it at half cover (1: all of it, 0:
        none, so edges stay hard); with shade > 0 a surface the light grazes gets less
        (Lambert's cosine to that power)."""
        pts = pixels if pixels is not None else [(x, y) for y in range(N) for x in range(N)]
        return self._cover(pts, lambda x, y: scene.hit(x, y), sub, shade, soft)

    def cover_on(self, cam, pixels, axis, at, normal, sub=2, shade=0.0, soft=0.5, skip=None):
        """The same for pixels of a thing drawn flat, standing on the plane `axis` = at and
        facing `normal`; skip: the name of its own occluder box, which must not shade it."""
        r = Rect('proxy', axis, at, (-1e9, -1e9), (1e9, 1e9), normal)

        def hit(x, y):
            p = cam.on(x, y, axis, at)
            return (0, p, r) if p else None
        return self._cover(pixels, hit, sub, shade, soft, skip)

    def _cover(self, pts, hit, sub, shade, soft, skip=None):
        out = {}
        for (x, y) in pts:
            got, lit = 0, 0.0
            for i in range(sub):
                for j in range(sub):
                    h = hit(x + (i + 0.5) / sub, y + (j + 0.5) / sub)
                    if h and self.reaches(h[1], h[2], skip):
                        got += 1
                        lit += self.facing(h[1], h[2], shade)
            if got:
                g = got / (sub * sub)
                g = 1.0 if g >= 0.99 else g * soft * 2 if g < 0.5 else soft + (g - 0.5) * (2 - 2 * soft)
                out[(x, y)] = g * lit / got
        return out


def projected(v, cover, steps, tint, levels, tint_strength=0.85):
    """Add a projected light to v: `steps` ramp steps and the tint colour where cover
    (a PointLight's) says it lands, scaled by levels[k] (a blink()). On the face it
    stays out of the clock's space."""
    def share(x, y):
        if not v.art and near_calm(x, y):
            return 0.0
        return cover.get((x, y), 0.0)
    v.lights.append(lambda x, y, k: steps * share(x, y) * (levels[k] if k is not None else 1.0))
    v.tints.append((lambda x, y, k: tint_strength * share(x, y) * (levels[k] if k is not None else 1.0), tint))


def bands(pixels, period, width, slope=0.5, phase=0.0, vp=None, ref=None):
    """Bold stripes of light as venetian blinds throw them, drawn flat on the panel for
    a clean read: the pixels of `pixels` that fall in a band, every `period` px along a
    row, `width` px of light and then dark. On an upright surface facing us (a wall, a
    figure, a desk's front) the bands run down `slope` rows per px across (0.5: two
    across for one down, a clean pixel line; period 12, width 6 gives bands three rows
    deep with three dark between). On a surface running away from us (a desk top, a
    floor) pass vp, the vanishing point, and ref, the row where period and width are
    measured: the bands run toward vp and widen as they come nearer. Shift `phase` to
    move a band onto something (a face, a hat). Returns {(x, y): 1.0}, a cover for
    projected()."""
    out = {}
    for (x, y) in pixels:
        if vp is None:
            u = x + 0.5 - (y + 0.5) / slope
        else:
            vx, vy = vp
            d = y + 0.5 - vy
            if d <= 0:
                continue
            u = vx + (x + 0.5 - vx) * (ref - vy) / d
        if (u - phase) % period < width:
            out[(x, y)] = 1.0
    return out


# ---- neon signs

# A 3x5 capital font for signs (HOTEL, BAR, OPEN, DINER, MOTEL ...).
FONT = {
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'],
    'C': ['.##', '#..', '#..', '#..', '.##'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'F': ['###', '#..', '##.', '#..', '#..'],
    'G': ['.##', '#..', '#.#', '#.#', '.##'], 'H': ['#.#', '#.#', '###', '#.#', '#.#'],
    'I': ['###', '.#.', '.#.', '.#.', '###'], 'J': ['..#', '..#', '..#', '#.#', '.#.'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#.#', '###', '###', '#.#', '#.#'], 'N': ['##.', '#.#', '#.#', '#.#', '#.#'],
    'O': ['.#.', '#.#', '#.#', '#.#', '.#.'], 'P': ['##.', '#.#', '##.', '#..', '#..'],
    'Q': ['.#.', '#.#', '#.#', '##.', '.##'], 'R': ['##.', '#.#', '##.', '#.#', '#.#'],
    'S': ['.##', '#..', '.#.', '..#', '##.'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'V': ['#.#', '#.#', '#.#', '#.#', '.#.'],
    'W': ['#.#', '#.#', '###', '###', '#.#'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    ' ': ['...', '...', '...', '...', '...'],
}


def lettering(text, x, y, gap=1, vertical=False):
    """The pixels of `text` in FONT from (x, y), letters side by side (or stacked)."""
    out = set()
    for i, ch in enumerate(text.upper()):
        rows = FONT[ch]
        ox, oy = (x, y + i * (len(rows) + gap)) if vertical else (x + i * (len(rows[0]) + gap), y)
        for j, row in enumerate(rows):
            for k, c in enumerate(row):
                if c == '#':
                    out.add((ox + k, oy + j))
    return out


def neon(v, n, tubes, colour, levels, halo=1, shown=None, core=False):
    """A neon sign's tubes and their halo, frame by frame: lit tubes in the tube colour
    (core: a white-hot fleck every third pixel where `levels` is full, for tubes drawn
    big enough to carry it; small letters read better solid), the halo mixed over
    whatever is behind it; at half strength the glow colour, off the dead glass.
    shown: the pixels it may draw on (glass seen between slats, say). Returns n frames
    for a `light` layer."""
    nc = NEON[colour]
    tubes = set(tubes)
    ring = {(x + dx, y + dy) for (x, y) in tubes for dx in range(-halo, halo + 1) for dy in range(-halo, halo + 1)
            if abs(dx) + abs(dy) <= halo + (1 if halo > 1 else 0)} - tubes
    out = []
    for k in range(n):
        lv = levels[k]
        f = {}
        for (x, y) in tubes:
            hot = core and lv >= 0.99 and (x + y) % 3 == 0
            f[(x, y)] = nc[0] if hot else nc[1] if lv >= 0.75 else nc[2] if lv >= 0.4 else nc[4]
        for (x, y) in ring:
            if lv <= 0.1:
                continue
            p = v.base.get(x, y) or v.back.get(x, y)
            under = v.colour(p, x, y, k) if p else '#000000'
            f[(x, y)] = mix(under, nc[3] if lv < 0.75 else nc[2], 0.55 * lv)
        if shown is not None:
            f = {p: c for p, c in f.items() if p in shown}
        out.append(f)
    return out


# ---- drawing things over the picture

def over(v, masks, colour, plane_first=True):
    """Masks (n frames of {(x, y): alpha 0..1}) as colours mixed over the picture under
    them that frame: colour is '#rrggbb' or colour(k, x, y)."""
    out = []
    for k, m in enumerate(masks):
        f = {}
        for (x, y), a in m.items():
            p = (v.base.get(x, y) or v.back.get(x, y)) if plane_first else v.back.get(x, y)
            under = v.colour(p, x, y, k) if p else '#000000'
            c = colour(k, x, y) if callable(colour) else colour
            f[(x, y)] = mix(under, c, max(0.0, min(1.0, a)))
        out.append(f)
    return out


# ---- rain

def rain_on_glass(n, glass, count, seed=3, speed=2, trail=3, stall=0.35):
    """Drops running down a window pane: each slides down its own wavering track,
    stopping now and then and starting again, leaving a fading streak `trail` rows long; the
    track loops so the last frame runs into the first. glass: the pixels the drops
    show on (a pane, the gaps between slats). Returns n frames of {(x, y): alpha}."""
    rnd = random.Random(seed)
    gl = set(glass)
    xs = sorted({x for x, _ in gl})
    ys = sorted({y for _, y in gl})
    if not xs:
        return [dict() for _ in range(n)]
    top, bot = ys[0], ys[-1]
    span = n * speed            # one lap of the track, in rows
    out = [dict() for _ in range(n)]
    for i in range(count):
        x0 = xs[int((i + rnd.random()) * len(xs) / count) % len(xs)]
        start = top - rnd.randrange(0, max(1, span - (bot - top)) + 1)
        # how far it has run by frame k: still for a few frames, then quicker, a lap in all
        moves = [0 if rnd.random() < stall else 1 for _ in range(n)]
        if sum(moves) == 0:
            moves[0] = 1
        per = span / sum(moves)
        pos, run = [], 0.0
        for k in range(n):
            pos.append(run)
            run += moves[k] * per
        ph = rnd.randrange(n)
        wob = rnd.random() * 6.3
        for k in range(n):
            s = pos[(k + ph) % n] + (span if (k + ph) >= n else 0)
            head = start + s % span
            for t in range(trail + 1):
                y = int(head) - t
                if y < top - 1:
                    break
                x = x0 + (1 if math.sin(y * 0.45 + wob) > 0.75 else 0)
                if (x, y) in gl:
                    a = 1.0 - 0.65 * t / max(1, trail)
                    out[k][(x, y)] = max(out[k].get((x, y), 0), a)
    return out


def beads(glass, count, seed=4):
    """Still drops clinging to a pane: [(x, y)], a pixel each, none touching."""
    rnd = random.Random(seed)
    pts = sorted(glass)
    out = []
    for _ in range(count * 30):
        if len(out) >= count or not pts:
            break
        x, y = rnd.choice(pts)
        if all(abs(x - a) > 1 or abs(y - b) > 1 for a, b in out):
            out.append((x, y))
    return out


def rainfall(n, area, count, seed=5, speed=4, length=3, slant=0.25, avoid=(), calm_ok=False,
             head=0.85, tail=0.35, floor=None, landed=None, even=False):
    """Rain falling through `area` (x0, y0, x1, y1 inclusive): streaks `length` px long
    dropping `speed` px a frame, leaning `slant` px across per px down, fading from
    `head` at the drop to `tail` at the top of its streak (falling light), each looping
    over n frames (n * speed should be at least the area's height, or some streaks
    never reach its foot). A streak on or beside an `avoid` pixel is cut there; on the face
    none falls beside the clock unless calm_ok. With `floor` (y_lo, y_hi) each streak lands
    at its own y in that band and is drawn no lower; pass a list as `landed` to collect
    each landing as (frame, x, y), to splash there; `even` spreads the streaks' times evenly
    over the loop, so they land at a steady rate. Returns n frames of {(x, y): alpha}."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    h = y1 - y0 + 1
    lap = n * speed
    near = {(a + dx, b + dy) for (a, b) in avoid for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    out = [dict() for _ in range(n)]
    slots = [int((j + 0.5) * lap / count) for j in range(count)]
    random.Random(seed + 1).shuffle(slots)
    for i in range(count):
        fx = x0 + (i + rnd.random()) * (x1 - x0 + 1) / count
        ph = rnd.randrange(lap)
        if even:
            ph = slots[i]
        foot = rnd.randint(*floor) if floor else y1
        for k in range(n):
            s = (ph + k * speed) % lap
            if s > h + length + 2:
                continue
            if landed is not None and floor and y0 + s - speed < foot <= y0 + s:
                xl = int(round(fx + (foot - y0) * slant)) - int(lap * slant) // 2
                landed.append((k, x0 + (xl - x0) % (x1 - x0 + 1), foot))
            for t in range(length):
                yy = y0 + s - t
                xx = int(round(fx + (s - t) * slant)) - int(lap * slant) // 2
                xx = x0 + (xx - x0) % (x1 - x0 + 1)
                if not (y0 <= yy <= min(y1, foot)) or (xx, yy) in near:
                    continue
                if not calm_ok and near_calm(xx, yy):
                    continue
                out[k][(xx, int(yy))] = head - (head - tail) * t / max(1, length - 1)
    return out


def splashes(n, points, seed=6, every=1, at=None):
    """Rain landing: at each point, once a loop at its own time (or at frame `at[i]` for
    point i), a bright dot, then two droplets thrown up either side, then nothing.
    Returns n frames of {(x, y): alpha}."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for i, (x, y) in enumerate(points):
        for e in range(every):
            k0 = ((at[i] if at else rnd.randrange(n)) + e * n // every) % n
            out[k0][(x, y)] = 0.9
            out[(k0 + 1) % n].update({(x - 1, y - 1): 0.6, (x + 1, y - 1): 0.6})
            out[(k0 + 2) % n].update({(x - 2, y): 0.3, (x + 2, y): 0.3})
    return out


def ripples(n, points, seed=7, size=3, at=None):
    """Rings spreading on a puddle: at each point a ring widens over a few frames and
    fades, once a loop at its own time (or at frame `at[i]` for point i). Rings are
    flattened (seen at a low angle). Returns n frames of {(x, y): alpha}."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for i, (x, y) in enumerate(points):
        k0 = at[i] if at else rnd.randrange(n)
        for r in range(size + 1):
            k = (k0 + r) % n
            a = 0.8 * (1 - r / (size + 1))
            if r == 0:
                out[k][(x, y)] = a
                continue
            for dx in range(-2 * r, 2 * r + 1):
                dy = r * math.sqrt(max(0.0, 1 - (dx / (2 * r)) ** 2)) * 0.5
                for sy in (-1, 1):
                    out[k][(x + dx, int(round(y + sy * dy)))] = a
    return out


def reflection(v, n, region, axis_y, strength=0.6, streak=0.5, seed=8, source=None):
    """Wet ground mirroring what stands above it: each pixel of `region` (below row
    axis_y) takes the colour mirrored about axis_y, stretched a little downward and
    broken into vertical streaks (streak 0: an even mirror; 1: all streaks), fading with
    distance, mixed over the ground at `strength`. source(k, x, y) gives the colour to
    mirror (default: the picture's own that frame). Returns n frames of {(x, y): colour}
    over the whole region: a `light` layer when what it mirrors blinks."""
    weight = {}
    out = []
    for k in range(n):
        f = {}
        for (x, y) in region:
            d = y - axis_y
            if d < 0:
                continue
            sy = axis_y - int(d * 0.8) - 1
            if source:
                c = source(k, x, sy)
            else:
                p = v.base.get(x, sy) or v.back.get(x, sy)
                c = v.colour(p, x, sy, k) if p else None
            if c is None:
                continue
            if (x, y) not in weight:
                col = noise(x, 0, seed)                              # each column its own strength
                dash = noise(x, d // 3, seed + 1) > 0.2              # broken into dashes down it
                weight[(x, y)] = (1 - streak) + streak * (0.4 + 0.6 * col) * (1.0 if dash else 0.3)
            g = v.base.get(x, y) or v.back.get(x, y)
            under = v.colour(g, x, y, k) if g else '#000000'
            fade = max(0.0, 1 - d / 24)
            f[(x, y)] = mix(under, c, min(1.0, strength * fade * weight[(x, y)] * (0.55 + 0.45 * glow3(c))))
        out.append(f)
    return out


def lum3(c):
    r, g, b = rgb(c)
    return (0.3 * r + 0.59 * g + 0.11 * b) / 255


def glow3(c):
    """How bright a light is, by its strongest channel (a red neon counts as bright)."""
    return max(rgb(c)) / 255


# ---- smoke

SMOKE = ['#B8B4BC', '#8E8A96', '#6A6874', '#4A4A56']


def smoke(n, x, y, height, drift=0.12, sway=1.4, seed=2, period=None, gap=7, gap_len=2):
    """A thin curl of smoke from a cigarette or a cup: a one-pixel strand rising from
    (x, y), swaying wider as it climbs and leaning `drift` px across per row, broken
    where it thins, faint as it leaves and fading out at the top; the breaks rise a
    row a frame, so the loop is seamless. Returns n frames of {(x, y): alpha}."""
    rnd = random.Random(seed)
    period = period or n
    ph = rnd.random()
    out = [dict() for _ in range(n)]
    for k in range(n):
        for h in range(height):
            u = h - k * period / n
            if math.floor(u + ph * gap) % gap < gap_len and h > 1:
                continue
            a = sway * (0.15 + 0.85 * h / height)
            xx = int(round(x + drift * h + a * math.sin(2 * math.pi * (u / period + ph))))
            t = h / max(1, height - 1)
            alpha = 0.35 if t < 0.08 else 0.7 if t < 0.4 else 0.5 if t < 0.7 else 0.28
            out[k][(xx, y - h)] = alpha
    return out
