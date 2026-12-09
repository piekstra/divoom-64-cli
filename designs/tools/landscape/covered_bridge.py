import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done, canopy, ripple_rows)

SLUG = 'covered-bridge'
TOP, BOT = '#3B82C8', '#B4DDEE'
BG = {"gradient": [TOP, BOT]}
WATER_TOP = 42


def bank_l(y):
    return 15.5 - (y - WATER_TOP) * 0.45


def bank_r(y):
    return 50.5 + (y - WATER_TOP) * 0.40


b = Builder(SLUG)

# Soft far hills behind the bridge.
hills = Grid()
hp = Palette()
for x in range(64):
    top = int(round(33 + 1.8 * math.sin(x / 9.0 + 0.5) + 1.0 * math.sin(x / 4.1)))
    for y in range(top, WATER_TOP + 1):
        hp_c = lerp('#7EB496', '#5E9A78', (y - top) / 8.0)
        hills.set(x, y, hp(hp_c))
b.add(sprite(hills, hp.legend), 'bg')

# Art version: soft summer clouds drifting nowhere, behind the trees.
clouds = Grid()
for cx, cy, rx, ry in [(24, 10, 5, 2.4), (29, 8.5, 4.5, 3), (34, 10.5, 4, 2), (19, 11, 3, 1.4),
                       (43, 18, 3.5, 1.8), (47, 17, 3.5, 2.4), (51, 18.5, 3, 1.4)]:
    clouds.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in clouds.lit():
    if clouds.get(x, y + 1) == '.':
        clouds.set(x, y, 'k')
    elif clouds.get(x, y - 1) == '.' or clouds.get(x, y - 2) == '.' and x < 30:
        clouds.set(x, y, 'C')
b.art(sprite(clouds, {'c': '#E2EEF8', 'C': '#F6FAFE', 'k': '#BCD2E6'}), 'deco')

# Summer trees behind the bridge ends.
LEAF = {'k': '#173E20', 'd': '#24582A', 'm': '#357A32', 'o': '#4E9A3C', 'y': '#72B84A', 'h': '#A6D86A',
        't': '#3E2A1C', 'T': '#5A3E26'}
trees = Grid()
trees.rect(58, 30, 3, 14, 't')
trees.vline(60, 30, 43, 'T')
trees.rect(2, 26, 3, 12, 't')
canopy(trees, [(4, 8, 6), (8, 14, 5), (2, 16, 5), (6, 21, 5), (1, 24, 4), (9, 25, 3)], light=(0.6, -0.8))
canopy(trees, [(59, 9, 5), (55, 15, 4), (61, 17, 5), (57, 23, 5), (62, 27, 4), (55, 29, 3)],
       light=(-0.6, -0.8), k=3)
for y in range(0, 26):
    for x in range(12, 53):
        trees.set(x, y, '.')
b.add(sprite(trees, LEAF), 'deco')

# Art version: two swallows far off.
swallows = Grid()
for x, y in [(40, 13), (45, 11), (37, 16)]:
    swallows.blit(["s.s", ".s."], x - 1, y)
b.art(sprite(swallows, {'s': '#2A3A58'}), 'deco')

# Grassy banks sloping down to the stream on both sides.
banks = Grid()
bp = Palette()
for y in range(39, 64):
    for x in range(64):
        if bank_l(y) - 0.5 < x < bank_r(y) + 0.5 and y >= WATER_TOP:
            continue
        depth = (y - 39) / 25
        c = lerp('#6AAA48', '#3E7A30', depth)
        v = noise(x, y, 7)
        if v < 0.2:
            c = lerp(c, '#2E5E26', 0.5)
        elif v > 0.88:
            c = lerp(c, '#9ACC5C', 0.6)
        banks.set(x, y, bp(c))
b.add(sprite(banks, bp.legend), 'bg')


# The stream flows toward us from under the bridge: a few soft wavelets drift down, one period per loop.
def wave_cells(n, k, wmin, wmax):
    cells = set()
    for i in range(n):
        x = int(noise(i, 1, k) * 64)
        y = int(noise(i, 2, k) * 16)
        w = wmin + int(noise(i, 3, k) * (wmax - wmin + 1))
        for dx in range(w):
            cells.add(((x + dx) % 64, y))
    return cells


GLINT = wave_cells(34, 31, 2, 3)
SOFT = wave_cells(60, 47, 2, 5)


def stream(g, k, u):
    for y in range(WATER_TOP, 64):
        for x in range(64):
            if not bank_l(y) - 0.5 < x < bank_r(y) + 0.5:
                continue
            depth = (y - WATER_TOP) / (64 - WATER_TOP)
            c = 'a' if y < WATER_TOP + 3 else 'b' if depth < 0.3 else 'c' if depth < 0.65 else 'd'
            edge = min(x - bank_l(y), bank_r(y) - x)
            yy = (y - k) % 16
            if y >= WATER_TOP + 3:
                if (x, yy) in GLINT:
                    c = 'f' if depth > 0.55 and (x + yy) % 3 == 0 else 'e'
                elif (x, yy) in SOFT:
                    c = 'g'
            if edge < 1.0 and y > WATER_TOP + 1:
                c = 'g'
            g.set(x, y, c)


b.add(anim_sprite(frames_of(stream), {'a': '#1C4660', 'b': '#2A6A8C', 'c': '#30789C', 'd': '#3786A8',
                                      'g': '#4A9CBC', 'e': '#7CC0D4', 'f': '#B4E4EC'}), 'bg')

# The red covered bridge: the near portal face on the left, the long side running right.
BR = {'r': '#B0342A', 'R': '#C8483A', 'q': '#8A2420', 'Q': '#6A1A18', 'o': '#2A1612', 'O': '#3E2420',
      's': '#4A3E3C', 'S': '#685A54', 'z': '#2E2624', 'w': '#ECE4D2', 'W': '#BEB4A2', 'g': '#8A8E92',
      'G': '#A8ACB0', 'k': '#5E6266', 'K': '#44484C', 'y': '#F4C860'}
bridge = Grid()
# side roof: a shingled plane from the ridge (y 27) to the eave (y 30)
for y in range(27, 31):
    for x in range(14, 57):
        c = 'S' if y == 27 else 'z' if y == 30 else ('s' if (x + y * 2) % 4 else 'z')
        bridge.set(x, y, c)
# side wall: board and batten with a row of little windows
for y in range(31, 41):
    for x in range(14, 56):
        c = 'r'
        if x % 3 == 0:
            c = 'q'
        if y == 31:
            c = 'Q'
        if y == 40:
            c = 'q'
        if 33 <= y <= 34 and (x - 18) % 7 in (0, 1) and 18 <= x <= 52:
            c = 'o'
        bridge.set(x, y, c)
bridge.hline(14, 55, 41, 'Q')
# the portal face: a gable with white trim around a dark opening
for y in range(26, 41):
    half = min(4.5, (y - 25) * 1.1)
    for x in range(5, 15):
        if abs(x - 9.5) <= half:
            bridge.set(x, y, 'R' if x < 12 else 'r')
for y in range(26, 31):
    half = min(4.5, (y - 25) * 1.1)
    bridge.set(int(round(9.5 - half)), y, 'w')
    bridge.set(int(round(9.5 + half)), y, 'w')
bridge.set(9, 25, 'w')
bridge.set(10, 25, 'w')
for y in range(32, 41):
    for x in range(7, 13):
        if y == 32 and x in (7, 12):
            continue
        bridge.set(x, y, 'o' if y > 33 or 8 <= x <= 11 else 'O')
bridge.vline(6, 31, 40, 'W')
bridge.vline(13, 31, 40, 'W')
bridge.hline(7, 12, 31, 'w')
bridge.hline(5, 14, 41, 'Q')
# stone abutments under each end
for (x0, x1) in ((4, 15), (51, 58)):
    for y in range(42, 47):
        for x in range(x0, x1 + 1):
            row = (y - 42) // 2
            joint = (x + row * 2) % 5 == 0 or (y - 42) % 2 == 1 and noise(x, y, 4) < 0.25
            bridge.set(x, y, 'K' if joint else ('G' if noise(x, y, 5) < 0.35 else 'g'))
b.add(sprite(bridge, BR), 'deco')

# River boulders where the banks meet the water, and one mid-stream with foam.
ROCK = {'k': '#3E4448', 'g': '#747C82', 'G': '#9EA6AA', 'h': '#C4CACC', 'f': '#DDF2F4'}
rocks = Grid()
for x, y, rx, ry in [(13, 51.5, 2.6, 1.8), (9.5, 58.5, 3.2, 2.2), (53.5, 52.5, 2.4, 1.7), (57, 59.5, 3.4, 2.3),
                     (21, 59, 2.8, 1.9)]:
    pts = Grid()
    pts.ellipse(x, y, rx, ry, 'g')
    for (px, py) in pts.lit():
        top = pts.get(px, py - 1) == '.'
        bottom = pts.get(px, py + 1) == '.'
        right = (px - x) / rx
        c = 'k' if bottom or right > 0.55 else 'h' if top and right < -0.1 else 'G' if top or right < -0.4 else 'g'
        rocks.set(px, py, c)
for x, y in [(17, 60), (25, 60), (16, 61), (26, 61)]:
    rocks.set(x, y, 'f')
b.add(sprite(rocks, ROCK), 'deco')

# A mallard paddles in place mid-stream, bobbing, with ripples spreading.
DUCK = {'G': '#3A9050', 'g': '#1E5A34', 'y': '#F0C838', 'e': '#101010', 'w': '#F2F0E6', 'c': '#8A4428',
        'b': '#B4B0A6', 'B': '#8A8680', 'd': '#5E5854', 'k': '#202024', 't': '#ECEAE0', 'r': '#A8DCE6',
        'R': '#86C2D2'}
DRAKE = [
    "..gGG.......",
    ".gGeGG......",
    "yyGGGg......",
    "...gG.....k.",
    "...wcbbbbbkt",
    "..ccbbBBBBkk",
    "...cbbbbbBB.",
]
BOB = [0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1]
DX, DY = 30, 49


def duck(g, k, u):
    cx, cy = DX + 6.0, DY + 6.5
    for i in range(2):
        v = (u + i * 0.5) % 1.0
        if v > 0.85:
            continue
        rx, ry = 7 + 5 * v, 1.6 + 1.4 * v
        ch = 'r' if v < 0.45 else 'R'
        for a in range(0, 360, 4):
            t = math.radians(a)
            x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
            if y < cy - 0.4 or (a // 4) % 4 == 3:
                continue
            g.set(x, y, ch)
    g.blit(DRAKE, DX, DY + BOB[k])


b.add(anim_sprite(frames_of(duck), DUCK), 'anim')

done(b, BG, ('#FFFDF4', '#EAF6FF'),
     {"title": "Covered Bridge", "category": "nature",
      "description": "A red covered bridge spans a summer stream where a mallard paddles in the current. "
                     "#coveredbridge #summer #pixelart"},
     speed_ms=150)
