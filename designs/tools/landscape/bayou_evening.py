import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done)

SLUG = 'bayou-evening'
TOP, BOT = '#101828', '#6A5468'
BG = {"gradient": [TOP, BOT]}
HORIZON = 43
HERON_WL = 55

b = Builder(SLUG)

# Afterglow low over the far bank.
glow = Grid()
gp = Palette()
for y in range(26, HORIZON + 1):
    t = ((y - 26) / (HORIZON - 26)) ** 1.8
    for x in range(64):
        glow.set(x, y, gp(lerp(bg_at(TOP, BOT, y), '#C08A72', t * 0.6)))
b.add(sprite(glow, gp.legend), 'bg')

# Art version: the moon rising over the bayou, a soft halo around it.
MOON = (25, 16)
moon = Grid()
mp = Palette()
for y in range(4, 30):
    for x in range(12, 40):
        d = math.hypot(x - MOON[0], y - MOON[1])
        if d <= 4.6:
            c = '#F2E6C0' if d < 3.6 else '#D8CCA8'
            if (x - MOON[0]) + (y - MOON[1]) > 2.5 and d < 4.6:
                c = '#DCCFA6'
            moon.set(x, y, mp(c))
        elif d <= 9:
            moon.set(x, y, mp(lerp(bg_at(TOP, BOT, y), '#8A8098', 0.28 * (1 - (d - 4.6) / 4.4) ** 1.5)))
b.art(sprite(moon, mp.legend), 'bg')

# Far cypresses: layered flat crowns on tapering trunks, a few beards of moss, all in silhouette.
SIL = '#242638'
RIM = '#46425C'
far = Grid()
fp = Palette()
for cx, top, w, k in [(15, 32, 4, 1), (23, 30, 5.5, 2), (31, 35, 3, 3), (38, 29, 5, 4), (46, 33, 4, 5),
                      (51, 30, 3.5, 6)]:
    for y in range(top + 2, HORIZON + 1):
        f = (y - top) / (HORIZON - top)
        half = 0.5 + 1.2 * max(0.0, f - 0.7) / 0.3
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            far.set(x, y, fp(SIL))
    pads = [(cx, top + 1, w, 1.3), (cx - w * 0.45, top + 2.5, w * 0.6, 1.0), (cx + w * 0.5, top + 3, w * 0.55, 0.9)]
    for px, py, rx, ry in pads:
        for y in range(int(py - ry) - 1, int(py + ry) + 2):
            for x in range(int(px - rx) - 1, int(px + rx) + 2):
                if ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2 <= 1 and y >= 27:
                    edge = ((x - px) / rx) ** 2 + ((y - py - 1) / ry) ** 2 > 1
                    far.set(x, y, fp(RIM if edge and y <= py else SIL))
    for x in range(int(cx - w), int(cx + w) + 1):
        if noise(x, top, 3 + k) < 0.4 and abs(x - cx) > 0:
            ln = 1 + int(noise(x, top, 4 + k) * 3)
            for j in range(ln):
                far.set(x, top + 3 + j, fp(lerp(SIL, '#4A4A5E', 0.5)))
for x in range(64):
    h = int(round(1.5 + smooth(x, 9, 4.0) * 2))
    for y in range(HORIZON - h, HORIZON + 1):
        far.set(x, y, fp(SIL))
b.add(sprite(far, fp.legend), 'bg')

# Still dark water: the glow reflected near the bank, dark trunks reflected, a few glints.
water = Grid()
wp = Palette()
for y in range(HORIZON + 1, 64):
    d = (y - HORIZON) / (64 - HORIZON)
    for x in range(64):
        c = lerp('#6A5468', '#141A28', min(1.0, d * 1.6))
        if y < HORIZON + 4 and far.get(x, HORIZON - (y - HORIZON)) != '.':
            c = lerp(c, SIL, 0.7)
        water.set(x, y, wp(c))
for x, y, n in [(20, 46, 2), (30, 45, 3), (26, 49, 2), (47, 46, 2), (19, 53, 2), (29, 58, 2)]:
    for i in range(n):
        water.set(x + i, y, wp('#9C8AA6' if y < 50 else '#5E567A'))
b.add(sprite(water, wp.legend), 'bg')

# Art version: the moon's broken reflection on the still water.
mref = Grid()
for y in range(HORIZON + 2, 58):
    t = (y - HORIZON - 2) / 14.0
    keep = (y - HORIZON) % 2 == 0
    if noise(2, y, 33) < 0.22:
        keep = not keep
    if not keep or t > 0.4 and noise(3, y, 33) < t * 0.5:
        continue
    half = 0.8 + t * 1.6 + noise(0, y, 31) * 1.2
    off = (noise(1, y, 31) - 0.5) * 2.0
    for x in range(int(round(MOON[0] + off - half)), int(round(MOON[0] + off + half)) + 1):
        mref.set(x, y, 'm' if t < 0.3 else 'n' if t < 0.65 else 'o')
b.art(sprite(mref, {'m': '#C8BC9C', 'n': '#8E8494', 'o': '#5E5872'}), 'bg')

# The two great cypresses: buttressed bases in the water, crowns and Spanish moss in the corners.
CYP = {'t': '#2E2420', 'T': '#4A3A30', 'u': '#3A2E28', 'k': '#141C18', 'd': '#1E2C24', 'm': '#2C3E32',
       'l': '#3E5444', 's': '#66745F', 'S': '#8A9682', 'v': '#4A5648', 'h': '#A0AC98', 'r': '#1A1A24'}


def cypress(g, trunk_x, base_y, flare, side, crown):
    for y in range(0, base_y + 1):
        f = max(0.0, (y - (base_y - 12)) / 12.0) ** 2.2
        half = 2.0 + flare * f
        for x in range(int(round(trunk_x - half)), int(round(trunk_x + half)) + 1):
            lit = (x - trunk_x) * side < 0
            g.set(x, y, 'T' if lit and abs(x - trunk_x) > half - 1.2 else 'u' if noise(x, y // 3, 4) < 0.3 else 't')
    # reflection of the flared base in the water
    for y in range(base_y + 1, min(64, base_y + 7)):
        f = max(0.0, 1 - (y - base_y) / 7.0)
        half = 2.0 + flare * f
        for x in range(int(round(trunk_x - half)), int(round(trunk_x + half)) + 1):
            if (y + x) % 3:
                g.set(x, y, 'r')
    for (bx0, by0, bx1, by1) in crown:
        bough(g, bx0, by0, bx1, by1)


def bough(g, bx0, by0, bx1, by1):
    """A branch with flat foliage pads above and separate strands of Spanish moss below."""
    g.line(bx0, by0, bx1, by1, 't')
    n = abs(bx1 - bx0)
    for i in range(n + 1):
        x = bx0 + (bx1 - bx0) * i / n
        y = by0 + (by1 - by0) * i / n
        depth = 3 if 0.2 < i / max(1, n) < 0.85 else 2
        for dy in range(-depth, 0):
            if noise(x, y + dy, 6) < 0.9:
                c = 'l' if dy == -depth and noise(x, y, 7) < 0.5 else 'm' if dy < -1 else 'd'
                g.set(x, y + dy, c)
    for i in range(n + 1):
        x = int(round(bx0 + (bx1 - bx0) * i / n))
        y = int(round(by0 + (by1 - by0) * i / n))
        if i % 2 or noise(x, by0, 9) < 0.2:
            continue
        ln = 3 + int(noise(x, by0, 10) * 7)
        for j in range(1, ln + 1):
            xx = x + (1 if j > 4 and (x + by0) % 3 == 0 else 0)
            g.set(xx, y + j, 'S' if j <= 2 else 's' if j < ln - 1 else 'v')


trees = Grid()
cypress(trees, 4, 55, 7, -1, [(4, 4, 11, 2), (4, 10, 11, 9), (0, 6, 4, 5), (4, 16, 10, 16), (0, 13, 4, 12)])
cypress(trees, 59, 54, 6, 1, [(59, 3, 53, 1), (59, 9, 53, 8), (63, 5, 59, 4), (59, 15, 54, 15), (63, 12, 59, 12)])
for x in range(12, 53):
    for y in range(0, 26):
        trees.set(x, y, '.')
# cypress knees poking out of the water
for kx, ky, h in [(13, 57, 2), (16, 58, 3), (52, 60, 2)]:
    for i in range(h):
        trees.hline(kx - (1 if i == h - 1 else 0), kx + (1 if i == h - 1 else 0), ky - h + 1 + i, 't')
    trees.set(kx, ky - h + 1, 'T')
b.add(sprite(trees, CYP), 'deco')

# Lily pads resting on the dark water in front.
pads = Grid()
for px, py, w in [(22, 60, 3), (27, 62, 2.5), (31, 59, 2), (55, 62, 2.5)]:
    for x in range(int(px - w), int(px + w) + 1):
        pads.set(x, py, 'a' if x < px else 'b')
    pads.set(px + int(w) - 1, py, '.')
    pads.set(px - int(w) + 1, py - 1, 'c')
    pads.hline(int(px - w) + 1, int(px + w) - 1, py + 1, 'k')
b.add(sprite(pads, {'a': '#3E6044', 'b': '#2E4A36', 'c': '#5A7E58', 'k': '#1A2A22'}), 'deco')

# Art version: moss-draped boughs reach in from both cypresses.
over = Grid()
bough(over, 10, 4, 23, 6)
bough(over, 54, 9, 42, 11)
b.art(sprite(over, CYP), 'deco')

# Fireflies glow up and fade, each on its own slow beat, drifting a pixel as they go.
FLIES = [(17, 33, 0), (24, 41, 5), (29, 36, 10), (14, 46, 13), (52, 36, 3), (33, 29, 8), (21, 29, 12),
         (51, 45, 7)]
LEVEL = [0, 0, 1, 2, 3, 3, 3, 2, 1, 1, 0, 0, 0, 0, 0, 0]


def fireflies(flies):
    def draw(g, k, u):
        for x0, y0, ph in flies:
            j = (k + ph) % FRAMES
            lv = LEVEL[j]
            if not lv:
                continue
            x, y = x0 + (1 if j > 6 else 0), y0 - (1 if j > 4 else 0)
            g.set(x, y, 'abc'[lv - 1])
            if lv == 3:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    g.set(x + dx, y + dy, 'h')
    return frames_of(draw)


FLY = {'a': '#4E6A34', 'b': '#9CC04C', 'c': '#EEFF9A', 'h': '#4A5E36'}
b.add(anim_sprite(fireflies(FLIES), FLY), 'anim')
b.art(anim_sprite(fireflies([(37, 23, 2), (33, 15, 9), (16, 24, 6), (38, 7, 14)]), FLY), 'anim')

# The heron stands in the shallows; now and then it lowers its head and peers forward.
HERON = {'k': '#1E2234', 'w': '#D0D4DA', 'W': '#A4ACB6', 'y': '#D0A048', 'e': '#E8C040', 'g': '#7084A0',
         'G': '#566680', 'd': '#3C4858', 'l': '#6A6050', 'p': '#B4BCC8', 'q': '#2A3040', 'Q': '#3A4458',
         'x': '#6A6880'}
UP = [
    ".....kk.....",
    "....wekkk...",
    "yyyyWww..k..",
    "....wwW.....",
    ".....wW.....",
    "......wg....",
    "......wg....",
    ".....wg.....",
    ".....wg.....",
    "....wgg.....",
    "....wggg....",
    ".....gggggG.",
    "....pgGGGGGd",
    "....pgGGGGddd",
    ".....gGGGGdd.",
    "......gGGdd..",
    ".......dd.dd.",
    ".......l..l..",
    ".......l..l..",
    ".......l..l..",
    ".......l..l..",
    ".......l...l.",
]
PEER = ["............", "....kk......", "...wekkk....", "yyyWww..k...", "...wwW......", "....wW......",
        "....wwg....."] + UP[7:]
POSE = [UP] * 10 + [PEER] * 4 + [UP] * 2
HX, HY = 36, HERON_WL - 21


def heron(g, k, u):
    rows = POSE[k]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == '.':
                continue
            yy = HY + y
            if yy > HERON_WL:
                continue
            g.set(HX + x, yy, c)
            ry = 2 * HERON_WL - yy + 1
            if ry < 64 and (ry + x) % 3 != 0 and ry - HERON_WL < 12:
                g.set(HX + x, ry, 'Q' if c in 'wWp' else 'q')
    for x in (HX + 5, HX + 6, HX + 9, HX + 10, HX + 13, HX + 14):
        g.set(x, HERON_WL + 1, 'x')


b.add(anim_sprite(frames_of(heron), HERON), 'anim')

done(b, BG, ('#E8F2DC', '#B8CCA4'),
     {"title": "Bayou Evening", "category": "nature",
      "description": "Fireflies drift between mossy cypress trees while a heron waits in the still bayou water. "
                     "#bayou #fireflies #pixelart"},
     speed_ms=170, zoom_frames=(0, 11))
