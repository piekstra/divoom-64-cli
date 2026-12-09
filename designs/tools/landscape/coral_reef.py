import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from water_kit import paint, ramp, mix, wave  # noqa: E402

b = Builder('coral-reef')


def sand_top(x):
    return 57.5 + 1.0 * math.sin(x / 9.0 + 0.8) + 0.5 * math.sin(x / 4.1)


def base_y(x):
    return int(math.floor(sand_top(x)))


WATER = [(0, '#2272B6'), (26, '#195FA0'), (44, '#124B86'), (58, '#0F4078')]
RAYS = [(-0.62, 2.2), (-0.38, 1.4), (-0.17, 2.6), (0.05, 1.6), (0.27, 2.0), (0.47, 1.3)]
SUN = (8, -40)


def backdrop(x, y, art=False):
    st = sand_top(x)
    if y >= st:
        d = y - st
        v = noise(x, y, 4)
        base = ramp([(0, '#D6C99A'), (3, '#C2B587'), (7, '#A99E78')], d)
        # faint ripples in the sand
        if (x + 2 * int(y)) % 9 == 0 and d > 1:
            base = mix(base, '#9E9372', 0.35)
        if v < 0.10:
            base = mix(base, '#8F8668', 0.5)
        elif v > 0.93:
            base = mix(base, '#EDE3BC', 0.6)
        return base
    c = ramp(WATER, y)
    # Distant reef mounds, dark and blue with depth.
    far = 47 - 5 * smooth(x, 3, 7) - 2.5 * smooth(x, 9, 3)
    if y >= far:
        c = mix(c, '#0C3A66', 0.5 + 0.25 * min(1, (y - far) / 6))
    # Nearer back reef: muted coral shapes in blue-violet.
    near = 53 - 4 * smooth(x, 21, 4) - 2 * smooth(x, 5, 2)
    if y >= near:
        c = mix('#2B4F86', '#3A4C8C', noise(x // 2, y // 2, 8))
        if y < near + 1:
            c = mix(c, '#4F6FA8', 0.6)
    # Light shafts fanning from the surface, faded out above y 26 in the middle.
    ang = math.atan2(x - SUN[0], y - SUN[1])
    light = 0.0
    for a0, w in RAYS:
        dd = (ang - a0) * 60 / w
        light += math.exp(-dd * dd)
    fade_in = min(1, max(0, (y - 25) / 9)) if 11 <= x <= 53 and not art else min(1, max(0, (y + 2) / 10))
    fade_out = 1 - min(1, max(0, (y - 42) / 16))
    return mix(c, '#7CC8EE', 0.26 * min(1, light) * fade_in * fade_out)


b.add(paint(backdrop, step=2), 'bg', only='face')
# Art version: the sunbeams reach all the way up to the surface.
b.art(paint(lambda x, y: backdrop(x, y, True), step=2), 'bg')

# ---- the reef on the sand (static)
reef = Grid()
REEF = {
    # sea fan
    "f": "#6A2464", "F": "#A8449A", "G": "#DE78C6",
    # brain coral
    "q": "#7E5020", "Q": "#BC7E2C", "w": "#E2AA48", "W": "#F6D27A",
    # staghorn
    "s": "#5D46A8", "S": "#8E72DC", "T": "#C8B4F8",
    # tube sponges
    "o": "#8A3018", "O": "#D9622E", "P": "#F59048", "i": "#4A1A10",
    # anemone
    "r": "#9E2838", "R": "#E0485A", "a": "#FF9AA2",
    # table coral
    "t": "#2F7A6E", "u": "#4FA894", "v": "#86D6BC",
    # sea grass
    "g": "#2E7A50", "h": "#4FA868",
    # starfish, shell
    "x": "#E85A30", "X": "#FFAA68", "c": "#F2E6D6",
}

# Sea fan on the left: a lattice fan on a short stem.
FX, FY = 6, base_y(6)
for y in range(FY - 17, FY - 2):
    for x in range(-1, 15):
        dx, dy = (x - FX) / 7.5, (FY - 3 - y) / 14.5
        if dx * dx + (dy - 0.15) ** 2 * 0.9 <= 1 and dy >= 0:
            edge = dx * dx + (dy - 0.15) ** 2 * 0.9 > 0.72
            rib = abs(math.atan2(x - FX, FY - 3 - y) * 5) % 1.0 < 0.28
            if edge:
                reef.set(x, y, 'G' if (x + y) % 2 == 0 or noise(x, y, 3) < 0.5 else 'F')
            elif rib:
                reef.set(x, y, 'F')
            elif (x + y) % 2 == 0:
                reef.set(x, y, 'f' if noise(x, y, 6) < 0.6 else 'F')
for y in range(FY - 3, FY + 1):
    reef.set(FX, y, 'f')
reef.set(FX + 1, FY, 'f')

# Brain coral: a ridged dome.
bx = 22
by = base_y(bx) + 1
for y in range(by - 8, by + 1):
    for x in range(bx - 9, bx + 10):
        if ((x - bx) / 8.4) ** 2 + ((y - by) / 7.4) ** 2 <= 1 and y <= base_y(x):
            ridge = math.sin((x - bx) * 1.25 + math.sin((y - by) * 1.0) * 2.2)
            lit = -(x - bx) / 7 - (y - by + 3) / 4
            if ridge > 0.6:
                c = 'q' if lit < 0.6 else 'Q'
            else:
                c = 'W' if lit > 1.0 else 'w' if lit > 0.0 else 'Q'
            reef.set(x, y, c)

# Staghorn coral: antlers.
stag = Grid()


def antler(g, x, y, ang, length, depth):
    for i in range(length):
        x += math.cos(ang)
        y -= math.sin(ang)
        g.set(x, y, 'S')
    g.set(x, y, 'T')
    if depth < 2:
        sp = 0.6 if depth % 2 == 0 else -0.6
        antler(g, x, y, ang + sp, length - 1, depth + 1)
        antler(g, x, y, ang - sp * 0.45, length - 1, depth + 1)


for sx, ang, ln in [(33, 2.0, 4), (35, 1.6, 6), (37, 1.2, 5), (39, 1.5, 4), (41, 1.9, 3)]:
    antler(stag, sx, base_y(sx), ang, ln, 0)
for (x, y) in stag.lit():
    if stag.get(x + 1, y) == '.' and stag.get(x, y) == 'S':
        stag.set(x, y, 's')
for (x, y) in stag.lit():
    reef.set(x, y, stag.get(x, y))

# Tube sponges in front of it.
for tx, h in [(44, 7), (47, 9), (50, 6)]:
    top = base_y(tx) - h
    for y in range(top, base_y(tx) + 1):
        reef.set(tx - 1, y, 'P')
        reef.set(tx, y, 'O')
        reef.set(tx + 1, y, 'o')
    reef.set(tx, top, 'i')
    reef.set(tx - 1, top, 'P')
    reef.set(tx + 1, top, 'O')

# Pink anemone between the dome and the antlers.
ax = 29
ay = base_y(ax)
for dx, h in [(-3, 2), (-2, 4), (-1, 3), (0, 5), (1, 3), (2, 5), (3, 3), (4, 2)]:
    for y in range(ay - h, ay + 1):
        reef.set(ax + dx, y, 'a' if y == ay - h else ('R' if dx % 2 == 0 else 'r'))
reef.hline(ax - 2, ax + 3, ay, 'r')
reef.hline(ax - 1, ax + 2, ay - 1, 'R')

# Sea grass tufts.
for gx in (14,):
    gy = base_y(gx)
    for dx, h in [(-1, 3), (0, 5), (1, 4)]:
        for y in range(gy - h, gy + 1):
            reef.set(gx + dx + (dx if y < gy - 3 else 0), y, 'h' if y < gy - 2 else 'g')

# A starfish and a shell on the sand.
reef.blit([".X.",
           "xXx",
           "x.x"], 26, 60)
reef.blit(["cc"], 38, 61)
b.add(sprite(reef, REEF), 'deco')


# ---- kelp on the right edge, swaying from the root up
KELP = {"k": "#4A4616", "K": "#6E6A22", "L": "#9A9234", "M": "#C4B850", "B": "#D8CC6A"}
STALKS = [(58, 3, 0.0, 0), (61, 13, 0.3, 1), (55, 33, 0.55, 2)]


def kelp(g, k, u):
    for sx, top, ph, seed in STALKS:
        root = base_y(sx)
        H = root - top
        pts = []
        for y in range(root, top - 1, -1):
            h = (root - y) / H
            dx = 1.5 * h ** 1.4 * wave(u, ph - h * 0.4)
            pts.append((sx + dx, y, h))
        for x, y, h in pts:
            g.set(x, y, 'k' if h < 0.1 else 'K')
        # leaf blades on alternating sides, trailing up and out, each a little different
        for i, (x, y, h) in enumerate(pts):
            n = root - y
            if n < 3 or n % 3 != (seed % 3) or y <= top + 1:
                continue
            side = 1 if (n // 3 + seed) % 2 else -1
            length = 3 + int(noise(n, seed, 2) * 2.2)
            tilt = 0.6 * wave(u, ph - h * 0.4 + 0.1)
            for j in range(1, length + 1):
                bx = x + side * j * 0.8 + tilt * j * 0.25
                by = y - j * 0.85
                g.set(bx, by, 'M' if j == length else 'L')
            g.set(x + side, y, 'B' if h > 0.2 else 'L')
        g.set(sx, root, 'k')


b.add(anim_sprite(frames_of(kelp), KELP), 'anim')


# ---- a sea turtle gliding in place, flippers stroking slowly
TURTLE = {"r": "#2C3E1A", "S": "#4E6A2C", "h": "#82983E", "H": "#B4BC62",
          "p": "#C9C07A", "k": "#6E8A64", "K": "#A2BC92", "e": "#121A0C"}

SHELL = ["....rrrrrrr.....",
         "..rrhhShhShhr...",
         ".rHhhShhhShhhr..",
         "rhHhSShhSShhhSr.",
         "rhhSShhhShhhSSr.",
         "rShhhShhhShSSSr.",
         ".pppppppppppppp."]


def turtle(g, k, u):
    ox, oy = 13, 31 + round(1.0 * math.sin(2 * math.pi * u))
    sw = wave(u, 0.0)
    # far-side flipper, behind the shell
    g.set(ox + 5 - round(sw), oy + 7, 'k')
    g.blit(SHELL, ox, oy)
    # head on a short neck, forward (right)
    g.blit([".KKK.",
            "kKKeK",
            "kkKKK",
            ".kk.."], ox + 14, oy + 2)
    # near front flipper: a paddle sweeping slowly back and forth
    fx, fy = ox + 11, oy + 7
    tx, ty = fx - 6 - 1.6 * sw, fy + 3 - 1.4 * sw
    for i in range(7):
        t = i / 6
        x = fx + (tx - fx) * t
        y = fy + (ty - fy) * t
        g.set(x, y, 'K')
        if t < 0.75:
            g.set(x + 1, y, 'k')
        if 0.2 < t < 0.6:
            g.set(x, y - 1, 'K')
    # rear flipper
    rs = round(0.8 * wave(u, 0.5))
    g.set(ox + 1, oy + 7, 'k')
    g.set(ox, oy + 7 + max(0, rs), 'K')
    g.set(ox - 1, oy + 7 + max(0, rs), 'k')


b.add(anim_sprite(frames_of(turtle), TURTLE), 'anim')

# ---- a small school of yellow fish holding station
FISH = {"y": "#FFD84A", "Y": "#FFF09A", "o": "#E8A020", "e": "#20180A"}
SCHOOL = [(41, 28), (35, 30), (46, 31), (40, 33), (34, 36), (45, 37)]


def school(g, k, u):
    sx = round(1.2 * wave(u))
    for i, (fx, fy) in enumerate(SCHOOL):
        x = fx + sx
        y = fy + round(0.7 * wave(u, 0.25 + 0.06 * i))
        flick = ((k + i * 3) // 4) % 2
        # facing left: eye at the front, forked tail behind
        g.blit([".Yy." + ("o" if flick else "."),
                "eyyyo",
                ".yy." + ("." if flick else "o")], x, y)


b.add(anim_sprite(frames_of(school), FISH), 'anim')

# Art version: a manta ray far off in the open blue, wing tips flexing slowly.
MANTA = {"m": "#1C3352", "M": "#2A4A70", "w": "#7E9AB6", "h": "#14263E"}


def manta(g, k, u):
    cx, cy = 29, 11 + round(0.6 * wave(u, 0.6))
    flap = 1.6 * wave(u)
    for dx in range(-9, 10):
        t = abs(dx) / 9
        lift = flap * t ** 1.6 - 1.0 * t
        thick = 3 if t < 0.25 else 2 if t < 0.7 else 1
        top = cy + lift - (0.6 if t < 0.25 else 0)
        for j in range(thick):
            g.set(cx + dx, top + j, 'M' if j == 0 and t < 0.7 else 'm')
    g.set(cx - 1, cy - 2, 'h')
    g.set(cx + 1, cy - 2, 'h')
    g.set(cx, cy + 2, 'w')
    g.set(cx - 1, cy + 2, 'w')
    g.set(cx + 1, cy + 2, 'w')


b.art(anim_sprite(frames_of(manta), MANTA), 'anim')

# Art version: a small jellyfish pulsing in place.
JELLY = {"j": "#E88CC4", "J": "#FFC8E6", "t": "#D89AC8", "T": "#A8709C"}


def jelly(g, k, u):
    squeeze = ((k + 2) // 4) % 2
    x, y = 45, 15 + round(0.8 * wave(u, 0.3))
    if squeeze:  # the bell contracts: narrower and taller
        g.blit([".JJ.",
                "JJjj",
                "jjjj",
                "j..j"], x + 1, y)
        tent = y + 4
    else:
        g.blit([".JJJJ.",
                "JJjjjj",
                "j.jj.j"], x, y + 1)
        tent = y + 4
    for i, tx in enumerate((x + 1, x + 3, x + 5) if not squeeze else (x + 1, x + 3, x + 4)):
        for j in range(4 - (i % 2)):
            g.set(tx + round(0.6 * wave(u, 0.25 * i + j * 0.12)), tent + j, 't' if j < 2 else 'T')


b.art(anim_sprite(frames_of(jelly), JELLY), 'anim')

b.finish("#195FA0", ("#F4FBFF", "#A8E4FF"),
         {"title": "Coral Reef", "category": "nature",
          "description": "A sea turtle glides above a colourful reef while a little school of yellow fish holds "
                         "station in the blue. #ocean #coralreef #pixelart"},
         speed_ms=160)
