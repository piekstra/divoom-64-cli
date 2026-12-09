import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, cloud)  # noqa: E402

P = Pal()
b = CBuilder('tuscan-hills', P)

SKY = Sky([(0, '#2C5F9F'), (12, '#3C73B2'), (22, '#5A8DC4'), (27, '#9AB6CE'), (31, '#E4D2A8'), (40, '#F2DBAE')])
b.add(SKY.layer(P), 'bg', sky=True)


# A cloud tucked behind the far hills, and one in the top-right corner; both billow and drift a little.
def far_cloud(g, k, u):
    w = 2 * math.pi * u
    cloud(g, P, SKY, [(19.8, 30, 4.2 + 0.3 * math.sin(w), 3), (25.3, 28.6, 3.6 + 0.3 * math.sin(w + 2), 3),
                      (29.4, 30.2, 3.2, 2.4), (16.8, 31, 2.4, 1.8)], dx=0.7 * math.sin(w),
          shades=('#FFF6E4', '#F1E4D0', '#D8CDC4'))


def corner_cloud(g, k, u):
    w = 2 * math.pi * u
    cloud(g, P, SKY, [(60, 11, 4.4 + 0.3 * math.sin(w + 1), 3.2), (65, 9.5, 4.6, 3.8),
                      (56.8, 13, 2.6, 1.7)], dx=0.8 * math.sin(w + 1.5),
          shades=('#FFFBF2', '#E6E7EC', '#BCC6D6'))


b.add(anim_sprite(frames_of(far_cloud), P.legend), 'anim')
b.add(anim_sprite(frames_of(corner_cloud), P.legend), 'anim')


# Art version: a soft cloud, a hot-air balloon bobbing over the valley, two distant birds.
def art_cloud(g, k, u):
    w = 2 * math.pi * u
    cloud(g, P, SKY, [(20, 12, 4.6, 2.6), (25.5, 10.6, 4.0 + 0.3 * math.sin(w), 3.0), (30.5, 12.4, 3.6, 2.0),
                      (16, 13.2, 2.6, 1.5)], dx=0.7 * math.sin(w + 0.8),
          shades=('#FFFBF2', '#E9E9EE', '#C3CCDA'))


BALLOON = ["..rrYrr..",
           ".rrRYYrr.",
           "rrRRYYYrr",
           "rRRRYYYrr",
           "rRRRYYYrr",
           ".rRRYYrr.",
           "..rRYrr..",
           "...rYr...",
           "...l.l...",
           "...bbb...",
           "...bbb..."]
BAL = {"r": "#A8402C", "R": "#D2603C", "Y": "#F0C25A", "l": "#6A4A34", "b": "#8A5A34"}


def balloon(g, k, u):
    dy = 0 if k < 8 else 1
    rows = BALLOON
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != '.':
                g.set(37 + rx, 7 + dy + ry, P(BAL[ch]))


def birds(g, k, u):
    for (x, y, ph) in [(25, 21, 0), (29, 19, 8)]:
        up = ((k + ph) % 16) < 4
        if up:
            g.blit([P('#3B4B66') + '.' + P('#3B4B66'), '.' + P('#3B4B66') + '.'], x - 1, y)
        else:
            g.blit(['.' + P('#3B4B66') + '.', P('#3B4B66') + '.' + P('#3B4B66')], x - 1, y)


b.art(anim_sprite(frames_of(art_cloud), P.legend), 'anim')
b.art(anim_sprite(frames_of(balloon), P.legend), 'anim')
b.art(anim_sprite(frames_of(birds), P.legend), 'anim')


def band(x, base, terms):
    return base - sum(a * math.sin(x / s + p) for a, s, p in terms)


# Far hills in blue haze, then olive hills with dots of distant cypress.
far = Grid()
for x in range(64):
    c = band(x, 31.6, [(1.6, 8.5, 0.4), (0.7, 3.9, 1.0)])
    for y in range(int(round(c)), 44):
        far.set(x, y, P('#A6B3C3' if y - c < 1.5 else '#95A4BA'))
OLIVE_T = [(1.8, 7.0, 2.2), (0.8, 3.1, 0.3)]
for x in range(64):
    c = band(x, 35.4, OLIVE_T)
    s = band(x + 1, 35.4, OLIVE_T) - c
    for y in range(int(round(c)), 44):
        col = '#B9B27A' if (y - c < 1.2 and s > -0.1) else '#A0A06A' if s > -0.25 else '#8A8E5E'
        far.set(x, y, P(col))
    if x in (3, 6, 10, 55, 58, 61):
        far.vline(x, int(round(c)) - 1, int(round(c)), P('#56653F'))
b.add(sprite(far, P.legend), 'bg')

# Rolling hills, back to front: each a smooth swell, lit from the right, darker in the valley
# where the next hill rises in front of it, with crop rows following its contour.
HOUSE_X0, HOUSE_X1, HOUSE_BASE = 35, 49, 38
GOLD = ['#F4D27E', '#E6B95E', '#D2A04C', '#B88640', '#986C34', '#7A5630']
SAGE = ['#D2CB82', '#B6B46A', '#9A9F58', '#7F894C', '#677440', '#525E36']
OCHRE = ['#F2C872', '#E2AF5A', '#CF9A4C', '#BA8644', '#A2723E', '#8A6038']


def bump(c, a, s, base):
    return lambda x: base - a * math.exp(-((x - c) / s) ** 2)


def c1(x):
    if HOUSE_X0 <= x <= HOUSE_X1:
        return HOUSE_BASE
    return bump(42, 7.4, 12, 44.6)(x)


HILLS = [  # crest, palette, stripe spacing
    (c1, GOLD, 2.0),
    (bump(12, 7, 13, 47), SAGE, 2.0),
    (bump(60, 26, 20, 71), OCHRE, 2.4),
    (bump(1, 14, 16, 60.5), GOLD, 3.0),
    (bump(46, 6, 13, 64.5), SAGE, 3.2),
]

# The white road: (x, y, hill index). It climbs over hill 3's crest, across hill 1 and up hill 0.
ROAD = [
    [(20.5, 64), (23, 61.5), (26.5, 59.2), (28.4, 58.2)],                              # on hill 3
    [(28.4, 58.0), (25.5, 55.5), (24.6, 52.6), (26.5, 49.6), (30.5, 47.0)],            # on hill 1
    [(30.4, 46.0), (34.2, 43.8), (35.0, 42.0), (38.4, 39.8), (41.5, 38.4)],            # on hill 0
]
ROAD_HILL = [3, 1, 0]


def seg_points(pts, step=0.12):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n + 1):
            t = i / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return out


land = Grid()
for i, (crest, pal, sp) in enumerate(HILLS):
    road_px = set()
    nxt = [h[0] for h in HILLS[i + 1:]]
    for x in range(64):
        c = crest(x)
        slope = crest(x + 1) - crest(x - 1)          # > 0 where the ground faces right, into the light
        front = min([f(x) for f in nxt] + [64])      # where the next hill hides this one
        for y in range(int(round(c)), 64):
            d = y - c
            v = 2.1 + 1.1 * max(-0.9, min(1.2, slope)) * math.exp(-d / 8)
            v += 1.0 if d < 0.9 else 0
            v -= max(0.0, 2.0 - (front - y)) * 0.55     # shade in the valley
            if int((d + 0.6 * math.sin(x / 6 + i)) / sp) % 2:
                v -= 0.55
            v += 0.25 * (noise(x, y, i) - 0.5)
            k = max(0, min(len(pal) - 1, int(round(len(pal) - 1.5 - v))))
            land.set(x, y, P(pal[k]))
    # the part of the road lying on this hill
    for seg, hi in zip(ROAD, ROAD_HILL):
        if hi != i:
            continue
        for (x, y) in seg_points(seg):
            w = 0.55 + max(0.0, (y - 38) / 26) * 2.0
            yi = int(round(y))
            for xx in range(int(math.floor(x - w)), int(math.ceil(x + w)) + 1):
                if abs(xx - x) <= w and yi >= crest(xx) - 0.5:
                    road_px.add((xx, yi))
                    land.set(xx, yi, P('#F6EBCF'))
    # a shaded verge along the road's lower edge
    for (x, y) in sorted(road_px):
        if (x, y + 1) not in road_px and land.get(x, y + 1) != '.' and y + 1 >= crest(x) and y < 63:
            land.set(x, y + 1, P('#B89260'))
b.add(sprite(land, P.legend), 'bg')

# Cypresses: tall dark flames, lit from the right.
CYP = ['#1C3222', '#2A482E', '#3C6236', '#588244']


def cypress(g, cx, base, h, w):
    """A cypress whose trunk foot stands on row `base`."""
    top = base - h
    for y in range(top, base):
        f = (base - y) / h                      # 0 at the foot, 1 at the tip
        hw = (w / 2) * min(1.0, (1 - f) ** 0.8 * 1.3) * min(1.0, 0.6 + f * 3)
        for x in range(int(math.floor(cx - hw)) - 1, int(math.ceil(cx + hw)) + 2):
            if abs(x - cx) <= hw + 0.25:
                rel = (x - cx) / max(hw, 0.6)
                v = rel + 0.4 * (noise(x, y, 3) - 0.5)
                col = CYP[0] if v < -0.45 else CYP[1] if v < 0.15 else CYP[2] if v < 0.65 else CYP[3]
                g.set(x, y, P(col))
    g.set(int(round(cx)), base, P('#4A3524'))


def ground_at(x):
    for y in range(26, 64):
        if land.get(x, y) != '.':
            return y
    return 63


trees = Grid()
# The pair on the left knoll, reaching up beside the clock.
cypress(trees, 3.5, ground_at(4) + 1, 28, 5.4)
cypress(trees, 9.2, ground_at(9) + 1, 21, 4.4)
# An avenue of cypress on the uphill side of the road to the house, and one at the lower bend.
for (cx, base, h, w) in [(31.0, 45, 7, 2.2), (34.4, 42, 6, 2.0), (37.6, 40, 5, 1.8),
                         (33.6, 57, 10, 3.0)]:
    cypress(trees, cx, base, h, w)
# Two beside the farmhouse.
for cx, h, w in [(51.2, 9, 2.8), (53.6, 7, 2.4)]:
    cypress(trees, cx, ground_at(int(round(cx))), h, w)
b.add(sprite(trees, P.legend), 'deco')

# The stone farmhouse with its terracotta roofs and a squat dovecote tower.
house = Grid()
STONE, STONE_SH, STONE_DK = '#EBD3A6', '#CDAE80', '#A88A62'
ROOF, ROOF_HI, ROOF_SH = '#C4643E', '#DC875C', '#93442C'
WIN = '#5A3A2E'
hb = HOUSE_BASE - 1
house.rect(36, hb - 4, 10, 5, P(STONE))
house.rect(36, hb - 4, 2, 5, P(STONE_SH))
house.hline(36, 45, hb, P(STONE_DK))
for x in range(35, 47):
    house.set(x, hb - 5, P(ROOF if x < 44 else ROOF_SH))
for x in range(36, 46):
    house.set(x, hb - 6, P(ROOF_HI if x > 38 else ROOF))
house.rect(41, hb - 9, 5, 4, P(STONE))
house.vline(41, hb - 9, hb - 6, P(STONE_SH))
house.hline(40, 46, hb - 10, P(ROOF_SH))
house.hline(41, 45, hb - 11, P(ROOF_HI))
house.set(43, hb - 8, P(WIN))
house.rect(46, hb - 2, 3, 3, P(STONE_SH))
house.hline(46, 49, hb - 3, P(ROOF))
for x in (37, 40, 43):
    house.set(x, hb - 3, P(WIN))
house.vline(44, hb - 2, hb - 1, P('#6E4530'))
house.set(38, hb - 1, P(STONE_DK))
b.add(sprite(house, P.legend), 'deco')

b.finish('#2C5F9F', ('#FFFAF0', '#FFEFD0'),
         {"title": "Tuscan Hills", "category": "nature",
          "description": "Golden Tuscan hills roll past rows of dark cypress to a stone farmhouse while a cloud drifts by. #tuscany #italy #pixelart"},
         speed_ms=180, sky=SKY)
