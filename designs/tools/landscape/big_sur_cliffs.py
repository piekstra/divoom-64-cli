import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (CoastBuilder, Canvas, layer, anim_layer, vgrad, ramp, mix, noise, smooth, TAU)  # noqa: E402

b = CoastBuilder('big-sur-cliffs')
HORIZON = 33
DECK = 37                        # top row of the bridge deck

# ---- afternoon sky, warm haze low down
SKY = [(0, '#224A86'), (0.7, '#3E6CA6'), (0.88, '#9AB6D2'), (1, '#E8DABC')]
sky = Canvas()
vgrad(sky, 0, HORIZON - 1, SKY)
for y in range(HORIZON, 44):
    sky.hline_c(0, 63, y, SKY[-1][1])
b.add(layer(sky), 'bg', sky=True)

# ---- art version: two drifting fair-weather clouds and a pair of distant gulls
def cloud_shape(cv, x0, x1, y0, ph, dx):
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        th = math.sin(math.pi * t) * (0.8 + 0.4 * smooth(x, ph, 2.5))
        if th > 0.12:
            cv.put(x + dx, y0, '#D8E2EC')
        if th > 0.3:
            cv.put(x + dx, y0 + 1, '#B4C6DA')
        if th > 0.5:
            cv.put(x + dx, y0 - 1, '#F2F4F4')
        if th > 0.8:
            cv.put(x + dx, y0 - 2, '#E6ECF0')


def high_clouds(cv, k, u):
    dx = int(round(1.0 * math.sin(TAU * u)))
    cloud_shape(cv, 17, 34, 9, 1, dx)
    cloud_shape(cv, 38, 50, 18, 2, -dx)


b.art(anim_layer(high_clouds), 'anim')
GULLS = {'g': '#F4F4F0', 'G': '#A8B4C4'}


def far_gulls(cv, k, u):
    for i, (x, y) in enumerate(((40, 8), (46, 10))):
        up = ((k + 4 * i) // 4) % 2 == 0
        dy = int(round(0.5 * math.sin(TAU * (u + 0.3 * i))))
        cv.stamp(["G.G", ".g."] if up else [".g.", "G.G"], x - 1, y + dy, GULLS)


b.art(anim_layer(far_gulls), 'anim')

# ---- the coast hills behind, falling to the sea on the right
hills = Canvas()
for x in range(0, 40):
    top = 27 + 6.5 * (x / 34) ** 1.4 + 1.6 * (smooth(x, 3, 5.0) - 0.5)
    top = int(round(top))
    for y in range(top, HORIZON + 2):
        rel = y - top
        c = '#B4B08A' if rel == 0 else '#94A07A' if rel < 3 else '#7E9070'
        if noise(x, y, 4) > 0.82 and rel > 1:
            c = '#6E8064'
        hills.put(x, y, c)
b.add(layer(hills), 'bg')

# ---- the Pacific, seen beyond and through the arch
sea = Canvas()
for y in range(HORIZON, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    base = ramp([(0, '#6A98C0'), (0.15, '#4A82B0'), (0.6, '#3A74A0'), (1, '#3E86A0')], t)
    for x in range(64):
        if hills.has(x, y):
            continue
        c = base
        v = smooth(x, y * 7, 2.5 + 5 * t)
        if v > 0.75:
            c = mix(base, '#9CC4DC', 0.4)
        elif v < 0.2:
            c = mix(base, '#284E7A', 0.4)
        sea.put(x, y, c)
b.add(layer(sea), 'bg')


# ---- a bank of fog lying on the sea, drifting in and back
def fog(cv, k, u):
    dx = 2.2 * math.sin(TAU * u)
    for x in range(64):
        xx = x - dx
        thick = 0.25 + 0.75 * min(1.0, max(0.0, (xx - 14) / 30))
        top = 32 - 3.0 * thick * (0.6 + 0.4 * smooth(xx, 11, 4.0)) - 1.0 * (smooth(xx, 12, 4.5) - 0.5)
        bot = 33 + 1.5 * thick
        for y in range(int(round(top)), int(round(bot)) + 1):
            if y == int(round(top)):
                c = '#FFFDF6'
            elif y > bot - 1.5:
                c = '#C8D2DC'
            else:
                c = '#ECEDEA'
            cv.put(x, y, c)


b.add(anim_layer(fog, opacity=0.62), 'bg')


# ---- surf rolling in to the cove under the bridge, the wash on the sand
def L(y):
    return 9 + (y - 34) * 0.42


def Rr(y):
    return 54 - (y - 34) * 0.42


BEACH = 59


def surf(cv, k, u):
    for i in range(2):
        p = (u + 0.5 * i) % 1.0
        y = 47 + int(round(p * 11))
        if y >= BEACH:
            continue
        for x in range(int(L(y)) + 1, int(Rr(y))):
            v = smooth(x + 5 * i, 70 + i, 3.0)
            if v > 0.35:
                cv.put(x, y, '#F2F6F4' if v > 0.55 else '#BCD6E0')
            if v > 0.5 and p > 0.3:
                cv.put(x, y + 1, '#8EBCD0')
    s = 0.5 - 0.5 * math.cos(TAU * u)
    for x in range(int(L(BEACH)) + 1, int(Rr(BEACH))):
        edge = BEACH + 0.5 + 1.8 * s + 0.4 * math.sin(x / 2.5)
        for y in range(BEACH, int(edge)):
            cv.put(x, y, '#58A0B0')
        cv.put(x, int(edge), '#F2F6F4' if noise(x, 3, 1) > 0.3 else '#BCD6E0')


b.add(anim_layer(surf), 'anim')

# ---- the cove's sand and the cliffs either side: scrub on top, sunlit rock faces
land = Canvas()
for y in range(BEACH, 64):
    for x in range(64):
        land.put(x, y, '#D6C298' if noise(x, y, 6) > 0.12 else '#C2AC80')
CL = {'grass': '#8A9A48', 'grass2': '#6A7C38', 'scrub': '#4E6030', 'lit': '#B08A5C', 'rock': '#8E6C48',
      'shade': '#6A4E36', 'dark': '#4A3626'}
for y in range(30, 64):
    for x in range(64):
        left = x <= L(y)
        right = x >= Rr(y)
        if not (left or right):
            continue
        # cliff tops: a headland each side, a little higher toward the edges
        if left:
            top = 34 - (1 if x < 5 else 0) - (1 if x < 2 else 0)
            face = L(y) - x                           # distance in from the face
        else:
            top = 34 - (1 if x > 59 else 0)
            face = x - Rr(y)
        if y < top:
            continue
        d = y - top
        if d < 2:
            c = CL['grass'] if d == 0 else CL['grass2']
        elif face < 1.2:
            c = CL['lit'] if left else CL['shade']   # the face catching (or turned from) the sun
        else:
            m = smooth(x * 1.0, y * 5 + (0 if left else 50), 3.0)
            c = CL['rock'] if m > 0.45 else CL['shade']
            if not left:
                c = CL['shade'] if m > 0.45 else CL['dark']
            sv = smooth(x * 1.0, (y // 2) * 13 + (0 if left else 90), 2.5)
            if sv > 0.66:
                c = CL['scrub'] if sv > 0.76 else CL['grass2']
        land.put(x, y, c)
b.add(layer(land), 'bg')

# ---- the bridge: deck, a great open-spandrel arch, columns
BR = {'lit': '#E6DECC', 'mid': '#C4BAA6', 'shade': '#8E8676', 'dark': '#6A645A', 'rail': '#F2ECDE'}
bridge = Canvas()
X0, X1 = 4, 59
CX, CROWN, SPRING = 31.5, 40, 52
HALF = 15.5


def arch_y(x):
    return CROWN + (SPRING - CROWN) * ((x - CX) / HALF) ** 2


for x in range(X0, X1 + 1):
    bridge.put(x, DECK - 1, BR['rail'] if x % 2 == 0 else BR['mid'])
    bridge.put(x, DECK, BR['lit'])
    bridge.put(x, DECK + 1, BR['shade'])
# the arch rib, two pixels deep
for x in range(int(CX - HALF), int(CX + HALF) + 2):
    y = arch_y(x)
    yi = int(round(y))
    if yi > SPRING + 1:
        continue
    bridge.put(x, yi, BR['lit'])
    bridge.put(x, yi + 1, BR['shade'])
    nxt = int(round(arch_y(x + (1 if x < CX else -1))))
    for yy in range(min(yi, nxt) + 1, max(yi, nxt)):
        bridge.put(x, yy, BR['lit'])
# spandrel columns from the rib up to the deck
for x in range(int(CX - HALF) + 2, int(CX + HALF), 3):
    for y in range(DECK + 2, int(round(arch_y(x)))):
        bridge.put(x, y, BR['mid'])
# approach piers down to the cliffs
for x in (10, 13, 50, 53):
    y = DECK + 2
    while y < 64 and not land.has(x, y):
        bridge.put(x, y, BR['mid'] if x < 32 else BR['shade'])
        y += 1
b.add(layer(bridge), 'bg')

# ---- a condor soaring a small loop in the upper-left corner
CONDOR = {'k': '#1E1A1A', 'K': '#3A3030', 'W': '#E8E4DC', 'h': '#D88A6A'}
SOAR = ["k.......k",
        "kKK...KKk",
        ".WWkhkWW.",
        "...kkk...",
        "....k...."]
BANK = ["k........",
        "kKK....Kk",
        ".WWkhkWWk",
        "...kkk...",
        "....k...."]


def condor(cv, k, u):
    x = 5 + 1.0 * math.cos(TAU * u)
    y = 8 + 1.6 * math.sin(TAU * u)
    sn = math.sin(TAU * u)
    art = BANK if sn > 0.6 else [r[::-1] for r in BANK] if sn < -0.6 else SOAR
    cv.stamp(art, int(round(x)) - 4, int(round(y)) - 2, CONDOR)


b.add(anim_layer(condor), 'anim')

b.finish({"gradient": ["#224A86", "#3E6CA6"]}, ('#FFFFFF', '#FFF2D8'),
         {"title": "Big Sur Cliffs", "category": "nature",
          "description": "A condor circles high over a concrete arch bridge as fog drifts in along the Big Sur "
                         "coast. #bigsur #california #pixelart"},
         speed_ms=180)
