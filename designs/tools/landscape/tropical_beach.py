import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, palm, FRAMES)

b = Builder('tropical-beach')
HORIZON, SHORE = 37, 47

# Sun in the upper right, clear of the clock.
b.add({"type": "circle", "x": 58, "y": 9, "r": 4, "color": "#FFE07E", "fill": True}, 'deco')
b.add({"type": "circle", "x": 58, "y": 9, "r": 3, "color": "#FFF5CF", "fill": True}, 'deco')

# Soft clouds sitting on the horizon, taller at the sides.
clouds = Grid()
for cx, cy, rx, ry in [(4, 35, 6, 3), (10, 34, 5, 3.5), (2, 32, 3, 2), (17, 36, 5, 1.6), (47, 36, 5, 1.6),
                       (55, 34, 6, 3), (61, 33, 4, 3), (36, 36.5, 4, 1.2)]:
    clouds.ellipse(cx, cy, rx, ry, 'c', only=lambda x, y: y < HORIZON)
for (x, y) in clouds.lit():
    if clouds.get(x, y - 1) == '.':
        clouds.set(x, y, 'C')
    elif clouds.get(x, y + 1) == '.' or y == HORIZON - 1:
        clouds.set(x, y, 'k')
b.add(sprite(clouds, {"c": "#E4F2F6", "C": "#F7FCFD", "k": "#C6DDE8"}), 'bg')

# Art version: fair-weather clouds and two gulls where the clock and date sit.
sky = Grid()
for cx, cy, rx, ry in [(22, 13, 6, 2.6), (27, 11.5, 4.5, 3), (31, 13.5, 4, 2), (17, 14, 3, 1.6),
                       (43, 22, 4, 1.6), (46, 21, 3, 2), (49, 22.5, 3, 1.2)]:
    sky.ellipse(cx, cy, rx, ry, 'c')
for (x, y) in sky.lit():
    if sky.get(x, y - 1) == '.':
        sky.set(x, y, 'C')
    elif sky.get(x, y + 1) == '.':
        sky.set(x, y, 'k')
b.art(sprite(sky, {"c": "#E9F5F8", "C": "#FBFEFE", "k": "#C9DFEA"}), 'bg')

GULL_UP = ["k...k", ".w.w.", "..w.."]
GULL_GLIDE = [".....", "kw.wk", "..w.."]


def gulls(g, k, u):
    # Two gulls, half a loop apart: four frames wings up, twelve gliding.
    for gx, gy, off in ((33, 25, 0), (40, 28, 8)):
        phase = (k + off) % FRAMES
        bob = round(math.sin(2 * math.pi * (k + off) / FRAMES))
        g.blit(GULL_UP if phase < 4 else GULL_GLIDE, gx - 2, gy + bob)


b.art(anim_sprite(frames_of(gulls), {"w": "#F7FAFA", "k": "#4B5866"}), 'anim')

# The sea: deep at the horizon, turquoise near the shore.
sea = Grid()
for y in range(HORIZON, SHORE + 1):
    t = (y - HORIZON) / (SHORE - HORIZON)
    ch = 'a' if t < 0.2 else 'b' if t < 0.45 else 'c' if t < 0.75 else 'd'
    sea.hline(0, 63, y, ch)
b.add(sprite(sea, {"a": "#1E7FAE", "b": "#219BB6", "c": "#2DB8BE", "d": "#52D2C6"}), 'bg')

# Sand.
sand = Grid()
for y in range(SHORE + 1, 64):
    for x in range(64):
        v = noise(x, y, 11)
        sand.set(x, y, 'k' if v < 0.10 else 'h' if v > 0.93 else 's')
b.add(sprite(sand, {"s": "#EBCF95", "k": "#D9B97C", "h": "#F7E6BA"}), 'bg')


# Surf: the water washes up the sand and back once a loop, leaving it wet.
def surf(g, k, u):
    reach = 2.6 * (0.5 - 0.5 * math.cos(2 * math.pi * u))  # 0 .. 2.6 rows up the beach
    for x in range(64):
        wob = 0.8 * math.sin(x / 5.0 + 1.3) + 0.5 * math.sin(x / 2.3)
        edge = SHORE + 1 + reach + wob * 0.6
        wet_to = SHORE + 1 + 2.6 + wob * 0.6 + 0.6
        for y in range(SHORE + 1, int(round(wet_to)) + 1):
            if y < edge - 0.5:
                g.set(x, y, 'w')
            elif y <= wet_to:
                g.set(x, y, 'm')
        fy = int(round(edge - 0.5))
        if (x + k // 2) % 7 != 3:
            g.set(x, fy, 'f')


b.add(anim_sprite(frames_of(surf), {"w": "#6EDCCB", "m": "#D2B47D", "f": "#F4FFFC"}), 'bg')

# A sailboat far out on the horizon.
boat = Grid()
boat.blit(["..w..",
           "..ww.",
           "..wWw",
           ".kkkkk"], 29, HORIZON - 4)
b.add(sprite(boat, {"w": "#F8FAFA", "W": "#C9D6DC", "k": "#3C4A58"}), 'deco')

# Glints on the water drift and wink.
GLINTS = [(18, 40), (26, 43), (36, 39), (40, 42), (33, 45), (22, 46)]


def glints(g, k, u):
    for i, (x, y) in enumerate(GLINTS):
        ph = (k + i * 5) % FRAMES
        if ph < 10:
            dx = int(round(2 * math.sin(2 * math.pi * (u + i * 0.17))))
            g.set(x + dx, y, 'g')
            if ph in (4, 5):
                g.set(x + dx + 1, y, 'g')


b.add(anim_sprite(frames_of(glints), {"g": "#E8FFFA"}), 'anim')

# Two palms, their fronds swaying gently.
PALM = {"t": "#7A5532", "T": "#A27645", "l": "#2E8A3C", "L": "#58B24A", "d": "#1E6430", "n": "#5A3A1C"}
LEFT_FRONDS = [(175, 11, 0.6), (200, 9, 0.5), (140, 8, 0.7), (105, 6, 0.4), (60, 7, 0.9), (25, 10, 0.8),
               (-5, 10, 0.5), (230, 7, 0.4)]
RIGHT_FRONDS = [(5, 8, 0.6), (-20, 7, 0.5), (40, 6, 0.8), (150, 8, 0.8), (180, 9, 0.6), (205, 7, 0.5),
                (95, 5, 0.4)]


def left_palm(g, k, u):
    palm(g, 6, 63, 11, 31, 1.2 * math.sin(2 * math.pi * u), LEFT_FRONDS)


def right_palm(g, k, u):
    palm(g, 59, 63, 54, 38, 1.0 * math.sin(2 * math.pi * u + 1.9), RIGHT_FRONDS)


b.add(anim_sprite(frames_of(left_palm), PALM), 'anim')
b.add(anim_sprite(frames_of(right_palm), PALM), 'anim')

# Shells in the sand.
shells = Grid()
shells.blit(["pP", "P."], 25, 60)
shells.blit(["q"], 47, 58)
shells.blit([".p", "pq"], 16, 55)
b.add(sprite(shells, {"p": "#F6EEE4", "P": "#E7A79A", "q": "#D88C7E"}), 'deco')

# A crab side-steps a few pixels and back.
CRAB = {"r": "#D9472E", "R": "#F2795A", "e": "#2A1A14"}
STEP = [0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1, 0, 0]


def crab(g, k, u):
    legs = "r.r.r.r" if k % 2 == 0 else ".r.r.r."
    claws = "r.rrr.r" if (k // 4) % 2 == 0 else "rr.r.rr"
    g.blit(["..e.e..",
            claws,
            "rRRRRRr",
            ".rrrrr.",
            legs], 36 + STEP[k], 55)


b.add(anim_sprite(frames_of(crab), CRAB), 'anim')

b.finish({"gradient": ["#2A72B6", "#BDE6F0"]}, ("#FFFDF2", "#E4F4FF"),
         {"title": "Tropical Beach", "category": "nature",
          "description": "Palms sway over a turquoise sea while a little crab side-steps on the sand. #beach #tropical #pixelart"})
