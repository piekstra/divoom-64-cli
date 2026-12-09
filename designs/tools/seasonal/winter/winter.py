import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, art, sprite, grid_sprite, anim_sprite, clock_text, write, particle_snow, DESIGNS  # noqa: E402

OUT = os.path.join(DESIGNS, 'winter', 'scene.json')
N = 16

layers = []
meta = {"backdrop": [], "ignore": [], "anim": {}, "objects": {}}


def add(layer, kind=None, name=None):
    layers.append(layer)
    i = len(layers) - 1
    if kind in ('backdrop', 'ignore'):
        meta[kind].append(i)
    elif kind == 'anim':
        meta['anim'].setdefault(name, []).append(i)
    elif kind == 'obj':
        meta['objects'].setdefault(name, []).append(i)
    return i


# ---- the room: a plain warm wall
BG = {"gradient": ["#22170F", "#33231A"]}

# ---- window geometry
WX0, WY0, WX1, WY1 = 14, 27, 49, 55          # outer frame, inclusive
PANES = [(16, 29, 30, 39), (33, 29, 47, 39), (16, 42, 30, 53), (33, 42, 47, 53)]
GLASS = {(x, y) for (a, b, c, d) in PANES for x in range(a, c + 1) for y in range(b, d + 1)}

win = Grid(64, 64)
# frame: lit from the room (top-left), darker on the bottom-right edges
win.rect(WX0, WY0, WX1, WY1, 'F')
win.rect(WX0, WY0, WX1, WY0, 'H')
win.rect(WX0, WY0, WX0, WY1, 'H')
win.rect(WX0, WY1, WX1, WY1, 'D')
win.rect(WX1, WY0 + 1, WX1, WY1, 'D')

# the view: night sky, snowy ground, pines
def sky(y):
    return 'a' if y <= 39 else 'c'

for (x, y) in GLASS:
    win.put(x, y, sky(y))

def ground(x):
    """Top row of the snowy ground at column x: a gentle rise and fall."""
    return round(50.4 + 1.0 * math.sin((x - 16) / 31 * math.pi * 1.5 + 0.3))

for x in range(16, 48):
    for y in range(ground(x), 54):
        if (x, y) in GLASS:
            win.put(x, y, 'n' if y == ground(x) else 'm')

PINE = art("""
...w...
..wpw..
..ppp..
.wppwp.
.ppppp.
wpwpppw
ppppppp
...t...
""")
SMALL = art("""
..w..
.wpw.
.ppp.
wpppw
..t..
""")

def stand(art_rows, x, col_base):
    """Put a tree so its trunk's bottom sits on the ground."""
    h = len(art_rows)
    trunk_x = x + art_rows[-1].index('t')
    top = ground(trunk_x) - h
    win.stamp(x, top, art_rows)

stand(PINE, 17, 'p')
stand(SMALL, 25, 'p')
stand(SMALL, 35, 'p')
stand(PINE, 40, 'p')

# frost on the glass, creeping in from the window's outer corners
FROST_TL = art("""
gfgff.f.
fgf.f...
gf......
ff......
f.......
g.......
.f......
""")
def mirror_x(rows):
    return [r[::-1] for r in rows]
def mirror_y(rows):
    return rows[::-1]
win.stamp(16, 29, FROST_TL)
win.stamp(47 - 7, 29, mirror_x(FROST_TL))
FROST_B = art("""
f.....
g.....
fg....
gfg.f.
""")
win.stamp(16, 53 - 3, FROST_B)
win.stamp(47 - 5, 53 - 3, mirror_x(FROST_B))

WIN_LEGEND = {
    "F": "#6E4A2C", "H": "#8E6438", "D": "#4A2F1A",
    "a": "#0B1430", "b": "#122046", "c": "#1A2C5A", "e": "#22376A",
    "n": "#D6E2F2", "m": "#A9BAD6",
    "p": "#1C4A44", "w": "#E2ECF8", "t": "#3A2618",
    "f": "#9FBEDC", "g": "#E8F4FF",
}
view = Grid(64, 64)
for (x, y) in GLASS:
    if win.get(x, y) in 'abce':
        view.put(x, y, win.get(x, y))
        win.put(x, y, '.')
add(grid_sprite(view, WIN_LEGEND), 'ignore')
add(grid_sprite(win, WIN_LEGEND), 'obj', 'window')

# ---- snow falling outside, hidden behind the bars, frost, trees and ground
blocked = {(x, y) for x in range(64) for y in range(64)
           if (x, y) not in GLASS or win.get(x, y) != '.'}
snow = particle_snow(N, (16, 29, 47, 53), blocked, flakes=26, seed=12)
add(anim_sprite(snow, {"W": "#F4F8FF", "S": "#C4D2E8", "d": "#7F92B4"}), 'anim', 'snow')

# ---- the sill: a deep ledge the mug and candle stand on
add({"type": "rect", "x": 2, "y": 56, "w": 60, "h": 1, "color": "#A0703F"}, 'obj', 'sill')
add({"type": "rect", "x": 2, "y": 57, "w": 60, "h": 1, "color": "#7A522E"}, 'obj', 'sill')
add({"type": "rect", "x": 3, "y": 58, "w": 58, "h": 1, "color": "#4A2F1A"}, 'obj', 'sill')

# ---- a mug of cocoa on the left of the sill
MUG = art("""
ckkwkc..
cccccCc.
bbbbbC.c
cccccC.c
cccccCc.
.ccccC..
""")
add(sprite(4, 50, MUG, {"c": "#E6D8C0", "C": "#B5A286", "b": "#5A7DA6", "k": "#5A3420", "w": "#F4EEE4"}),
    'obj', 'mug')

# steam: two thin wavy strands; their gaps and bends drift upward, half a pixel a frame
steam = [Grid(64, 64) for _ in range(N)]
for (bx, ph) in [(6, 0.0), (8, 0.45)]:
    for t in range(N):
        for y in range(40, 49):
            u = y + t * 0.5                    # 8 rows of travel over the loop: seamless
            if int(u + ph * 8) % 4 == 0:
                continue
            x = bx + round(0.9 * math.sin(2 * math.pi * (u / 8 + ph)))
            c = 'S' if y >= 46 else 'T' if y >= 43 else 'U'
            steam[t].put(x, y, c)
add(anim_sprite(steam, {"S": "#CFC6BC", "T": "#8E8078", "U": "#5E4E44"}), 'anim', 'steam')

# ---- a pillar candle in a brass dish on the right of the sill
CANDLE = art("""
..k..
.vwvw
wwwwW
wwwwW
wwwwW
wwwwW
wwwwW
""")
add(sprite(53, 48, CANDLE, {"w": "#EFE4CC", "W": "#C2B090", "v": "#FFF4DC", "k": "#2A1A10"}), 'anim', 'candle')
add(sprite(51, 55, ["bBBBBBBBb"], {"B": "#C49A50", "b": "#7A5A2C"}), 'anim', 'candle')
FLAMES = [
    art(".y.\nyoy\noOo\n.o."),
    art(".y.\nyoy\noOo\n.o."),
    art("..y\n.oy\noOo\n.o."),
    art(".y.\nyoy\noOo\n.o."),
    art("...\n.y.\nyOy\n.o."),
    art(".y.\nyoy\noOo\n.o."),
    art("y..\nyo.\noOo\n.o."),
    art(".y.\nyoy\noOo\n.o."),
]
flame_poses = [FLAMES[(t * 3) % len(FLAMES)] if t % 2 else FLAMES[0] for t in range(N)]
add(sprite(54, 44, flame_poses[0], {"y": "#FFD772", "o": "#FFA436", "O": "#FFF6D8"},
           poses=flame_poses[1:]), 'anim', 'candle')
# warm candlelight on the wall around it (soft light, not an object)
add({"type": "effect", "effect": "flicker", "x": 45, "y": 36, "w": 21, "h": 21, "radius": 10,
     "intensity": 0.16, "colors": ["#FF9A40"], "speed": 3}, 'ignore')

meta['rests_on'] = {'candle': ['sill']}
scene = {
    "schema": "pixoo-scene/v1",
    "name": "winter",
    "background": BG,
    "frames": N,
    "speed_ms": 120,
    "layers": layers,
    "device_text": clock_text("#E8F2FF", "#9DB3CC"),
}
write(OUT, scene, meta)
print('layers', len(layers))
