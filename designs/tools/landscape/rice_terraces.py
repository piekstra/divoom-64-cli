import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, palm, FRAMES  # noqa: E402
from water_kit import paint, ramp, mix, wave, rgb  # noqa: E402

b = Builder('rice-terraces')

SKY = [(0, '#3C5794'), (12, '#5466A4'), (22, '#7270AC'), (25, '#B488A6'), (28, '#E8A684'), (32, '#F6C88A')]
SUN = (6, 23)


def sky(x, y):
    c = ramp(SKY, y)
    d = math.hypot(x - SUN[0], (y - SUN[1]) * 1.3)
    c = mix(c, '#FFD9A0', 0.6 * max(0, 1 - d / 14) ** 1.5)
    if d <= 3.0:
        c = rgb('#FFF2CC') if d <= 2.0 else rgb('#FFDC98')
    return c


def far_hills(x):
    top = 28.5 - 3.0 * smooth(x, 3, 8) - 1.2 * smooth(x, 8, 3)
    return max(top, 26.5) if 12 <= x <= 52 else top


# The terraced hill: contours are flattened ellipses round a summit on the right,
# so each terrace curves up and away toward the left.
CX, CY, ASPECT = 50, 31.5, 3.0
BOUNDS = [3.0, 5.6, 8.6, 12.0, 15.8, 20.2, 25.0, 30.5, 36.5, 43]
WET = [False, True, False, True, True, False, True, False, True]


def rho(x, y):
    return math.hypot((x - CX) / ASPECT, y - CY) + 0.5 * math.sin(x / 4.0) * 0


def terrace_at(x, y):
    if y < CY:
        return None
    r = rho(x, y)
    for i in range(len(BOUNDS) - 1):
        if BOUNDS[i] <= r < BOUNDS[i + 1]:
            return i, r
    return None


def treeline(x):
    top = 30.5 - 1.2 * smooth(x, 11, 6)
    for tx in range(-2, 68, 4):
        tx2 = tx + 2 * noise(tx, 0, 12)
        h = 1.4 + 2.8 * noise(tx, 1, 12)
        r = 2.0 + 1.4 * noise(tx, 2, 12)
        if abs(x - tx2) < r:
            top = min(top, 30.5 - 1.2 * smooth(x, 11, 6) - h * math.sqrt(1 - ((x - tx2) / r) ** 2))
    return max(top, 26.5) if 12 <= x <= 52 else top


def backdrop(x, y):
    c = sky(x, y)
    fh = far_hills(x)
    if y >= fh:
        c = mix('#8C7CA8', '#A48CAC', min(1, (y - fh) / 5))
    # a jungle ridge behind the terraces, its treetops catching the low sun
    nh = treeline(x)
    if y >= nh:
        c = rgb('#3E5A34') if y >= nh + 1 else mix('#6A8A44', '#C8A058', max(0, 0.6 - x / 60))
        if y >= nh + 2 and noise(x // 2, y, 3) < 0.3:
            c = rgb('#304A2C')
    t = terrace_at(x, y)
    if t is None:
        if y >= CY and rho(x, y) < BOUNDS[0]:
            return rgb('#6E9A3A')
        return c
    if y < nh + 2.5 and y < CY + 1.5:
        return c
    i, r = t
    lo, hi = BOUNDS[i], BOUNDS[i + 1]
    # rows from this terrace's top edge, measured down the screen
    depth = (r - lo) / (hi - lo)
    if depth < 0.12:  # the grassy lip of the bund
        return rgb('#A6C45E')
    if depth > 0.80:  # the riser: an earth wall in shadow
        return rgb('#4A5228') if noise(x, y, 1) < 0.75 else rgb('#5C4A2C')
    if WET[i]:
        # still water mirrors the warm sky low down, paler toward the near edge
        r_ = mix(sky(x, 25 + depth * 6), '#4A4E78', 0.12)
        if abs(x - SUN[0]) < 2.2 and noise(x, y, 4) < 0.8:
            r_ = mix(r_, '#FFEAB8', 0.75)
        elif (x + 3 * y) % 13 == 0:
            r_ = mix(r_, '#FFFFFF', 0.14)
        return r_
    # young rice: rows of shoots, lit warm from the low sun on the left
    lit = 0.65 - x / 110
    base = mix('#4C8A2C', '#86B23E', lit)
    if (x + y) % 3 == 0:
        base = mix(base, '#3A6E24', 0.55)
    elif noise(x, y, 7) > 0.82:
        base = mix(base, '#C2D868', 0.55)
    return base


b.add(paint(backdrop), 'bg')

# Art version: long thin clouds lit pink from below, behind the palms.
clouds = Grid()
for cx, cy, rx, ry in [(26, 10, 9, 1.2), (31, 9, 5, 1.6), (20, 11, 4, 1.0), (42, 17, 7, 1.0), (46, 16, 4, 1.4)]:
    clouds.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in clouds.lit():
    if clouds.get(x, y + 1) == '.':
        clouds.set(x, y, 'p')
    elif clouds.get(x, y - 1) == '.':
        clouds.set(x, y, 'C')
b.art(sprite(clouds, {"c": "#8C80B8", "C": "#A496C6", "p": "#E6A6A8"}), 'bg')

# ---- palms on the right, on the terraces
PALM = {"t": "#5A3E28", "T": "#7E5A36", "l": "#2E5A24", "L": "#4C7E30", "d": "#1E3E1A", "n": "#3E2A18"}
BIG = [(175, 6, 0.8), (205, 6, 0.6), (140, 6, 0.8), (105, 5, 0.4), (60, 7, 0.9), (20, 8, 0.8), (-5, 7, 0.5),
       (235, 5, 0.4)]
SMALL = [(160, 7, 0.6), (190, 6, 0.5), (120, 5, 0.6), (50, 5, 0.8), (10, 6, 0.6), (-15, 5, 0.4)]


def palms(g, k, u):
    s = 0.8 * wave(u)
    palm(g, 60, 52, 59, 13, s, BIG)
    palm(g, 54, 41, 55, 29, 0.8 * wave(u, 0.3), SMALL)


b.add(anim_sprite(frames_of(palms), PALM), 'anim')

# ---- a white egret standing in a flooded paddy, dipping its head to the water
HERON = {"W": "#FAF8F0", "w": "#D6D8DC", "y": "#F2C23A", "k": "#2A2A2E", "r": "#C6C4CC", "R": "#A8A8B8"}
UP = ["yWW.",
      "..W.",
      "..W.",
      ".W..",
      ".WWW",
      "..WWw",
      "..WWww",
      "...ww.",
      "...k.k",
      "...k.k"]
DOWN = ["....",
        "....",
        "....",
        "....",
        "....WWW",
        "...W.WWw",
        ".WW..WWww",
        "y.....ww.",
        "......k.k",
        "......k.k"]


def in_water(x, y):
    t = terrace_at(x, y)
    if not t or not WET[t[0]]:
        return False
    i, r = t
    d = (r - BOUNDS[i]) / (BOUNDS[i + 1] - BOUNDS[i])
    return 0.12 <= d <= 0.8


def heron(g, k, u):
    ox, foot = 26, 54  # feet in the flooded paddy of terrace 6
    rows, ox = (DOWN, ox - 3) if 6 <= k <= 10 else (UP, ox)
    g.blit(rows, ox, foot - len(rows) + 1)
    # its reflection, faint and broken, in the still water below
    for ry, row in enumerate(reversed(rows[:-2])):
        for rx, ch in enumerate(row):
            x, y = ox + rx, foot + 1 + ry
            if ch != '.' and ry < 4 and (rx + ry) % 2 == 0 and in_water(x, y):
                g.set(x, y, 'r' if ch in 'Ww' else 'R')


b.add(anim_sprite(frames_of(heron), HERON), 'anim')

# Art version: three birds heading home, wings beating slowly.
FLOCK = {"b": "#2E2C48"}
WING = [["b...b", ".b.b.", "..b.."], [".....", "bb.bb", "..b.."], ["..b..", ".b.b.", "b...b"], [".....", "bb.bb", "..b.."]]


def flock(g, k, u):
    for bx, by, ph in [(41, 5, 0), (47, 8, 1), (36, 9, 2)]:
        g.blit(WING[((k // 4) + ph) % 4], bx, by + round(0.6 * wave(u, ph / 3)))


b.art(anim_sprite(frames_of(flock), FLOCK), 'anim')

b.finish("#3C5794", ("#FFFFFF", "#FFF0D8"),
         {"title": "Rice Terraces", "category": "nature",
          "description": "Golden evening light on curving rice terraces, where an egret fishes in the flooded "
                         "paddies. #riceterraces #landscape #pixelart"},
         speed_ms=160)
