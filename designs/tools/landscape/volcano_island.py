import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, assert_calm, mix, mul, noise, smooth, TAU, FRAMES)
from landkit import palm, Grid, anim_sprite, sprite  # noqa: F401

b = Builder('volcano-island')
SKY = ("#080C26", "#3A2850")
BG = {"gradient": list(SKY)}
SEA_Y = 41            # horizon
SAND_Y = 52           # waterline at rest


# Stars, a few in the corners; the art version gets more across the sky.
stars = Canvas()
for x, y, c in [(3, 15, "#9C9CC8"), (10, 20, "#C8C8E8"), (55, 3, "#E0E0F8"), (62, 4, "#A8A8D0"), (53, 9, "#C8C8E8"),
                (1, 23, "#8888B8"), (62, 22, "#8888B8")]:
    stars.set(x, y, c)
b.add(layer(stars), 'deco')
more = Canvas()
for x, y, c in [(18, 3, "#C8C8E8"), (24, 8, "#9C9CC8"), (29, 2, "#E0E0F8"), (21, 14, "#8888B8"), (14, 9, "#B0B0D8"),
                (48, 21, "#A8A8D0"), (41, 12, "#C8C8E8"), (58, 26, "#9C9CC8")]:
    more.set(x, y, c)
b.art(layer(more), 'deco')

# The moon, top left, with a soft halo.
moon = Canvas()
moon.ellipse(7, 7, 4.3, 4.3, "#2A2E52")
moon.ellipse(7, 7, 3.2, 3.2, "#EEEAD2")
for x, y in [(6, 6), (8, 9), (9, 6)]:
    moon.set(x, y, "#CFCAB0")
moon.set(5, 5, "#FFFFF0")
b.add(layer(moon), 'deco')

# The volcano.
VC = {"L": "#4A4258", "l": "#3C3448", "D": "#2A2434", "d": "#221C2C", "g": "#6A3A3A", "G": "#8A4A34",
      "r": "#5A5070"}


def volcano(c, crater_y, cx=32, base=SEA_Y + 3):
    height = base - crater_y
    tops = {}
    for x in range(64):
        dd = max(0.0, abs(x - cx) - 4)
        y = crater_y + height * (1 - math.exp(-dd / 8.0)) / (1 - math.exp(-26 / 8.0))
        y += 0.7 * (smooth(x, 5, 2.5) - 0.5) * 2 * min(1, dd / 3)
        if abs(x - cx) <= 2:
            y += 1                                    # the crater's bowl
        tops[x] = int(round(y))
    for x, top in tops.items():
        for y in range(top, base + 1):
            moonlit = x < cx - 1 - (y - top) * 0.15
            col = "L" if moonlit else "D"
            if noise(x, y // 2, 8) < 0.1:
                col = "l" if moonlit else "d"
            if y == top:
                col = "r" if moonlit else "l"
            c.set(x, y, VC[col])
    # the crater's rim glows from below
    for x in range(cx - 3, cx + 4):
        c.set(x, tops[x], VC["G"] if abs(x - cx) <= 2 else VC["g"])
    return tops


face_v = Canvas()
face_tops = volcano(face_v, 27)
assert_calm(face_v)
art_v = Canvas()
art_tops = volcano(art_v, 15)
b.add(layer(face_v), 'bg', only='face')
b.art(layer(art_v), 'bg')


# Lava seam: a fissure down the right flank; a slow pulse travels down it.
def seam_path(tops, cx=32):
    pts = []
    x = cx + 2.0
    y = tops[int(cx + 2)] + 2
    while y < SEA_Y + 2:
        pts.append((int(round(x)), int(y)))
        y += 1
        x += 0.55 + 0.45 * math.sin(y / 2.0)
    return pts


def lava(path):
    def draw(c, k, u):
        n = len(path)
        for i, (x, y) in enumerate(path):
            ph = (i / 6.0 - u * 2) % 1.0                # two slow pulses per loop
            heat = 0.5 + 0.5 * math.cos(TAU * ph)
            core = mix("#E05A18", "#FFB040", heat)
            c.set(x, y, core)
            if i % 3 == 0 and i < n - 2:
                c.set(x + 1, y, mix("#7A2A1A", "#B4441C", heat))
    return draw


b.add(layer(frames_of(lava(seam_path(face_tops)))), 'bg', only='face')
b.art(layer(frames_of(lava(seam_path(art_tops)))), 'bg')

# The sea: dark, with the moon's path and the lava's warm reflection shimmering.
sea = Canvas()
for y in range(SEA_Y, 64):
    t = (y - SEA_Y) / (SAND_Y - SEA_Y)
    for x in range(64):
        sea.set(x, y, mix("#16214A", "#1E3460", min(1, t)))
for i in range(14):
    x0 = int(noise(i, 1, 51) * 60)
    y0 = SEA_Y + 2 + int(noise(i, 2, 51) * (SAND_Y - SEA_Y - 3))
    sea.hline(x0, x0 + 2 + int(noise(i, 3, 51) * 3), y0, "#24406C")
b.add(layer(sea), 'bg')


def glints(c, k, u):
    for i in range(0, 10, 2):                           # the moon's path: broken dashes drifting gently
        y = SEA_Y + 1 + i
        w = 1 + i // 3
        x = 7 - w // 2 + int(round(0.8 * math.sin(TAU * u + i * 0.9)))
        c.hline(x, x + w - 1, y, "#B4B4CC" if i < 4 else "#8A8AAC")
    for i in range(6):                                  # under the lava
        y = SEA_Y + 2 + i
        ph = (k + i * 3) % FRAMES
        if ph < 9:
            x = 43 + int(round(1.5 * math.sin(TAU * (u + i * 0.2))))
            c.set(x, y, "#C0602A" if i < 3 else "#8A4430")


b.add(layer(frames_of(glints)), 'bg')

# Black sand beach and a soft surf that slides up and back.
sand = Canvas()
for y in range(SAND_Y, 64):
    for x in range(64):
        v = noise(x, y, 21)
        col = "#2C2A34" if v < 0.85 else "#44424E"
        if v < 0.08:
            col = "#22202A"
        sand.set(x, y, col)
b.add(layer(sand), 'bg')


def surf(c, k, u):
    reach = 1.6 * (0.5 - 0.5 * math.cos(TAU * u))
    for x in range(64):
        wob = 0.6 * math.sin(x / 5.0 + 1.3) + 0.4 * math.sin(x / 2.3)
        edge = SAND_Y + reach + wob * 0.6
        for y in range(SAND_Y, int(round(SAND_Y + 2.4)) + 1):
            if y < edge - 0.5:
                c.set(x, y, "#2A4670")
            else:
                c.set(x, y, "#1E1E28")            # wet sand
        fy = int(round(edge - 0.5))
        if (x + k // 2) % 6 != 2:
            c.set(x, fy, "#7E96B8")


b.add(layer(frames_of(surf)), 'bg')

# Palms on the left, dark against the sea.
pg = Grid()
palm(pg, 60, 63, 56, 38, 0.0, [(5, 8, 0.6), (-20, 7, 0.5), (40, 6, 0.8), (150, 8, 0.8), (180, 9, 0.6),
                               (205, 7, 0.5), (95, 5, 0.4)])
palm(pg, 50, 63, 52, 46, 0.0, [(170, 6, 0.6), (140, 5, 0.7), (40, 5, 0.8), (5, 6, 0.6), (95, 3, 0.4)])
b.add(sprite(pg, {"t": "#1A1620", "T": "#2A2430", "l": "#14261E", "L": "#22382A", "d": "#0E1A14",
                  "n": "#1A1620"}), 'deco')

# A sea turtle resting on the sand, lifting its head now and then.
T = {"s": "#3E5A3A", "S": "#5E7E4E", "h": "#7A8A5C", "H": "#98A672", "k": "#1E2A1C", "e": "#0A0E08",
     "f": "#6A7A50", "F": "#4E5C3C", "m": "#B4BE8A"}
SHELL = ["....kkkkk....",
         "..kSsSsSsSk..",
         ".kSsSSsSSsSk.",
         "kssSssSssSssk",
         ".FfkkkkkkkfF.",
         "Ff.......fF.."]
HEAD_UP = ["hh.",
           "ehh",
           ".hh"]
HEAD_DN = ["...",
           "hh.",
           "ehh"]
TX, TY = 22, 56
SEQ = ["dn"] * 6 + ["up"] * 6 + ["dn"] * 4


def turtle(c, k, u):
    c.blit(SHELL, TX, TY, T)
    head = HEAD_UP if SEQ[k] == "up" else HEAD_DN
    c.blit(head, TX - 2, TY + 1, T)


b.add(layer(frames_of(turtle)), 'anim')


# Smoke: one continuous plume, leaning away on the wind below the date, then rising up the right-hand band.
# Its shape holds still; darker bands drift along it, so it seems to stream.
def face_path(t, crater_y, cx=32):
    """(x, y, radius) at t 0..1: a streamer leaving the crater and sinking along the lee slope."""
    return cx + 1.5 + 26 * t, crater_y + 1.2 + 2.2 * t + 0.5 * math.sin(t * 7), 0.9 + 1.7 * t ** 0.8


def art_path(t, crater_y, cx=32):
    """In the art version the plume rises straight up, then bends away on the wind."""
    return cx + 0.5 + 15 * t ** 1.7, crater_y - 1 - 13 * t ** 0.8, 0.8 + 2.0 * t


def plume(crater_y, path):
    def draw(c, k, u):
        for i in range(100, -1, -1):
            t = i / 100
            x, y, r = path(t, crater_y)
            w = round((0.5 + 0.5 * math.cos(TAU * (t * 3 - u))) * 3) / 3
            tq = round(t * 6) / 6
            base = mix(mix("#7A5458", "#56445A", w), "#2E2840", tq ** 1.5 * 0.8)
            for yy in range(int(y - r) - 1, int(y + r) + 2):
                for xx in range(int(x - r) - 1, int(x + r) + 2):
                    if ((xx - x) / (r + 0.2)) ** 2 + ((yy - y) / (r * 0.85)) ** 2 <= 1.0:
                        if t > 0.7 and noise(xx, yy, 77) < (t - 0.7) * 1.6:
                            continue                       # the far end frays out
                        col = base
                        if yy >= y + r * 0.4 and t < 0.6:
                            col = mix(base, "#A0584A", 0.45 * (1 - tq))   # lit from below by the crater
                        c.set(xx, yy, col)
    return draw


face_plume = frames_of(plume(27, face_path))
assert_calm(face_plume)
b.add(layer(face_plume), 'anim', only='face')
b.art(layer(frames_of(plume(15, art_path))), 'anim')

b.finish(BG, ("#FFF2E4", "#FFB27A"),
         {"title": "Volcano Island", "category": "nature",
          "description": "A volcano glows under the moon while a sea turtle rests on the black-sand shore. #volcano #island #pixelart"},
         speed_ms=170)
