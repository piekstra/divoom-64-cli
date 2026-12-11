"""tokyo-side-street: Tokyo Side Street, the first picture of Cities after Dark.

A narrow side street in Tokyo at night, seen from across it. Two small two-storey
houses face us over the wet asphalt: on the left a dark timber house with a tiled roof,
a lit paper window upstairs and, under its little pent roof, a doorway lit warm behind
an indigo noren with a red paper lantern swaying beside it; on the right a plaster
house with a tin roof and a lit window, and against its wall a pair of vending
machines, no brand and no words, rows of coloured cans behind bright glass and a lit
panel, their light humming slowly. Between the houses a lane runs back to a lit door,
red and white lanterns along its eaves, potted plants at its walls, wires slung across
it. A concrete utility pole stands at the right with its transformer, its wires and a
street lamp on an arm. A white paper lantern hangs from our side's eave in the top
left, glowing softly on the sky. A potted plant stands by the machines. The wet street
holds every light as a broken streak.

On our side, on a stone step in the bottom left, a calico cat sits: the one living
thing, and the loop's small story. Its tail curls and uncurls, it lifts a paw and
washes it, its ear turns toward the hum of the machines, and it blinks slowly.

The face keeps the sky plain behind the clock; the art version carries the wires
across the sky past a crescent moon, over the blocks of the city beyond the roofs.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise  # noqa: E402

SLUG = 'tokyo-side-street'
FRAMES = 20
SPEED = 200
META = {"title": "Tokyo Side Street", "category": "nature",
        "description": "A calico cat washes its paw on a step in a lantern-lit Tokyo side street at night, "
                       "across from a noren doorway and two humming vending machines. #tokyo #nightcity #pixelart"}

# The design's own materials: the cat's fur and the noren's indigo cloth.
ck.register_ramps({
    'fur':    ck.make_ramp(['#1A1820', '#4A4448', '#A8988A', '#E8DCCB', '#FFF8EC']),
    'ginger': ck.make_ramp(['#170B07', '#3C1D10', '#9A4E22', '#D8813C', '#F6B26C']),
    'indigo': ck.make_ramp(['#05060E', '#0E1430', '#22346E', '#3E58A0', '#7A92CC']),
    'pot':    ck.make_ramp(['#0E0706', '#2A1610', '#6E3E28', '#A8643E', '#D08A5A']),
})

# ---- the layout, in panel pixels

ROOF = 26            # the far roofs' top row
EAVE = 29            # their fascia
HISASHI = 38         # the left house's pent roof over its ground floor, 38..40
GROUND = 41          # the ground floors' top row
BASE = 53            # the far side's kerb: the street is below it
LEFT = (0, 24)       # the timber house
LANE = (25, 38)      # the lane between the houses
RIGHT = (39, 63)     # the plaster house
DOOR = (13, 21)      # the noren doorway's opening
VEND = [(41, 47), (48, 54)]    # the two vending machines, each 7 wide
STEP = (0, 15, 58)   # our side's stone step: x0, x1, its top row
POLE = 57            # the utility pole's left column (3 wide)
VP = (31.5, 45)      # the lane's vanishing point
FAR = 0.62           # how far toward VP the lane's end is


def lane_parts():
    """The lane by pixel: {(x, y): 'left' | 'right' | 'floor' | 'end' | 'sky'} over its
    columns below the roofs; and its geometry (xl1, xr1, top1, gnd1): where its walls end."""
    out = {}
    xl0, xr0 = LANE[0] - 0.5, LANE[1] + 0.5
    xl1, xr1 = xl0 + (VP[0] - xl0) * FAR, xr0 - (xr0 - VP[0]) * FAR
    top1 = EAVE + (VP[1] - EAVE) * FAR
    gnd1 = BASE - (BASE - VP[1]) * FAR
    for x in range(LANE[0], LANE[1] + 1):
        for y in range(ROOF, BASE + 1):
            cx = x + 0.5
            if cx < xl1 or cx > xr1:
                t = (cx - xl0) / (xl1 - xl0) if cx < xl1 else (xr0 - cx) / (xr0 - xr1)
                top, gnd = EAVE + (top1 - EAVE) * t, BASE - (BASE - gnd1) * t
                side = 'left' if cx < xl1 else 'right'
                out[(x, y)] = 'sky' if y < top else side if y < gnd else 'floor'
            else:
                out[(x, y)] = 'sky' if y < top1 else 'end' if y < gnd1 else 'floor'
    return out, (xl1, xr1, top1, gnd1)


def wall_at(side, t):
    """A point on a lane wall's eave and its foot, t of the way to the lane's end: (x, top, foot)."""
    xl0, xr0 = LANE[0] - 0.5, LANE[1] + 0.5
    x0 = xl0 if side == 'left' else xr0
    x = x0 + (VP[0] - x0) * FAR * t
    return x, EAVE + (VP[1] - EAVE) * FAR * t, BASE - (BASE - VP[1]) * FAR * t


# ---- the sky and what is in it

def sky(v):
    ck.sky(v, ck.night_sky(horizon=44), stars=9 if v.art else 3, seed=12, star_y=24)
    if v.art:
        ck.moon(v, 24, 9, 3.2, crescent=0.55, halo=3)


def city_beyond(v):
    """The art version: blocks of the city beyond the roofs, hazy in the night air, with rows
    of small windows, a few lit, and a steady red light on the tallest."""
    blocks = [(12, 19, 17, 1.0), (20, 25, 13, 0.0), (26, 31, 20, 1.0), (32, 38, 10, 0.0),
              (39, 45, 16, 1.0), (46, 52, 19, 0.0)]
    for (x0, x1, top, far) in blocks:
        for y in range(top, ROOF):
            for x in range(x0, x1 + 1):
                base = ck.stops_colour(ck.SKY_NIGHT, y)
                c = mix(ck.ramp_colour('slate', 2 if x < x1 else 1), base, 0.35 + 0.2 * far)
                if y == top:
                    c = mix(c, '#7A88B0', 0.35)                                    # a lit edge on top
                elif (x - x0) % 2 == 1 and (y - top) % 2 == 0 and x < x1 and y < ROOF - 1:
                    lit = noise(x, y, 5)
                    if lit > 0.78:
                        c = ck.WINDOW[4] if noise(x, y, 6) > 0.45 else ck.COOL[4]
                    else:
                        c = mix(c, '#000000', 0.25)
                put(v, x, y, C(c))
    put(v, 35, 9, C('#E8323A'))


# ---- the left house: timber, tiled roof, lit paper window, the noren doorway

def tiled_roof(v, x0, x1, y0, y1, ramp='slate'):
    """A tiled roof seen from the street: rows of round tiles running up the slope (a lighter
    ridge every third column), a lit rim along its top, and the tiles' round ends along the
    eave (row y1)."""
    for y in range(y0, y1):
        for x in range(x0, x1 + 1):
            ridge = (x % 3) == 0
            st = 2.0 + (0.9 if ridge else 0) + 0.3 * (y - y0) + (1.2 if y == y0 else 0)
            put(v, x, y, M(ramp, st, 0.8))
    for x in range(x0, x1 + 1):
        put(v, x, y1, M(ramp, 4.0 if x % 3 == 0 else 2.2, 0.9))


def left_house(v):
    x0, x1 = LEFT
    tiled_roof(v, x0, x1 + 1, ROOF, EAVE - 1)
    for x in range(x0, x1 + 2):
        put(v, x, EAVE, M('wood', 3.0, 0.9))                                # the fascia
    for y in range(EAVE + 1, HISASHI):
        for x in range(x0, x1 + 1):
            put(v, x, y, M('wood', 1.2 if x % 3 == 2 else 1.9, 0.7))       # timber boards
    shoji(v, 3, 31, 12, 36)
    aircon(v, 16, 32)
    tiled_roof(v, x0, x1 + 1, HISASHI, HISASHI + 1)
    for x in range(x0, x1 + 2):
        put(v, x, HISASHI + 2, M('wood', 2.6, 0.9))
    for y in range(GROUND, BASE):
        for x in range(x0, x1 + 1):
            put(v, x, y, M('wood', 1.9 if x % 2 == 0 else 1.1, 0.7))       # a timber lattice front
    doorway(v)


def shoji(v, x0, y0, x1, y1):
    """A paper window lit from inside: a wooden frame and a lattice over glowing paper."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            bar = (x - x0) % 3 == 0 or (y - y0) % 3 == 0
            if edge:
                put(v, x, y, M('wood', 3.2, 0.8))
            elif bar:
                put(v, x, y, C(ck.WINDOW[4]))
            else:
                d = math.hypot((x - cx) / (x1 - x0), (y - cy) / (y1 - y0))
                put(v, x, y, C(ck.WINDOW[1] if d < 0.2 else ck.WINDOW[2] if d < 0.38 else ck.WINDOW[3]))
    for x in range(x0 - 1, x1 + 2):
        put(v, x, y1 + 1, M('wood', 3.6, 0.9))


def aircon(v, x0, y0):
    """An air conditioner's outdoor unit on a bracket: a pale box with a round grille."""
    rows = ['bbbbbbb',
            'bgGgGbb',
            'bGgggbs',
            'bgGgGbb',
            'bbbbbbb',
            '.k...k.']
    leg = {'b': M('metal', 5.0, 0.8), 'g': M('ink', 2.4, 0.8), 'G': M('metal', 3.2, 0.8),
           's': M('metal', 3.8, 0.8), 'k': M('ink', 3.0, 0.8)}
    ck.sprite(v, x0, y0, rows, leg)


NOREN = ["fffffffff",
         "iiiiiiiii",
         "iiiiiiiii",
         "ii.ii.iii",
         "ii.ii.iii"]


def doorway(v):
    """The noren doorway: posts, the warm room inside, and the indigo noren hanging from its
    rod, a white circle on it, split into panels at its hem."""
    d0, d1 = DOOR
    for y in range(GROUND, BASE):
        put(v, d0 - 1, y, M('wood', 3.6, 0.9))
        put(v, d1 + 1, y, M('wood', 2.6, 0.9))
    cx = (d0 + d1) / 2
    for y in range(GROUND, BASE):
        for x in range(d0, d1 + 1):
            d = abs(x - cx) / (d1 - d0) + max(0, y - 49) * 0.1
            c = ck.WINDOW[0] if d < 0.12 else ck.WINDOW[1] if d < 0.3 else ck.WINDOW[2]
            if y == BASE - 1:
                c = ck.WINDOW[3]
            put(v, x, y, C(c))
    for x in range(d0, d1 + 1):                                              # a counter inside
        put(v, x, GROUND + 8, M('wood', 7.0, 1.0))
        put(v, x, GROUND + 9, M('wood', 4.2, 1.0))
        put(v, x, GROUND + 10, M('wood', 3.2, 1.0))
    for x in range(d0 - 1, d1 + 2):
        put(v, x, GROUND, M('wood', 4.0, 0.9))                              # the rod
    # the noren hangs in front of the light, so the room's light barely reaches its face
    leg = {'i': M('indigo', 2.6, 0.12), 'f': M('indigo', 4.0, 0.12)}
    ck.sprite(v, d0, GROUND + 1, NOREN, leg)
    for x in range(d0, d1 + 1):
        if NOREN[-1][x - d0] == 'i':
            put(v, x, GROUND + 1 + len(NOREN), M('indigo', 1.6, 0.12))     # its hem, in shadow


def plant(v, x, base, tall=5, wide=2, seed=3):
    """A potted plant on the ground: a terracotta pot and a leafy top."""
    for y in range(base - 1, base + 1):
        for dx in range(-1, 2):
            put(v, x + dx, y, M('pot', 3.4 - 0.8 * (dx == 1), 0.8))
    for j in range(tall - 2):
        y = base - 2 - j
        w = 1 if j in (0, tall - 3) else wide
        for dx in range(-w, w + 1):
            if noise(x + dx, y, seed) > 0.25 or dx == 0:
                put(v, x + dx, y, M('leaf', 2.4 + (1.0 if dx < 0 else 0) + 0.3 * j, 0.8))


# ---- the lane

def lane(v):
    parts, (xl1, xr1, top1, gnd1) = lane_parts()
    for (x, y), part in parts.items():
        if part == 'left':
            put(v, x, y, M('wood', 1.0 + 0.6 * ((x + 1) % 2), 0.6))
        elif part == 'right':
            put(v, x, y, M('plaster', 1.8, 0.6))
        elif part == 'floor':
            put(v, x, y, M('asphalt', 1.6, 1.0))
        elif part == 'end':
            put(v, x, y, M('plaster', 1.3, 0.6))
    # across the lane's end, a street of its own: a house with its roof, a lit window, and
    # its ground floor lit warm the width of the gap
    ex0, ex1 = int(xl1), int(math.ceil(xr1)) - 1
    ey0, ey1 = int(math.ceil(top1)), int(gnd1)
    for x in range(ex0 - 1, ex1 + 2):
        put(v, x, ey0 - 1, M('slate', 2.8, 0.8))
        put(v, x, ey0 - 2, M('slate', 1.8, 0.8))
    for y in range(ey1 - 3, ey1 + 1):
        for x in range(ex0, ex1 + 1):
            edge = x in (ex0, ex1)
            put(v, x, y, C(ck.WINDOW[3] if edge else ck.WINDOW[1] if y > ey1 - 2 else ck.WINDOW[2]))
    for x in range(ex0, ex1 + 1):
        put(v, x, ey1 - 4, M('wood', 3.0, 0.8))                               # its eave
    put(v, ex0 + 2, ey0 + 1, C(ck.WINDOW[2]))
    put(v, ex0 + 3, ey0 + 1, C(ck.WINDOW[3]))
    # potted plants along its left wall
    for t, tall in ((0.12, 5), (0.42, 4)):
        x, _, foot = wall_at('left', t)
        plant(v, int(x + 1.5), int(foot), tall=tall, wide=1 if t > 0.3 else 2, seed=int(t * 10))
    return parts


def lane_lights():
    """Where the lane's two biggest lanterns hang, and their colours."""
    out = []
    for side, colour in (('left', 'red'), ('right', 'white')):
        x, top, _ = wall_at(side, 0.22)
        out.append(((x + (1.2 if side == 'left' else -1.2) * 0.78, top + 4), colour))
    return out


def lane_lanterns():
    """Small lanterns along the lane's eaves, smaller toward its end: red on the left, white
    on the right. {(x, y): colour} (still)."""
    out = {}
    for side, colour in (('left', 'red'), ('right', 'white')):
        for t, size in ((0.22, 'S'), (0.55, 'XS'), (0.85, 'dot')):
            x, top, _ = wall_at(side, t)
            x = x + (1.2 if side == 'left' else -1.2) * (1 - t)
            out.update(ck.paper_lantern(int(round(x)), int(round(top)) + 1, size, colour, cord=1 if size == 'S' else 0))
    return out


# ---- the right house: plaster, tin roof, a lit window, the vending machines

def right_house(v):
    x0, x1 = RIGHT
    for y in range(ROOF, EAVE):
        for x in range(x0 - 1, x1 + 1):
            rib = x % 2 == 0
            put(v, x, y, M('zinc', 2.0 + (0.7 if rib else 0) + 0.2 * (y - ROOF) + (1.2 if y == ROOF else 0), 0.8))
    for x in range(x0 - 1, x1 + 1):
        put(v, x, EAVE, M('zinc', 3.8, 0.9))
    for y in range(EAVE + 1, BASE):
        for x in range(x0, x1 + 1):
            seam = (x - x0) % 4 == 3
            put(v, x, y, M('plaster', 3.4 - 0.6 * (x == x0) - (0.5 if seam else 0), 0.7))
    cx, cy = ck.lit_window(v, 42, 31, 50, 36, frame='wood', curtains='indigo', sill='plaster')
    plant(v, 39, BASE - 1, tall=7, wide=1, seed=7)                         # a pot by the machines
    for x in range(x0, POLE):
        put(v, x, GROUND - 2, M('zinc', 3.8, 0.9))                          # a tin canopy over the machines
        put(v, x, GROUND - 1, M('zinc', 1.6, 0.9))
    return cx, cy


# Cans by shelf: (top, body) colours, one pair a can, behind bright glass.
SHELVES = [[('#FF8A80', '#E2342E'), ('#FFFFFF', '#E6E2DA'), ('#FF8A80', '#E2342E')],
           [('#8AB8FF', '#2E6AD8'), ('#FFE68A', '#F0B828'), ('#8AB8FF', '#2E6AD8')],
           [('#9AE6A0', '#2E9C4C'), ('#FFC08A', '#E87A2A'), ('#D8B48C', '#8A5A3C')]]


def vending(v):
    """The two vending machines: painted bodies, a lit header, three shelves of cans behind
    bright glass with a row of lit buttons under each, the lit panel and the dark slot.
    Returns {(x, y): colour} of everything that glows (for the hum)."""
    glow = {}
    bodies = [('#C02A30', '#82181E', '#9E2028'), ('#E2E6EC', '#A6ACB6', '#C4C8D0')]
    for i, (x0, x1) in enumerate(VEND):
        lit, shade, mid = bodies[i]
        for y in range(GROUND, BASE):
            for x in range(x0, x1 + 1):
                put(v, x, y, C(shade if x == x1 else mid if x == x0 else lit))
        for x in range(x0 + 1, x1):
            glow[(x, GROUND)] = ck.COOL[0] if x != x0 + 1 else ck.COOL[1]  # the lit header
        for s in range(3):
            y = GROUND + 1 + 3 * s
            for j, x in enumerate(range(x0 + 1, x1)):
                if j % 2 == 0:
                    top, body = SHELVES[s][(j // 2 + i) % 3]
                    glow[(x, y)] = top
                    glow[(x, y + 1)] = body
                else:
                    glow[(x, y)] = ck.COOL[0]
                    glow[(x, y + 1)] = ck.COOL[1]
                glow[(x, y + 2)] = ck.COOL[3] if j % 2 else '#2A3240'          # the shelf and its buttons
        glow[(x1 - 2, GROUND + 10)] = '#7EF2C4'                                # the lit panel
        glow[(x1 - 1, GROUND + 10)] = ck.COOL[2]
        for x in range(x0 + 1, x1):
            put(v, x, BASE - 1, C('#10141C'))                                  # the slot
    for p, c in glow.items():
        put(v, p[0], p[1], C(c))
    return glow


# ---- the pole, its wires and its lamp

def pole(v):
    """A concrete utility pole: lit on its left, a crossarm with insulators, the transformer,
    step bolts, and a street lamp on an arm reaching over the street. Returns the bulb."""
    for y in range(0, STEP[2] + 1):
        put(v, POLE, y, M('stone', 4.6, 0.9))
        put(v, POLE + 1, y, M('stone', 3.2, 0.9))
        put(v, POLE + 2, y, M('stone', 2.0, 0.9))
    for x in range(54, 64):
        put(v, x, 3, M('metal', 3.6, 0.9))
        put(v, x, 4, M('metal', 1.8, 0.9))
    for x in (55, 61, 63):
        put(v, x, 2, M('stone', 6.4, 0.9))                                  # the insulators
    for y in range(8, 15):
        for x in range(60, 64):
            put(v, x, y, M('metal', 3.8 - 0.5 * (x - 60), 0.9))             # the transformer
    for x in range(60, 64):
        put(v, x, 8, M('metal', 5.0, 0.9))
    for y in range(18, BASE, 4):
        put(v, POLE - 1, y, M('metal', 2.6, 0.9))                           # step bolts
    return ck.street_lamp(v, POLE, 28, BASE, arm=-4, head=4, pole=None)


def wires(v):
    """The pole's wires running off the right edge, and the wires slung across the lane; in
    the art version, the long wires across the sky."""
    ck.cable(v, ck.catenary(56, 4, 63, 7, 2))
    ck.cable(v, ck.catenary(58, 5, 63, 11, 1))
    ck.cable(v, ck.catenary(24, 27, 39, 27, 2))
    if v.art:
        ck.cable(v, ck.catenary(11, 17, 55, 3, 5))
        ck.cable(v, ck.catenary(11, 21, 56, 5, 6))
        for y in range(15, 26):
            put(v, 11, y, M('wood', 2.6, 0.8))                                 # a post on the timber house
            put(v, 12, y, M('wood', 1.6, 0.8))


# ---- the street and our step

def street(v, parts):
    region = {(x, y) for x in range(64) for y in range(BASE + 1, 64)}
    region |= {p for p, part in parts.items() if part == 'floor' and p[1] < BASE}
    step = {(x, y) for x in range(STEP[0], STEP[1] + 1) for y in range(STEP[2], 64)}
    region -= step
    for x in range(64):
        if parts.get((x, BASE)) != 'floor':
            put(v, x, BASE, M('stone', 3.4, 0.9))                           # the far kerb
        else:
            region.add((x, BASE))
    puddles = ck.wet_ground(v, region, step=1.5, fall=0.08, puddles=[(46, 60, 8, 1.8), (27, 61, 5, 1.3)])
    for (x, y) in step:
        top = y <= STEP[2] + 1
        put(v, x, y, M('stone', (4.2 if y == STEP[2] else 3.4) if top else 2.0 - 0.15 * (y - STEP[2]), 1.0))
    for y in range(STEP[2], 64):
        put(v, STEP[1], y, M('stone', 1.2, 1.0))
    return region, puddles


def ground_row(parts):
    """The row the ground starts at in each column: the far kerb, or up the lane's floor."""
    rows = {}
    for (x, y), part in parts.items():
        if part == 'floor':
            rows[x] = min(rows.get(x, BASE), y)
    return lambda x: rows.get(x, BASE + 1)


# ---- the cat

# A calico sitting on the step, facing us, its head turned a touch toward the machines:
# w white fur (W its shadow, l and L where the doorway's light catches it), o ginger
# (O its shadow), k its dark patch (K its edge), q the pink inside its ears, e its eyes
# (h half shut, c shut), n its nose, t its tongue, p a paw. The doorway is on its right,
# so its shadow side is its left.
SIT = ["...o....w...",
       "..ooq..qww..",
       "..oooowwww..",
       ".ooeowwwewl.",
       ".Oowwwnwwwl.",
       "..WwwwwwwL..",
       "...WwwwwL...",
       "...ooWwwL...",
       "..oooWwwwL..",
       ".ooooWwwkKL.",
       ".OoooWwwkkL.",
       ".OOoWpwpwkLo",
       "..OOOooooOo."]
# the left forepaw coming up in front of its ginger shoulder
LIFT = ["...o....w...",
        "..ooq..qww..",
        "..oooowwww..",
        ".ooeowwwewl.",
        ".Oowwwnwwwl.",
        "..WwwwwwwL..",
        "...WwwwwL...",
        "...ooWwwL...",
        "..oopWwwwL..",
        ".ooowWwwkKL.",
        ".OoooWwwkkL.",
        ".OOoWWwpwkLo",
        "..OOOooooOo."]
# head bowed to the paw at its chin, eyes half shut, tongue out
LICK = ["............",
        "...o....w...",
        "..ooq..qww..",
        "..oooowwww..",
        ".oohowwwhwl.",
        ".Oowwwnwwwl.",
        "..Wwpptww...",
        "...owpwwL...",
        "..ooowWwwL..",
        ".ooooWwwkKL.",
        ".OoooWwwkkL.",
        ".OOoWWwpwkLo",
        "..OOOooooOo."]
# the paw drawn up over its muzzle, tongue in
LICK2 = ["............",
         "...o....w...",
         "..ooq..qww..",
         "..oooowwww..",
         ".oohowwwhwl.",
         ".Oowppnwwwl.",
         "..Wwpwwww...",
         "...owwwwL...",
         "..ooowWwwL..",
         ".ooooWwwkKL.",
         ".OoooWwwkkL.",
         ".OOoWWwpwkLo",
         "..OOOooooOo."]
# what changes on a sitting pose: its right ear turning out toward the machines (we see its
# back, so the pink goes) and turned flat to the side, and the tip of its tail, lifting and
# curling
EAR = [{}, {(8, 0): '.', (9, 0): 'W', (7, 1): 'w', (8, 1): 'W', (9, 1): 'w'},
       {(8, 0): '.', (7, 1): 'w', (8, 1): 'W', (9, 1): 'W', (10, 1): 'w'}]
TAIL = [{}, {(11, 11): '.', (11, 10): 'o'}, {(11, 11): '.', (11, 10): 'o', (11, 9): 'O'}]
# the story, frame by frame: (pose, eyes, ear turned, tail). The tail curls, the paw comes
# up and is washed, the ear turns to the machines as their hum swells (loudest at 15), and
# a slow blink closes the loop.
STORY = [(SIT, 'e', 0, 0), (SIT, 'e', 0, 0), (SIT, 'e', 0, 1), (SIT, 'e', 0, 2),
         (SIT, 'e', 0, 1), (LIFT, 'e', 0, 0), (LICK, 'h', 0, 0), (LICK2, 'h', 0, 0),
         (LICK, 'h', 0, 0), (LICK2, 'h', 0, 0), (LIFT, 'e', 0, 0), (SIT, 'e', 0, 0),
         (SIT, 'e', 0, 0), (SIT, 'e', 1, 0), (SIT, 'e', 2, 0), (SIT, 'e', 2, 0),
         (SIT, 'e', 1, 0), (SIT, 'h', 0, 0), (SIT, 'c', 0, 0), (SIT, 'h', 0, 0)]


def cat_pose(k):
    """The cat's sprite rows in frame k."""
    pose, eyes, ear, tail = STORY[k]
    rows = [list(r) for r in pose]
    for (i, j), ch in EAR[ear].items():
        rows[j][i] = ch
    for (i, j), ch in TAIL[tail].items():
        rows[j][i] = ch
    if eyes != 'e':
        for r in rows:
            for i, ch in enumerate(r):
                if ch in 'eh':
                    r[i] = eyes
    return [''.join(r) for r in rows]


def cat_frames(v, at):
    """The cat, frame by frame, in materials lit by the doorway, the lanterns and the lamp."""
    leg = {'w': ('fur', 6.2), 'W': ('fur', 4.6), 'l': ('fur', 6.9), 'L': ('fur', 7.4), 'p': ('fur', 7.8),
           'o': ('ginger', 5.8), 'O': ('ginger', 4.0), 'k': ('ink', 3.0), 'K': ('ink', 5.0)}
    fixed = {'e': '#A6DA6E', 'h': '#5E7A44', 'c': '#8A7E74', 'n': '#E89A9A', 't': '#F07A8A', 'q': '#E8A0A0'}
    x0, y0 = at
    frames = []
    for k in range(FRAMES):
        f = {}
        for j, row in enumerate(cat_pose(k)):
            for i, ch in enumerate(row):
                if ch == '.':
                    continue
                x, y = x0 + i, y0 + j
                if ch in fixed:
                    f[(x, y)] = fixed[ch]
                else:
                    ramp, step = leg[ch]
                    f[(x, y)] = v.colour(M(ramp, step, 1.0), x, y, k)
        frames.append(f)
    return frames


# ---- the picture

def paint(v):
    sky(v)
    if v.art:
        city_beyond(v)
    parts = lane(v)
    left_house(v)
    cx, cy = right_house(v)
    glow = vending(v)
    bx, by = pole(v)
    wires(v)
    region, puddles = street(v, parts)
    lanterns = lane_lanterns()
    for p, c in lanterns.items():
        put(v, p[0], p[1], C(c))
    # lights: on the walls, the step and the cat; the wet street only takes pools of
    # colour and the streaks of what it reflects, so it stays dark and glossy
    on_street = lambda x, y: (x, y) in region  # noqa: E731
    off_street = lambda x, y: (x, y) not in region  # noqa: E731
    dx = (DOOR[0] + DOOR[1]) / 2
    ck.window_light(dx, 48, 17, 2.3, tint=1.0, where=off_street).apply(v)
    ck.window_light(7.5, 34, 8, 1.2, tint=0.5).apply(v)
    ck.window_light(cx, cy, 7, 1.0, tint=0.4).apply(v)
    ck.window_light(31.5, 45, 8, 1.8, tint=0.8, where=off_street).apply(v)   # the lane's lit end
    for (lx, ly), colour in lane_lights():
        ck.lantern_light((lx, ly), 5, 1.6, colour, tint=0.7).apply(v)
    levels = ck.hum(FRAMES, depth=0.12, cycles=1, phase=-0.25, speed_ms=SPEED)   # loudest at frame 15
    vx = (VEND[0][0] + VEND[1][1]) / 2
    ck.cool_light(vx, 47, 15, 2.0, fl=levels, tint=0.9, where=off_street).apply(v)
    ck.lamp_light(bx, by, 9, 1.4, tint=0.6, where=off_street).apply(v)
    for (px, py, rx, ry, st, fl, tint) in ((dx, BASE + 3, 9, 3.5, 0.8, None, ck.WINDOW_TINT),
                                           (vx, BASE + 3, 8, 3.5, 0.6, levels, ck.COOL_TINT),
                                           (bx, 59, 7, 3, 0.6, None, ck.LAMP_TINT)):
        f = ck.pool(px, py, rx, ry, st, fl=fl, where=on_street)
        v.lights.append(f)
        v.tints.append((lambda x, y, k, f=f, st=st: 0.9 * f(x, y, k) / st, tint))
    # the white lantern under our eave, and the red one by the door
    for x in range(0, 10):
        put(v, x, 0, M('wood', 2.4, 0.9))
    put(v, 6, 1, M('wood', 3.0, 0.9))
    wf, wc = ck.swinging_lantern(FRAMES, 6, 2, 'L', 'white', cord=2, amp=1.0, speed_ms=SPEED)
    rf, rc = ck.swinging_lantern(FRAMES, 23, GROUND, 'M', 'red', cord=1, amp=1.0, phase=0.3, speed_ms=SPEED)
    ck.lantern_light(wc, 14, 2.2, 'white').apply(v)
    ck.lantern_light(rc, 10, 1.8, 'red', where=off_street).apply(v)
    # the machines' hum
    top = max(levels)
    hum = [{p: mix('#000000', c, 0.88 + 0.12 * levels[k] / top) for p, c in glow.items()} for k in range(FRAMES)]
    v.anim('vending', hum, role='light', lit=False)

    def seen(k, x, y):
        if (x, y) in rf[k]:
            return rf[k][(x, y)]
        if (x, y) in hum[k]:
            return hum[k][(x, y)]
        p = v.base.get(x, y) or v.back.get(x, y)
        return v.colour(p, x, y, k) if p else None
    v.anim('reflection', ck.wet_reflection(v, FRAMES, region, BASE + 1, look=11, reach=9, strength=0.65, streak=0.85,
                                           gloss=puddles, source=seen, axis=ground_row(parts)),
           role='light', lit=False)
    v.anim('lantern-white', ck.halo(v, wf, ck.LANTERN['white'][2], 0.22), lit=False)
    v.anim('lantern-red', rf, lit=False)
    v.anim('cat', cat_frames(v, (1, STEP[2] - len(SIT))), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
