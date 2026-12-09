import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Grid, art, sprite, grid_sprite, clock_text, write, DESIGNS  # noqa: E402

OUT = os.path.join(DESIGNS, 'valentines', 'scene.json')
N = 16
TABLE = 53                      # the tabletop row; things stand on it (bottom row 52)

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


BG = {"gradient": ["#240A12", "#3C1520"]}

# ---- paper hearts hanging on threads in the top corners, clear of the clock
HEART = art("""
hh.hh
hHhhh
hhhhh
.hhh.
..h..
""")
SMALL_HEART = art("""
h.h
hhh
.h.
""")


def hanging(x_thread, drop, rows, color, light):
    w = len(rows[0])
    return [
        {"type": "line", "from": [x_thread, 0], "to": [x_thread, drop - 1], "color": "#6E4048"},
        sprite(x_thread - w // 2, drop, rows, {"h": color, "H": light}),
    ]


for x, drop, rows, c, l in [
    (3, 6, HEART, "#D8344E", "#FF8A9A"),
    (8, 12, SMALL_HEART, "#E9A0AC", "#FFFFFF"),
    (55, 12, SMALL_HEART, "#E9A0AC", "#FFFFFF"),
    (60, 6, HEART, "#D8344E", "#FF8A9A"),
]:
    for layer in hanging(x, drop, rows, c, l):
        add(layer, 'obj', f'heart{x}')

# ---- the table
add({"type": "rect", "x": 0, "y": TABLE, "w": 64, "h": 1, "color": "#8A5236"}, 'obj', 'table')
add({"type": "rect", "x": 0, "y": TABLE + 1, "w": 64, "h": 10, "color": "#4A2418"}, 'obj', 'table')
for y, x0, x1 in [(TABLE + 3, 0, 63), (TABLE + 6, 0, 63), (TABLE + 9, 0, 63)]:
    add({"type": "line", "from": [x0, y], "to": [x1, y], "color": "#3E1D14"}, 'obj', 'table')
# a linen runner lying along the tabletop, draping over the front with a scalloped hem
run = Grid(64, 64)
RX0, RX1 = 15, 48
run.rect(RX0, TABLE, RX1, TABLE + 5, 'c')
for x in range(RX0, RX1 + 1):
    run.put(x, TABLE, 'C')                       # the top, catching the candlelight
    run.put(x, TABLE + 1, 's')                   # the fold over the table edge
    if (x - RX0) % 3 != 1:
        run.put(x, TABLE + 6, 'L')               # scallops
    run.put(x, TABLE + 4, 'p' if (x - RX0) % 2 == 0 else 'c')   # a stitched band

add(grid_sprite(run, {"c": "#A8485C", "C": "#C46A7A", "s": "#7E3044", "p": "#E6D2BE", "L": "#E6D2BE", "h": "#C8203C"}),
    'obj', 'table')

# ---- the bud vase with three roses
g = Grid(64, 64)
VASE = art("""
.g.g.
.gvg.
.gvg.
gvvvg
GvvvG
Gvvvg
gvvvg
.ggg.
""")
VX = 30                                   # vase columns 30-34, centre 32
g.stamp(VX, TABLE - len(VASE), VASE)
neck_top = TABLE - len(VASE)              # row 45
# stems from the neck to each head
def stem(points):
    for (x, y) in points:
        g.put(x, y, 's')
stem([(32, y) for y in range(33, neck_top + 1)])                         # middle
stem([(31, 44), (30, 43), (29, 42), (28, 41), (28, 40), (27, 39), (27, 38)])  # left
stem([(33, 44), (34, 43), (35, 42), (36, 41), (36, 40), (37, 39)])            # right
# leaves
g.stamp(33, 39, ["LL"])
g.stamp(30, 41, ["l"])
g.stamp(25, 40, ["Ll"])
g.stamp(37, 41, ["lL"])
ROSE = art("""
.rRr.
rRdRr
rdRrr
.rrr.
.LsL.
""")
g.stamp(30, 28, ROSE)                    # middle, highest
g.stamp(25, 33, ROSE)                    # left
g.stamp(35, 34, ROSE)                    # right
ROSE_LEGEND = {
    "g": "#B4C6D4", "G": "#E4F0F6", "v": "#5A7490",
    "s": "#3C6A34", "l": "#4E8A44", "L": "#2E5A2C",
    "R": "#F0405C", "r": "#B8142E", "d": "#6E0A1E",
}
add(grid_sprite(g, ROSE_LEGEND), 'obj', 'roses')

# ---- a love letter leaning on the table, left of the vase
LETTER = art("""
eeeeeeeee
eEeeeeeEe
eeEeeeEee
eeeEhEeee
eeeehhhee
eeeeeheee
""")
add(sprite(18, TABLE - len(LETTER), LETTER, {"e": "#F2E4D4", "E": "#C4A890", "h": "#C8203C"}),
    'obj', 'letter')

# ---- two glasses of red wine, right of the vase
GLASS = art("""
g...g
g...g
gwwwg
gwWwg
.gwg.
..g..
..g..
.ggg.
""")
for x in (38, 44):
    add(sprite(x, TABLE - len(GLASS), GLASS, {"g": "#C4D2DC", "w": "#7A0E24", "W": "#B02A40"}),
        'obj', f'glass{x}')

# ---- two taper candles in brass holders, flames flickering
CANDLE = art("""
.k.
www
wwW
wwW
wwW
wwW
wwW
wwW
wwW
bBb
BBBBB
""")
FLAMES = [
    art(".y.\nyoy\nyOy\n.o."),
    art(".y.\nyoy\noOy\n.o."),
    art("..y\n.oy\nyOy\n.o."),
    art(".y.\nyoy\nyOo\n.o."),
    art("...\n.y.\nyOy\n.o."),
    art("y..\nyo.\nyOy\n.o."),
]
C_LEGEND = {"w": "#F2E8D6", "W": "#CDBB9C", "k": "#2A1210", "b": "#8A6A30", "B": "#C9A050"}
F_LEGEND = {"y": "#FFD772", "o": "#FFA436", "O": "#FFF6D8"}
for cx, seq in [(6, [0, 0, 1, 0, 3, 0, 0, 2, 0, 0, 1, 4, 0, 0, 3, 5]),
                (57, [0, 3, 0, 0, 2, 0, 1, 0, 0, 4, 0, 3, 0, 5, 0, 1])]:
    top = TABLE - len(CANDLE)
    # the holder is 5 wide, the taper 3, centred on cx
    rows = [r if len(r) == 5 else '.' + r + '.' for r in CANDLE]
    add(sprite(cx - 2, top, rows, C_LEGEND), 'anim', f'candle{cx}')
    poses = [FLAMES[i] for i in seq]
    add(sprite(cx - 1, top - 4, poses[0], F_LEGEND, poses=poses[1:]), 'anim', f'candle{cx}')
    add({"type": "effect", "effect": "flicker", "x": cx - 9, "y": top - 12, "w": 19, "h": 19,
         "radius": 9, "intensity": 0.18, "colors": ["#FF9A50"], "speed": 3}, 'ignore')

meta['rests_on'] = {'candle6': ['table'], 'candle57': ['table']}
scene = {
    "schema": "pixoo-scene/v1",
    "name": "valentines",
    "background": BG,
    "frames": N,
    "speed_ms": 110,
    "layers": layers,
    "device_text": clock_text("#FFE2DC", "#D98A98"),
}
write(OUT, scene, meta)
print('layers', len(layers))
