"""colourful-harbour: Colourful Harbour, the seventh design of Summer Postcards (2027-06-13).

The picture. A long, clear northern summer evening on a flat harbour canal, seen straight on.
Six painted townhouses stand side by side along the quay: deep blue, ochre, coral, white, moss
green and brick red, of unequal width and height, with steep plain tiled roofs, dormers,
chimneys and white-framed windows in neat rows. Two old wooden sailing boats lie large in
front of them, a varnished one with two masts and a dark blue one with one, their cream sails
furled on slanting booms and their tall masts rising past the roofs. Between them, on the pale
stone quay, two people sit at a café table under a parasol, a third stands beside them,
and a bicycle leans on a bollard. The sun is low at the left: the upper walls are gold with it, and the
street, the boats' far sides and the water lie in cool blue shade. It is our own row in the
style of Nyhavn in Copenhagen, drawn from no real view.

The loop, 48 frames at 200 ms (9.6 s). From frame 1 an open wooden motor boat with a helmsman
and two passengers comes in over the left edge and crosses the canal, two whole pixels a
frame; a passenger waves, the one standing at the café waves back, and by frame 44 the boat has
left over the right edge. Its wake dips the varnished boat twice and then the blue one, a pixel
at a time, masts and all. The house colours in the water sway once a loop. In the art version two
gulls glide round above the roofs.

The face. The houses stand below row 27; only the two main masts rise beside the clock, in the
side columns. The art version has the houses a storey taller under full masts, clouds and gulls.

Flicker. The people in the motor boat sit 7 px apart, so a pixel is lit again only after three
frames. The reflections are wide soft bands that sway one pixel each way, once a loop, and
every dip of a moored boat is held for five frames or more.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postcards_kit as pk  # noqa: E402
from postcards_kit import N, mix, noise, shade, stops_colour  # noqa: E402

SLUG = 'colourful-harbour'
META = {"title": "Colourful Harbour", "category": "nature",
        "description": "Painted townhouses glow in the evening sun behind old wooden boats on a Copenhagen "
                       "canal, and a passing boat waves to the café. #copenhagen #summer #pixelart"}

pk.register_ramps({
    'sp_ch_blue':  pk.make_ramp(['#16204C', '#203C80', '#2C5CB0', '#4480D0', '#8CB4E8']),
    'sp_ch_ochre': pk.make_ramp(['#5A3838', '#A86C34', '#E8A42C', '#FFC848', '#FFE698']),
    'sp_ch_coral': pk.make_ramp(['#5C2444', '#A84450', '#EC6C58', '#FF9478', '#FFCCAC']),
    'sp_ch_white': pk.make_ramp(['#56587E', '#969CBC', '#D8D8DC', '#FFF4DC', '#FFFCF0']),
    'sp_ch_moss':  pk.make_ramp(['#203C3C', '#3C6444', '#6C9444', '#9CBC58', '#D4E090']),
    'sp_ch_brick': pk.make_ramp(['#40142C', '#801C30', '#BC3030', '#DC5040', '#F89470']),
    'sp_ch_slate': pk.make_ramp(['#2C3054', '#444C74', '#646C90', '#8C90A8', '#C4BCBC']),
    'sp_ch_varnish': pk.make_ramp(['#2C1424', '#5C2C28', '#9C5028', '#D08038', '#FFC470']),
    'sp_ch_navy':  pk.make_ramp(['#0C1030', '#182048', '#283868', '#48609C', '#90A8D0']),
})
SKY = [(0, '#7CA8E4'), (10, '#9CC0EC'), (20, '#C4D6EC'), (28, '#F0E0CC'), (36, '#FFD8A0'), (46, '#FFC880')]
ART_SKY = [(0, '#78A4E2'), (8, '#A0C0EA'), (15, '#D4DAE4'), (21, '#F6DFBC'), (27, '#FFD090'), (46, '#FFC880')]
COOL = '#2A3878'
GLASS, GLASS_LT, GOLD = '#28305C', '#4C6494', '#FFD870'
CREAM, SKIN, SPAR, SPAR_DK = '#FFF2D0', '#F4B890', '#B06C34', '#5C3430'
# each wall's colour in the water, a little stronger than the wall, for the water greys it
HUES = {'sp_ch_blue': '#3878E0', 'sp_ch_ochre': '#FFB428', 'sp_ch_coral': '#FF7A5C', 'sp_ch_white': '#FFF0D8',
        'sp_ch_moss': '#9CC848', 'sp_ch_brick': '#E43C38'}
WATER = [(0, '#1C5C6C'), (40, '#174C64'), (100, '#123C58')]

# A house: x, width, ridge row, eave row, wall ramp, roof ramp, roof ('plane' or 'gable'),
# windows' x (each two panes wide, or with a mullion between them where `bar`), bar, first window row, rows of windows,
# dormers' x, chimney x (None: none)
FACE = dict(
    base=47, wl=53, pitch=6, shade=40,
    houses=[
        (0, 10, 27, 33, 'sp_ch_blue', 'sp_terracotta', 'plane', (1, 6), True, 35, 1, (2,), 9),
        (10, 10, 28, 35, 'sp_ch_ochre', 'sp_ch_brick', 'gable', (1, 4, 7), False, 36, 1, (), None),
        (20, 13, 31, 35, 'sp_ch_coral', 'sp_ch_slate', 'plane', (1, 4, 7, 10), False, 37, 1, (5,), 22),
        (33, 7, 28, 33, 'sp_ch_white', 'sp_terracotta', 'plane', (1, 4), False, 35, 1, (2,), None),
        (40, 10, 31, 36, 'sp_ch_moss', 'sp_ch_brick', 'plane', (1, 6), True, 37, 1, (3,), 47),
        (50, 14, 28, 34, 'sp_ch_brick', 'sp_ch_slate', 'plane', (1, 4, 7, 10), False, 36, 1, (2,), 60)],
    boats=[dict(x=1, w=21, wl=57, mast=7, top=7, bow=-1, ramp='sp_ch_varnish', trim='#F4E0B0', boom=9, mizzen=(18, 29), low=((22, 28), (33, 39))),
           dict(x=42, w=21, wl=57, mast=56, top=10, bow=1, ramp='sp_ch_navy', trim='#F0C050', boom=11, mizzen=None, low=((37, 44),))],
    cafe=22, bike=35, clouds=[(-6, 5, 3), (54, 70, 4)], gulls=())
ART = dict(
    base=46, wl=52, pitch=7, shade=36,
    houses=[
        (0, 10, 13, 20, 'sp_ch_blue', 'sp_terracotta', 'plane', (1, 6), True, 22, 3, (2,), 9),
        (10, 10, 14, 23, 'sp_ch_ochre', 'sp_ch_brick', 'gable', (1, 4, 7), False, 25, 2, (), None),
        (20, 13, 18, 25, 'sp_ch_coral', 'sp_ch_slate', 'plane', (1, 4, 7, 10), False, 27, 2, (2, 7), 22),
        (33, 7, 11, 17, 'sp_ch_white', 'sp_terracotta', 'plane', (1, 4), False, 19, 3, (2,), 37),
        (40, 10, 19, 26, 'sp_ch_moss', 'sp_ch_brick', 'plane', (1, 6), True, 28, 2, (3,), 47),
        (50, 14, 14, 21, 'sp_ch_brick', 'sp_ch_slate', 'plane', (1, 4, 7, 10), False, 23, 3, (2, 9), 59)],
    boats=[dict(x=1, w=21, wl=56, mast=7, top=3, bow=-1, ramp='sp_ch_varnish', trim='#F4E0B0', boom=9, mizzen=(18, 14), low=((22, 28), (33, 39))),
           dict(x=42, w=21, wl=56, mast=56, top=2, bow=1, ramp='sp_ch_navy', trim='#F0C050', boom=11, mizzen=None, low=((37, 44),))],
    cafe=22, bike=35, clouds=[(10, 30, 4), (37, 54, 8)],
    gulls=((26, 10, 4, 2, 0.0), (45, 4, 4, 1, 0.45)))


def put(f, x, y, c):
    if 0 <= x < N and 0 <= y < N:
        f[(x, y)] = c


def tint(f, x, y, c, a):
    if (x, y) in f:
        f[(x, y)] = mix(f[(x, y)], c, a)


# ---- the houses

def window(f, x, y, h, bar, frame, lit):
    """White head and sill over two upright panes, side by side or with a white mullion between."""
    w = 3 if bar else 2
    for i in range(w):
        put(f, x + i, y, frame)
        put(f, x + i, y + h - 1, mix(frame, COOL, 0.16))
        for j in range(1, h - 1):
            put(f, x + i, y + j, mix(frame, COOL, 0.1) if bar and i == 1 else
                (GOLD if i == 0 else '#F4B050') if lit else GLASS_LT if i == 0 else GLASS)


def house(f, L, h, left):
    x0, w, ridge, eave, ramp, roof, kind, win, bar, wy, rows, dormers, stack = h
    x1, base = x0 + w - 1, L['base']
    if stack is not None:
        for y in range(ridge - 3, ridge + 2):
            for i in (0, 1):
                put(f, stack + i, y, shade('sp_stone', 8) if y == ridge - 3 else shade('sp_ch_brick', 6.6 - 2.6 * i))
    for y in range(ridge, eave):                            # the roof
        t = (y - ridge) / (eave - ridge)
        if kind == 'gable':
            half = 1 + (w / 2 - 1) * t
            a, b = round(x0 + w / 2 - half), round(x0 + w / 2 + half) - 1
        else:
            inset = 1 if t < 0.5 else 0
            a, b = x0 + inset, x1 - inset
        for x in range(a, b + 1):
            s = 6.6 - 0.9 * ((y - ridge) % 2) - 1.0 * (x - x0) / w + (1.6 if y == ridge else 0)
            if x == b:
                s -= 1.4
            c = shade(roof, s)
            if kind == 'gable' and a + 1 < x < b - 0:
                c = shade(ramp, 7.2)
            put(f, x, y, c)
    for y in range(eave, base):                             # the wall
        for x in range(x0, x1 + 1):
            s = 8.0 if x == x0 else 5.6 if x == x1 else 7.0
            put(f, x, y, shade(ramp, s))
    frame = '#FFF8E4' if ramp != 'sp_ch_white' else '#8CA0C4'
    if kind == 'gable':
        for (i, j) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            put(f, x0 + w // 2 - 1 + i, eave - 3 + j, GLASS_LT if i == 0 else GLASS)
    else:
        for x in range(x0, x1 + 1):                         # the eave: a pale cornice
            put(f, x, eave, shade('sp_ch_white', 7.6 if x < x1 else 5))
    for d in dormers:
        dy = eave - 4
        for i in range(4):
            if i in (1, 2) and dy > ridge:
                put(f, x0 + d + i, dy - 1, shade(roof, 8.6 - i))
            put(f, x0 + d + i, dy, '#FFF8E4')
            for j in (1, 2):
                put(f, x0 + d + i, dy + j, '#FFF8E4' if i in (0, 3) else GLASS_LT if i == 1 else GLASS)
    for r in range(rows):
        y = wy + (8 if kind == 'gable' else L['pitch']) * r
        for c in win:
            window(f, x0 + c, y, L['pitch'] - 2, bar, frame, noise(x0 + c, r, 23) > 0.76)
    # the street floor: dark shop fronts under a paler band of the wall's own colour, each with a door and a warm pane or two
    front, door = {'sp_ch_blue': ('#24488C', '#F0C050'), 'sp_ch_ochre': ('#B87830', '#2C6454'),
                   'sp_ch_coral': ('#34486C', None), 'sp_ch_white': ('#6C80A8', None),
                   'sp_ch_moss': ('#4C7440', '#1E4C58'), 'sp_ch_brick': ('#902838', '#F0C878')}[ramp]
    for y in range(base - 6, base):
        for x in range(x0, x1 + 1):
            c = shade(ramp, 9.2) if y == base - 6 else front
            i = x - x0
            if door and y > base - 5 and i in (2, 3):
                c = door
            elif door and base - 5 < y < base - 1 and 5 <= i < w - 1:
                c = '#F8C068' if i < 7 else '#D08850'
            put(f, x, y, c)
    # the light: gold above, cool shade on the street, and what a taller neighbour throws
    for y in range(ridge - 3, base):
        for x in range(x0, x1 + 1):
            if y >= eave and y >= L['shade'] + (x - 32) // 16:
                tint(f, x, y, COOL, 0.26)
    if left and left[2] < ridge:
        for y in range(ridge, min(base, eave + 4)):
            for x in range(x0, x0 + (3 if y < eave + 2 else 2)):
                if f[(x, y)] != L['air'][(x, y)]:
                    tint(f, x, y, COOL, 0.3)


def cloud(f, x0, x1, y):
    """A high thin cloud: two tapering streaks, gold underneath on the sun's side."""
    w = x1 - x0
    for (dy, a, b, c, s) in ((-1, 0.35, 0.7, '#FFFFFF', 0.45), (0, 0.1, 0.9, '#FFFDF4', 0.85), (1, 0.0, 0.55, '#FFE4C4', 0.7),
                             (1, 0.65, 1.0, '#FFF0E0', 0.4)):
        for x in range(x0 + round(a * w), x0 + round(b * w) + 1):
            tint(f, x, y + dy, c, s)


def quay(f, L):
    b, wl = L['base'], L['wl']
    for x in range(N):
        for y in range(b, wl):
            j = y - b
            if j < 3:
                c = shade('sp_stone', (8.0, 8.6, 9.2)[j] - 0.8 * ((x + 3 * j) % 8 == 0))
            else:
                c = mix(shade('sp_stone', 4.4 - 0.8 * ((x + 3 * (j % 2)) % 7 == 0) - 0.7 * (j - 3)), COOL, 0.15)
            f[(x, y)] = c


# ---- the quay's life

def cafe(f, L, k):
    """A parasol over a small table, two people sitting, and one standing who waves back."""
    x, g = L['cafe'], L['base'] + 1
    for y in range(g - 7, g + 1):
        put(f, x + 4, y, '#D8C8B0')
    for j, (a, b) in enumerate(((3, 5), (1, 7), (0, 8))):
        for i in range(a, b + 1):
            put(f, x + i, g - 10 + j, '#5CD0B4' if i < 3 + (j == 0) else '#2CA890' if i < 6 else '#1C7C78')
    for i in (3, 4, 5):                                     # a cloth to the ground: a bare top and the pole make a cross
        put(f, x + i, g - 3, '#FFFDF0')
        put(f, x + i, g - 2, '#E8D8C8')
        put(f, x + i, g - 1, '#D8C0B8')
    for (px, hair, top, leg, s) in ((x, '#8C4830', '#FFD050', '#5868A8', 1), (x + 8, '#F4C860', '#FF8C70', '#4C3050', -1)):
        put(f, px, g - 6, hair)
        put(f, px + s, g - 6, hair)
        put(f, px, g - 5, hair)
        put(f, px + s, g - 5, SKIN)
        for (i, j) in ((0, -4), (0, -3), (s, -4)):
            put(f, px + i, g + j, top)
        for (i, j) in ((0, -2), (s, -2), (s, -1)):
            put(f, px + i, g + j, leg)
        put(f, px, g - 1, '#7C5040')
        put(f, px, g, '#7C5040')
        put(f, px + s, g, '#3C2C40')
    px = x + 10                                             # the one who stands
    rows = ('HH', 'hs', 'cc', 'cc', 'cc', 'll', 'll', 'll')
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            put(f, px + i, g - 7 + j, {'H': '#4A2838', 'h': '#4A2838', 's': SKIN, 'c': '#FFF8E8', 'l': '#2A3468'}[ch])
    if 16 <= k < 32:
        up = ((k - 16) // 4) % 2 == 0
        for (i, j) in (((2, -5), (3, -6), (3, -7)) if up else ((2, -5), (3, -6), (4, -7))):
            put(f, px + i, g + j, SKIN)
    else:
        put(f, px + 2, g - 4, SKIN)


def bicycle(f, L):
    """Two rims with open middles, a frame, a saddle and a handlebar, leaning on a bollard."""
    x, g = L['bike'], L['base'] + 2
    for y in range(g - 4, g + 1):                           # the bollard
        for i in (0, 1):
            put(f, x + 9 + i, y, shade('sp_ch_navy', (7.4 if y == g - 4 else 4.4) - 1.8 * i))
    for wx in (x, x + 5):
        for (i, j) in ((1, 0), (2, 0), (0, 1), (0, 2), (3, 1), (3, 2), (1, 3), (2, 3)):
            put(f, wx + i, g - 3 + j, '#2A2848')
    for (i, j) in ((3, -5), (4, -5), (5, -5), (6, -5), (2, -4), (4, -4), (7, -4)):
        put(f, x + i, g + j, '#E04038')
    for (i, j) in ((1, -6), (2, -6), (3, -6), (6, -6), (7, -7), (6, -7)):
        put(f, x + i, g + j, '#4A2838')


# ---- the moored boats: {(x, y): (colour, alpha)} at rest

def moored(b):
    out, w, wl, bow = {}, b['w'], b['wl'], b['bow']

    def X(u):                                               # u runs from the stern (0) to the bow
        return b['x'] + u if bow > 0 else b['x'] + w - 1 - u

    def at(x, y, c, a=1.0):
        out[(x, y)] = (c, a)
    m, top = b['mast'], b['top']
    deck = wl - 7
    # the standing rigging, thin: the forestay from the mast to the bowsprit
    for x, y in pk.line(m, top + 1, X(w - 1) + bow, deck - 1):
        at(x, y, '#5C4C5C', 0.45 if y < 22 else 0.26)
    spars = [(m, top, b['boom'], 5)]
    if b['mizzen']:
        spars.append((b['mizzen'][0], b['mizzen'][1], 4, 3))
    for (mx, t, boom, rise) in spars:
        for y in range(t, deck + 2):
            at(mx, y, '#FFE08C' if y == t else '#D8904C' if y > t + 2 else SPAR)
            if y > t + 10 and boom > 6:
                at(mx + 1, y, '#94583C')
        # the furled sail: a cream roll on its boom, slanting up towards the stern, tied in bands
        for i in range(1, boom + 1):
            x = mx - bow * i + (bow < 0 and boom > 6)
            y = deck - 3 - i * rise // (boom + 2)
            for j in range(3 if 1 < i < boom - 2 else 2 if i < boom else 0):
                at(x, y - j, shade('sp_sand', (6.2 if j == 0 else 9.6 if j == 2 else 8.6) - (2.2 if i % 4 == 0 else 0)))
            at(x, y + 1, SPAR_DK)
    # the hull
    for u in range(w):
        q = u / (w - 1)
        sheer = 6 + 2.6 * q ** 3 + 1.2 * (1 - q) ** 4
        h = round(sheer)
        for r in range(-2, h):
            rr = max(0, r) / 8
            if u < 2.5 * (1 - rr) ** 1.5 or u > w - 1 - 5 * (1 - rr) ** 1.6:
                continue
            x = X(u)
            s = 3.0 + 0.6 * r - 1.3 * (x - b['x']) / w
            c = shade(b['ramp'], s)
            if r == h - 1:
                c = b['trim']
            elif r == h - 2:
                c = shade(b['ramp'], s + 2.2)
            elif r == h - 4:
                c = shade(b['ramp'], s - 1.2)               # a seam between the planks
            elif r <= 0:
                c = '#8C2C34' if bow < 0 else '#A83838'
            at(x, wl - 1 - r, c)
    for i in range(0, 2):                                   # the bowsprit
        at(X(w - 1) + bow * i, deck - 1 - i, SPAR)
    # a low deckhouse: a pale roof on varnished sides, with two small panes
    for u in range(8, 14):
        at(X(u), deck - 1, '#FFF0C8')
        at(X(u), deck, GOLD if u in (9, 12) else '#8C4C30')
    for u in (5, 12):                                       # fenders
        at(X(u), deck + 3, '#FF8C50')
        at(X(u), deck + 4, '#D05C38')
    return out


def lay_boat(f, b, parts, k):
    dip = int(any(p <= k < q for p, q in b['low']))
    for (x, y), (c, a) in parts.items():
        y += dip
        if y < b['wl'] and 0 <= x < N and y >= 0:
            f[(x, y)] = mix(f[(x, y)], c, a) if a < 1 else c


# ---- the water

def water(L, hues, k, n):
    """Deep green-blue, with each house's colour standing in it in broken bands that sway a
    pixel each way once a loop, and the hulls' dark shapes under them."""
    f = {}
    wl = L['wl']
    for y in range(wl, N):
        j = y - wl
        base = stops_colour(WATER, 100 * j / (N - wl))
        dx = 1.2 * math.sin(2 * math.pi * (k / n + j / 8.0))
        a = 0.76 - 0.042 * j
        for x in range(N):
            p = x + dx
            i = math.floor(p)
            t = round((p - i) * 8) / 8
            c = mix(hues[max(0, min(N - 1, i))], hues[max(0, min(N - 1, i + 1))], t)
            gap = noise((x + 3 * (y % 3)) // 6, y, 8)            # dark water between the strokes of colour
            c = mix(base, c, a * (0.35 if gap > 0.62 - 0.02 * j else 1.0 if j % 3 else 0.8))
            for b in L['boats']:
                d = y - b['wl']
                if 0 <= d < 4:
                    lo, hi = b['x'] + 2 + d + dx * 0.6, b['x'] + b['w'] - 3 - d + dx * 0.6
                    cover = max(0.0, min(1.0, x + 1 - lo)) * max(0.0, min(1.0, hi + 1 - x))
                    c = mix(c, shade(b['ramp'], 2.4), round(cover * 8) / 8 * (0.8, 0.62, 0.44, 0.26)[d])
            f[(x, y)] = c
    return f


# ---- the motor boat

START, FROM, STEP = 1, -21, 2


def crossing(f, L, k):
    x = FROM + STEP * (k - START)
    if k < START or x > N:
        return
    y = N - 4
    for (i, hat, hair, top) in ((2, True, '#4A2838', '#2C4C90'), (9, False, '#F4C460', '#F05848'), (16, False, '#6A3028', '#A4ECC4')):
        put(f, x + i, y - 4, '#FFF8E4' if hat else hair)
        put(f, x + i + 1, y - 4, '#FFF8E4' if hat else hair)
        put(f, x + i, y - 3, hair)
        put(f, x + i + 1, y - 3, SKIN)
        for j in (1, 2):
            put(f, x + i, y - j, top)
            put(f, x + i + 1, y - j, top)
    if 15 <= k < 31:                                        # the middle one waves
        up = ((k - 15) // 4) % 2 == 0
        for (i, j) in (((11, -3), (11, -4), (11, -5)) if up else ((11, -3), (12, -4), (12, -5))):
            put(f, x + i, y + j, SKIN)
    rows = ["..................rrr", "rrrrrrrrrrrrrrrrrrrr.", "hhhhhhhhhhhhhhhhhhH..", ".ddddddddddddddddd..."]
    pk.sprite(f, x, y - 1, rows, {'r': '#FFD890', 'h': '#B45C2C', 'H': '#D07C3C', 'd': '#6C3028'})


def wake(f, L, k):
    """Behind it, pale broken lines that fade, and a swell that spreads towards the quay."""
    for (y, lag, a0) in ((N - 1, 1, 0.5), (N - 3, 2, 0.4), (N - 5, 5, 0.26)):
        for x in range(N):
            if (x // 5 + y) % 4 == 0:
                continue
            age = (k - START - (x - FROM) / STEP - lag) % pk.FRAMES      # it fades on past the seam
            if 0 <= age < 11:
                a = a0 * min(1.0, (age + 1) / 3) * (1 - max(0, age - 3) / 8)
                tint(f, x, y, '#D4F0EC', round(a * 16) / 16)


def gull(f, cx, cy):
    cx, cy = round(cx), round(cy)
    for (dx, dy) in ((-3, -1), (-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1), (3, -1)):
        put(f, cx + dx, cy + dy, '#FFFFFF')


def paint(v):
    L, n = ART if v.art else FACE, v.n
    base = {(x, y): stops_colour(ART_SKY if v.art else SKY, y) for y in range(N) for x in range(N)}
    for c in L['clouds']:
        cloud(base, *c)
    L = dict(L, air=dict(base))
    left = None
    for h in L['houses']:
        house(base, L, h, left)
        left = h
    quay(base, L)
    bicycle(base, L)
    hues = []
    for h in L['houses']:
        hues += [HUES[h[4]]] * h[1]
    boats = [(b, moored(b)) for b in L['boats']]
    frames = []
    for k in range(n):
        f = dict(base)
        for (cx, cy, rx, ry, ph) in L['gulls']:
            a = 2 * math.pi * (k / n + ph)
            gull(f, cx + rx * math.sin(a), cy + ry * math.cos(a))
        cafe(f, L, k)
        f.update(water(L, hues, k, n))
        for b, parts in boats:
            lay_boat(f, b, parts, k)
        wake(f, L, k)
        crossing(f, L, k)
        frames.append(f)
    pk.press(v, frames, 'harbour')


if __name__ == '__main__':
    _, problems, code = pk.build(SLUG, paint, META, skies={'summer evening': SKY})
    pk.review(SLUG, keys=(0, 14, 25, 36))
    pk.finish(problems, code)
