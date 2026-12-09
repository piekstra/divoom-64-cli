import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, grad, add_rgb, twinkle, fit_palette, hexc, mix, cloud)  # noqa: E402

b = NightBuilder('moonlit-sea')
SKY = ("#050C22", "#26406A")
HORIZON = 36
MX, MY, MR = 58, 9, 4.6

# ---- a faint halo around the moon, kept out of the calm zone
halo = {}
for y in range(0, 20):
    for x in range(53, 64):
        d = math.hypot(x - MX, y - MY)
        if MR - 0.5 < d < MR + 4.5:
            v = math.exp(-((d - MR) / 2.2) ** 2) * 0.9
            if v > 0.12:
                halo[(x, y)] = add_rgb(grad(*SKY, y), [v * 26, v * 34, v * 46])
b.add(color_sprite(halo), 'bg')

# ---- the full moon: soft grey seas on a pale disc, brightest on its upper right
moon = Grid()
moon.ellipse(MX, MY, MR, MR, 'm')
for (x, y) in moon.lit():
    if moon.get(x + 1, y - 1) == '.' and (x > MX or y < MY):
        moon.set(x, y, 'M')
for (x, y) in [(56, 7), (57, 7), (56, 8), (59, 11), (60, 11), (58, 12), (55, 10), (60, 8)]:
    moon.set(x, y, 's')
b.add(sprite(moon, {"m": "#EDE8D2", "M": "#FFFBEA", "s": "#C9C3AE"}), 'deco')

# ---- stars over the headland and low in the sky
STARS = [(3, 3, 0.0, 0.5), (8, 7, 0.4, 0.4), (2, 11, 0.75, 0.5), (9, 14, 0.2, 0.4), (54, 21, 0.6, 0.4),
         (61, 23, 0.3, 0.5), (16, 30, 0.85, 0.4), (33, 27, 0.1, 0.5), (24, 33, 0.5, 0.4), (44, 29, 0.65, 0.4)]
ART_STARS = [(15, 5, 0.3, 0.5), (24, 2, 0.8, 0.4), (41, 6, 0.55, 0.5), (47, 12, 0.9, 0.4),
             (14, 14, 0.45, 0.5), (34, 22, 0.15, 0.4), (27, 24, 0.7, 0.5), (50, 24, 0.35, 0.4)]
STAR_LEGEND = {"a": "#3A4E78", "b": "#8EA2C8", "c": "#E6EEFF"}
b.add(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in STARS]), STAR_LEGEND), 'bg')
b.art(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in ART_STARS]), STAR_LEGEND), 'bg')

# the art version: a few small clouds, lit along their tops and the side toward the moon
art_clouds = Grid()
for (cx, by, w, h, k) in [(29, 14, 17, 5.5, 1), (23, 21, 10, 3.2, 2), (45, 21, 9, 3.0, 3)]:
    cloud(art_clouds, cx, by, w, h, k)
b.art(sprite(art_clouds, {"H": "#8496BC", "m": "#3C5078", "d": "#2A3C60"}), 'bg')

# ---- the sea: darkest far out, a little lighter near the shore, faint swell lines
sea = {}
for y in range(HORIZON, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    base = mix('#16294C', '#0B1832', t ** 0.6)
    for x in range(64):
        c = base
        if (y - HORIZON) % 3 == 1 and smooth(x + y * 7, y, 4) > 0.62:
            c = mix(base, '#2A4068', 0.6)
        sea[(x, y)] = c
for x in range(64):
    sea[(x, HORIZON)] = '#30487A'
b.add(color_sprite(sea), 'bg')

# ---- the moon path: a steady dim column, with glints that brighten and fade on the swell
def half_width(y):
    return 1.0 + (y - HORIZON) * 0.24


base_path = Grid()
for y in range(HORIZON + 1, 64):
    hw = half_width(y)
    for x in range(64):
        d = abs(x - MX) / hw
        if d < 1.0 and smooth(x * 2.3 + y * 5.1, 3, 2.2) < 0.75 - 0.25 * d:
            base_path.set(x, y, 'a' if d > 0.45 or y > 52 else 'A')
b.add(sprite(base_path, {"a": "#24406C", "A": "#3A5684"}), 'bg')

rnd = random.Random(4)
DASHES = []
for y in range(HORIZON + 1, 64):
    hw = half_width(y)
    n = 1 + (y - HORIZON) // 9
    for i in range(n):
        off = rnd.gauss(0, hw * 0.5)
        ln = rnd.choice([1, 2, 2, 3])
        DASHES.append((MX + off, y, ln, (i * 0.37 + y * 0.29) % 1.0, min(1.0, abs(off) / (hw + 0.1)), rnd.choice([-1, 1])))


def path(g, k, u):
    for (x, y, ln, ph, far, dirn) in DASHES:
        p = (u + ph) % 1.0
        v = math.sin(math.pi * p) ** 2
        v *= 1.0 - 0.5 * far
        v *= 1.0 - 0.35 * (y - HORIZON) / 27
        if v < 0.22:
            continue
        ch = 'c' if v > 0.7 else 'b' if v > 0.45 else 'a'
        x0 = int(round(x + dirn * (p - 0.5) * 1.6))
        for i in range(ln):
            if g.get(x0 + i, y) in '.ab':
                g.set(x0 + i, y, ch if i == 0 else 'b' if ch == 'c' else 'a')


b.add(anim_sprite(frames_of(path), {"a": "#4E6894", "b": "#9AAAC4", "c": "#EEE6C8"}), 'bg')

# ---- the headland: a dark rocky point on the left, moonlit on its seaward faces
def ridge_top(x):
    if x <= 4:
        return 17 + (1 if x in (0, 3) else 0)
    if x <= 11:
        return 18 + (x - 4) * 0.55
    return 26 + (x - 12) * 0.66 + (1 if x in (15, 16, 21) else 0)


def shore_x(y):
    return 27 - (y - HORIZON) * 0.32 + 1.0 * math.sin(y * 0.6)


head = Grid()
for x in range(0, 30):
    top = int(round(ridge_top(x)))
    for y in range(top, 64):
        if y >= HORIZON and x > shore_x(y):
            continue
        head.set(x, y, 'r')
# a sea stack standing off the point
for y in range(30, 39):
    xs = range(31, 33) if y == 30 else range(30, 34) if y > 35 else range(30, 33)
    for x in xs:
        head.set(x, y, 'r')
cells = head.lit()
for (x, y) in cells:
    if head.get(x, y - 1) == '.':
        head.set(x, y, 'L')                         # rim along the skyline
    elif head.get(x + 1, y) == '.':
        head.set(x, y, 'l')                         # the seaward face
# strata: a few long ledges stepping down toward the sea
for (x0, y0, x1) in [(1, 24, 9), (6, 31, 16), (2, 38, 12), (10, 44, 20), (3, 50, 13), (12, 56, 20)]:
    for x in range(x0, x1 + 1):
        y = y0 + (x - x0) // 3
        if head.get(x, y) == 'r':
            head.set(x, y, 'l')
        if head.get(x, y + 1) == 'r' and x % 2 == 0:
            head.set(x, y + 1, 'k')
# the cliff step at the edge of the calm band
for y in range(19, 27):
    if head.get(11, y) == 'r':
        head.set(11, y, 'l')
b.add(sprite(head, {"r": "#0E1628", "k": "#080E1C", "l": "#24324E", "L": "#46587C"}), 'deco')


# ---- surf breaking softly along the headland's foot
def surf(g, k, u):
    for y in list(range(HORIZON + 2, 64, 3)) + [37, 39]:
        sx = int(round(shore_x(y))) if y > 36 else 33
        if y in (37, 39):
            sx = 32
        while head.get(sx, y) == '.' and sx > 0:
            sx -= 1
        p = (u + noise(y, 0, 17)) % 1.0
        reach = 0.5 - 0.5 * math.cos(2 * math.pi * p)
        if reach < 0.3:
            continue
        g.set(sx + 2, y, 'f' if reach > 0.75 else 'F')
        if reach > 0.75:
            g.set(sx + 3, y, 'F')


b.add(anim_sprite(frames_of(surf), {"f": "#C8D4E8", "F": "#5A7098"}), "bg")

# ---- the sailboat: a dark silhouette in the moon path, rocking gently on the swell
WL = 47
BOAT = ["....k....",
        "...kk....",
        "..kkk....",
        ".kkkkk...",
        "..kkkk.k.",
        ".kkkkk.kk",
        "kkkkkkkkk",
        ".kkkkkkk.",
        "..kkkkk.."]
BOAT = ["....r......",
        "....kr.....",
        "...kkr.....",
        "...kkkr....",
        "..kkkkr..r.",
        "..kkkkkr.kr",
        ".kkkkkkr.kr",
        "....k....kk",
        "hhhhhhhhhhh",
        ".kkkkkkkkk."]


def boat(g, k, u):
    bob = [0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0][k]
    x0, y0 = 50, WL - len(BOAT) + 1 + bob
    for ry, row in enumerate(BOAT):
        y = y0 + ry
        if y > WL:
            continue                      # what dips below the waterline is hidden
        for rx, c in enumerate(row):
            if c != '.':
                g.set(x0 + rx, y, c)
    # a glint of wake at each end of the hull
    g.set(x0 - 1, WL, 'w')
    g.set(x0 + len(BOAT[0]), WL, 'w')


b.add(anim_sprite(frames_of(boat), {"k": "#070B18", "r": "#4A5C82", "h": "#2A3858", "w": "#6E82A8"}), 'anim')

b.finish({"gradient": list(SKY)}, ("#F6F2E0", "#A9C6EC"),
         {"title": "Moonlit Sea", "category": "nature",
          "description": "A full moon lays a shimmering path across dark water past a rocky headland, where a little sailboat rocks. #moon #sea #pixelart"},
         speed_ms=180)
