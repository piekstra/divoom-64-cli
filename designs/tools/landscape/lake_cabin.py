import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forests_kit import (Builder, Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES, lerp, bg_at,
                         Palette, done, render_now, light_sprite)

SLUG = 'lake-cabin'
TOP, BOT = '#1A1E44', '#B87070'
BG = {"gradient": [TOP, BOT]}
HORIZON = 39
WATERLINE = 53   # where the moose stands knee-deep, nearer than the cabin

b = Builder(SLUG)

# The afterglow low over the far shore.
glow = Grid()
gp = Palette()
for y in range(26, HORIZON + 1):
    t = ((y - 26) / (HORIZON - 26)) ** 1.6
    for x in range(64):
        side = 1 - abs(x - 40) / 60.0
        glow.set(x, y, gp(lerp(bg_at(TOP, BOT, y), '#F0A070', t * 0.75 * side)))
b.add(sprite(glow, gp.legend), 'bg')

# Moon and a few early stars in the right-hand corner.
sky = Grid()
sky.ellipse(57, 6, 3.2, 3.2, 'm')
sky.ellipse(58.6, 5.2, 2.8, 2.8, '.')
for (x, y) in [(x, y) for (x, y) in sky.lit()]:
    pass
cres = Grid()
for y in range(1, 12):
    for x in range(52, 63):
        inside = math.hypot(x - 57, y - 6) <= 3.3
        cut = math.hypot(x - 58.7, y - 5.0) <= 2.9
        if inside and not cut:
            cres.set(x, y, 'm' if x < 56 else 'M')
for x, y in [(61, 14), (54, 12), (62, 2)]:
    cres.set(x, y, 's')
b.add(sprite(cres, {'m': '#F6EAC8', 'M': '#D8C8A6', 's': '#B8A8C8'}), 'deco')

# Art version: faint stars over the dusk, and a skein of geese crossing the afterglow.
stars = Grid()
for x, y, c in [(16, 3, 'f'), (25, 9, 'g'), (34, 2, 'f'), (44, 7, 'g'), (21, 15, 'g'), (48, 13, 'f'),
                (38, 12, 'g'), (29, 5, 'g')]:
    stars.set(x, y, c)
b.art(sprite(stars, {'f': '#C8BCE0', 'g': '#8A80AC'}), 'deco')
geese = Grid()
for gx, gy in [(27, 17), (31, 15), (35, 13), (31, 20), (36, 22)]:
    geese.blit(["k.k", ".k."], gx - 1, gy)
b.art(sprite(geese, {'k': '#2A2238'}), 'deco')

# Far shore: a ragged line of pine silhouettes, and their reflection.
FAR = '#2A2442'
far = Grid()
fp = Palette()
tops = {}
for x in range(64):
    tree = abs(math.sin(x * 0.9 + 1.3)) ** 3 * 4 + abs(math.sin(x * 0.37)) * 2
    top = int(round(HORIZON - 3 - tree - 1.5 * smooth(x, 4, 6.0)))
    if 12 <= x <= 52:
        top = max(top, 27)
    tops[x] = top
    for y in range(top, HORIZON):
        far.set(x, y, fp(lerp(FAR, '#4A3A5A', 0.25 if y == top else 0.0)))
b.add(sprite(far, fp.legend), 'bg')

# The lake: the afterglow reflected near the far shore, deepening toward us.
lake = Grid()
lp = Palette()
for y in range(HORIZON, 64):
    d = (y - HORIZON) / (64 - HORIZON)
    for x in range(64):
        c = lerp('#B07078', '#3A3A6A', min(1.0, d * 1.8))
        c = lerp(c, '#22264C', max(0.0, d - 0.5) * 1.4)
        # reflection of the far treeline
        if y - HORIZON < (HORIZON - tops[x]) * 0.7 and y < HORIZON + 6:
            c = lerp(c, FAR, 0.75)
        if (y - HORIZON) % 3 == 1 and smooth(x, y, 4.0) > 0.72 and d < 0.7:
            c = lerp(c, '#E8A890', 0.3 * (1 - d))
        elif (y - HORIZON) % 4 == 2 and smooth(x, y + 40, 5.0) > 0.78:
            c = lerp(c, '#6A6494', 0.35)
        lake.set(x, y, lp(c))
b.add(sprite(lake, lp.legend), 'bg')

# Shores: the cabin's point on the left, a pine bank on the right.
shore = Grid()
sp = Palette()
for x in range(0, 30):
    top = 44 if x < 22 else 44 + (x - 21) * 0.7
    bottom = 48 - max(0, x - 18) * 0.3
    for y in range(int(top), int(bottom) + 1):
        c = '#2E3828' if y < bottom - 1 else '#5A4C48'
        if noise(x, y, 3) < 0.2:
            c = '#3A4630'
        shore.set(x, y, sp(c))
for x in range(52, 64):
    top = 42 - (x - 52) * 0.3
    for y in range(int(top), 52):
        shore.set(x, y, sp('#2A3226' if y < 50 else '#4E4244'))
b.add(sprite(shore, sp.legend), 'bg')

# The log cabin, gable end toward us.
CAB = {'r': '#3A2A2A', 'R': '#6E5250', 'g': '#5E4030', 'G': '#4A3226', 'l': '#7A5236', 'L': '#563A26',
       'j': '#3A2618', 'e': '#A07850', 'd': '#22160E', 'D': '#4A3222', 'w': '#FFD070', 'W': '#FFB040',
       'f': '#5A3E28', 's': '#6A6270', 'S': '#4E4858', 'c': '#2E2A36', 'p': '#6A5A4A'}
cab = Grid()
for y in range(37, 46):
    for x in range(4, 20):
        r = (y - 37) % 2
        cab.set(x, y, 'l' if r == 0 else 'L')
    if (y - 37) % 2 == 1:
        cab.set(3, y, 'e')
        cab.set(20, y, 'e')
    else:
        cab.set(3, y, 'L')
        cab.set(20, y, 'L')
for y in range(30, 37):
    half = (y - 29) * 1.12
    for x in range(int(math.ceil(11.5 - half)), int(11.5 + half) + 1):
        cab.set(x, y, 'g' if x % 2 else 'G')
for i in range(0, 21):
    t = i / 20
    for side in (-1, 1):
        x = 11.5 + side * (t * 10.5)
        y = 28.5 + t * 8.6
        cab.set(x, y, 'R')
        cab.set(x, y + 1, 'r')
cab.set(11, 28, 'R')
cab.set(12, 28, 'R')
# chimney of field stone on the left
for y in range(29, 35):
    cab.set(5, y, 's' if y % 2 else 'S')
    cab.set(6, y, 'S' if y % 2 else 's')
cab.hline(5, 6, 28, 'c')
# door, windows
for y in range(40, 46):
    cab.hline(6, 8, y, 'd')
cab.vline(5, 40, 45, 'f')
cab.vline(9, 40, 45, 'f')
cab.hline(5, 9, 39, 'f')
cab.set(8, 43, 'D')
for y in range(39, 43):
    for x in range(12, 17):
        cab.set(x, y, 'w' if (x + y) % 3 else 'W')
cab.vline(14, 39, 42, 'f')
cab.hline(12, 16, 40, 'f')
cab.hline(11, 17, 38, 'f')
cab.hline(11, 17, 43, 'f')
cab.vline(11, 38, 43, 'f')
cab.vline(17, 38, 43, 'f')
cab.hline(10, 13, 33, 'W')
cab.hline(10, 13, 34, 'w')
cab.hline(2, 21, 46, 'p')
b.add(sprite(cab, CAB), 'deco')

# Warm lamplight spilling from the window onto the logs, the bank and the water.
under = render_now(b, BG)
alpha = [[0.0] * 64 for _ in range(64)]
for y in range(34, 60):
    for x in range(0, 30):
        d = math.hypot((x - 14) / 1.0, (y - 40.5) / 1.0)
        a = max(0.0, 1 - d / 7.0) ** 1.6 * 0.42
        if 38 <= y <= 43 and 11 <= x <= 17:
            a = 0.0
        # the window's reflection: a broken streak down the water
        if y >= 48 and 12 <= x <= 16 and (y + x) % 3 != 0:
            a = max(a, 0.5 * (1 - (y - 48) / 12.0) * (1 - abs(x - 14) / 3.0))
        alpha[y][x] = a
lg, legend = light_sprite(under, alpha, '#FFC070')
b.add(sprite(lg, legend), 'light')

# The dock and the canoe beside it.
DOCK = {'p': '#7A5A3E', 'P': '#9A7650', 'q': '#4A3424', 'o': '#3A281C', 'c': '#B4442E', 'C': '#D46A48',
        'k': '#6E2418', 'y': '#D8B070'}
dock = Grid()
dock.hline(19, 29, 46, 'P')
dock.hline(19, 29, 47, 'q')
for x in range(19, 30, 3):
    dock.set(x, 46, 'p')
for x in (21, 25, 29):
    dock.vline(x, 48, 50, 'o')
canoe = ["C............C",
         "cCCCCCCCCCCCCc",
         ".kccccccccccck.",
         "..kkkkkkkkkkk.."]
dock.blit([r[:15] for r in canoe], 11, 51)
dock.set(17, 51, 'y')
dock.set(22, 51, 'y')
b.add(sprite(dock, DOCK), 'deco')

# Pines on the right bank.
PINE = {'k': '#161424', 'd': '#221E34', 'm': '#2E2A44', 't': '#2A1E18'}
pines = Grid()


def pine(g, cx, top, base, w):
    for y in range(top, base):
        f = (y - top) / (base - top)
        tier = (y - top) % 5
        half = w * f * (0.55 + 0.45 * tier / 4)
        for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
            g.set(x, y, 'm' if x < cx and tier < 2 else 'd' if x <= cx else 'k')
    g.vline(cx, base, base + 2, 't')


pine(pines, 60, 15, 41, 4.5)
pine(pines, 56, 24, 42, 3.2)
pine(pines, 63, 22, 40, 3.5)
b.add(sprite(pines, PINE), 'deco')

# Chimney smoke: a thin wisp rising and bending away up the left corner, gaps drifting upward.
def smoke(g, k, u):
    for y in range(4, 27):
        h = (26 - y) / 22.0
        x = 5.8 - h * 3.2 + (0.4 + 1.2 * h) * math.sin(2 * math.pi * ((26 - y) / 11.0 - u))
        if (y + k) % 7 == 0 or h > 0.55 and (y + k) % 7 == 3:
            continue
        ch = 'a' if h < 0.3 else 'b' if h < 0.6 else 'c'
        g.set(x, y, ch)
        if 0.25 < h < 0.8:
            g.set(x + (1 if math.sin(2 * math.pi * ((26 - y) / 11.0 - u)) > 0 else -1), y, 'c' if h > 0.5 else 'b')


b.add(anim_sprite(frames_of(smoke), {'a': '#A096AE', 'b': '#7E7496', 'c': '#5E587E'}), 'anim')

# The moose wades in the shallows, lowering its head to drink; rings spread where it sips.
MOOSE = {'b': '#3A281E', 'B': '#2A1C16', 'r': '#8A5E46', 'a': '#8E7660', 'A': '#B89C80', 'n': '#5A3E30',
         'e': '#0C0806', 'q': '#2E2A4A', 'Q': '#3A3458', 'x': '#8A86B0', 'X': '#5E5A8A'}
DIP = [0, 0, 0, 0, 0, 0.2, 0.45, 0.68, 0.72, 0.72, 0.72, 0.68, 0.45, 0.2, 0, 0]
MX, MY = 31, 36


def moose_body(g, ox, oy, t):
    def P(x, y, c):
        g.set(ox + x, oy + y, c)
    for (cx, cy, rx, ry) in [(15, 10, 6.5, 3.0), (11.5, 8, 3.2, 2.4), (18.5, 9.5, 3, 2.4)]:
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    P(x, y, 'b')
    for lx, back in [(10, 0), (12, 0), (17, 1), (20, 1)]:
        for y in range(12, 21):
            P(lx + (1 if back and 14 <= y <= 16 else 0), y, 'B' if lx in (12, 20) else 'b')
    hx, hy = 7 - 1.0 * t, 7.5 + 6.5 * t
    for i in range(11):
        f = i / 10
        x, y = 10 + (hx - 10) * f, 8 + (hy - 8) * f
        for dx in (0, 1):
            for dy in (-1, 0, 1):
                P(round(x + dx), round(y + dy), 'b')
    ang = math.radians(195 + 65 * t)
    ux, uy = math.cos(ang), -math.sin(ang)
    for i in range(15):
        s_ = i / 2.2
        w = 1.4 if s_ < 4.5 else 1.1
        for j in (-w, -w / 2, 0, w / 2, w):
            P(round(hx + ux * s_ - uy * j), round(hy + uy * s_ + ux * j), 'b')
    mx, my = hx + ux * 6.2, hy + uy * 6.2
    P(round(mx), round(my), 'n')
    P(round(mx - uy), round(my + ux), 'n')
    P(round(hx + ux * 1.6 + uy * 0.9), round(hy + uy * 1.6 - ux * 0.9), 'e')
    P(round(hx + 1 + ux), round(hy + 2 + uy), 'b')
    P(round(hx + 1 + ux), round(hy + 3 + uy), 'B')
    vx, vy = -uy, ux
    if vy > 0:
        vx, vy = -vx, -vy
    bx, by = hx + vx * 1.5 + 0.8, hy + vy * 1.5
    for i in range(13):
        s_ = i / 2 - 1.5
        for h in (0, 0.8, 1.6):
            P(round(bx - ux * s_ * 0.9 + vx * (h + 0.6)), round(by - uy * s_ * 0.9 + vy * (h + 0.6)), 'a')
        if i % 3 == 0:
            P(round(bx - ux * s_ * 0.9 + vx * 3.2), round(by - uy * s_ * 0.9 + vy * 3.2), 'A')
    return (ox + mx, oy + my)


SIP_X = moose_body(Grid(), MX, MY, max(DIP))[0]


def moose(g, k, u):
    body = Grid()
    muzzle = moose_body(body, MX, MY, DIP[k])
    # rim light from the afterglow on the upper edges
    for x, y in body.lit():
        if body.get(x, y) in 'bB' and body.get(x, y - 1) == '.' and y < MY + 12:
            body.set(x, y, 'r')
    # cut at the waterline; mirror a dim, broken reflection below
    for x, y in body.lit():
        if y >= WATERLINE:
            continue
        g.set(x, y, body.get(x, y))
        ry = 2 * WATERLINE - y
        if ry < 64 and (ry + x) % 4 != 0 and ry - WATERLINE < 14:
            g.set(x + (1 if (ry // 2) % 2 else 0), ry, 'Q' if body.get(x, y) in 'aA' else 'q')
    # rings where the muzzle meets the water, and around the legs
    for x in range(MX + 9, MX + 23):
        if body.get(x, WATERLINE - 1) != '.':
            g.set(x - 1, WATERLINE, 'X')
            g.set(x + 1, WATERLINE, 'X')
    if DIP[k] >= 0.68 or k in (12, 13):
        age = {7: 0, 8: 1, 9: 1, 10: 2, 11: 2, 12: 3, 13: 4}.get(k, 0)
        cx = SIP_X
        for s_ in (-1, 1):
            for r in range(2 + age, 4 + age):
                g.set(cx + s_ * r, WATERLINE, 'x' if age < 3 else 'X')


b.add(anim_sprite(frames_of(moose), MOOSE), 'anim')

done(b, BG, ('#FFE6C4', '#F2B496'),
     {"title": "Lake Cabin", "category": "nature",
      "description": "Smoke curls from a log cabin at dusk while a moose wades in the shallows to drink. "
                     "#cabin #lake #pixelart"},
     speed_ms=190, zoom_frames=(0, 9))
