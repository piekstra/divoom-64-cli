import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done, canopy)

SLUG = 'rainforest-waterfall'
TOP, BOT = '#2A5A50', '#A2D2BE'
BG = {"gradient": [TOP, BOT]}
LIP = 29          # top of the falls
POOL = 50         # pool surface
FX0, FX1 = 23, 32  # falls columns

b = Builder(SLUG)

# Misty jungle crowns far behind, two depths of rounded tree tops.
def crowns(rise):
    g = Grid()
    p = Palette()
    for depth, base, amp, k, col in [(0, 37 - rise, 5 + rise * 0.5, 3, '#88B8A4'), (1, 44, 4, 8, '#6A9E88')]:
        for x in range(64):
            bump = abs(math.sin((x + k * 3) / (2.6 + depth)))
            top = base - amp * (0.55 * smooth(x, k, 5.0) + 0.25 * smooth(x, k + 1, 2.3)) - 2.2 * bump
            if rise == 0 and 12 <= x <= 52:
                top = max(top, 27)
            t0 = int(round(top))
            for y in range(t0, POOL + 1):
                c = lerp(col, bg_at(TOP, BOT, y), 0.3 if depth == 0 else 0.12)
                if y <= t0 + 1 and bump > 0.55:
                    c = lerp(c, '#D0ECDC', 0.28)
                elif bump < 0.25 and y > t0 + 1:
                    c = lerp(c, '#3E7466', 0.25)
                g.set(x, y, p(c))
    return sprite(g, p.legend)


b.add(crowns(0), 'bg', only='face')
b.art(crowns(9), 'bg')

# The mossy cliff, the falls cutting through it.
ROCKC = ['#28322E', '#3E4A44', '#56625A', '#727E72', '#8E9A8C']
MOSS = ['#2A6230', '#438A3C', '#6CAE50', '#98D068']
cliff = Grid()
cp = Palette()


def lip(x):
    """Top edge of the cliff: shoulders either side of the notch the water pours through,
    the right shoulder falling away to the pool."""
    if FX0 <= x <= FX1:
        return LIP
    d = min(abs(x - FX0), abs(x - FX1))
    y = LIP - min(2, d // 2) + int(round(1.0 * math.sin(x / 2.2)))
    if x > FX1 + 4:
        y = max(y, int(round(LIP - 2 + (x - FX1 - 4) * 1.2)))
    return y


def cliff_left(y):
    return 0


def cliff_right(y):
    return 43 + 0.8 * math.sin(y / 2.4 + 1) + max(0, y - 30) * 0.55


for y in range(26, POOL + 1):
    for x in range(0, 64):
        if y < lip(x) or x > cliff_right(y) and y < lip(x) + 1 or x > 56:
            continue
        band = (y - LIP + int(round(4 * smooth(x, 13, 5.0) + 2 * smooth(x, 14, 2.2)))) % 6
        lit = 0.5 + 0.5 * math.cos(math.pi * (x - 11) / 34.0) * 0.4
        shade = 2.2 + (smooth(x * 1.3, 5, 2.5) - 0.5) * 1.6 - (0.9 if band == 5 else 0) + (0.6 if band == 0 else 0)
        if x < FX0:
            shade += 0.4 - (FX0 - x) * 0.03
        else:
            shade -= 0.5
        crack = abs(smooth(x, 19, 2.6) - 0.5) < 0.05 and noise(x, y // 4, 9) < 0.75 or noise(x, y // 4, 9) < 0.06
        i = max(0, min(4, int(round(shade)) - (1 if crack else 0)))
        c = ROCKC[i]
        if band == 0 and noise(x, y, 4) < 0.7:
            c = MOSS[1 if noise(x, y, 7) < 0.6 else 2]
        elif band == 1 and noise(x, y, 5) < 0.3:
            c = MOSS[0]
        if y <= lip(x) + 1 and not FX0 <= x <= FX1:
            c = MOSS[3] if y == lip(x) and noise(x, 0, 3) < 0.5 else MOSS[2]
        if x > FX1 + 4 and y <= lip(x) + 3:
            c = MOSS[2] if y == lip(x) else MOSS[1] if noise(x, y, 6) < 0.6 else MOSS[0]
        cliff.set(x, y, cp(c))
# ferns and tufts along the top of the cliff
for x in range(0, 40):
    if FX0 - 1 <= x <= FX1 + 1:
        continue
    h = int(noise(x, 1, 12) * 3)
    for y in range(lip(x) - h, lip(x)):
        if y >= 26:
            cliff.set(x, y, cp(MOSS[3] if y == lip(x) - h else MOSS[2]))
b.add(sprite(cliff, cp.legend), 'bg')


# The pool, dark green-teal, lighter where it catches the sky.
pool = Grid()
pp = Palette()
for y in range(POOL, 64):
    for x in range(64):
        depth = (y - POOL) / (64 - POOL)
        c = lerp('#2E8A84', '#185458', depth ** 0.8)
        if noise(x // 3, y, 15) > 0.86:
            c = lerp(c, '#5AB0A4', 0.5)
        pool.set(x, y, pp(c))
b.add(sprite(pool, pp.legend), 'bg')

# The falls: streaks pour down two pixels a frame, a full texture period per loop.
def falls(g, k, u):
    for y in range(LIP, POOL + 1):
        spread = max(0.0, (y - 40) / 10.0) * 1.6
        x0, x1 = int(round(FX0 - spread)), int(round(FX1 + spread))
        for x in range(x0, x1 + 1):
            edge = min(x - x0, x1 - x)
            ph1, ph2 = noise(x, 1, 21), noise(x, 2, 21)
            v = (y - 2 * k) / 16.0
            s_ = 0.6 * math.sin(2 * math.pi * (v + ph1)) + 0.4 * math.sin(2 * math.pi * (2 * v + ph2))
            lvl = 1.5 + s_ * 1.5 + (0.5 if edge >= 2 else -0.6 if edge == 0 else 0.0)
            c = 'abcd'[max(0, min(3, int(round(lvl))))]
            g.set(x, y, c)
    for x in range(FX0, FX1 + 1):
        g.set(x, LIP, 'c' if (x + k) % 4 else 'd')
    # foam at the foot: each speck brightens and dims on its own slow beat
    cx = (FX0 + FX1) / 2
    for x in range(FX0 - 5, FX1 + 6):
        for y in range(POOL - 2, POOL + 3):
            d = math.hypot((x - cx) / 9.0, (y - POOL) / 2.6)
            if d >= 1.0:
                continue
            w = 0.5 + 0.5 * math.sin(2 * math.pi * (u * 2 + noise(x, y, 17)))
            v = (1 - d) * 0.8 + w * 0.45
            if v > 0.42:
                g.set(x, y, 'f' if v > 0.75 else 'e')
    for i in range(2):
        r = ((u + i * 0.5) % 1.0)
        if r > 0.85:
            continue
        rx, ry = 11 + 9 * r, 2.6 + 2.2 * r
        for a in range(0, 360, 3):
            t = math.radians(a)
            x, y = cx + rx * math.cos(t), POOL + 2 + ry * math.sin(t)
            if y > POOL + 3 and (a // 3) % 6 != 5:
                g.set(x, y, 'e' if r < 0.45 else 'r')


b.add(anim_sprite(frames_of(falls), {'a': '#3E86A8', 'b': '#6AB4D0', 'c': '#A6DCEA', 'd': '#D8F2F6',
                                     'e': '#A8DEDA', 'f': '#E0F6F2', 'r': '#7CC2BA'}), 'anim')

# Spray hanging over the foot of the falls: two soft translucent veils.
for rx, ry, op in [(13, 5.0, 0.16), (9, 3.4, 0.22)]:
    veil = Grid()
    veil.ellipse((FX0 + FX1) / 2, POOL - 2, rx, ry, 'm', only=lambda x, y: y <= POOL + 1)
    lay = sprite(veil, {'m': '#E4F6F2'}, opacity=op)
    b.add(lay, 'light')

# Jungle trees at the edges: trunks with vines, leafy crowns in the top corners.
JUNGLE = {'t': '#3A2E22', 'T': '#5A4632', 'v': '#3E7A34', 'V': '#62A042',
          'k': '#163A1E', 'd': '#22562A', 'm': '#327434', 'o': '#4A9640', 'y': '#6EB84E', 'h': '#9AD468'}
trees = Grid()
for y in range(0, 52):
    trees.hline(0, 4 + (1 if y > 46 else 0), y, 't')
    trees.set(4, y, 'T')
    trees.hline(60, 63, y, 't')
    trees.set(60, y, 'T')
canopy(trees, [(3, 2, 6), (9, 4, 4), (1, 9, 4), (7, 10, 3)], light=(0.6, -0.8), chars='kdmoyh', k=2)
canopy(trees, [(60, 2, 6), (55, 5, 4), (62, 10, 4), (57, 11, 3)], light=(-0.6, -0.8), chars='kdmoyh', k=5)
for y in range(0, 26):
    for x in range(12, 53):
        trees.set(x, y, '.')
# hanging vines
for vx, length, ph in [(7, 22, 0.0), (10, 15, 1.0), (56, 19, 2.0)]:
    for y in range(8, 8 + length):
        x = vx + int(round(0.8 * math.sin(y / 4.0 + ph)))
        trees.set(x, y, 'v')
        if y % 3 == 0:
            trees.set(x + (1 if vx < 32 else -1), y, 'V')
b.add(sprite(trees, JUNGLE), 'deco')

# Art version: the canopy closes overhead, vines trailing down.
over = Grid()
canopy(over, [(15, -1, 4), (21, 1, 3), (28, -2, 4.5), (36, 0, 3.5), (43, -1, 4), (49, 1, 3)],
       light=(-0.2, -1.0), chars='kdmoyh', k=7)
for vx, y0, length, ph in [(19, 3, 12, 0.5), (31, 2, 9, 1.5), (45, 3, 14, 2.5)]:
    for y in range(y0, y0 + length):
        x = vx + int(round(0.7 * math.sin(y / 3.5 + ph)))
        over.set(x, y, 'v')
        if y % 3 == 1:
            over.set(x + 1, y, 'V')
b.art(sprite(over, JUNGLE), 'deco')

# The branch the toucan perches on, reaching in from the right trunk.
branch = Grid()
for x in range(47, 60):
    y = 38 + (1 if x > 55 else 0)
    branch.set(x, y, 'w')
    branch.set(x, y + 1, 'W' if x > 49 else '.')
branch.blit([".v.", "vVv"], 45, 37)
b.add(sprite(branch, {'w': '#7A5232', 'W': '#4E321E', 'v': '#3E7A34', 'V': '#62A042'}), 'bg')

# Big leaves in the foreground corners, sitting at the pool's edge.
LEAVES = {'k': '#123A1C', 'd': '#1E5A2A', 'm': '#2E7A36', 'l': '#4A9E44', 'h': '#7CC45A', 'n': '#A2DA78'}
fg = Grid()


def big_leaf(g, bx, by, ang, ln, wd, droop=0.1):
    a = math.radians(ang)
    ux, uy = math.cos(a), -math.sin(a)
    n = ln * 3
    for i in range(n + 1):
        s_ = i / 3
        f = s_ / ln
        half = wd * math.sin(math.pi * min(1.0, 0.12 + f * 0.95)) ** 0.7
        cx, cy = bx + ux * s_, by + uy * s_ + droop * s_ * s_ / ln
        j = -half
        while j <= half:
            x, y = cx - uy * j, cy + ux * j
            split = abs(j) > half * 0.45 and int(s_ + j * 0.6) % 4 == 0 and 0.25 < f < 0.85
            if not split:
                c = 'h' if j < -half * 0.5 else 'l' if j < 0 else 'm' if j < half * 0.6 else 'd'
                if abs(j) > half - 0.6:
                    c = 'd' if j > 0 else 'l'
                g.set(x, y, c)
            j += 0.5
    for i in range(n + 1):
        s_ = i / 3
        f = s_ / ln
        if f < 0.9:
            g.set(bx + ux * s_, by + uy * s_ + droop * s_ * s_ / ln, 'n')


big_leaf(fg, 0, 64, 62, 13, 4.5)
big_leaf(fg, 3, 64, 28, 12, 3.8, droop=0.2)
big_leaf(fg, 63, 64, 120, 12, 4.2)
big_leaf(fg, 61, 65, 160, 11, 3.6, droop=0.2)
b.add(sprite(fg, LEAVES), 'deco')

# Mossy boulders at the pool edge below the cliff.
rocks = Grid()
for x, y, rx, ry in [(15, 50.5, 3.2, 2.0), (41, 50.5, 3.6, 2.2), (46, 51.5, 2.4, 1.6)]:
    pts = Grid()
    pts.ellipse(x, y, rx, ry, 'g')
    for (px, py) in pts.lit():
        top = pts.get(px, py - 1) == '.'
        bottom = pts.get(px, py + 1) == '.'
        rocks.set(px, py, 'm' if top else 'k' if bottom else 'g')
b.add(sprite(rocks, {'g': '#56625A', 'k': '#2E3832', 'm': '#5A9A44'}), 'bg')

# The toucan turns its head from profile to look at us, and back.
TOUCAN = {'k': '#141418', 'K': '#30384A', 'y': '#F6D040', 'Y': '#D8A428', 'g': '#86D050', 'G': '#5AA83E',
          'o': '#F2902C', 'O': '#D8701E', 'r': '#D83A2C', 'e': '#0C0C0C', 'i': '#9AE07E', 'B': '#4A6ED0',
          'b': '#5C8CDA'}
BODY = [
    ".......yyyYkkkkK",
    "........YYkkkkkk",
    ".........rkkkkkK",
    "..........bkbkkk",
    ".............kk.",
    ".............kk.",
    ".............kk.",
]
HEADS = {
    'P': ["........kkkk....",
          ".ggggggGkikkk...",
          "gggooooOyekkkk..",
          ".rroooOyyykkkkK.",
          "..rr.Byyyyykkkk.",
          "......yyyyykkkkK"],
    'Q': ["........kkkk....",
          "......GgkikkK...",
          "....gggoyekkkk..",
          "....rooOyyykkkK.",
          ".....rrOyyyykkk.",
          "......Byyyyykkkk"],
    'F': ["........kkkk....",
          ".......ikkkik...",
          ".......ieggek...",
          "......kyoooykK..",
          "......yyrorykkk.",
          "......yyyryykkkk"],
}
TURN = 'PPPPPPPQFFFFQPPP'
TX, TY = 43, 28


def toucan(g, k, u):
    g.blit(HEADS[TURN[k]] + BODY, TX, TY)


b.add(anim_sprite(frames_of(toucan), TOUCAN), 'anim')

done(b, BG, ('#F4FFF8', '#CDF2DE'),
     {"title": "Rainforest Waterfall", "category": "nature",
      "description": "A waterfall pours over a mossy cliff into a jungle pool while a toucan looks on. "
                     "#rainforest #waterfall #pixelart"},
     speed_ms=150, zoom_frames=(0, 9))
