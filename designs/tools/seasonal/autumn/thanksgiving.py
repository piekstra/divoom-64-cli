import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, sprite, anim_sprite, write, verify, run_check, previews, DESIGNS  # noqa: E402

NAME = 'thanksgiving'
OUT = os.path.join(DESIGNS, NAME)
FRAMES = 16
TABLE = 48          # the table top: things stand on this row

layers, roles = [], []


def add(layer, role):
    layers.append(layer)
    roles.append(role)


def noise(x, y, k=0):
    v = math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453
    return v - math.floor(v)


# Wall: quiet striped paper; the clock sits on it.
add({"type": "pattern", "pattern": "stripes", "x": 0, "y": 0, "w": 64, "h": TABLE,
     "colors": ["#2C1A1C", "#27161A"], "cell": 3}, 'bg')
# Candlelight warming the wall above the table.
add({"type": "effect", "effect": "flicker", "x": 10, "y": 24, "w": 44, "h": 44, "radius": 20,
     "intensity": 0.16, "speed": 2, "colors": ["#FF9A4A"]}, 'light')

# Table top and tablecloth.
add({"type": "rect", "x": 0, "y": TABLE, "w": 64, "h": 3, "color": "#B89A74"}, 'deco')
add({"type": "line", "from": [0, TABLE], "to": [63, TABLE], "color": "#CDB08A"}, 'deco')
add({"type": "pattern", "pattern": "checker", "x": 0, "y": TABLE + 3, "w": 64, "h": 64 - TABLE - 3,
     "colors": ["#561A18", "#4C1715"], "cell": 3}, 'deco')
add({"type": "line", "from": [0, TABLE + 3], "to": [63, TABLE + 3], "color": "#3A100E"}, 'deco')

# Roast turkey on a platter, centre; its legs up and to the right, frilled.
turkey = Grid()
CX = 31
turkey.ellipse(CX + 1, TABLE - 1, 12, 1.6, 'P', only=lambda x, y: y <= TABLE - 1)
turkey.hline(CX - 10, CX + 12, TABLE - 1, 'p')
body_cy = TABLE - 7.5
RX, RY = 9.5, 5.6
turkey.ellipse(CX, body_cy, RX, RY, 'b')
for (x, y) in turkey.lit():
    if turkey.get(x, y) != 'b':
        continue
    dx, dy = (x - CX) / RX, (y - body_cy) / RY
    s = dx * 0.45 + dy * 0.85
    if s > 0.6:
        turkey.set(x, y, 'd')
    elif s > 0.2:
        turkey.set(x, y, 'o')
    elif s < -0.5:
        turkey.set(x, y, 'h')
for x, y in [(CX - 4, body_cy - 3), (CX - 3, body_cy - 3), (CX - 5, body_cy - 2)]:
    turkey.set(x, y, 'H')


def leg(g, x0, y0, back):
    """A drumstick from the body up and right: meaty thigh, thin bone, paper frill."""
    meat, edge = ('o', 'd') if back else ('L', 'o')
    g.ellipse(x0, y0, 2.2, 1.8, meat)
    g.line(x0 + 1, y0 - 1, x0 + 3, y0 - 3, meat)
    g.line(x0 + 2, y0 - 1, x0 + 4, y0 - 3, edge)
    g.set(x0 + 4, y0 - 4, 'B')
    g.set(x0 + 5, y0 - 4, 'w')
    g.set(x0 + 5, y0 - 5, 'w')
    g.set(x0 + 4, y0 - 5, 'w')
    g.set(x0 + 6, y0 - 5, 'W')
    g.set(x0 + 5, y0 - 6, 'W')


leg(turkey, CX + 4, int(body_cy) - 3, True)
leg(turkey, CX + 7, int(body_cy) - 1, False)
# Parsley and cranberries along the platter.
for x, c in [(CX - 10, 'g'), (CX - 9, 'r'), (CX - 8, 'g'), (CX + 9, 'g'), (CX + 10, 'r'), (CX + 11, 'g')]:
    turkey.set(x, TABLE - 2, c)
add(sprite(turkey, {"P": "#F2EEE4", "p": "#B8B0A0", "b": "#B8682A", "o": "#94501E", "d": "#6A3416",
                    "h": "#D8893A", "H": "#F0B060", "L": "#C8783A", "w": "#F6F2EA", "W": "#D8D0C0",
                    "B": "#E8D8B8", "g": "#4E8A3A", "r": "#C42A3A"}), 'deco')

# Steam curling up off the bird, fading as it rises.
def steam(x0, y0, shift):
    frames = [Grid() for _ in range(FRAMES)]
    for k in range(FRAMES):
        u = ((k + shift) % FRAMES) / FRAMES
        for j, (du, c) in enumerate(((0.0, 'a'), (-0.12, 'b'), (-0.24, 'c'))):
            v = u + du
            if not 0 <= v < 1:
                continue
            y = y0 - v * 5
            x = x0 + 1.2 * math.sin(2 * math.pi * (v * 1.2 + shift / 16))
            if v > 0.75 and c == 'a':
                c = 'b'
            frames[k].set(x, y, c)
    return frames


for sx, sh in ((26, 0), (32, 8)):
    add(anim_sprite(steam(sx, TABLE - 15, sh), {"a": "#8A7470", "b": "#6A5455", "c": "#4E3A3E"}), 'anim')

# Pumpkin pie, left of the turkey.
pie = Grid()
PX = 12
pie.blit(["..c.c.c.c.c.c..",
          ".cCcCcCcCcCcCc.",
          ".fffffffffffff.",
          "ttttttttttttttt",
          ".TTTTTTTTTTTTT."], PX - 7, TABLE - 5)
pie.blit([".mm.", "mMMm"], PX - 2, TABLE - 7)
add(sprite(pie, {"c": "#E0A860", "C": "#C88440", "f": "#D9772A", "t": "#B8B0A8", "T": "#8A8278",
                 "m": "#F6F0E4", "M": "#FFFFFF"}), 'deco')

# Cornucopia, right of the turkey, fruit at its mouth.
horn = Grid()
path = [(50, TABLE - 5.0, 4.6), (53, TABLE - 5.6, 4.0), (55.5, TABLE - 6.6, 3.2), (57.3, TABLE - 8.0, 2.4),
        (58.4, TABLE - 9.8, 1.7), (58.8, TABLE - 11.6, 1.1), (58.6, TABLE - 13.0, 0.7)]
for i in range(len(path) - 1):
    (x0, y0, r0), (x1, y1, r1) = path[i], path[i + 1]
    for t in range(6):
        u = t / 6
        x, y, r = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, r0 + (r1 - r0) * u
        horn.ellipse(x, y, r * 0.75 + 0.3, r + 0.2, 'w')
for (x, y) in horn.lit():
    if y >= TABLE:
        horn.set(x, y, '.')
        continue
    horn.set(x, y, 'w' if (x + y) % 3 else 'W')
for (x, y) in list(horn.lit()):
    if horn.get(x, y + 1) == '.' and y < TABLE - 1:
        horn.set(x, y, 'K')
horn.ellipse(48.5, TABLE - 5.0, 1.4, 4.2, 'k')
horn.blit([".gg.",
           "gGgg",
           "ggGg",
           ".gg.",
           "..g."], 48, TABLE - 10)
horn.blit(["..s.", ".aa.", "aAaa", "aaaa", ".aa."], 50, TABLE - 5)
horn.blit(["..s..", ".ooo.", "ooOoo"], 45, TABLE - 3)
add(sprite(horn, {"w": "#B07A3A", "W": "#8A5A28", "K": "#5A3A1A", "k": "#3A2210",
                  "g": "#6A3A7A", "G": "#8A5AA0", "a": "#C42A2A", "A": "#F06A5A", "s": "#4A3A1A",
                  "o": "#E07A22", "O": "#F2A040"}), 'deco')


# Tall candles at either end, flames flickering.
def candle(x, k, phase):
    g = Grid()
    g.rect(x - 1, TABLE - 1, 4, 1, 'B')
    g.rect(x, TABLE - 3, 2, 2, 'b')
    g.rect(x - 1, TABLE - 4, 4, 1, 'B')
    g.rect(x, TABLE - 17, 2, 13, 'c')
    g.vline(x + 1, TABLE - 17, TABLE - 5, 'C')
    g.set(x, TABLE - 18, 'k')
    j = (k + phase) % 8
    lean = [0, 0, 1, 0, 0, 0, -1, 0][j]
    tall = j not in (3, 7)
    g.set(x, TABLE - 19, 'y')
    g.set(x + 1, TABLE - 19, 'Y')
    g.set(x + max(lean, 0), TABLE - 20, 'f')
    if tall:
        g.set(x + lean, TABLE - 21, 'F')
    return g


for cx_, ph in ((2, 0), (61, 3)):
    fr = [candle(cx_, k, ph) for k in range(FRAMES)]
    add(anim_sprite(fr, {"B": "#C9A040", "b": "#9A7A2A", "c": "#F2E8D2", "C": "#CFC2A6", "k": "#3A2A1A",
                         "y": "#FFE27A", "Y": "#FFB030", "f": "#FFC848", "F": "#FF8A2A"}), 'deco')
    add({"type": "effect", "effect": "flicker", "x": cx_ - 7, "y": TABLE - 27, "w": 16, "h": 14,
         "radius": 7, "intensity": 0.35, "speed": 3, "colors": ["#FFB060"]}, 'light')

# A garland of autumn leaves and acorns lying along the table's front edge.
garland = Grid()
for x in range(64):
    top = TABLE + 2 + (1 if noise(x, 0, 11) < 0.35 else 0)
    bot = TABLE + 4 + (1 if noise(x, 1, 11) < 0.3 else 0)
    for y in range(top, bot + 1):
        garland.set(x, y, 'd' if noise(x, y, 13) < 0.5 else 'r')
LEAF = [".L.", "LlL", ".s."]
for i, x in enumerate(range(1, 62, 5)):
    c = 'oyo'[i % 3] if i % 4 != 3 else 'k'
    leaf = [r.replace('L', c).replace('l', c.upper()) for r in LEAF]
    garland.blit(leaf, x, TABLE + 2 + (i % 2))
for x in (8, 29, 50):
    garland.blit(["AA", "nN"], x + 2, TABLE + 2)
add(sprite(garland, {"d": "#4A1A14", "r": "#6E2A18", "o": "#C8561E", "O": "#E07A2A", "y": "#D99A34",
                     "Y": "#F0BE50", "k": "#9A2A1A", "K": "#B83A24", "s": "#3A2010",
                     "A": "#4A3018", "n": "#8A5A28", "N": "#A87236"}), 'deco')

scene = {
    "schema": "pixoo-scene/v1",
    "name": NAME,
    "background": "#2A181A",
    "frames": FRAMES,
    "speed_ms": 110,
    "layers": layers,
    "device_text": [
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": "#FFE8C8"},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": "#E0A040"},
    ],
}

path_ = os.path.join(OUT, 'scene.json')
write(path_, scene)
print(run_check(path_)[1])
for p in verify(scene, roles):
    print('VERIFY:', p)
previews(path_, OUT)
