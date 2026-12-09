import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from water_kit import paint, paint_frames, ramp, mix, wave, rgb, canopy  # noqa: E402

b = Builder('rolling-hills')

SKY = [(0, '#2C3A78'), (12, '#43488A'), (22, '#6A5896'), (26, '#B07496'), (30, '#EE9C7C'), (34, '#FFC88A')]
SUN = (21, 29.8)


def far_top(x):
    top = 30.5 - 2.6 * math.sin(x / 9.0 + 0.6) - 1.0 * math.sin(x / 4.3 + 2)
    # a soft saddle where the sun comes up
    return top + 3.2 * math.exp(-((x - SUN[0]) / 7.0) ** 2)


def mid_top(x):
    return 36.0 - 3.0 * math.sin(x / 11.0 + 2.4) - 0.8 * math.sin(x / 5.0)


def near_top(x):
    return 43.0 - 3.2 * math.sin(x / 13.0 + 0.3) - 1.0 * math.sin(x / 6.0 + 1)


def meadow_top(x):
    return 50.5 - 1.6 * math.sin(x / 10.0 + 3.6)


def sky(x, y):
    c = ramp(SKY, y)
    d = math.hypot(x - SUN[0], (y - SUN[1]) * 1.2)
    glow = max(0, 1 - d / 16) ** 1.6 * min(1, max(0, (y - 22) / 6))
    c = mix(c, '#FFD8A0', 0.7 * glow)
    if d <= 3.6:
        c = rgb('#FFF6D6') if d <= 2.6 else rgb('#FFDFA0')
    return c


def hill(x, y, top, base, lit, shade, rim, rim_w=1.0, tex=0):
    """A hill band: rim-lit along its crest (the sun is behind it), darker below."""
    d = y - top
    t = min(1, d / 6)
    c = mix(lit, shade, t)
    if d < rim_w:
        # the rim catches the light most where it faces the sun
        k = max(0, 1 - abs(x - SUN[0]) / 40)
        c = mix(c, rim, 0.45 + 0.5 * k)
    if tex and noise(x, y, tex) < 0.12:
        c = mix(c, shade, 0.5)
    return c


def backdrop(x, y):
    c = sky(x, y)
    if y >= far_top(x):
        c = hill(x, y, far_top(x), 0, '#9A7096', '#7C6290', '#F2B88A', 1.0)
    if y >= mid_top(x):
        c = hill(x, y, mid_top(x), 0, '#5A7A5E', '#46644E', '#E8C080', 1.0, tex=3)
    if y >= near_top(x):
        c = hill(x, y, near_top(x), 0, '#5E9446', '#467A38', '#F0D27A', 1.2, tex=5)
    if y >= meadow_top(x):
        d = y - meadow_top(x)
        c = mix('#6CA64A', '#4C8A36', min(1, d / 12))
        if d < 1:
            c = mix(c, '#E8D47A', 0.6)
        v = noise(x, y, 9)
        if v < 0.14:
            c = mix(c, '#3A6E2A', 0.6)
        elif v > 0.965 and d > 3:
            c = rgb('#F6F2E0') if noise(x, y, 10) < 0.5 else rgb('#F6D650')
    return c


b.add(paint(backdrop), 'bg')

# Art version: two small clouds catching the dawn.
clouds = Grid()
for cx, cy, rx, ry in [(33, 11, 7, 1.3), (37, 10, 4, 1.7), (29, 12, 3, 1.0), (16, 17, 5, 1.1), (19, 16, 3, 1.3)]:
    clouds.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in clouds.lit():
    if clouds.get(x, y + 1) == '.':
        clouds.set(x, y, 'p')
    elif clouds.get(x, y - 1) == '.':
        clouds.set(x, y, 'C')
b.art(sprite(clouds, {"c": "#8A6AA4", "C": "#9E7EB4", "p": "#F0A890"}), 'bg')

# ---- a lone oak on the near hill, right of the clock
oak = Grid()
OAK = {"k": "#1E3A1E", "d": "#2C5228", "m": "#3E6A30", "o": "#5A8A3A", "y": "#7EA846", "h": "#C8C468",
       "t": "#3A2A1E", "T": "#5A4230"}
TX = 55
base = int(round(near_top(TX))) + 1
for y in range(31, base + 1):
    w = 2 if y < base - 1 else 4
    x0 = TX - w // 2
    oak.hline(x0, x0 + w - 1, y, 't')
    oak.set(x0, y, 'T')
oak.line(TX, 36, TX - 4, 32, 't')
oak.line(TX + 1, 35, TX + 5, 31, 't')
canopy(oak, [(55, 25, 6), (49, 29, 4.5), (61, 28, 5), (52, 23, 4), (58, 21, 4.5), (63, 32, 3), (47, 32, 3),
             (55, 31, 4)], light=(-0.8, -0.55), chars='kdmoy', hi='h', seed=4)
# keep the calm zone clear: nothing of the crown above y 26 left of x 53
for (x, y) in oak.lit():
    if x <= 52 and y <= 25:
        oak.set(x, y, '.')
b.add(sprite(oak, OAK), 'deco')

# ---- a wooden fence along the crest of the near hill
fence = Grid()
FENCE = {"p": "#5A3E28", "P": "#8A6440", "r": "#7A5636", "R": "#A47C50"}
posts = list(range(1, 44, 5))
for px in posts:
    gy = int(round(near_top(px))) + 2
    fence.vline(px, gy - 5, gy, 'p')
    fence.set(px, gy - 5, 'P')
for a, c in zip(posts, posts[1:]):
    ga = near_top(a) + 2
    gc = near_top(c) + 2
    for x in range(a + 1, c):
        t = (x - a) / (c - a)
        g = ga + (gc - ga) * t
        fence.set(x, g - 4, 'R')
        fence.set(x, g - 2, 'r')
b.add(sprite(fence, FENCE), 'deco')

# ---- a horse grazing in the meadow below the fence, lifting its head once a loop
HORSE = {"B": "#7A4A2C", "b": "#5E3820", "H": "#8C5834", "m": "#2A1A12", "t": "#2A1A12", "k": "#1E140E",
         "s": "#A8704A", "w": "#E8E0D0"}
UP = [".mm.............",
      "mHHm............",
      "kHHHm...........",
      "..HHBmBBBBBBs...",
      "...BBBBBBBBBBB..",
      "....BBBBBBBBBBt.",
      "....BbbbbbbbBbt.",
      "....b.b....b.bt.",
      "....b.b....b.b..",
      "....b.b....b.b..",
      "....k.k....k.k.."]
DOWN = ["................",
        "................",
        "................",
        "....mmBBBBBBs...",
        "...mHBBBBBBBBB..",
        "..mHHBBBBBBBBBt.",
        ".HH.BbbbbbbbBbt.",
        ".HH.b.b....b.bt.",
        "HHk.b.b....b.b..",
        "Hk..b.b....b.b..",
        "....k.k....k.k.."]


def horse(g, k, u):
    up = 7 <= k <= 10
    rows = [list(r) for r in (UP if up else DOWN)]
    # tail swish: the tail's tip steps out and back
    swish = (k // 2) % 4
    for r in rows:
        for i, ch in enumerate(r):
            if ch == 't':
                r[i] = '.'
    tail = {0: [(14, 5), (14, 6), (14, 7)], 1: [(14, 5), (15, 6), (15, 7)],
            2: [(14, 5), (15, 6), (15, 7), (15, 8)], 3: [(14, 5), (15, 6), (14, 7)]}[swish]
    for tx, ty in tail:
        rows[ty][tx] = 't'
    g.blit([''.join(r) for r in rows], 24, 47)


b.add(anim_sprite(frames_of(horse), HORSE), 'anim')

# Art version: a hot-air balloon drifting in place, and two birds.
BALLOON = {"r": "#D8524A", "R": "#F27A5A", "y": "#F6C85A", "d": "#9A3A3A", "l": "#5A4A3A", "k": "#7A5232"}
ENVELOPE = [".rRyr.",
            "rRRyrd",
            "rRRyrd",
            "rRRyrd",
            ".rRyd.",
            "..ry..",
            "..l.l.",
            "..l.l.",
            "..kk.."]


def balloon(g, k, u):
    g.blit(ENVELOPE, 43, 5 + round(0.8 * wave(u, 0.1)))


b.art(anim_sprite(frames_of(balloon), BALLOON), 'anim')
BIRDS = {"b": "#2E2A4A"}
WING = [["b...b", ".b.b.", "..b.."], [".....", "bb.bb", "..b.."], ["..b..", ".b.b.", "b...b"], [".....", "bb.bb", "..b.."]]


def birds(g, k, u):
    for bx, by, ph in [(22, 6, 0), (28, 4, 2)]:
        g.blit(WING[((k // 4) + ph) % 4], bx, by + round(0.6 * wave(u, ph / 4)))


b.art(anim_sprite(frames_of(birds), BIRDS), 'anim')

b.finish("#2C3A78", ("#FFFFFF", "#FFE2C4"),
         {"title": "Rolling Hills", "category": "nature",
          "description": "Sunrise over soft green hills, where a horse grazes by the fence beneath a lone oak. "
                         "#sunrise #countryside #pixelart"},
         speed_ms=170)
