import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from countryside_kit import (CBuilder, Pal, Sky, Grid, sprite, anim_sprite, frames_of, noise, cloud, mix)  # noqa: E402

P = Pal()
b = CBuilder('english-countryside', P)

SKY = Sky([(0, '#2E68AC'), (12, '#3C7BBD'), (22, '#5A93CC'), (28, '#94BEDD'), (33, '#C4DCEA')])
b.add(SKY.layer(P), 'bg', sky=True)

# Still clouds: one in the top-left corner, one low over the far hills.
clouds = Grid()
cloud(clouds, P, SKY, [(3, 10, 4.6, 2.6), (7.4, 8.8, 3.3, 2.8), (-1.5, 11, 3, 2)], shades=('#FFFFFF', '#E8EEF4', '#C6D4E4'))
cloud(clouds, P, SKY, [(34, 29.5, 5, 2.4), (39, 28.6, 3.8, 2.4), (43.5, 30, 3.4, 1.8), (29.5, 30.6, 3, 1.4)],
      shades=('#FBFDFE', '#E6EEF5', '#C9D8E6'))
b.add(sprite(clouds, P.legend), 'bg')


# Art version: two soft clouds drifting a little, and a pair of distant birds with slow wing beats.
def art_clouds(g, k, u):
    w = 2 * math.pi * u
    cloud(g, P, SKY, [(22, 11, 4.8, 2.6), (27.5, 9.4, 4.2 + 0.3 * math.sin(w), 3.0), (32.5, 11.2, 3.6, 2.2),
                      (18, 12.2, 2.6, 1.5)], dx=0.7 * math.sin(w), shades=('#FFFFFF', '#E8EEF4', '#C6D4E4'))
    cloud(g, P, SKY, [(44, 19, 3.6, 1.8), (47.5, 18, 2.8, 2.0), (50.5, 19.4, 2.4, 1.3)], dx=0.6 * math.sin(w + 2),
          shades=('#FFFFFF', '#E8EEF4', '#C6D4E4'))


def art_birds(g, k, u):
    ink = P('#2C4466')
    for (x, y, ph) in [(41, 13, 0), (45, 11, 7)]:
        if ((k + ph) % 16) < 4:
            g.blit([ink + '.' + ink, '.' + ink + '.'], x - 1, y)
        else:
            g.blit(['.' + ink + '.', ink + '.' + ink], x - 1, y)


b.art(anim_sprite(frames_of(art_clouds), P.legend), 'anim')
b.art(anim_sprite(frames_of(art_birds), P.legend), 'anim')


def wave(x, base, terms):
    return base - sum(a * math.sin(x / s + p) for a, s, p in terms)


def c0(x):
    return wave(x, 31.4, [(1.4, 9, 1.0), (0.7, 4, 2.0)])


def c1(x):
    return wave(x, 36.2, [(2.0, 10, 1.0), (0.6, 4.3, 0.2)])


COTTAGE_X0, COTTAGE_X1, COTTAGE_BASE = 37, 56, 47


def c2(x):
    return wave(x, 44.0, [(2.4, 12, 3.4)])


def c3(x):
    c = 49.6 + 0.04 * (x - 20) + 0.8 * math.sin(x / 9)
    return c


FIELDS_FAR = ['#8BAA6E', '#97B474', '#80A26A', '#A8BC78', '#C9C474']
FIELDS_MID = ['#7EB24C', '#98C05A', '#6AA046', '#E6D054', '#8BB850', '#A9C764', '#C9B868']
FIELDS_NEAR = ['#78B04A', '#92C256', '#66A044', '#A4C660', '#86B84E']
HEDGE, HEDGE_HI = '#2E5A2C', '#46763A'

land = Grid()
hedge_px = set()


def front_of(*fs):
    return lambda x: min([f(x) for f in fs] + [64])


def patchwork(crest, front, bands, pal, seed, hedge=HEDGE):
    """Fields on one hill. bands: (d_top, d_bot, cross-hedge x positions, slant)."""
    for r, (d0, d1, xs, slant) in enumerate(bands):
        for x in range(64):
            c = crest(x)
            for y in range(int(math.ceil(c + d0 - 0.5)), int(math.ceil(c + d1 - 0.5))):
                if y >= front(x) or y < c - 0.5:
                    continue
                d = y - c
                idx = sum(1 for bx in xs if x > bx + slant * (d - d0))
                col = pal[(idx * 3 + r * 5 + seed) % len(pal)]
                if r == 0 and d < 1:
                    col = mix(col, '#FFF8D8', 0.22)       # sunlit crest
                elif d - d0 < 1 and r > 0:
                    col = mix(col, '#1E3A1E', 0.14)       # shadow just under the hedge
                land.set(x, y, P(col))
        if r > 0:      # the hedge along the top of this band
            for x in range(64):
                y = int(math.ceil(crest(x) + d0 - 0.5)) - 1
                if y < front(x) and y >= crest(x) - 0.5:
                    land.set(x, y, P(hedge))
                    hedge_px.add((x, y))
        for bx in xs:   # cross-hedges, leaning with perspective
            for y in range(0, 64):
                x = None
                d = y - crest(bx)
                if d0 <= d < d1:
                    x = int(round(bx + slant * (d - d0)))
                    if y < front(x) and y >= crest(x) - 0.5:
                        land.set(x, y, P(hedge))
                        hedge_px.add((x, y))


patchwork(c0, front_of(c1), [(0, 2.2, [9, 21, 33, 47, 58], 0.3), (2.2, 9, [4, 15, 28, 40, 52], 0.4)], FIELDS_FAR, 1,
          hedge='#4F7444')
patchwork(c1, front_of(c2), [(0, 3.0, [8, 22, 37, 51], 0.4), (3.0, 12, [3, 17, 33, 48, 60], 0.6)],
          FIELDS_MID, 2)
patchwork(c2, front_of(c3), [(0, 3.6, [13, 30], 0.8), (3.6, 14, [21], 1.0)], FIELDS_NEAR, 4)

# The sheep pasture in front: bright grass with darker tufts and a few daisies.
for x in range(64):
    for y in range(int(round(c3(x))), 64):
        v = noise(x, y, 9)
        col = '#7CB84C' if v < 0.7 else '#6CA844' if v < 0.92 else '#94C85A'
        if y - c3(x) < 1.2:
            col = '#5E9640'                                # the wall's shadow
        land.set(x, y, P(col))
for (x, y) in [(6, 60), (33, 62), (12, 57), (22, 62), (3, 55)]:
    land.set(x, y, P('#F4F1E4'))
b.add(sprite(land, P.legend), 'bg')

# Hedge tops: small bumps, and a few hedgerow trees.
hedges = Grid()
for (x, y) in sorted(hedge_px):
    if y > 33 and noise(x, y, 4) < 0.35 and land.get(x, y - 1) != P(HEDGE):
        hedges.set(x, y - 1, P(HEDGE_HI))
for (tx, ty, r) in [(21, 37.6, 1.5), (48, 37.0, 1.3), (27.5, 44.0, 2.1), (15, 42.6, 1.7)]:
    for yy in range(int(ty - r) - 1, int(ty + r) + 2):
        for xx in range(int(tx - r) - 1, int(tx + r) + 2):
            if (xx - tx) ** 2 + ((yy - ty) * 1.1) ** 2 <= r * r:
                lit = (xx - tx) - (yy - ty) * 0.6
                hedges.set(xx, yy, P('#5E8C3E' if lit > 0.6 else '#3E6E34' if lit > -0.6 else '#2D5A2C'))
    hedges.vline(int(round(tx)), int(round(ty + r)) + 1, int(round(ty + r)) + 1, P('#4A3A2A'))
b.add(sprite(hedges, P.legend), 'bg')


# Dry-stone walls: one along the top of the pasture, one running down toward the viewer.
def stone(g, x, y, row, k=5):
    v = noise(x // 2 + row, y, k)
    col = '#C6C1B4' if row == 0 and v > 0.4 else '#A29D90' if v > 0.35 else '#878276'
    if (x + row * 2) % 3 == 0:
        col = '#6E6A60'
    g.set(x, y, P(col))


wall = Grid()
for x in range(0, 37):
    y = int(round(c3(x)))
    stone(wall, x, y - 1, 0)
    stone(wall, x, y, 1)
for i, y in enumerate(range(int(round(c3(36))), 64)):
    t = (y - c3(36)) / (64 - c3(36))
    x = 36 + 13 * t ** 1.1
    w = 2 + int(t * 1.5)
    for j in range(w):
        stone(wall, int(round(x)) + j, y, 0 if j == 0 else 1, 6)
    stone(wall, int(round(x)) - 1, y, 0, 6)
b.add(sprite(wall, P.legend), 'deco')

# A cottage garden: clumps of flowers beyond the wall.
garden = Grid()
for (gx, gy, r, flower) in [(45, 55.5, 2.2, '#D86A86'), (51, 54, 2.0, '#9A6AC8'), (57, 55.5, 2.4, '#E8C850'),
                            (62, 54, 2.0, '#D86A86'), (49, 60, 2.6, '#E88A5A'), (56, 61, 2.6, '#9A6AC8'),
                            (62, 60, 2.2, '#F2EEE0')]:
    for y in range(int(gy - r) - 1, int(gy + r) + 2):
        for x in range(int(gx - r) - 1, int(gx + r) + 2):
            if ((x - gx) / r) ** 2 + ((y - gy) / (r * 0.85)) ** 2 <= 1:
                lit = (x - gx) * 0.3 - (y - gy)
                garden.set(x, y, P('#4E8A3A' if lit > 0.5 else '#3A7030'))
                if noise(x, y, 12) < 0.45 and y < gy + r * 0.5:
                    garden.set(x, y, P(flower))
b.add(sprite(garden, P.legend), 'deco')

# A big oak on the left, on the wall line, framing the picture.
oak = Grid()
OAK = ['#24461F', '#2F5A28', '#3F7234', '#568C40', '#76A64C']
for y in range(39, 50):
    w = 2 if y < 46 else 3
    for x in range(5 - (1 if y > 47 else 0), 5 + w):
        oak.set(x, y, P('#5A4430' if x < 6 else '#7A5E40'))
for (bx, by, bx1, by1) in [(5, 41, 2, 37), (6, 40, 9, 36)]:
    oak.line(bx, by, bx1, by1, P('#5A4430'))
blobs = [(1, 30, 5), (6, 26, 5), (3, 36, 4.5), (9.5, 31, 4.2), (11, 37, 3.4), (-2, 35, 4)]
cells = {}
for cx, cy, r in blobs:
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dd = math.hypot(x - cx, (y - cy) * 1.1)
            if dd <= r:
                lit = ((x - cx) * 0.6 - (y - cy) * 0.8) / r - dd / r * 0.2
                cells[(x, y)] = max(cells.get((x, y), -9), lit)
for (x, y), lit in cells.items():
    if x > 11 and y < 26:
        continue
    v = lit + 0.45 * (noise(x // 2, y // 2, 7) - 0.5)
    i = 0 if v < -0.55 else 1 if v < -0.15 else 2 if v < 0.2 else 3 if v < 0.5 else 4
    oak.set(x, y, P(OAK[i]))
b.add(sprite(oak, P.legend), 'deco')

# The thatched cottage.
cot = Grid()
WALL, WALL_SH, WALL_DK = '#EDE3CA', '#CFC2A2', '#A39678'
TH, TH_HI, TH_SH, TH_DK = '#C4A055', '#DEC076', '#9E7E40', '#77602F'
base = COTTAGE_BASE
x0, x1 = 38, 55
cot.rect(x0, base - 6, x1 - x0 + 1, 7, P(WALL))
cot.rect(x0, base - 6, 2, 7, P(WALL_SH))
cot.hline(x0, x1, base, P(WALL_DK))
# leaded windows (3 wide with a pale mullion) and a dark green door to the right
for wx in (41, 46, 52):
    cot.rect(wx, base - 4, 3, 2, P('#33404E'))
    cot.vline(wx + 1, base - 4, base - 3, P('#8C9AA6'))
cot.rect(49, base - 4, 2, 4, P('#2F5A3C'))
cot.set(50, base - 2, P('#D8B060'))
for (rx, ry) in [(48, base - 1), (48, base - 2), (51, base - 1), (51, base - 3)]:
    cot.set(rx, ry, P('#D86A86'))
# thatch: thick, rounded, overhanging the walls
roof_top = base - 14
cx = (x0 + x1) / 2
for y in range(roof_top, base - 5):
    t = (y - roof_top) / (base - 6 - roof_top)
    half = 5.0 + t * 6.2
    for x in range(int(math.floor(cx - half)), int(math.ceil(cx + half)) + 1):
        e = (x - (cx - half)) / (2 * half)
        col = TH_HI if (e > 0.5 and t < 0.7) else TH if e > 0.18 else TH_SH
        if y == base - 6:
            col = TH_DK if (x + y) % 2 else TH_SH
        elif noise(x, y, 8) < 0.12:
            col = TH_SH
        cot.set(x, y, P(col))
for x in range(int(cx - 4.5), int(cx + 5.5)):
    cot.set(x, roof_top, P(TH_DK if x % 2 else TH_SH))
# an eyebrow dormer
for (dx, dy) in [(42, base - 8), (43, base - 9), (44, base - 9), (45, base - 8)]:
    cot.set(dx, dy, P(TH_HI))
cot.rect(43, base - 8, 2, 1, P('#33404E'))
# chimney at the right gable, in the side band
for y in range(roof_top - 2, base - 8):
    cot.set(54, y, P('#8E5A44'))
    cot.set(55, y, P('#B07058'))
cot.hline(53, 56, roof_top - 3, P('#6A4436'))
b.add(sprite(cot, P.legend), 'deco')
CHIMNEY_TOP = roof_top - 3
CHIMNEY_X = 54.5


# Chimney smoke: a thin curling wisp that rises and fades, its bends climbing one wavelength a loop.
def smoke(g, k, u):
    for y in range(CHIMNEY_TOP - 14, CHIMNEY_TOP - 1):
        h_ = CHIMNEY_TOP - 1 - y                       # height above the chimney
        ph = y + k * 0.5                                # 8 rows of travel over the loop
        if int(ph) % 5 == 0 and h_ > 5:
            continue
        drift = 0.18 * h_                               # leaning gently with the breeze
        x = CHIMNEY_X + drift + (0.25 + h_ * 0.07) * 1.4 * math.sin(2 * math.pi * ph / 8)
        col = '#E4E8EE' if h_ < 4 else '#C9D4E2' if h_ < 8 else '#A9BCD4'
        g.set(int(round(x)), y, P(col))
        if h_ < 5:
            g.set(int(round(x)) + (1 if x - round(x) >= 0 else -1), y, P('#C9D4E2'))


b.add(anim_sprite(frames_of(smoke), P.legend), 'anim')

# Two sheep grazing, heads bobbing down to the grass and up again, half a loop apart.
WOOL = {'W': '#F4F1E6', 'w': '#DCD6C6', 's': '#B6AF9E', 'k': '#2A2422', 'e': '#5A4E48'}
SHEEP_UP = ["kk.......",
            "kkwWWWWW.",
            ".kwWWWWWW",
            "..wwwwwws",
            "..ssssss.",
            "..k.k.k.k"]
SHEEP_DOWN = [".........",
              "..WWWWWW.",
              ".wwWWWWWW",
              "kkwwwwwws",
              "kkssssss.",
              "k.k.k.k.k"]
SHEEP_CHEW = [".........",
              "..WWWWWW.",
              ".wwWWWWWW",
              "kkwwwwwws",
              "kkssssss.",
              "..k.k.k.k"]


def sheep_frames(x, y, phase, flip=False):
    def f(g, k, u):
        kk = (k + phase) % 16
        rows = SHEEP_UP if 10 <= kk < 14 else (SHEEP_CHEW if kk % 4 == 1 else SHEEP_DOWN)
        if flip:
            rows = [r[::-1] for r in rows]
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                if ch != '.':
                    g.set(x + rx, y + ry, P(WOOL[ch]))
    return frames_of(f)


b.add(anim_sprite(sheep_frames(11, 54, 0), P.legend), 'anim')
b.add(anim_sprite(sheep_frames(23, 57, 8, flip=True), P.legend), 'anim')

b.finish('#2E68AC', ('#FFFFFF', '#F2F7FF'),
         {"title": "English Countryside", "category": "nature",
          "description": "Sheep graze between dry-stone walls and hedgerows while smoke curls from a thatched cottage. #england #countryside #pixelart"},
         speed_ms=160, sky=SKY)
