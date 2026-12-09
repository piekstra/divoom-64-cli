import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, FRAMES
from places_kit import sky, ramp, flap_bird

b = Builder('savanna-sunset')
HORIZON = 44

# A blazing sunset: plum overhead, through crimson to orange and gold at the horizon.
b.add(sky([(0, '#2A1736'), (8, '#46203F'), (16, '#742A42'), (23, '#AA3A3A'), (30, '#DE5E30'),
           (37, '#FA8E36'), (HORIZON, '#FFBE58')], 0, HORIZON), 'bg')

# Art version only: the first stars in the plum sky and long cloud bands across the crimson.
stars = Grid()
for x, y, c in [(14, 3, 'a'), (27, 5, 'b'), (41, 2, 'a'), (52, 6, 'a'), (34, 9, 'a'), (20, 9, 'a')]:
    stars.set(x, y, c)
b.art(sprite(stars, {"a": "#B88AA8", "b": "#F2D6D0"}), 'deco')
bands = Grid()
for y, x0, x1 in [(18, 8, 30), (19, 3, 21), (22, 30, 56), (23, 42, 62), (25, 12, 27)]:
    bands.hline(x0, x1, y, 'p')
b.art(sprite(bands, {"p": "#C2483E"}, opacity=0.75), 'bg')

# The big low sun, a soft glow around it, its bottom sinking into the plain.
SUN_X, SUN_Y = 27, 41
b.add({"type": "circle", "x": SUN_X, "y": SUN_Y, "r": 14, "color": "#FFB458", "fill": True, "opacity": 0.22}, 'bg')
b.add({"type": "circle", "x": SUN_X, "y": SUN_Y, "r": 11, "color": "#FFD27A", "fill": True}, 'bg')
b.add({"type": "circle", "x": SUN_X, "y": SUN_Y, "r": 10, "color": "#FFE7A4", "fill": True}, 'bg')
# a few thin cloud streaks crossing the sun
streaks = Grid()
for y, x0, x1 in [(35, 14, 27), (36, 20, 41), (39, 31, 44), (32, 9, 16), (30, 53, 63), (31, 47, 58)]:
    streaks.hline(x0, x1, y, 's')
b.add(sprite(streaks, {"s": "#D8603A"}, opacity=0.7), 'bg')

# Far horizon: a low line of distant scrub and a lone acacia on the left.
far = Grid()
for x in range(64):
    h = HORIZON - 1 - (1 if noise(x // 2, 0, 3) > 0.6 else 0)
    for y in range(h, HORIZON + 1):
        far.set(x, y, 'a')
# distant acacia, left side
far.hline(2, 11, 37, 'a')
far.hline(1, 12, 38, 'a')
far.hline(3, 10, 39, 'a')
far.vline(6, 39, 43, 'a')
far.set(5, 40, 'a')
far.set(8, 40, 'a')
b.add(sprite(far, {"a": "#5A2228"}), 'bg')

# Golden grass: bright where it catches the low light, darkening toward us, with blades.
ground = Grid()
GR = {"o": "#F0A848", "p": "#D88A38", "q": "#B46A2C", "r": "#8A4C24", "v": "#5E321E", "w": "#40221A",
      "O": "#FFD070"}
LEV = 'opqrvw'
for y in range(HORIZON + 1, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    for x in range(64):
        glow = math.exp(-((x - SUN_X) / 18.0) ** 2) * (1 - t) * 0.8
        v = t * 4.4 - glow + (noise(x, y // 2, 7) - 0.5) * 0.6
        ground.set(x, y, LEV[max(0, min(5, int(v + 0.3)))])
# grass blades: short dark strokes with a bright tip catching the sun
for x in range(64):
    for y in range(HORIZON + 2, 64):
        if noise(x, y, 9) < 0.09:
            c = ground.get(x, y)
            i = LEV.index(c)
            ground.set(x, y, LEV[min(5, i + 1)])
            ground.set(x, y + 1, LEV[min(5, i + 1)])
            if i <= 1 and noise(x, y, 10) < 0.5:
                ground.set(x, y - 1, 'O')
b.add(sprite(ground, GR), 'bg')

SIL = {"k": "#26121E", "K": "#3A1A22"}

# The acacia: a twisting trunk fanning into a flat umbrella crown.
tree = Grid()
TX, TB = 55, 53
for y in range(36, TB + 1):
    x = TX + (0.7 * math.sin((y - 36) / 4.0))
    tree.hline(int(round(x)) - 1, int(round(x)) + (1 if y > 46 else 0), y, 'k')
tree.hline(TX - 3, TX + 2, TB, 'k')
for (x0, y0, x1, y1) in [(TX, 37, 47, 30), (TX, 37, 51, 29), (TX, 37, 59, 29), (TX, 37, 63, 30), (TX, 36, 55, 30),
                         (TX - 1, 40, 49, 33), (TX, 40, 61, 33)]:
    tree.line(x0, y0, x1, y1, 'k')
crown = [(46, 63, 28, 31), (45, 49, 30, 31), (50, 56, 27, 27), (57, 63, 27, 27), (51, 63, 32, 32), (47, 50, 32, 32),
         (54, 62, 33, 33)]
for x0, x1, y0, y1 in crown:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge_cut = (y == y1 and noise(x, y, 5) < 0.35)
            if not edge_cut:
                tree.set(x, y, 'k')
for (x, y) in tree.lit():
    if tree.get(x, y - 1) == '.' and y <= 28 and noise(x, y, 8) < 0.6:
        tree.set(x, y, 'K')
b.add(sprite(tree, SIL), 'deco')

# A giraffe silhouette reaching up to browse the end of the crown.
G_BODY = ["..........kkk.",
          "........kkkkkk",
          "....kkkkkkkkkk",
          "kkkkkkkkkkkkkk",
          "kkkkkkkkkkkkkk",
          ".kkkkkkkkkkkk.",
          "..kkkkkkkkkk..",
          "..kk.kk..kk.k.",
          "..kk.kk..kk.k.",
          "..k..k...k..k.",
          "..k..k...k..k.",
          "..k..k...k..k.",
          "..k..k...k..k.",
          "..k..k...k..k.",
          ".kk.kk..kk.kk."]
G_HEAD = [".k.k....",
          "kkkkk...",
          ".kkkkkk.",
          "..kkkkkk",
          "...kkk.."]
GX, GY = 20, 39       # top-left of the body; hooves on the ground at GY + 14


def giraffe(g, k, u):
    g.blit(G_BODY, GX, GY)
    g.vline(GX - 1, GY + 3, GY + 8, 'k')       # tail hanging from the rump
    g.set(GX - 1, GY + 9, 'K')
    reach = 0.5 - 0.5 * math.cos(2 * math.pi * u)
    hx, hy = GX + 15 + int(round(0.6 * reach)), GY - 13 + int(round(1.4 * reach))
    sx, sy = GX + 11, GY + 1
    n = 24
    for s in range(n + 1):
        f = s / n
        x = sx + (hx + 1 - sx) * f
        y = sy + (hy + 3 - sy) * f
        for d in range(3 if f < 0.45 else 2):
            g.set(x + d, y, 'k')
    g.blit(G_HEAD, hx, hy)
    if k % 4 in (1, 2):                         # chewing
        g.set(hx + 4, hy + 4, 'k')


b.add(anim_sprite(frames_of(giraffe), SIL), 'anim')

# Tall grass in the foreground, rim-lit, nodding in the evening breeze.
TUFTS = [(2, 11), (9, 8), (43, 7), (62, 8), (30, 6)]


def tufts(g, k, u):
    for i, (x0, h) in enumerate(TUFTS):
        sway = math.sin(2 * math.pi * u + i * 0.9)
        for j, lean in enumerate((-2.2, -1.0, 0.0, 1.0, 2.0)):
            hh = h - (j % 2) * 3 - (2 if j in (0, 4) else 0)
            for s in range(hh):
                f = s / max(hh - 1, 1)
                x = x0 + lean * f * 1.5 + (sway * f * f * 1.2)
                y = 63 - s
                g.set(x, y, 'g' if f < 0.55 else 'h' if f < 0.9 else 't')


b.add(anim_sprite(frames_of(tufts), {"g": "#3A1E16", "h": "#7A4220", "t": "#FFC060"}), 'anim')



# Art version only: three birds flying home across the sky, wings beating slowly.
def flock(g, k, u):
    for i, (x, y) in enumerate([(30, 12), (36, 15), (24, 16)]):
        dy = int(round(0.6 * math.sin(2 * math.pi * u + i * 1.7)))
        flap_bird(g, x, y + dy, k, phase=i * 3, ch='b')


b.art(anim_sprite(frames_of(flock), {"b": "#2E1424"}), 'anim')

b.finish({"gradient": ["#2A1736", "#FFBE58"]}, ("#FFF0C8", "#FFC870"),
         {"title": "Savanna Sunset", "category": "nature",
          "description": "A giraffe browses a flat-topped acacia as a huge sun sets over the golden savanna. #savanna #africa #pixelart"},
         speed_ms=160)
