"""latte_kit: what the latte-art close-ups share (latte-heart, latte-rosetta,
latte-tulip, latte-swan, latte-teddy).

One latte seen from straight above, close enough that the drink is about 30 px
across. The cup sits low (its centre near y 44) so the clock's space above it
stays plain surface, and the pitcher or the etching pick comes in from the
right. Light comes from the upper left, as in latte-art: rims and handles are
bright on that side, shadows fall down and to the right, and the cup's rim
shades the drink's upper-left edge.

A design brings a surface, a cup (glaze, handle, a saucer or none), a prop, the
art version's additions, and its pour: for each frame the milk on the drink as
a field (0 crema .. 1 milk), lines etched into it, and where the tool is. The
kit turns those into pixels. A prop's shadow is drop_shadow's, a held tool's
cast_shadow's, so the light falls the same way in every design.

Every design loops the same way (pour_frames): plain crema, the tool comes in,
the design's own frames build the pattern, the tool lifts away, the art holds,
then it drifts a few degrees and softens as the milk sinks into the crema
(settle), so the loop comes back to plain crema without a cut.

The kit's ramps (glazes, surfaces, the latte's crema, props) are its own,
added to coffee_kit's with register_ramps.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M  # noqa: E402

CALM = ck.CALM

RAMPS = {
    # cup glazes
    'porcelain':  ['#26262A', '#3A3A3E', '#535356', '#6E6E70', '#8C8B8A', '#AAA8A4', '#C6C3BD', '#DEDBD4',
                   '#F0EDE6', '#FDFBF6'],
    'sage':       ['#121A15', '#1B271F', '#26352A', '#324536', '#405743', '#516B52', '#647F63', '#7B9478',
                   '#96AC90', '#B4C6AC'],
    'terracotta': ['#22100A', '#381A10', '#522617', '#6C331D', '#874225', '#A0522D', '#B66438', '#C97A49',
                   '#DA945F', '#E8B07E'],
    'onyx':       ['#070708', '#0D0D0F', '#141417', '#1C1C20', '#26262B', '#323238', '#424249', '#5A5A62',
                   '#7E7E88', '#ACACB4'],
    # surfaces
    'nero':       ['#08080A', '#0D0D10', '#131316', '#19191D', '#202025', '#28282E', '#323238', '#3E3E45'],
    'vein':       ['#2C2C32', '#404047', '#5A5A62', '#76767E', '#94949A', '#B2B2B6', '#CDCDD0', '#E6E6E6'],
    'slate':      ['#0D1013', '#13171B', '#191F24', '#20272E', '#283038', '#313A43', '#3C4650', '#49545F',
                   '#5A6670'],
    'indigo':     ['#090D1A', '#0F1526', '#151D33', '#1C2641', '#243050', '#2D3B60', '#384871', '#465783',
                   '#576896'],
    'copper':     ['#1C0B05', '#2B1208', '#3C1B0C', '#4F2611', '#633217', '#7A3F1D', '#924E25', '#AC5F2F',
                   '#C6743C', '#DE8E4E', '#F2AC68'],
    # the drink: a browner crema than the café's, for a latte's surface
    'latte':      ['#2E1408', '#45200D', '#5C2C13', '#733818', '#88461F', '#9C5628', '#B06934', '#C27F45',
                   '#D49A61', '#E4B886', '#F2D6B0'],
    # props
    'cinnamon':   ['#1E0C06', '#2E1309', '#401B0D', '#542412', '#6A2F17', '#803B1D', '#984A25', '#B05C30',
                   '#C6703E'],
    'rose':       ['#1E0408', '#30070D', '#460C14', '#5E121C', '#781A25', '#942430', '#B0303C', '#CA4450',
                   '#E06068', '#F08A8E'],
    'honey':      ['#2A1404', '#432006', '#5E2E08', '#7C400A', '#9C560E', '#BC6E14', '#D88A1E', '#EEA830',
                   '#FAC64E', '#FFE07E'],
    'paper':      ['#2E2C2A', '#46433F', '#625E58', '#827C74', '#A29B91', '#C0B9AE', '#D9D3C8', '#ECE7DD',
                   '#F8F5EE', '#FFFFFA'],
}
ck.register_ramps(RAMPS)

LATTE = RAMPS['latte']
MILK = ck.RAMPS['milk']
ETCH = LATTE[3]

YY, XX = np.mgrid[0:64, 0:64].astype(float)


def mix(a, b, t):
    return ck.mix(a, b, max(0.0, min(1.0, t)))


def facing(x, y, cx, cy):
    """How much a round thing's edge at (x, y) faces the light, up and to the left: -1..1."""
    return -math.cos(math.atan2(y - cy, x - cx) + math.pi / 4)


def daylight(strength=1.0, reach=118.0):
    """Soft light from the upper left over the whole picture: `strength` ramp steps at the
    top-left corner, none at the bottom right."""
    def f(x, y, k):
        return strength * max(0.0, 1 - (x + y) / reach)
    return f


def quiet(v, x, y, pad=1):
    """On the face, the clock's space and a pixel around it: plain surface, no detail."""
    return (not v.art) and CALM[0] - pad <= x <= CALM[2] + pad and CALM[1] - pad <= y <= CALM[3] + pad + 1


def calm_fade(v, x, y, soft=4.0):
    """0 in the clock's space on the face, rising to 1 `soft` px outside it: how much
    texture a surface may show there. Always 1 on the art version."""
    if v.art:
        return 1.0
    dx = max(CALM[0] - 1 - x, 0, x - CALM[2] - 1)
    dy = max(CALM[1] - 1 - y, 0, y - CALM[3] - 2)
    return min(1.0, math.hypot(dx, dy) / soft)


def noise(x, y, k=0):
    return ck.noise(x, y, k)


def smooth_noise(x, y, k=0, scale=6.0):
    """Value noise, bilinear between lattice points `scale` apart: 0..1."""
    gx, gy = x / scale, y / scale
    x0, y0 = math.floor(gx), math.floor(gy)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = noise(x0, y0, k), noise(x0 + 1, y0, k)
    c, d = noise(x0, y0 + 1, k), noise(x0 + 1, y0 + 1, k)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


# ---- shadows: the light is up and to the left, so they fall down and to the right

def shade(plane, pts, depth=1.5, to=None, ramp=None):
    """Darken plane's materials at pts by `depth` ramp steps, or to step `to`; only
    those of `ramp` when it is given."""
    for (x, y) in pts:
        p = plane.get(x, y)
        if p and p[0] == 'm' and (ramp is None or p[1] == ramp):
            plane.put(x, y, M(p[1], p[2] - depth if to is None else to, p[3]))


def drop_shadow(plane, pts, offsets=((1, 2),), depth=1.5, to=None, ramp=None):
    """The shadow a prop lying on the surface throws on plane: each of its pixels pts
    shades the pixel `offsets` away (one right and two down: a low thing such as a
    bean throws a shorter one), wherever the prop itself is not. depth, to, ramp: as
    for shade."""
    own = set(pts)
    shade(plane, {(x + dx, y + dy) for (x, y) in own for (dx, dy) in offsets} - own, depth, to, ramp)


def cast_shadow(d, pts, amount, offset=(2, 3)):
    """A held tool's shadow in the drink's frame d: the drink's pixels `offset` from the
    tool's pixels pts (farther than a prop's, as the tool is held above the cup) mixed
    `amount` toward dark crema."""
    for (x, y) in pts:
        q = (x + offset[0], y + offset[1])
        if q not in pts and q in d:
            d[q] = mix(d[q], '#1C0E06', amount)


# ---- the cup

class Cup:
    """A cup from straight above: a glazed lip, the inner wall (in `inner` glaze, if the
    inside is glazed differently), the drink inside (radius r), a handle sticking out at
    `handle` degrees (0 is to the right, 90 down), and optionally a saucer of radius `saucer`."""

    def __init__(self, cx, cy, r=14.4, glaze='porcelain', lip_step=7.0, wall=1.3, lip=1.8, handle=None,
                 saucer=None, saucer_glaze=None, speckle=0.0, inner=None):
        self.cx, self.cy, self.r = cx, cy, r
        self.glaze, self.lip_step = glaze, lip_step
        self.wall, self.lip = wall, lip
        self.r_out = r + wall + lip
        self.handle = handle
        self.saucer = saucer
        self.saucer_glaze = saucer_glaze or glaze
        self.speckle = speckle
        self.inner = inner or glaze

    def f(self, x, y):
        return facing(x, y, self.cx, self.cy)

    def d(self, x, y):
        return math.hypot(x - self.cx, y - self.cy)

    def handle_pts(self):
        """The handle's pixels: (x, y, how much its side faces the light -1..1, distance out from the centre)."""
        if self.handle is None:
            return []
        a = math.radians(self.handle)
        ux, uy = math.cos(a), math.sin(a)
        px, py = -uy, ux
        out = []
        for y in range(64):
            for x in range(64):
                rx, ry = x - self.cx, y - self.cy
                t = rx * ux + ry * uy
                n = rx * px + ry * py
                if self.r_out - 1.0 <= t <= self.r_out + 4.6 and abs(n) <= 1.7 - max(0.0, t - self.r_out - 3.4) * 0.6:
                    side = n * (px * -1 + py * -1) / math.sqrt(2)      # > 0 on the side toward the upper left
                    out.append((x, y, max(-1.0, min(1.0, side / 1.2)), t))
        return out

    def _shadow(self, radius, dx, dy, also=(), pad=0):
        """The pixels the shadow of a disk of `radius` on the cup's centre covers when it
        falls (dx, dy) away, outside the disk itself, with those of `also` (the handle's
        shadow): looked for from `pad` px above and left of the disk to 4 px below and
        right of it."""
        cx, cy = self.cx, self.cy
        out = set()
        for y in range(int(cy - radius) - pad, int(cy + radius) + 5):
            for x in range(int(cx - radius) - pad, int(cx + radius) + 5):
                if math.hypot(x - cx, y - cy) <= radius + 0.3:
                    continue
                if math.hypot(x - cx - dx, y - cy - dy) <= radius + 0.3 or (x, y) in also:
                    out.add((x, y))
        return out

    def draw(self, v):
        pl = v.base
        hp = self.handle_pts()
        hshadow = {(x + 1, y + 2) for (x, y, _, _) in hp}
        outer = self.saucer or self.r_out
        # the shadow on the surface, down and to the right
        shade(v.back, self._shadow(outer, 1.6, 2.2, also=hshadow if not self.saucer else (), pad=1), 1.7)
        if self.saucer:
            rs = self.saucer
            for y in range(int(self.cy - rs) - 1, int(self.cy + rs) + 2):
                for x in range(int(self.cx - rs) - 1, int(self.cx + rs) + 2):
                    d = self.d(x, y)
                    if d > rs + 0.3 or not v.free(x, y):
                        continue
                    f = self.f(x, y)
                    if d > rs - 1.3:
                        st = self.lip_step - 0.2 + 1.4 * f      # the saucer's raised rim
                    else:
                        st = self.lip_step - 1.4 - 0.8 * f      # the well dips: shaded toward the light
                    pl.put(x, y, M(self.saucer_glaze, st, 0.7))
            # the cup's shadow on the saucer
            shade(pl, self._shadow(self.r_out, 1.4, 1.9, also=hshadow), 2.0, ramp=self.saucer_glaze)
        # the handle
        for (x, y, side, t) in hp:
            st = self.lip_step - 0.6 + 1.6 * side - (0.6 if t > self.r_out + 3.6 else 0.0)
            pl.put(x, y, M(self.glaze, st, 0.7))
        # the lip and the inner wall
        for y in range(int(self.cy - self.r_out) - 1, int(self.cy + self.r_out) + 2):
            for x in range(int(self.cx - self.r_out) - 1, int(self.cx + self.r_out) + 2):
                d = self.d(x, y)
                if d > self.r_out + 0.3 or d <= self.r + 0.3:
                    continue
                f = self.f(x, y)
                if d > self.r + self.wall + 0.3:
                    outer_edge = d > self.r_out - 0.7
                    st = self.lip_step + 1.5 * f - (0.7 if outer_edge and f < 0 else 0.0)
                    pl.put(x, y, M(self.glaze, st, 0.7))
                else:
                    st = (self.lip_step if self.inner == self.glaze else 7.0) - 1.6 - 2.0 * f
                    pl.put(x, y, M(self.inner, st, 0.7))
        if self.speckle:
            for (x, y), p in list(pl.px.items()):
                if p[0] == 'm' and p[1] in (self.glaze, self.saucer_glaze) and noise(x, y, 41) < self.speckle:
                    pl.put(x, y, M('walnut', 2.6 + 1.2 * noise(x, y, 42), 0.4))


# ---- props

def bean(v, x, y, flip=False):
    """A roasted coffee bean, 3 by 4 px (4 by 3 flipped): oily and glinting on its upper
    left, its dark seam down the middle, and a shadow on the surface below."""
    rows = ((1, 0, 6.0), (2, 0, 4.6), (0, 1, 6.4), (1, 1, 2.0), (2, 1, 4.2), (0, 2, 5.0), (1, 2, 2.2),
            (2, 2, 3.6), (1, 3, 3.4))
    px = [((dy, dx) if flip else (dx, dy), st) for (dx, dy, st) in rows]
    drop_shadow(v.back, [(x + dx, y + dy) for (dx, dy), _ in px], ((1, 1),), 1.4)
    for (dx, dy), st in px:
        v.base.put(x + dx, y + dy, M('coffee', st + 1.0, 0.8))
    gx, gy = (x + 1, y) if not flip else (x, y + 1)
    v.base.put(gx, gy, M('crema', 4.6, 0.8))         # the glint


# ---- shapes, as signed distances (negative inside) over arrays of local coordinates

def circle(U, V, x, y, r):
    return np.hypot(U - x, V - y) - r


def ellipse(U, V, x, y, rx, ry):
    return (np.hypot((U - x) / rx, (V - y) / ry) - 1) * min(rx, ry)


def capsule(U, V, pts, r):
    """Distance to a polyline, less r: a stroke r thick each side."""
    best = np.full(U.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy or 1e-9
        t = np.clip(((U - ax) * dx + (V - ay) * dy) / ll, 0, 1)
        best = np.minimum(best, np.hypot(U - ax - t * dx, V - ay - t * dy))
    return best - r


def heart(U, V, x0, tip, sx, sy):
    """A heart standing on its point at (x0, tip), lobes up: about 1.2 sx wide and 1.1 sy tall."""
    px = np.abs(U - x0) / sx
    py = (tip - V) / sy
    lobe = np.hypot(px - 0.25, py - 0.75) - math.sqrt(2) / 4
    q = 0.5 * np.maximum(px + py, 0)
    side = np.sqrt(np.minimum(px ** 2 + (py - 1) ** 2, (px - q) ** 2 + (py - q) ** 2)) * np.sign(px - py)
    return np.where(px + py > 1, lobe, side) * min(sx, sy)


def cut(a, b, gap=0.0):
    """a with b (grown by gap) taken out of it."""
    return np.maximum(a, gap - b)


def cover(sd, soft=0.5):
    """Milk coverage from a signed distance: 1 inside, 0 outside, a pixel's ramp at the edge."""
    return np.clip(0.5 - sd / (2 * soft), 0, 1)


def spline(ctrl, step=0.35):
    """A smooth path through the control points (Catmull-Rom), as points about `step` apart."""
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        m = max(2, int(seg / step))
        for j in range(m):
            t = j / m
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(tuple(ctrl[-1]))
    return out


def crack(ctrl, seed, rough=0.3, depth=4):
    """A jagged path through ctrl, as stone veins and cracks run: each segment is split at
    its middle and the middle pushed sideways by up to `rough` of its length, `depth` times."""
    rnd = random.Random(seed)
    pts = [tuple(p) for p in ctrl]
    for _ in range(depth):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
            o = rnd.uniform(-rough, rough) * L
            out += [((a[0] + b[0]) / 2 - (b[1] - a[1]) / L * o, (a[1] + b[1]) / 2 + (b[0] - a[0]) / L * o), b]
        pts = out
    return pts


def walk(pts, step=0.4):
    """The pixels a polyline passes through, in order, each once."""
    out = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        for i in range(max(1, int(L / step))):
            t = i / max(1, int(L / step))
            p = (int(round(a[0] + (b[0] - a[0]) * t)), int(round(a[1] + (b[1] - a[1]) * t)))
            if not out or out[-1] != p:
                out.append(p)
    return out


def path_length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def along(U, V, pts):
    """For each point, against the polyline pts: the arc length s of its nearest point, the
    signed distance n across the path (positive to the right of travel), and the distance."""
    best = np.full(U.shape, 1e9)
    S = np.zeros(U.shape)
    Nn = np.zeros(U.shape)
    s0 = 0.0
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1e-9
        t = np.clip(((U - ax) * dx + (V - ay) * dy) / (L * L), 0, 1)
        d = np.hypot(U - ax - t * dx, V - ay - t * dy)
        n = ((U - ax) * -dy + (V - ay) * dx) / L
        m = d < best
        best = np.where(m, d, best)
        S = np.where(m, s0 + t * L, S)
        Nn = np.where(m, n, Nn)
        s0 += L
    return S, Nn, best


def point_at(pts, s):
    """The point at arc length s along pts, and the unit direction of travel there."""
    s0 = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s0 + L >= s or b is pts[-1]:
            t = 0.0 if L == 0 else max(0.0, min(1.0, (s - s0) / L))
            point = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            return point, ((b[0] - a[0]) / (L or 1), (b[1] - a[1]) / (L or 1))
        s0 += L
    return pts[-1], (0.0, 1.0)


def rosetta(U, V, pts, width, spacing=3.0, curve=0.05, scallop=0.22, upto=None, fresh=1.6, line=0.5):
    """Stacked rosetta leaves along the path pts, which runs from the wide end to the tip:
    white bands `spacing` apart split by thin crema lines that bow toward the wide end,
    the outline scalloped at each line. width(t) is the half-width at t (an array: 0 wide
    end .. 1 tip).
    upto: only the leaves poured so far (arc length reached); the newest is narrower.
    Returns a signed distance."""
    S, Nn, dist = along(U, V, pts)
    L = path_length(pts)
    t = np.clip(S / L, 0, 1)
    W = width(t)
    beta = S - curve * Nn ** 2
    ph = np.mod(beta / spacing, 1.0)
    W = W * (1 - scallop * (1 - np.sin(math.pi * ph)) ** 2)
    if upto is not None:
        age = np.clip((upto - beta) / fresh, 0, 1)
        W = W * (0.45 + 0.55 * age)
        W = np.where(beta > upto, -1.0, W)
    outline = np.abs(Nn) - W
    db = np.abs(np.mod(beta + spacing / 2, spacing) - spacing / 2)
    gap = db / np.sqrt(1 + (2 * curve * Nn) ** 2)
    beyond = np.where((S <= 1e-6) | (S >= L - 1e-6), dist, -1.0)      # past either end of the path
    sd = np.maximum(outline, np.maximum(line - gap, beyond))
    return sd


def drag(U, V, x0, y0, y1, amount, width, reach=1.0, top_width=None):
    """The pull-through: coordinates to sample the pattern at so that it is pulled along +V
    near the line x = x0 from y0 toward y1, as far as `reach` (0..1) of the way. The pull is
    `amount` px at the line and falls off over `width` px across it (narrower near y0
    when top_width is given). Returns the displaced V."""
    t = np.clip((V - y0) / (y1 - y0), 0, 1)
    w = width if top_width is None else top_width + (width - top_width) * t
    y_now = y0 + (y1 - y0) * reach
    ahead = np.clip(1 - (V - y_now) / 3.0, 0, 1)
    D = amount * reach * np.exp(-((U - x0) / w) ** 2) * ahead
    return V - D


def leaf_width(wmax, base=0.42, power=1.2, tip=1.0):
    """A rosetta's half-width along it (t 0 at the wide end .. 1 at the tip): a rounded
    base, widest at `base`, tapering to the tip."""
    def W(t):
        u = np.clip(t / base, 0, 1)
        rise = np.sqrt(u * (2 - u))
        taper = np.clip(1 - (t - base) / (1 - base), 0, 1) ** power
        return wmax * np.where(t < base, rise, taper) + tip
    return W


def blur(a, s):
    """Gaussian blur of a 64x64 field (zero beyond its edges)."""
    if s <= 0.05:
        return a
    rad = int(math.ceil(3 * s))
    k = np.exp(-0.5 * (np.arange(-rad, rad + 1) / s) ** 2)
    k /= k.sum()
    p = np.pad(a, ((0, 0), (rad, rad)))
    h = sum(k[i] * p[:, i:i + a.shape[1]] for i in range(2 * rad + 1))
    p = np.pad(h, ((rad, rad), (0, 0)))
    return sum(k[i] * p[i:i + a.shape[0], :] for i in range(2 * rad + 1))


# ---- the drink and the pour

class Drink:
    """The drink's surface in a cup: its plain crema, and each frame's colours from a milk
    field (0..1 over the panel), an etch field (crema lines drawn into the foam) and the tool."""

    def __init__(self, cup):
        self.cup = cup
        self.cx, self.cy, self.r = cup.cx, cup.cy, cup.r
        self.U, self.V = XX - self.cx, YY - self.cy
        self.mask = np.hypot(self.U, self.V) <= self.r + 0.3
        self.pixels = [(int(x), int(y)) for y, x in zip(*np.nonzero(self.mask))]
        self.base = {p: self._crema(*p) for p in self.pixels}

    def _crema(self, x, y):
        d = math.hypot(x - self.cx, y - self.cy)
        f = facing(x, y, self.cx, self.cy)
        edge = self.r - d
        if edge < 1.0:
            st = 3.0
        elif edge < 2.2:
            st = 4.0
        else:
            st = 4.7 + 0.9 * (smooth_noise(x, y, 23, 5.0) - 0.5)
            if smooth_noise(x, y, 29, 3.0) > 0.78:
                st += 0.8                               # a paler fleck in the crema
        if f > 0.2 and edge < 3.2:
            st -= 1.0 if edge < 1.8 else 0.5            # the rim's shadow, upper left
        return ck.ramp_colour('latte', st)

    def shadowed(self, x, y):
        f = facing(x, y, self.cx, self.cy)
        return f > 0.2 and self.r - math.hypot(x - self.cx, y - self.cy) < 3.2

    def frame(self, milk, etch=None, soft=False):
        """Colours of the drink's pixels. soft: blend continuously (while the art settles);
        otherwise milk, its edge and crema are three clean tones."""
        d = {}
        for (x, y) in self.pixels:
            base = self.base[(x, y)]
            m = float(milk[y, x])
            white = MILK[8] if self.shadowed(x, y) else MILK[9]
            if soft:
                q = round(m * 10) / 10
                c = mix(base, white, q ** 0.9)
            elif m >= 0.72:
                c = white
                if milk[min(63, y + 1), min(63, x + 1)] < 0.5 and not self.shadowed(x, y):
                    c = MILK[8]                          # the foam's edge away from the light
            elif m >= 0.3:
                c = mix(base, white, 0.55)
            else:
                c = base
            if etch is not None:
                e = float(etch[y, x])
                if soft:
                    c = mix(c, ETCH, round(min(1.0, e) * 10) / 10 * 0.9)
                elif e >= 0.5:
                    c = ETCH
                elif e >= 0.25:
                    c = mix(c, ETCH, 0.5)
            d[(x, y)] = c
        return d


def settle(final, t, cx=0.0, cy=0.0, turn=7.0):
    """The loop's end, t from 0 to 1: the finished art turns `turn` degrees about the cup's
    centre, softens and sinks into the crema. final(U, V) gives (milk, etch) over local
    coordinates. Returns (milk, etch) fields."""
    a = math.radians(turn) * t
    ca, sa = math.cos(a), math.sin(a)
    U0, V0 = XX - cx, YY - cy
    U, V = ca * U0 + sa * V0, -sa * U0 + ca * V0
    milk, etch = final(U, V)
    keep = 1 - t ** 1.5
    milk = blur(milk, 0.3 + 2.2 * t ** 1.2) * keep
    etch = None if etch is None else blur(etch, 0.3 + 1.8 * t ** 1.2) * keep
    return milk, etch


def pour_frames(drink, n, pour, final, settle_from, enter, leave, turn=7.0):
    """The drink's n frames, looping as every close-up does. Frame 0 is plain crema; in
    frame 1 the tool comes in over the rim (enter). From frame 2, pour(k) gives the
    design's own frames as (milk, etch, tool): the fields over the panel and a function
    drawing the tool, or None. Once pour(k) gives None the pattern is finished: frame k
    is the finished art, final(U, V) over the drink's local coordinates, with the tool
    lifting away (leave). The art then holds until settle_from, when it turns, softens
    and sinks back to plain crema. enter, leave and the tools draw into a frame
    {(x, y): colour} (see pitcher_at). The tool must lift away before settle_from: a
    pour that runs into the settle raises ValueError."""
    plain = np.zeros((64, 64))
    milk_end, etch_end = final(drink.U, drink.V)
    script = [(plain, None, None), (plain, None, enter)]
    for k in range(2, settle_from):
        step = pour(k)
        if step is None:
            break
        script.append(step)
    else:
        raise ValueError(f'the pour runs to frame {settle_from - 1}: it must lift away before '
                         f'the settle starts at frame {settle_from}')
    script.append((milk_end, etch_end, leave))
    out = []
    count = n - settle_from
    for k in range(n):
        if k < settle_from:
            milk, etch, tool = script[k] if k < len(script) else (milk_end, etch_end, None)
            d = drink.frame(milk, etch)
            if tool:
                tool(d)
        else:
            t = (k - settle_from + 1) / count
            milk, etch = settle(final, t, drink.cx, drink.cy, turn)
            d = drink.frame(milk, etch, soft=True)
        out.append(d)
    return out


# ---- tools

def pitcher_at(drink, axis, size=1.15):
    """at(tip): a tool for pour_frames, the pitcher (see pitcher) with its spout at tip,
    its body along axis, its shadow on drink."""
    return lambda tip: (lambda d: pitcher(d, tip, axis, size, drink))


def pick_at(axis, length=26):
    """at(tip): a tool for pour_frames, the etching pick (see pick) with its point at tip."""
    return lambda tip: (lambda d: pick(d, tip, axis, length))


STEEL = {'hi': '#EEF2F4', 'lit': '#BCC3C8', 'mid': '#92999E', 'dim': '#6C7378', 'dark': '#4A5054', 'deep': '#2E3337'}


def pitcher(d, tip, axis=(1.0, 0.3), size=1.15, drink=None):
    """A steel milk pitcher from above, tipped toward its spout at `tip`, its body lying
    along `axis` from there: the pointed spout with milk running down its channel, the
    rim bright toward the light, the milk inside, the inner wall, the tipped body showing
    beyond the rim on the far side, and the handle. With `drink`, its shadow falls on the
    drink below, down and to the right."""
    m = math.hypot(*axis)
    ax, ay = axis[0] / m, axis[1] / m
    R = 6.6 * size                    # the rim
    ca = 3.4 * size + R               # the rim's centre, from the tip along the axis
    pts = {}
    lo = int(min(tip[0], tip[0] + ax * (ca + R + 5)) - R - 3)
    hi = int(max(tip[0], tip[0] + ax * (ca + R + 5)) + R + 3)
    vlo = int(min(tip[1], tip[1] + ay * (ca + R + 5)) - R - 3)
    vhi = int(max(tip[1], tip[1] + ay * (ca + R + 5)) + R + 3)
    for y in range(vlo, vhi + 1):
        for x in range(lo, hi + 1):
            rx, ry = x - tip[0], y - tip[1]
            a = rx * ax + ry * ay                       # along the pitcher, from the tip
            b = -rx * ay + ry * ax                      # across it
            lit = -0.7 * (x - (tip[0] + ax * ca)) - 0.7 * (y - (tip[1] + ay * ca))
            dr = math.hypot(a - ca, b)
            body = math.hypot(a - ca - 2.6 * size, (b - 0.6) * 1.05)
            hd = math.hypot((a - ca - R - 1.6 * size) / (2.9 * size), b / (2.5 * size))
            spout = 0 <= a <= ca - R + 1.5 and abs(b) <= 0.5 + a * 0.62
            c = None
            if dr <= R:
                if dr > R - 1.25:
                    c = (STEEL['hi'] if lit > 2.0 else STEEL['lit'] if lit > -1.0 else
                         STEEL['mid'] if lit > -4 else STEEL['dim'])
                elif a < ca - 1.2 * size and dr <= R - 1.9:
                    c = '#F4EEE2' if lit > -1.5 else '#E2D8C8'                  # the milk, run toward the spout
                else:
                    c = STEEL['deep'] if lit > 1 else STEEL['dark'] if lit > -2 else STEEL['dim']   # the inner wall
            elif spout:
                edge = abs(b) > a * 0.62 - 0.6
                if not edge and abs(b) < 0.6:
                    c = '#F4EEE2'                                               # milk running down the spout
                else:
                    c = STEEL['hi'] if b < 0 and edge else STEEL['lit'] if b < 0 else STEEL['dim']
                if a < 0.6:
                    c = '#FFFCF4'
            elif body <= R:
                c = STEEL['deep'] if body > R - 1.3 else STEEL['dark']
            elif 0.62 <= hd <= 1.0 and a > ca + R - 0.5:
                c = STEEL['lit'] if b < 0 else STEEL['dim']
            if c:
                pts[(x, y)] = c
    if drink is not None:
        cast_shadow(d, pts, 0.38)
    d.update(pts)


def pick(d, tip, axis=(0.8, 0.6), length=26):
    """An etching pick from above: a fine steel point at `tip` with crema on it, its shaft
    out along `axis`, a dark grip, and its shadow on the drink below, down and to the right."""
    m = math.hypot(*axis)
    ax, ay = axis[0] / m, axis[1] / m
    pts = {}
    for i in range(length + 1):
        x, y = tip[0] + ax * i, tip[1] + ay * i
        xi, yi = int(round(x)), int(round(y))
        if i == 0:
            c = '#3A2A20'
        elif i < 12:
            c = STEEL['hi'] if i % 4 == 1 else STEEL['lit']
        else:
            c = '#2A2624' if i % 5 else '#4A4440'
        pts[(xi, yi)] = c
        if i >= 12:
            pts[(int(round(x + ay)), int(round(y - ax)))] = '#3E3834' if i % 5 else '#5C5650'
    cast_shadow(d, pts, 0.3)
    d.update(pts)
