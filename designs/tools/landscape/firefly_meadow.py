import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, twinkle, fit_palette, hexc, mix, rgb)  # noqa: E402

b = NightBuilder('firefly-meadow')
TREES = 40          # the far tree line stands on this row
MEADOW = 41


# ---- the sky: deep indigo overhead, the last of the sunset glowing low behind the trees
def sky_col(y):
    stops = [(0, '#0C1332'), (22, '#262A5A'), (32, '#5A3E6A'), (41, '#B4706C')]
    for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
        if y <= y1:
            return mix(c0, c1, (y - y0) / (y1 - y0))
    return stops[-1][1]


sky = {(x, y): sky_col(y) for y in range(0, MEADOW + 1) for x in range(64)}
b.add(color_sprite(sky), 'bg', sky=True)

# a few early stars, high in the corners
STARS = [(3, 2, 0.1, 0.6), (9, 5, 0.6, 0.5), (55, 3, 0.35, 0.6), (61, 8, 0.8, 0.5), (58, 14, 0.2, 0.5)]
ART_STARS = [(18, 3, 0.4, 0.6), (30, 6, 0.9, 0.5), (41, 2, 0.15, 0.6), (48, 9, 0.65, 0.5), (24, 12, 0.3, 0.5)]
STAR_LEGEND = {"a": "#3A4070", "b": "#8E92C0", "c": "#E8E6FF"}
b.add(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in STARS]), STAR_LEGEND), 'bg')
b.art(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in ART_STARS]), STAR_LEGEND), 'bg')

# the art version: a thin crescent moon low in the glow
moon = Grid()
moon.ellipse(33, 15, 3.2, 3.2, 'm')
for (x, y) in list(moon.lit()):
    if (x - 34.4) ** 2 + (y - 14.2) ** 2 <= 3.0 ** 2:
        moon.set(x, y, '.')
b.art(sprite(moon, {"m": "#FFE9B8"}), 'deco')


# ---- the far tree line: rounded crowns in silhouette, rimmed by the afterglow
def canopy(g, blobs, k=0):
    cells = set()
    for cx, cy, r in blobs:
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if y < 26 and 12 <= x <= 52:
                    continue                      # the calm zone's column band stays sky
                if math.hypot(x - cx, (y - cy) * 1.1) <= r + 0.3 * (noise(x, y, k) - 0.3):
                    cells.add((x, y))
    for (x, y) in cells:
        g.set(x, y, 'm' if smooth(x * 1.0 + y * 3.7, k + 3, 4) < 0.45 else 'd')
    for (x, y) in cells:
        if (x, y - 1) not in cells:
            g.set(x, y, 'r')
    return cells


trees = Grid()
# low far trees across the middle
far_blobs = []
x = 13
while x < 54:
    r = 2.5 + noise(x, 1, 5) * 2.2
    far_blobs.append((x, TREES - r * 0.9, r))
    x += r * 1.3
canopy(trees, far_blobs, 1)
trees.rect(12, TREES - 2, 43, 3, 'm')
TREE = {"d": "#121828", "m": "#182032", "r": "#3A3450"}
b.add(sprite(trees, TREE), 'bg')
trees = Grid()
# a big oak in the left band
canopy(trees, [(5, 12, 5.2), (2, 17, 5), (7, 19, 4), (4, 24, 5.5), (9, 29, 3.6), (14, 32, 3.6), (1, 30, 4)], 7)
trees.rect(4, 30, 3, TREES - 30, 'd')
trees.set(3, TREES - 1, 'd')
trees.set(7, TREES - 1, 'd')
# a smaller tree on the right
canopy(trees, [(58, 20, 4.5), (62, 24, 4), (55, 26, 3.5), (59, 29, 4.5), (52, 32, 3)], 9)
trees.rect(58, 31, 2, TREES - 31, 'd')
b.add(sprite(trees, TREE), 'deco')

# ---- the meadow: darkening toward the viewer, flecked with pale flowers
meadow = {}
for y in range(MEADOW, 64):
    t = (y - MEADOW) / (63 - MEADOW)
    for x in range(64):
        c = mix('#2E3A3A', '#141E1C', t ** 0.8)
        v = noise(x, y, 41)
        if v < 0.10:
            c = mix(c, '#3E5446', 0.5)
        elif v > 0.95:
            c = mix(c, '#0E1614', 0.5)
        # a little clearing of short, smooth grass where the rabbit sits
        cl = ((x - 33) / 11) ** 2 + ((y - 52) / 4.5) ** 2
        if cl < 1:
            c = mix('#34463C', c, cl ** 2)
        meadow[(x, y)] = c
for (x, y) in [(15, 44), (21, 47), (44, 45), (50, 49), (26, 43), (39, 48), (12, 49), (56, 44), (47, 42)]:
    meadow[(x, y)] = '#C9B8DE' if (x + y) % 3 else '#E6D6A2'
fit_palette([meadow], 14, keep=('#C9B8DE', '#E6D6A2'))
b.add(color_sprite(meadow), 'bg')

# ---- the rabbit, nibbling in a little clearing
RAB = {"b": "#8C7866", "B": "#B49E88", "d": "#54443A", "w": "#E2D8CA", "k": "#140E0E", "e": "#B48080",
       "n": "#D49A98", "W": "#F2ECE2"}
BODY = ["....bbbbb...",
        "...Bbbbbbbb.",
        "...bbbbbbbbW",
        "...wbbbbbbbW",
        "...dd.dddd.."]
HEAD_UP = ["..BB..",
           "..Bed.",
           "...Bd.",
           "..BBb.",
           ".Bkbb.",
           "nbbbb.",
           ".wbb.."]
HEAD_DOWN = ["......",
             "...BB.",
             "...Bed",
             "..BBbd",
             ".Bkbb.",
             ".bbbb.",
             "nbbw..",
             ".w...."]
HEAD_CHEW = HEAD_DOWN[:6] + [".nbw..", ".w...."]
HEAD_TWITCH = ["......",
               ".BB...",
               "..Bed.",
               "..BBb.",
               ".Bkbb.",
               "nbbbb.",
               ".wbb.."]
RX, RY = 28, 46          # the rabbit's top-left; its feet rest on row RY + 7


def rabbit(g, k, u):
    if 4 <= k <= 11:
        head = HEAD_CHEW if k % 2 == 1 else HEAD_DOWN
        hx = RX - 1
    else:
        head = HEAD_TWITCH if k in (13, 14) else HEAD_UP
        hx = RX
    g.blit(BODY, RX, RY + 3)
    g.blit(head, hx, RY + 3 - 4 + (0 if head is HEAD_UP or head is HEAD_TWITCH else 0))


b.add(anim_sprite(frames_of(rabbit), RAB), 'anim')

# ---- tall grass in the foreground, swaying slowly, short in front of the rabbit
BLADES = []
for x in range(0, 64):
    if noise(x, 2, 51) < 0.42:
        continue
    near_rabbit = 23 <= x <= 42
    side = min(x, 63 - x)
    tall = 15 - side * 0.35 + noise(x, 3, 52) * 5
    h = 4 + noise(x, 4, 53) * 3 if near_rabbit else max(6, tall)
    BLADES.append((x, h, noise(x, 5, 54)))


def grass(g, k, u):
    for (x, h, r) in BLADES:
        lean = 1.4 * math.sin(2 * math.pi * (u - x / 48.0)) + (r - 0.5) * 1.5
        top = 63 - h
        n = int(h)
        for i in range(n + 1):
            t = i / max(n, 1)
            gx = int(round(x + lean * t * t))
            gy = int(round(63 - i))
            g.set(gx, gy, 'g' if t < 0.45 else 'G' if t < 0.85 else 'T')
        if r > 0.8 and h > 9:
            gx = int(round(x + lean))
            g.set(gx, int(round(top)) - 1, 's')


b.add(anim_sprite(frames_of(grass), {"g": "#102018", "G": "#1C3424", "T": "#3C5A3A", "s": "#8E8A5E"}), 'anim')

# ---- fireflies: each glows up, holds and fades at its own time, drifting a pixel
FLIES = [(22, 33, 0), (36, 29, 8), (44, 35, 11), (14, 40, 4), (30, 41, 13), (50, 40, 6), (21, 45, 10),
         (53, 44, 2), (62, 39, 15)]
RAMP = ['d', 'c', 'C', 'C', 'C', 'c', 'd']


def fireflies(g, k, u, flies=FLIES):
    for (x, y, ph) in flies:
        s = (k - ph) % FRAMES
        if s >= len(RAMP):
            continue
        ch = RAMP[s]
        yy = y - (1 if s >= 3 else 0)
        g.set(x, yy, ch)
        if ch in 'Cc':
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                g.set(x + dx, yy + dy, 'h' if ch == 'C' else 'H')


FLY = {"C": "#FFFCA8", "c": "#E2F070", "d": "#8A9A40", "h": "#8C9C3A", "H": "#505E2C"}
# every firefly, halo included, keeps a clear pixel from the trees, the grass and the rabbit
_solid = [set(trees.lit()) | set(gg.lit()) | set(rg.lit()) for gg, rg in zip(frames_of(grass), frames_of(rabbit))]
for (fx, fy, ph) in FLIES:
    for k in range(FRAMES):
        for (x, y) in frames_of(lambda g, k_, u: fireflies(g, k_, u, [(fx, fy, ph)]))[k].lit():
            assert not any((x + dx, y + dy) in _solid[k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)), (fx, fy)
b.add(anim_sprite(frames_of(fireflies), FLY), 'anim')
ART_FLIES = [(22, 18, 5), (40, 14, 12), (31, 23, 2), (46, 22, 10)]
b.art(anim_sprite(frames_of(lambda g, k, u: fireflies(g, k, u, ART_FLIES)), FLY), 'anim')

b.finish("#0C1332", ("#FFF3D8", "#DCEE8E"),
         {"title": "Firefly Meadow", "category": "nature",
          "description": "Fireflies glow on and off over a summer meadow at dusk while a rabbit nibbles in the tall grass. #fireflies #summer #pixelart"},
         speed_ms=180)
