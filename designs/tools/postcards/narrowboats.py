"""narrowboats: Narrowboats, the fourth design of Summer Postcards (2027-06-05).

The picture. A bright June morning below a canal lock. A long, low narrowboat lies side on
across the foreground, bow to the left: black hull, upswept painted bow, deep green and red
cabin with cream panels of painted roses and brass-ringed portholes, and on its roof flower
pots, a painted watering can and a black chimney with a brass band; the tiller curves over
the stern. A second boat, blue and yellow, is moored beyond at the towpath, below the
lock-keeper's white cottage with a rose climbing round its door. To the left the lock's pair
of black gates, their long balance beams tipped white, stand between wet brick walls, with a
humpbacked brick bridge behind them, a willow over it, and fields and hedges beyond. Cow
parsley and buttercups grow at the water's edge. No names or numbers on the boats.

The loop, 48 frames at 200 ms (9.6 s). The story: from frame 3 a mallard pair and four
ducklings come out of the plants at the right, paddle across in front of the boat two whole
pixels a frame, and go in among the plants at the left by frame 45; their ripples fade behind them.
Meanwhile each boat dips a pixel once and rises again, a wisp of smoke leaves the chimney, a
thin spill falls between the gates and the boats' colours waver in the water.

The face. The bridge's hump is at row 27 and all else sits below it, but for the willow and
the cottage in the side columns; the sky behind the clock is still. The art version has a
taller boat and lock, the whole cottage, and the bridge, willows and clouds up in the sky.

Flicker. A duckling is 3 px long and the family keeps 6 px from one to the next in a file, so a
pixel is lit again only after 3 frames (0.6 s). Along each row of a duck the tones rise once
and fall once (the drake's bill and head are alike in luma, his ring the peak). Each
boat's dip is one crisp pixel down and, 4.8 s later, one up, the bow a few frames before the
stern so that no frame moves the whole boat, and the spill is a slow wave moving down.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, noise, shade, stops_colour, vnoise  # noqa: E402

SLUG = 'narrowboats'
META = {"title": "Narrowboats", "category": "nature",
        "description": "Painted narrowboats lie below a canal lock on a summer morning as a family "
                       "of ducks paddles past. #narrowboat #summer #pixelart"}

pk.register_ramps({
    'sp_nb_brick': pk.make_ramp(['#3A1C34', '#6E3440', '#A8564A', '#D08060', '#F0B48C']),
    'sp_nb_green': pk.make_ramp(['#06281E', '#0A4430', '#116A42', '#2E9458', '#8CCC88']),
    'sp_nb_red':   pk.make_ramp(['#4A0E24', '#8A1628', '#CC2A2C', '#EC5640', '#FFA080']),
    'sp_nb_slate': pk.make_ramp(['#343454', '#50547A', '#757C9C', '#9CA6BC', '#CCD4DC']),
    'sp_nb_willow': pk.make_ramp(['#1C4A3C', '#3A7444', '#6C9E4C', '#A4C462', '#DCE894']),
})
BRASS, BRASS_DK, CREAM, INK = '#FFD45A', '#D08A2C', '#FFF2D2', '#1A1A2E'

# rows: wl the near boat's waterline (its first row of water), wl2 the far water's, gate the
# balance beams' row, hump the bridge's top, bank the top of the right bank
FACE = dict(wl=57, wl2=44, boat=(3, 3, 6), gate=34, hump=27, lock=21, bank=34, cottage=(54, 15, 15), hill=31,
            far=(37, 4), clouds=[], willow=(1, 8, 8.0, 17), tree2=(45, 31, 4.5, 4.5), ducks=57)
ART = dict(wl=54, wl2=39, boat=(3, 4, 7), gate=26, hump=14, lock=21, bank=28, cottage=(46, 9, 19), hill=22,
           far=(37, 4), clouds=[(17, 3, 15), (41, 6, 11)], willow=(3, 3, 10.5, 24),
           tree2=(41, 19, 5.5, 7), ducks=56)


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


# ---- the still picture

def cloud(f, x0, y, w):
    for (dy, a, b) in ((0, 0.3, 0.62), (1, 0.14, 0.84), (2, 0.0, 1.0)):
        for x in range(x0 + round(a * w), x0 + round(b * w)):
            put(f, x, y + dy, ['#FFFFFF', '#F8FAFA', '#D4E4F2'][dy])


def willow(f, cx, top, rx, h, seed=3):
    """A willow: a domed crown whose fronds hang in strands, lit from the upper left."""
    for x in range(int(cx - rx - 1), int(cx + rx + 2)):
        u = (x + 0.5 - cx) / rx
        if abs(u) >= 1:
            continue
        t = top + (1 - math.sqrt(1 - u * u)) * h * 0.4
        strand = noise(x, seed, 2)
        b = top + h * (0.62 + 0.4 * noise(x, seed, 7) + 0.12 * abs(u))
        for y in range(round(t), round(b)):
            d = (y - t) / h
            s = 8.0 - 2.2 * (u + 0.3) - 2.6 * d + (3.4 * (strand - 0.5) if y - t > 3 else 0) + (0.6 if y - t < 2 else 0)
            if y > b - 2:
                s += 0.8
            put(f, x, y, shade('sp_nb_willow', round(max(1.4, s) * 1.5) / 1.5))


def bush(f, cx, cy, rx, ry, seed):
    for y in range(int(cy - ry), int(cy + ry + 1)):
        for x in range(int(cx - rx), int(cx + rx + 2)):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if dx * dx + dy * dy < 1 + 0.35 * (noise(x, y // 2, seed) - 0.5):
                put(f, x, y, shade('sp_leaf', round(5.6 - 1.8 * dx - 1.8 * dy + 1.5 * (vnoise(x, y, 2.2, seed) - 0.5))))


def bridge(f, L):
    """The humpbacked bridge: a pale coping over brick, and an arch with the canal beyond."""
    cx, hump, foot = L['lock'], L['hump'], L['gate'] + 3
    R = 7.5 if L['hump'] < 20 else 7.0
    spring = L['gate'] + 1
    rise = spring - hump - 3.5
    for x in range(0, 42):
        u = (x + 0.5 - cx) / 20
        top = round(hump + (foot - hump - 1) * 0.62 * abs(u) ** 1.7)
        for y in range(top, foot + 2):
            e = ((x + 0.5 - cx) / R) ** 2 + (max(0, spring - y - 0.5) / rise) ** 2
            if e < 1:
                far = (spring - y) / rise
                c = mix('#8CC070', '#DDF0E4', min(1, far * 1.3)) if y < spring - 2 else shade('sp_canal', 7)
                if x < cx - R + 2:
                    c = shade('sp_nb_brick', 2.2)
                f[(x, y)] = c
            elif e < 1.5 and y < spring:
                f[(x, y)] = shade('sp_nb_brick', 7.2 if (x + y) % 2 else 6.2)         # the arch's ring
            elif y == top:
                f[(x, y)] = shade('sp_stone', 8.5 - 1.2 * max(0, u))
            elif y == top + 1:
                f[(x, y)] = shade('sp_nb_brick', 3.4)
            else:
                off = 2 if (y % 4) < 2 else 0
                f[(x, y)] = shade('sp_nb_brick', 5.0 - 0.8 * u + (0.8 if ((x + off) // 4 + y // 2) % 2 else 0))


def lock(f, L):
    """The wet brick walls, and the pair of gates with their beams."""
    cx, g, wl = L['lock'], L['gate'], L['wl2']
    for x in range(0, 38):
        inside = abs(x + 0.5 - cx) < 7
        for y in range(g + 2, wl):
            if inside:
                continue
            if y == g + 2:
                c = shade('sp_leaf', 6.5 + (x * 7 % 3 == 0))
            elif y == g + 3:
                c = shade('sp_stone', 8 if x < cx else 7)
            else:
                wet = (y - g - 3) / (wl - g - 3)
                off = 2 if y % 2 else 0
                c = shade('sp_nb_brick', 5.4 - 2.6 * wet + (0.7 if (x + off) % 4 == 0 else 0))
                if wet > 0.6:
                    c = mix(c, '#2A5A40', 0.45)
            f[(x, y)] = c
    tall = wl - g - 3
    for x in range(cx - 7, cx + 7):                       # the two leaves: planks, rails and a brace
        left = x < cx
        i = x - cx + 7 if left else cx + 6 - x             # 0 at the heel, 6 where they meet
        for y in range(g + 1, wl):
            c = '#2C2C44' if i % 2 else '#24243A'
            if abs((wl - 2 - y) - i * tall / 6) < 0.8:
                c = '#5E6080'
            if y in (g + 3, wl - 2) or i == 0:
                c = '#6C6E90'
            if i == 6:
                c = '#50527A'
            f[(x, y)] = c if left else mix(c, '#14142A', 0.3)
    for side in (-1, 1):                                   # the beams, dropping outward, apart in the middle
        for i in range(1, 18):
            x = cx - 1 - i if side < 0 else cx + i
            y = g - 1 + i // 7
            tip = i >= 15
            put(f, x, y, '#FFFFFF' if tip else '#5A5A7A')
            put(f, x, y + 1, '#E4E8F0' if tip else INK)


def cottage(f, L, art):
    x0, top, w = L['cottage']
    foot = L['bank']
    eave = top + (8 if art else 9)
    x1 = x0 + w
    for y in range(top - 3, top + 4):                       # the chimney
        for x in (N - 5, N - 4, N - 3):
            put(f, x, y, shade('sp_nb_brick', 6.4 - 1.2 * (x - N + 5)) if y > top - 3 else shade('sp_terracotta', 7))
    for y in range(top, eave):
        t = (y - top) / (eave - top)
        inset = round((1 - t) * (5 if art else 3)) - 1
        for x in range(x0 + inset, x1 + 1):
            put(f, x, y, shade('sp_nb_slate', 6.6 - (1.4 if (y - top) % 2 else 0) - 1.0 * (x - x0) / w
                               + (0.6 if (x + (y // 2) * 2) % 4 == 0 else 0) + (1.2 if y == top else 0)))
    for y in range(eave, foot):
        for x in range(x0, x1):
            put(f, x, y, shade('sp_white', 4.4 if y == eave else 8.4 - 0.9 * (x - x0) / w))
    def window(x, y, h):
        for i in range(3):
            for j in range(h):
                put(f, x + i, y + j, '#3E5A8C' if j else '#6E90BC')
            put(f, x + i, y + h, shade('sp_stone', 5))
    door = x0 + (8 if art else 6)
    if art:
        window(x0 + 2, eave + 3, 4)
        window(x0 + 13, eave + 3, 4)
    else:
        window(x0 + 1, eave + 3, 3)
    for y in range(foot - (7 if art else 6), foot):
        for x in range(door, door + 3):
            put(f, x, y, shade('sp_nb_green', 6.5 if x < door + 2 else 5))
    # the climbing rose: up one side of the door, over it, along under the eave
    dt = foot - (8 if art else 7)
    vine = [(door - 1, y) for y in range(dt, foot)] + [(door + i, dt) for i in range(0, 4)] + \
           [(door - 2, y) for y in range(dt - 1, foot - 3)] + [(door + i, dt - 1) for i in range(-1, 4)] + \
           [(door + 3, y) for y in range(dt, foot - 4)]
    for (x, y) in vine:
        put(f, x, y, shade('sp_leaf', 4 + 2 * noise(x, y, 5)))
    for (dx, y) in ((-2, dt), (-1, dt + 2), (0, dt - 1), (2, dt), (3, dt - 1), (-2, dt + 3), (3, dt + 2)):
        put(f, door + dx, y, shade('sp_pink', 7))
        if dx % 2 == 0:
            put(f, door + dx, y + 1, shade('sp_pink', 4.6))


def umbel(f, x, y, foot, r=1):
    for j in range(y + 1, foot):
        put(f, x, j, shade('sp_leaf', 5))
    for i in range(-r, r + 1):
        put(f, x + i, y, '#FFFFFF')
        if r > 1 and abs(i) < r:
            put(f, x + i, y - 1, '#FFFFFF')
        put(f, x + i, y + 1, '#D6E4D0' if (i + r) % 2 == 0 else shade('sp_leaf', 6))


def still(v, L):
    f = {}
    for y in range(N):
        for x in range(N):
            f[(x, y)] = stops_colour(pk.SKY_DAY, y)
    for c in L['clouds']:
        cloud(f, *c)
    if not v.art:
        for (x0, x1, y, c) in ((56, 63, 7, '#FFFFFF'), (55, 63, 8, '#F8FAFA'), (54, 63, 9, '#D4E4F2')):
            for x in range(x0, x1 + 1):
                f[(x, y)] = c
    hill = L['hill']
    for x in range(N):                                       # fields and hedges
        a = round(hill + 1.6 * math.sin(x / 9.0 + 1.2))
        b = round(hill + 3 + 1.2 * math.sin(x / 7.0 + 4))
        for y in range(a, N):
            far = y < b
            c = mix(shade('sp_leaf', 8.4 if (x // 9) % 2 else 7.4), '#CEE8F2', 0.35) if far else shade('sp_leaf', 7.2)
            if y == a and noise(x // 3, 2, 6) > 0.35 or y == b:
                c = mix(shade('sp_leaf', 4.5), '#A8D0DC', 0.3 if far else 0.12)
            f[(x, y)] = c
    cx, cy, rx, ry = L['tree2']
    bush(f, cx, cy, rx, ry, 4)
    bridge(f, L)
    if v.art:
        bush(f, 5, 23, 6.5, 5, 11)
    lock_top, bank, wl2 = L['gate'], L['bank'], L['wl2']
    for x in range(36, N):                                   # the right bank and its towpath
        edge = bank + (1 if x < 39 else 0)
        for y in range(edge, wl2):
            j = y - edge
            f[(x, y)] = (shade('sp_sand', 7.2 - 0.5 * (x % 5 == 0) - j) if j < 2
                         else shade('sp_leaf', 6.2 + 1.2 * noise(x, y, 3)))
    cottage(f, L, v.art)
    lock(f, L)
    x, top, rx, h = L['willow']
    for y in range(top + 5, lock_top + 3):                   # the trunk
        for i in (0, 1):
            put(f, i, y, shade('sp_timber', 5 - 1.6 * i))
    willow(f, x, top, rx, h)
    umbel(f, 39, bank + 3, bank + 8)
    umbel(f, 42, bank + 2, bank + 5)
    for x in (51, 59):
        umbel(f, x, bank + 2, bank + 4)
    for x in (37, 40, 48, 55, 62):
        put(f, x, bank + 2 + (x % 2) * 2, '#FFDE3C')
    return f


# ---- the boats: {(x, y): colour} at rest, two rows deeper than the waterline shows

ROSE = {'r': '#E8343C', 'p': '#FF9CA8', 'g': '#2C8C4C', 'y': '#FFDC50', 'w': CREAM}


def stamp(out, x, y, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                out[(x + i, y + j)] = legend[ch]


def porthole(out, x, y):
    stamp(out, x, y, [".bB.", "bnmB", "BmmB", ".BB."],
          {'b': '#FFE88C', 'B': '#F4BC48', 'n': '#4C78A8', 'm': '#182A4C'})


def near_boat(L):
    x0, hh, hc = L['boat']
    wl = L['wl']
    W = 58
    out = {}

    def at(u, r, c):                # u along from the bow, r rows up from the waterline
        out[(x0 + u, wl - 1 - r)] = c
    for u in range(W):
        sheer = hh + (3.2 * ((13 - u) / 13) ** 1.3 if u < 13 else 1 if u > 51 else 0)
        top = round(sheer)
        for r in range(-2, top):
            lo = 4.2 * (1 - max(0, r + 0.5) / (hh + 3.2)) ** 1.6
            hi = W - 1 - (3 if r < 1 else 1 if r < 2 else 0)
            if u < lo or u > hi:
                continue
            c = '#23233A' if r > 0 else INK
            if r == top - 1:
                c = shade('sp_nb_red', 6.5) if u < 13 or u > 51 else '#5C5C7C'
            elif r == top - 2 and u < 10 and r > 0:
                c = BRASS
            elif r == top - 2 and u > 51:
                c = BRASS
            at(u, r, c)
    c0, c1 = 14, 49
    for u in range(c0, c1 + 1):
        i = u - c0
        for j in range(hc):
            s = 4.6 + 1.5 * j / hc
            red = i <= 7 or i >= 27
            c = shade('sp_nb_red' if red else 'sp_nb_green', s + (0.2 if red else 0))
            if i in (8, 26):
                c = CREAM
            elif j == 0:
                c = BRASS_DK if not red else shade('sp_nb_red', 3)
            elif 15 <= i <= 19 and j >= 1:
                c = CREAM
            at(u, hh + j, c)
        at(u, hh + hc, CREAM if i % 12 else '#E0C8A0')       # the cabin-top edge, in the sun
    py = wl - hh - hc + (hc > 6)
    for i in (2, 10, 21, 30):
        porthole(out, x0 + c0 + i, py)
    stamp(out, x0 + c0 + 15, py, [".rp.g", "grrg.", ".g.rp", "..grr"], ROSE)
    # the sloping cover over the foredeck
    for u in range(8, c0):
        h = hh + 1 + round((hc - 1) * (u - 7) / (c0 - 7))
        for r in range(hh, h):
            if (x0 + u, wl - 1 - r) not in out or r >= hh + 2:
                at(u, r, shade('sp_nb_green', 4.0 if r < h - 1 else 8.4))
    # the stern: a bulkhead, the rudder post, and the tiller curving back over the deck
    for j in range(hc):
        at(c1 + 1, hh + j, shade('sp_nb_red', 2.6))
    for r in range(hh + 1, hh + 4):
        at(W - 2, r, '#2A2A44')
    for (u, r, c) in ((W - 2, hh + 4, '#EC5640'), (W - 3, hh + 5, '#EC5640'), (W - 4, hh + 5, CREAM),
                      (W - 5, hh + 5, '#EC5640'), (W - 6, hh + 4, BRASS), (W - 7, hh + 4, BRASS)):
        at(u, r, c)
    # on the roof
    ry = wl - 1 - hh - hc - 1                              # the row just above the roof
    R = x0 + c0

    def pot(i, petals, leaf):
        stamp(out, R + i, ry - 3, [".a.b", "bLaL", ".tt.", ".TT."],
              {'a': petals[0], 'b': petals[1], 'L': leaf, 't': shade('sp_terracotta', 7), 'T': shade('sp_terracotta', 5)})
    pot(6, ('#FF6E8C', '#FFFFFF'), '#4CA850')
    stamp(out, R + 11, ry - 3, ["...bb..", "y.rrrb.", ".yrprb.", "..yyy.."],
          {'b': shade('sp_blue', 8), 'y': BRASS, 'r': shade('sp_blue', 6), 'p': '#FF6E8C'})
    pot(19, ('#FFDE3C', '#FF7A3C'), '#4CA850')
    pot(24, ('#FFFFFF', '#E86AC0'), '#4CA850')
    cy = ry - (4 if hc > 6 else 3)
    for y in range(cy, ry + 1):
        for i in (30, 31):
            out[(R + i, y)] = BRASS if y == cy + 1 else ('#3C3C58' if i == 30 else INK)
    out[(R + 29, cy)] = out[(R + 32, cy)] = INK
    return out, (R + 30, cy - 1)


def far_boat(L):
    """The blue and yellow boat, moored at the towpath and running off the right edge."""
    x0, hc = L['far']
    wl = L['wl2']
    out = {}

    def at(u, r, c):
        out[(x0 + u, wl - 1 - r)] = c
    for u in range(N - x0):
        top = 2 + (round(1.8 * ((7 - u) / 7) ** 1.3) if u < 7 else 0)
        for r in range(-2, top):
            if u < 2.6 * (1 - max(0, r) / 4) ** 1.6:
                continue
            at(u, r, shade('sp_lemon', 6) if r == top - 1 and u < 8 else '#50587C' if r == top - 1 else '#20243C')
    for u in range(7, N - x0):
        i = u - 7
        for j in range(hc):
            c = shade('sp_blue', 3.4 + 1.4 * j / hc)
            if 6 <= i <= 9 or 16 <= i <= 21:
                c = shade('sp_lemon', 5.4 + j * 0.3)
            at(u, 2 + j, c)
        at(u, 2 + hc, CREAM)
    for i in (2, 12):                                       # round lights: a brass glint over the glass
        y = wl - 3 - hc + (1 if hc < 5 else 2)
        stamp(out, x0 + 7 + i, y, ["bB", "nm"], {'b': '#FFE88C', 'B': BRASS, 'n': '#BCE0F0', 'm': '#182C58'})
    for i, c in ((7, '#E8343C'), (8, '#2C8C4C'), (18, '#E8343C'), (19, '#FF9CA8')):
        at(7 + i, 2 + hc // 2, c)
    for u in (5, 6):
        at(u, 2, shade('sp_blue', 3))
        at(u, 3, shade('sp_blue', 5 if u == 6 else 3))
    at(6, 4, shade('sp_blue', 5))
    ry = wl - 1 - 2 - hc - 1
    for i, c in ((3, '#FF7A3C'), (4, '#FFDE3C'), (5, '#FF7A3C')):
        out[(x0 + 7 + i, ry - 1)] = c
        out[(x0 + 7 + i, ry)] = shade('sp_terracotta', 5) if i == 4 else '#4CA850'
    return out


def lay_boat(f, boat, k, down, up, joins, wl):
    """A boat that sits one row lower from frame `down` to frame `up`, cut off at its waterline.
    It pitches: the bow goes first and each length beyond a column in `joins` a frame later,
    as a tilted line is drawn, so no one frame moves the whole boat."""
    for (x, y), c in boat.items():
        late = sum(x >= j for j in joins)
        y += down + late <= k < up + late
        if y < wl:
            put(f, x, y, c)


# ---- the ducks

DRAKE = ["..gg....",
         ".bgg...k",
         "..wssssk",
         "..rssss."]
HEN = [".hh....",
       "ohhmmm.",
       ".hmmmmm"]
CHICK = ["y..",
         "yYY"]
DUCKS = {'g': '#2FA868', 'b': '#C89430', 'w': '#FFFFFF', 's': '#D8D8DE', 'k': '#3C4454', 'r': '#A4583C',
         'h': '#E0B484', 'o': '#F0A848', 'm': '#C48C58', 'y': '#FFE454', 'Y': '#F4CC3C'}
# (sprite, pixels behind the leader, rows below the family's top row)
FAMILY = [(DRAKE, 0, 3), (HEN, 4, 0), (CHICK, 12, 1), (CHICK, 18, 1), (CHICK, 14, 4), (CHICK, 20, 4)]
START, STEPS, SPEED_PX, FROM = 3, 43, 2, 62      # on the last step the family is wholly off the panel


def leader(k):
    return FROM - SPEED_PX * (k - START)


def ducks(f, L, k):
    if not START <= k < START + STEPS:
        return
    for rows, back, down in FAMILY:
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in DUCKS:
                    put(f, leader(k) + back + i, L['ducks'] + down + j, DUCKS[ch])


def ripples(f, L, k):
    """Short pale lines left behind the drake, the hen and the last duckling, each fading over
    eight frames; none is lit again before the next loop."""
    top = L['ducks']
    for (y, tail) in ((top + 3, 24), (top + 6, 24)):
        for x in range(N):
            if (x // 3) % 3 == 2 or not top <= y < N:
                continue
            age = (k - START - (FROM + tail - x) / SPEED_PX) % pk.FRAMES     # frames since that tail passed x
            if 0 <= age < 10:
                a = 0.34 * min(1.0, (age + 1) / 3) * (1 - max(0, age - 3) / 7)
                put(f, x, y, mix(f[(x, y)], '#DCF4E4', a))


# ---- the plants at the water's edge, in front of everything

def plants(v, L):
    f = {}
    base = L['ducks'] - 1
    for x in range(N):
        e = x if x < 32 else N - 1 - x
        lim = 8 if x < 32 else 6
        if e > lim:
            continue
        h = (1 - (e / (lim + 1)) ** 1.6) * 6.0 + 2.2 * noise(x, 3, 9)
        for y in range(round(N - h), N):
            f[(x, y)] = shade('sp_leaf', 2.6 + 4.2 * noise(x, 1, 8) + (1.2 if y - (N - h) < 1.5 else 0) - 0.25 * (y - N + h))
    for (x, y, r) in ((1, base - 3, 1), (5, base + 2, 1), (62, base - 1, 1), (58, base + 3, 1)):
        umbel(f, x, y, N - 2, r)
    for (x, y) in ((3, base + 3), (7, base + 5), (0, base + 4), (60, base + 5), (63, base + 4)):
        put(f, x, y, '#FFDE3C')
    return f


# ---- the frames

def spill(f, L, k):
    """A thin fall of water where the gates meet: a slow wave of light moving down it."""
    cx, g, wl = L['lock'], L['gate'], L['wl2']
    for y in range(g + 5, wl):
        w = 0.5 + 0.5 * math.sin(2 * math.pi * (k / 12 - (y - g) / 8))
        t = (y - g - 5) / (wl - g - 6)
        f[(cx, y)] = mix(f[(cx, y)], '#E8FAFC', (0.3 + 0.35 * t) + 0.25 * w)
        if t > 0.4:
            f[(cx - 1, y)] = mix(f[(cx - 1, y)], '#A8DCE4', 0.2 + 0.25 * t + 0.2 * w)
    for i in range(-3, 3):
        w = 0.5 + 0.5 * math.sin(2 * math.pi * (k / 24 + i * i / 9))
        f[(cx + i, wl)] = mix(f[(cx + i, wl)], '#F0FFFA', (0.75 if abs(i + 0.5) < 2 else 0.4) * (0.7 + 0.3 * w))


def paint(v):
    L = ART if v.art else FACE
    n, wl, wl2 = v.n, L['wl'], L['wl2']
    base = still(v, L)
    near, (sx, sy) = near_boat(L)
    far = far_boat(L)
    front = plants(v, L)
    above = []
    for k in range(n):
        f = dict(base)
        spill(f, L, k)
        lay_boat(f, far, k, 19, 43, (50,), wl2)
        above.append(f)
    mid = [(x, y) for y in range(wl2, wl) for x in range(N)]
    back = pk.reflection(n, above, wl2, mid, lambda x, y: shade('sp_canal', 5.2 - 0.06 * (y - wl2)),
                         strength=0.5, squash=0.8, fade=lambda j: max(0.25, 1 - j / 14), amp=0.6, wavelength=6)
    smoke_top = max(28 if not v.art else 8, sy - 22)
    cells = {}
    for y in range(smoke_top, sy + 1):
        t = (sy - y) / 18
        cx = sx + 1 - 6.5 * t + 1.2 * math.sin(t * 5)
        for x in range(int(cx - 3), int(cx + 4)):
            a = (1 - abs(x + 0.5 - cx) / (1.3 + 1.4 * t)) * 1.0 * max(0, 1 - t * 0.75)
            if a > 0.05 and 0 <= x < N:
                cells[(x, y)] = a
    puff = pk.veil_alpha(n, sorted(cells), lambda x, y: cells[(x, y)], lambda x, y: 0.12 + (sy - y) / 46, 0.62)
    frames = []
    for k in range(n):
        f = above[k]
        for q, c in back[k].items():
            f[q] = c
        spill(f, L, k)
        f = pk.lay_veil(f, puff[k], '#F4F4F8')
        lay_boat(f, near, k, 8, 32, (17, 26, 43), wl)
        frames.append(f)
    low = [(x, y) for y in range(wl, N) for x in range(N)]
    glass = pk.reflection(n, frames, wl, low, lambda x, y: shade('sp_canal', 2.9 - 0.1 * (y - wl)),
                          strength=0.6, squash=0.55, fade=lambda j: max(0.35, 1 - j / 7), amp=0.7, wavelength=5)
    for k, f in enumerate(frames):
        f.update(glass[k])
        ripples(f, L, k)
        ducks(f, L, k)
        f.update(front)
    pk.press(v, frames, 'canal')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'SKY_DAY': pk.SKY_DAY})
    pk.review(SLUG, keys=(0, 14, 22, 30))
    pk.finish(problems, code)
