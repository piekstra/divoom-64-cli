import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (FRAMES, CoastBuilder, Canvas, layer, anim_layer, vgrad, ramp, mix, scale, noise, smooth,
                        TAU)  # noqa: E402

b = CoastBuilder('new-england-shore')
HORIZON = 38
LAMP = (50, 30)

# ---- night sky, a little paler at the horizon
SKY = [(0, '#0A0F25'), (0.55, '#131B3C'), (0.85, '#1E2752'), (1, '#2A3462')]


def sky_at(y):
    return ramp(SKY, y / (HORIZON - 1))


sky = Canvas()
vgrad(sky, 0, HORIZON - 1, SKY)
b.add(layer(sky), 'bg', sky=True)

# ---- art version: stars where the clock was, two of them twinkling slowly, and a thin cloud
art_stars = Canvas()
for x, y, c in [(15, 3, '#8A96BC'), (22, 9, '#C8D0EA'), (31, 4, '#7C88AE'), (38, 18, '#AEB8D8'),
                (45, 6, '#8A96BC'), (50, 16, '#7C88AE'), (18, 17, '#AEB8D8'), (27, 21, '#7C88AE'),
                (42, 22, '#8A96BC')]:
    art_stars.put(x, y, c)
b.art(layer(art_stars), 'deco')


def twinkle(cv, k, u):
    for x, y, ph in ((34, 8, 0.0), (47, 19, 0.5)):
        v = 0.5 + 0.5 * math.cos(TAU * (u + ph))
        cv.put(x, y, mix('#5A6690', '#E6ECFA', v) if v > 0.15 else '#4A5480')


b.art(anim_layer(twinkle), 'anim')


def cloud(cv, k, u):
    dx = int(round(1.0 * math.sin(TAU * u)))
    for x in range(17, 47):
        t = (x - 17) / 29
        thick = 1.6 * math.sin(math.pi * t) + 0.4 * (smooth(x, 5, 3.0) - 0.5)
        if thick < 0.5:
            continue
        cv.put(x + dx, 14, '#3A4470')
        if thick > 1.1:
            cv.put(x + dx, 13, '#56608E' if x < 30 else '#46507C')
        if thick > 0.9:
            cv.put(x + dx, 15, '#252E58')


b.art(anim_layer(cloud), 'anim')

# ---- moon, upper-left corner
moon = Canvas()
moon.stamp(["..mMm..",
            ".mMMMm.",
            "mMMcMMm",
            "mMMMMcm",
            "mMcMMMm",
            ".mMMMm.",
            "..mmm.."], 2, 3, {'M': '#F2ECD6', 'm': '#C9C2AC', 'c': '#DAD2BA'})
b.add(layer(moon), 'deco')

# ---- a few stars in the corners and low over the sea, clear of the beam
stars = Canvas()
for x, y, c in [(10, 1, '#AEB8D8'), (1, 13, '#8A96BC'), (8, 18, '#C8D0EA'), (4, 23, '#7C88AE'),
                (55, 3, '#C8D0EA'), (61, 8, '#8A96BC'), (57, 14, '#AEB8D8'), (62, 20, '#7C88AE'),
                (54, 23, '#8A96BC'), (2, 33, '#7C88AE')]:
    stars.put(x, y, c)
b.add(layer(stars), 'deco')

# ---- the sea, with the moon's path under the moon
sea = Canvas()
for y in range(HORIZON, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    base = ramp([(0, '#2C3866'), (0.15, '#1D2850'), (0.6, '#131D3E'), (1, '#0D1530')], t)
    for x in range(64):
        c = base
        v = smooth(x, y * 5 + 2, 2.5 + 5 * t)
        if v > 0.7:
            c = mix(base, '#3A4A80', 0.5)
        elif v < 0.2:
            c = mix(base, '#080D20', 0.5)
        # moonlight on the water below the moon
        if abs(x - 5.5) < 1.5 + 2.5 * t and smooth(x, y * 9, 2.0) > 0.62 and y % 2 == 0:
            c = '#8C96BE' if abs(x - 5.5) < 1.2 else '#4E5A8C'
        sea.put(x, y, c)
b.add(layer(sea), 'bg')

# ---- the granite headland: low on the left, high under the lighthouse, slabs in front
G = {'top': '#7A82A0', 'lit': '#5E6684', 'face': '#474E6C', 'dark': '#343A55', 'deep': '#242940',
     'pink': '#5C5470', 'grass': '#2C3E3C', 'grass2': '#3A5048'}


def head_top(x):
    """Top row of the headland at column x (None where there is sea)."""
    if x < 22:
        return None
    if x >= 44:
        return 41 + int(round(0.6 * (smooth(x, 31, 3.0) - 0.5)))
    # a stepped granite slope down to the water
    steps = [(22, 60), (24, 57), (26, 54), (28, 52), (31, 49), (34, 47), (38, 45), (41, 43), (44, 41)]
    for (x0, y0), (x1, y1) in zip(steps, steps[1:]):
        if x0 <= x < x1:
            return y0 if x - x0 < 1 else int(round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)))
    return 41


CRACKS = [[(29, 50), (33, 53), (37, 57), (39, 63)],
          [(37, 46), (42, 49), (47, 51), (52, 55), (55, 63)],
          [(44, 42), (47, 45)],
          [(49, 46), (55, 47), (63, 49)],
          [(23, 58), (28, 60), (31, 63)],
          [(34, 54), (40, 55), (45, 56)],
          [(56, 53), (63, 55)],
          [(45, 59), (50, 60)]]
crack = Canvas()
for pts in CRACKS:
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        crack.line_c(x0, y0, x1, y1, '#000000')

ledge = Canvas()
TOPS = {}
for x in range(22, 64):
    top = head_top(x)
    TOPS[x] = top
    d = 0
    for y in range(top, 64):
        if crack.has(x, y) and y > top + 1:
            ledge.put(x, y, G['deep'])
            d = -1
        else:
            c = G['top'] if d == 0 else G['lit'] if d == 1 else G['face'] if d < 5 else G['dark']
            if c in (G['face'], G['dark']) and noise(x, y, 8) > 0.88:
                c = G['pink']
            if c == G['face'] and noise(x // 2, y // 2, 9) > 0.85:
                c = G['dark']
            if y > 59 and c == G['face']:
                c = G['dark']
            ledge.put(x, y, c)
        d += 1
# grass on the headland's crown, the lighthouse's patch
for x in range(42, 64):
    top = TOPS[x]
    ledge.put(x, top, G['grass2'] if noise(x, 1, 2) > 0.4 else G['grass'])
    if noise(x, 2, 2) > 0.45:
        ledge.put(x, top + 1, G['grass'])
# a low rock in the sea on the left, foreground
for x in range(14, 21):
    top = 59 if 15 <= x <= 19 else 60
    for y in range(top, 64):
        ledge.put(x, y, G['top'] if y == top else G['face'] if x < 18 else G['dark'])
b.add(layer(ledge), 'bg')

# ---- the lighthouse and the keeper's house
lh = Canvas()
L = {'w': '#DCE1EC', 'W': '#B9C0D2', 's': '#8890A8', 'r': '#C43A32', 'R': '#8C2626', 'k': '#1C1E2A',
     'g': '#3A3E52', 'y': '#FFD978', 'Y': '#FFF0B8', 'd': '#2A2E40'}
lh.stamp(["...k...",
          "..rrR..",
          ".rrrrR.",
          ".kyYyk.",
          ".kyyyk.",
          "kgggggk",
          ".wwWWs.",
          ".wwWWs.",
          ".wWWWs.",
          ".wwWsd.",
          ".wwWWs.",
          "wwwWWss",
          "wwwWWss",
          "wwWWWss",
          "wwWdWss",
          "wwWdWss"], 47, 26, L)
# keeper's cottage with a lit window
lh.stamp(["...rrrrrr.",
          "..rrrrrrRR",
          ".rrrrrrRRR",
          ".wwwwWWWs.",
          ".wyywWdWs.",
          ".wwwwWdWs."], 54, 36, dict(L, r='#A8342E', R='#7A2424', w='#C8CEDC', W='#A8B0C4', s='#7A8298'))
b.add(layer(lh), 'bg')


# ---- the beam: swings left, toward us, right, away, once a loop
def beam(cv, k, u):
    th = TAU * u
    side = math.sin(th)
    front = math.cos(th)
    lx, ly = LAMP
    reach = (36 if side < 0 else 12) * abs(side)
    sgn = -1 if side < 0 else 1
    for s_ in range(1, int(reach) + 1):
        x = lx + sgn * (s_ + 2)
        cy = ly + 0.04 * s_
        hw = 0.3 + 0.045 * s_
        fade = 0.5 * (1 - s_ / (reach + 1)) ** 0.7
        for y in range(int(math.floor(cy - hw - 0.5)), int(math.ceil(cy + hw + 0.5)) + 1):
            a = fade * max(0.0, 1 - max(0.0, abs(y - cy) - hw) / 1.0)
            if a < 0.06:
                continue
            cv.put(x, y, mix(sky_at(y), '#FFDF94', round(a * 10) / 10))
    # a soft halo round the lamp as the beam turns toward us
    if front > 0.3:
        a = 0.1 if front < 0.7 else 0.2
        for dx, dy in ((-2, 0), (2, 0), (-2, -1), (2, -1), (0, -2)):
            if not lh.has(lx + dx, ly + dy):
                cv.put(lx + dx, ly + dy, mix(sky_at(ly + dy), '#FFEDB0', a))


b.add(anim_layer(beam), 'anim')

# ---- surf bursting on the ledge's edge and draining back
SPRAY = ('#E4EAF6', '#A8B4D2', '#6C7AA4')
HITS = [(25, 56, 0.0), (33, 49, 0.5)]
SPLASH = [
    [".......",
     "...a...",
     "..aWa.."],
    [".......",
     "...a...",
     "..aWa..",
     ".aWWWa.",
     "..WWW.."],
    ["..a.a..",
     ".a.W.a.",
     "..aWa..",
     "..WWW..",
     ".aWWWa.",
     "..WWW.."],
    [".a...a.",
     "a.aWa.a",
     ".aWWWa.",
     "..aWa..",
     "..aWa..",
     ".aWWWa.",
     "..aWa.."],
    ["a..a..a",
     ".a.W.a.",
     "a.aWa.a",
     "..a.a..",
     "...a...",
     ".aaWaa.",
     "..ddd.."],
    [".......",
     "a..d..a",
     ".a...a.",
     "a.a.a.a",
     ".......",
     "..a.a..",
     ".ad.da."],
    [".......",
     ".......",
     "d.....d",
     ".d...d.",
     "..d.d..",
     ".......",
     ".d...d."],
]


def surf(cv, k, u):
    # a broken foam line where the sea meets the granite
    for y in range(41, 64):
        xs = [x for x in range(22, 64) if TOPS[x] <= y]
        if xs and noise(xs[0], y, 2) > 0.3:
            cv.put(min(xs) - 1, y, SPRAY[1] if noise(xs[0], y + k // 4, 3) > 0.5 else SPRAY[2])
    for x in range(14, 21):
        if noise(x, 4, 1) > 0.3:
            cv.put(x, 58 if 15 <= x <= 19 else 59, SPRAY[2])
    # each wave throws a splash up the ledge; it opens, falls back, and drains
    for hx, hy, ph in HITS:
        f = int(round(((u - ph) % 1.0) * FRAMES))
        if f < len(SPLASH):
            art = SPLASH[f]
            cv.stamp(art, hx - 3, hy - len(art) + 1, {'W': SPRAY[0], 'a': SPRAY[1], 'd': SPRAY[2]})
        elif f < len(SPLASH) + 4:
            q = (f - len(SPLASH)) / 4
            for dx in range(-1, 2):
                if noise(dx, f, hx) > q:
                    cv.put(hx + dx, hy + int(2 * q), SPRAY[2])


b.add(anim_layer(surf), 'anim')

# ---- a wooden post in the water and the gull standing on it
post = Canvas()
for y in range(47, 64):
    post.put(9, y, '#6A5444')
    post.put(10, y, '#4A3A30')
    post.put(11, y, '#33281F')
post.put(9, 47, '#8A7058')
post.put(10, 47, '#6A5444')
for x, c in ((7, '#3A4A80'), (8, '#5A6698'), (12, '#5A6698'), (13, '#3A4A80')):
    post.put(x, 57, c)
b.add(layer(post), 'bg')

GULL = {'w': '#DDE2EE', 'W': '#B4BCD0', 'g': '#8A93AC', 'G': '#6A7390', 'k': '#151826', 'y': '#E8B84E',
        'l': '#C88A70', 'e': '#151826'}
LOOK_SEA = [".ww.....",
            "wwew....",
            "ywwwg...",
            ".wwgGGg.",
            ".wwGGGkk",
            "..wwGk..",
            "...l.l.."]
LOOK_BACK = [".ww.....",
             "wewwy...",
             ".wwwg...",
             ".wwgGGg.",
             ".wwGGGkk",
             "..wwGk..",
             "...l.l.."]
FLICK = [".ww.....",
         "wwew....",
         "ywwwg..k",
         ".wwgGGgk",
         ".wwGGGG.",
         "..wwGk..",
         "...l.l.."]


def gull(cv, k, u):
    if 6 <= k <= 10:
        art = LOOK_BACK
    elif k in (13, 14):
        art = FLICK
    else:
        art = LOOK_SEA
    cv.stamp(art, 6, 40, GULL)


b.add(anim_layer(gull), 'anim')

b.finish({"gradient": ["#0A0F25", "#131B3C"]}, ('#F6EBCB', '#A9BCE8'),
         {"title": "New England Shore", "category": "nature",
          "description": "A lighthouse sweeps its beam over a moonlit granite shore while a gull keeps watch "
                         "from its post. #lighthouse #newengland #pixelart"},
         speed_ms=160)
