import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, FRAMES
from places_kit import sky, cloud, flap_bird

b = Builder('santorini')
HORIZON = 35

# Clear afternoon sky over the caldera.
b.add(sky([(0, '#1B5CAE'), (14, '#3576C4'), (26, '#6CA6DC'), (HORIZON, '#B4DAF0')], 0, HORIZON), 'bg')

# The afternoon sun over the sea, right corner.
b.add({"type": "circle", "x": 58, "y": 10, "r": 4, "color": "#FFF6D8", "fill": True, "opacity": 0.35}, 'bg')
b.add({"type": "circle", "x": 58, "y": 10, "r": 3, "color": "#FFF8E4", "fill": True}, 'bg')

# Art version only: a soft cloud drifting over the caldera.
clouds = Grid()
cloud(clouds, [(30, 20, 5, 1.8), (34, 18.5, 3.5, 2.6), (38, 20, 4, 1.6), (26, 21, 3, 1.1)])
b.art(sprite(clouds, {"k": "#B8D2EC", "c": "#DDEAF6", "C": "#F4F8FC"}), 'bg')

# The far side of the caldera: a low hazy island on the horizon.
isle = Grid()
for x in range(30, 64):
    h = HORIZON - 1 - 2.2 * math.exp(-((x - 50) / 7.0) ** 2) - 1.0 * math.exp(-((x - 60) / 3.0) ** 2)
    for y in range(int(round(h)), HORIZON + 1):
        isle.set(x, y, 'i' if y < h + 1 else 'j')
b.add(sprite(isle, {"i": "#8E9CC4", "j": "#7A8CB8"}), 'bg')

# The deep blue Aegean.
sea = Grid()
for y in range(HORIZON + 1, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    for x in range(64):
        v = t * 3 + (noise(x // 3, y, 2) - 0.5) * 0.7
        c = 'abcd'[max(0, min(3, int(v)))]
        sea.set(x, y, c)
    # soft swell lines
    for x in range(64):
        if (x + y * 3) % 11 == 0 and noise(x, y, 4) < 0.5:
            sea.set(x, y, 'e')
b.add(sprite(sea, {"a": "#2B62B4", "b": "#1E52A4", "c": "#174694", "d": "#113A80", "e": "#3570BE"}), 'bg')

# A white boat far out on the water, its wake trailing behind.
boat = Grid()
boat.blit(["...m..",
           "..wm..",
           ".wwmw.",
           "hhhhhh"], 44, 41)
boat.hline(50, 54, 44, 'k')
b.add(sprite(boat, {"w": "#F4EEE2", "m": "#C9C2B6", "h": "#F4EEE2", "k": "#5E8CCC"}), 'deco')

# ---- the village, stacked down the cliff ----
WALL = {"w": "#F2E9D9", "v": "#E0D3C0", "W": "#C2B3A2", "X": "#9A8E86", "r": "#FBF4E6",
        "n": "#2B3A5E", "D": "#2E62B2", "B": "#2462C2", "L": "#5592E2", "K": "#183F8C", "x": "#F6EEDC",
        "q": "#8E5C48", "Q": "#6A4034", "p": "#AC7458", "f": "#D2388C", "F": "#F06AAE", "g": "#5C8A48",
        "y": "#E8B85C", "o": "#F0C89C", "O": "#F8DCB8", "P": "#C89E78",
        "u": "#E9D9A0", "U": "#F6EAC0", "d": "#1E4A8E"}

vil = Grid()

# volcanic cliff under and beside the houses, falling to the sea on the right
CLIFF = [(0, 14), (11, 14), (12, 27), (20, 28), (30, 33), (38, 39), (44, 46), (49, 54), (52, 63)]


def cliff_top(x):
    for (xa, ya), (xb, yb) in zip(CLIFF, CLIFF[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1, xb - xa)
    return 99


for x in range(0, 53):
    top = int(round(cliff_top(x) + (noise(x, 0, 6) - 0.5) * 1.2))
    for y in range(top, 64):
        v = noise(x, y, 6) + 0.25 * math.sin(x * 0.7 + y * 0.4)
        c = 'Q' if v < 0.3 else 'q' if v < 0.85 else 'p'
        if y == top:
            c = 'p'
        vil.set(x, y, c)


def house(x, y, w, h, door=None, wins=(), shade_left=1, color='w'):
    """A cube house: lit face, shaded left side, bright roof edge, blue door, dark windows."""
    lit, roof = {'w': ('w', 'r'), 'o': ('o', 'O'), 'u': ('u', 'U')}[color]
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            c = lit
            if xx < x + shade_left:
                c = 'W' if color == 'w' else 'P'
            elif yy == y:
                c = roof
            vil.set(xx, yy, c)
    vil.hline(x, x + w - 1, y + h, 'X')       # shadow where it meets the terrace below
    if door is not None:
        vil.vline(x + door, y + h - 3, y + h - 1, 'D')
        vil.vline(x + door + 1, y + h - 3, y + h - 1, 'D')
        vil.set(x + door, y + h - 3, 'd')
    for (wx, wy) in wins:
        vil.set(x + wx, y + wy, 'n')
        vil.set(x + wx, y + wy + 1, 'n')


def dome(cx, base, r, cross=True):
    """A blue church dome on a white drum, lit from the right (the sun is over the sea)."""
    for yy in range(base - r, base + 1):
        for xx in range(cx - r - 1, cx + r + 2):
            d = ((xx - cx) / (r + 0.5)) ** 2 + ((yy - base) / (r + 0.3)) ** 2
            if d <= 1.0:
                lx = (xx - cx) / (r + 0.5)
                c = 'L' if lx > 0.2 and yy < base - r * 0.3 else 'K' if lx < -0.45 else 'B'
                vil.set(xx, yy, c)
    vil.hline(cx - r - 1, cx + r + 1, base + 1, 'r')
    if cross:
        vil.vline(cx, base - r - 3, base - r - 1, 'y')
        vil.set(cx - 1, base - r - 2, 'y')
        vil.set(cx + 1, base - r - 2, 'y')


# Left corner, high on the rim: a belfry with two bells, and houses below it.
house(0, 16, 12, 7, door=8, wins=[(3, 2)])
house(1, 24, 10, 6, door=3, wins=[(7, 2)], color='o')
vil.blit(["....y...",
          "...yyy..",
          "....y...",
          "...KBL..",
          "..KBBLL.",
          ".rrrrrrr",
          ".WnnwnnW",
          ".WyywyyW",
          ".WnnwnnW",
          ".Wwwwwww",
          "rrrrrrrrr",
          ".Wwwwwww."], 1, 4)

# Upper terrace: a church with the big blue dome.
house(12, 30, 6, 5, door=2, color='o')
dome(23, 33, 4)
house(18, 34, 10, 5, door=4, wins=[(1, 1), (8, 1)])
house(28, 36, 6, 4, wins=[(3, 1)])

# Middle terrace.
house(0, 31, 10, 6, door=6, wins=[(3, 1)])
house(12, 39, 9, 6, door=5, wins=[(2, 1)])
house(21, 39, 8, 5, door=2, wins=[(5, 1)], color='u')
house(29, 40, 8, 6, door=4, wins=[(2, 1)])

# Lower terrace.
house(2, 38, 9, 5, door=5, wins=[(2, 1)], color='u')
dome(14, 48, 3)
house(9, 49, 12, 6, door=8, wins=[(3, 1)])
house(21, 45, 9, 6, door=6, wins=[(2, 1)])
house(31, 46, 8, 5, door=2, wins=[(6, 1)], color='o')
house(0, 44, 8, 5, door=4, wins=[])
house(39, 49, 6, 4, wins=[(3, 1)])

# Bougainvillea spilling over a few walls, and a little green.
for (x, y) in [(19, 38), (20, 37), (19, 39), (11, 29), (12, 28), (11, 30), (29, 44), (30, 45), (28, 45),
               (8, 42), (9, 41)]:
    vil.set(x, y, 'f' if (x + y) % 2 else 'F')
for (x, y) in [(28, 39), (27, 39), (38, 48), (37, 48)]:
    vil.set(x, y, 'g')

# The foreground terrace wall the cat sits on.
for y in range(56, 64):
    for x in range(0, 47):
        c = 'r' if y == 56 else 'v' if y == 57 else 'w'
        if x == 46 or (y > 57 and noise(x, y, 12) < 0.12):
            c = 'v'
        vil.set(x, y, c)
    vil.set(47, y, 'W' if y > 56 else 'v')
vil.hline(0, 46, 63, 'W')
b.add(sprite(vil, WALL), 'bg')


# Glitter on the sea under the sun: a few points that drift and wink.
GLINTS = [(57, 38), (60, 41), (57, 46), (62, 48), (55, 51), (59, 54), (61, 44), (56, 58), (62, 60)]


def glitter(g, k, u):
    for i, (x, y) in enumerate(GLINTS):
        ph = (k + i * 5) % FRAMES
        if ph < 9:
            dx = int(round(1.5 * math.sin(2 * math.pi * (u + i * 0.13))))
            g.set(x + dx, y, 'g')
            if ph in (3, 4):
                g.set(x + dx + 1, y, 'h')


b.add(anim_sprite(frames_of(glitter), {"g": "#E6F2FF", "h": "#9CC6F0"}), 'anim')

# A ginger cat sitting on the wall, seen from behind, gazing at the sea; its tail flicks.
CAT = {"o": "#E08A3E", "s": "#B4602A", "l": "#F4B470", "e": "#F6C6A0"}
CAT_BODY = [".o...o.",
            ".oo.oo.",
            ".olooo.",
            ".ooooo.",
            "..ooo..",
            ".ooooo.",
            "olosooo",
            "oososoo",
            "oooosoo",
            ".ooooo."]
TAIL = {
    0: [(0, 0), (0, 1), (0, 2), (0, 3), (1, 4), (2, 4)],
    1: [(0, 0), (0, 1), (0, 2), (0, 3), (1, 4), (2, 3)],
    2: [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 5)],
}
FLICK = [0] * 8 + [1, 1, 0, 0, 2, 2, 0, 0]
CATX, CATY = 26, 46


def cat(g, k, u):
    g.blit(CAT_BODY, CATX, CATY)
    for i, (dx, dy) in enumerate(TAIL[FLICK[k]]):
        g.set(CATX + 4 + dx, CATY + 10 + dy, 's' if i % 2 else 'o')


b.add(anim_sprite(frames_of(cat), CAT), 'anim')



# Art version only: gulls wheeling over the village, wings beating slowly.
def gulls(g, k, u):
    for i, (x, y) in enumerate([(22, 8), (31, 12), (44, 7)]):
        dy = int(round(0.7 * math.sin(2 * math.pi * u + i * 2.0)))
        dx = int(round(0.6 * math.cos(2 * math.pi * u + i * 2.0)))
        flap_bird(g, x + dx, y + dy, k, phase=i * 5, period=16, ch='g')


b.art(anim_sprite(frames_of(gulls), {"g": "#F6F4EE"}), 'anim')

b.finish({"gradient": ["#1B5CAE", "#B4DAF0"]}, ("#FFFFFF", "#FFF2D4"),
         {"title": "Santorini", "category": "default",
          "description": "A ginger cat watches the deep blue Aegean from a whitewashed wall in Santorini. #santorini #greece #pixelart"},
         speed_ms=160)
