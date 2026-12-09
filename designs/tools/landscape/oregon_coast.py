import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (CoastBuilder, Canvas, layer, anim_layer, vgrad, ramp, mix, noise, smooth, TAU)  # noqa: E402

b = CoastBuilder('oregon-coast')
HORIZON, BASE, SHORE = 40, 50, 57      # first sea row, rock feet, first sand row

# ---- sky: slate dusk with a dusky-rose glow low down; plain behind the clock
SKY = [(0.0, '#222944'), (0.5, '#394062'), (0.72, '#5B5B7E'), (0.88, '#9A7C90'), (1.0, '#E0A992')]
sky = Canvas()
vgrad(sky, 0, HORIZON - 1, SKY)
for y, x0, x1, c in [(29, 0, 10, '#4C4E70'), (30, 3, 14, '#535477'), (32, 44, 63, '#6A6686'),
                     (33, 50, 63, '#706A88'), (35, 0, 22, '#8C788C'), (36, 30, 50, '#9C8290')]:
    for x in range(x0, x1 + 1):
        if noise(x, y, 3) > 0.2:
            sky.put(x, y, c)
b.add(layer(sky), 'bg', sky=True)

# ---- art version: two long dusk clouds lit rose from below, an evening star, a far gull
def dusk_clouds(cv, k, u):
    for y0, x0, x1, ph in ((11, 14, 36, 1), (19, 31, 54, 2)):
        dx = int(round(1.0 * math.sin(TAU * u))) * (1 if ph == 1 else -1)
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            th = math.sin(math.pi * t) * (0.85 + 0.3 * smooth(x, 30 + ph, 3.0))
            if th > 0.12:
                cv.put(x + dx, y0, '#5A5878')
            if th > 0.35:
                cv.put(x + dx, y0 + 1, '#8C6E88' if th > 0.6 else '#6E6282')
            if th > 0.62:
                cv.put(x + dx, y0 - 1, '#48496C')
            if th > 0.9:
                cv.put(x + dx, y0 - 2, '#3E4064')


b.art(anim_layer(dusk_clouds), 'anim')
star = Canvas()
star.put(44, 5, '#F2E6D0')
b.art(layer(star), 'deco')


def far_gull(cv, k, u):
    up = (k // 4) % 2 == 0
    y = 15 + int(round(0.6 * math.sin(TAU * u)))
    cv.stamp(["a.a", ".a."] if up else [".a.", "a.a"], 22, y, {'a': '#B8B0C4'})


b.art(anim_layer(far_gull), 'anim')

# ---- sea: the glow mirrored near the horizon, slate swells nearer
sea = Canvas()
for y in range(HORIZON, SHORE + 1):
    t = (y - HORIZON) / (SHORE - HORIZON)
    base = ramp([(0, '#B48C92'), (0.12, '#7C6E88'), (0.4, '#4F5272'), (1, '#383E5E')], t)
    sc = 3.0 + 6.0 * t
    for x in range(64):
        c = base
        v = smooth(x, int(y * 5), sc)
        if v > 0.68:
            c = mix(base, '#D4A69C', 0.32 if t < 0.3 else 0.18)
        elif v < 0.25:
            c = mix(base, '#272B46', 0.4)
        sea.put(x, y, c)
b.add(layer(sea), 'bg')

# ---- a far flat-topped stack on the right, softened by haze
far = Canvas()
for x in range(50, 62):
    top = 34 if 52 <= x <= 59 else 36 + abs(x - 55.5) - 3.5
    top += 0.8 * (noise(x, 2, 21) - 0.5)
    for y in range(int(round(top)), HORIZON + 4):
        far.put(x, y, '#706984' if y == int(round(top)) else '#625D7A' if x < 57 else '#57536F')
b.add(layer(far), 'bg')

# ---- haze lying on the water behind the stacks, drifting to and fro
def mist(cv, k, u):
    dx = 2.0 * math.sin(TAU * u)
    for y in range(35, 46):
        band = 1 - abs(y - 40.5) / 5.5
        for x in range(64):
            v = (0.75 * smooth(x - dx, 40 + y // 2, 6.0) + 0.25 * smooth(x + dx, 3, 2.5)) * band
            if v > 0.3:
                cv.put(x, y, '#D2BAC4' if v > 0.46 else '#AE9CB2')


b.add(anim_layer(mist, opacity=0.4), 'bg')

# ---- Haystack Rock and the Needles
R = {'rim': '#7A6478', 'lit': '#474560', 'main': '#34344C', 'dark': '#27283C', 'deep': '#1D1D2D',
     'moss': '#3E4B48', 'moss2': '#506052'}
HAY = [(3, 51), (4, 46), (5, 40), (6, 35), (8, 31), (10, 29), (12, 27.8), (15, 27), (18, 27.2), (20, 28.2),
       (22, 29.6), (24, 31), (25, 33), (26, 35.5), (27, 39), (28, 43), (29, 47), (30, 51)]
NEEDLE1 = [(33, 51), (34, 44), (35, 38), (36, 36), (37, 36.5), (38, 40), (39, 46), (40, 51)]
NEEDLE2 = [(42, 51), (43, 46), (44, 42.5), (45, 42), (46, 45), (47, 51)]


def profile(pts):
    out = {}
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for x in range(x0, x1 + 1):
            out[x] = y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)
    return out


rocks = Canvas()
FACES = []   # (x of the seaward foot, top of rock there) for splashes
for pts, k in ((HAY, 1), (NEEDLE1, 2), (NEEDLE2, 3)):
    prof = profile(pts)
    xs = sorted(prof)
    xl, xr = xs[0], xs[-1]
    for x in xs:
        top = int(round(prof[x] + 0.8 * (noise(x, 0, k) - 0.5)))
        for y in range(top, BASE + 1):
            rel = (x - xl) / max(1, xr - xl)
            d = y - top
            c = R['main']
            if rel < 0.22:
                c = R['lit']
            if rel > 0.68:
                c = R['dark']
            if rel > 0.86:
                c = R['deep']
            # fissures and ledges
            if noise(x, y // 3, k + 9) > 0.86 and d > 2 and c != R['deep']:
                c = R['dark']
            if noise(x // 2, y, k + 4) > 0.9 and rel < 0.7:
                c = R['lit']
            if d == 0 or (d == 1 and rel < 0.15):
                c = R['rim'] if rel < 0.55 else R['lit']
            rocks.put(x, y, c)
    FACES.append((xr, xl))
# grass on Haystack's crown
for x in range(9, 24):
    top = min(y for y in range(64) if rocks.has(x, y))
    if noise(x, 1, 4) > 0.3:
        rocks.put(x, top + 1, R['moss'])
    if 11 <= x <= 20 and noise(x, 2, 4) > 0.35:
        rocks.put(x, top, R['moss2'])
# low rocks around the feet
for x0, x1, top in [(0, 4, 48), (27, 33, 48), (39, 43, 49)]:
    for x in range(x0, x1 + 1):
        tt = top + (1 if x in (x0, x1) else 0)
        for y in range(tt, BASE + 1):
            if not rocks.has(x, y):
                rocks.put(x, y, R['lit'] if y == tt else R['dark'])
b.add(layer(rocks), 'bg')
ROCK_COLS = sorted(x for x in range(64) if rocks.has(x, BASE))

# ---- wet sand, a mirror for the glow
sand = Canvas()
for y in range(SHORE, 64):
    t = (y - SHORE) / (63 - SHORE)
    base = ramp([(0, '#5E5570'), (0.5, '#4A4259'), (1, '#383145')], t)
    for x in range(64):
        c = base
        v = smooth(x, y * 3 + 1, 7.0)
        if v > 0.7:
            c = mix(base, '#A6828C', 0.4)
        elif v < 0.18:
            c = mix(base, '#2E283A', 0.5)
        sand.put(x, y, c)
b.add(layer(sand), 'bg')

# ---- a bleached driftwood log, bottom right
log = Canvas()
log.stamp(["...hhhhhhhh.",
           ".rbbbbbbbbbh",
           "rRbddddddddb",
           ".r.........."], 49, 60, {'h': '#A09088', 'b': '#7E6E6A', 'd': '#564848', 'r': '#6A5A58',
                                     'R': '#8E7C76'})
b.add(layer(log), 'deco')

# ---- surf: swells break on the stacks' seaward faces; the wash climbs the sand
FOAM = ('#E8E0E6', '#BDB4C8', '#8E89A6')


def surf(cv, k, u):
    s = 0.5 - 0.5 * math.cos(TAU * u)            # 0 -> 1 -> 0, the swell
    # a broken foam line where the water meets the rocks
    for x in ROCK_COLS:
        if noise(x, 7, 1) > 0.25:
            cv.put(x, BASE + 1, FOAM[1] if noise(x, 3, 2) > 0.5 else FOAM[2])
    # spray climbing the seaward faces of the stacks at the top of the swell
    for xr, xl in FACES:
        h = int(round(4.5 * s))
        for i in range(h):
            y = BASE - i
            for dx in (0, -1, 1):
                x = xr + dx
                if (dx == 0 or i < h - 1) and (dx != 1 or i < 2):
                    cv.put(x, y, FOAM[0] if i >= h - 2 else FOAM[1])
        if s > 0.75:
            cv.put(xr + 2, BASE - h + 1, FOAM[2])
            cv.put(xr - 2, BASE - h + 2, FOAM[2])
        hl = int(round(2 * s))
        for i in range(hl):
            cv.put(xl, BASE - i, FOAM[1])
    # broken crest lines in the open water slide a pixel to and fro
    for y, k0, gap in ((43, 3, 0.66), (47, 4, 0.64), (53, 5, 0.6)):
        for x in range(64):
            if rocks.has(x, y) or rocks.has(x, y + 1) or rocks.has(x, y - 1):
                continue
            v = smooth(x + 1.5 * math.sin(TAU * u + k0), k0, 3.0 + (y - 40) * 0.3)
            if v > gap:
                cv.put(x, y, FOAM[1] if v > gap + 0.1 else FOAM[2])
    # the wash on the sand
    reach = 0.5 + 2.5 * s
    for x in range(64):
        wob = 0.8 * math.sin(x / 6.0 + 0.7) + 0.4 * math.sin(x / 2.7)
        edge = SHORE + reach + wob * 0.5
        if x >= 46:
            edge = min(edge, 58.4)
        e = int(edge)
        for y in range(SHORE, e):
            cv.put(x, y, '#5A5A7C')
        if noise(x, 9, 1) > 0.3:
            cv.put(x, e, FOAM[0] if noise(x, 10, 1) > 0.55 else FOAM[1])


b.add(anim_layer(surf), 'anim')


# ---- a pair of gulls hanging on the wind
GULL = {'t': '#2A2A38', 'w': '#C4BFCC', 'b': '#F0ECF0'}
GLIDE = [".ww...ww.",
         "t..wbw..t"]
LIFT = ["t.......t",
        ".ww...ww.",
        "...wbw..."]


def gulls(cv, k, u):
    for gx, gy, ph in ((45, 31, 0.0), (55, 28, 0.4)):
        up = int(round(0.7 * math.sin(TAU * (u + ph))))
        lift = math.sin(TAU * (2 * u + ph)) > 0.3
        art = LIFT if lift else GLIDE
        cv.stamp(art, gx - 4, gy - len(art) + 1 + up, GULL)


b.add(anim_layer(gulls), 'anim')

b.finish({"gradient": ["#222944", "#394062"]}, ('#F4EEF2', '#E6C6C2'),
         {"title": "Oregon Coast", "category": "nature",
          "description": "Gulls hang on the wind above Haystack Rock as the surf breaks in the misty dusk. "
                         "#oregon #coast #pixelart"},
         speed_ms=180)
