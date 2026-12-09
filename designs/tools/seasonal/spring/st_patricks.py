import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import G, sprite, sprite_from, clock_text, write, hash01, mirror  # noqa: E402

L = []
def add(label, layer):
    L.append((label, layer))

FIELD = 49          # near field top row
SKY = ["#0F2738", "#5E9C86"]

# pot of gold, standing in the field; a glint walks over the coins
pot_rows = [
    "...oOoOo...",
    "..oOoOoOo..",
    ".oOoOoOoOo.",
    "kkkkkkkkkkk",
    ".kKkkkkkkk.",
    "kKkkkkkkkkk",
    "kKkkkkkkkkk",
    ".kkkkkkkkk.",
    "..kkkkkkk..",
    ".kk.....kk.",
]
PX, PY = 50, 50
COIN_TOP = PY

# far hills, standing on the field
far = G(64, 64)
for x in range(64):
    top = 42.5 + 1.8 * math.sin(x / 7.0 + 1.0) + 0.8 * math.sin(x / 3.1)
    for y in range(int(round(top)), FIELD):
        far.set(x, y, "f" if y > top + 0.6 else "F")
add("far-hills", sprite_from(far, {"f": "#1E4A3C", "F": "#285A47"}))

# near field
add("field", {"type": "rect", "x": 0, "y": FIELD, "w": 64, "h": 64 - FIELD, "color": "#2F7436"})
tex = G(64, 64)
for x in range(64):
    tex.set(x, FIELD, "l" if hash01(x, 5) < 0.55 else ".")
    for y in range(FIELD + 1, 64):
        if hash01(x, y, 2) < 0.1:
            tex.set(x, y, "d")
for (x, y) in [(22, 58), (46, 61), (1, 62), (18, 52), (44, 53), (25, 62), (58, 62)]:
    tex.set(x, y, "l"); tex.set(x - 1, y + 1, "l"); tex.set(x + 1, y + 1, "l")
add("field-tex", sprite_from(tex, {"d": "#28652F", "l": "#3F8A44"}))

# a soft rainbow: left foot behind the far hills, right foot into the coins
c, cy, rx, ry = 39.5, 50.0, 19.0, 21.0
bands = "ROYGBV"
rb = G(64, 64)
for y in range(64):
    for x in range(64):
        rho = math.hypot((x + 0.5 - c) / rx, (y + 0.5 - cy) / ry)
        k = math.floor((1 - rho) * rx)
        if 0 <= k < len(bands) and y <= (FIELD - 1 if x < c else COIN_TOP + 1):
            rb.set(x, y, bands[k])
add("rainbow", sprite_from(rb, {"R": "#D9524C", "O": "#E8914A", "Y": "#EBCB5A", "G": "#6CBF6A",
                                 "B": "#4F8FD0", "V": "#8268C0"}, opacity=0.75))

# cottage on the far edge of the field: whitewash, thatch, a warm window
cot = [
    "..cc..........",
    "..cc..........",
    "..ccttttttt...",
    ".ttttttttttTt.",
    "ttttttttttttTt",
    "tTtTtTtTtTtTtT",
    ".wwwwwwwwwwww.",
    ".wyywwwwwddww.",
    ".wyywwwwwddww.",
    ".wwwwwwwwddww.",
]
cx0, cy0 = 2, FIELD - len(cot)
add("window-glow", {"type": "effect", "effect": "flicker", "x": cx0 - 3, "y": cy0 + 4, "w": 10, "h": 10,
                    "radius": 5, "intensity": 0.3, "colors": ["#FFB45A"]})
add("cottage", sprite(cx0, cy0, cot, {"c": "#6B625C", "t": "#B98C45", "T": "#8C6630", "w": "#E6E0D0",
                                      "y": "#FFD27A", "d": "#B8352E"}))
# a wisp of smoke from the chimney: three puffs rising half a pixel a frame
SMOKE = ["#C9D1CD", "#A9B7B3", "#88A09C", "#6A8A87"]
chim_x, chim_top = cx0 + 2, cy0
wisp = []
for f in range(16):
    g = G(64, 64)
    for i in range(3):
        h = 2 + (4 * i + f // 2) % 12
        x = chim_x + round(1.2 * math.sin(h / 2.6))
        y = chim_top - h
        ch = "abcd"[min(3, (h - 2) // 3)]
        g.set(x, y, ch)
        if h < 9:
            g.set(x + 1, y, ch)
    wisp.append(g)
x0 = min(g.crop()[0] for g in wisp); y0 = min(g.crop()[1] for g in wisp)
x1 = max(g.crop()[0] + len(g.crop()[2][0]) for g in wisp); y1 = max(g.crop()[1] + len(g.crop()[2]) for g in wisp)
frames = [[ "".join(g.c[y][x0:x1]) for y in range(y0, y1)] for g in wisp]
add("smoke", sprite(x0, y0, frames[0], dict(zip("abcd", SMOKE)), poses=frames[1:]))

def glint(rows, x, y):
    r = [list(s) for s in rows]
    r[y][x] = "*"
    return ["".join(s) for s in r]
spots = [None, None, (4, 1), (4, 1), None, None, None, (7, 2), (7, 2), None, None, None, (2, 2), (2, 2), None, None]
poses = [glint(pot_rows, *s) if s else pot_rows for s in spots]
add("pot", sprite(PX, PY, poses[0], {"o": "#F2C443", "O": "#C98F27", "k": "#26262C", "K": "#4A4A56",
                                   "*": "#FFF8D8"}, poses=poses[1:]))

# shamrocks: three heart-shaped leaves, outlined so they stand out of the grass
HEART = [".h.h.", "hhhhh", "hhhhh", ".hhh.", "..h.."]
side = ["".join(HEART[c][i] for c in range(5)) for i in range(5)]
leaf = G(13, 13)
leaf.stamp(4, 0, HEART)
leaf.stamp(0, 4, side)
leaf.stamp(8, 4, [r[::-1] for r in side])
for (x, y) in [(6, 5), (5, 6), (7, 6)]:
    leaf.set(x, y, "h")
for (x, y) in [(6, 6), (6, 7), (6, 8), (7, 9), (7, 10), (8, 11)]:
    leaf.set(x, y, "s")
SHAM = leaf.rows()
def lit_top(rows):
    out = []
    for y, r in enumerate(rows):
        s = ""
        for x, ch in enumerate(r):
            above = rows[y - 1][x] if y > 0 else "."
            if ch == "h" and above == "." and x < 9:
                ch = "l"
            elif ch == "h" and y + 1 < len(rows) and rows[y + 1][x] == "." and x > 3:
                ch = "d"
            s += ch
        out.append(s)
    return out
sg = G(64, 64)
for (x, y, rows) in [(5, 51, lit_top(SHAM)), (29, 50, [r[::-1] for r in lit_top(SHAM)])]:
    sg.stamp(x, y, rows)
lit = {(x, y) for y in range(64) for x in range(64) if sg.get(x, y) not in (".", None)}
for (x, y) in list(lit):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (x + dx, y + dy) not in lit and sg.get(x + dx, y + dy) == ".":
            sg.set(x + dx, y + dy, "o")
add("shamrocks", sprite_from(sg, {"h": "#5CC657", "l": "#93E37E", "d": "#3A9A40", "s": "#2C7A30",
                                  "o": "#1A4A20"}))

# a few early stars high in the corners
add("stars-left", {"type": "effect", "effect": "stars", "x": 1, "y": 1, "w": 11, "h": 16, "count": 3, "seed": 3,
                   "colors": ["#F4FFE8"], "intensity": 0.75})
add("stars-right", {"type": "effect", "effect": "stars", "x": 52, "y": 1, "w": 11, "h": 16, "count": 3, "seed": 8,
                    "colors": ["#F4FFE8"], "intensity": 0.75})

scene = {
    "schema": "pixoo-scene/v1", "name": "st-patricks",
    "background": {"gradient": SKY},
    "frames": 16, "speed_ms": 110,
    "layers": [l for _, l in L],
    "device_text": clock_text("#F2FFE8", "#E9C35A"),
}
write("st-patricks", scene, {"labels": [k for k, _ in L], "glow": ["window-glow"],
                             "allow": [["pot", "rainbow"], ["pot", "far-hills"], ["pot", "field"],
                                       ["pot", "field-tex"]]})
