import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, art, sprite, grid_sprite, anim_sprite, star1, clock_text, write, DESIGNS  # noqa: E402

OUT = os.path.join(DESIGNS, 'new-year', 'scene.json')
N = 16
rnd = random.Random(11)

layers = []
meta = {"backdrop": [], "ignore": [], "anim": {}, "objects": {}}


def add(layer, kind=None, name=None):
    layers.append(layer)
    i = len(layers) - 1
    if kind == 'backdrop':
        meta['backdrop'].append(i)
    elif kind == 'ignore':
        meta['ignore'].append(i)
    elif kind == 'anim':
        meta['anim'].setdefault(name, []).append(i)
    elif kind == 'obj':
        meta['objects'].setdefault(name, []).append(i)
    return i


def held(poses_by_step, hold):
    """Each drawing held for `hold` frames, as one sprite's rows + poses."""
    out = []
    for p in poses_by_step:
        out += [p] * hold
    return out


# ---- sky: a plain midnight gradient (the background), warmer at the horizon
BG = {"gradient": ["#04061A", "#3A2A72"]}

# ---- stars: single twinkling pixels, placed by hand in the corners and along the top
stars = [
    (2, 2, 0.9), (8, 5, 0.6), (4, 10, 1.0), (1, 16, 0.7), (8, 19, 0.8), (3, 25, 0.6),
    (61, 3, 1.0), (55, 7, 0.6), (59, 11, 0.8), (62, 17, 0.7), (56, 21, 0.6), (60, 26, 0.7),
    (17, 1, 0.45), (38, 1, 0.45), (47, 2, 0.35),
]
cols = ["#FFFFFF", "#FFF1C8", "#C9D4FF"]
for k, (x, y, inten) in enumerate(stars):
    add(star1(x, y, cols[k % 3], seed=100 + k * 7, intensity=inten), 'anim', 'stars')

# ---- skyline: back buildings (hazier), front buildings (darker), lit windows
sky = Grid(64, 64)
GROUND = 56  # quay row; buildings stand on it (rows <= 55)

back = [  # x0, x1, top
    (0, 5, 34), (9, 15, 41), (17, 22, 37), (40, 46, 38), (48, 53, 43), (56, 63, 32),
]
for x0, x1, top in back:
    sky.rect(x0, top, x1, GROUND - 1, 'b')
sky.rect(3, 30, 3, 33, 'b')          # antenna on the left tower
sky.put(3, 29, 'r')                   # its red beacon
sky.rect(19, 34, 20, 36, 'b')         # stepped top
sky.rect(59, 29, 60, 31, 'b')         # right tower crown

front = [
    (0, 8, 46), (6, 13, 49), (13, 20, 45), (21, 25, 50),
    (39, 44, 48), (45, 52, 45), (53, 57, 50), (58, 63, 47),
]
for x0, x1, top in front:
    sky.rect(x0, top, x1, GROUND - 1, 'f')

# the central tower that holds the ball's mast
sky.rect(27, 45, 37, GROUND - 1, 't')
sky.rect(28, 42, 36, 44, 't')
sky.rect(30, 40, 34, 41, 't')
sky.rect(31, 39, 33, 39, 't')
for x in range(28, 37):               # gold band lights under the crown
    sky.put(x, 44, 'G' if x % 2 == 0 else 'g')


def windows(x0, x1, top, lit_p, palette, stepy):
    """Window columns every 2 px; whole floors sometimes dark, like a real block at night."""
    for y in range(top + 2, GROUND - 1):
        if (GROUND - 2 - y) % stepy:
            continue
        floor_on = rnd.random() < 0.8
        for x in range(x0 + 1, x1):
            if x % 2 == 1 and floor_on and rnd.random() < lit_p and sky.get(x, y) in 'bft':
                sky.put(x, y, rnd.choice(palette))


for x0, x1, top in back:
    windows(x0, x1, top, 0.55, ['d', 'd', 'e'], 3)
for x0, x1, top in front:
    windows(x0, x1, top, 0.7, ['y', 'o', 'o', 'y', 'c'], 2)
windows(27, 37, 45, 0.75, ['y', 'y', 'o'], 2)

SKY_LEGEND = {
    "b": "#15173B", "f": "#090B22", "t": "#0C0E2C",
    "d": "#5E5070", "e": "#7C6A48",
    "y": "#F2BE5C", "o": "#A8783A", "c": "#8EA4DE",
    "G": "#FFD873", "g": "#B98A2E", "r": "#E0464E",
}
add(grid_sprite(sky, SKY_LEGEND), 'obj', 'skyline')
add({"type": "rect", "x": 0, "y": GROUND, "w": 64, "h": 1, "color": "#2A2A5A"}, 'obj', 'skyline')

# ---- glow behind the ball (soft light, not an object)
add({"type": "effect", "effect": "flicker", "x": 26, "y": 25, "w": 13, "h": 13, "radius": 7,
     "intensity": 0.22, "colors": ["#FFC860"], "speed": 2}, 'ignore')

# ---- the mast, standing on the tower's crown
add({"type": "line", "from": [32, 36], "to": [32, 38], "color": "#9095B4"}, 'obj', 'ball')

# ---- the ball: 9 x 9, faceted silver and gold, lit from the upper left, glints wandering over it
BX, BY = 28, 27
ball_px = []
for y in range(9):
    for x in range(9):
        dx, dy = x - 4, y - 4
        if dx * dx + dy * dy <= 4.6 * 4.6 - 0.5 and abs(dx) + abs(dy) < 7:
            ball_px.append((x, y))


def facet(x, y):
    dx, dy = x - 4, y - 4
    light = (-dx - dy) / 8.0 + 0.5          # upper-left is lit
    lvl = 0 if light > 0.75 else 1 if light > 0.4 else 2 if light > 0.05 else 3
    gold = ((x // 2) + (y // 2)) % 2 == 0
    return ("GgnN" if gold else "SskK")[lvl]


base = Grid(64, 64)
for (x, y) in ball_px:
    base.put(BX + x, BY + y, facet(x, y))
base.put(BX + 2, BY + 2, 'A')             # the steady highlight
glints = [(5, 2), (2, 5), (6, 5), (4, 4), (3, 7), (7, 3), (1, 3), (5, 7)]
frames = []
for t in range(N):
    g = Grid(64, 64)
    g.g = [row[:] for row in base.g]
    for k, (gx, gy) in enumerate(glints):
        phase = (k * 5) % N
        if (t - phase) % N < 3 and (gx, gy) in ball_px:
            g.put(BX + gx, BY + gy, 'A' if (t - phase) % N == 1 else 'W')
    frames.append(g)
BALL_LEGEND = {
    "A": "#FFFFFF", "W": "#FFF4D0",
    "G": "#FFE08A", "g": "#E0A93C", "n": "#A06C1E", "N": "#5E3E12",
    "S": "#EEF1FA", "s": "#AEB6D2", "k": "#6A7298", "K": "#383E62",
}
add(anim_sprite(frames, BALL_LEGEND), 'obj', 'ball')
add({"type": "line", "from": [31, 36], "to": [33, 36], "color": "#C9A24A"}, 'obj', 'ball')

# ---- gold glints in the air around the ball: a four-point sparkle that blooms and fades
SPARK = [
    art(".....\n.....\n.....\n.....\n....."),
    art(".....\n.....\n..d..\n.....\n....."),
    art(".....\n..d..\n.dWd.\n..d..\n....."),
    art("..d..\n..W..\ndWAWd\n..W..\n..d.."),
    art(".....\n..d..\n.dWd.\n..d..\n....."),
    art(".....\n.....\n..d..\n.....\n....."),
]
SPARK_LEGEND = {"A": "#FFFFFF", "W": "#FFE7A0", "d": "#B8892E"}


def sparkle(cx, cy, phase):
    seq = [0] * N
    for i, s in enumerate([1, 2, 3, 3, 4, 5]):
        seq[(phase + i) % N] = s
    poses = [SPARK[s] for s in seq]
    return sprite(cx - 2, cy - 2, poses[0], SPARK_LEGEND, poses=poses[1:])


for (cx, cy, ph) in [(22, 28, 0), (43, 30, 5), (24, 35, 10), (40, 34, 13)]:
    add(sparkle(cx, cy, ph), 'anim', f'spark{cx}')

# ---- the river: dark water, reflections of the lit windows as short dashes that sway slowly
add({"type": "rect", "x": 0, "y": GROUND + 1, "w": 64, "h": 7, "color": "#070920"}, 'ignore')
lit_cols = {}
for x in range(64):
    n_lit = sum(1 for y in range(44, GROUND) if sky.get(x, y) in 'yoG')
    if n_lit >= 2 and not (29 <= x <= 35):
        lit_cols[x] = n_lit
water_steps = []
for p in range(4):
    g = Grid(64, 64)
    for r, (y, col) in enumerate([(GROUND + 2, 'r'), (GROUND + 4, 'q'), (GROUND + 6, 'z')]):
        off = [0, 1, 0, -1][(p + r) % 4]
        for x, n_lit in lit_cols.items():
            if n_lit >= 2 + r:
                g.put(x + off, y, col)
        # the ball tower's golden column
        half = [1, 1, 0][r]
        for x in range(32 - half, 33 + half):
            g.put(x + off, y, 'G' if r == 0 else 'g')
    water_steps.append(g)
add(anim_sprite(held(water_steps, 4),
                {"r": "#6A5230", "q": "#4A3A26", "z": "#30281E", "G": "#B08A3A", "g": "#7A6030"}),
    'anim', 'water')

scene = {
    "schema": "pixoo-scene/v1",
    "name": "new-year",
    "background": BG,
    "frames": N,
    "speed_ms": 110,
    "layers": layers,
    "device_text": clock_text("#FFE3A3", "#AEB8E6"),
}
write(OUT, scene, meta)
print('layers', len(layers))
