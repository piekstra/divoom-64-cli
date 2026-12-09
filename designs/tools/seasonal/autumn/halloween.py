import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, sprite, anim_sprite, write, verify, run_check, previews, DESIGNS  # noqa: E402

NAME = 'halloween'
OUT = os.path.join(DESIGNS, NAME)
FRAMES = 16
GROUND = 57

layers, roles = [], []


def add(layer, role):
    layers.append(layer)
    roles.append(role)


def noise(x, y, k=0):
    v = math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453
    return v - math.floor(v)


# Stars, few and faint, kept off the clock.
add({"type": "effect", "effect": "stars", "x": 13, "y": 0, "w": 36, "h": 3, "count": 4, "seed": 3,
     "intensity": 0.6}, 'anim')
add({"type": "effect", "effect": "stars", "x": 55, "y": 16, "w": 8, "h": 14, "count": 3, "seed": 8,
     "intensity": 0.6}, 'anim')

# Full moon, top right, with a faint halo.
for r, op in ((8, 0.12), (7, 0.12)):
    add({"type": "circle", "x": 58, "y": 7, "r": r, "color": "#6A5A8A", "fill": True, "opacity": op}, 'light')
moon = Grid()
moon.ellipse(58, 7, 5.4, 5.4, 'm')
for (x, y) in moon.lit():
    if (x - 58) + (y - 7) > 3:
        moon.set(x, y, 'M')
for x, y in [(56, 5), (57, 5), (60, 8), (59, 10), (55, 8)]:
    moon.set(x, y, 'c')
add(sprite(moon, {"m": "#F4E9C8", "M": "#DCCFA8", "c": "#C9BB94", "b": "#120A1C"}), 'deco')

# Ground.
add({"type": "rect", "x": 0, "y": GROUND, "w": 64, "h": 64 - GROUND, "color": "#1A1222"}, 'deco')
grass = Grid()
for x in range(64):
    if noise(x, 1) < 0.35:
        grass.set(x, GROUND - 1, 'g')
    for y in range(GROUND, 64):
        if noise(x, y, 2) < 0.04:
            grass.set(x, y, 'l')
add(sprite(grass, {"g": "#1A1222", "l": "#3A1E24"}), 'deco')

# A bare, crooked tree on the left with an owl on its branch.
tree = Grid()
for y in range(18, GROUND):
    w = 5 if y > 50 else 4 if y > 38 else 3
    sway = int(round(1.2 * math.sin(y / 6.0)))
    tree.hline(1 + sway, 1 + sway + w - 1, y, 't')
tree.hline(0, 7, GROUND - 1, 't')
tree.hline(0, 6, GROUND - 2, 't')
BRANCH = 33
for seg in [(4, BRANCH + 3, 9, BRANCH), (9, BRANCH, 16, BRANCH), (16, BRANCH, 18, BRANCH - 2),  # the owl's branch
            (2, 26, 0, 21), (3, 23, 6, 19), (6, 19, 8, 14), (6, 19, 4, 14), (2, 22, 0, 18),
            (8, 14, 10, 10), (4, 14, 3, 9), (8, 14, 10, 15), (3, 42, 0, 39), (10, 10, 11, 8)]:
    tree.line(*seg, 't')
tree.line(4, BRANCH + 4, 9, BRANCH + 1, 't')
tree.line(3, 24, 6, 20, 't')
add(sprite(tree, {"t": "#09060E"}), 'deco')

owl_open = ["b......b",
            "bbbbbbbb",
            "bYYbbYYb",
            "bYpbbpYb",
            "bbbvvbbb",
            ".bbbbbb.",
            ".bbbbbb.",
            "..b..b.."]
owl_shut = [r.replace('Y', 'b').replace('p', 'b') for r in owl_open]
owl_frames = []
for k in range(FRAMES):
    g = Grid()
    g.blit(owl_shut if k in (9, 10) else owl_open, 8, BRANCH - 8)
    owl_frames.append(g)
add(anim_sprite(owl_frames, {"b": "#1A1222", "Y": "#F2C84A", "p": "#3A2410", "v": "#6A5040"}), 'deco')


# Jack-o'-lanterns.
def jack(cx, base, rx, ry, face, glow):
    """A pumpkin resting on `base`, its carved face lit at `glow` (0..1)."""
    g = Grid()
    cy = base - ry + 0.5
    g.ellipse(cx, cy, rx, ry, 'O')
    for (x, y) in g.lit():
        dx, dy = (x - cx) / rx, (y - cy) / ry
        shade = dx * 0.6 + dy * 0.5
        c = 'O'
        if shade > 0.55:
            c = 'd'
        elif shade > 0.2:
            c = 'o'
        elif shade < -0.55 and dy < 0:
            c = 'l'
        g.set(x, y, c)
    # Ribs.
    for off in (-0.74, -0.3, 0.3, 0.74):
        rib_x = cx + off * rx
        for (x, y) in g.lit():
            dy = (y - cy) / ry
            bend = off * rx * 0.25 * (dy * dy)
            in_face = any(abs(x - (cx + fx)) <= 1 and abs(y - (cy + fy)) <= 1 for fx, fy, _ in face)
            if abs(x - (rib_x - bend)) < 0.5 and abs(dy) < 0.8 and not in_face:
                g.set(x, y, 'd' if g.get(x, y) in 'od' else 'o')
    # Stem, set in a shallow dip at the top.
    top = int(round(cy - ry))
    for x in (cx - 1, cx + 1):
        if g.get(x, top) != '.':
            g.set(x, top, 'd')
    g.set(cx, top, 's')
    g.set(cx, top - 1, 's')
    g.set(cx + 1, top - 2, 's')
    level = 3 if glow > 0.85 else 2 if glow > 0.7 else 1
    lit, inner = {3: ('F', 'G'), 2: ('f', 'g'), 1: ('e', 'h')}[level]
    for (dx, dy, c) in face:
        g.set(cx + dx, cy + dy, lit if c == 'f' else inner)
    return g


def face(rows, dx0, dy0):
    """Carved openings from a drawing; '#' is lit, '+' the deeper inner glow."""
    out = []
    for ry, row in enumerate(rows):
        for rx, c in enumerate(row):
            if c in '#+':
                out.append((dx0 + rx, dy0 + ry, 'f' if c == '#' else 'g'))
    return out


big_face = face(["...#.......#...",
                 "..###.....###..",
                 ".##+##...##+##.",
                 ".......#.......",
                 "......###......",
                 "#.............#",
                 "##+.#######.+##",
                 ".#############.",
                 "...####.####..."], -7, -4)
small_face_round = face([".#.....#.",
                         "###...###",
                         ".........",
                         "#.......#",
                         ".#######.",
                         "..#+#+#.."], -4, -2)
small_face_happy = face([".#.....#.",
                         "#.#...#.#",
                         ".........",
                         ".#######.",
                         "..##+##.."], -4, -2)

PUMPKIN = {"O": "#E2701C", "o": "#B4501A", "d": "#6E2810", "l": "#FF9A3A", "s": "#4A5A22",
           "F": "#FFF0A0", "G": "#FFC24A", "f": "#FFE07A", "g": "#FFB23A", "e": "#FFD060",
           "h": "#F5A030"}

# A candle's flicker: brightness per frame, never fully dark.
FLICK = [0.9, 0.8, 0.95, 0.7, 0.85, 1.0, 0.75, 0.6, 0.8, 0.95, 0.85, 0.7, 0.9, 1.0, 0.8, 0.65]

for (cx, rx, ry, face, shift) in [(33, 10, 7.5, big_face, 0), (15, 6, 5, small_face_round, 5),
                                  (52, 6, 4.5, small_face_happy, 10)]:
    frames = [jack(cx, GROUND - 1, rx, ry, face, FLICK[(k + shift) % FRAMES]) for k in range(FRAMES)]
    add(anim_sprite(frames, PUMPKIN), 'deco')
    add({"type": "effect", "effect": "flicker", "x": cx - 2 * rx, "y": GROUND - int(ry) - 2 * rx,
         "w": 4 * rx, "h": 4 * rx, "radius": int(rx * 2.2), "intensity": 0.22, "speed": 2 + shift % 3,
         "colors": ["#FF8A2A"]}, 'light')

scene = {
    "schema": "pixoo-scene/v1",
    "name": NAME,
    "background": {"gradient": ["#0C0718", "#3A1C4A"]},
    "frames": FRAMES,
    "speed_ms": 110,
    "layers": layers,
    "device_text": [
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": "#FFE2B0"},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": "#FF9A3A"},
    ],
}

path = os.path.join(OUT, 'scene.json')
write(path, scene)
print(run_check(path)[1])
for p in verify(scene, roles):
    print('VERIFY:', p)
previews(path, OUT)
