import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, FRAMES
from places_kit import sky, boulder, cloud

b = Builder('monument-valley')
FLOOR = 41

# Golden-hour sky: clear blue overhead, warming to a pale gold horizon.
b.add(sky([(0, '#2B5893'), (12, '#467AB2'), (23, '#7FA4C8'), (30, '#B9CCD6'), (35, '#EED6B2'),
           (FLOOR, '#F6C88E')], 0, FLOOR), 'bg')

# Sandstone: lit faces glow orange, the sides away from the low western sun fall into shadow.
ROCK = {"L": "#F49852", "l": "#DE7240", "m": "#BA5532", "s": "#88392C", "S": "#5E282A", "c": "#FFB774",
        "t": "#C86640", "T": "#9A4834", "u": "#6C3230"}


def wall(g, x0, x1, top, bot, k, lit=0.68, cap=True, erode=True):
    """A sheer sandstone wall, lit from the left, streaked with desert varnish, eroded a little at the edges."""
    for y in range(top, bot + 1):
        el = 1 if erode and noise(1, y // 3, k) > 0.85 and y > top + 2 else 0
        er = 1 if erode and noise(2, y // 3, k) > 0.85 and y > top + 2 else 0
        for x in range(x0 + el, x1 - er + 1):
            t = (x - x0) / max(1, x1 - x0)
            col = noise(x, 0, k + 3)
            if t > lit:
                c = 'S' if t > lit + 0.18 or x == x1 - er else 's'
            else:
                c = 'L' if col > 0.7 else 'l' if col > 0.25 else 'm'
                if x == x0 + el and x1 > x0 + 2:
                    c = 'l'
                if col < 0.25 and noise(x, y // 2, k + 7) < 0.4:
                    c = 'l'
            if y == top + 1 and cap and c in 'Llm':
                c = 'm'
            g.set(x, y, c)
        if cap and y == top:
            for x in range(x0 + 1, x1):
                g.set(x, y, 'c' if (x - x0) / max(1, x1 - x0) <= lit else 's')


def talus(g, x0, x1, top, base, spread_l, spread_r, k, lit_frac=0.6):
    """The debris skirt flaring from the foot of a wall down to the valley floor."""
    for y in range(top, base + 1):
        f = (y - top + 1) / (base - top + 1)
        a = x0 - spread_l * f ** 1.3 + (noise(3, y, k) - 0.5)
        z = x1 + spread_r * f ** 1.3 + (noise(4, y, k) - 0.5)
        for x in range(int(round(a)), int(round(z)) + 1):
            t = (x - a) / max(1, z - a)
            v = noise(x, y, k + 5)
            c = 't' if t < lit_frac else 'T'
            if t > lit_frac + 0.22:
                c = 'u'
            if v < 0.15:
                c = {'t': 'T', 'T': 'u', 'u': 'u'}[c]
            g.set(x, y, c)


# Art version only: two small fair-weather clouds, warm underneath from the low sun.
clouds = Grid()
cloud(clouds, [(25, 10, 5, 2.2), (30, 8.5, 4, 3), (35, 10, 4.5, 2.2), (21, 11, 3, 1.4)])
cloud(clouds, [(44, 19, 4, 1.8), (48, 18, 3, 2.2), (51, 19.5, 3, 1.4)])
b.art(sprite(clouds, {"k": "#EBC49C", "c": "#F6E6D6", "C": "#FFF8EE"}), 'bg')

# Farthest mesas along the horizon, hazy violet.
far = Grid()
for x in range(64):
    h = 38.5 - 0.8 * math.sin(x / 4.0)
    if 15 <= x <= 25:
        h = 34 if 17 <= x <= 23 else 36
    if 40 <= x <= 47:
        h = 35 if 41 <= x <= 46 else 37
    for y in range(int(round(h)), FLOOR + 1):
        far.set(x, y, 'a' if x < 46 or y > h + 1 else 'b')
b.add(sprite(far, {"a": "#B48A94", "b": "#9E7486"}), 'bg')

# Middle distance: a small mitten pair and a mesa, softer than the near rock.
MID = {"L": "#E99266", "l": "#D47A58", "m": "#C06A52", "s": "#9A5450", "S": "#844A4C", "c": "#F4AE7C",
       "t": "#C47458", "T": "#A0604E", "u": "#86504C"}
mid = Grid()
wall(mid, 20, 26, 32, 37, k=11, lit=0.6, erode=False)      # a butte
talus(mid, 20, 26, 38, 41, 2, 4, k=13)
wall(mid, 35, 44, 30, 37, k=14, lit=0.65, erode=False)     # a broad mesa
talus(mid, 35, 44, 38, 41, 3, 4, k=15)
wall(mid, 31, 31, 34, 38, k=16, lit=1.0, cap=False, erode=False)   # a lone spire
mid.set(31, 33, 'c')
talus(mid, 31, 31, 39, 41, 1, 2, k=17)
b.add(sprite(mid, MID), 'bg')

# The valley floor: warm red sand, darker toward us, with sage and long shadows to the east.
floor = Grid()
for y in range(FLOOR - 1, 64):
    t = (y - FLOOR) / (63 - FLOOR)
    for x in range(64):
        v = noise(x, y, 21)
        i = int(t * 3.6 + (v - 0.5) * 0.9 + 0.5)
        c = 'opqrv'[max(0, min(4, i))]
        if noise(x, y, 22) < 0.05:
            c = {'o': 'p', 'p': 'q', 'q': 'r', 'r': 'v', 'v': 'w'}[c]
        floor.set(x, y, c)


def shadow(x0, y0, x1, y1, th0, th1):
    """A long shadow on the floor, from a monument's foot out to the tip of its top."""
    n = x1 - x0
    for i in range(n + 1):
        f = i / n
        y = y0 + (y1 - y0) * f
        th = th0 + (th1 - th0) * f
        for d in range(int(math.ceil(th))):
            yy = int(round(y + d))
            if floor.get(x0 + i, yy) != '.':
                edge = d == int(math.ceil(th)) - 1 and th % 1 > 0 and th % 1 < 0.6
                floor.set(x0 + i, yy, 'z' if edge or i == n else 'x')


shadow(15, 44, 46, 42, 3.5, 2.0)    # the big butte's shadow reaching across the valley
shadow(29, 41, 37, 40, 1.5, 1.0)
shadow(47, 41, 56, 41, 1.5, 1.0)
# The valley drive: a sandy track winding out toward the monuments.
for y in range(44, 64):
    f = (y - 44) / 19
    cx = 38 - 9 * f + 3.5 * math.sin(f * 3.4)
    half = 0.4 + 2.6 * f ** 1.2
    for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
        edge = abs(x - cx) > half - 0.8
        floor.set(x, y, 'e' if edge and half > 1.2 else 'k')
    if f > 0.3:
        floor.set(int(round(cx - half - 0.5)), y, 'j')
for (x, y, big) in [(8, 50, 1), (18, 55, 1), (40, 52, 0), (47, 57, 1), (55, 49, 0), (22, 61, 0), (57, 61, 1), (41, 46, 0), (24, 47, 0)]:
    floor.blit([".gG.", "gggG"] if big else ["gG"], x, y)
b.add(sprite(floor, {"o": "#E49A64", "p": "#D4834F", "q": "#C26A3E", "r": "#A85634", "v": "#8E452E",
                     "w": "#73382C", "x": "#86423A", "z": "#9A4E3A", "g": "#6E7448", "G": "#9A9A62", "k": "#E8AA74", "e": "#D69060", "j": "#9C5234"}), 'bg')

# The near monuments: a broad butte on the left, a mitten with its thumb on the right.
near = Grid()
wall(near, -3, 10, 16, 36, k=31, lit=0.7, erode=False)
talus(near, -3, 10, 37, 45, 2, 6, k=32)
wall(near, 56, 66, 13, 35, k=33, lit=0.55, erode=False)
wall(near, 53, 54, 19, 35, k=34, lit=0.5, cap=False, erode=False)
near.set(53, 19, 'c')
wall(near, 55, 56, 30, 35, k=35, lit=0.0, cap=False, erode=False)   # the thumb joins the hand low down
talus(near, 53, 66, 36, 44, 7, 0, k=36, lit_frac=0.45)
b.add(sprite(near, ROCK), 'deco')

# Foreground: a low sandstone ledge and a boulder, bottom left.
fg = Grid()
boulder(fg, 6, 61.5, 7, 3.0, light=(-0.8, -0.6), chars="uTtL", k=4)
boulder(fg, 15, 62.5, 3.0, 1.8, light=(-0.8, -0.6), chars="uTtL", k=5)
b.add(sprite(fg, ROCK), 'deco')


# A hawk circling slowly over the left butte.
def hawk(g, k, u):
    a = 2 * math.pi * u
    x = 5.5 + 3.0 * math.cos(a)
    y = 8.0 + 1.4 * math.sin(a)
    xi, yi = int(round(x)), int(round(y))
    bank = math.sin(a)
    if k % 8 in (2, 3):              # an occasional slow wingbeat
        g.blit(["h...h", ".hhh.", "..h.."], xi - 2, yi - 1)
    elif bank > 0.4:
        g.blit(["hh...", "..hhh", "..h.."], xi - 2, yi - 1)
    elif bank < -0.4:
        g.blit(["...hh", "hhh..", "..h.."], xi - 2, yi - 1)
    else:
        g.blit(["hhhhh", "..h.."], xi - 2, yi)


b.add(anim_sprite(frames_of(hawk), {"h": "#3A2422"}), 'anim')

b.finish({"gradient": ["#2B5893", "#F6C88E"]}, ("#FFF9EE", "#FFE6B8"),
         {"title": "Monument Valley", "category": "nature",
          "description": "Red sandstone buttes glow at golden hour while a hawk circles overhead. #monumentvalley #desert #pixelart"},
         speed_ms=170)
