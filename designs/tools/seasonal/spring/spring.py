import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import G, sprite, sprite_from, clock_text, write, hash01  # noqa: E402

L = []  # (label, layer)
def add(label, layer):
    L.append((label, layer))

GROUND = 54
SKY_TOP, SKY_BOTTOM = "#1F2556", "#C27C9C"

# distant hills, standing on the meadow
hills = G(64, 64)
for x in range(64):
    top = 45.5 + 2.0 * math.sin(x / 8.0 + 0.4) + 1.0 * math.sin(x / 3.7 + 2.0)
    for y in range(int(round(top)), GROUND):
        hills.set(x, y, "h" if y > top + 1 else "H")
add("hills", sprite_from(hills, {"h": "#2A4743", "H": "#36574F"}))

add("meadow", {"type": "rect", "x": 0, "y": GROUND, "w": 64, "h": 64 - GROUND, "color": "#3C6A35"})
grass = G(64, 64)
for x in range(64):
    grass.set(x, GROUND, "l" if hash01(x, 1) < 0.5 else ".")
    for y in range(GROUND + 1, 64):
        if hash01(x, y) < 0.12:
            grass.set(x, y, "d")
add("grass", sprite_from(grass, {"d": "#30592B", "l": "#4C8040"}))

# cherry tree, left: trunk, limbs, then bloom clusters back to front
tree = G(64, 64)
for y in range(38, GROUND):
    w = 3 if y > 47 else 2
    tree.rect(12, y, w, 1, "b")
tree.rect(10, GROUND - 1, 7, 1, "b")
tree.set(11, GROUND - 2, "b"); tree.set(15, GROUND - 2, "b")
tree.line(13, 40, 6, 33, "b")
tree.line(13, 39, 22, 31, "b")
tree.line(14, 41, 27, 37, "b")
clusters = [
    (5, 35, 5.0), (15, 30.5, 5.0), (24, 32, 5.0), (29, 38, 4.0),
    (9, 41, 4.5), (20, 39, 5.0), (1, 41, 3.5), (10, 32, 4.0),
]
for cx, cy, r in clusters:
    for yy in range(int(cy - r - 1), int(cy + r + 2)):
        for xx in range(int(cx - r - 1), int(cx + r + 2)):
            if (xx - cx) ** 2 + (yy - cy) ** 2 > r * r + 0.3:
                continue
            nx, ny = (xx - cx) / r, (yy - cy) / r
            light = -(0.55 * nx + 0.85 * ny)
            tree.set(xx, yy, "l" if light > 0.5 else ("d" if light < -0.45 else "p"))
    tree.set(cx - r * 0.35, cy - r * 0.55, "w")
# light down the trunk's left side
for y in range(43, GROUND - 1):
    tree.set(12, y, "B")
# petals fallen on the grass under the tree
for (x, y) in [(4, 55), (7, 56), (18, 55), (21, 56), (2, 57), (16, 57), (9, 55)]:
    tree.set(x, y, "p" if (x + y) % 2 else "l")
add("tree", sprite_from(tree, {"b": "#4A2C2A", "B": "#6B4238", "p": "#F09AC0", "l": "#FFC2DA", "d": "#C25A8B", "w": "#FFF0F6"}))

# stone garden lantern, right, glowing
lantern = [
    "....rr....",
    "..rrrrrr..",
    "rrrrrrrrrr",
    "..ssssss..",
    "..sYYYYs..",
    "..sYyyYs..",
    "..sYYYYs..",
    "..ssssss..",
    ".ssssssss.",
    "....ss....",
    "....ss....",
    "....ss....",
    "...ssss...",
    "..ssssss..",
]
lx, ly = 50, GROUND - len(lantern)
add("lantern-glow", {"type": "effect", "effect": "flicker", "x": lx - 6, "y": ly - 4, "w": 22, "h": 22,
                     "radius": 10, "intensity": 0.22, "colors": ["#FFB060"]})
add("lantern", sprite(lx, ly, lantern, {"r": "#5E6470", "s": "#8A8F99", "Y": "#FFC36B", "y": "#FFF0B8"}))

# tulips along the front, standing in the meadow
tulip = ["c.c", "ccc", "ccc", ".g.", "lg.", ".gl", ".g."]
tul = G(64, 64)
spots = [(3, 1, "Y"), (7, 0, "P"), (20, 0, "R"), (25, 1, "Y"), (30, 0, "P"), (35, 1, "R"), (40, 0, "Y"), (45, 1, "P"), (58, 0, "R")]
for x, dy, c in spots:
    for ry, row in enumerate(tulip):
        for rx, ch in enumerate(row):
            if ch != ".":
                tul.set(x + rx, 57 + dy + ry, c if ch == "c" else ch)
add("tulips", sprite_from(tul, {"R": "#E8434F", "Y": "#F5C84C", "P": "#E58BC6", "g": "#25501F", "l": "#3F7A30"}))

# crescent moon top right, stars in the corners
moon = G(64, 64)
moon.disc(57, 6, 4, "m")
for yy in range(0, 14):
    for xx in range(50, 64):
        if (xx - 59.3) ** 2 + (yy - 4.6) ** 2 <= 14.5:
            moon.set(xx, yy, ".")
add("moon", sprite_from(moon, {"m": "#FFF0D0"}))
add("stars-left", {"type": "effect", "effect": "stars", "x": 2, "y": 1, "w": 10, "h": 18, "count": 4, "seed": 5,
                   "colors": ["#FFF4E0", "#E8D8FF"]})
add("stars-right", {"type": "effect", "effect": "stars", "x": 49, "y": 13, "w": 13, "h": 10, "count": 2, "seed": 9,
                    "colors": ["#FFF4E0"]})

# petals drifting off the tree toward the lantern
add("petals", {"type": "effect", "effect": "snow", "x": 36, "y": 28, "w": 10, "h": 13, "count": 7, "seed": 21,
               "colors": ["#FFC2DA", "#F09AC0", "#FFF0F6"]})

scene = {
    "schema": "pixoo-scene/v1", "name": "spring",
    "background": {"gradient": [SKY_TOP, SKY_BOTTOM]},
    "frames": 16, "speed_ms": 110,
    "layers": [l for _, l in L],
    "device_text": clock_text("#FFF4F7", "#F2A7C3"),
}
write("spring", scene, {"labels": [k for k, _ in L], "glow": ["lantern-glow"],
                        "allow": []})
