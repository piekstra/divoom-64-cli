"""seder-table: the first evening of Passover, the table set and the door opened for Elijah.

A white cloth by candlelight, seen from a little above. The seder plate fills the middle: a
round plate of blue and white china with a gold rim, and in its little blue dishes the roasted
egg and the roasted shank bone at the top, grated horseradish and brown charoset at the right,
romaine leaves at the foot and parsley at the left. Round it stand two white
candles in silver candlesticks, a tall chased silver goblet filled for Elijah, small silver cups
of red wine at the places, and three matzot under an embroidered blue cover, one browned corner
showing. The art version has the room too: a bowl of salt water, a closed book, a chair with a
cushion to lean on, the window with the full moon risen over the rooftops, and the front door.
On the face the window's dusk fills the top of the panel behind the clock, the moon in its
corner, and the door is out of sight past the right edge.

The story, 44 frames at 200 ms (a loop of 8.8 s), told once: all is still; the door eases open
(frames 9-18) and a band of moonlit blue falls across the floor and the cloth; the two flames
lean away from the draught; one slow ring of light spreads over the wine in the tall goblet; the
door eases back (27-36) and all is still again. Otherwise the candles only breathe, once a loop.

No letters, emblems or people. The window has no glazing bars, the door's two panels lie one
above the other, and the candlesticks widen only in small knops, so that nothing makes a cross."""
import json
import math
import os
import pathlib
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import C, N, mix, smoothstep, put, sprite  # noqa: E402
from paint_kit import finish  # noqa: E402

SLUG = 'seder-table'
FRAMES = 44
SPEED = 200
META = {"title": "Seder Table", "category": "holiday",
        "description": "Passover by candlelight: the seder plate, covered matzah and wine, and the door eased open "
                       "for Elijah under a full moon. Chag sameach! #passover #pesach #pixelart"}

RAMPS = {
    # the white tablecloth: umber in shadow, cream by the candles
    'st_linen': ['#1C1826', '#2A2434', '#3B3343', '#4E4453', '#645863', '#7B6D74', '#928385', '#A89995',
                 '#BDAEA5', '#D0C2B5', '#E0D3C4', '#EDE2D2', '#F8F0E2', '#FFFAF0'],
    # white china, cool
    'st_china': ['#1A1C2C', '#282B3E', '#3A3E54', '#4F546C', '#676C84', '#81869C', '#9CA0B2', '#B6B9C6',
                 '#CED0D8', '#E2E3E6', '#F2F1EE', '#FFFDF6'],
    # cobalt glaze
    'st_cobalt': ['#070C26', '#0B1336', '#101C4A', '#16275F', '#1D3376', '#25418E', '#2F51A6', '#3D64BC',
                  '#5079CE', '#6A91DE', '#8AACEA'],
    # silver: violet shadow .. warm white
    'st_silver': ['#12121E', '#1E1F2E', '#2D2F41', '#404356', '#565A6E', '#707487', '#8C90A0', '#AAADB8',
                  '#C8C9CF', '#E2E1E0', '#F6F2EA', '#FFFFF8'],
    # red wine
    'st_wine': ['#16030A', '#240610', '#360A18', '#4A0E20', '#601228', '#781830', '#921F38', '#AE2A42',
                '#C83C50', '#E05A66', '#F28A8C'],
    # matzah: pale baked flour and water, browned at the blisters
    'st_matzah': ['#20140C', '#342012', '#4C301A', '#684424', '#865C32', '#A47642', '#BE9156', '#D4AC70',
                  '#E6C68C', '#F4DEAC', '#FFF0CC'],
    # the matzah cover: blue velvet, a greyer blue than the plate's glaze
    'st_velvet': ['#0A0A20', '#10112E', '#17193E', '#1F2350', '#282F64', '#333D78', '#404C8C', '#505EA0',
                  '#6472B2', '#7C8AC4'],
    # the room's plaster, dusky rose-umber
    'st_wall': ['#100B16', '#17101C', '#1F1522', '#281B28', '#33222E', '#402B34', '#4F363A', '#604341',
                '#735248', '#886350', '#9E775C'],
    # the front door: old green paint
    'st_door': ['#06100F', '#0A1918', '#0F2422', '#15302D', '#1C3D38', '#254B44', '#305A50', '#3E6B5D',
                '#4F7D6B', '#64907B'],
    # the cushion, garnet velvet
    'st_garnet': ['#16050C', '#240912', '#360E1A', '#4A1422', '#601C2A', '#782632', '#92323A', '#AC4244',
                  '#C45850', '#DA7464'],
    # shell of a roasted egg, and shank
    'st_egg': ['#24160E', '#3C2616', '#583A20', '#78522E', '#986E42', '#B68A58', '#CEA672', '#E2C090',
               '#F0D8B0', '#FBEBCF', '#FFF8E8'],
    'st_meat': ['#160806', '#28100A', '#3E1A0E', '#562614', '#70341A', '#8A4522', '#A4592E', '#BC703E',
                '#D28A54'],
    # parsley, and the paler romaine
    'st_herb': ['#04120A', '#082010', '#0D3018', '#134220', '#1B5628', '#266C30', '#358439', '#4A9C44',
                '#66B452', '#8ACA68'],
    'st_leaf': ['#12200A', '#20340F', '#304A16', '#44621E', '#5A7C2A', '#739638', '#8EAE4C', '#AAC568',
                '#C6D98A', '#E0EAB2', '#F4F6D8'],
}
for kit_ramp in ('teak', 'gilt', 'brass'):
    RAMPS['st_' + kit_ramp] = lk.paint_kit.RAMPS[kit_ramp]
FINE = 3                           # shades to each ramp step, so light falls off without bands
lk.register_ramps({name + '_fine': [mix(c[i // FINE], c[min(len(c) - 1, i // FINE + 1)], i % FINE / FINE)
                                    for i in range((len(c) - 1) * FINE + 1)] for name, c in RAMPS.items()})


def M(ramp, base, recv=1.0):
    """A material pixel, as the kit's M, on this design's finer ramps."""
    name = ramp if ramp.startswith('st_') else 'st_' + ramp
    return lk.M(name + '_fine', base * FINE, recv)

FLAME_HALO = '#C87838'
MOONLIGHT = '#1C4A9E'

# ---- where things are
EDGE = 33                          # the table's far edge
PLATE = (25.5, 49.5, 20.8, 12.8)   # the seder plate: middle, half width, half height
CANDLES = {False: ((5, 41), (58, 42)), True: ((4, 38), (14, 38))}   # column, row of the foot
GOBLET = {False: (45, 27), True: (33, 19)}     # middle column, top row of the rim
CUPS = ((4, 56), (45, 56))
MATZAH = (47, 43)
MOON = {False: (58.0, 8.0, 4.3), True: (21.0, 10.0, 4.8)}
WINDOW = (2, 2, 27, 26)            # the art version's window, its frame included
DOOR = (51, 5, 61, 31)             # the art version's door leaf, shut

# ---- the story: how far the door stands open, 0..1, per frame
OPEN, SHUT = (9, 18), (27, 36)


def swing(k):
    return max(0.0, min(1.0, (k - OPEN[0]) / (OPEN[1] - OPEN[0]), (SHUT[1] - k) / (SHUT[1] - SHUT[0])))


def ajar(k):
    return smoothstep(swing(k))


def lean(k):
    """How many pixels the tips of the flames lean: 0, 1, 2 and back, a little behind the door."""
    if 13 <= k < 17 or 30 <= k < 34:
        return 1
    return 2 if 17 <= k < 30 else 0


RING = (19, 29)                    # the ring of light on the goblet's wine


def breathe(k):
    """The candles' one slow breath a loop."""
    return 1.0 + 0.045 * math.sin(2 * math.pi * k / FRAMES)


def ellipse(x, y, cx, cy, rx, ry):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2


# ---- outside: the dusk, the moon, the rooftops

SKY = lk.SKY_TOP + [(33, '#2B3A7C')]
SKY_WINDOW = [(2, '#141A4C'), (14, '#22306E'), (26, '#4A5CA0')]


def dusk(v, x, y):
    if not v.art:
        return lk.paint_kit.stops_colour(SKY, y)
    return lk.paint_kit.stops_colour(SKY_WINDOW, y)


def moon(v, box):
    """A full moon with a soft halo and two or three grey seas."""
    mx, my, r = MOON[v.art]
    for y in range(box[1], box[3] + 1):
        for x in range(box[0], box[2] + 1):
            d = math.hypot(x + 0.5 - mx, y + 0.5 - my)
            base = dusk(v, x, y)
            if d <= r:
                sea = any(math.hypot(x + 0.5 - mx - a, y + 0.5 - my - b) < s
                          for a, b, s in ((-1.4, -1.0, 1.1), (1.3, 0.9, 1.2), (-0.6, 2.2, 0.8)))
                c = '#DCD2BC' if sea else '#FFF6DC'
                if d > r - 0.7:
                    c = mix(c, '#B8B4C4', 0.35)
            elif d < r + 5:
                c = mix(base, '#8C96CC', 0.42 * (1 - (d - r) / 5) ** 1.5)
            else:
                continue
            v.back.put(x, y, C(c))


def rooftops(v, x0, x1, low, seed, line):
    """Gabled roofs against the dusk down to row `low`: two tones, a moonlit edge, warm windows.
    line: (left, right, ridge row, 'g' gable or 'f' flat) for each house."""
    rnd = random.Random(seed)
    for i, (a, b, ridge, kind) in enumerate(line):
        body = '#151A40' if i % 2 else '#1B214C'
        mid = (a + b) / 2
        for x in range(max(a, x0), min(b, x1) + 1):
            top = ridge + (int(abs(x - mid) * 0.7) if kind == 'g' else 0)
            for y in range(top, low + 1):
                put(v, x, y, C('#5C6CAC' if y == top and x >= mid - 0.5 else '#39467E' if y == top else body))
        wy = ridge + (4 if kind == 'g' else 3)
        for wx in (int(mid) - 1, int(mid) + 2):
            if x0 < wx < x1 and wy <= low and rnd.random() < 0.8:
                put(v, wx, wy, C('#F2B45A'))


# ---- the room

def window(v):
    x0, y0, x1, y1 = WINDOW
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v.back.put(x, y, C(dusk(v, x, y)))
    for (x, y) in ((8, 6), (12, 12), (13, 5)):
        v.back.put(x, y, C('#8C98D0'))
    moon(v, (x0, y0, x1, y1))
    rooftops(v, x0, x1, y1, 5, [(1, 9, 19, 'g'), (10, 16, 22, 'f'), (17, 23, 20, 'g'), (24, 29, 22, 'f')])
    for y in range(y0 - 1, y1 + 1):                          # the frame
        for x in range(x0 - 1, x1 + 2):
            if x in (x0 - 1, x1 + 1) or y == y0 - 1:
                v.base.put(x, y, M('teak', 4.2, 0.7))
            elif x in (x0, x1) or y == y0:
                v.base.put(x, y, M('teak', 2.2, 0.4))
    for x in range(x0 - 2, x1 + 3):                          # the sill
        v.base.put(x, y1 + 1, M('teak', 5.4, 0.9))
        v.base.put(x, y1 + 2, M('teak', 2.4, 0.6))


def room(v):
    for y in range(0, EDGE):
        for x in range(N):
            p = M('st_wall', 2.6 - 0.02 * y, 0.8)
            if y >= 29:
                p = M('teak', 4.6 if y == 29 else 3.2 if y < 31 else 1.2, 0.6)       # the skirting board
            if not (WINDOW[0] <= x <= WINDOW[2] and WINDOW[1] <= y <= WINDOW[3]):
                v.base.put(x, y, p)
    window(v)
    for y in range(31, 50):                                  # the floorboards, by the door
        for x in range(48, N):
            v.base.put(x, y, M('teak', 2.6 if (y - 31) % 4 else 1.6, 0.8))
    chair(v)
    x0, y0, x1, y1 = DOOR                                    # the door's frame
    for y in range(y0 - 2, y1 + 1):
        for x in (x0 - 2, x0 - 1, x1 + 1, x1 + 2):
            v.base.put(x, y, M('teak', 5.2 if x in (x0 - 2, x1 + 1) else 3.6, 0.8))
    for x in range(x0 - 2, x1 + 3):
        v.base.put(x, y0 - 2, M('teak', 5.6, 0.8))
        v.base.put(x, y0 - 1, M('teak', 3.6, 0.8))


CUSHION = ['gg.......gg',
           'gRRrrrrrrRg',
           '.RRRRrrrrr.',
           '.RRRRRrrrs.',
           '.RRRRRrrrs.',
           '.RRRRrrrss.',
           '.RRRrrrrss.',
           '.rrrrrrsss.',
           'grrrrsssssg',
           'gg.......gg']


def chair(v):
    """A wooden chair drawn up to the far side, a garnet cushion leaning on its back."""
    for y in range(13, EDGE):
        for x in (39, 47):
            v.base.put(x, y, M('teak', 6.4 if x == 39 else 5.0, 0.9))
    for x in range(39, 48):
        v.base.put(x, 14, M('teak', 7.2, 0.9))
        v.base.put(x, 15, M('teak', 6.0, 0.9))
        v.base.put(x, 16, M('teak', 4.4, 0.8))
        v.base.put(x, 19, M('teak', 6.2, 0.9))
        v.base.put(x, 20, M('teak', 4.4, 0.8))
    sprite(v, 38, 23, CUSHION, {'g': M('gilt', 4.8, 0.7), 'R': M('st_garnet', 4.8, 0.7),
                                'r': M('st_garnet', 3.8, 0.7), 's': M('st_garnet', 2.6, 0.7)})


def door_px(v, k):
    """The door leaf and the night showing past it, at frame k: it hangs on its right side and
    opens into the room, so its free edge draws back to the right and comes a little nearer."""
    x0, y0, x1, y1 = DOOR
    o = swing(k)
    gap = int(round(5 * o))
    out = {}
    for y in range(y0, y1 + 1):                              # the night outside, the moonlit step
        for x in range(x0, x0 + gap):
            c = mix('#1A2560', '#5872B8', (y - y0) / (y1 - y0))
            if y >= y1 - 3:
                c = '#A8BCE4' if y >= y1 - 1 else '#7E96CC'
            out[(x, y)] = c
    w = x1 - x0 - gap
    for x in range(x0 + gap, x1 + 1):
        u = (x - x0 - gap) / max(1, w)                       # 0 at the free edge, 1 at the hinges
        drop = int(round(1.6 * o * (1 - u)))
        for y in range(y0, y1 + 1 + drop):
            t = (y - y0) / (y1 - y0 + drop)
            s = 4.2
            if 0.12 < u < 0.9:                               # two panels, one above the other
                for a, b in ((0.08, 0.47), (0.57, 0.92)):
                    if a < t < b:
                        s = 3.0
                    if a < t < a + 0.05:
                        s = 2.0
            if gap and x == x0 + gap:
                c = mix(v.colour(M('st_door', 5.4, 0.8), x, y, 0), '#A8BCE4', 0.45)   # its edge, moonlit
            else:
                c = v.colour(M('st_door', s, 0.8), x, y, 0)
            out[(x, y)] = c
    kx = x0 + gap + (2 if gap < 4 else 1)
    out[(kx, 19)] = lk.ramp_colour('brass', 7)
    out[(kx, 20)] = lk.ramp_colour('brass', 4)
    return out


# ---- the table

def cloth_edge(y):
    """The last column of the cloth at row y: the table's right end shows in the art version."""
    return 50 + int((y - EDGE) * 1.15)


def table(v):
    for y in range(EDGE, N):
        for x in range(N):
            if v.art and x > cloth_edge(y):
                if x <= cloth_edge(y) + 2:
                    put(v, x, y, M('st_linen', 1.2, 0.3))    # the cloth hanging over the end
                continue
            s = 5.8 + 0.02 * (y - EDGE)
            if y == EDGE:
                s = 8.0
            put(v, x, y, M('st_linen', s, 0.9))
    for x in range(N):                                       # a pressed fold, and the woven hem
        y = EDGE + 2
        if not v.art or x <= cloth_edge(y) - 1:
            if x % 3 != 2:
                put(v, x, y, M('st_cobalt', 5.0, 0.6))


def shade(v, x, y, d):
    p = v.base.get(x, y)
    if p and p[0] == 'm' and v.free(x, y):
        v.base.put(x, y, lk.M(p[1], p[2] - d * FINE, p[3]))


def shadow(v, cx, cy, rx, ry, d=1.6):
    """A soft shadow on the cloth: full in the middle of the ellipse, half at its edge."""
    for y in range(N):
        for x in range(N):
            e = ellipse(x, y, cx, cy, rx, ry)
            if e <= 1:
                shade(v, x, y, d if e < 0.75 else d * 0.5)


# the plate's dishes: (dx, dy) from its middle, and what lies in each
EGG = ['..ee..',
       '.eWEe.',
       '.WWEe.',
       'eWEEEb',
       'eEEbEb',
       '.eEbb.']
BONE = ['..........KK',
        '.mm......KWK',
        'mMMmm...WWk.',
        'MNNMMmWWWWkK',
        'MNMMMmkkkkKK',
        'mMMmd.....k.',
        '.dd.........']
PARSLEY = ['..L.gL..',
           '.LGLGgL.',
           'LGgGLGgg',
           'gLGdGdGg',
           '.gGdgGd.',
           '...ss...']
ROMAINE = ['.gL..LL..Lg.',
           'gLlLgLLgLlLg',
           'LLwLLwlLLwLL',
           'glLwLwwLwLlg',
           '.gLlwwwwlLg.',
           '..gLWWWWLg..',
           '....WWWW....']
HORSERADISH = ['..WHh..',
               '.hHWWHh',
               'WWHhHWW',
               'hHWWWHh',
               '.WHhWW.']
CHAROSET = ['..cCc..',
            '.CnCcC.',
            'cCCcnCc',
            'CnccCcr',
            '.crccr.']
FOOD = {
    'E': ('st_egg', 5.2), 'W': ('st_egg', 7.6), 'e': ('st_egg', 3.8), 'b': ('st_egg', 2.4),
    'K': ('st_egg', 6.8), 'k': ('st_egg', 3.2), 'M': ('st_meat', 3.4), 'N': ('st_meat', 5.4), 'm': ('st_meat', 2.4),
    'd': ('st_meat', 1.4)}
GREENS = {'L': ('st_herb', 7.4), 'G': ('st_herb', 5.2), 'g': ('st_herb', 3.8), 'd': ('st_herb', 2.0),
          's': ('st_leaf', 6.0)}
LEAVES = {'L': ('st_leaf', 4.8), 'l': ('st_leaf', 3.6), 'g': ('st_leaf', 2.2), 'w': ('st_leaf', 8.0),
          'W': ('st_leaf', 9.4)}
ROOT = {'W': ('st_egg', 8.0), 'H': ('st_egg', 6.8), 'h': ('st_egg', 4.8)}
PASTE = {'C': ('st_meat', 4.4), 'c': ('st_meat', 3.0), 'n': ('st_egg', 6.0), 'r': ('st_meat', 2.0)}
# the ring is turned a little, so that no two dishes pair up like eyes
DISHES = [(-9, -5, EGG, FOOD), (3.5, -6.5, BONE, FOOD), (12, -1.5, HORSERADISH, ROOT), (-12.5, 2, PARSLEY, GREENS),
          (8.5, 5, CHAROSET, PASTE), (-3, 6, ROMAINE, LEAVES)]


def plate(v):
    """Blue and white china with a gold rim, its six little blue dishes."""
    cx, cy, rx, ry = PLATE
    shadow(v, cx + 1.0, cy + 1.6, rx + 1.2, ry + 0.8, 2.4)
    for y in range(N):
        for x in range(N):
            e = math.sqrt(ellipse(x, y, cx, cy, rx, ry))
            if e > 1:
                continue
            a = math.atan2((y + 0.5 - cy) / ry, (x + 0.5 - cx) / rx)
            if any(ellipse(x + i, y + j, cx, cy, rx, ry) > 1 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                p = M('gilt', 6.4 - 1.0 * math.sin(a), 0.9)
            elif e > 0.83:
                p = M('st_cobalt', 4.2 - 0.5 * math.sin(a), 0.8)
            else:
                p = M('st_china', 7.0 + (0.8 * math.sin(a) if e > 0.72 else 0), 0.8)
            put(v, x, y, p)
    for i in range(24):                                      # a ring of white dots in the blue
        a = 2 * math.pi * (i + 0.5) / 24
        put(v, int(cx + 0.885 * rx * math.cos(a)), int(cy + 0.885 * ry * math.sin(a)), M('st_china', 7.2, 0.8))
    for (dx, dy, food, legend) in DISHES:
        mx, my = cx + dx, cy + dy
        for y in range(int(my) - 5, int(my) + 6):
            for x in range(int(mx) - 7, int(mx) + 8):
                e = ellipse(x, y, mx, my + 0.5, 6.8 if food is BONE else 5.0, 3.4)
                if e <= 1:
                    put(v, x, y, M('st_cobalt', 5.6 if e > 0.62 and y > my else 3.0, 0.7))
        w, h = len(food[0]), len(food)
        sprite(v, int(round(mx - w / 2)), int(round(my - h / 2)), food,
               {ch: M(r, s, 0.8) for ch, (r, s) in legend.items()})


def silver(u, lift=0.0):
    """Polished silver round a turned shape: u is -1 at its left side, 1 at its right."""
    stops = [(-1.0, 4.4), (-0.6, 7.4), (-0.35, 9.4), (0.0, 5.6), (0.4, 3.6), (0.75, 5.2), (1.0, 6.4)]
    for (a, sa), (b, sb) in zip(stops, stops[1:]):
        if u <= b:
            return M('st_silver', sa + (sb - sa) * (u - a) / (b - a) + lift, 0.45)
    return M('st_silver', 6.0 + lift, 0.45)


def candlestick(v, cx, foot):
    """A silver candlestick, turned in small knops, and its white candle: three px wide, the
    flame standing on the wick six rows up."""
    widths = [1, 1, 0, 1, 0, 1, 2, 3]                        # from the socket down
    shadow(v, cx + 1.5, foot + 0.5, 4.6, 1.8, 1.6)
    for j, w in enumerate(widths):
        y = foot - len(widths) + 1 + j
        for x in range(cx - w, cx + w + 1):
            put(v, x, y, silver((x - cx) / max(1, w) if w else -0.35, -0.8 if j in (1, 5) else -1.8))
    top = foot - len(widths)
    for y in range(top - 6, top + 1):
        for i, s in ((-1, 7.0), (0, 8.2), (1, 5.4)):
            put(v, cx + i, y, M('st_linen', s + (1.2 if y < top - 3 else 0), 0.6))
    put(v, cx, top - 7, C('#3A2018'))
    return top - 8                                            # the flame's foot, over the wick


GOBLET_W = [4, 4, 4, 4, 4, 3, 2, 0, 1, 0, 1, 3, 4]           # half widths below the rim


def goblet(v, cx, top):
    """The tall goblet: its rim and the wine seen from above, a chased band of gold, a knop in
    the stem, a domed foot."""
    shadow(v, cx + 2.0, top + 4 + len(GOBLET_W), 6.0, 2.0, 1.8)
    for j, w in enumerate(GOBLET_W):
        y = top + 3 + j
        for x in range(cx - w, cx + w + 1):
            u = (x - cx) / max(1, w) if w else -0.35
            p = silver(u, 0.8 if j in (8, 11) else 0)
            if j == 2:
                p = M('gilt', 6.8 - 2.0 * max(0, u) if (x - cx) % 2 else 4.4, 0.6)
            elif j in (3, 4) and (x + j) % 2:
                p = M('st_silver', 3.4, 0.4)
            put(v, x, y, p)
    for y in range(top, top + 5):
        for x in range(cx - 4, cx + 5):
            if ellipse(x, y, cx + 0.5, top + 2.5, 4.7, 2.6) <= 1:
                put(v, x, y, M('st_silver', 8.2 - 0.25 * (x - cx) - (1.4 if y == top + 4 else 0), 0.4))
    for (x, y) in wine_surface(cx, top):
        put(v, x, y, M('st_wine', 3.4 if y == top + 1 else 4.6, 0.4))


def wine_surface(cx, top):
    return [(x, y) for y in range(top + 1, top + 4) for x in range(cx - 3, cx + 4)
            if abs(x - cx) <= (3 if y == top + 2 else 2)]


def cup(v, cx, top):
    """A small silver cup of wine at a place."""
    shadow(v, cx + 1.5, top + 7.5, 5.0, 1.6, 1.8)
    for j, w in enumerate((3, 3, 3, 2, 2)):
        for x in range(cx - w, cx + w + 1):
            put(v, x, top + 2 + j, silver((x - cx) / w, 0.6 if j == 4 else -0.6))
    for x in range(cx - 2, cx + 3):
        put(v, x, top, M('st_silver', 8.0, 0.4))
        put(v, x, top + 1, M('st_wine', 3.6, 0.4))
        put(v, x, top + 2, M('st_wine', 5.0, 0.4))
        put(v, x, top + 3, M('st_silver', 8.6, 0.4))
    for x in (cx - 3, cx + 3):
        for y in (top + 1, top + 2):
            put(v, x, y, M('st_silver', 8.0, 0.4))


# three matzot under their cover. Letters: m matzah lit, n its middle tone, b a browned blister,
# x the dark between two sheets; V velvet lit, v velvet, u in shadow, g gold trim, G bright gold,
# f the embroidered sprigs
MATZAH_ROWS = [
    '....ggggggggggg.',
    '...ngVVVfVVVfVg.',
    '..mmmgVVVVVVVVVg',
    '..mbmmgVVfVVVfVg',
    '.mmnmmmgVVVVVVVg',
    'mmnmmbmmgVVfVVvg',
    'mbmmnmmnmgVVVVvg',
    'mmnmmmbmmmgGVGVg',
    'nmmbmmnmmbguuuug',
    'xxxxxxxxxxgvvuvg',
    'nmnnbnmnnngvuvug',
    'xxxxxxxxxxgGgGgG',
    '.nnbnmnnbnnxg.g.']
MATZAH_LEGEND = {'m': ('st_matzah', 7.6), 'n': ('st_matzah', 6.0), 'b': ('st_matzah', 3.4), 'x': ('st_matzah', 1.6),
                 'V': ('st_velvet', 4.8), 'v': ('st_velvet', 3.6), 'u': ('st_velvet', 2.6), 'g': ('gilt', 5.2),
                 'G': ('gilt', 7.4), 'f': ('st_china', 8.0)}


def matzah(v):
    x0, y0 = MATZAH
    for y in range(y0 + 8, y0 + 16):
        for x in range(x0, N):
            shade(v, x, y, 1.8)
    sprite(v, x0, y0, MATZAH_ROWS, {c: M(r, s, 0.8) for c, (r, s) in MATZAH_LEGEND.items()})


def salt_water(v, x0=0, y0=41):
    """A small glass bowl of salt water."""
    rows = ['.wWWWw.', 'WaaaaAW', 'WaAaaaW', 'cWWWWWc', '.caaac.', '..ccc..']
    shadow(v, x0 + 4.5, y0 + 5, 4.6, 1.6, 1.4)
    legend = {'W': M('st_china', 8.4, 0.6), 'w': M('st_china', 6.4, 0.6), 'a': M('st_cobalt', 6.6, 0.5),
              'A': M('st_china', 8.6, 0.6), 'c': M('st_china', 4.2, 0.6)}
    sprite(v, x0, y0, rows, legend)


def book(v, x0=51, y0=58):
    """A closed book lying on the cloth, its cover plain leather, the pages' edge toward us."""
    for x in range(x0 - 1, N):
        for y in range(y0 + 1, N):
            shade(v, x, y, 1.2)
    for x in range(x0, x0 + 12):
        for j, p in enumerate((M('st_garnet', 5.6, 0.8), M('st_garnet', 5.0, 0.8), M('st_garnet', 4.6, 0.8),
                               M('st_garnet', 2.6, 0.7), M('st_linen', 8.4, 0.8), M('st_garnet', 2.2, 0.7))):
            if j == 0 and x == x0 + 11:
                continue
            put(v, x, y0 + j, M('st_garnet', 3.2, 0.8) if x == x0 else p)


# ---- light

FLAMES = [  # upright, leaning a little, leaning: o outer, y yellow, w white; column 2 is the wick's
    ['..o..', '..y..', '.oyo.', '.ywy.', '.ywy.', '..y..'],
    ['.o...', '.yo..', '.yyo.', '.ywy.', '.ywy.', '..y..'],
    ['o....', 'yo...', '.yyo.', '.ywy.', '.ywy.', '..y..'],
]


def flame_px(cx, wick, k):
    out = {}
    u = 0.5 + 0.5 * math.sin(2 * math.pi * k / FRAMES)
    u = round(u * 4) / 4                                     # the breath, in steps too small to see alone
    for j, row in enumerate(FLAMES[lean(k)]):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            c = {'o': mix('#E88A34', '#F29A40', u), 'y': mix('#FFC858', '#FFD46C', u), 'w': '#FFF6D0'}[ch]
            out[(cx - 2 + i, wick - 5 + j)] = c
    return out


def halo(v, cx, cy, r=8.0):
    """The flame's still glow on the air: the dusk behind it warmed a little."""
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            p = v.back.get(x, y)
            d = math.hypot(x - cx, y - cy)
            if p and p[0] == 'c' and d < r and (v.art or not lk.near_calm(x, y)):
                v.back.put(x, y, C(mix(p[1], FLAME_HALO, 0.4 * (1 - d / r) ** 1.5)))


def band(v):
    """The moonlight from the open door: a band fanning over the floor and the cloth. Returns
    fn(x, y, k) -> 0..1."""
    x0, y0, sl, sr = (51.0, 31.0, 1.45, 0.75) if v.art else (70.0, 31.0, 1.75, 0.95)

    def f(x, y, k):
        o = round(ajar(k) * 6) / 6
        t = y - y0
        if o <= 0 or t < 0:
            return 0.0
        left, right = x0 - sl * t, x0 + 5 * (o if v.art else 1) - sr * t
        d = min(x + 0.5 - left, right - x - 0.5) / 1.6 + 0.5
        if d <= 0:
            return 0.0
        # china and flour are pale already: less light there keeps their colours
        pale = ellipse(x, y, *PLATE) <= 1 or (x >= MATZAH[0] and MATZAH[1] <= y < MATZAH[1] + 14)
        return o * min(1.0, d) * (1.0 - 0.5 * t / 32.0) * (0.5 if pale else 0.85)
    return f


def ring_frames(v, cx, top):
    """One ring of light spreading over the goblet's wine, from its middle to the rim."""
    out = [dict() for _ in range(FRAMES)]
    a, b = RING
    for k in range(a, b):
        r = (k - a + 0.5) / (b - a) * 4.6
        fade = min(1.0, (k - a + 1) / 2.0, (b - k) / 3.0)
        for (x, y) in wine_surface(cx, top):
            d = math.hypot(x - cx, (y - top - 2) * 2.0)
            s = max(0.0, 1 - abs(d - r) / 1.5) * fade
            if s > 0.12:
                p = v.base.get(x, y)
                out[k][(x, y)] = mix(v.colour(p, x, y, 0), '#FFD0B8', round(s * 5) / 5 * 0.8)
    return out


def paint(v):
    n = v.n
    if v.art:
        room(v)
    else:
        for y in range(N):
            for x in range(N):
                v.back.put(x, y, C(dusk(v, x, y)))
        for (x, y) in ((3, 4), (8, 10), (2, 14), (61, 19)):
            v.back.put(x, y, C('#8C98D0'))
        moon(v, (0, 0, N - 1, 24))
        rooftops(v, 0, N - 1, 31, 3, [(-4, 9, 25, 'g'), (10, 17, 28, 'f'), (18, 28, 26, 'g'), (29, 38, 28, 'f'),
                                      (39, 50, 27, 'g'), (51, 56, 26, 'f'), (57, 67, 24, 'g')])
        for x in range(N):                                   # the window's sill
            put(v, x, 31, M('teak', 4.6, 0.8))
            put(v, x, 32, M('teak', 2.0, 0.5))
    table(v)
    gx, gy = GOBLET[v.art]
    if v.art:
        salt_water(v)
    wicks = []
    for (cx, foot) in CANDLES[v.art]:
        wicks.append((cx, candlestick(v, cx, foot)))
    goblet(v, gx, gy)
    plate(v)
    matzah(v)
    for c in CUPS:
        cup(v, *c)
    if v.art:
        book(v)

    for (cx, wick) in wicks:
        halo(v, cx, wick - 2)
        lk.Light(cx, wick - 1, 58, (1.7 if v.art else 1.9) * FINE, breathe, tint=0.36, colour=lk.CANDLE_TINT,
                 squash=0.85).apply(v)
    moonlight = band(v)
    v.tints.append((moonlight, MOONLIGHT))

    if v.art:
        v.anim('door', [door_px(v, k) for k in range(n)], lit=False)
    v.anim('wine', ring_frames(v, gx, gy), lit=False)
    flames = [dict() for _ in range(n)]
    for (cx, wick) in wicks:
        for k in range(n):
            flames[k].update(flame_px(cx, wick, k))
    v.anim('flames', flames, role='light', lit=False)


def sheets(moments=(0, 13, 20, 24)):
    """The views to review by: 8x zooms of the key moments, the picture at 1x and 2x, and a sheet
    of every frame, for the face and the art version."""
    import numpy as np
    from PIL import Image
    from lib import render_frames
    out = os.path.join(lk.DESIGNS, SLUG)
    for tag, rel in (('face', 'scene.json'), ('art', 'art/scene.json')):
        fr = [Image.fromarray(np.asarray(f).astype('uint8'))
              for f in render_frames(json.loads(pathlib.Path(out, rel).read_text()))]
        keys = Image.new('RGB', (520 * 2 - 8, 520 * 2 - 8), (40, 40, 40))
        for i, k in enumerate(moments):
            keys.paste(fr[k].resize((512, 512), Image.NEAREST), (i % 2 * 520, i // 2 * 520))
        keys.save(os.path.join(out, f'keys-{tag}.png'))
        every = Image.new('RGB', (11 * 132, -(-len(fr) // 11) * 132), (40, 40, 40))
        for k, f in enumerate(fr):
            every.paste(f.resize((128, 128), Image.NEAREST), (k % 11 * 132, k // 11 * 132))
        every.save(os.path.join(out, f'every-{tag}.png'))
        small = Image.new('RGB', (64 + 16 + 128, 128), (40, 40, 40))
        small.paste(fr[20], (0, 0))
        small.paste(fr[20].resize((128, 128), Image.NEAREST), (80, 0))
        small.save(os.path.join(out, f'small-{tag}.png'))


if __name__ == '__main__':
    _, problems, code = lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sheets()
    finish(problems, code)
