"""Winter Nights: what the series' designs share, so twelve pictures read as one set.

Winter evenings from the solstice to the first sunrise of the year, outdoors
(a hill of standing stones, rooftops under the moon, a skating pond, a town
square) and indoors (a sill, a table, a living room, the night at the window).
Every picture is lit the same way: a deep indigo sky, snow that takes the
sky's blue in shadow, and warm gold light from windows, lanterns and candles
that flickers a little and falls on the snow around it.

Pictures are painted in materials, as the Hearth and the Coffee Bar are: a
pixel names a ramp (a material's colours from shadow to full light), the step
it sits at in the night's own dim light, and how squarely it faces the light.
Two kinds of light act on it: a light (a lit window, a lantern, a candle)
adds ramp steps, and a tint adds a colour on top (lamplight gold on snow, the
low sun's pink). A light whose strength changes from frame to frame makes the
pixels it changes into the `light` layer, so it never counts as movement
next to the clock.

Layout every face keeps (the panel draws the time and date): the clock at
y 6 and the date at y 18, centred, so x 12-52, y 4-24 holds only the sky (or,
indoors, the wall). The art version paints that space too.

Layers, bottom first: the backdrop (sky or wall, which may fill the clock's
space; bg), the still picture (bg), the pixels the light changes (light),
then each moving thing (anim: snow, smoke, a sleigh, a skater, twinkling).

Every design in the series:
- clock in frost white and date in candle gold (TEXT);
- 16 or 24 frames at 120-200 ms;
- its sky from SKY_NIGHT, SKY_DUSK or SKY_DAWN (the top rows are the same
  indigo in all three, so the clock sits on the same colour);
- lamplight from LAMP, flames from FLAME, snow from the `snow` ramp.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import NightBuilder, color_sprite, fit_palette, rgb, hexc, mix, contrast  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401

N = 64
CALM = (12, 4, 52, 24)

# Clock in frost white, date in candle gold: the same on every design in the series.
TEXT = ('#F4F7FF', '#FFC870')

# ---- ramps: shadow .. full light

RAMPS = {
    # snow: the sky's blue in shadow up to moonlit white
    'snow':     ['#141A34', '#1C2444', '#252F56', '#303C68', '#3E4C7C', '#505F90', '#6474A4', '#7C8CB8',
                 '#98A8CC', '#B6C4DE', '#D2DEEE', '#EAF1FA', '#FAFCFF'],
    'ice':      ['#0E1C2C', '#14283C', '#1C364E', '#264662', '#325878', '#426C8E', '#5884A4', '#729EBA',
                 '#90B8CE', '#B4D2E0', '#D8EAF2'],
    'stone':    ['#100F16', '#18161F', '#211E29', '#2B2734', '#363140', '#433D4D', '#52495B', '#62586A',
                 '#766A7A', '#8C808C', '#A69AA2'],
    'pine':     ['#050C0B', '#08130F', '#0C1B14', '#11251A', '#173020', '#1E3C27', '#274A2F', '#325A38',
                 '#3F6B42', '#4E7D4C'],
    'timber':   ['#120A08', '#1C110C', '#281810', '#352015', '#43291A', '#53331F', '#653F25', '#7A4D2C',
                 '#925E35', '#AC723F', '#C88A4C'],
    'brick':    ['#140A0C', '#200F10', '#2E1514', '#3E1C18', '#50241C', '#642E21', '#7A3A27', '#92482E',
                 '#AA5A38', '#C27046'],
    'slate':    ['#0C0E18', '#121522', '#191D2C', '#212637', '#2B3043', '#363C50', '#43495E', '#52586C',
                 '#646A7C'],
    'plaster':  ['#140D12', '#1C1318', '#251A1E', '#2F2125', '#3B292C', '#483234', '#583D3C', '#6A4A45',
                 '#80594F', '#986A5A'],
    'gingerbread': ['#1E0C06', '#2E1408', '#401C0C', '#542610', '#6A3214', '#80401A', '#984E20', '#B05E28',
                    '#C87232', '#DC8840', '#EEA052'],
    'icing':    ['#3A3A52', '#545670', '#70748E', '#8E92AA', '#ACB0C4', '#C8CCDA', '#E0E4EE', '#F2F4FA',
                 '#FFFFFF'],
    'red':      ['#1A0508', '#2A080C', '#3E0C12', '#540F18', '#6C141E', '#861A24', '#A0222A', '#BA2E30',
                 '#D2423A', '#E65C46'],
    'green':    ['#04100A', '#06180F', '#0A2214', '#0E2E1A', '#133C21', '#1A4C29', '#225E32', '#2C703C',
                 '#388447', '#469854'],
    'brass':    ['#1A1208', '#2E200C', '#4A3410', '#6A4C16', '#90681E', '#B88A2A', '#DEAE40', '#FFD460',
                 '#FFE89A'],
    'wax':      ['#2A2420', '#3E3530', '#564A42', '#726256', '#907C6C', '#AE9884', '#CAB49C', '#E2CEB4',
                 '#F4E4CA', '#FFF4E0'],
    'ceramic':  ['#28211E', '#3A302B', '#52463E', '#6E6054', '#8E7E6E', '#B0A08C', '#CEBEA6', '#E6D8C0',
                 '#F6EAD4', '#FFF8EA'],
    'glass':    ['#141A26', '#1E2634', '#2A3444', '#384456', '#4A586A', '#606E80', '#7A8898', '#98A6B2',
                 '#BAC6CE', '#DEE6EA'],
    'wool':     ['#1C1410', '#2A1E18', '#3A2A22', '#4C382C', '#604838', '#765A46', '#8E6E56', '#A88468',
                 '#C29C7E'],
    'fur':      ['#120C08', '#1E140C', '#2C1E12', '#3C2818', '#4E341E', '#624226', '#78522E', '#906438',
                 '#A87842', '#C08E50'],
}

# Fixed colours that give light rather than take it.
LAMP = ['#FFF6D8', '#FFE7A8', '#FFD27A', '#FFB656', '#F0953C', '#C8702C', '#8E4C22']   # bright .. dim
FLAME = ['#FFFBE8', '#FFF0B0', '#FFD66A', '#FFAE3A', '#F2802A', '#C8521E']
LAMPLIGHT = '#6A4212'   # the tint lamplight adds on snow and walls
MOON = ['#FFFCEC', '#F2EED8', '#DCD8C4', '#BEBAA8']

# Skies, top to bottom as (row, colour) stops. The top 26 rows match in all three,
# so the clock and date always sit on the same indigo.
SKY_TOP = [(0, '#070A1E'), (10, '#0C1230'), (26, '#16204A')]
SKY_NIGHT = SKY_TOP + [(44, '#22306A'), (63, '#2C3C7A')]
SKY_DUSK = SKY_TOP + [(34, '#30306A'), (42, '#6A3E70'), (50, '#B8566A'), (58, '#F08A5E'), (63, '#FFB868')]
SKY_DAWN = SKY_TOP + [(34, '#283C78'), (42, '#5A5C92'), (50, '#C07C8E'), (57, '#F8A878'), (63, '#FFD88C')]


def M(ramp, base, recv=1.0):
    """A material pixel: ramp name, its step in the night's dim light, how squarely it faces the light (0..1)."""
    return ('m', ramp, base, recv)


def C(hexcol):
    """A fixed colour: it gives light rather than takes it (sky, flame, a lit window, the moon)."""
    return ('c', hexcol.upper())


def ramp_colour(ramp, step):
    r = RAMPS[ramp]
    return r[max(0, min(len(r) - 1, int(math.floor(step + 0.5))))]


def stops_colour(stops, y):
    """The colour at row y of a list of (row, colour) stops, mixed between them."""
    if y <= stops[0][0]:
        return stops[0][1]
    for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
        if y0 <= y <= y1:
            return mix(c0, c1, (y - y0) / max(1, y1 - y0))
    return stops[-1][1]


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

    def remove(self, x, y):
        self.px.pop((x, y), None)


# ---- light

def glow(x0, y0, radius, strength, flicker=None, squash=1.15):
    """A warm light (a lit window, a lantern, a candle): strength at (x0, y0), gone at `radius`.
    flicker(k) scales it per frame (None: steady)."""
    def f(x, y, k):
        d = math.hypot(x - x0, (y - y0) * squash)
        if d >= radius:
            return 0.0
        s = strength * (1 - d / radius) ** 1.4
        if flicker is not None and k is not None:
            s *= flicker(k)
        return s
    return f


def flicker(n, seed=3, depth=1.0):
    """A flame's or lantern's brightness per frame: a slow breath with a quicker waver, looping in n.
    depth scales how much it moves (1: a candle; 0.4: a lamp behind glass)."""
    def f(k):
        u = k / n
        w = 0.08 * math.sin(2 * math.pi * (u + 0.1)) + 0.06 * math.sin(2 * math.pi * (3 * u + seed * 0.37))
        return 0.86 + depth * w
    return f


# ---- a version of a picture (the face or the art version) and its layers

class Version:
    """One version of a picture: a backdrop plane that may fill the clock's space,
    the painted base, its light sources and tints, and its moving things (each a
    list of n frames {(x, y): '#rrggbb'})."""

    def __init__(self, art, n=16):
        self.art = art
        self.n = n
        self.back = Plane()
        self.base = Plane()
        self.lights = []      # fn(x, y, k) -> ramp steps added
        self.tints = []       # (fn(x, y, k) -> 0..1, '#rrggbb'): colour added on top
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
        """A colour with the tints added where they fall."""
        for f, t in self.tints:
            a = f(x, y, k) * (0.55 + 0.45 * recv)
            if a > 0:
                r0, r1 = rgb(c), rgb(t)
                c = hexc([r0[i] + r1[i] * min(1.0, a) for i in range(3)])
        return c

    def compose(self, plane, k):
        return {(x, y): self.colour(p, x, y, k) for (x, y), p in plane.px.items()}

    def anim(self, name, frames, role='anim', lit=True):
        """A moving thing: n frames of {(x, y): colour}; lit: the tints warm it where they fall."""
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
                # a backdrop pixel the scene covers keeps still: the light layer draws above the scene
                if all(c == cs[0] for c in cs) or (plane is self.back and p in self.base.px):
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


def _layer(frames):
    if all(f == frames[0] for f in frames):
        return color_sprite(frames[0])
    return color_sprite(frames)


def emit(b, face, art, max_colours=240, keep=()):
    """Add both versions' layers to the builder: a layer the same in both is shared;
    one that differs goes in as a face layer and an art layer."""
    fl = [l for l in face.layers() if any(l[2])]
    al = [l for l in art.layers() if any(l[2])]
    dicts = [d for (_, _, fr, _) in fl + al for d in fr]
    fit_palette(dicts, max_colours, keep=set(keep))
    names = []
    for n, _, _, _ in fl + al:
        if n not in names:
            names.append(n)
    F = {n: (r, f, s) for n, r, f, s in fl}
    A = {n: (r, f, s) for n, r, f, s in al}
    for n in names:
        if n in F and n in A and F[n][1] == A[n][1]:
            b.add(_layer(F[n][1]), F[n][0], sky=F[n][2])
            continue
        if n in F:
            b.add(_layer(F[n][1]), F[n][0], sky=F[n][2], only='face')
        if n in A:
            b.art(_layer(A[n][1]), A[n][0])


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), then write and check both.
    background: the scene's own background under everything (default: the sky's top)."""
    face, art = Version(False, n), Version(True, n)
    paint(face)
    paint(art)
    b = NightBuilder(slug)
    emit(b, face, art, keep=keep)
    bg = background or {"gradient": [SKY_TOP[0][1], SKY_TOP[-1][1]]}
    return b.finish(bg, text, meta, speed_ms=speed_ms, frames=n, zoom=(0, n // 2))


# ---- the sky

def sky(v, stops=SKY_NIGHT, x0=0, x1=N - 1, y0=0, y1=N - 1, stars=0, seed=7, horizon_glow=None):
    """Paint the sky into the backdrop: the stops' gradient, dim still stars scattered in
    it (`stars` of them; none in the clock's space on the face), and horizon_glow
    (x, y, radius, colour) a soft patch of light where the sun is or was."""
    rnd = random.Random(seed)
    for y in range(y0, y1 + 1):
        base = stops_colour(stops, y)
        for x in range(x0, x1 + 1):
            c = base
            if horizon_glow:
                gx, gy, gr, gc = horizon_glow
                d = math.hypot(x - gx, (y - gy) * 1.6)
                if d < gr:
                    c = mix(c, gc, 0.75 * (1 - d / gr) ** 1.6)
            v.back.put(x, y, C(c))
    placed = []
    tries = 0
    while len(placed) < stars and tries < stars * 40:
        tries += 1
        x, y = rnd.randint(x0, x1), rnd.randint(y0, min(y1, 40))
        if not v.art and near_calm(x, y):
            continue
        if any(abs(x - a) < 3 and abs(y - b) < 3 for a, b in placed):
            continue
        placed.append((x, y))
        sc = rgb(stops_colour(stops, y))
        v.back.put(x, y, C(mix(hexc(sc), '#DCE4FF', 0.35 + 0.35 * rnd.random())))
    return placed


def twinkle(n, points, seed=11, colours=('#FFFFFF', '#DCE4FF', '#9AA8D8'), period=1):
    """Stars that breathe: points [(x, y)], each brightening and dimming `period` times a loop,
    out of step with each other. Returns n frames (a `light` layer)."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for (x, y) in points:
        ph = rnd.random()
        for k in range(n):
            v = 0.5 + 0.5 * math.cos(2 * math.pi * (period * k / n + ph))
            out[k][(x, y)] = colours[0] if v > 0.75 else colours[1] if v > 0.35 else colours[2]
    return out


def moon(v, cx, cy, r, plane=None, halo=3):
    """A full moon: a pale disc with soft grey maria and a halo fading into the sky behind it."""
    pl = plane or v.back
    for y in range(int(cy - r - halo - 1), int(cy + r + halo + 2)):
        for x in range(int(cx - r - halo - 1), int(cx + r + halo + 2)):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                m = noise(x * 2, y * 2, 41)
                c = MOON[0] if d < r * 0.55 and m > 0.35 else MOON[1] if m > 0.3 else MOON[2]
                if d > r - 0.7:
                    c = MOON[1]
                pl.put(x, y, C(c))
            elif d <= r + halo:
                behind = pl.get(x, y) or v.back.get(x, y)
                if behind and behind[0] == 'c':
                    pl.put(x, y, C(mix(behind[1], '#C8CCE8', 0.28 * (1 - (d - r) / halo) ** 1.5)))


# ---- the land

def snowfield(v, top, x0=0, x1=N - 1, base=7.0, fall=0.09, sparkle=0.05, seed=21):
    """Snow from row top(x) down to the bottom: brightest at its crest, bluer lower down,
    with faint drifts and a few glinting crystals."""
    pl = v.base
    for x in range(x0, x1 + 1):
        t = int(round(top(x)))
        for y in range(max(0, t), N):
            if not v.free(x, y):
                continue
            d = y - t
            st = base + (1.6 if d == 0 else 0.6 if d == 1 else 0) - d * fall
            # long low drifts: a gentle wave along each row, a shade darker in its troughs
            st += 0.5 * math.sin(x / 5.0 + y * 0.9 + seed) * (0.4 + 0.6 * noise(x // 6, y // 3, seed))
            if noise(x, y, seed + 1) < sparkle and d > 1:
                st += 2.2
            pl.put(x, y, M('snow', st, 0.9 if d < 2 else 0.7))


def pine(v, cx, base_y, h, w, snowy=0.75, seed=0, base=2.0, plane=None):
    """A snowy spruce in materials: stacked tiers, darker to the right, snow on each
    tier's upper edge, a short trunk on base_y."""
    pl = plane or v.base
    top = base_y - h
    pl.put(cx, base_y, M('timber', 2.0, 0.5))
    pl.put(cx, base_y - 1, M('timber', 2.4, 0.5))
    rows = h - 1
    for i in range(rows):
        y = top + i
        t = (i + 1) / rows
        tier = i % 3
        hw = max(0.0, t * w / 2 * (0.62 + 0.19 * tier) + (0.3 if i > 1 else 0))
        xl, xr = int(round(cx - hw)), int(round(cx + hw))
        for x in range(xl, xr + 1):
            if not v.free(x, y):
                continue
            pl.put(x, y, M('pine', base + (1.2 if x < cx else 0.0) + (0.6 if tier == 0 else 0), 0.7))
        if snowy and i > 0:
            if tier == 0:
                for x in range(xl, xr + 1):
                    if noise(x, y, seed) < snowy and v.free(x, y):
                        pl.put(x, y, M('snow', 8.4 if x <= cx else 6.4, 0.9))
            elif tier == 1 and noise(xl, y, seed + 1) < snowy * 0.6 and v.free(xl, y):
                pl.put(xl, y, M('snow', 7.6, 0.9))
    if snowy and v.free(cx, top):
        pl.put(cx, top, M('snow', 9.0, 0.9))


def lit_window(v, x0, y0, x1, y1, frame='timber', mullion=True, curtain=None, plane=None):
    """A window lit from inside, seen from outdoors: a gold pane brighter at the middle,
    a frame, a cross of muntins, and a sill of snow. curtain: a ramp to hang a curtain
    either side. Returns (cx, cy) for a glow() that spills its light on the snow."""
    pl = plane or v.base
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            mid = mullion and (x == int(cx) or y == int(cy)) and (x1 - x0 >= 4)
            if edge or mid:
                pl.put(x, y, M(frame, 3.0 if edge else 4.0, 0.6))
            else:
                d = math.hypot((x - cx) / max(1, x1 - x0), (y - cy) / max(1, y1 - y0))
                c = LAMP[1] if d < 0.18 else LAMP[2] if d < 0.34 else LAMP[3]
                if curtain and (x in (x0 + 1, x1 - 1)):
                    pl.put(x, y, M(curtain, 6.0, 0.6))
                    continue
                pl.put(x, y, C(c))
    for x in range(x0, x1 + 1):
        pl.put(x, y1 + 1, M('snow', 10.0, 0.9))
    return cx, cy


def snowfall(n, area, count, seed=5, speed=1, sway=0.7, avoid=(), calm_ok=False,
             colours=('#FFFFFF', '#D8E2F6', '#93A2CC')):
    """Flakes falling `speed` px a frame through `area` (x0, y0, x1, y1 inclusive), each on
    one swaying path of n * speed rows that loops, faint where it starts and ends. A flake
    beside a pixel of `avoid` (other moving things, a still object it would cross) or
    beside another flake is hidden that frame, and on the face none falls near the clock
    unless calm_ok."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    w = x1 - x0 + 1
    travel = n * speed
    near = set()
    for (bx, by) in avoid:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near.add((bx + dx, by + dy))
    out = [dict() for _ in range(n)]
    for i in range(count):
        fx = x0 + (i * w / count + rnd.random() * 3) % w
        top = rnd.randint(y0 - travel // 2, max(y0 - travel // 2, y1 - travel // 2))
        ph = rnd.randrange(n)
        sp = rnd.random()
        full = colours[0] if i % 3 == 0 else colours[1]
        for k in range(n):
            s = (k + ph) % n
            y = int(top + s * speed)
            x = int(round(fx + sway * math.sin(2 * math.pi * (s / n + sp))))
            if not (x0 <= x <= x1 and y0 <= y <= y1) or (x, y) in near:
                continue
            if not calm_ok and near_calm(x, y):
                continue
            if any((x + dx, y + dy) in out[k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            out[k][(x, y)] = colours[2] if s in (0, n - 1) else full
    return out


SMOKE = ['#9AA0BC', '#7A809E', '#5C6282', '#454A68']


def smoke(n, x, y, height, lean=0.25, puffs=3, seed=2, palette=SMOKE, width=1.4):
    """Chimney smoke: puffs rising from (x, y) and drifting with the wind (`lean` px across
    per row), each fading as it climbs; the puffs are spaced so the loop is seamless."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for p in range(puffs):
        ph = p / puffs
        wob = rnd.random()
        for k in range(n):
            u = (k / n + ph) % 1.0
            h = u * height
            cx = x + lean * h + 0.8 * math.sin(2 * math.pi * (u * 1.5 + wob))
            cy = y - h
            r = 0.6 + width * u
            shade = palette[min(len(palette) - 1, int(u * len(palette)))]
            for yy in range(int(cy - r), int(cy + r) + 1):
                for xx in range(int(cx - r - 0.5), int(cx + r + 1.5)):
                    if math.hypot(xx - cx, (yy - cy) * 1.3) <= r:
                        out[k][(xx, yy)] = shade
    return out


def glints(n, points, seed=9, colour='#FFFFFF', on=2):
    """Sparkles on snow or ice: each point lights for `on` frames once a loop, at its own time."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for (x, y) in points:
        start = rnd.randrange(n)
        for j in range(on):
            out[(start + j) % n][(x, y)] = colour
    return out


def spaced(frames, avoid):
    """Drop pixels of frames that touch (8-neighbour) any pixel of `avoid` in the same frame:
    avoid is a list of frame dicts (or one set used for every frame)."""
    out = []
    for k, f in enumerate(frames):
        a = avoid if isinstance(avoid, (set, frozenset)) else set().union(*(af[k] for af in avoid))
        near = {(x + dx, y + dy) for (x, y) in a for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        out.append({p: c for p, c in f.items() if p not in near})
    return out
