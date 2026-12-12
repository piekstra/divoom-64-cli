"""Painting in materials: the model the Hearth began and the Coffee Bar grew, as a module any
series can use. Winter Nights is the first on it; coffee/coffee_kit.py still has its own copy
and moves onto this one in a later change.

A picture is two planes of pixels for each version (the face and the art version): a
backdrop that may fill the clock's space (sky, wall) and the scene. A pixel is either a
material, M(ramp, base, recv): a ramp of a material's colours from shadow to full light,
the step it sits at in the room's own dim light, and how squarely it faces the light; or
a fixed colour, C('#rrggbb'), that gives light rather than takes it (sky, flame, a lit
window). Two kinds of light act on materials: a light adds ramp steps (a candle, a lamp,
glow()), and a tint adds a colour on top (sunlight, lamplight on snow). A light or tint
that changes from frame to frame makes the pixels it changes into the `light` layer, so
it never counts as movement beside the clock. Moving things are lists of frames of
{(x, y): colour}, each its own `anim` layer.

A series kit registers its ramps with register_ramps(), which refuses to change a ramp
another kit already registered, and wraps build() with its clock and date colours and
background:

    import paint_kit as pk
    pk.register_ramps({'snow': [...], 'pine': [...]})

    def build(slug, paint, meta, **kw):
        return pk.build(slug, paint, meta, TEXT, BACKGROUND, **kw)

A generator ends with finish(problems, code), from build()'s results: it exits 1 when a check
failed, so regenerate.py reports the design as failed.

Layers, bottom first: the backdrop (bg, may fill the clock's space), the still scene (bg),
the pixels the light changes (light), then each moving thing (anim). The face keeps
x 12-52, y 4-24 for the backdrop only (Version.free); nothing changes beside the clock.
"""
import math
import os
import sys

# The build and emit steps and the colour helpers come from landscape/night_kit.py, which this
# module needs beside it.
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'landscape'))
from night_kit import NightBuilder, emit_versions, rgb, hexc, mix  # noqa: E402

N = 64
CALM = (12, 4, 52, 24)
OWN_LAYERS = ('backdrop', 'scene', 'glow')   # the layers Version.layers() names itself

# Every material's ramp, shadow .. full light: a series kit adds its own with register_ramps.
RAMPS = {}


def register_ramps(ramps):
    """Add a kit's ramps to RAMPS. A name already there must come with the same colours: a kit
    may add ramps but never change one another kit uses, which would change its colours silently."""
    for name, colours in ramps.items():
        if name in RAMPS and RAMPS[name] != list(colours):
            raise ValueError(f'ramp {name!r} is already registered with other colours')
    for name, colours in ramps.items():
        RAMPS[name] = list(colours)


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
        """A moving thing: n frames of {(x, y): colour}; lit: the tints warm it where they fall.
        `name` may not be one layers() gives its own layers: one would replace the other."""
        if name in OWN_LAYERS:
            raise ValueError(f'{name}: the painter names its own layer that; call the moving one something else')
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
        return [layer for layer in out if any(layer[2])]   # a layer with nothing in it is left out


def in_calm(x, y):
    return CALM[0] <= x <= CALM[2] and CALM[1] <= y <= CALM[3] + 1


def near_calm(x, y):
    return CALM[0] - 2 <= x <= CALM[2] + 2 and y <= CALM[3] + 3


def emit(b, face, art, max_colours=240, keep=()):
    """Add both versions' layers to the builder: night_kit.emit_versions, which shares a
    layer the same in both and puts one that differs in as a face layer and an art layer."""
    emit_versions(b, face, art, max_colours=max_colours, keep=keep)


def build(slug, paint, meta, text, background, n=16, speed_ms=150, keep=()):
    """Paint the face and the art version with paint(version), then write and check both.
    text: the (clock, date) colours; background: the scene's own background under everything."""
    face, art = Version(False, n), Version(True, n)
    paint(face)
    paint(art)
    b = NightBuilder(slug)
    emit(b, face, art, keep=keep)
    return b.finish(background, text, meta, speed_ms=speed_ms, frames=n, zoom=(0, n // 2))


def finish(problems, code):
    """End a generator: exit 1 when build() found a problem or `pixoo check` failed, so
    regenerate.py reports the design as failed instead of finishing it."""
    if problems or code:
        print('PROBLEMS:', problems, 'check exit', code)
        sys.exit(1)


def spaced(frames, avoid):
    """Drop pixels of frames that touch (8-neighbour) any pixel of `avoid` in the same frame:
    avoid is a list of frame dicts (or one set used for every frame)."""
    out = []
    for k, f in enumerate(frames):
        a = avoid if isinstance(avoid, (set, frozenset)) else set().union(*(af[k] for af in avoid))
        near = {(x + dx, y + dy) for (x, y) in a for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        out.append({p: c for p, c in f.items() if p not in near})
    return out
