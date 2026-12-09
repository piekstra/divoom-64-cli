import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done, render_now, light_sprite)

SLUG = 'redwood-forest'
TOP, BOT = '#1A2B27', '#8A9470'     # dim canopy light above, warm haze low down
BG = {"gradient": [TOP, BOT]}
FLOOR = 48                           # where the far forest floor meets the haze

b = Builder(SLUG)

# Haze: a soft brighter glow low in the middle where the light comes through.
haze = Grid()
hp = Palette()
for y in range(27, FLOOR + 2):
    for x in range(12, 53):
        d = math.hypot((x - 32) / 19.0, (y - 44) / 10.0)
        if d < 1.0:
            t = (1 - d) ** 1.4 * 0.32
            haze.set(x, y, hp(lerp(bg_at(TOP, BOT, y), '#D8D2A4', t)))
b.add(sprite(haze, hp.legend), 'bg')

# Far trunks melting up into the haze; nearer ones darker and wider. The face fades them out
# before the clock; the art version lets them rise faintly to the canopy.
FAR = [(13, 2, 47, 0.45), (17, 2, 46, 0.75), (21, 3, 46, 0.62), (26, 2, 46, 0.85), (30, 2, 46, 0.8),
       (35, 3, 46, 0.6), (40, 2, 46, 0.85), (44, 2, 46, 0.72), (48, 4, 48, 0.38)]


def far_trunks(y_top, top_fade):
    far = Grid()
    fp = Palette()
    for x0, w, base, depth in FAR:
        for y in range(y_top, base + 1):
            rise = (base - y) / (base - y_top)
            t = depth * 0.5 + rise ** 1.2 * (1 - depth * 0.5) * top_fade
            for i in range(w):
                col = '#5E3A2E' if i < w - 1 or w == 1 else '#7E5444'
                if w >= 3 and i == 0:
                    col = '#4E3026'
                far.set(x0 + i, y, fp(lerp(col, bg_at(TOP, BOT, y), t)))
    return sprite(far, fp.legend)


b.add(far_trunks(26, 1.0), 'bg', only='face')
b.art(far_trunks(0, 0.8), 'bg')

# The forest floor: hazy olive far off, a carpet of redwood sorrel in the middle, dark duff in front.
floor = Grid()
flp = Palette()
for y in range(FLOOR - 2, 64):
    for x in range(64):
        edge = FLOOR - 1 + int(round(1.0 * math.sin(x / 6.0) + 0.7 * math.sin(x / 2.7 + 1)))
        if y < edge:
            continue
        depth = (y - FLOOR + 2) / (64 - FLOOR + 2)
        duff = lerp('#6A5840', '#3A2418', depth ** 0.6)
        sorrel = max(0.0, 1 - abs(y - 54) / 5.5) * (0.55 + 0.45 * smooth(x, 21, 5.0))
        v = noise(x, y, 4)
        base = lerp(duff, '#4E7A34' if v < 0.55 else '#3A6428', min(1.0, sorrel * 1.3))
        if sorrel > 0.35 and v > 0.86:
            base = '#78A64A'
        lightpool = max(0.0, 1 - math.hypot((x - 33) / 16.0, (y - 55) / 4.5))
        base = lerp(base, '#B0A060', lightpool * 0.28)
        if v < 0.12:
            base = lerp(base, '#20140C', 0.45)
        floor.set(x, y, flp(base))
b.add(sprite(floor, flp.legend), 'bg')

# Soft light shafts slanting down from the canopy, composited onto the haze and floor.
SHAFTS = [(13, 3.0, 0.85, 61), (39, 3.5, 0.9, 61), (27, 2.0, 0.55, 40)]


def shafts(y_top, art):
    under = render_now(b, BG, art=art)
    alpha = [[0.0] * 64 for _ in range(64)]
    for x_top, width, strength, y_end in SHAFTS:
        for y in range(y_top, y_end):
            cx = x_top + (y - 26) * 0.26
            fade_in = min(1.0, (y - y_top) / 10.0) ** 1.5
            fade_out = min(1.0, (y_end - y) / (6.0 if y_end > 50 else 9.0))
            for x in range(int(cx - width) - 1, int(cx + width) + 2):
                if not 12 <= x <= 52:
                    continue
                edge = 1 - abs(x - cx) / (width + 0.5)
                if edge > 0:
                    alpha[y][x] = min(0.6, alpha[y][x] + 0.42 * strength * fade_in * fade_out * edge ** 0.9)
    lg, legend = light_sprite(under, alpha, '#FFF0C0')
    return sprite(lg, legend)


b.add(shafts(26, False), 'light', only='face')
b.art(shafts(2, True), 'light')

# The two giant redwoods at the sides: deep vertical furrows, flaring roots, lit on the inner edge.
BARK = ['#2A100A', '#481A10', '#682816', '#8A3820', '#AA4C2A', '#C86A3C', '#DC8A54']


def giant(g, pal, x_left, x_right, base_y, flare_out, lit_side, k):
    for y in range(0, base_y + 1):
        flare = max(0.0, (y - (base_y - 10)) / 10.0) ** 2 * flare_out
        if lit_side == 'right':
            xl, xr = x_left - flare * 0.2, x_right + flare
        else:
            xl, xr = x_left - flare, x_right + flare * 0.2
        xl, xr = int(round(xl)), int(round(xr))
        w = max(1, xr - xl)
        for x in range(xl, xr + 1):
            t = (x - xl) / w
            lit = t if lit_side == 'right' else 1 - t
            wob = 0.9 * math.sin(y / 9.0 + x * 0.7 + k) + 0.4 * math.sin(y / 3.1 + x)
            ridge = smooth(x * 1.0 + wob * 0.6, k, 1.35)
            v = 0.12 + lit * 0.62 + (ridge - 0.5) * 0.42 + (noise(x, y // 5, k) - 0.5) * 0.08
            i = max(0, min(5, int(v * 6)))
            if lit > 0.9 and ridge > 0.45:
                i = 6 if noise(x, y // 2, 8) < 0.55 else 5
            g.set(x, y, pal(lerp(BARK[i], '#140C0A', max(0.0, (14 - y) / 14.0) * 0.55)))
        if y > base_y - 2:
            for x in range(xl, xr + 1):
                if noise(x, y, 3) < 0.45:
                    g.set(x, y, pal(BARK[0]))


trees = Grid()
tp = Palette()
giant(trees, tp, -1, 10, 62, 5, 'right', 11)
giant(trees, tp, 54, 64, 61, 5, 'left', 5)
b.add(sprite(trees, tp.legend), 'deco')

# Art version: two redwood limbs grow out of the giant trunks, thick at the collar and tapering
# inward, flat sprays of needles along their outer reach.
boughs = Grid()
for (x0, y0, x1, y1, k) in [(7, 8, 26, 12, 1), (57, 14, 40, 18, 2)]:
    n = abs(x1 - x0) * 2
    line = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t - 1.2 * t + 2.4 * t * t
        line.append((x, y, t))
    # needles first, so the limb reads on top of them near the trunk
    for x, y, t in line[::2]:
        if t < 0.32:
            continue
        xi, yi = int(round(x)), int(round(y))
        reach = 2.4 + 2.0 * math.sin(math.pi * min(1.0, (t - 0.32) / 0.7))
        for dx in range(-5, 6):
            for dy in range(-3, 5):
                d = (dx / (reach + 0.5)) ** 2 + ((dy - 0.5) / 2.5) ** 2
                if d <= 1.0 and noise(xi + dx, yi + dy, k) < 0.9:
                    yy = yi + dy
                    c = 'h' if dy <= -2 else 'm' if dy <= 1 else 'd'
                    if noise(xi + dx, yy, k + 4) < 0.18:
                        c = 'd' if c != 'd' else 'k'
                    cur = boughs.get(xi + dx, yy)
                    order = '.kdmh'
                    if cur not in order or order.index(c) > order.index(cur):
                        boughs.set(xi + dx, yy, c)
    # the limb: three bark tones, lit along its top, thinning from 4 px at the collar to 1 at the tip
    for x, y, t in line:
        if t > 0.9:
            break
        th = 4.0 - 3.2 * t
        top = y - th / 2
        for j in range(int(round(th))):
            yy = int(round(top + j))
            c = 'c' if j == 0 else 'a' if j == int(round(th)) - 1 and th > 1.5 else 'b'
            boughs.set(int(round(x)), yy, c)
b.art(sprite(boughs, {'a': '#3E160E', 'b': '#6A2A18', 'c': '#A04A2A', 'k': '#162C1C', 'd': '#1E3A24',
                      'm': '#2E5432', 'h': '#4A7A40'}), 'deco')

# Sword ferns: arching fronds with leaflets, in clumps on the floor.
FERN = {'k': '#123018', 'd': '#22522A', 'm': '#357432', 'l': '#589A40', 'h': '#86C058'}


def frond(g, x0, y0, ang, length, droop):
    a = math.radians(ang)
    pts = []
    for s in range(length + 1):
        f = s / length
        x = x0 + math.cos(a) * s
        y = y0 - math.sin(a) * s + droop * f * f * length
        pts.append((int(round(x)), int(round(y)), f))
    for x, y, f in pts:
        g.set(x, y, 'm' if f < 0.6 else 'l')
    for x, y, f in pts[1:-1]:
        if 0.15 < f < 0.9:
            g.set(x, y + 1, 'd')
            if noise(x, y, 11) < 0.5:
                g.set(x, y - 1, 'l' if f < 0.7 else 'h')


def fern(g, x, y, scale=1.0):
    for ang, ln, dr in [(165, 8, 0.45), (138, 9, 0.35), (112, 8, 0.2), (90, 7, 0.1), (68, 8, 0.2),
                        (42, 9, 0.35), (15, 8, 0.45)]:
        frond(g, x, y, ang, max(3, int(round(ln * scale))), dr)
    g.hline(x - 1, x + 1, y, 'k')


ferns = Grid()
fern(ferns, 17, 59, 0.7)
fern(ferns, 50, 58, 0.65)
fern(ferns, 6, 64, 1.0)
fern(ferns, 58, 64, 0.95)
fern(ferns, 26, 64, 0.5)
b.add(sprite(ferns, FERN), 'deco')

# A doe stands in the clearing: an ear flicks back once, later the tail.
DEER = {'b': '#8C5A34', 's': '#6A4024', 'h': '#A8714A', 'w': '#E4D6BE', 'n': '#1E120C', 'e': '#140C08',
        'i': '#D8B494', 'k': '#22140C', 't': '#F4EEE2', 'd': '#5E3A22', 'l': '#B88456'}
DOE = [
    "......s..s...........",
    ".....sis.is..........",
    ".....sis.is..........",
    "......ssss...........",
    "....hhhhhh...........",
    "..hhhehhhh...........",
    "nhhhhhhhh............",
    ".wwhhhhh.............",
    "...wwhhhh............",
    ".....hhhhs...........",
    "......hhhhs..........",
    ".......lhhhlllllll...",
    ".......hbbbbbbbbbbbt.",
    "........bbbbbbbbbbbbt",
    "........bbbbbbbbbbbb.",
    ".........sbbbbbbbbs..",
    ".........bdd...bbbd..",
    ".........b.d...b..d..",
    ".........b.d..b...d..",
    ".........b.d..b...d..",
    ".........b.d..b...d..",
    ".........k.k..k...k..",
]


def pose(k):
    rows = list(DOE)
    if k in (4, 6):        # ear swinging back and returning
        rows[0], rows[1], rows[2] = "......s..............", ".....sis.ssi.........", ".....sisss..........."
    elif k == 5:           # ear laid back
        rows[0], rows[1], rows[2] = "......s..............", ".....sis..ssi........", ".....sis.ss.........."
    elif k in (11, 12):    # tail flicks up
        rows[12], rows[13], rows[14] = (".......hbbbbbbbbbbbbt", "........bbbbbbbbbbbbt",
                                        "........bbbbbbbbbbbb.")
    return rows


def deer(g, k, u):
    g.blit(pose(k), 21, 35)


b.add(anim_sprite(frames_of(deer), DEER), 'anim')

# Dust motes drift slowly down through the light, fading in and out.
MOTES = [(15, 31, 0.0), (43, 33, 0.35), (15, 42, 0.6), (46, 43, 0.15)]


def motes(g, k, u):
    for x0, y0, ph in MOTES:
        v = (u + ph) % 1.0
        x = x0 + 0.8 * math.sin(2 * math.pi * v)
        y = y0 + 6 * v
        level = min(v, 1 - v) * 2
        if level > 0.12:
            g.set(x, y, 'm' if level > 0.45 else 'f')


b.add(anim_sprite(frames_of(motes), {'m': '#FFF2C8', 'f': '#C9C29A'}), 'anim')

done(b, BG, ('#FFF1D2', '#E6D49E'),
     {"title": "Redwood Forest", "category": "nature",
      "description": "Sunlight slants between giant redwoods while a deer stands quietly among the ferns. "
                     "#redwoods #forest #pixelart"},
     speed_ms=160, zoom_frames=(0, 5))
