import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, smooth, cloud,  # noqa: E402
                             mix)

P = Pal()
b = CBuilder('scottish-highlands', P)

SKY = Sky([(0, '#1E2450'), (10, '#2C3264'), (19, '#4A4580'), (25, '#7A6294'), (30, '#C48CA0'), (35, '#EAB496')])
b.add(SKY.layer(P), 'bg', sky=True)

# A crescent moon and a few early stars, in the corners.
moon = Grid()
for y in range(2, 14):
    for x in range(0, 12):
        if math.hypot(x - 6, y - 7) <= 3.4 and math.hypot(x - 7.6, y - 5.9) > 2.9:
            moon.set(x, y, P('#F6EEDA'))
for (x, y, c) in [(2, 16, '#C8C8E8'), (10, 2, '#E8E4F4'), (56, 3, '#E8E4F4'), (61, 8, '#C8C8E8'), (58, 13, '#B8B8DC'),
                  (54, 9, '#D8D4EC'), (1, 3, '#B8B8DC')]:
    moon.set(x, y, P(c))
b.add(sprite(moon, P.legend), 'bg')

# Art version: more early stars, a thin streak of pink cloud, and a skein of geese with slow wing beats.
art_sky = Grid()
for (x, y, col) in [(18, 4, '#E8E4F4'), (27, 8, '#B8B8DC'), (35, 3, '#D8D4EC'), (44, 7, '#E8E4F4'), (49, 2, '#B8B8DC'),
                    (22, 12, '#B8B8DC'), (40, 13, '#C8C8E8')]:
    art_sky.set(x, y, P(col))
for (y, x0, x1, col) in [(21, 20, 36, '#B88AA8'), (22, 15, 30, '#A27AA0'), (20, 26, 33, '#C898B0')]:
    for x in range(x0, x1 + 1):
        if min(x - x0, x1 - x) >= 1 or (x + y) % 2 == 0:
            art_sky.set(x, y, P(col))
b.art(sprite(art_sky, P.legend), 'bg')


def geese(g, k, u):
    ink = P('#2A2240')
    for i, (x, y) in enumerate([(41, 15), (38, 17), (44, 17), (35, 19)]):
        up = ((k + i * 2) % 16) < 5
        if up:
            g.blit([ink + '.' + ink, '.' + ink + '.'], x - 1, y)
        else:
            g.blit(['.' + ink + '.', ink + '.' + ink], x - 1, y)


b.art(anim_sprite(frames_of(geese), P.legend), 'anim')

LOCH_END = 36        # the far end of the loch at the horizon

# Far hills at the head of the loch, in violet haze.
far = Grid()
for x in range(64):
    c = 33.0 - 2.6 * math.exp(-((x - 31) / 8) ** 2) - 0.8 * math.sin(x / 4 + 1)
    for y in range(int(round(c)), 48):
        far.set(x, y, P('#9A7AA6' if y - c < 1 else '#86689A'))
b.add(sprite(far, P.legend), 'bg')


def shore_l(y):
    t = y - LOCH_END
    return 17 - t * 0.85 + 1.8 * math.sin(t / 2.4) * min(1, t / 3)


def shore_r(y):
    t = y - LOCH_END
    return 45 + t * 0.75 - 1.6 * math.sin(t / 2.1 + 0.8) * min(1, t / 3)


# The loch mirrors the glowing sky, darkening toward the viewer.
loch = Grid()
for y in range(LOCH_END, 60):
    for x in range(64):
        if shore_l(y) <= x <= shore_r(y):
            mirror = 35 - (y - LOCH_END) * 0.9
            t = (y - LOCH_END) / 22
            col = mix(SKY.at(mirror), '#2A2A58', 0.15 + 0.55 * t)
            # the far hills mirrored under the far shore
            far_top = 33.0 - 2.6 * math.exp(-((x - 31) / 8) ** 2) - 0.8 * math.sin(x / 4 + 1)
            if y - LOCH_END < (LOCH_END - far_top) * 0.9:
                col = '#7A5E8E' if (y + x // 6) % 3 else '#8A6C9C'
            loch.set(x, y, P(col))
b.add(sprite(loch, P.legend), 'bg')

BRACKEN_PATCHES = [(5, 31, 5, 2.6), (14, 36, 4, 2.0), (4, 44, 4.5, 2.0), (57, 30, 4.5, 2.4), (49, 37, 4, 1.8),
                   (61, 42, 4, 2.2)]
HEATHER = ['#36264C', '#4A3262', '#604078', '#78508C', '#9468A0', '#B084B4']
BRACKEN = ['#4E3446', '#6A4448', '#84584E']


def spur(g, crest, side, shade0, valley_next):
    """One spur of a ben: rim-lit at its crest, darker toward the spur in front, bracken by the water."""
    for x in range(64):
        c = crest(x)
        if c is None:
            continue
        for y in range(int(round(c)), 64):
            if y >= LOCH_END and ((side < 0 and x >= shore_l(y)) or (side > 0 and x <= shore_r(y))):
                continue
            d = y - c
            v = shade0 + (1.6 if d < 1 else 0.8 if d < 2.5 else 0) - d * 0.07
            nxt = valley_next(x)
            if nxt is not None and nxt - y < 2.5:
                v -= 1.0
            v += 0.35 * (smooth(x * 1.7 + y * 0.6, 70, 3) - 0.5)
            col = HEATHER[max(0, min(len(HEATHER) - 1, int(round(v))))]
            for (bx, by, brx, bry) in BRACKEN_PATCHES:
                e = ((x - bx) / brx) ** 2 + ((y - by) / bry) ** 2
                if d > 1.5 and e + 0.6 * noise(x, y, 82) < 1.0:
                    col = BRACKEN[0] if v < 1.6 else BRACKEN[1] if v < 2.6 else BRACKEN[2]
                    if e > 0.55 and (x + y) % 2:
                        col = mix(col, HEATHER[max(0, min(5, int(round(v))))], 0.5)
            g.set(x, y, P(col))


def ridge_fn(points):
    """Piecewise-linear crest through (x, y) points, with a little roughness; None outside."""
    xs = [p[0] for p in points]

    def f(x):
        if x < min(xs) or x > max(xs):
            return None
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            lo, hi = min(x0, x1), max(x0, x1)
            if lo <= x <= hi:
                t = (x - x0) / (x1 - x0) if x1 != x0 else 0
                return y0 + (y1 - y0) * t + 0.6 * math.sin(x * 1.3) + 0.4 * math.sin(x * 2.9)
        return None
    return f


hills = Grid()
# left ben: a high summit in the corner, a spur falling to the head of the loch, a lower spur in front
L1 = ridge_fn([(-1, 17), (6, 19), (11, 24.5), (12, 27), (20, 31), (30, 37)])
L2 = ridge_fn([(-1, 33), (8, 35), (16, 40), (24, 46)])
L3 = ridge_fn([(-1, 46), (6, 47), (14, 52)])
R1 = ridge_fn([(64, 15), (58, 17), (53, 22.5), (52, 27), (44, 30), (33, 37)])
R2 = ridge_fn([(64, 31), (55, 34), (46, 40), (40, 44)])
for crest, nxt, sh in [(L1, L2, 2.6), (L2, L3, 2.2), (L3, None, 1.8)]:
    spur(hills, crest, -1, sh, (lambda n: (lambda x: n(x) if n else None))(nxt))
for crest, nxt, sh in [(R1, R2, 2.3), (R2, None, 1.9)]:
    spur(hills, crest, 1, sh, (lambda n: (lambda x: n(x) if n else None))(nxt))
b.add(sprite(hills, P.legend), 'bg')

# Dark reflections of the hills along each shore.
refl = Grid()
for y in range(LOCH_END, 60):
    for x in range(64):
        if loch.get(x, y) == '.':
            continue
        dl = x - shore_l(y)
        dr = shore_r(y) - x
        depth = y - LOCH_END
        if dl < 1.2 + depth * 0.15 or dr < 1.2 + depth * 0.15:
            refl.set(x, y, P('#3A2C58' if min(dl, dr) < 1.0 else '#46345F'))
b.add(sprite(refl, P.legend), 'bg')

# Wisps of low mist over the head of the loch and the feet of the hills.
mist = Grid()
for (y, x0, x1) in [(36, 14, 26), (37, 26, 44), (38, 8, 18), (39, 38, 52), (41, 18, 30), (43, 44, 54)]:
    for x in range(x0, x1 + 1):
        e = min(x - x0, x1 - x)
        if e >= 2 or (x + y) % 2 == 0:
            mist.set(x, y, P('#EAD6E4'))
b.add(dict(sprite(mist, P.legend), opacity=0.4), 'bg')


# The near bank: heather in soft clumps, a knoll on the right for the cow.
def knoll_top(x):
    return 58.0 - 8.0 * math.exp(-((x - 51) / 10) ** 2) + 0.4 * math.sin(x / 2.1)


knoll = Grid()
for x in range(64):
    c = knoll_top(x)
    for y in range(int(round(c)), 64):
        d = y - c
        v = smooth(x + (y // 2) * 3.3, 50, 2.5)
        col = '#3A2A4C' if v < 0.4 else '#4C3462' if v < 0.75 else '#5E4074'
        if d < 1:
            col = '#8E62A0'
        elif d < 2.5 and v > 0.5:
            col = '#76508A'
        if noise(x, y, 41) < 0.06 and d < 5:
            col = '#B07CB8'                                   # heather in flower
        knoll.set(x, y, P(col))
b.add(sprite(knoll, P.legend), 'bg')

# The highland cow, shaggy and ginger, on the knoll looking out over the loch.
COW = {
    'h': '#EFE2C6', 't': '#5E4C3E',                        # horns and their dark tips
    'F': '#F4AE66', 'o': '#D67838', 'O': '#B65E2A', 'd': '#8A4020', 'D': '#5E2812',
    'n': '#3A2420',
}
COW_ROWS = [
    "t.......t.........",
    "hh.....hh.........",
    ".hhhFFhhh.........",
    "...FFFFooooooooo..",
    "..FFFFoOOoOoOoooo.",
    "..dFFFooOoOoOoOooO",
    ".nnFooOoOoooOoOooO",
    ".nnoOOoOOOoOOOoOOd",
    "..oOOdOOdOOdOOdOdd",
    "..OddOdd.dddOddd..",
    "..dD..dD...dD..dD.",
    "..DD..DD...DD..DD.",
]
COW_X = 41


def cow_frames():
    base_y = int(math.ceil(knoll_top(50))) - len(COW_ROWS)
    frames = []
    for k in range(16):
        g = Grid()
        for ry, row in enumerate(COW_ROWS):
            for rx, ch in enumerate(row):
                if ch != '.':
                    g.set(COW_X + rx, base_y + ry, P(COW[ch]))
        # the tail: a pendulum from the rump, swishing gently, with a dark tuft
        ang = 0.5 * math.sin(2 * math.pi * k / 16) + 0.2
        rx0, ry0 = COW_X + 17.6, base_y + 5.2
        for i in range(1, 6):
            x = rx0 + math.sin(ang) * i * 0.8
            y = ry0 + math.cos(ang) * i
            g.set(int(round(x)), int(round(y)), P(COW['d'] if i < 4 else COW['D']))
        frames.append(g)
    return frames, base_y


frames, COW_TOP = cow_frames()
b.add(anim_sprite(frames, P.legend), 'anim')


# Slow ripples: long faint streaks of the glow drifting across the water.
def shimmer(g, k, u):
    for i, (x, y, ln) in enumerate([(24, 42, 6), (29, 45, 6), (14, 48, 7), (26, 51, 9), (10, 54, 6)]):
        dx = 1.3 * math.sin(2 * math.pi * (u + i * 0.27))
        for j in range(ln):
            xx = int(round(x + dx)) + j
            if shore_l(y) + 2 < xx < shore_r(y) - 2:
                g.set(xx, y, P('#B48AA8' if 0 < j < ln - 1 else '#8E6E9A'))


b.add(anim_sprite(frames_of(shimmer), P.legend), 'anim')

b.finish('#1E2450', ('#FFF6EC', '#F6D8E8'),
         {"title": "Scottish Highlands", "category": "nature",
          "description": "Mist settles on a long loch between purple heather hills as a shaggy highland cow swishes its tail at dusk. #scotland #highlands #pixelart"},
         speed_ms=180, sky=SKY)
