import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (CoastBuilder, Canvas, layer, anim_layer, vgrad, ramp, mix, noise, smooth, TAU)  # noqa: E402

b = CoastBuilder('antarctic-icebergs')
HORIZON = 38

# ---- soft polar sky: cold blue overhead, a faint rose at the horizon
SKY = [(0, '#2E4686'), (0.62, '#5470AA'), (0.86, '#A2B4D8'), (1, '#E2D8E6')]
sky = Canvas()
vgrad(sky, 0, HORIZON - 1, SKY)
b.add(layer(sky), 'bg', sky=True)

# ---- art version: two soft wisps of cloud and a pair of snow petrels gliding
wisps = Canvas()
for y0, x0, x1 in ((8, 18, 38), (19, 34, 51)):
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        th = math.sin(math.pi * t) * (0.8 + 0.4 * smooth(x, y0, 3.0))
        if th > 0.15:
            wisps.put(x, y0, '#6A84BC' if y0 < 14 else '#7892C4')
        if th > 0.55:
            wisps.put(x + 1, y0 - 1, '#8CA2CE' if y0 < 14 else '#98ACD4')
b.art(layer(wisps), 'deco')
PETREL = {'w': '#F2F6FA', 'g': '#C6D2E2'}


def petrels(cv, k, u):
    for i, (x, y) in enumerate(((22, 15), (29, 14))):
        ph = 0.5 * i
        dy = int(round(0.7 * math.sin(TAU * (u + ph))))
        up = math.sin(TAU * (2 * u + ph)) > 0.4
        art = ["g...g", ".gwg."] if up else [".g.g.", "g.w.g"]
        cv.stamp(art, x - 2, y - 1 + dy, PETREL)


b.art(anim_layer(petrels), 'anim')

# ---- a pale low sun in the upper-right corner
sun = Canvas()
sun.stamp([".hhh.",
           "hsSsh",
           "hSSSh",
           "hsSsh",
           ".hhh."], 55, 6, {'h': '#C8CEE4', 's': '#F4ECDA', 'S': '#FFF8EA'})
b.add(layer(sun), 'deco')

# ---- icebergs, each drawn from a skyline; sunlit from the right
ICE = {'top': '#E6EEF6', 'lit': '#C6DCEE', 'mid': '#A8C8E4', 'shade': '#82AED6', 'deep': '#5A92C4',
       'cave': '#3E78B0', 'line': '#2E6898'}


def berg(cv, tops, base, k, cliff=False):
    xs = sorted(tops)
    xl, xr = xs[0], xs[-1]
    for x in xs:
        top = tops[x]
        for y in range(top, base + 1):
            d = y - top
            rel = (x - xl) / max(1, xr - xl)
            # faces turned to the right catch the sun
            left = tops.get(x - 1, 99)
            right = tops.get(x + 1, 99)
            facing_r = right > top + 0 and left <= top
            c = ICE['lit'] if rel > 0.55 else ICE['mid'] if rel > 0.25 else ICE['shade']
            if not cliff and facing_r and d < 3:
                c = ICE['lit']
            if d == 0:
                c = ICE['top']
            elif d == 1 and cliff:
                c = ICE['top'] if rel > 0.3 else ICE['lit']
            # crevasses and blue shadows
            if not cliff and noise(x, (y + k) // 3, k) > 0.86 and d > 1:
                c = ICE['deep'] if rel < 0.5 else ICE['shade']
            if y >= base - 1:
                c = ICE['cave'] if y == base - 1 else ICE['line']
            cv.put(x, y, c)


bergs = Canvas()
# a far little berg, hazy
far = {x: 35 if 31 <= x <= 35 else 36 for x in range(30, 37)}
for x in range(30, 37):
    for y in range(far[x], HORIZON + 1):
        bergs.put(x, y, '#B8CAE2' if y == far[x] else '#98B4D6' if x < 33 else '#ACC2DE')
# a great tabular berg on the left: a flat snow lid and sheer walls
tab = {}
for x in range(1, 27):
    t = 30 + (1 if x in (1, 26) else 0) + (1 if x == 2 else 0)
    if 9 <= x <= 12:
        t += 0          # a slight step in the lid
    tab[x] = t
berg(bergs, tab, HORIZON + 1, 1, cliff=True)
# soft vertical fluting on the tabular berg's wall: irregular, full height, one shade darker
DARKER = {ICE['lit']: ICE['mid'], ICE['mid']: ICE['shade'], ICE['shade']: ICE['deep'], ICE['top']: ICE['lit']}
x = 3
while x < 25:
    for y in range(32, HORIZON - 1):
        c = bergs.col(x, y)
        if c in DARKER and c != ICE['top']:
            bergs.put(x, y, DARKER[c])
    x += 2 + int(noise(x, 1, 5) * 4)
# a jagged, peaked berg on the right
PEAK = [(39, 39), (41, 35), (43, 33), (45, 31), (47, 28.5), (49, 27), (50, 27.5), (52, 30), (54, 31.5),
        (56, 30.5), (58, 32), (60, 35), (62, 38), (63, 39)]
pk = {}
for (x0, y0), (x1, y1) in zip(PEAK, PEAK[1:]):
    for x in range(x0, x1 + 1):
        pk[x] = int(round(y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0) + 0.7 * (noise(x, 3, 2) - 0.5)))
berg(bergs, pk, HORIZON + 1, 2)
b.add(layer(bergs), 'bg')

# ---- the dark polar sea, the bergs mirrored in it
sea = Canvas()
for y in range(HORIZON + 2, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    base = ramp([(0, '#2A4466'), (0.2, '#1C3250'), (1, '#122238')], t)
    for x in range(64):
        c = base
        v = smooth(x, y * 7, 2.5 + 5 * t)
        if v > 0.74:
            c = mix(base, '#3E5E86', 0.6)
        elif v < 0.2:
            c = mix(base, '#0A1628', 0.5)
        # reflections of the bergs, broken into bands
        dy = y - (HORIZON + 1)
        for tops in (tab, pk):
            if x in tops and dy <= (HORIZON + 1 - tops[x]) * 0.8 and (dy % 3 != 2) and y < 50:
                c = mix(base, '#8AB0D4', 0.5 - dy * 0.03)
        sea.put(x, y, c)
for x in range(0, 64):
    sea.put(x, HORIZON + 1 + 0, '#2E4C72') if not bergs.has(x, HORIZON + 1) else None
b.add(layer(sea), 'bg')

# ---- the floe in front: a snow-topped slab with a blue edge, sitting in the water
floe = Canvas()
FLOE_TOP = 49
fl = {}
for x in range(10, 56):
    # a ragged outline: the far edge wanders, the ends round off
    top = FLOE_TOP + int(round(1.2 * (smooth(x, 13, 3.0) - 0.5)))
    if x < 15:
        top = max(top, FLOE_TOP + (15 - x) // 2 + 1)
    if x > 50:
        top = max(top, FLOE_TOP + (x - 50) // 2 + 1)
    bot = 55 - (1 if x < 12 or x > 53 else 0)
    fl[x] = top
    for y in range(top, bot + 1):
        if y < 53:
            c = '#D8E6F2' if y == top else '#BED4EA' if y < 52 else '#A6C2E0'
            if noise(x, y, 7) > 0.85 or (x + y) % 9 == 0 and y > top:
                c = '#A6C2E0'
        elif y < bot:
            c = '#7AA6D0' if y == 53 else '#5A8EC0'
        else:
            c = '#3E78A6'
        floe.put(x, y, c)
    # the submerged foot of the floe, seen through the water
    if 13 <= x <= 52:
        floe.put(x, bot + 1, '#2A5E8C')
# a small drift of snow piled toward the right end
for x in range(42, 50):
    h = 1 if 43 <= x <= 48 else 0
    if h:
        floe.put(x, fl[x] - 1, '#D8E6F2')
b.add(layer(floe), 'bg')


# ---- ripples on the water: light lines sliding to and fro
def ripples(cv, k, u):
    for y, ph in ((42, 0.0), (45, 0.3), (58, 0.55), (61, 0.8)):
        off = 2.5 * math.sin(TAU * (u + ph))
        for x in range(64):
            if floe.has(x, y) or floe.has(x, y - 1) or floe.has(x, y + 1) or (16 <= x <= 47 and y < 54):
                continue
            v = smooth(x - off, y + 50, 3.5)
            if v > 0.78:
                cv.put(x, y, '#6A8CB6' if v > 0.86 else '#46668E')


b.add(anim_layer(ripples), 'anim')

# ---- three Adélie penguins on the floe, swaying and waddling in place
PEN = {'k': '#1A1E2C', 'K': '#2E3446', 'w': '#F2F6FA', 'W': '#C6D2E2', 'e': '#F2F6FA', 'b': '#C25A48',
       'f': '#E89A86'}
FRONT = [".kkk.",
         "kekek",
         ".kbk.",
         "KwwwK",
         "kwwWk",
         "kwwWk",
         ".wWW.",
         ".f.f."]
SIDE = [".kk..",
        "kkek.",
        "kkkkb",
        "kkww.",
        "Kkww.",
        "kkwW.",
        ".kWW.",
        ".ff.."]


def penguin(cv, x, y, art, lean, lift):
    for r, row in enumerate(art):
        dx = lean if r < 3 else 0
        if r == len(art) - 1:
            row = row.replace('f', '.', 1) if lift == 1 else row[::-1].replace('f', '.', 1)[::-1] if lift == 2 else row
        cv.stamp([row], x + dx, y + r - (1 if lift and r < len(art) - 1 and False else 0), PEN)


def penguins(cv, k, u):
    for px, art, ph, fy in ((20, FRONT, 0.0, 51), (29, SIDE, 0.33, 50), (38, FRONT, 0.6, 52)):
        w = math.sin(TAU * (u + ph))
        lean = -1 if w < -0.55 else 1 if w > 0.55 else 0
        lift = 1 if lean == 1 else 2 if lean == -1 else 0
        penguin(cv, px, fy - 7, art, lean, lift)


b.add(anim_layer(penguins), 'anim')

b.finish({"gradient": ["#2E4686", "#5470AA"]}, ('#FFFFFF', '#EEF4FF'),
         {"title": "Antarctic Icebergs", "category": "nature",
          "description": "Three penguins waddle on an ice floe below pale blue icebergs on a still polar sea. "
                         "#antarctica #penguins #pixelart"},
         speed_ms=170)
