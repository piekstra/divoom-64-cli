import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, sprite, anim_sprite, write, verify, run_check, previews, DESIGNS  # noqa: E402

NAME = 'independence-day'
OUT = os.path.join(DESIGNS, NAME)
FRAMES = 16

layers, roles = [], []


def add(layer, role):
    layers.append(layer)
    roles.append(role)


# Stars in the upper corners only, clear of the clock.
add({"type": "effect", "effect": "stars", "x": 0, "y": 13, "w": 10, "h": 10, "count": 4, "seed": 5,
     "intensity": 0.7}, 'anim')
add({"type": "effect", "effect": "stars", "x": 55, "y": 1, "w": 9, "h": 22, "count": 5, "seed": 9,
     "intensity": 0.7}, 'anim')

# Crescent moon, top left.
moon = Grid()
moon.blit(["..mmm.",
           ".mmh..",
           "mmh...",
           "mmh...",
           "mmh...",
           ".mmh..",
           "..mmm."], 3, 3)
add(sprite(moon, {"m": "#F3E6B5", "h": "#C9BC8C"}), 'deco')

# Lawn, then the far tree line standing on it.
LAWN = 47
add({"type": "rect", "x": 0, "y": LAWN, "w": 64, "h": 64 - LAWN, "color": "#0A1714"}, 'bg')

trees = Grid()
# Round crowns (cx, rx, top) and pines (cx, top) along the horizon.
rounds = [(4, 3, 42), (9, 3, 42), (13, 3, 42), (18, 3, 43), (24, 4, 43), (29, 3, 42), (34, 4, 41),
          (39, 3, 42), (50, 4, 42), (56, 3, 41), (61, 4, 39)]
for cx, rx, top in rounds:
    trees.ellipse(cx, top + rx * 0.85, rx + 0.3, rx * 0.85 + 0.3, 't')
    trees.rect(cx - rx, int(top + rx * 0.85), 2 * rx + 1, LAWN - int(top + rx * 0.85), 't')
for cx, top in [(0, 36), (60, 37)]:
    for y in range(top, LAWN):
        half = (y - top + 1) // 2
        trees.hline(cx - half, cx + half, y, 't')
trees.rect(0, LAWN - 3, 64, 3, 't')
# A farmhouse among the trees, one window lit.
house = ["....r....",
         "...rrr...",
         "..rrrrr..",
         ".rrrrrrr.",
         "rrrrrrrrr",
         ".hhhhhhh.",
         ".hwhhhhh.",
         ".hwhhhwh.",
         ".hhhhhhh."]
trees.blit(house, 41, LAWN - 9)
for y in range(LAWN, 64):
    for x in range(64):
        trees.set(x, y, '.')
# Moonlight catches the top edge of each column.
for x in range(64):
    for y in range(64):
        if trees.get(x, y) in 'tr':
            trees.set(x, y, 'T')
            break
add(sprite(trees, {"t": "#070D1B", "T": "#18233F", "r": "#0B1020", "h": "#0B1020", "w": "#FFC864"}), 'deco')

# Fireflies over the lawn.
add({"type": "effect", "effect": "stars", "x": 2, "y": LAWN + 1, "w": 60, "h": 3, "count": 6, "seed": 21,
     "colors": ["#E2F27A", "#F7E26A"], "intensity": 0.9}, 'anim')

# Porch: rail, balusters, floor.
RAIL = 52
porch = Grid()
porch.rect(0, RAIL, 64, 2, 'c')
porch.hline(0, 63, RAIL + 2, 's')
for x in range(1, 64, 5):
    porch.rect(x, RAIL + 3, 2, 59 - RAIL - 3 + 1, 'b')
    porch.vline(x + 1, RAIL + 3, 59, 'd')
porch.rect(0, 60, 64, 1, 's')
add(sprite(porch, {"c": "#BDB39C", "s": "#6E6656", "b": "#A0977F", "d": "#7A7262"}), 'deco')
add({"type": "pattern", "pattern": "planks", "x": 0, "y": 61, "w": 64, "h": 3,
     "colors": ["#3E2A1C", "#2A1C13"], "cell": 4}, 'deco')


def fan(g, cx, top, rx, ry):
    """A pleated half-fan of bunting hanging from the rail."""
    for y in range(top, top + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            dx, dy = (x - cx) / rx, (y - top + 0.5) / ry
            d = math.hypot(dx, dy)
            if d > 1.0:
                continue
            ang = math.degrees(math.atan2(dy, dx))
            pleat = any(abs(ang - a) < 5 for a in (30, 60, 90, 120, 150))
            if d < 0.36:
                c = 'B'
                if (x - cx) % 3 == 0 and (y - top) % 2 == 1 and abs(x - cx) < rx * 0.3:
                    c = 'w'
            elif d < 0.52:
                c = 'W'
            elif d < 0.70:
                c = 'R'
            elif d < 0.85:
                c = 'W'
            else:
                c = 'R'
            if pleat and c in 'RW' and d > 0.4:
                c = {'R': 'r', 'W': 'g'}[c]
            g.set(x, y, c)


bunting = Grid()
fan(bunting, 31, RAIL + 2, 11, 7)
fan(bunting, 9, RAIL + 2, 7, 5)
fan(bunting, 54, RAIL + 2, 7, 5)
# Rosettes where each fan is tied to the rail.
bunting_leg = {"B": "#22388A", "w": "#E8ECF5", "W": "#E9E4D8", "g": "#AFA99C", "R": "#C42B32",
               "r": "#8A1C24"}
add(sprite(bunting, bunting_leg), 'deco')


# Small distant fireworks above the trees.
from burst import burst_frames


for (cx, cy, start, r, col) in [(9, 31, 0, 5, ("#FFF6E0", "#FF5A5A", "#A8323A", "#4A1C2A")),
                               (33, 30, 4, 5, ("#FFFFFF", "#E6E8FF", "#7F88B0", "#343A5C")),
                               (52, 31, 8, 5, ("#F0F6FF", "#6FA8FF", "#3A5AA8", "#202C5A")),
                               (21, 34, 12, 4, ("#FFF6E0", "#FFC14A", "#A8782A", "#40321E"))]:
    fr = burst_frames(cx, cy, start, FRAMES, rmax=r)
    add(anim_sprite(fr, {"a": col[0], "b": col[1], "c": col[2], "d": col[3]}), 'anim')

scene = {
    "schema": "pixoo-scene/v1",
    "name": NAME,
    "background": {"gradient": ["#060B22", "#2B3470"]},
    "frames": FRAMES,
    "speed_ms": 110,
    "layers": layers,
    "device_text": [
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": "#FFF1D6"},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": "#F0646A"},
    ],
}

path = os.path.join(OUT, 'scene.json')
write(path, scene)
print(run_check(path)[1])
for p in verify(scene, roles):
    print('VERIFY:', p)
previews(path, OUT)
