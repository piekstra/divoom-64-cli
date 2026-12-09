import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, sprite, anim_sprite, write, verify, run_check, previews, DESIGNS  # noqa: E402

NAME = 'autumn'
OUT = os.path.join(DESIGNS, NAME)
FRAMES = 16
GROUND = 53

layers, roles = [], []


def add(layer, role):
    layers.append(layer)
    roles.append(role)


def noise(x, y, k=0):
    v = math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453
    return v - math.floor(v)


# Geese heading south, top right, clear of the clock.
geese = Grid()
for gx, gy in [(59, 2), (56, 4), (62, 4), (54, 6)]:
    geese.blit(["v.v", ".v."], gx - 1, gy)
add(sprite(geese, {"v": "#6A5876"}), 'deco')

# Far hills, low behind the trees.
hills = Grid()
for x in range(64):
    h1 = 47 + 1.6 * math.sin(x / 8.0 + 0.6) + 0.8 * math.sin(x / 3.7)
    h2 = 50 + 1.2 * math.sin(x / 6.0 + 2.0)
    for y in range(int(round(h1)), GROUND):
        hills.set(x, y, 'f')
    for y in range(int(round(h2)), GROUND):
        hills.set(x, y, 'n')
add(sprite(hills, {"f": "#3E2C46", "n": "#30263A"}), 'bg')

# Ground: a carpet of fallen leaves, thickest under the trees.
add({"type": "rect", "x": 0, "y": GROUND, "w": 64, "h": 64 - GROUND, "color": "#2E2018"}, 'deco')
litter = Grid()
for y in range(GROUND, 64):
    for x in range(64):
        near = min(abs(x - 7), abs(x - 56))
        dens = 0.7 if near < 5 else 0.45 if near < 9 else 0.18
        dens *= 1.0 - (y - GROUND) * 0.04
        v = noise(x // 2, y, 3)
        if v < dens:
            w = noise(x // 2, y, 4)
            c = 'r' if w < 0.35 else 'o' if w < 0.8 else 'y'
            if x < 32:
                pass
            elif c == 'r' and x > 44:
                c = 'g'
            litter.set(x, y, c)
add(sprite(litter, {"o": "#7A3418", "r": "#54201A", "y": "#8E5A22", "g": "#6A4A1A"}), 'deco')

RED = {"k": "#4A1212", "d": "#741E16", "m": "#A42E1A", "o": "#CC4E22", "y": "#E8823A",
       "h": "#F6B65E", "t": "#24140E", "T": "#3E2618"}
GOLD = {"k": "#5A2E10", "d": "#8A4A16", "m": "#BC761E", "o": "#DCA02E", "y": "#F0C64E",
        "h": "#FFE48A", "t": "#24140E", "T": "#3E2618"}


def canopy(g, blobs, light=(-0.7, -0.7)):
    """Overlapping round clusters, darker underneath and lit from the upper left."""
    cells = {}
    for cx, cy, r in blobs:
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                d = math.hypot(x - cx, (y - cy) * 1.15)
                if d <= r + 0.25:
                    lit = ((x - cx) * light[0] + (y - cy) * light[1]) / max(r, 1) - d / r * 0.25
                    cells[(x, y)] = max(cells.get((x, y), -9), lit)
    for (x, y), lit in cells.items():
        v = lit + noise(x // 2, y // 2) * 0.5 + noise(x, y, 2) * 0.3 - 0.4
        c = 'k' if v < -0.7 else 'd' if v < -0.3 else 'm' if v < 0.1 else 'o' if v < 0.45 else 'y'
        g.set(x, y, c)
    for (x, y), lit in cells.items():
        if lit > 0.35 and noise(x, y, 5) < 0.18:
            g.set(x, y, 'h')
    return cells


def trunk(g, base_x, top_y, w, branches):
    """A trunk on the ground, flaring at its roots; branch stubs show under the leaves."""
    for y in range(top_y, GROUND + 1):
        ww = w if y > top_y + 4 else w - 1
        flare = 1 if y >= GROUND - 1 else 0
        g.hline(base_x - flare, base_x + ww - 1 + flare, y, 't')
        g.set(base_x + ww - 1, y, 'T')
    for (x0, y0, x1, y1) in branches:
        g.line(x0, y0, x1, y1, 't')


# Left: a red maple, its crown held left of the clock and date.
left = Grid()
trunk(left, 5, 33, 4, [])
canopy(left, [(3, 20, 5), (8, 25, 5), (2, 28, 5), (13, 30, 5), (17, 34, 3), (6, 32, 5), (0, 36, 4),
              (11, 36, 3)])
for y in range(18, 25):
    for x in range(12, 20):
        left.set(x, y, '.')
add(sprite(left, RED), 'deco')

# Right: a smaller golden maple.
right = Grid()
trunk(right, 55, 38, 3, [(55, 45, 52, 42), (57, 44, 60, 41)])
canopy(right, [(56, 32, 5), (61, 30, 4), (51, 37, 4), (59, 39, 5), (63, 36, 3), (54, 41, 3), (48, 39, 2.5)])
add(sprite(right, GOLD), 'deco')

# A park bench under the red maple, standing on the ground.
bench = Grid()
bench.blit(["bbbbbbbbbbb",
            "...........",
            "bbbbbbbbbbb",
            "s.........s",
            "ttttttttttt",
            "lSSSSSSSSSl",
            "l.l.....l.l",
            "l.l.....l.l"], 12, GROUND - 7)
add(sprite(bench, {"b": "#6E4A2C", "s": "#3E2A1A", "t": "#86603A", "S": "#4A3220", "l": "#2E2016"}), 'deco')

# A raked pile of leaves in the middle.
pile = Grid()
pile.ellipse(34, GROUND + 0.5, 8, 5, 'm', only=lambda x, y: y <= GROUND)
for (x, y) in pile.lit():
    v = noise(x, y, 7) * 0.6 + (GROUND - y) * 0.09 - (x - 34) * 0.035
    pile.set(x, y, 'k' if v < 0.1 else 'd' if v < 0.3 else 'm' if v < 0.52 else 'o' if v < 0.72 else 'y')
for x, y in [(30, 50), (36, 49), (33, 51)]:
    pile.set(x, y, 'G')
add(sprite(pile, dict(RED, G="#F0C64E")), 'deco')


# Falling leaves: each tumbles down its own path, fading in and out.
SHAPES = [["aa.", ".ba"], [".a", "ab", "a."], ["aab"], [".aa", "ab."], ["a.", "ba", ".a"], ["baa"]]


def leaf(x0, y0, drop, sway, drift, phase):
    frames = [Grid() for _ in range(FRAMES)]
    for k in range(FRAMES):
        u = k / FRAMES
        x = x0 + drift * u + sway * math.sin(2 * math.pi * (u + phase))
        y = y0 + drop * u
        shape = SHAPES[(k // 2 + int(phase * 6)) % len(SHAPES)]
        fade = k < 2 or k >= FRAMES - 2
        rows = [r.replace('a', 'f' if fade else 'a').replace('b', 'F' if fade else 'b') for r in shape]
        frames[k].blit(rows, int(round(x)), int(round(y)))
    return frames


LEAVES = [
    # x0, y0, drop, sway, drift, phase, colours (main, vein, faded main, faded vein)
    (20, 28, 15, 2.0, 5, 0.0, ("#EE8A30", "#A8401C", "#7A4A3C", "#5A3238")),
    (29, 26, 16, 1.5, 2, 0.5, ("#F2B040", "#C2441C", "#7A5A44", "#5A3238")),
    (44, 28, 14, 2.0, -4, 0.25, ("#D24A1E", "#8E2A1E", "#6A3436", "#4A2838")),
    (36, 31, 12, 1.5, -2, 0.75, ("#F0C64E", "#BC761E", "#7A6448", "#5A4038")),
]
static = set()
for g in (geese, left, right, pile, litter, bench):
    static |= set(g.lit())
static |= {(x, y) for x in range(64) for y in range(GROUND, 64)}


def near(a, b):
    return any(abs(x - u) <= 1 and abs(y - v) <= 1 for (x, y) in a for (u, v) in b)


paths = [leaf(*p[:6]) for p in LEAVES]
for i, fr in enumerate(paths):
    for k, g in enumerate(fr):
        assert not near(set(g.lit()), static), (i, k)


def clash(fa, fb, sa, sb):
    for k in range(FRAMES):
        if near(set(fa[(k - sa) % FRAMES].lit()), set(fb[(k - sb) % FRAMES].lit())):
            return True
    return False


import itertools
best = None
for st in itertools.product(range(0, 16, 2), repeat=len(paths) - 1):
    st = (0,) + st
    if len(set(st)) < len(st):
        continue
    if any(clash(paths[i], paths[j], st[i], st[j]) for i in range(len(paths)) for j in range(i + 1, len(paths))):
        continue
    # Prefer staggers spread evenly through the loop.
    s = sorted(st)
    gaps = [(s[(i + 1) % len(s)] - s[i]) % FRAMES for i in range(len(s))]
    score = min(gaps)
    if best is None or score > best[0]:
        best = (score, st)
print('staggers', best)
for (p, fr, st) in zip(LEAVES, paths, best[1]):
    col = p[6]
    fr = [fr[(k - st) % FRAMES] for k in range(FRAMES)]
    add(anim_sprite(fr, {"a": col[0], "b": col[1], "f": col[2], "F": col[3]}), 'anim')

scene = {
    "schema": "pixoo-scene/v1",
    "name": NAME,
    "background": {"gradient": ["#171B33", "#6A3E48"]},
    "frames": FRAMES,
    "speed_ms": 110,
    "layers": layers,
    "device_text": [
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": "#FFE7C4"},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": "#F2A04A"},
    ],
}

path = os.path.join(OUT, 'scene.json')
write(path, scene)
print(run_check(path)[1])
for p in verify(scene, roles):
    print('VERIFY:', p)
previews(path, OUT)
