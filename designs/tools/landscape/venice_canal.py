import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, FRAMES
from places_kit import sky, mix, cloud, flap_bird

b = Builder('venice-canal')

# Blue hour: deep blue overhead, a last rosy glow low over the far end of the canal.
b.add(sky([(0, '#131A42'), (10, '#1F2858'), (20, '#343C72'), (28, '#5E4E86'), (34, '#A87892'), (40, '#C88E92')],
          0, 42), 'bg')

# Art version only: the first stars over the rooftops.
stars = Grid()
for x, y, c in [(22, 4, 'a'), (41, 8, 'b'), (27, 13, 'a'), (47, 3, 'a'), (16, 10, 'b'), (37, 2, 'a')]:
    stars.set(x, y, c)
b.art(sprite(stars, {"a": "#8E96C8", "b": "#E6E4F4"}), 'deco')

C = {
    # stone, bridge and trim
    "t": "#D6CEC4", "T": "#ACA29E", "z": "#7E7682",
    # facades: rose, ochre, peach, sage, pale pink, terracotta
    "a": "#C27C70", "A": "#9E6260", "b": "#CFA05C", "B": "#A8804C", "c": "#DCA286", "C": "#B48070",
    "d": "#88A898", "D": "#6C8A80", "e": "#D69C98", "E": "#B07E80", "f": "#B8665A", "F": "#8E5050",
    # windows dark and lit, shutters, roof tiles
    "n": "#2A2642", "l": "#FFC468", "L": "#FFE2A0", "s": "#4E6E5E", "r": "#8C4A3E", "R": "#A85E48",
    # arch shadow
    "k": "#221E36",
}

# The far end: small houses beyond the bridge.
far = Grid()
for x0, x1, top, col in [(25, 29, 30, 'e'), (29, 33, 29, 'b'), (33, 36, 31, 'd'), (36, 40, 30, 'c')]:
    for y in range(top, 41):
        for x in range(x0, x1 + 1):
            far.set(x, y, col)
    far.hline(x0, x1, top, 'r')
    for wx in range(x0 + 1, x1, 2):
        far.set(wx, top + 3, 'l' if (wx + top) % 3 == 0 else 'n')
b.add(sprite(far, C), 'bg')


# Art version only: a brick campanile rising above the far end of the canal.
tower = Grid()
for y in range(17, 31):
    for x in range(30, 35):
        tower.set(x, y, 'f' if x < 34 else 'F')
    if y % 4 == 1:
        tower.hline(30, 34, y, 'F')
tower.hline(29, 35, 16, 't')
for y in range(12, 16):
    tower.blit(["tntnt"], 30, y)
tower.hline(29, 35, 11, 't')
tower.blit(["..d..", "..d..", ".dDd.", ".dDd.", "ddDDd"], 30, 6)
tower.set(32, 5, 'L')
b.art(sprite(tower, dict(C, d="#6E9A86", D="#4E7A6A")), 'bg')


def facade(g, x0, x1, top0, top1, bot0, bot1, col, shade, wins_every=3, lit=(), seed=0):
    """A wall receding along the canal: roofline from top0 (at x0) to top1 (at x1), waterline bot0 to bot1.
    Windows shrink with distance; some are lit."""
    for x in range(x0, x1 + 1):
        f = (x - x0) / max(1, x1 - x0)
        top = int(round(top0 + (top1 - top0) * f))
        bot = int(round(bot0 + (bot1 - bot0) * f))
        for y in range(top, bot + 1):
            g.set(x, y, col)
        g.set(x, top, 'r')
        g.set(x, bot, shade)
        g.set(x, bot - 1, shade)
    # windows in rows, spaced by perspective
    for x in range(x0 + 1, x1):
        f = (x - x0) / max(1, x1 - x0)
        top = top0 + (top1 - top0) * f
        bot = bot0 + (bot1 - bot0) * f
        h = bot - top
        if (x - x0) % wins_every != 1:
            continue
        for row in range(1, 6):
            y = top + h * row / 6.0
            if y > bot - 3:
                continue
            yi = int(round(y))
            on = noise(x, row, seed) < 0.3
            g.set(x, yi, 'l' if on else 'n')
            if h > 14:
                g.set(x, yi + 1, 'L' if on else 'n')


# Receding walls on both sides, pastel houses in a row.
left = Grid()
facade(left, 12, 17, 26, 28, 57, 51, 'b', 'B', seed=1)
facade(left, 18, 22, 28, 30, 50, 45, 'e', 'E', seed=2)
facade(left, 23, 25, 30, 31, 44, 42, 'd', 'D', wins_every=2, seed=3)
right = Grid()
facade(right, 39, 41, 31, 30, 42, 44, 'c', 'C', wins_every=2, seed=4)
facade(right, 42, 46, 30, 28, 45, 50, 'd', 'D', seed=5)
facade(right, 47, 52, 28, 26, 51, 57, 'f', 'F', seed=6)
# Art version only: Venetian funnel chimneys on the rooftops.
chim = Grid()
for cx, base in [(14, 26), (20, 28), (44, 28), (50, 26)]:
    chim.blit(["rRRr", ".rR.", ".rR.", ".rR."], cx - 1, base - 4)
b.art(sprite(chim, C), 'bg')
b.add(sprite(left, C), 'bg')
b.add(sprite(right, C), 'bg')

# The canal: dark water holding the glow of the sky and the lit windows.
water = Grid()
WATER_TOP = 41
for y in range(WATER_TOP - 4, 64):
    t = max(0.0, (y - WATER_TOP) / (63 - WATER_TOP))
    xl = 25 - (y - WATER_TOP) * 1.2
    xr = 39 + (y - WATER_TOP) * 1.2
    for x in range(64):
        if y > 57 or xl - 1 <= x <= xr + 1:
            v = t * 2.6 + (noise(x // 4, y, 8) - 0.5) * 0.3
            water.set(x, y, 'pqrs'[max(0, min(3, int(v + 0.4)))])
# the glow of the sky reflected far down the canal
for y, half in [(38, 3), (40, 4), (42, 3), (44, 2), (46, 1)]:
    for x in range(32 - half, 33 + half):
        water.set(x, y, 'u')
b.add(sprite(water, {"p": "#4A4A78", "q": "#303C66", "r": "#233052", "s": "#1A2442", "u": "#6E5E86"}), 'bg')

# The little stone bridge arching over the canal: a slim arch, a deck and a balustrade.
bridge = Grid()
for x in range(22, 43):
    d = (x - 32) / 10.0
    top = int(round(33 + 3.4 * d * d))
    span = abs(x - 32) <= 7
    under = int(round(41 - 5.0 * math.sqrt(max(0.0, 1 - ((x - 32) / 7.6) ** 2)))) if span else 42
    for y in range(top, min(under, 42)):
        bridge.set(x, y, 'T' if y == under - 1 else 't')
    if span and under < 42:
        bridge.set(x, under, 'k')                              # shadow under the arch
    bridge.set(x, top - 1, 't' if x % 2 == 0 else '.')       # balusters
    bridge.set(x, top - 2, 't')                               # the handrail
b.add(sprite(bridge, C), 'bg')

# The near houses at the canal's mouth, tall in the corners.
near = Grid()
# left: a rose palazzo with gothic windows, rising from the water
for y in range(2, 60):
    for x in range(0, 12):
        near.set(x, y, 'a' if x < 10 else 'A')
near.hline(0, 11, 2, 't')
near.hline(0, 11, 3, 'r')
for y in (20, 38):
    near.hline(0, 11, y, 't')                    # stone string-courses (the pigeon's ledge at y 38)
    near.hline(0, 11, y + 1, 'T')
for wy, lit in [(6, False), (24, True), (42, False)]:
    for wx in (2, 6):
        on = lit and wx == 6
        near.blit([".n.", "nnn", "nnn", "nnn", "nnn"] if not on else [".l.", "lLl", "lLl", "lll", "lll"], wx, wy)
        near.hline(wx, wx + 2, wy + 5, 't')
near.hline(0, 11, 56, 'T')
for y in range(57, 60):
    near.hline(0, 11, y, 'z')
# right: an ochre house with green shutters and a striped mooring pole at its foot
for y in range(5, 60):
    for x in range(53, 64):
        near.set(x, y, 'b' if x > 54 else 'B')
near.hline(53, 63, 5, 't')
near.hline(53, 63, 6, 'r')
for wy, on in [(10, False), (22, True), (34, False)]:
    for wx in (56, 60):
        lit = on and wx == 56
        near.blit(["nn", "nn", "nn", "nn"] if not lit else ["lL", "lL", "ll", "ll"], wx, wy)
        near.vline(wx - 1, wy, wy + 3, 's')
        near.vline(wx + 2, wy, wy + 3, 's')
near.hline(53, 63, 46, 't')
for y in range(47, 60):
    near.hline(53, 63, y, 'b' if y < 56 else 'z')
near.blit(["nnn", "nnn", "nnn", "nnn", "nnn"], 57, 51)  # water door
b.add(sprite(near, C), 'bg')

# A lantern on the left wall, glowing.
lamp = Grid()
lamp.blit(["z..", "zzz", "..y", ".YyY", ".YYY", "..z"], 10, 26)
b.add(sprite(lamp, {"z": "#2A2632", "y": "#FFE6A0", "Y": "#FFC060"}), 'deco')
b.add({"type": "circle", "x": 13, "y": 29, "r": 3, "color": "#FFC060", "fill": True, "opacity": 0.18}, 'bg')

# Mooring poles with stripes, standing in the water on the right.
poles = Grid()
for px, top in [(47, 47), (50, 46)]:
    for y in range(top, 61):
        poles.set(px, y, 'w' if (y // 2) % 2 else 'v')
    poles.set(px, top - 1, 'g')
b.add(sprite(poles, {"w": "#E8E2D8", "v": "#2E5AA8", "g": "#D8A840"}), 'deco')


# Ripples drifting slowly across the canal.
def ripples(g, k, u):
    for y in range(44, 64, 2):
        t = (y - 41) / 22
        span = 6 + int(t * 6)
        xl = int(25 - (y - 41) * 1.2) + 1
        xr = int(39 + (y - 41) * 1.2) - 1
        for x in range(max(0, xl), min(63, xr) + 1):
            v = math.sin(x * 0.9 / (1 + t) + y * 1.7 + 2 * math.pi * u * (1 if y % 4 else -1))
            if v > 0.82:
                g.set(x, y, 'w' if y < 52 else 'W')


b.add(anim_sprite(frames_of(ripples), {"w": "#6E6E9C", "W": "#4E5A8A"}), 'bg')


# A gondola moored along the right bank, bobbing gently.
GONDOLA = ["f......................",
           "ff....................G",
           "fG...................G.",
           ".GG.......ccc......GG..",
           "..GGGGGGGGGGGGGGGGGG...",
           "...HHHHHHHHHHHHHHHH...."]


def gondola(g, k, u):
    dy = int(round(0.6 * math.sin(2 * math.pi * u)))
    g.blit(GONDOLA, 22, 52 + dy)


b.add(anim_sprite(frames_of(gondola), {"G": "#14121C", "H": "#2A2434", "f": "#C8C4C0", "c": "#B84040"}), 'anim')

# A pigeon on the stone ledge, bobbing its head.
PIG = {"g": "#8C8C9C", "G": "#B4B4C2", "d": "#5E5E70", "i": "#6EA890", "e": "#1E1A28", "k": "#C8946A"}
PIG_UP = ["...GG..", "...Gek.", "..ig...", "dgggg..", ".dgdd.."]
PIG_DN = [".......", "...GG..", "..igek.", "dgggg..", ".dgdd.."]


def pigeon(g, k, u):
    g.blit(PIG_DN if k % 8 in (4, 5) else PIG_UP, 3, 33)


b.add(anim_sprite(frames_of(pigeon), PIG), 'anim')

b.finish({"gradient": ["#131A42", "#C88E92"]}, ("#FFF0D8", "#FFC890"),
         {"title": "Venice Canal", "category": "default",
          "description": "Blue hour on a quiet Venetian canal, with a gondola moored by the bridge and a pigeon on the ledge. #venice #italy #pixelart"},
         speed_ms=170)
