"""sunflowers: Sunflowers, the third picture of Artists II: Colour and Light.

After Vincent van Gogh, Sunflowers (1888), the version with a yellow ground, drawn by us from the
painting's composition: never copied, traced or sampled.

The picture. A crowd of sunflowers in a round-bellied earthenware vase. Some are in full bloom, a
ring of pointed petals round a brown heart; some have gone to seed, shaggy orange-brown balls of
dabs; and heads hang from bent stems at the sides. Fresh green stems, leaves and sepals hold
them apart. The vase is ochre above and pale yellow below, split by a thin line, and it stands on
an ochre table against a pale yellow wall, with a thin blue line where they meet.

Yellow on yellow. The wall is the palest and quietest thing there. Every petal darkens to an ochre
or orange tip, every flower throws a brown shade on what is behind it, and the hearts, the seed
heads and the greens carry the outline of the bunch.

Face and art. The art version has the whole vase and bunch, as the painting does. On the face the
bunch fills the panel below row 26 with the vase cut by the bottom edge, and one tall flower
stands at the left edge beside the clock, on the same pale wall.

The loop, 48 frames at 200 ms: one petal falls. Warm light moves over the flowers from left to
right. As it reaches the hanging head at the right, the head nods by a pixel and a petal loosens,
turns as it falls and comes to rest on the table. It fades slowly while the light eases back, the
head lifts, and its petal has grown again.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import N, noise, mix, pt, near_calm  # noqa: E402

SLUG = 'sunflowers'
FRAMES, SPEED = 48, 200
META = {"title": "Sunflowers", "category": "creative",
        "description": "After Vincent van Gogh, Sunflowers (1888). Warm light moves over the bunch, a drooping head "
                       "nods, and one petal falls to the table. #vangogh #flowers #pixelart"}

pk.register_ramps({
    'pt_sunflower_petal': pk.make_ramp(['#5A2A10', '#A4560E', '#DC8A10', '#F8BC1C', '#FFE468']),
    'pt_sunflower_amber': pk.make_ramp(['#50200E', '#98440E', '#D06C12', '#F09C24', '#FFCC5C']),
    'pt_sunflower_seed': pk.make_ramp(['#2C120C', '#5C2810', '#984A14', '#CC7A20', '#ECB04C']),
    'pt_sunflower_leaf': pk.make_ramp(['#16281C', '#2A4C28', '#4E7C30', '#86A83C', '#C4D070']),
    'pt_sunflower_wall': pk.make_ramp(['#E6D286', '#F2E4A0', '#FAF0BC']),
    'pt_sunflower_table': pk.make_ramp(['#8C5418', '#B87820', '#D49A34', '#E8B854']),
})
PETAL, AMBER, SEED, LEAF = ('pt_sunflower_' + s for s in ('petal', 'amber', 'seed', 'leaf'))
WALL, TABLE = 'pt_sunflower_wall', 'pt_sunflower_table'
BLUE = '#5C86A8'
TAU = 2 * math.pi


# ---- a layer is {(x, y): (ramp, step)}; light adds to the step when the frame is painted

def over(below, *layers, shade=2.6):
    """Lay flowers and leaves over one another: each darkens the ring of pixels round it where
    that is another flower or a leaf, so that yellow stands off yellow."""
    for layer in layers:
        near = {(x + i, y + j) for x, y in layer for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))} - set(layer)
        for q in near & set(below):
            ramp, t = below[q]
            below[q] = (ramp, max(0.6, t - shade))
        below.update(layer)


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def petal_at(rho, theta, at, heart, length, wide, bend):
    """Where a point lies on one petal: (along, across) from 0 to 1 and -1 to 1, or None."""
    d = wrap(theta - at - bend * (rho - heart) / 10)
    u = (rho - heart + 1) / (length - heart + 1)
    if abs(d) > 1.3 or not 0 <= u <= 1:
        return None
    w = wide * min(1.0, 0.62 + 1.1 * u) * min(1.0, 1.9 * (1 - u) + 0.16)
    off = rho * math.sin(d)
    return (u, off / w) if abs(off) <= w else None


def bloom(cx, cy, r, heart, seed, count=10, squash=1.0, turn=0.0, look=(0, 0), ramp=PETAL, green=True):
    """A flower in full bloom. squash and turn: how far, and which way, it is turned from us; look:
    how far its heart sits off its middle."""
    out, box = {}, math.ceil(r * 1.2) + 1
    layers = []
    for layer, (reach, wide) in enumerate(((0.95, 1.3), (1.04, 1.2))):
        layers.append([((i + 0.5 * (1 - layer) + 0.5 * (noise(i, layer, seed) - 0.5)) * TAU / count + seed,
                        r * reach * (0.84 + 0.3 * noise(i, layer + 4, seed)), wide, 0.9 * (noise(i, 9, seed) - 0.4),
                        noise(i, layer + 7, seed)) for i in range(count)])
    ct, st = math.cos(turn), math.sin(turn)
    for y in range(math.floor(cy) - box, math.ceil(cy) + box + 1):
        for x in range(math.floor(cx) - box, math.ceil(cx) + box + 1):
            dx, dy = x - cx, y - cy
            hx, hy = dx - look[0], dy - look[1]
            a, b = hx * ct + hy * st, (-hx * st + hy * ct) / squash
            if math.hypot(a, b) <= heart:
                out[(x, y)] = heart_dab(x, y, math.hypot(a, b) / heart, math.atan2(b, a), seed, green)
                continue
            a, b = dx * ct + dy * st, (-dx * st + dy * ct) / squash
            rho, theta = math.hypot(a, b), math.atan2(b, a)
            for layer, petals in enumerate(layers):
                for at, length, wide, bend, tone in petals:
                    on = petal_at(rho, theta, at, heart, length, wide, bend)
                    if on:
                        u, side = on
                        t = (2.9 if layer == 0 else 7.5) + 1.7 * tone
                        t -= 2.6 * max(0.0, u - 0.6) / 0.4 + (1.3 if side > 0.5 else 0)
                        t -= 1.6 if u < 0.22 else 0
                        out[(x, y)] = (AMBER if layer == 0 else ramp, max(2.6, t))
    return tidy(out)


def heart_dab(x, y, u, theta, seed, green):
    """A heart: brown, with ochre dabs on its lit side, and a few green ones in a young flower."""
    grain = noise(x, y, seed + 20)
    lit_side = -math.cos(theta - math.pi / 4) * u
    if green and u < 0.9 and noise(x, y, seed + 31) > 0.6:
        return (LEAF, 5.0 + 1.4 * grain)
    if grain > 0.72 - 0.25 * lit_side and u < 0.95:
        return (SEED, 6.0)
    return (SEED, 2.2 + 1.2 * lit_side + 0.8 * grain)


def seedhead(cx, cy, r, seed, look=(0, 0)):
    """A flower gone to seed: a shaggy ball, three rings of short thick dabs that stand out from a
    small heart, each ring lying over the one outside it."""
    out, box = {}, math.ceil(r) + 3
    for y in range(cy - box, cy + box + 1):
        for x in range(cx - box, cx + box + 1):
            dx, dy = x - cx, y - cy
            sun = -0.15 * (dx + dy)      # lit from the upper left, as a ball is
            for ring, (reach, inner, count) in enumerate(((1.0, 0.55, 14), (0.72, 0.22, 9), (0.36, 0.0, 4))):
                ox, oy = look[0] * ring / 2, look[1] * ring / 2
                rho, theta = math.hypot(dx - ox, dy - oy), math.atan2(dy - oy, dx - ox)
                place = (theta / TAU + 0.5) * count + seed * 0.37 + 0.5 * ring
                cell, side = math.floor(place) % count, place % 1.0
                grain = noise(cell, ring, seed)
                tip = r * reach * (0.88 + 0.28 * grain) - (3.4 if ring == 0 else 2.2) * abs(side - 0.5)
                if r * inner * 0.7 <= rho <= tip:
                    t = (6.2, 6.6, 4.4)[ring] + 2.8 * (grain - 0.5) + sun
                    t -= 2.2 if ring < 2 and rho > tip - 1.0 else 0      # where a dab ends, the next ring begins
                    out[(x, y)] = (AMBER if ring < 2 else SEED, max(2.4, min(8.6, t)))
    return tidy(out)


def tidy(px):
    """Drop the crumbs: pixels that touch no other of their layer along a side."""
    return {(x, y): v for (x, y), v in px.items() if any((x + i, y + j) in px for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)))}


def stem(points, t=5.0, wide=2):
    """A stem along a curve, lit on its left."""
    out = {}
    for x, y in pk.curve(points, 24):
        for i in range(wide):
            out[(math.floor(x + 0.5) + i, math.floor(y + 0.5))] = (LEAF, t + 1.6 - 2.4 * i)
    return out


def leaf(x0, y0, x1, y1, wide=2.2, bend=0.0, t=4.6):
    """A pointed leaf from its stalk to its tip, a light half and a dark one along its rib."""
    out, length = {}, math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    for y in range(N + 8):
        for x in range(-4, N + 4):
            s = ((x - x0) * ux + (y - y0) * uy) / length
            if 0 <= s <= 1:
                off = -(x - x0) * uy + (y - y0) * ux - bend * math.sin(math.pi * s)
                w = wide * math.sin(math.pi * min(1.0, s * 0.82 + 0.18)) + 0.35
                if abs(off) <= w:
                    out[(x, y)] = (LEAF, t + (1.5 if off * (1 if ux >= 0 else -1) < -0.3 else -1.2))
    return out


def hanging(cx, cy, way, seed, r=9.0, lost=None):
    """A head that hangs from a bent stem, seen from the side: green sepals over a skirt of petals.
    way: 1 hangs to the right, -1 to the left. lost: a petal it has dropped."""
    out, down = {}, math.pi / 2 - 0.22 * way
    for layer in (0, 1):
        count = 6 - layer
        for i in range(count):
            at = down + (i - (count - 1) / 2) * 0.42
            if layer and i == lost:
                continue
            length = r * (0.80 + 0.12 * layer + 0.2 * noise(i, layer, seed))
            for y in range(cy - 2, cy + 13):
                for x in range(cx - 11, cx + 12):
                    rho, theta = math.hypot(x - cx, y - cy), math.atan2(y - cy, x - cx)
                    on = petal_at(rho, theta, at, 1.5, length, 1.35 if layer else 1.3, 0.0)
                    if on:
                        u, side = on
                        t = (3.2 if layer == 0 else 7.6) + 1.4 * noise(i, layer + 5, seed)
                        t -= 2.6 * max(0.0, u - 0.6) / 0.4 + (1.3 if side < -0.5 else 0)
                        out[(x, y)] = (PETAL if layer else AMBER, max(2.6, t))
    for y in range(cy - 5, cy + 6):
        for x in range(cx - 7, cx + 8):
            # the sepals' cup, flat across the stem, with points that run down between the petals
            a = (x - cx) * math.cos(down) + (y - cy) * math.sin(down)
            b = -(x - cx) * math.sin(down) + (y - cy) * math.cos(down)
            low = 1.3 + 1.5 * abs(math.cos(0.95 * b))
            if abs(b) <= 4.3 and -2.6 + 0.16 * b * b <= a <= low:
                out[(x, y)] = (LEAF, 5.4 + 0.45 * b + (1.0 if a < -1 else -0.8 if a > low - 1 else 0))
    return tidy(out)


# ---- the two arrangements

class Place:
    def __init__(self, art):
        self.art = art
        if art:
            self.table, self.vase = 52, (32, 41, 62, 12.2)
            self.droop, self.lost = (54, 29, 1, 5), 3
            self.fall = [(58, 38), (59, 41), (58, 44), (59, 46), (58, 49), (59, 53), (56, 57)]
        else:
            self.table, self.vase = 56, (32, 49, 69, 14.2)
            self.droop, self.lost = (54, 35, 1, 5), 3
            self.fall = [(58, 43), (59, 46), (58, 48), (59, 51), (58, 53), (59, 57), (57, 60)]


PLACES = {art: Place(art) for art in (False, True)}


def vase(pl):
    """The vase: ochre above and pale yellow below, with a thin line between."""
    cx, top, foot, half = pl.vase
    out, split = {}, pl.table + 2
    for y in range(top, min(N, foot + 1)):
        u = (y - top) / (foot - top)
        w = half * (0.62 + 0.38 * math.sin(math.pi * u ** 0.9) ** 0.8)
        if y < top + 2:
            w = half * 0.74
        a, b = math.ceil(cx - w), math.floor(cx + w)
        for x in range(a, b + 1):
            s = (x - cx) / w
            if x in (a, b) or y == foot:
                c = '#8A5A1C' if y < split else '#A87C34'
            elif y == split:
                c = '#6C7C84'
            elif y < split:
                c = pt(TABLE, round(2 * (6.4 - 3.4 * max(0, s) ** 1.5 + (2.2 if -0.62 < s < -0.34 else 0) + 0.8 * (noise((x + y) // 3, y, 3) - 0.5))) / 2)
            else:
                c = mix('#FBEB9C', '#D8B450', round(8 * max(0.0, s * 0.9 + 0.05 + 0.25 * (noise((x + y) // 3, y, 4) - 0.5))) / 8)
                if -0.62 < s < -0.38:
                    c = '#FFFAD0'
            out[(x, y)] = c
    return out


def room(pl):
    """The wall and the table, in quiet strokes."""
    f = {}
    for y in range(N):
        for x in range(N):
            if y < pl.table:
                weave = noise((x + 2 * (y // 3)) // 4, y // 2, 2) if (x // 6 + y // 6) % 2 else noise(x // 2, (y + x // 6) // 4, 3)
                f[(x, y)] = pt(WALL, round(5.6 + 1.5 * (weave - 0.5), 0))
            elif y == pl.table:
                f[(x, y)] = BLUE
            else:
                g = noise((x + 3 * y) // 5, y, 6)
                f[(x, y)] = pt(TABLE, round(2 * (6.6 + 1.8 * (g - 0.5) - 0.08 * (y - pl.table))) / 2)
    cx, _, foot, half = pl.vase
    for y in range(pl.table + 1, N):      # the vase's shade on the table
        for x in range(cx, N):
            reach = half + 7 - abs(y - foot + 1) * 1.2 if pl.art else half + 1 + 0.9 * (y - pl.table)
            if x - cx < reach and (not pl.art or y > foot - 4):
                f[(x, y)] = mix(f[(x, y)], '#7C4C20', 0.4)
    return f


@functools.lru_cache(None)
def bunch(art, nod, lost):
    """Every stem, leaf and flower of a version as one layer."""
    px = {}
    dx, dy, way, seed = PLACES[art].droop
    dy += nod
    lost = PLACES[art].lost if lost else None
    if art:
        over(px, stem([(34, 42), (46, 36), (48, 26), (dx - 2, dy - 6), (dx, dy - 3)], 4.8),
             stem([(30, 42), (19, 38), (15, 31), (8, 31), (7, 35)], 4.8), stem([(32, 42), (32, 20)], 3.6))
        over(px, leaf(40, 41, 55, 46, 2.4, -1.5), leaf(26, 40, 11, 48, 2.6, 1.5), leaf(24, 13, 22, 4, 2.2), leaf(40, 13, 42, 4, 2.2),
             leaf(50, 17, 62, 20, 2.0, -1), leaf(12, 15, 1, 13, 2.0), leaf(34, 32, 35, 12, 4, t=3.0), leaf(19, 32, 18, 12, 4, t=3.0),
             leaf(46, 34, 48, 16, 4, t=3.0), leaf(32, 42, 33, 28, 5, t=2.8))
        over(px, hanging(dx, dy, way, seed, lost=lost), hanging(7, 37, -1, 11, 8.0))
        over(px, bloom(15, 9, 8.8, 3.1, 1, 10, 0.92, -0.5, (-0.5, 0)), bloom(48, 10, 8.8, 3.1, 5, 10, 0.92, 0.6, (0.6, 0), green=False),
             seedhead(32, 8, 7.6, 3, (1, -1)), seedhead(10, 23, 7.2, 4, (-1, 0)), seedhead(42, 24, 7.2, 6, (1, 0)),
             bloom(20, 36, 7.6, 2.7, 8, 9, 0.88, 0.5, (-0.6, 0.6), AMBER, green=False), seedhead(31, 38, 6.4, 10, (0, 1)),
             bloom(43, 37, 7.8, 2.8, 9, 9, 0.9, -0.3, (0.6, 0.5)),
             bloom(26, 23, 10.0, 3.8, 7, 11, 0.96, 0.2, (0, 0), green=False))
    else:
        over(px, stem([(34, 52), (46, 44), (48, 32), (dx - 2, dy - 6), (dx, dy - 3)], 4.8), stem([(22, 54), (9, 46), (4, 34), (3, 18)], 4.8))
        over(px, leaf(4, 34, 9, 23, 2.0), leaf(40, 51, 52, 55, 2.2, -1.5), leaf(24, 50, 5, 55, 2.6, 1.5), leaf(35, 46, 36, 28, 4, t=3.0),
             leaf(21, 46, 21, 28, 3.6, t=3.0), leaf(30, 52, 31, 40, 6, t=2.8))
        over(px, hanging(dx, dy, way, seed, lost=lost))
        over(px, bloom(3, 12, 7.2, 2.6, 1, 9, 1.0, -0.5, (-0.3, 0), green=False),
             seedhead(43, 35, 7.0, 6, (1, 0)), bloom(13, 38, 8.2, 2.9, 8, 9, 0.92, 0.5, (-0.6, 0)), seedhead(22, 49, 6.2, 10, (0, 1)),
             bloom(39, 48, 7.4, 2.7, 9, 9, 0.9, -0.3, (0.5, 0.5), AMBER, green=False),
             bloom(28, 37, 9.4, 3.6, 7, 11, 0.96, 0.2, (0, 0), green=False))
    return px


# ---- the loop

def warm(x, k):
    """The warm light on column x: it comes over from the left, stays, and eases back everywhere."""
    front = -10 + (k - 4) * 84 / 22
    return pk.ease((front - x) / 18 + 0.5) * (1 - pk.ease((k - 34) / 12))


NOD, LET_GO, GROW = (15, 36), 18, (37, 46)

# A petal as it turns: edge on, flat, edge on the other way, and lying on the table.
POSES = [['..bc', '.bbc', 'abbc', 'abc.', '.a..'], ['.bbb..', 'abbbbc', '.cccc.'], ['ab..', 'abb.', '.bbc', '..bc', '...c'],
         ['..bbb.', 'abbbbc', '.cccc.'], ['.bc', 'abc', 'abc', 'bbc', '.c.'], ['.bbb..', 'abbbbc', '..ccc.'],
         ['..bbb.', 'abbbbc', '.dddd.']]


def petal(pl, k):
    """The falling petal in frame k: each pose is held for two frames."""
    i = (k - LET_GO) // 2
    if not 0 <= i or k >= GROW[1]:
        return {}
    i = min(i, len(POSES) - 1)
    x, y = pl.fall[i]
    return pk.sprite(POSES[i], {'a': '#DC8A10', 'b': '#FCC020', 'c': '#B0600E', 'd': '#8C5418'}, x - 2, y - 1)


ROOMS = {art: room(p) for art, p in PLACES.items()}
VASES = {art: vase(p) for art, p in PLACES.items()}


def lit(px, k):
    out = {}
    for (x, y), (ramp, t) in px.items():
        g = warm(x, k)
        gain = 1.6 if ramp != LEAF else 1.0
        out[(x, y)] = pt(ramp, round(4 * (t + gain * round(g * 8) / 8)) / 4)
    return out


def picture(k, art):
    pl = PLACES[art]
    f = dict(ROOMS[art])
    nod = NOD[0] <= k < NOD[1]
    back = pk.ease((k - GROW[0]) / (GROW[1] - GROW[0]))
    pk.lay(f, VASES[art])
    gone = k >= LET_GO
    whole = dict(f)
    pk.lay(whole, lit(bunch(art, nod, False), k))
    if gone:
        less = dict(f)
        pk.lay(less, lit(bunch(art, nod, True), k))
        share = round(back * 8) / 8
        f = {q: c if c == whole[q] else mix(c, whole[q], share) for q, c in less.items()}
    else:
        f = whole
    for q, c in petal(pl, k).items():
        f[q] = mix(c, f[q], round(back * 8) / 8)
    return f


STILL = picture(0, False)


def frame(k, art):
    """Frame k. On the face nothing near the clock changes."""
    f = picture(k, art)
    if not art:
        f.update({q: c for q, c in STILL.items() if near_calm(*q)})
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='light', n=FRAMES, speed_ms=SPEED)
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 14, 19, 23, 27, 33, 41, 46), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 23, 33))
    pk.finish(problems, code)
