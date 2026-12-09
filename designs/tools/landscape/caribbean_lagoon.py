import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coasts_kit import (CoastBuilder, Canvas, layer, anim_layer, vgrad, ramp, mix, noise, smooth, TAU)  # noqa: E402
from landkit import palm  # noqa: E402
from coasts_kit import PELICAN_SEQ  # noqa: E402

b = CoastBuilder('caribbean-lagoon')
HORIZON = 36

# ---- sky: deep blue overhead, pale at the horizon
SKY = [(0, '#104C9C'), (0.62, '#2470BE'), (0.86, '#74BCE8'), (1, '#C6EAF6')]
sky = Canvas()
vgrad(sky, 0, HORIZON - 1, SKY)
b.add(layer(sky), 'bg', sky=True)


def cumulus(cv, parts, base_y, lit='#FFFFFF', mid='#E8F4FA', shade='#B8D4E6', under='#9CC0DA'):
    pts = []
    for cx, cy, rx, ry in parts:
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and y <= base_y:
                    pts.append((x, y))
    S = set(pts)
    for x, y in S:
        c = mid
        if (x, y - 1) not in S or (x - 1, y - 1) not in S:
            c = lit
        if y >= base_y - 1 or ((x, y + 1) not in S):
            c = shade
        if y == base_y:
            c = under
        if (x + 1, y) not in S and c == mid:
            c = shade
        cv.put(x, y, c)


clouds = Canvas()
cumulus(clouds, [(54, 32, 4, 2.6), (59, 31, 4, 3.2), (63, 32, 3, 2.5), (50, 34, 3, 1.5)], 35)
cumulus(clouds, [(3, 33, 4, 2.2), (8, 34, 3, 1.5), (-1, 32, 3, 2.5)], 35)
cumulus(clouds, [(36, 34, 3, 1.4), (39, 33.5, 2.5, 1.6), (42, 34.5, 2, 1)], 35)
b.add(layer(clouds), 'bg')

# ---- art version: two small fair-weather clouds and a frigatebird riding the breeze
high = Canvas()
cumulus(high, [(19, 12, 4, 2.4), (24, 11, 4, 3.2), (29, 12.5, 3, 2), (15, 13.5, 2.5, 1.2)], 14,
        lit='#FFFFFF', mid='#EAF4FA', shade='#BCD6EA', under='#A0C2DE')
cumulus(high, [(44, 7, 3, 1.6), (47, 6.5, 2.5, 2.0), (50, 7.5, 2, 1.2)], 8,
        lit='#F6FBFE', mid='#DDEEF8', shade='#B0CCE4', under='#98BCDA')
b.art(layer(high), 'deco')
FRIGATE = {'k': '#1E2230', 'K': '#3A4050'}


def frigatebird(cv, k, u):
    y = 21 + int(round(0.7 * math.sin(TAU * u)))
    dip = math.sin(TAU * (u + 0.25)) > 0.5
    art = ["k.........k",
           ".kK.....Kk.",
           "...kKkKk...",
           ".....k....."] if not dip else [
           "...........",
           "kkK.....Kkk",
           "...kKkKk...",
           ".....k....."]
    cv.stamp(art, 36, y - 2, FRIGATE)


b.art(anim_layer(frigatebird), 'anim')

# ---- the sea: navy at the horizon, turquoise, then clear shallows over sand
sea = Canvas()
for y in range(HORIZON, 64):
    t = (y - HORIZON) / (63 - HORIZON)
    base = ramp([(0, '#1460A6'), (0.12, '#1A7EBA'), (0.28, '#20A4C4'), (0.45, '#38C6CA'),
                 (0.7, '#5CDCCE'), (1, '#86EAD6')], t)
    for x in range(64):
        c = base
        if t > 0.42:
            # sand ripples seen through the water, and darker patches of sea grass
            r = math.sin(x * 0.55 + 2.2 * math.sin(y * 0.35) + y * 0.9)
            if r > 0.75:
                c = mix(base, '#C8F6E0', 0.45)
            g = smooth(x, int(y / 3) + 40, 9.0)
            if g < 0.18 and t > 0.55:
                c = mix(base, '#2E9E9C', 0.45)
        else:
            v = smooth(x, y * 7, 3.0 + 6 * t)
            if v > 0.72:
                c = mix(base, '#7ED8E6', 0.35)
            elif v < 0.2:
                c = mix(base, '#0E4E8E', 0.3)
        sea.put(x, y, c)
b.add(layer(sea), 'bg')

# ---- the island: a sand cay ringed by reef, a green mound, three palms
isle = Canvas()
for x in range(3, 31):
    t = (x - 3) / 27
    h = 2.6 * math.sin(math.pi * t) ** 0.7
    top = int(round(38 - h))
    # reef ring, sand, then greenery on the crown
    isle.put(x, 39, '#6FDCD2')
    for y in range(top, 39):
        isle.put(x, y, '#F4E0A6' if y >= 37 else '#E6CA88')
    if 6 <= x <= 26:
        gh = 2.4 * math.sin(math.pi * (x - 6) / 20) ** 0.8 + 0.8 * (smooth(x, 9, 2.5) - 0.5)
        for y in range(int(round(36 - gh)), 37):
            isle.put(x, y, '#2E7C3A' if y > 36 - gh + 1 else '#4AA44E')
for x in (2, 31):
    isle.put(x, 39, '#6FDCD2')
PALM = {"t": "#7A5532", "T": "#A27645", "l": "#2E8A3C", "L": "#58B24A", "d": "#1E6430", "n": "#5A3A1C"}
for bx, by, tx, ty, fr in [(11, 36, 9, 28, [(170, 5, 0.6), (140, 4, 0.7), (100, 3, 0.4), (40, 4, 0.8),
                                             (10, 5, 0.6), (200, 4, 0.5), (-15, 4, 0.5)]),
                           (17, 35, 19, 27, [(175, 5, 0.6), (130, 4, 0.7), (80, 3, 0.4), (35, 4, 0.8),
                                             (5, 5, 0.6), (-20, 4, 0.5), (210, 3, 0.5)]),
                           (23, 36, 25, 30, [(170, 4, 0.6), (120, 3, 0.6), (50, 3, 0.7), (10, 4, 0.6),
                                             (-20, 3, 0.5)])]:
    g = Canvas()
    palm(g, bx, by, tx, ty, 0.0, fr)
    for y in range(64):
        for x in range(64):
            ch = g.get(x, y)
            if ch != '.':
                isle.put(x, y, PALM[ch])
b.add(layer(isle), 'bg')


# ---- shimmering light on the shallow bottom
def caustics(cv, k, u):
    for y in range(51, 64):
        for x in range(64):
            if 50 <= x <= 60:
                continue
            f = (math.sin(x * 0.62 + y * 0.25 + TAU * u) + math.sin(y * 0.95 - x * 0.31 - TAU * u + 1.3)
                 + math.sin((x + 2 * y) * 0.21 + TAU * u + 4.0))
            if f > 2.35:
                cv.put(x, y, '#C4FAEC' if f > 2.6 else '#A6F2E2')


b.add(anim_layer(caustics), 'anim')

# ---- a sloop riding the swell
BOAT = {'s': '#F7F8F2', 'S': '#D6DEE0', 'm': '#5A4A3C', 'h': '#F2F2EC', 'H': '#C8D0D4', 'r': '#2A5C9A',
        'w': '#E6FFFA', 'v': '#1C86A8'}


def boat(cv, k, u):
    lift = int(round(0.6 * math.sin(TAU * u)))
    tilt = int(round(0.7 * math.sin(TAU * u + 1.4)))
    bx, by = 33, 43               # hull's bottom-left
    y0 = by + lift
    # mast and sails, the mast top leaning with the tilt
    for i in range(12):
        x = bx + 5 + (tilt if i > 7 else 0)
        cv.put(x, y0 - 3 - i, BOAT['m'])
    for i in range(10):
        y = y0 - 4 - i
        w = int(round((10 - i) * 0.5))
        lean = tilt if i > 6 else 0
        for j in range(w):                       # mainsail, aft of the mast
            cv.put(bx + 6 + j + lean, y, BOAT['s'] if j < w - 1 else BOAT['S'])
        wj = int(round((8 - i) * 0.45)) if i < 8 else 0
        for j in range(wj):                      # jib, forward of the mast
            cv.put(bx + 4 - j + lean, y, BOAT['S'] if j == 0 else BOAT['s'])
    # hull
    cv.stamp(["hhhhhhhhhhH",
              ".rrrrrrrrr.",
              "..HHHHHHH.."], bx, y0 - 2, BOAT)
    # the water it sits in: a wake line and a bow ripple
    for x in range(bx + 1, bx + 10):
        cv.put(x, y0 + 1, BOAT['v'])
    cv.put(bx, y0, BOAT['w'])
    cv.put(bx - 1, y0 + 1, BOAT['w'])
    cv.put(bx + 10, y0 + 1, BOAT['w'])


b.add(anim_layer(boat), 'anim')

# ---- the post in the shallows
post = Canvas()
for y in range(50, 62):
    under = y >= 58
    post.put(54, y, '#A07C54' if not under else '#5AA49A')
    post.put(55, y, '#7E5E3E' if not under else '#4A9088')
    post.put(56, y, '#5E4430' if not under else '#3A7A76')
post.put(54, 50, '#BC9668')
post.put(55, 50, '#A07C54')
for x, y, c in [(52, 58, '#DFFFF6'), (53, 58, '#B4F4E6'), (57, 58, '#B4F4E6'), (58, 58, '#DFFFF6'),
                (53, 59, '#3A9C98'), (57, 59, '#3A9C98')]:
    post.put(x, y, c)
b.add(layer(post), 'bg')

# ---- a brown pelican on the post, shifting its head
PEL = {'h': '#F4ECD8', 'c': '#E8C45A', 'e': '#1A1410', 'b': '#D6A858', 'p': '#8A6440', 'n': '#E2D8C2',
       'B': '#8C7C6A', 'L': '#A8988A', 'D': '#5E5044', 'k': '#2E261E', 'f': '#3A3028'}
SEQ = PELICAN_SEQ


def pelican(cv, k, u):
    cv.stamp(SEQ[k], 49, 39, PEL)


b.add(anim_layer(pelican), 'anim')

b.finish({"gradient": ["#104C9C", "#2470BE"]}, ('#FFFFFF', '#FFF6DC'),
         {"title": "Caribbean Lagoon", "category": "nature",
          "description": "A sloop rocks on turquoise shallows by a palm island while a pelican keeps watch "
                         "from its post. #caribbean #lagoon #pixelart"},
         speed_ms=170)
