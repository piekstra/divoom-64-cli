"""The coffee bar: what the coffee designs share, so they read as one series.

One small café at sunrise: a dark plaster wall, deep green glazed tiles,
walnut counters and tables, cream stoneware, and low gold light coming in
through a window at the left. Every picture is painted in materials, as the
Hearth is (hearth_kit): a pixel names a ramp (a material's colours from
shadow to full light), the step it sits at in the room's own dim light, and
how squarely it faces the light. Two kinds of light act on it: a light
(the window's soft glow, a candle) adds ramp steps, and a tint (the sunbeam,
a window's patch of sun on a table) adds warm colour on top, so whatever it
crosses turns gold. A light or tint that changes from frame to frame (a
candle's flicker, leaf shadows swaying in the sunbeam) makes the pixels it
changes into the `light` layer.

Layout every face keeps (the panel draws the time and date): the clock at
y 6 and the date at y 18, centred, so x 12-52, y 4-24 holds only the wall
(or, seen from above, the table). The art version paints that space too.

Layers, bottom first: a backdrop that may fill the clock's space (the table
seen from above; bg), the still picture (bg), the pixels the light changes
(light), then each moving thing (anim: a pour, steam, motes in the sunbeam).
Turning both versions into the builder's layers is night_kit.emit_versions,
shared with hearth_kit. The materials themselves (M, Plane, Version) stay this
kit's own: the Hearth's are lit by the fire through light classes, the café's
by lights and tints, and neither model fits the other.

RAMPS holds the café's ramps. A kit with ramps of its own (latte_kit) adds
them with register_ramps, which refuses to change one already there.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import NightBuilder, emit_versions, rgb, hexc, mix  # noqa: E402,F401
from landkit import noise  # noqa: E402

N = 64
FRAMES = 16
CALM = (12, 4, 52, 24)

# The wall behind everything, dark at the ceiling and warmer toward the counter: the face's background.
WALL = ('#1A1114', '#33221D')
BG = {"gradient": list(WALL)}
# Clock in steamed-milk cream, date in latte tan: the same on every design in the series.
TEXT = ('#FFE8C8', '#E8B27C')

# ---- ramps: shadow .. full light

RAMPS = {
    'plaster': ['#1A1114', '#24181A', '#30201E', '#3E2A24', '#52382C', '#6A4834', '#86603E', '#A87A4A'],
    'tile':    ['#08110F', '#0D1B18', '#132722', '#1A352D', '#22453A', '#2D5849', '#43684E', '#62804E',
                '#8E9A58', '#BEB66A'],
    'grout':   ['#06090A', '#0B100F', '#111816', '#18211D', '#212B25', '#2D372E', '#43462E', '#5E5A38'],
    'walnut':  ['#130A07', '#1E110B', '#2B1910', '#3A2215', '#4C2D1A', '#613A20', '#7A4A28', '#985E32',
                '#BA783E', '#DC984E'],
    'graphite': ['#0A0A0B', '#121112', '#1A1819', '#242120', '#302B29', '#3E3734', '#524840', '#6E5E50',
                 '#927A62'],
    'steel':   ['#1C1C1E', '#2A292A', '#3A3837', '#4C4946', '#625D58', '#7A746C', '#968E84', '#B4AA9C',
                '#D4C8B6', '#F0E4CE'],
    'chrome':  ['#0E0E10', '#1E1E22', '#323236', '#4C4C50', '#6E6C6C', '#949088', '#BCB6AA', '#E2DACA',
                '#FFF8EA'],
    'ceramic': ['#28211E', '#3A302B', '#52463E', '#6E6054', '#8E7E6E', '#B0A08C', '#CEBEA6', '#E6D8C0',
                '#F6EAD4', '#FFF8EA'],
    'glass':   ['#1E2426', '#2C3437', '#3E494B', '#56625F', '#727E78', '#96A098', '#BCC4B8', '#E0E6D8',
                '#FAFCF2'],
    'coffee':  ['#0B0504', '#140906', '#1E0E08', '#29130A', '#36190D', '#462111', '#5A2B15', '#70371A'],
    'crema':   ['#3E1E0C', '#582A10', '#743A16', '#904C1E', '#AA6028', '#C07636', '#D28E46', '#E2A85C',
                '#F0C47A', '#FADC9C'],
    'milk':    ['#2E2A2A', '#46403E', '#625A56', '#827870', '#A2988C', '#C0B6A8', '#DAD0C2', '#EEE6D8',
                '#FAF4EA', '#FFFDF6'],
    'matcha':  ['#0C1606', '#14220A', '#1E320E', '#2A4414', '#38581A', '#486E20', '#5C8628', '#729E32',
                '#8CB640', '#AACC58', '#C8E07C'],
    'ube':     ['#140A1C', '#20102C', '#2E183E', '#3E2252', '#502E68', '#663C80', '#7E4E98', '#9866B0',
                '#B282C6', '#CCA2DA', '#E4C6EA'],
    'brass':   ['#1A1208', '#2E200C', '#4A3410', '#6A4C16', '#90681E', '#B88A2A', '#DEAE40', '#FFD460'],
    'leaf':    ['#08100A', '#0E1C10', '#162A16', '#20381C', '#2E4A20', '#44602A', '#647634', '#8A8E40',
                '#AAA850'],
    'pastry':  ['#261006', '#40200A', '#5E3010', '#7E4416', '#A05A1E', '#BE742A', '#D6903A', '#E8AE52',
                '#F6CC74'],
    'linen':   ['#2A2422', '#403632', '#5A4C44', '#786658', '#98846E', '#B6A286', '#D0BCA0', '#E6D4B8',
                '#F6E8CE'],
    'bamboo':  ['#1C1408', '#2E220E', '#463416', '#604820', '#7C5E2C', '#9A783A', '#B8944C', '#D4B062',
                '#ECCC80'],
    'wax':     ['#3A3230', '#5A4E46', '#7E6E5E', '#A08A74', '#C0A88A', '#DCC4A0', '#F0DCB6', '#FFF2D0'],
}


def M(ramp, base, recv=1.0):
    """A material pixel: ramp name, its step in the room's dim light, how squarely it faces the light (0..1)."""
    return ('m', ramp, base, recv)


def C(hexcol):
    """A fixed colour: it gives light rather than takes it (sky, flame, a lamp's glow)."""
    return ('c', hexcol.upper())


def register_ramps(ramps):
    """Add a kit's own ramps to RAMPS, where ramp_colour finds them. A name already
    there must come with the same colours: a kit may add ramps but never change
    one that other designs already use."""
    for name, colours in ramps.items():
        if name in RAMPS and RAMPS[name] != list(colours):
            raise ValueError(f'ramp {name!r} is already registered with other colours')
    for name, colours in ramps.items():
        RAMPS[name] = list(colours)


def ramp_colour(ramp, step):
    r = RAMPS[ramp]
    return r[max(0, min(len(r) - 1, int(math.floor(step + 0.5))))]


class Plane:
    """A painting of pixels (materials or fixed colours); a later put covers an earlier one."""

    def __init__(self):
        self.px = {}

    def put(self, x, y, p):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < N and 0 <= y < N and p is not None:
            self.px[(x, y)] = p

    def get(self, x, y):
        return self.px.get((x, y))



# ---- light

# The gold a sunbeam adds where it falls (Version.tints): the same in every café design.
SUNLIGHT = '#34240C'


def sunbeam(origin, direction, width, length, strength=1.0):
    """Low morning sun through the window: a crisp band of light from `origin` (the middle
    of the window) along `direction`, `width` across, weaker past 60% of `length`.
    Returns a tint source (0..strength): see Version.tints."""
    dx, dy = direction
    m = math.hypot(dx, dy)
    dx, dy = dx / m, dy / m
    px, py = -dy, dx
    ox, oy = origin

    def f(x, y, k):
        rx, ry = x - ox, y - oy
        t = rx * dx + ry * dy
        if t < 0 or t > length or abs(rx * px + ry * py) > width / 2:
            return 0.0
        return strength * (1.0 if t < length * 0.6 else 0.6)
    return f


def window_glow(x0, y0, radius, strength):
    """The soft light a sunny window throws into the room: strongest beside it, gone at `radius`."""
    def f(x, y, k):
        d = math.hypot(x - x0, (y - y0) * 0.8)
        return strength * max(0.0, 1 - d / radius) ** 1.2
    return f


def glow(x0, y0, radius, strength, flicker=None):
    """A small warm light (a candle, a lamp): strength at (x0, y0), gone at `radius`.
    flicker(k) scales it per frame (None: steady)."""
    def f(x, y, k):
        d = math.hypot(x - x0, (y - y0) * 1.15)
        if d >= radius:
            return 0.0
        s = strength * (1 - d / radius) ** 1.4
        if flicker is not None and k is not None:
            s *= flicker(k)
        return s
    return f


def candle_flicker(n, seed=3):
    """A candle's brightness per frame: a slow breath with a quicker waver, looping in n."""
    def f(k):
        u = k / n
        return 0.86 + 0.08 * math.sin(2 * math.pi * (u + 0.1)) + 0.06 * math.sin(2 * math.pi * (3 * u + seed * 0.37))
    return f


# ---- a version of a picture (the face or the art version) and its layers

class Version:
    """One version of a picture: a backdrop plane that may fill the clock's space,
    the painted base, its light sources, and its moving things (each a list of n
    frames {(x, y): '#rrggbb'})."""

    def __init__(self, art, n=FRAMES):
        self.art = art
        self.n = n
        self.back = Plane()
        self.base = Plane()
        self.lights = []      # fn(x, y, k) -> ramp steps added
        self.tints = []       # (fn(x, y, k) -> 0..1, '#rrggbb'): colour added on top (sunlight)
        self.anims = []

    def free(self, x, y):
        """May the base paint here? Everything but the clock's space on the face."""
        return self.art or not in_calm(x, y)

    def light(self, x, y, k):
        return sum(f(x, y, k) for f in self.lights)

    def colour(self, p, x, y, k):
        if p[0] == 'c':
            return p[1]
        _, ramp, base, recv = p
        if not self.art and near_calm(x, y):
            k = 0     # nothing changes beside the clock and date
        c = ramp_colour(ramp, base + self.light(x, y, k) * recv)
        return self.tinted(c, x, y, k, recv)

    def tinted(self, c, x, y, k, recv=1.0):
        """A colour with the tint sources (sunlight) added where they fall."""
        for f, t in self.tints:
            a = f(x, y, k) * (0.55 + 0.45 * recv)
            if a > 0:
                r0, r1 = rgb(c), rgb(t)
                c = hexc([r0[i] + r1[i] * a for i in range(3)])
        return c

    def compose(self, plane, k):
        return {(x, y): self.colour(p, x, y, k) for (x, y), p in plane.px.items()}

    def anim(self, name, frames, role='anim', lit=True):
        """A moving thing: n frames of {(x, y): colour}; lit: the sunlight warms it where it falls."""
        assert len(frames) == self.n, (name, len(frames), self.n)
        if lit and self.tints:
            frames = [{(x, y): self.tinted(c, x, y, k) for (x, y), c in f.items()} for k, f in enumerate(frames)]
        self.anims.append((name, frames, role))

    def layers(self):
        """[(name, role, frames, sky)]: the backdrop, the still picture, the light's flicker,
        then the moving things."""
        out = []
        glow_frames = [dict() for _ in range(self.n)]
        for name, plane, sky in (('backdrop', self.back, True), ('scene', self.base, False)):
            if not plane.px:
                continue
            fr = [self.compose(plane, k) for k in range(self.n)]
            still = {}
            for p in fr[0]:
                cs = [f[p] for f in fr]
                if all(c == cs[0] for c in cs):
                    still[p] = cs[0]
                else:
                    for k in range(self.n):
                        glow_frames[k][p] = cs[k]
            out.append((name, 'bg', [still] * self.n, sky))
        if any(glow_frames):
            out.append(('glow', 'light', glow_frames, False))
        out += [(nm, r, f, False) for (nm, f, r) in self.anims]
        return out


def in_calm(x, y):
    return CALM[0] <= x <= CALM[2] and CALM[1] <= y <= CALM[3] + 1


def near_calm(x, y):
    return CALM[0] - 2 <= x <= CALM[2] + 2 and y <= CALM[3] + 3


def build(slug, paint, meta, n=FRAMES, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), then write and check both."""
    face, art = Version(False, n), Version(True, n)
    paint(face)
    paint(art)
    b = NightBuilder(slug)
    emit_versions(b, face, art, keep=keep)
    return b.finish(background or BG, text, meta, speed_ms=speed_ms, frames=n, zoom=(0, n // 2))


# ---- the café: window, tiles, counter, table

# Dawn through the glass, top to bottom: night blue going to peach, gold at the rooftops.
DAWN = ['#262A52', '#33325C', '#463A64', '#5E4268', '#7A4C6A', '#9A5A68', '#BC6C64', '#D8825E',
        '#EC9C5E', '#F8B866', '#FFD27A']


def window(v, x0, y0, x1, y1, mid_x=None, rows=(), sill=True, view=None):
    """A wooden sash window: frame, muntins, a sill below; the glass shows dawn over
    rooftops unless `view(plane, glass)` paints something else. Returns the glass pixels."""
    pl = v.base
    mid_x = (x0 + x1) // 2 if mid_x is None else mid_x
    glass = []
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            frame = x in (x0, x1) or y in (y0, y1) or x == mid_x or y in rows
            if frame:
                lit = 0.9 if x in (x0,) or y == y0 else 0.5
                pl.put(x, y, M('walnut', 4.2 if x == x1 or y == y1 else 3.4, lit))
            else:
                glass.append((x, y))
    if view:
        view(pl, glass)
    else:
        dawn_view(pl, glass)
    if sill:
        for x in range(x0 - 1, x1 + 2):
            pl.put(x, y1 + 1, M('walnut', 5.0, 0.9))
            pl.put(x, y1 + 2, M('walnut', 2.2, 0.6))
    return glass


def dawn_view(pl, glass, sun=None):
    """Dawn through the glass: the sky from night blue to gold, the low sun in one pane,
    and a dark line of rooftops along the bottom."""
    ys = [y for (_, y) in glass]
    xs = [x for (x, _) in glass]
    gy0, gy1 = min(ys), max(ys)
    gx0, gx1 = min(xs), max(xs)
    gs = set(glass)
    sx, sy = sun or (gx0 + 1, gy1 - 4)
    for (x, y) in glass:
        t = (y - gy0) / max(1, gy1 - gy0)
        c = DAWN[min(len(DAWN) - 1, int(t * len(DAWN)))]
        d = math.hypot(x - sx, y - sy)
        if d < 1.2:
            c = '#FFF4D0'
        elif d < 2.3:
            c = '#FFE098'
        pl.put(x, y, C(c))
    for x in range(gx0, gx1 + 1):
        top = gy1 - (2 if (x - gx0) % 7 in (2, 3, 4) else 1)
        for y in range(top, gy1 + 1):
            if (x, y) in gs:
                pl.put(x, y, C('#2A1C2A' if y > top else '#3E2834'))


def tiles(v, x0, y0, x1, y1, trim=True, tw=6, th=3):
    """Deep green glazed subway tiles in a running bond, a bullnose trim along the top."""
    pl = v.base
    ty = y0 + (1 if trim else 0)
    for y in range(ty, y1 + 1):
        r = (y - ty) // th
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            off = (r % 2) * (tw // 2)
            ci = (x + off) // tw
            joint = (y - ty) % th == th - 1 or (x + off) % tw == tw - 1
            if joint:
                pl.put(x, y, M('grout', 2.0, 0.6))
            else:
                tone = 2.7 + (noise(ci, r, 17) - 0.5) * 0.7
                top = (y - ty) % th == 0
                pl.put(x, y, M('tile', tone + (0.7 if top else 0.0), 0.8 if top else 0.6))
    if trim:
        for x in range(x0, x1 + 1):
            if v.free(x, y0):
                pl.put(x, y0, M('tile', 4.2, 0.9))


def counter(v, y_top, x0=0, x1=N - 1, depth=1):
    """A walnut counter: its top catching the light, then its front edge in shade."""
    pl = v.base
    for x in range(x0, x1 + 1):
        g = (noise(x // 5, 0, 7) - 0.5) * 0.6
        for d in range(depth):
            pl.put(x, y_top + d, M('walnut', 5.0 + g - d * 0.6, 0.9))
        pl.put(x, y_top + depth, M('walnut', 3.4 + g, 0.5))
        for y in range(y_top + depth + 1, N):
            streak = noise(x // 7 + (y // 2) * 3, y, 9) < 0.12
            pl.put(x, y, M("walnut", 2.6 + g + (0.9 if streak else 0.0) - (y - y_top) * 0.08, 0.3))


# ---- moving things

STEAM = ['#D8CEC2', '#ADA298', '#847A70', '#605750', '#443C38']


def steam(n, x, y, height, strands=((0, 0.0, 1.0), (2, 0.5, 0.6)), amp=1.3, speed=1.0, period=16, gap=8,
          gap_len=2, lean=0.0, palette=STEAM, light=None):
    """Thin wavy strands of steam rising from (x, y): each strand is (dx, phase, share of
    `height` it reaches). The bends and gaps drift up `speed` rows a frame, so n * speed
    must be a multiple of `period` and `gap`. A strand is faint where it leaves the cup,
    brightest a little above, and fades out at its top. light(x, y) in 0..1 warms it
    where it crosses the sunbeam."""
    travel = n * speed
    assert abs(travel / period - round(travel / period)) < 1e-9 and abs(travel / gap - round(travel / gap)) < 1e-9, \
        'steam must loop'
    out = [dict() for _ in range(n)]
    for (dx, ph, share) in strands:
        top = max(2, int(round(height * share)))
        for k in range(n):
            for h in range(top):
                u = h - k * speed
                if math.floor(u + ph * gap) % gap < gap_len:
                    continue
                a = amp * (0.3 + 0.7 * h / max(1, height - 1))
                xx = x + dx + lean * h + a * math.sin(2 * math.pi * (u / period + ph))
                yy = y - h
                t = h / max(1, top - 1)
                i = 2 if t < 0.12 else 1 if t < 0.3 else 0 if t < 0.5 else 1 if t < 0.72 else 2 if t < 0.88 else 3
                c = palette[i]
                if light:
                    L = light(int(round(xx)), yy)
                    if L > 0:
                        c = mix(c, '#FFD08A', min(0.6, L * 0.5))
                out[k][(int(round(xx)), yy)] = c
    return out


def motes(n, area, inside, avoid, count=6, seed=4, rise=0.25, palette=('#FFE6B0', '#C8A070', '#7A5A40')):
    """Dust turning slowly in the sunbeam: specks drifting down-right and up again on a
    slow loop, bright when they catch the light. inside(x, y) is the beam's strength
    there (0..); a speck beside a pixel of `avoid` (other moving things) is hidden."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    near = set()
    for (ax, ay) in avoid:
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                near.add((ax + ddx, ay + ddy))
    out = [dict() for _ in range(n)]
    for i in range(count):
        cx = rnd.uniform(x0, x1)
        cy = rnd.uniform(y0, y1)
        rx = rnd.uniform(1.5, 3.5)
        ry = rnd.uniform(1.0, 2.5)
        ph = rnd.random()
        tw = rnd.random()
        for k in range(n):
            u = k / n + ph
            x = int(round(cx + rx * math.cos(2 * math.pi * u)))
            y = int(round(cy + ry * math.sin(2 * math.pi * u)))
            L = inside(x, y)
            if L <= 0.3 or (x, y) in near or near_calm(x, y):
                continue
            if any((x + ddx, y + ddy) in out[k] for ddx in (-1, 0, 1) for ddy in (-1, 0, 1)):
                continue
            bright = 0.5 + 0.5 * math.cos(2 * math.pi * (k / n * 2 + tw))
            j = 0 if (bright > 0.6 and L > 1.0) else 1 if bright > 0.25 else 2
            out[k][(x, y)] = palette[j]
    return out


def sun_motes(v, beam, area, busy, count=6, seed=4):
    """Add the 'motes' layer to v: dust turning in the sunbeam `beam` (see sunbeam) within
    area (x0, y0, x1, y1), kept clear of the moving things in busy (lists of frames)."""
    avoid = {p for frames in busy for f in frames for p in f}
    v.anim('motes', motes(v.n, area, lambda x, y: 2 * beam(x, y, 0), avoid, count=count, seed=seed))


# ---- things on the counter and table

def saucer_side(pl, cx, y, w, ramp='ceramic'):
    """A saucer seen from the side: a lit rim and a shaded foot."""
    for x in range(cx - w // 2, cx + w // 2 + 1):
        e = abs(x - cx) == w // 2
        pl.put(x, y, M(ramp, 6.2 if not e else 5.0, 0.8))
        if not e:
            pl.put(x, y + 1, M(ramp, 3.4, 0.5))
    for x in range(cx - w // 2 + 3, cx + w // 2 - 2):
        pl.put(x, y + 2, M(ramp, 1.8, 0.3))


def beans(pl, pts, ramp='coffee'):
    """Roasted coffee beans: two pixels each, the seam darker, lit on the left."""
    for (x, y) in pts:
        pl.put(x, y, M(ramp, 6.0, 0.8))
        pl.put(x + 1, y, M(ramp, 3.4, 0.5))


def cup_upturned(pl, cx, y_base):
    """A cream cup upside down (on a cup warmer): its foot ring on top, its rim on y_base."""
    rows = [(-2, 2, 'f'), (-3, 3, 'b'), (-3, 3, 'b'), (-3, 3, 'b'), (-4, 4, 'r')]
    for i, (a, b, kind) in enumerate(rows):
        y = y_base - (len(rows) - 1) + i
        for x in range(cx + a, cx + b + 1):
            if kind == 'f':
                st = 6.0 if x < cx else 4.6
            elif kind == 'r':
                st = 7.6 if x < cx else 6.2 if x < cx + 3 else 4.4
            else:
                st = 7.2 if x <= cx + a + 1 else 5.6 if x < cx + 2 else 3.8
            pl.put(x, y, M('ceramic', st, 0.7))


def shelf(v, sy, x0=14, x1=50, brackets=(17, 47)):
    """A long walnut wall shelf: its top at row sy from x0 to x1, its front a row below,
    and two brackets under it at x in `brackets`."""
    pl = v.base
    for x in range(x0, x1 + 1):
        pl.put(x, sy, M('walnut', 6.4, 0.8))
        pl.put(x, sy + 1, M('walnut', 3.2, 0.5))
    for x in brackets:
        pl.put(x, sy + 2, M('walnut', 2.4, 0.4))
        pl.put(x, sy + 3, M('walnut', 2.0, 0.4))


def wall_plant(v, cx, y_shelf):
    """A small walnut wall shelf with a trailing pothos in a terracotta pot."""
    pl = v.base
    for x in range(cx - 5, cx + 6):
        pl.put(x, y_shelf, M('walnut', 6.0, 0.8))
        pl.put(x, y_shelf + 1, M('walnut', 2.8, 0.5))
    pl.put(cx - 3, y_shelf + 2, M('walnut', 2.0, 0.4))
    pl.put(cx + 3, y_shelf + 2, M('walnut', 2.0, 0.4))
    for y in range(y_shelf - 4, y_shelf):
        half = 3 if y == y_shelf - 4 else 2
        for x in range(cx - half, cx + half + 1):
            pl.put(x, y, M('pastry', (5.4 if x < cx else 3.8) + (0.8 if y == y_shelf - 4 else 0), 0.7))
    leaves = [(-3, -6, 5.6), (-2, -7, 6.4), (-1, -6, 4.8), (0, -8, 6.0), (1, -7, 5.0), (2, -6, 4.2), (3, -7, 5.2),
              (-4, -5, 4.6), (4, -5, 3.8), (1, -9, 5.6), (-1, -8, 5.2)]
    for (dx, dy, st) in leaves:
        pl.put(cx + dx, y_shelf + dy, M('leaf', st, 0.8))
    for (vx, n) in ((cx - 5, 7), (cx + 5, 5), (cx + 2, 3)):
        for j in range(n):
            x = vx + (1 if j % 4 == 1 else 0) - (1 if j % 4 == 3 else 0)
            pl.put(x, y_shelf - 1 + j, M('leaf', 5.4 if j % 2 else 3.8, 0.8))


class Tumbler:
    """A clear glass standing on the counter: centre column gx, rim row (the back of the
    rim; the front is a row lower), base row; half-widths at the rim and at the foot.
    The drink is the design's own moving layer, drawn inside(y)."""

    def __init__(self, gx, rim, base, top_half=7.4, foot_half=6.2):
        self.gx, self.rim, self.base = gx, rim, base
        self.top_half, self.foot_half = top_half, foot_half

    def half_width(self, y):
        t = (y - self.rim) / (self.base - self.rim)
        return self.top_half + (self.foot_half - self.top_half) * t

    def edges(self, y):
        h = self.half_width(y)
        return int(round(self.gx - h)), int(round(self.gx + h))

    def inside(self, y):
        x0, x1 = self.edges(y)
        return range(x0 + 1, x1)

    def draw(self, v, counter_y):
        pl = v.base
        gx, rim, base = self.gx, self.rim, self.base
        for y in range(rim, base + 1):
            x0, x1 = self.edges(y)
            if y in (rim, rim + 1):
                for x in range(x0, x1 + 1):
                    if y == rim and x in (x0, x1):
                        continue
                    st = 7.6 if x < gx - 2 else 6.0 if y == rim + 1 else 4.6
                    pl.put(x, y, M('glass', st, 0.7))
                continue
            if y >= base - 1:
                for x in range(x0, x1 + 1):
                    pl.put(x, y, M('glass', (6.4 if x < gx - 1 else 4.6) - (1.2 if y == base else 0), 0.7))
                continue
            pl.put(x0, y, M('glass', 6.6, 0.9))
            pl.put(x1, y, M('glass', 4.0, 0.4))
            # the wall behind, seen through the empty glass, a little cooler and dimmer
            for x in self.inside(y):
                behind = pl.get(x, y)
                pl.put(x, y, M('glass', 2.6 if behind and behind[0] == 'm' and behind[1] == 'tile' and
                               behind[2] > 2.0 else 2.0, 0.5))
        # a long highlight down the left of the glass, and a short one at the right
        for y in range(rim + 3, base - 3):
            if y % 7 != 3:
                pl.put(self.edges(y)[0] + 1, y, M('glass', 7.8, 0.8))
        for y in range(rim + 4, rim + 8):
            pl.put(self.edges(y)[1] - 1, y, M('glass', 6.6, 0.6))
        # a damp ring on the counter where the cold glass stands
        for x in range(gx - 8, gx + 9):
            p = pl.get(x, counter_y)
            if p and p[0] == 'm' and abs(x - gx) > 5:
                pl.put(x, counter_y, M(p[1], p[2] - 1.2, p[3]))


def ice(d, cubes, inside):
    """Ice cubes over the drink in frame dict d: paler squares with a bright edge and a
    glint, the drink showing through. cubes: (x, y, size); inside(y): the glass's columns."""
    for (ix, iy, sz) in cubes:
        for y in range(iy, iy + sz):
            for x in range(ix, ix + sz):
                if x not in inside(y):
                    continue
                behind = d.get((x, y))
                edge = x in (ix, ix + sz - 1) or y in (iy, iy + sz - 1)
                if behind is None:
                    c = '#C8D4D0' if edge else '#8C9C98'
                else:
                    c = mix(behind, '#FFFFFF', 0.55 if edge else 0.25)
                if (x, y) == (ix + 1, iy + 1):
                    c = '#FFFFFF'
                d[(x, y)] = c


def framed_print(v, x0, y0, x1, y1, paint):
    """A small picture in a walnut frame on the wall: paint(u, v) gives each canvas
    pixel's colour (u, v in 0..1, across and down)."""
    pl = v.base
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                pl.put(x, y, M('walnut', 5.6 if (x == x0 or y == y0) else 3.0, 0.8))
            else:
                u = (x - x0 - 1) / max(1, x1 - x0 - 2)
                w = (y - y0 - 1) / max(1, y1 - y0 - 2)
                pl.put(x, y, C(paint(u, w)))
