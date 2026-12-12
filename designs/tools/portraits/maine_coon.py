"""@maine-coon: a brown classic-tabby Maine Coon, head and shoulders, in
three-quarter view against a soft dusk-blue studio backdrop: the series' second
cat. A broad head turned a little to the viewer's left, a tabby M on the
forehead with stripes running back over the crown, a thin line from the
outer corner of each eye curving down into a swirl on the cheek, a broad
squarish cream muzzle with rows of whisker spots and long white whiskers,
a brick-red nose, and big green-gold almond eyes ringed in cream. Large ears
set high, cream furnishings spilling out of them and a dark lynx tuft at
each tip. Round the neck and chest a huge lion's ruff of long fur: layers of
clumps hanging to soft points, each lighter toward its point, cream down
the front and buff to brown tabby round the sides, a dark line under each
layer's points; tabby swirls on the shoulders. The cat holds still most of
its 8.8 s loop; each move is a held pose: the whiskers twitch once, the near
ear's tuft flicks once, the points of the ruff's outer layer stir a pixel,
and the cat gives one slow blink."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portrait_kit as pk  # noqa: E402
from portrait_kit import (N, Fur, Iris, View, dome, smax, bump, ellipse_r, tri_sdf, normals, lambert,  # noqa: E402
                          strands, eye, rim_light, keyed)

SLUG = 'maine-coon'
TEXT = ('#FFF4EA', '#F2C9B0')  # the series' clock and date (tuxedo_cat.py)
META = {"title": "Maine Coon", "category": "nature",
        "description": "A brown tabby Maine Coon in its great lion's ruff sits for its portrait, green-gold eyes "
                       "calm, then gives a slow blink. #cat #mainecoon #pixelart"}

FRAMES = 44
SPEED_MS = 200
SCRATCH = os.path.join(os.path.expanduser('~/.cache/pixoo-designs'), SLUG)

# ---------------------------------------------------------------- colours

# The tabby's ground: a warm brown, deep in the shadows and tawny in the
# light; its stripes are the same ramp a few bands down.
TABBY = Fur(['#1A100A', '#2A1A10', '#3E2816', '#56381E', '#704C28', '#8C6434', '#A67E46', '#BE985C',
             '#D4B27A'], rim='#F4D8B2')
# The ruff at the cheeks and sides: a buff between the tabby and the cream.
BUFF = Fur(['#2A1C12', '#40301E', '#5C4428', '#785C36', '#947446', '#AE8E5A', '#C4A672', '#D8BE8E',
            '#EAD6AE'], rim='#FAE8C8')
# The muzzle, chin and the front of the ruff.
CREAM = Fur(['#3A2C22', '#56442F', '#73604A', '#917C62', '#AE987C', '#C6B296', '#DACAAE', '#EADFC8',
             '#F6F0E2'], rim='#FFF8EA')
SKIN = Fur(['#2A1814', '#462822', '#663C32', '#865246'])  # inside the ears, in shadow
NOSE = Fur(['#3E1812', '#64281E', '#8A3A2C', '#AC5240', '#C86C58'])
GREEN = Iris(top='#4A5216', mid='#8CA22C', low='#D8C84E', pupil='#0A0806', rim='#1A110A', lower='#6A5236',
             glint='#FFFFF4')
FURS = {'tabby': TABBY, 'buff': BUFF, 'cream': CREAM}
WHISKER = '#F6F2EA'
MOUTH = '#3A2218'

# ---------------------------------------------------------------- pose

FACE = View(33, 50.0, 0.80)
ART = View(33.5, 29.5, 0.92, art=True)

# The head is turned TURN radians toward the viewer's left: a point z units
# toward the viewer shifts left by z sin(TURN), so the muzzle and the eyes
# sit left of the skull.
TURN = 0.27
CT, ST = math.cos(TURN), math.sin(TURN)


def tx(x, z):
    return x * CT - z * ST


def depth(x):
    """How far toward the viewer the face's surface is at x (head units)."""
    return 11.0 * math.sqrt(max(0.0, 1 - (x / 18.0) ** 2))


def hp(x, y):
    """A point on the face's surface at x across (before the turn), turned."""
    return tx(x, depth(x)), y


def superdome(X, Y, cx, cy, rx, ry, h, p=3.0):
    """A dome with a squarer footprint: the Maine Coon's boxy muzzle."""
    r = (np.abs((X - cx) / rx) ** p + np.abs((Y - cy) / ry) ** p) ** (1 / p)
    return np.where(r < 1, h * np.sqrt(np.clip(1 - r * r, 0, None)), -h * (r - 1))


# ---------------------------------------------------------------- the head

MUZ = (tx(0, 12), 9.6)  # the muzzle's centre
NOSE_AT = (tx(0, 15), 6.2)


def head_h(X, Y):
    """A broad, slightly long head: a rounded crown, high cheekbones, a big
    square muzzle with a firm chin, the brows over deep-set eyes."""
    skull = dome(X, Y, tx(0, 0), -4.0, 14.8, 12.6, 13)
    cheeks = dome(X, Y, tx(0, 3), 4.6, 16.8, 9.2, 11)
    muzzle = superdome(X, Y, MUZ[0], MUZ[1], 7.2, 5.0, 15)
    chin = dome(X, Y, tx(0, 9), 14.2, 4.6, 2.8, 9)
    h = smax(smax(smax(skull, cheeks, 5), muzzle, 3), chin, 2)
    pads = np.maximum(dome(X, Y, tx(-3.3, 14), 9.6, 3.8, 3.0, 1.4), dome(X, Y, tx(3.3, 14), 9.6, 3.8, 3.0, 1.4))
    h = bump(h, pads)
    h = bump(h, dome(X, Y, tx(0, 13), 1.5, 2.4, 6.0, 1.0))  # bridge of the nose
    sockets = np.maximum(dome(X, Y, tx(-8, 8), 0.6, 4.8, 3.8, 1.0), dome(X, Y, tx(8, 8), 0.6, 4.8, 3.8, 1.0))
    return np.where(h > 0, h - np.clip(sockets, 0, None), h)


def body_h(X, Y):
    chest = dome(X, Y, -1.0, 33, 24, 18, 15)
    shoulders = np.maximum(dome(X, Y, -18, 42, 14, 16, 12), dome(X, Y, 16, 41, 15, 16, 12))
    return smax(chest, shoulders, 5)


FILL = np.array([0.62, -0.15, 0.77])  # a soft fill from the right


def shade(nx, ny, nz, kd=0.95, kf=0.16):
    fill = np.clip(nx * FILL[0] + ny * FILL[1] + nz * FILL[2], 0, 1)
    return kd * lambert(nx, ny, nz, ambient=0.06, wrap=0.25) + kf * fill


def darken(cv, mask, steps, furs=FURS):
    """Move the coat under mask `steps` down its ramp: a stripe or a shadow
    stays a coat colour instead of a muddy mix."""
    for name, fur in furs.items():
        for (y, x) in zip(*np.nonzero(mask & (cv.coat == name))):
            b = cv.band[y, x] if cv.band[y, x] >= 0 else 4
            cv.band[y, x] = max(0, b - steps)
            cv.col[y, x] = fur.colour(cv.band[y, x])


def lighten(cv, mask, steps, furs=FURS):
    darken(cv, mask, -steps, furs)
    for name, fur in furs.items():
        m = mask & (cv.coat == name)
        cv.band[m] = np.minimum(cv.band[m], len(fur.ramp) - 1)
        for (y, x) in zip(*np.nonzero(m)):
            cv.col[y, x] = fur.colour(cv.band[y, x])


def dilate1(m):
    pad = np.pad(m, 1)
    out = np.zeros_like(m)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            out |= pad[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
    return out


def shifted(m, dx, dy):
    out = np.zeros_like(m)
    ys, xs = np.nonzero(m)
    ys, xs = ys + dy, xs + dx
    ok = (ys >= 0) & (ys < N) & (xs >= 0) & (xs < N)
    out[ys[ok], xs[ok]] = True
    return out


def pixel_path(view, pts, n=6):
    """The panel pixels along a smooth curve through model points, in order, each once."""
    out = []
    curve = pk.smooth_path(pts, n)
    for a, b in zip(curve[:-1], curve[1:]):
        x0, y0 = view.px(*a)
        x1, y1 = view.px(*b)
        for p in pk.line_points(x0, y0, x1, y1):
            if not out or out[-1] != p:
                out.append(p)
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def mark(view, pts, width=1):
    """A mask of the pixels along a curve (a tabby stripe), `width` 1 or 2."""
    m = np.zeros((N, N), bool)
    for (x, y) in pixel_path(view, pts):
        if 0 <= x < N and 0 <= y < N:
            m[y, x] = True
    if width > 1:
        m |= shifted(m, 0, 1)
    return m


# ---------------------------------------------------------------- tufts of long fur

def tuft_mask(X, Y, root, tip, r0, bend=0.0):
    """A tuft: a stroke from root to tip that tapers to a point, bowed
    sideways by `bend`. Returns its mask, its across-shading (0..1) and t,
    0 at the root to 1 at the tip, per pixel."""
    (rx, ry), (tx_, ty) = root, tip
    dx, dy = tx_ - rx, ty - ry
    L = math.hypot(dx, dy)
    mx, my = rx + dx * 0.5 - dy / L * bend, ry + dy * 0.5 + dx / L * bend
    m, lit = pk.stroke(X, Y, [(rx, ry), (mx, my), (tx_, ty)], r0, 0.25)
    t = np.clip(((X - rx) * dx + (Y - ry) * dy) / (L * L), 0, 1)
    return m, lit, t


def paint_tufts(cv, X, Y, tufts, view, base, shadow=1, edge=2):
    """Paint tufts in order, each over those before it. Each is shaded by
    `base` (the light on the mass of fur, per pixel), across like a lock and
    a little lighter toward its tip; its edge on the side away from the key
    light is a step or two darker, and it casts a short shadow past its tip
    onto the tufts under it: the layered look of long fur."""
    for (root, tip, r0, bend, fur, name, off) in tufts:
        m, lit, t = tuft_mask(X, Y, root, tip, r0, bend)
        if not m.any():
            continue
        if shadow:
            dx, dy = tip[0] - root[0], tip[1] - root[1]
            L = math.hypot(dx, dy)
            sx, sy = int(round(dx / L)), int(round(dy / L))
            sh = shifted(m & (t > 0.5), sx, sy) & ~m & cv.on
            darken(cv, sh, shadow)
        v = base + 0.30 * (lit - 0.5) + 0.06 * np.sin(math.pi * t) + 0.05 * t + off
        cv.fill(m, fur, v, name, strands(math.atan2(tip[1] - root[1], tip[0] - root[0]), 3, 23) * 0.03)
        if edge:
            e, ox, oy = pk.outward(m)
            away = e & (ox * pk.KEY[0] + oy * pk.KEY[1] < -0.25) & (t > 0.08)
            darken(cv, away, edge)


RUFF_C = (-1.2, 14.6)  # the ruff's centre, under the chin
RUFF_R = (24.5, 20.5)
# the ruff's layers, innermost first: each a share of the ruff's ellipse,
# the width of its clumps and how far their points hang below it (model units)
LAYERS = ((0.50, 5.2, 3.0), (0.68, 5.8, 3.6), (0.85, 6.4, 4.0), (1.0, 7.0, 4.6))


def _layer_edge(X, Y, l):
    """Layer l's lower edge at each column, hanging in points, and which
    clump (index, across 0..1) the column is in."""
    cx, cy = RUFF_C
    k, w, d = LAYERS[l]
    rx, ry = RUFF_R[0] * k, RUFF_R[1] * k
    u = (X - cx) / w + 0.5 * l + 0.5
    i = np.floor(u)
    f = u - i
    tooth = (1 - np.abs(2 * f - 1)) ** 1.3
    # the points hang down; up the sides, beside the cheeks, they shorten
    sidew = np.clip((np.abs(X - cx) / rx - 0.62) / 0.3, 0, 1)
    reach = np.clip((Y - cy + 12) / 10, 0, 1) * (1 - 0.8 * sidew)
    edge = cy + ry * np.sqrt(np.clip(1 - ((X - cx) / rx) ** 2, 0, 1)) + d * tooth * reach - d * 0.35
    # up the sides the clumps hang outward and down instead: points across
    v = (Y - cy) / (w * 0.8) + 0.5 * l + 0.25 + 0.15 * np.abs(X - cx) / w
    g = v - np.floor(v)
    sw = np.maximum(1 - reach, sidew)
    side_tooth = (1 - np.abs(2 * g - 1)) ** 1.3 * sw
    dx = np.sign(X - cx) * np.maximum(np.abs(X - cx) - d * side_tooth + d * 0.4 * sw, 0)
    inside = (dx / rx) ** 2 + ((Y - cy - d * tooth * reach + d * 0.35) / ry) ** 2 < 1
    return inside, edge, i.astype(int), f


def ruff_field(X, Y):
    """The lion's ruff as layers of long clumps of fur hanging from under
    the chin, each layer over the next one out, their points down. Per
    pixel: the layer (-1 off the ruff), the clump's index and the position
    across it (0..1), and along it from the layer above to its own point
    (0..1)."""
    cx, cy = RUFF_C
    layer = np.full(X.shape, -1)
    idx = np.zeros(X.shape, int)
    across = np.zeros(X.shape)
    along = np.zeros(X.shape)
    prev = np.full(X.shape, cy - RUFF_R[1])
    top = Y > cy - 13 + 7 * ((X - cx) / RUFF_R[0]) ** 2
    for l in range(len(LAYERS)):
        inside, edge, i, f = _layer_edge(X, Y, l)
        hit = (layer < 0) & inside & top
        layer = np.where(hit, l, layer)
        idx = np.where(hit, i, idx)
        across = np.where(hit, f, across)
        span = np.maximum(edge - np.maximum(prev, cy - 4), 2.0)
        along = np.where(hit, np.clip((Y - np.maximum(prev, cy - 4)) / span, 0, 1), along)
        prev = np.where(inside, edge, prev)
    return layer, idx, across, along


def ruff_fur(l, xc):
    """Which coat a clump wears, by where its middle is across: cream down
    the front, buff round the sides, brown tabby at the outer edges."""
    off = abs(xc - RUFF_C[0]) / (RUFF_R[0] * LAYERS[l][0])
    if off < 0.42 + 0.06 * (len(LAYERS) - 1 - l):
        return CREAM, 'cream'
    if off > 0.80 and l >= 2:
        return TABBY, 'tabby'
    return BUFF, 'buff'


def paint_ruff(cv, X, Y, view, base, layers, only=None):
    """Paint the ruff's clumps in `layers` (and within `only`, a mask): each
    a smooth gradient from its root to a lighter point, a little rounded
    across; a few long hair lines down the front; and one dark line under
    each layer's points where they lie over the layer beyond."""
    layer, idx, across, along, = ruff_field(X, Y)
    for l in layers:
        k, w, d = LAYERS[l]
        for i in np.unique(idx[layer == l]):
            m = (layer == l) & (idx == i)
            if only is not None:
                m &= only
            if not m.any():
                continue
            xc = RUFF_C[0] + (i + 0.5 - 0.5 * l - 0.5) * w
            fur, name = ruff_fur(l, xc)
            f = across
            v = base - 0.10 + 0.24 * along + 0.06 * (1 - (2 * f - 1) ** 2)
            px_w = w * view.s
            if name == 'tabby':  # a dark streak down the middle of the side clumps
                v = v - np.where((np.abs(f - 0.5) * px_w < 0.6) & (along > 0.15) & (along < 0.85), 0.24, 0.0)
            elif view.art and pk.hash2(l, i, 23) < 0.45:  # a long hair line down the clump
                fl = 0.3 + 0.4 * pk.hash2(l, i, 19)
                v = v - np.where((np.abs(f - fl) * px_w < 0.5) & (along > 0.2) & (along < 0.8), 0.09, 0.0)
            cv.fill(m, fur, v, name)
    # the shadow line just under the points of the layer above
    above = np.full(X.shape, -9)
    above[1:] = np.where(layer[:-1] >= 0, layer[:-1], -9)[:]
    line = cv.on & (layer >= 1) & (above >= 0) & (above < layer)
    darken(cv, line, 2 if view.art else 1)
    return layer, along


def ruff_h(X, Y):
    return smax(dome(X, Y, RUFF_C[0], RUFF_C[1] + 3, 27, 22, 13), dome(X, Y, RUFF_C[0], 8, 21, 10, 9), 4)


def cheek_tufts():
    """Fluff at the lower edge of each cheek, over the head: tufts that
    sweep out and down from the jaw into the ruff."""
    out = []
    for side in (-1, 1):
        for i, (y, ln, ang) in enumerate(((3.6, 5.6, 0.35), (6.4, 6.0, 0.6), (9.0, 5.6, 0.85), (11.4, 5.0, 1.1))):
            xr = tx(side * (14.6 - 1.0 * i - 0.08 * y), depth(side * 12))
            root = (xr, y)
            tip = (xr + side * ln * math.cos(ang) - (0.6 if side < 0 else 0), y + ln * math.sin(ang))
            fur, name = (BUFF, 'buff')
            out.append((root, tip, 1.5, side * 0.4, fur, name, 0.04 * (i % 2), 9))
    # the chin's beard, short cream tufts falling into the ruff
    for i, dx in enumerate((-2.6, 0.0, 2.6)):
        x = tx(dx, 9)
        out.append(((x, 13.8), (x + dx * 0.3, 18.2), 1.6, 0.3 * (i - 1), CREAM, 'cream', -0.04, 9))
    return out


# ---------------------------------------------------------------- ears

EAR_Z = {-1: -4.5, 1: -1.0}


def ear_pts(side):
    """An ear's three corners (outer base, apex, inner base) and its inner
    ear's, turned; the far ear foreshortened."""
    k = 0.86 if side < 0 else 1.0
    z = EAR_Z[side]

    def p(x, y):
        return (tx(side * (10.5 + (x - 10.5) * k), z), y)
    outer = (p(18.6, -6.0), p(17.0, -26.5), p(4.2, -15.0))
    inner = (p(15.8, -9.6), p(16.0, -23.3), p(7.6, -14.6))
    return outer, inner, p


def draw_ear(cv, X, Y, side, view):
    """One ear: the tabby back of it, the shadowed skin inside, cream
    furnishings spilling out over its inner edge."""
    outer, inner, p = ear_pts(side)
    om = tri_sdf(X, Y, *outer) - 1.1 < 0
    im = tri_sdf(X, Y, *inner) - 0.2 < 0
    ev = 0.66 - 0.010 * (Y + 14) - (0.10 if side < 0 else 0.0)
    ev = ev - 0.08 * np.clip((X - outer[0][0]) * side + 1, 0, 2) / 2
    cv.fill(om & ~im, TABBY, ev, 'tabby', strands(-math.pi / 2, 2, 7 + side) * 0.10)
    iv = 0.55 - (0.18 if side < 0 else 0.0) + 0.012 * (Y + 22)
    cv.fill(im, SKIN, iv, 'skin', strands(-math.pi / 2, 2, 9) * 0.2)
    # furnishings: long cream hairs from deep in the ear, fanning up and
    # inward past its inner edge
    fan = ((15.2, -10.4, 9.0, -19.6), (14.4, -11.0, 10.6, -22.4), (15.6, -11.6, 13.4, -22.8),
           (13.6, -10.2, 7.0, -17.2), (16.4, -10.6, 16.6, -18.6))
    for i, (x0, y0, x1, y1) in enumerate(fan):
        if side < 0 and i >= 4:
            continue
        a, b = p(x0, y0), p(x1, y1)
        m, lit, t = tuft_mask(X, Y, a, b, 1.05 if view.art else 1.25, side * 0.5)
        v = 0.58 + 0.30 * t + 0.12 * (lit - 0.5) - (0.10 if side < 0 else 0.0)
        cv.fill(m & (om | (t > 0.55)), CREAM, v, 'cream')
    return om


def lynx_tuft(cv, X, Y, side, flick, view):
    """The lynx tuft at an ear's tip: a few long hairs, dark at their ends,
    rising from the apex and curving out; `flick` swings it outward."""
    _, _, p = ear_pts(side)
    ax, ay = p(17.0, -25.6)
    up = 5.2 if view.art else 5.0
    tip = (ax + side * (1.0 + 1.6 * flick), ay - up + 0.6 * flick)
    m, lit, t = tuft_mask(X, Y, (ax, ay + 1.0), tip, 1.25 if view.art else 1.2, side * 0.4)
    m &= ~cv.on | (t > 0.15)
    v = 0.50 - 0.40 * t + 0.10 * (lit - 0.5) - (0.06 if side < 0 else 0)
    cv.fill(m, TABBY, v, 'tufttip')


# ---------------------------------------------------------------- the face's markings

def markings(view):
    """The tabby's marks on the head, as masks in panel pixels: the M and
    the crown's stripes (darkest), the line from each eye's outer corner
    curling into a cheek swirl."""
    M = []
    # the M: two outer legs rising from over the inner corners of the eyes, a
    # V between them, and a short line down the middle of the brow
    M.append([hp(-6.6, -4.0), hp(-5.4, -8.8), hp(-2.8, -5.2), hp(-0.2, -7.6)])
    M.append([hp(-0.2, -7.6), hp(2.4, -5.2), hp(5.0, -8.8), hp(6.2, -4.0)])
    crown = [[hp(-5.4, -11.4), hp(-5.8, -14.5), hp(-6.6, -17.5)],
             [hp(-1.6, -10.4), hp(-1.7, -14.5), hp(-1.8, -18.0)],
             [hp(1.6, -10.4), hp(1.8, -14.5), hp(2.0, -18.0)],
             [hp(5.2, -11.4), hp(5.8, -14.5), hp(6.6, -17.5)]]
    if not view.art:  # at the face's size, the crown keeps three
        crown = crown[1:3] + [crown[0]]
    dark = np.zeros((N, N), bool)
    for pts in M:
        dark |= mark(view, pts, 1)
    for pts in crown:
        dark |= mark(view, pts, 1)
    cheek = np.zeros((N, N), bool)
    for side in (-1, 1):
        # from the outer corner of the eye back toward the ear, then down
        # and round under the cheekbone: a swirl
        mascara = [hp(side * 12.6, 0.4), hp(side * 14.2, 1.2), hp(side * 15.0, 2.4), hp(side * 15.0, 3.6)]
        swirl = [hp(side * 7.4, 4.6), hp(side * 10.6, 6.0), hp(side * 14.0, 6.0), hp(side * 15.4, 4.2),
                 hp(side * 14.2, 2.8)]
        cheek |= mark(view, mascara, 1)
        if view.art or side > 0:
            cheek |= mark(view, swirl, 1)
    return dark, cheek


def body_marks(X, Y):
    """Classic tabby on the shoulders: a bullseye swirl on each, its rings
    broken by the fur."""
    m = np.zeros(X.shape, bool)
    for cx, cy, r in ((19.5, 40.0, 5.2), (-20.5, 41.0, 4.6)):
        d = np.hypot(X - cx, (Y - cy) * 1.15) + strands(math.pi / 2, 3, 31) * 1.2
        ring = np.mod(d, r)
        m |= (ring < 1.5) & (d < 3.2 * r)
    return m


# ---------------------------------------------------------------- eyes

# big almonds slanting up to their outer corners, the near (right) eye
# full width, the far one a column narrower; green with a gold glow below
# the pupil, the catchlight at the pupil's upper left from the key.
EYE_ART = ["...rrrr.",
           ".rrttttr",
           "rtgpptmr",
           "rmmppmmr",
           "rmmpplmr",
           ".rllllr.",
           "..www..."]
EYE_ART_FAR = [".rrrr..",
               "rtttrr.",
               "rgpptmr",
               "rmppmmr",
               "rmpplmr",
               ".rlllr.",
               "...ww.."]
EYE_FACE = [".rrrr.",
            "rtgptr",
            "rmpplr",
            "rllllr",
            ".wwww."]
EYE_FACE_FAR = [".rrr.",
                "rgptr",
                "rpplr",
                "rlllr",
                ".www."]


def lid(x, y, fur):
    """An eyelid: the fur over the eye, a step lighter for its curve."""
    return None if fur is None else fur + (TABBY.ramp[6] - fur) * 0.30


# ---------------------------------------------------------------- the timeline

# 44 frames at 200 ms (8.8 s). The cat holds still most of the loop; each
# move is a held pose. The whiskers' outer halves lift a pixel at 6-9; the
# near ear's tuft flicks out at 18-19; the points of the ruff's outer layer
# swing a pixel at 24-29; one slow blink, the lids half down at 34, shut
# for 35-36 (0.4 s), half open at 37.
WHISK = {0: 0, 6: 1, 10: 0}
FLICK = {0: 0, 18: 1, 20: 0}
STIR = {0: 0, 24: 1, 30: 0}
BLINK = {0: 1.0, 34: 0.5, 35: 0.0, 37: 0.5, 38: 1.0}


# ---------------------------------------------------------------- drawing

_STATIC = {}


def static_layers(view):
    """The parts that never move, drawn once per view: the shoulders, the
    ruff (its outermost row on its own canvas so it can stir), the ears, the
    head and its markings, the cheek fluff, nose, mouth and muzzle spots."""
    key = view.art
    if key in _STATIC:
        return _STATIC[key]
    X, Y = view.model()

    # shoulders and chest, tabby with a swirl on each shoulder
    body = pk.Canvas()
    bh = body_h(X, Y)
    nx, ny, nz = normals(body_h, X, Y)
    v = 0.02 + 0.75 * shade(nx, ny, nz) - 0.006 * np.clip(Y - 30, 0, None)
    body.fill(bh > 0, TABBY, v, 'tabby', strands(math.pi / 2 + 0.3 * np.tanh(X / 10), 3, 5) * 0.14)
    darken(body, body_marks(X, Y) & (bh > 0), 3)

    # the ruff: rows of tufts on the mass of fur under the chin
    nx, ny, nz = normals(ruff_h, X, Y)
    base = 0.06 + 0.82 * shade(nx, ny, nz, kd=0.9, kf=0.2) - 0.008 * np.clip(Y - 22, 0, None)
    # the outer layer's points on their own canvas, so they alone can stir
    layer, along = ruff_field(X, Y)[0], ruff_field(X, Y)[3]
    tips = (layer == len(LAYERS) - 1) & (along > 0.72)
    outer_row = pk.Canvas()
    paint_ruff(outer_row, X, Y, view, base, [len(LAYERS) - 1], only=~tips)
    outer_tips = pk.Canvas()
    paint_ruff(outer_tips, X, Y, view, base, [len(LAYERS) - 1], only=tips)
    ruff = pk.Canvas()
    paint_ruff(ruff, X, Y, view, base, range(len(LAYERS) - 1))

    # ears, behind the head
    ears = pk.Canvas()
    draw_ear(ears, X, Y, -1, view)
    draw_ear(ears, X, Y, 1, view)

    # the head
    head = pk.Canvas()
    hh = head_h(X, Y)
    hm = hh > 0
    nx, ny, nz = normals(head_h, X, Y)
    v = 0.04 + 0.80 * shade(nx, ny, nz, kd=1.0, kf=0.34)
    v -= 0.10 * np.clip((-Y - 8) / 8, 0, 1)  # the crown a little deeper
    # a warm lighter blaze down the bridge of the nose and over the brows
    v += 0.10 * np.clip(1 - ellipse_r(X, Y, tx(0, 13), 1.5, 3.4, 5.5), 0, 1)
    jit = strands(np.arctan2(Y - NOSE_AT[1], X - NOSE_AT[0]), 2.5, 3) * 0.12
    muz = ((superdome(X, Y, MUZ[0], MUZ[1] + 0.6, 7.6, 4.6, 1) > 0) & (Y > NOSE_AT[1] + 1.0)) | (
        dome(X, Y, tx(0, 9), 14.2, 4.6, 2.8, 1) > 0) | ((Y > 11.0) & (np.abs(X - MUZ[0]) < 9.5))
    muz &= hm
    head.fill(hm & ~muz, TABBY, np.maximum(v, 0.34), 'tabby', jit)
    head.fill(muz, CREAM, np.clip(v + 0.22, 0.50, 0.95) - 0.12 * np.clip(Y - 13.0, 0, 2) / 2, 'cream', jit * 0.5)
    # spectacles: cream fur under each eye
    for side in (-1, 1):
        ex, ey = tx(side * 8, 8.5), 0.3
        ring = (ellipse_r(X, Y, ex, ey + 1.2, 4.9 if side > 0 else 4.2, 3.1) < 1) & (Y > ey + 0.8) & hm
        lighten(head, ring & (head.coat == 'tabby'), 2)
    dark, cheek = markings(view)
    darken(head, dark & hm & (head.coat == 'tabby'), 5 if view.art else 4)
    darken(head, cheek & hm & (head.coat == 'tabby'), 2)

    # the cheek fluff and the chin's beard, over the head
    nx, ny, nz = normals(ruff_h, X, Y)
    fl = shade(nx, ny, nz, kd=0.9, kf=0.2) + 0.02
    paint_tufts(head, X, Y, [t[:7] for t in cheek_tufts()], view, fl, shadow=0, edge=1)

    _STATIC[key] = (body, (outer_row, outer_tips), ruff, ears, head, hm)
    return _STATIC[key]


def features(cv, view, X, Y):
    """Nose, mouth and whisker spots: brick-red nose outlined dark, a light
    on its top, the mouth's line, three rows of dark spots on each pad."""
    nx_, ny_ = NOSE_AT
    nose = tri_sdf(X, Y, (nx_ - 2.4, ny_ - 1.2), (nx_ + 2.4, ny_ - 1.2), (nx_, ny_ + 1.8)) - 0.35 < 0
    cv.fill(nose, NOSE, np.clip(0.95 - (Y - ny_ + 1.4) * 0.30 - 0.05 * (X - nx_), 0, 1), 'nose')
    # the dark rim along its bottom edge
    below = nose & ~shifted(nose, 0, -1)
    for (y, x) in zip(*np.nonzero(below)):
        cv.put(x, y, NOSE.ramp[0], 'nose')
    # mouth: from under the nose, down a pixel, then out to each side
    x0, y0 = view.px(nx_, ny_ + 2.4)
    cv.put(x0, y0, MOUTH)
    if view.art:
        cv.put(x0, y0 + 1, MOUTH)
        for dx, dy in ((-1, 2), (-2, 2), (-3, 1), (1, 2), (2, 2), (3, 1)):
            cv.put(x0 + dx, y0 + dy, MOUTH)
    else:
        for dx, dy in ((-1, 1), (1, 1)):
            cv.put(x0 + dx, y0 + dy, MOUTH)
    if view.art:  # whisker spots
        for side in (-1, 1):
            for j, (dx, dy) in enumerate(((2.6, 8.6), (4.0, 9.0), (5.2, 9.6), (3.0, 10.4), (4.6, 10.8))):
                x, y = view.px(tx(side * dx, 13.5), dy + 0.4)
                c = cv.get(x, y)
                if c is not None:
                    cv.put(x, y, pk.mix(c, '#5A4432', 0.55))


def whiskers(cv, view, k):
    """Long white whiskers from each pad, sweeping out past the cheeks and
    the ruff and drooping a little; on a twitch the outer half of each lifts
    a pixel."""
    lift = keyed(k, WHISK)
    n = 3 if view.art else 2
    for side in (-1, 1):
        for i in range(n):
            root = (tx(side * 6.6, 11.5), 8.8 + i * 1.2)
            reach = (31.0 if side > 0 else 28.0) - 2.0 * i
            mid = (root[0] + side * reach * 0.5, root[1] - 0.8 + i * 1.0)
            end = (root[0] + side * reach, root[1] + 1.2 + i * 3.4)
            pts = pixel_path(view, [root, mid, end])[1:]
            L = len(pts)
            for j, (x, y) in enumerate(pts):
                t = j / max(1, L - 1)
                y2 = y - (1 if lift and t > 0.45 else 0)
                if not (0 <= x < N and 0 <= y2 < N):
                    continue
                if cv.on[y2, x] and cv.coat[y2, x] == 'cream' and t < 0.25:
                    continue
                a = (0.85 - 0.45 * t) * (0.75 if cv.on[y2, x] else 1.0)
                cv.blend(x, y2, WHISKER, a, 'whisker')


def draw(cv, view, k):
    X, Y = view.model()
    body, (outer_row, outer_tips), ruff, ears, head, hm = static_layers(view)
    cv.paste(body)
    cv.paste(outer_row)
    # the outer layer's points stir: they swing a pixel and back, rigidly
    stir = keyed(k, STIR)
    cv.paste(outer_tips, np.full(N, stir) if stir else None)
    cv.paste(ruff)
    cv.paste(ears)
    for side in (-1, 1):
        lynx_tuft(cv, X, Y, side, keyed(k, FLICK) if side > 0 else 0, view)
    # the head shades the ruff just under the jaw
    under = (shifted(hm, 1, 2) | dilate1(hm)) & ~hm & cv.on
    darken(cv, under & ((cv.coat == 'cream') | (cv.coat == 'buff') | (cv.coat == 'tabby')), 2)
    cv.paste(head)
    pk.fill_holes(cv, TABBY.ramp[2], 'tabby')
    rim_light(cv, dict(FURS, tufttip=TABBY), strength=0.55, reach=0.3)

    features(cv, view, X, Y)

    # eyes
    for side in (-1, 1):
        if view.art:
            pat = EYE_ART if side > 0 else EYE_ART_FAR
        else:
            pat = EYE_FACE if side > 0 else EYE_FACE_FAR
        w, h = len(pat[0]), len(pat)
        ex, ey = view.px(tx(side * 8, 8.5), 0.3)
        eye(cv, ex - w // 2, ey - h // 2, GREEN, pat, open_=keyed(k, BLINK), lid=lid)

    whiskers(cv, view, k)


# ---------------------------------------------------------------- backdrop

def backdrop(centre, top=None):
    """A soft dusk-blue studio backdrop, lit behind the cat's near shoulder."""
    return pk.studio('#151827', '#363F5E', '#6F7FA4', centre, 28, top=top)


BACK_FACE = backdrop((40, 46), top='#151827')
BACK_ART = backdrop((40, 28))


# ---------------------------------------------------------------- checks and zooms

def swings(series, delta):
    """How many times a looping series rises and falls by at least delta."""
    i0 = min(range(len(series)), key=lambda i: series[i])
    seq = series[i0:] + series[:i0] + [series[i0]]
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


def loop_checks(slug=SLUG, delta=12):
    """For the built face and art version: pixels changed at each step (the
    last is the seam), the biggest one-step change of the panel's mean
    brightness, the fastest pixel, and the colours. Returns the problems."""
    problems = []
    for name, path in (('face', os.path.join(pk.DESIGNS, slug, 'scene.json')),
                       ('art', os.path.join(pk.DESIGNS, slug, 'art', 'scene.json'))):
        with open(path) as f:
            sc = json.load(f)
        fr = pk.render_frames(dict(sc, device_text=[]))
        n = len(fr)
        diffs = [int(np.any(fr[(i + 1) % n] != fr[i], axis=2).sum()) for i in range(n)]
        print(f'{name} step diffs: ' + ' '.join(str(d) for d in diffs[:-1]) + f' | seam {diffs[-1]}')
        if diffs[-1] > max(diffs[:-1]):
            problems.append(f'{name}: the seam jumps ({diffs[-1]} pixels)')
        lum = [0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in fr]
        means = [float(lv.mean()) for lv in lum]
        jump = max(abs(means[(i + 1) % n] - means[i]) for i in range(n))
        share = max(diffs) / (N * N) * 100
        print(f'{name} biggest one-step change: mean brightness {jump:.2f} of 255, {share:.1f}% of the panel')
        secs = n * sc['speed_ms'] / 1000.0
        best, at = 0, None
        for y in range(N):
            for x in range(N):
                ser = [float(lv[y, x]) for lv in lum]
                if max(ser) - min(ser) < delta:
                    continue
                c = swings(ser, delta)
                if c > best:
                    best, at = c, (x, y)
        print(f'{name} fastest pixel: {best / secs:.2f} Hz at {at}')
        if best / secs > 2.0:
            problems.append(f'{name}: a pixel blinks at {best / secs:.2f} Hz')
        per_layer = [len(layer.get('legend', {})) for layer in sc['layers']]
        shown = len({tuple(c) for f in fr for c in f.reshape(-1, 3)})
        print(f'{name} colours: layers {per_layer}, on the panel {shown}')
    print('loop checks:', problems or 'clean')
    return problems


KEY = (0, 7, 18, 26, 35)
KEY_NAMES = ('rest', 'whiskers twitch', 'ear tuft flicks', 'ruff stirs', 'blink')


def zooms(slug=SLUG, scale=8):
    """The key moments of the built face and art version at `scale`, as
    `pixoo preview` renders them, and a 1x and 2x sheet."""
    from PIL import Image, ImageDraw
    outs = []
    os.makedirs(SCRATCH, exist_ok=True)
    for path, out in ((os.path.join(pk.DESIGNS, slug, 'scene.json'), os.path.join(SCRATCH, 'zoom.png')),
                      (os.path.join(pk.DESIGNS, slug, 'art', 'scene.json'), os.path.join(SCRATCH, 'zoom-art.png'))):
        with open(path) as f:
            fr = pk.render_frames(json.load(f))
        S, G, L = N * scale, 8, 16
        sheet = Image.new('RGB', (len(KEY) * (S + G) - G, S + L), (22, 22, 24))
        dr = ImageDraw.Draw(sheet)
        for i, (k, label) in enumerate(zip(KEY, KEY_NAMES)):
            x = i * (S + G)
            dr.text((x + 2, 2), f'frame {k}: {label}', fill=(220, 220, 220))
            sheet.paste(Image.fromarray(fr[k]).resize((S, S), Image.NEAREST), (x, L))
        sheet.save(out)
        outs.append(out)
    # 1x and 2x of frame 0, face and art
    small = Image.new('RGB', (64 + 8 + 64 + 16 + 128 + 8 + 128, 128), (22, 22, 24))
    ims = []
    for path in (os.path.join(pk.DESIGNS, slug, 'scene.json'), os.path.join(pk.DESIGNS, slug, 'art', 'scene.json')):
        with open(path) as f:
            ims.append(Image.fromarray(pk.render_frames(json.load(f))[0]))
    small.paste(ims[0], (0, 0))
    small.paste(ims[1], (72, 0))
    small.paste(ims[0].resize((128, 128), Image.NEAREST), (152, 0))
    small.paste(ims[1].resize((128, 128), Image.NEAREST), (288, 0))
    p = os.path.join(SCRATCH, 'small.png')
    small.save(p)
    outs.append(p)
    print('zooms:', *outs)
    return outs


def main():
    """With no argument, build the design, run the checks and write the key
    moments' zooms; `quick [frame...]` draws frames at 8x to the scratch
    folder without building."""
    what = sys.argv[1] if len(sys.argv) > 1 else 'build'
    os.makedirs(SCRATCH, exist_ok=True)
    if what == 'quick':
        frames = [int(a) for a in sys.argv[2:]] or list(KEY)
        for name, view, back in (('face', FACE, BACK_FACE), ('art', ART, BACK_ART)):
            print(pk.quick(draw, view, back, n=FRAMES, frames=frames, scale=8,
                           path=os.path.join(SCRATCH, f'quick-{name}.png')))
    elif what == 'build':
        pk.build(SLUG, draw, FACE, ART, BACK_FACE, BACK_ART, TEXT, META, frames=FRAMES, speed_ms=SPEED_MS,
                 background='#151827')
        loop_checks()
        zooms()
    else:
        sys.exit(f'usage: {os.path.basename(sys.argv[0])} [build | quick [frame...]]  (build is the default)')


if __name__ == '__main__':
    main()
