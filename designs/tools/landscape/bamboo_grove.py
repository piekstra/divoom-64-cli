import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done)

SLUG = 'bamboo-grove'
TOP, BOT = '#1E3830', '#9CBC94'
BG = {"gradient": [TOP, BOT]}
GROUND = 55

b = Builder(SLUG)

# Mist: a pale band low in the grove.
mist = Grid()
mp = Palette()
for y in range(30, GROUND + 1):
    for x in range(64):
        t = max(0.0, 1 - abs(y - 45) / 10.0) ** 1.5 * 0.35
        if t > 0.02:
            mist.set(x, y, mp(lerp(bg_at(TOP, BOT, y), '#D4E4C8', t)))
b.add(sprite(mist, mp.legend), 'bg')


def far_stalks(y_top, top_fade, seed, count, x_lo, x_hi, col, base_fade, width=1):
    """Thin stalks with nodes, melting into the mist as they rise."""
    g = Grid()
    p = Palette()
    for i in range(count):
        x = int(x_lo + (x_hi - x_lo) * (i + 0.5 * noise(i, 1, seed)) / count)
        node0 = int(noise(i, 2, seed) * 7)
        for y in range(y_top, GROUND + 1):
            rise = (GROUND - y) / (GROUND - y_top)
            t = base_fade + rise ** 1.1 * (1 - base_fade) * top_fade
            c = col
            if (y + node0) % 7 == 0:
                c = lerp(col, '#203020', 0.35)
            for w in range(width):
                cc = c if w == 0 else lerp(c, '#E0F0C0', 0.25)
                g.set(x + w, y, p(lerp(cc, bg_at(TOP, BOT, y), t)))
    return sprite(g, p.legend)


# Far and middle stalks: the face fades them out below the clock; the art lets them rise into the mist.
b.add(far_stalks(26, 1.0, 3, 14, 12, 52, '#5E8A5A', 0.6), 'bg', only='face')
b.art(far_stalks(0, 0.85, 3, 14, 12, 52, '#5E8A5A', 0.6), 'bg')
b.add(far_stalks(26, 1.0, 7, 7, 13, 50, '#3E7238', 0.3, width=2), 'bg', only='face')
b.art(far_stalks(0, 0.75, 7, 7, 13, 50, '#3E7238', 0.3, width=2), 'bg')
# Full-height stalks behind the near ones at the sides.
b.add(far_stalks(0, 0.0, 11, 3, 0, 11, '#3A6A34', 0.25, width=2), 'bg')
b.add(far_stalks(0, 0.0, 13, 3, 54, 64, '#3A6A34', 0.25, width=2), 'bg')

# Mossy ground with fallen leaves.
ground = Grid()
gp = Palette()
for y in range(GROUND - 1, 64):
    for x in range(64):
        edge = GROUND + int(round(0.8 * math.sin(x / 5.0) + 0.5 * math.sin(x / 2.3)))
        if y < edge:
            continue
        depth = max(0.0, (y - GROUND) / (64 - GROUND))
        c = lerp('#56784A', '#2E4A2A', depth ** 0.7)
        v = noise(x, y, 5)
        if v < 0.14:
            c = lerp(c, '#8A9A5A', 0.5)
        elif v > 0.9:
            c = lerp(c, '#1E3420', 0.5)
        ground.set(x, y, gp(c))
b.add(sprite(ground, gp.legend), 'bg')

# Near stalks at the sides sway gently from their roots; leaves sprout from the nodes.
STALK = {'d': '#2C5E28', 'm': '#4C8C36', 'l': '#7CB84C', 'n': '#244C20', 'N': '#B4D870', 'a': '#24521F',
         'b': '#3E8030', 'c': '#6CB04A'}
LEFT = [(1, 3, 64, 0.0, 0.0), (6, 2, 63, 0.9, 0.4), (10, 2, 61, 1.7, 0.75)]
RIGHT = [(60, 3, 64, 0.2, 0.15), (56, 2, 62, 1.2, 0.55), (53, 2, 59, 2.1, 1.0)]


def leaf(g, x, y, ang, ln, droop=0.3):
    """One lance-shaped bamboo leaf: thin at the stem and tip, two pixels thick in the middle."""
    a = math.radians(ang)
    for s_ in range(1, ln + 1):
        f = s_ / ln
        xx = x + math.cos(a) * s_
        yy = y - math.sin(a) * s_ + droop * s_ * f
        g.set(xx, yy, 'c' if f < 0.45 else 'b')
        if 0.25 < f < 0.75:
            g.set(xx, yy + 1, 'a')


def leaf_spray(g, x, y, direction, length, k):
    """A spray of narrow bamboo leaves drooping outward from a node."""
    for ang, dl in [(30, 0), (5, 1), (-25, 0), (-55, -1)]:
        a = ang if direction > 0 else 180 - ang
        leaf(g, x, y, a, length + dl)


def stalk_frames(spec, art):
    def draw(g, k, u):
        for (x0, w, base, phase, lean) in spec:
            amp = 1.3 * math.sin(2 * math.pi * u + phase * 2.2)
            outward = -1 if x0 < 32 else 1
            for y in range(-2, base + 1):
                off = amp * ((base - y) / 66.0) ** 2 + outward * lean * ((base - y) / 66.0)
                xx = x0 + off
                for i in range(w):
                    c = 'l' if i == 0 else 'm' if i < w - 1 else 'd'
                    if x0 > 32:
                        c = 'd' if i == 0 else 'm' if i < w - 1 else 'l'
                    g.set(xx + i, y, c)
                if (y + int(phase * 10)) % 8 == 0:
                    for i in range(w):
                        g.set(xx + i, y, 'n')
                        g.set(xx + i, y - 1, 'N' if i == (0 if x0 < 32 else w - 1) else 'm')
            # leaves at some nodes, drooping outward (inward too below the clock, and in the art)
            for ny in range(2, base - 6, 8):
                y = ny - int(phase * 10) % 8 + 8
                off = amp * ((base - y) / 66.0) ** 2 + outward * lean * ((base - y) / 66.0)
                xx = x0 + off + (w - 1 if x0 > 32 else 0)
                if noise(x0, y, 3) < 0.55:
                    leaf_spray(g, xx + outward, y, outward, 4, k)
                inward_ok = y > 30 or art and 6 < y < 24
                if inward_ok and noise(x0, y, 4) < (0.6 if art and y < 26 else 0.35):
                    leaf_spray(g, xx - outward, y, -outward, 5 if art and y < 26 else 4, k)
    return frames_of(draw)


b.add(anim_sprite(stalk_frames(LEFT, False), STALK), 'anim', only='face')
b.add(anim_sprite(stalk_frames(RIGHT, False), STALK), 'anim', only='face')
b.art(anim_sprite(stalk_frames(LEFT, True), STALK), 'anim')
b.art(anim_sprite(stalk_frames(RIGHT, True), STALK), 'anim')

# A few young shoots on the ground.
shoots = Grid()
for x, h in [(19, 4), (21, 2), (45, 3), (47, 5)]:
    for y in range(GROUND + 2 - h, GROUND + 2):
        shoots.set(x, y, 'm' if y > GROUND - h + 2 else 'l')
    shoots.set(x, GROUND + 2 - h - 1, 'N')
b.add(sprite(shoots, STALK), 'deco')

# A panda sits munching: it lifts a stalk to its mouth, bites, lowers it and chews.
PANDA = {'k': '#18181E', 'K': '#34343E', 'w': '#E6E6DA', 'W': '#B2B4A6', 'e': '#F4F4EC', 'n': '#101014',
         'm': '#6A3434', 'g': '#5E9E3A', 'G': '#94CC5E', 'l': '#3E7E2E', 'L': '#6AAE44', 'p': '#5A4E4A'}
HEAD = [
    "..kk.........kk...",
    ".kkkk.......kkkk..",
    ".kkkwwwwwwwwwkkk..",
    "...wwwwwwwwwwwW...",
    "..wwkkwwwwwkkwwW..",
    "..wkkekwwwkekkwW..",
    "..wkkkkwwwkkkkwW..",
    "..wwwwwwnnwwwwwW..",
    "...wwwwwwwwwwwW...",
    "....WwwwwwwwwW....",
]
BODY = [
    "...kkkkwwwwkkkk...",
    "..kkkkkwwwwwkkkk..",
    "..kkkwwwwwwwwkKk..",
    "..kkwwwwwwwwwwkKk.",
    "...wwwwwwwwwwwkkk.",
    "...wwwwwwwwwwwkkk.",
    "...WwwwwwwwwwwWkk.",
    ".kkkkkwwwwwwkkkkk.",
    "kkKkkkkWwwwkkkkKkk",
    "kpkpkk......kkpkpk",
]
#        k: 0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
LOWER = [0, 0, 0, 0, 0, 0, 1, 2, 3, 3, 3, 3, 3, 2, 1, 0]
MOUTH = [0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0]
PX, PY = 23, GROUND - 19


def panda(g, k, u):
    ox, oy = PX, PY
    g.blit(HEAD, ox, oy)
    if MOUTH[k]:
        g.blit(["mm"], ox + 8, oy + 8)
    g.blit(BODY, ox, oy + 10)
    top = (ox + 7, oy + 8 + LOWER[k])
    bot = (top[0] - 5, top[1] + 9)
    g.line(bot[0], bot[1], top[0], top[1], 'g')
    g.line(bot[0] + 1, bot[1], top[0] + 1, top[1], 'G')
    g.blit(["l..", "Ll.", ".L."], bot[0] - 2, bot[1] - 1)
    px, py = top[0] - 2, top[1] + 3
    sx, sy = ox + 3, oy + 11
    for t in range(11):
        g.rect(int(round(sx + (px - sx) * t / 10)), int(round(sy + (py - sy) * t / 10)), 2, 2, 'k')
    g.rect(px - 1, py - 1, 3, 3, 'k')
    g.set(px + 1, py - 1, 'K')


b.add(anim_sprite(frames_of(panda), PANDA), 'anim')

# Art version: two slender culms arch in from above, leaves dangling along them.
arch = Grid()
for (x0, y0, cx, cy, x1, y1, side) in [(12, -2, 18, 2, 31, 8, 1), (53, -2, 48, 2, 41, 6, -1)]:
    prev = None
    n = 40
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
        arch.set(x, y, 'm')
        if i % 5 == 3 and t > 0.15:
            for j, ang in enumerate((-70, -35)):
                a_ = ang if side > 0 else 180 - ang
                leaf(arch, x, y, a_ + (8 if i % 10 == 3 else -8) * side, 5 + j, droop=0.2)
    tip_x, tip_y = x1, y1
    leaf(arch, tip_x, tip_y, -20 if side > 0 else 200, 4, droop=0.3)
b.art(sprite(arch, STALK), 'deco')

done(b, BG, ('#F2F8EA', '#C6E2B6'),
     {"title": "Bamboo Grove", "category": "nature",
      "description": "A panda sits munching bamboo while tall stalks sway in the misty grove. "
                     "#panda #bamboo #pixelart"},
     speed_ms=150, zoom_frames=(0, 9))
