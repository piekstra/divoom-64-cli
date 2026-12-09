import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, ridge, FRAMES
from places_kit import sky, ramp, mix, tri, cloud

b = Builder('sonoran-desert')
FLOOR = 41          # where the far mountains meet the desert flats

# Sunset sky: indigo overhead, through violet and rose to a gold horizon.
b.add(sky([(0, '#1C1B46'), (9, '#2F2660'), (18, '#57347A'), (26, '#93467E'), (32, '#D86A6A'),
           (37, '#F4955E'), (41, '#FFBE6E')], 0, FLOOR), 'bg')

# Art version only: the first stars, a young crescent moon above the sunset, and cloud streaks lit from below.
stars = Grid()
for x, y, c in [(17, 3, 'a'), (30, 7, 'b'), (40, 2, 'a'), (24, 12, 'b'), (51, 6, 'b'), (35, 14, 'b')]:
    stars.set(x, y, c)
stars.blit([".a.", "aSa", ".a."], 20, 6)
b.art(sprite(stars, {"a": "#9C90C8", "b": "#C8BEE6", "S": "#FFF6E0"}), 'deco')
moon = Grid()
for y in range(4, 16):
    for x in range(36, 52):
        if (x - 45) ** 2 + (y - 10) ** 2 <= 10.5 and (x - 46.6) ** 2 + (y - 8.9) ** 2 > 8.5:
            moon.set(x, y, 'm')
b.art(sprite(moon, {"m": "#FFE9B8"}), 'deco')
streaks = Grid()
for y, x0, x1 in [(21, 16, 29), (22, 13, 23), (24, 33, 50), (25, 40, 46), (19, 38, 47)]:
    streaks.hline(x0, x1, y, 'p')
    streaks.set(x0, y, 'q')
    streaks.set(x1, y, 'q')
b.art(sprite(streaks, {"p": "#D2728A", "q": "#A85A86"}), 'bg')

# The sun sinking behind the mountains on the right, with a soft glow.
b.add({"type": "circle", "x": 58, "y": 35, "r": 7, "color": "#FFC27A", "fill": True, "opacity": 0.18}, 'bg')
b.add({"type": "circle", "x": 58, "y": 35, "r": 5, "color": "#FFD08A", "fill": True, "opacity": 0.3}, 'bg')
b.add({"type": "circle", "x": 58, "y": 35, "r": 4, "color": "#FFD98C", "fill": True}, 'bg')
b.add({"type": "circle", "x": 58, "y": 35, "r": 3, "color": "#FFF1C4", "fill": True}, 'bg')

# Far purple ranges: a hazy back range and a nearer, darker one.
far = Grid()
for x in range(64):
    h = 35.5 - 3.2 * math.sin(x / 7.0 + 0.4) - 1.6 * math.sin(x / 2.9 + 1.0) - 4.0 * math.exp(-((x - 6) / 5.0) ** 2) + 4.0 * math.exp(-((x - 58) / 6.0) ** 2)
    for y in range(int(round(h)), FLOOR + 1):
        far.set(x, y, 'a')
b.add(sprite(far, {"a": "#A0679A"}), 'bg')
near = Grid()
for x in range(64):
    h = 38.5 - 1.8 * math.sin(x / 5.0 + 2.2) - 0.9 * math.sin(x / 2.1) - 2.5 * math.exp(-((x - 21) / 4.0) ** 2) + 1.5 * math.exp(-((x - 58) / 5.0) ** 2)
    for y in range(int(round(h)), FLOOR + 1):
        near.set(x, y, 'b' if y < h + 1.5 else 'c')
b.add(sprite(near, {"b": "#7C4C86", "c": "#6A4078"}), 'bg')

# Desert floor: dusky rose at the back, warm rust and shadow in front, speckled.
ground = Grid()
for y in range(FLOOR + 1, 64):
    t = (y - FLOOR) / (63 - FLOOR)
    for x in range(64):
        base = 'p' if t < 0.18 else 'q' if t < 0.45 else 'r' if t < 0.75 else 's'
        v = noise(x, y, 4)
        if v < 0.07:
            base = {'p': 'q', 'q': 'r', 'r': 's', 's': 'u'}[base]
        elif v > 0.95:
            base = {'p': 'o', 'q': 'p', 'r': 'q', 's': 'r'}[base]
        ground.set(x, y, base)
# Long shadows thrown left by the saguaros (sun low on the right).
for (bx, by, ln) in [(43, 56, 12), (34, 46, 6), (3, 61, 4)]:
    for i in range(ln):
        for d in (0, 1):
            x, y = bx - i, by - (1 if i > ln * 0.6 else 0) + d
            if ground.get(x, y) != '.':
                ground.set(x, y, 'u' if d == 0 or i < ln - 2 else 's')
# Creosote bushes scattered on the flats.
for (x, y) in [(14, 45), (29, 44), (51, 47), (16, 42), (38, 50), (60, 44), (10, 52)]:
    ground.blit([".mn.", "mmmn"], x, y - 1)
b.add(sprite(ground, {"o": "#C98A72", "p": "#AE6C66", "q": "#95564F", "r": "#7A443F", "s": "#633636",
                      "u": "#4E2B30", "m": "#4E4A35", "n": "#706840"}), 'bg')


# Heat shimmer: faint wavering streaks over the far flats.
def shimmer(g, k, u):
    for y, ph, amp in [(41, 0.0, 1), (43, 0.5, 1)]:
        for x in range(13, 52):
            v = math.sin(x * 0.55 + 2 * math.pi * (u + ph)) + 0.6 * math.sin(x * 1.3 - 2 * math.pi * u)
            if v > 1.05:
                g.set(x, y, 'h')


b.add(anim_sprite(frames_of(shimmer), {"h": "#FFC9A0"}, opacity=0.55), 'bg')

SAG = {"k": "#1E3328", "g": "#2E4A36", "G": "#426540", "r": "#B9844E", "R": "#E8AE6A"}


def saguaro(g, x, base, top, arms, w=4):
    """A columnar cactus: shadowed left, ribbed, rim-lit on the right where the sun is.
    arms: (side -1|1, elbow y, gap from trunk, height above the elbow)."""
    cols = {5: "kgGGr", 4: "kgGr", 3: "kGr"}[w]
    for y in range(top, base + 1):
        for i, c in enumerate(cols):
            if y == top and (i == 0 or i == w - 1):
                continue
            g.set(x + i, y, c)
        if w >= 4 and (y - top) % 4 == 2:
            g.set(x + 2, y, 'g')
    g.set(x + w - 1, top + 1, 'R')
    g.set(x + w - 2, top, 'R')
    for side, yj, gap, up in arms:
        ax = x + w + gap if side > 0 else x - gap - 3
        lo, hi = (x + w, ax + 2) if side > 0 else (ax, x - 1)
        for xx in range(lo, hi + 1):
            g.set(xx, yj, 'G' if side > 0 else 'g')
            outer = ax + 2 if side > 0 else ax
            if xx != outer:
                g.set(xx, yj + 1, 'k' if side < 0 else 'g')
        for yy in range(yj - up, yj + 1):
            for i, c in enumerate("kGr"):
                if yy == yj - up and i != 1:
                    continue
                g.set(ax + i, yy, c)
        g.set(ax + 2, yj - up + 1, 'R')
        g.set(ax + 1, yj - up, 'R')


# A big saguaro on the left, a mid one on the right, a small one far out on the flats.
cacti = Grid()
saguaro(cacti, 4, 61, 11, [(-1, 38, 1, 9), (1, 33, 1, 6)], w=5)
saguaro(cacti, 44, 56, 28, [(-1, 42, 1, 6), (1, 38, 1, 5)], w=4)
saguaro(cacti, 35, 46, 35, [(-1, 41, 1, 3)], w=3)
b.add(sprite(cacti, SAG), 'deco')

# Ocotillo: thin whips fanning up from a clump, tipped with red blooms.
oco = Grid()
OX, OY = 57, 61
for ang, ln, bend in [(64, 15, 0.8), (77, 17, 0.4), (89, 18, 0.0), (102, 16, -0.4), (116, 14, -0.8),
                      (53, 11, 1.0), (128, 11, -1.0)]:
    a = math.radians(ang)
    for s in range(ln + 1):
        f = s / ln
        xx = int(round(OX + math.cos(a) * s + bend * f * f * 2))
        yy = int(round(OY - math.sin(a) * s))
        oco.set(xx, yy, 'f' if s >= ln - 1 else 'F' if s == ln - 2 else 'w')
        if 4 < s < ln - 3 and (s + ang // 10) % 5 == 0:
            oco.set(xx + (1 if ang < 90 else -1), yy, 'l')
b.add(sprite(oco, {"w": "#4A3C36", "l": "#6E8A40", "f": "#F0603A", "F": "#B84030"}), 'deco')

# Boulders at the foot of the big saguaro and on the right, lit from the sunset side.
rocks = Grid()
from places_kit import boulder
boulder(rocks, 15, 61.5, 4.5, 3.2, k=1)
boulder(rocks, 20.5, 62.5, 2.6, 2.0, k=2)
boulder(rocks, 38, 61, 3.5, 2.4, k=3)
b.add(sprite(rocks, {"d": "#542E32", "m": "#80493F", "h": "#B26A50", "H": "#DE9466"}), 'deco')

# A jackrabbit sitting up on the sand, giving its ear a quick double twitch.
HARE = {"b": "#9C7A62", "B": "#C29C78", "d": "#6A5044", "w": "#E2C6A4", "x": "#4A3430", "p": "#D98C84",
        "e": "#1A1214", "n": "#B0706A", "f": "#7E6050"}
BODY = ["......bbBBB...",
        ".....bbBBeBB..",
        "....bbbBBBBBn.",
        "..dbbbbbbBww..",
        ".dbbbbbbbBw...",
        "wdbbbbbbbBw...",
        "xdbbbbbbbBw...",
        ".dbbbbbbbbw...",
        "..dddwwwwww..."]
UP = ["....xx..xx....",
      "....bp..fb....",
      ".....bp.fb....",
      ".....bp.fb....",
      "......bpfb....",
      "......bpfb....",
      ".......bbf...."]
FLICK = ["..xx.....xx...",
         "...bp...fb....",
         "....bp..fb....",
         ".....bp.fb....",
         "......bpfb....",
         "......bpfb....",
         ".......bbf...."]
HX, HY = 19, 43


def hare(g, k, u):
    g.blit(FLICK if k in (9, 11) else UP, HX, HY)
    g.blit(BODY, HX, HY + 7)


b.add(anim_sprite(frames_of(hare), HARE), 'anim')

b.finish({"gradient": ["#1C1B46", "#FFBE6E"]}, ("#FFF0D8", "#FFCFA0"),
         {"title": "Sonoran Desert", "category": "nature",
          "description": "Saguaros stand tall against a Sonoran sunset while a jackrabbit twitches an ear. #desert #sunset #pixelart"},
         speed_ms=150)
