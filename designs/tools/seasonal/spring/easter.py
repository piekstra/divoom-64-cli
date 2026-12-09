import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import G, sprite, sprite_from, clock_text, write, hash01, mirror  # noqa: E402

L = []
def add(label, layer):
    L.append((label, layer))

GROUND = 56
SKY = ["#2B3A7A", "#E8A98C"]
N = 16

PALE = {"P": "#F6A6C4", "B": "#8CC6F2", "Y": "#F6DC72", "V": "#C3A3F0", "M": "#94DEB0"}
DEEP = {"p": "#D9608F", "b": "#4A8FD0", "y": "#E0A93A", "v": "#8C66D0", "m": "#3FAE72", "w": "#FFF8EC"}

# a faint warm light low in the sky, behind everything
add("dawn-glow", {"type": "effect", "effect": "flicker", "x": 8, "y": 30, "w": 48, "h": 44, "radius": 22,
                  "intensity": 0.22, "speed": 1, "colors": ["#FFC890"]})

# soft hills and meadow
hills = G(64, 64)
for x in range(64):
    top = 48.5 + 2.0 * math.sin(x / 9.0 + 2.2) + 0.7 * math.sin(x / 3.4)
    for y in range(int(round(top)), GROUND):
        hills.set(x, y, "H" if y <= top + 0.6 else "h")
add("hills", sprite_from(hills, {"h": "#4E8350", "H": "#66996A"}))
add("meadow", {"type": "rect", "x": 0, "y": GROUND, "w": 64, "h": 64 - GROUND, "color": "#5C984A"})
tex = G(64, 64)
for x in range(64):
    tex.set(x, GROUND, "l" if hash01(x, 9) < 0.5 else ".")
    for y in range(GROUND + 1, 64):
        if hash01(x, y, 4) < 0.1:
            tex.set(x, y, "d")
add("meadow-tex", sprite_from(tex, {"d": "#4E8840", "l": "#74B260"}))

# --- the basket -----------------------------------------------------------
EGG = [
    "..xxx..",
    ".xxxxx.",
    ".xxxxx.",
    "xxxxxxx",
    "xxxxxxx",
    "xxxxxxx",
    "xxxxxxx",
    ".xxxxx.",
    "..xxx..",
]
def painted(base, deep, motif):
    rows = []
    for y, r in enumerate(EGG):
        s = ""
        for x, ch in enumerate(r):
            if ch == ".":
                s += "."
                continue
            c = base
            if motif == "zigzag" and y in (3, 4) and (x + y) % 2 == 0:
                c = deep
            elif motif == "stripes" and y in (2, 5):
                c = deep
            elif motif == "dots" and (x, y) in ((2, 2), (4, 4), (1, 5), (5, 6), (3, 7), (4, 1)):
                c = deep
            elif motif == "band" and y == 4:
                c = "w"
            elif motif == "band" and y in (3, 5):
                c = deep
            if (x, y) in ((2, 1), (1, 2)) and c == base:
                c = "w"     # a shine on the upper left
            s += c
        rows.append(s)
    return rows

BX0, BX1 = 16, 47          # rim span
RIM = 45
bask = G(64, 64)
# straw first, then eggs nestled in it, then the basket front
for x in range(BX0 + 1, BX1):
    h = 1 + int(hash01(x, 2) * 2.2)
    for y in range(RIM - h, RIM):
        bask.set(x, y, "g" if (x + y) % 3 else "G")
for (ex, ey, base, deep, motif) in [
    (18, RIM - 7, "M", "m", "dots"),
    (24, RIM - 9, "P", "p", "zigzag"),
    (31, RIM - 8, "Y", "y", "band"),
    (37, RIM - 10, "B", "b", "stripes"),
    (42, RIM - 6, "V", "v", "zigzag"),
]:
    bask.stamp(ex, ey, painted(base, deep, motif))
# handle, behind the eggs: drawn only where nothing is yet
HCX, HTOP = (BX0 + BX1) / 2, 27
for k in range(0, 121):
    a = math.pi * k / 120
    x = HCX + (BX1 - BX0) / 2 * 0.86 * math.cos(a)
    y = RIM - 1 - (RIM - 1 - HTOP) * math.sin(a)
    for dx in (0, 1):
        if bask.get(round(x) + dx, round(y)) == ".":
            bask.set(round(x) + dx, round(y), "h")
# a ribbon bow at the top of the handle
bask.stamp(round(HCX) - 3, HTOP - 1, ["rr.rr", "rrRrr", "r.r.r"])
# body: a woven tub, wider at the rim
for y in range(RIM, GROUND + 1):
    t = (y - RIM) / (GROUND - RIM)
    inset = round(3 * t)
    for x in range(BX0 + inset, BX1 + 1 - inset):
        if y == RIM or y == RIM + 1:
            ch = "R" if y == RIM else "q"
        elif x in (BX0 + inset, BX1 - inset):
            ch = "k"
        else:
            ch = "a" if ((x // 3) + (y // 2)) % 2 else "c"
            if x % 3 == 0:
                ch = "k"
        bask.set(x, y, ch)
add("basket", sprite_from(bask, {**PALE, **DEEP, "g": "#9AD27A", "G": "#6FB25A", "h": "#B07A42",
                                 "r": "#F07AA8", "R": "#D9A86A", "q": "#B88046", "a": "#C8935A",
                                 "c": "#A6723E", "k": "#7A5030"}))

# --- tulips at both sides -------------------------------------------------
def tulip(g, x, h, col):
    top = GROUND + 2 - h
    for y in range(top + 3, GROUND + 3):
        g.set(x + 1, y, "s")
    g.stamp(x, top, [col + "." + col, col * 3, col * 3])
    g.set(x, top + 5, "s"); g.set(x + 2, top + 6, "s")
fl = G(64, 64)
for (x, h, c) in [(2, 13, "p"), (7, 11, "y"), (11, 14, "v"), (51, 12, "y"), (55, 15, "p"), (60, 11, "v")]:
    tulip(fl, x, h, c)
add("tulips", sprite_from(fl, {"p": "#EE6F9C", "y": "#F5CF4A", "v": "#A884E6", "s": "#3D7A33"}))

# --- painted eggs hanging in the top corners, swaying a pixel -----------
def hanging(side, phase):
    frames = []
    for f in range(N):
        g = G(16, 22)
        eggs = [(3, 8, "P", "p", "band", phase), (9, 3, "Y", "y", "stripes", None)]
        if side == "r":
            eggs = [(3, 8, "B", "b", "dots", phase), (9, 3, "V", "v", "band", None)]
        for (tx, drop, base, deep, motif, ph) in eggs:
            sway = 0 if ph is None else round(0.8 * math.sin(2 * math.pi * (f / N + ph)))
            g.line(tx, 0, tx + sway, drop - 1, "t")
            small = [".xx.", "xxxx", "xxxx", "xxxx", ".xx."]
            for ry, row in enumerate(small):
                for rx, ch in enumerate(row):
                    if ch == ".":
                        continue
                    c = base
                    if motif == "band" and ry == 2: c = deep
                    if motif == "stripes" and ry in (1, 3): c = deep
                    if motif == "dots" and (rx, ry) in ((1, 1), (2, 3)): c = deep
                    g.set(tx - 1 + sway + rx, drop + ry, c)
        frames.append(g.rows() if side == "l" else mirror(g.rows()))
    return frames
leg = {**PALE, **DEEP, "t": "#E8DCCB"}
lf, rf = hanging("l", 0.0), hanging("r", 0.4)
add("eggs-left", sprite(0, 0, lf[0], leg, poses=lf[1:]))
add("eggs-right", sprite(48, 0, rf[0], leg, poses=rf[1:]))

scene = {
    "schema": "pixoo-scene/v1", "name": "easter",
    "background": {"gradient": SKY},
    "frames": N, "speed_ms": 110,
    "layers": [l for _, l in L],
    "device_text": clock_text("#FFF8EA", "#FFE08A"),
}
write("easter", scene, {"labels": [k for k, _ in L], "glow": ["dawn-glow"]})
