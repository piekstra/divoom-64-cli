import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done)

SLUG = 'marsh-sunrise'
TOP, BOT = '#2C3A70', '#F2A27C'
BG = {"gradient": [TOP, BOT]}
HORIZON = 40
SUN = (38, 38)

b = Builder(SLUG)


def sky_at(x, y):
    """The dawn sky with the sunrise glow, as drawn above the horizon."""
    c = bg_at(TOP, BOT, y)
    d = math.hypot((x - SUN[0]) / 1.6, y - SUN[1])
    rise = min(1.0, max(0.0, (y - 26) / 9.0))
    g = max(0.0, 1 - d / 18.0) ** 1.5 * rise
    c = lerp(c, '#FFC890', g * 0.8)
    band = max(0.0, 1 - (HORIZON - y) / 8.0) * rise
    return lerp(c, '#FFB07C', band * 0.35)


# Sunrise glow over the horizon.
glow = Grid()
gp = Palette(q=2)
for y in range(26, HORIZON):
    for x in range(64):
        glow.set(x, y, gp(sky_at(x, y)))
b.add(sprite(glow, gp.legend), 'bg')

# The sun, half risen behind the far shore.
sun = Grid()
for y in range(30, HORIZON + 1):
    for x in range(30, 47):
        d = math.hypot(x - SUN[0], y - SUN[1])
        if d <= 5.6:
            sun.set(x, y, 'c' if d < 3.8 else 'r' if d < 4.8 else 'o')
b.add(sprite(sun, {'c': '#FFF2C8', 'r': '#FFE29A', 'o': '#FFC878'}), 'bg')

# Art version: thin cloud streaks lit pink and gold from below, and a few birds crossing.
clouds = Grid()
for cx, cy, rx, ry in [(24, 13, 8, 1.3), (30, 12, 5, 1.6), (43, 8, 6, 1.2), (47, 19, 5, 1.1), (19, 21, 4, 1.0),
                       (38, 17, 3, 0.9)]:
    clouds.ellipse(cx, cy, rx, ry, 'm')
for x, y in clouds.lit():
    below = clouds.get(x, y + 1) == '.'
    above = clouds.get(x, y - 1) == '.'
    clouds.set(x, y, 'g' if below else 'v' if above else 'm')
b.art(sprite(clouds, {'v': '#6E5C8C', 'm': '#9A7898', 'g': '#F4B096'}), 'deco')
birds = Grid()
for x, y in [(33, 24), (37, 22), (30, 26)]:
    birds.blit(["k.k", ".k."], x - 1, y)
b.art(sprite(birds, {'k': '#3A2E4A'}), 'deco')

# Far shore: a low, hazy line of trees.
shore = Grid()
sp = Palette()
for x in range(64):
    clump = 0.6 + 0.6 * smooth(x, 3, 2.0)
    for cx, w, h in [(16, 6, 3.2), (24, 3, 1.8), (50, 7, 3.8), (58, 4, 2.4)]:
        if abs(x - cx) < w:
            clump = max(clump, h * math.sqrt(1 - ((x - cx) / w) ** 2))
    top = int(round(HORIZON - 1 - clump))
    for y in range(top, HORIZON + 1):
        c = '#5A3E62' if y > top else '#7A5270'
        if abs(x - SUN[0]) < 8 and y == top:
            c = '#C07070'
        shore.set(x, y, sp(c))
b.add(sprite(shore, sp.legend), 'bg')

# Open water mirroring the sky, the sun's path laid across it in broken dashes.
water = Grid()
wp = Palette(q=2)
for y in range(HORIZON + 1, 64):
    my = 2 * HORIZON - y
    for x in range(64):
        src = sky_at(x, max(26, my)) if my >= 26 else bg_at(TOP, BOT, my)
        c = lerp(src, '#2A3060', 0.18 + (y - HORIZON) / 24.0 * 0.35)
        if (y + int(smooth(x, y, 3.0) * 3)) % 4 == 0 and smooth(x, y + 7, 4.0) > 0.6:
            c = lerp(c, '#FFD0A0', 0.25)
        water.set(x, y, wp(c))
for y in range(HORIZON + 1, 62):
    t = (y - HORIZON) / 22.0
    if (y - HORIZON) % 2 == 0 and noise(1, y, 5) > 0.2:
        continue
    half = 1.5 + t * 4.0 + (noise(0, y, 6) - 0.5) * 2.5
    off = (noise(2, y, 6) - 0.5) * 2.0
    for x in range(int(round(SUN[0] + off - half)), int(round(SUN[0] + off + half)) + 1):
        if noise(x, y, 7) < 0.85 - t * 0.3:
            water.set(x, y, wp('#FFE6A8' if t < 0.25 else '#FFC888' if t < 0.6 else '#E89A78'))
b.add(sprite(water, wp.legend), 'bg')


# Cattails and reeds at both sides sway from their roots, rimmed with the low sun.
def cattails(stalks, blades):
    def draw(g, k, u):
        for (x0, top, lean, ph) in blades:
            amp = 1.4 * math.sin(2 * math.pi * u + ph)
            n = 63 - top
            for i in range(n + 1):
                t = i / n
                x = x0 + lean * t * t + amp * t * t
                c = 'd' if t < 0.35 else 'l' if t < 0.8 else 'r' if i % 2 else 'l'
                g.set(x, 63 - i, c)
        for (x0, top, ph, head) in stalks:
            amp = 1.2 * math.sin(2 * math.pi * u + ph)
            lit = 1 if x0 < SUN[0] else -1
            for y in range(top, 64):
                f = ((63 - y) / (63 - top)) ** 2
                x = x0 + amp * f
                g.set(x, y, 'd' if y > 50 else 's')
                if head and top + 2 <= y <= top + 6:
                    g.set(x, y, 'h')
                    g.set(x + lit, y, 'H' if y < top + 5 else 'h')
            g.set(x0 + amp, top, 'p')
            g.set(x0 + amp, top + 1, 'p')
    return frames_of(draw)


REED = {'s': '#44502C', 'd': '#2A3420', 'l': '#5A6A3C', 'r': '#D8A468', 'h': '#5E3820', 'H': '#B8784A',
        'p': '#6A6A3A'}
LEFT_ST = [(3, 8, 0.0, True), (7, 15, 0.9, True), (9, 24, 1.8, True)]
LEFT_BL = [(1, 12, 1.5, 0.4), (6, 20, -2.5, 1.3), (11, 34, 3.0, 2.2), (4, 28, 2.5, 2.9)]
RIGHT_ST = [(61, 10, 0.5, True), (57, 17, 1.4, True), (54, 25, 2.3, True)]
RIGHT_BL = [(62, 14, -1.5, 0.9), (56, 22, 2.0, 1.8), (52, 34, -3.0, 2.6), (60, 28, -2.5, 0.2)]
b.add(anim_sprite(cattails(LEFT_ST, LEFT_BL), REED), 'anim')
b.add(anim_sprite(cattails(RIGHT_ST, RIGHT_BL), REED), 'anim')

# Two ducks float on the bright water, bobbing out of step, ripples spreading around them.
DUCK = {'k': '#2A2228', 'b': '#4A3A3A', 'g': '#2E4A3A', 'y': '#E0A040', 'r': '#F2B880', 'w': '#E6D2C0',
        'e': '#0C0A0A', 'c': '#6A3A2A', 'q': '#C88A70', 'Q': '#F2C49A'}
DRAKE = [
    "..ggr.......",
    ".ggegr......",
    "yyggg.......",
    "...gg.....k.",
    "...wcbbbbbkr",
    "..ccbbbbbbkk",
    "...kbbbbbbk.",
]
HEN = [
    "..bbr.......",
    ".bbebr......",
    "yybbb.......",
    "...bb.......",
    "...bcbbbbbbr",
    "..ccbbbbbbbb",
    "...kbbbbbbk.",
]


def flip(rows):
    return [r[::-1] for r in rows]


DUCKS = [(DRAKE, 17, 49, 0), (HEN, 35, 53, 8)]
BOBS = [0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0]


def ducks(g, k, u):
    for rows, x0, y0, ph in DUCKS:
        cx, cy = x0 + 6.0, y0 + 6.5
        for i in range(2):
            v = (u + i * 0.5 + ph / 16) % 1.0
            if v > 0.8:
                continue
            rx, ry = 7 + 3 * v, 1.4 + 1.0 * v
            ch = 'Q' if v < 0.4 else 'q'
            for a in range(0, 360, 4):
                t = math.radians(a)
                x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
                if y < cy - 0.3 or (a // 4) % 4 == 3:
                    continue
                g.set(x, y, ch)
        g.blit(rows, x0, y0 + BOBS[(k + ph) % 16])


b.add(anim_sprite(frames_of(ducks), DUCK), 'anim')

done(b, BG, ('#FFF6EA', '#FFDCC4'),
     {"title": "Marsh at Sunrise", "category": "nature",
      "description": "The sun rises pink and gold over a quiet marsh where two ducks float among the cattails. "
                     "#marsh #sunrise #pixelart"},
     speed_ms=170, zoom_frames=(0, 6))
