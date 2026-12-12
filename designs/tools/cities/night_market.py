"""night-market: Night Market, Cities after Dark.

A food stall in a Marrakech square after dark, near and large. Its saffron and cream canvas
awning is lit from below by the pierced brass lanterns hanging from its edge, amber, rose and
blue glass; under them runs a long counter with a heap of oranges, a bowl of green olives, a
bowl of dates and a stack of round flatbread, over a plum cloth with a row of saffron
diamonds. The cook, silver haired and bearded, in a blue shirt and a plain cream apron, works
behind it. At the counter's open end stands a conical clay pot, and beside it an iron grill
with skewers over glowing coals. Behind, across the square, stand low rose-ochre houses with
flat roofs and an arched doorway, smaller stalls under their own lamps and a couple of people
walking between them.

The loop's small story (44 frames at 200 ms, 8.8 s): the cook rests his hands on the counter
(0-8), reaches for the clay pot (9-12), lifts its lid (13-16) and holds it aside (17-29),
looking into the pot, while one soft plume of steam climbs past the lantern, takes its gold
light and fades; he sets the lid back (30-35) and rests again (38-43). Behind that two thin
wisps of smoke drift up from the grill, one after the other, and the coals brighten and dim
once. The lanterns glow steadily.

Steam and smoke are painted as places, not as moving puffs (wisp()): each pixel of a plume
has its own moment when the plume reaches it, brightens once, and fades once, so nothing
flickers where the steam crosses a bright thing.

The face keeps the deep blue behind the clock and the date, with the awning under it and the
palm in the right corner. The art version raises the awning to the top of the picture and
hangs large lanterns from it, with the square and the night sky seen under the canvas.

Places: a market square in character, no named building, no tower, no signs or words.

Helpers of this design's own: houses(), far_stall(), walker() and palm() (the square),
awning() (a sloping striped canvas with a scalloped edge), brass_lantern() (a pierced lantern
in three sizes), counter() and its bowls, grill(), cook() and lid() (the held poses) and
wisp() (steam that passes each pixel once).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise, smoothstep  # noqa: E402

SLUG = 'night-market'
FRAMES = 44
SPEED = 200
META = {"title": "Night Market", "category": "nature",
        "description": "A cook lifts the lid of a clay pot at a food stall in a Marrakech square, and the steam "
                       "climbs past the brass lanterns. #marrakech #nightmarket #pixelart"}

ck.register_ramps({
    'nm_ochre':   ck.make_ramp(['#100814', '#341A2C', '#7A4048', '#BE7660', '#F0B088']),
    'nm_ground':  ck.make_ramp(['#0C080E', '#241720', '#543638', '#936450', '#D0A078']),
    'nm_saffron': ck.make_ramp(['#1C0C08', '#5A2810', '#B85E18', '#EE9A2C', '#FFCC66']),
    'nm_cream':   ck.make_ramp(['#1A1418', '#57443F', '#A88A6C', '#E2C89C', '#FFF0CC']),
    'nm_plum':    ck.make_ramp(['#10060E', '#300F22', '#641F38', '#983850', '#CC6468']),
    'nm_clay':    ck.make_ramp(['#1A0906', '#4C1C10', '#A04826', '#D8753C', '#FFB470']),
    'nm_shirt':   ck.make_ramp(['#050B16', '#10243C', '#235074', '#3E82A4', '#80BCCC']),
    'nm_skin':    ck.make_ramp(['#1C0E0A', '#4A281A', '#8C5434', '#C08050', '#E8B080']),
    'nm_iron':    ck.make_ramp(['#060508', '#141218', '#302C34', '#5C5458', '#98887E']),
})

# ---- the layout, in panel pixels

SQUARE = 43         # where the square's far side meets the houses
COUNTER = 50        # the counter's top plank; its front runs from 52 to 61
LEFT = 14           # the counter's left end
POT = (20, 49)      # the clay pot: its middle, the row its dish stands on
COOK = 39           # the cook's middle

# the awning: (top left, top right, top row, bottom left, bottom right, bottom row, stripes)
AWNING_FACE = (29, 60, 27, 25, 63, 32, 9)
AWNING_ART = (8, 60, 4, 3, 66, 13, 11)
# the lanterns: (middle, the row its hook hangs from, size, glass)
LANTERNS_FACE = [(27, 34, 'S', 'amber'), (49, 34, 'S', 'rose'), (58, 34, 'S', 'blue')]
LANTERNS_ART = [(8, 15, 'M', 'rose'), (31, 15, 'L', 'amber'), (43, 15, 'M', 'blue'), (55, 15, 'L', 'rose')]


# ---- the square behind

SKY = ck.SKY_TOP + [(32, '#1A3468'), (38, '#33406E'), (63, '#33406E')]


def house(v, x0, x1, top, step, doors=(), slots=()):
    """A low flat-roofed house: a pale parapet, rose-ochre wall warmer toward the stalls'
    light below, arched doorways (middle, half width, top, lit) and small windows."""
    for y in range(top, SQUARE + 1):
        for x in range(x0, x1 + 1):
            st = step + 0.11 * (y - top)
            if y == top:
                st += 1.5
            elif y == top + 1:
                st -= 0.5
            if x == x0:
                st += 0.6
            elif x == x1:
                st -= 0.7
            put(v, x, y, M('nm_ochre', st, 0.35))
    for (cx, half, dtop, lit) in doors:
        for y in range(dtop, SQUARE + 1):
            for x in range(cx - half, cx + half + 1):
                if y == dtop and abs(x - cx) == half and half:
                    continue
                if lit:
                    put(v, x, y, C(ck.WINDOW[3] if x == cx else ck.WINDOW[4]))
                else:
                    put(v, x, y, M('nm_ochre', 0.9, 0.2))
    for (x, y, lit) in slots:
        for j in (0, 1):
            put(v, x, y + j, C(ck.WINDOW[3 + j]) if lit else M('nm_ochre', 0.8, 0.2))


def houses(v):
    house(v, 11, 27, 31, 1.8, doors=[(20, 2, 37, False)], slots=[(14, 34, True), (25, 34, False)])
    house(v, 28, 46, 33, 1.3, slots=[(33, 36, True)])
    house(v, 47, 63, 30, 2.4, slots=[(50, 32, False), (55, 32, True), (62, 32, False)])
    house(v, 0, 10, 20, 2.6, slots=[(3, 29, False), (8, 29, True)])
    for (x, y) in ((3, 23), (4, 23), (2, 24), (3, 24), (4, 24), (5, 24), (2, 25), (3, 25), (4, 25), (5, 25)):
        put(v, x, y, C(ck.WINDOW[3] if x in (3, 4) and y > 23 else ck.WINDOW[4]))
    for x in range(1, 7):
        put(v, x, 26, M('nm_ochre', 4.6, 0.4))


def far_stall(v, x0, w, top, ramp):
    """A smaller stall across the square: a plain awning, its lamp and its lit goods."""
    for x in range(x0, x0 + w):
        if x0 < x < x0 + w - 1:
            put(v, x, top, M(ramp, 4.4, 0.4))
        put(v, x, top + 1, M(ramp, 5.6, 0.4))
        for y in range(top + 2, SQUARE + 1):
            if x in (x0, x0 + w - 1):
                put(v, x, y, M('wood', 2.6, 0.4))
                continue
            d = abs(x - (x0 + (w - 1) / 2)) / w
            if y >= SQUARE - 2:
                put(v, x, y, M('wood', 4.4 if y == SQUARE - 2 else 2.4, 0.4))
            else:
                put(v, x, y, C(ck.WINDOW[2 if d < 0.2 else 3 if d < 0.36 else 4]))


def walker(v, x, feet, robe, hair='#1C1218'):
    """A person across the square: a head and a long plain garment."""
    put(v, x, feet - 6, C(hair))
    put(v, x + 1, feet - 6, C(hair))
    put(v, x, feet - 5, M('nm_skin', 5.0, 0.4))
    put(v, x + 1, feet - 5, M('nm_skin', 6.0, 0.4))
    for y in range(feet - 4, feet + 1):
        put(v, x, y, M(robe, 4.0, 0.4))
        put(v, x + 1, y, M(robe, 5.6, 0.4))


PALM = ['...ll.....',
        '.llLLl.ll.',
        'lLLllLlLLl',
        'Ll..lLLllL',
        'l.lLLLLl.l',
        '.lL.tLlLl.',
        '.L..tT.lL.',
        '.l..tT..l.',
        '....tT....']


def palm(v, x0, y0, foot):
    leg = {'l': M('leaf', 4.6, 0.7), 'L': M('leaf', 6.6, 0.7), 't': M('wood', 4.2, 0.6), 'T': M('wood', 2.6, 0.6)}
    ck.sprite(v, x0, y0, PALM, leg)
    for y in range(y0 + len(PALM), foot):
        put(v, x0 + 4, y, M('wood', 4.2 if y % 3 else 3.0, 0.6))
        put(v, x0 + 5, y, M('wood', 2.6, 0.6))


def ground(v):
    for y in range(SQUARE + 1, 64):
        for x in range(64):
            off = (x + (y // 3) * 3) % 7
            joint = y % 3 == 2 or off == 6
            st = 3.2 + 0.03 * (y - SQUARE) - (0.8 if joint else 0) + 0.5 * (noise(x // 3, y // 3, 9) - 0.5)
            put(v, x, y, M('nm_ground', st, 0.9))


# ---- the stall

def awning(v, spec):
    """A sloping striped canvas, its stripes spreading toward us, lighter low down where the
    lanterns light it from beneath, with a scalloped edge."""
    tl, tr, ty, bl, br, by, ns = spec
    for y in range(ty, by + 1):
        t = (y - ty) / (by - ty)
        a, b = tl + (bl - tl) * t, tr + (br - tr) * t
        for x in range(int(round(a)), int(round(b)) + 1):
            s = min(ns - 1, max(0, int((x - a + 0.5) / (b - a + 1) * ns)))
            st = 4.0 + 2.6 * t + (1.4 if y == ty else 0)
            put(v, x, y, M('nm_saffron' if s % 2 == 0 else 'nm_cream', st, 0.25))
    wide = (br - bl + 1) / ns
    for x in range(bl, min(63, br) + 1):
        s = min(ns - 1, int((x - bl + 0.5) / wide))
        edge = (x - bl) - s * wide
        end = edge < 0.99 or edge >= wide - 1.01
        ramp = 'nm_saffron' if s % 2 == 0 else 'nm_cream'
        put(v, x, by + 1, M(ramp, 4.4, 0.4))
        if not end:
            put(v, x, by + 2, M(ramp, 7.8, 0.4))


# Pierced brass lanterns: b brass in shadow, B brass lit, o the hook's chain; glass 0 (its hot
# middle) to 3.
LANTERN = {
    'S': ['..b..',
          '.bBb.',
          'B212B',
          'B101B',
          'B101B',
          'bBBBb',
          '.bBb.'],
    'M': ['...o...',
          '...b...',
          '..bBb..',
          '.bBBBb.',
          'b32123b',
          'B21012B',
          'bBb1bBb',
          'B21012B',
          'b32123b',
          '.bBBBb.',
          '..bBb..',
          '...b...'],
    'L': ['....o....',
          '....o....',
          '....b....',
          '...bBb...',
          '..bBBBb..',
          '.bbBBBbb.',
          'b32b1b23b',
          'B21b0b12B',
          'B21b0b12B',
          'bBBb1bBBb',
          'B21b0b12B',
          'B21b0b12B',
          'b32b1b23b',
          '.bbBBBbb.',
          '...bBb...',
          '....b....'],
}
GLASS = {'amber': ['#FFF6D0', '#FFDC84', '#FFB040', '#D87820'],
         'rose':  ['#FFF0D4', '#FFB890', '#F4645C', '#B43048'],
         'blue':  ['#F4FFF4', '#A8F0E4', '#48B8C8', '#22708E']}


def brass_lantern(v, cx, top, size, glass):
    """A pierced brass lantern with coloured glass, its light warm whatever its glass."""
    rows = LANTERN[size]
    w, h = len(rows[0]), len(rows)
    leg = {'b': C('#8A5A24'), 'B': C('#E0A848'), 'o': C('#6A4A2A')}
    leg.update({str(i): C(c) for i, c in enumerate(GLASS[glass])})
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in leg:
                put(v, cx - w // 2 + i, top + j, leg[ch])


def lantern_glow(v, cx, top, size):
    rows = LANTERN[size]
    w, h = len(rows[0]), len(rows)
    r = {'S': 16, 'M': 19, 'L': 25}[size]
    cy = top + h / 2
    box = (cx - w // 2, top, cx + w // 2, top + h)
    ck.Light(cx, cy, r, {'S': 1.7, 'M': 1.7, 'L': 2.2}[size], tint=0.5, colour=ck.LAMP_TINT, box=box,
             squash=0.85).apply(v)


def counter(v):
    """The long counter: a lit plank, a plum cloth with one row of saffron diamonds."""
    for x in range(LEFT, 64):
        put(v, x, COUNTER, M('wood', 6.4, 0.8))
        put(v, x, COUNTER + 1, M('wood', 3.6, 0.6))
        for y in range(COUNTER + 2, 62):
            fold = 0.7 * math.sin(x * 0.42) + (0.8 if x == LEFT else 0)
            st = 4.6 - 0.18 * (y - COUNTER) + fold - (1.2 if y == COUNTER + 2 else 0)
            put(v, x, y, M('nm_plum', st, 0.5))
        u = (x - LEFT - 1) % 8
        d = abs(u - 3)
        for y in range(55, 60):
            if abs(y - 57) + d == 2:
                put(v, x, y, M('nm_saffron', 5.0, 0.4))
            elif abs(y - 57) + d == 0:
                put(v, x, y, M('nm_cream', 5.6, 0.4))
        put(v, x, 61, M('nm_saffron', 4.2, 0.4))
        put(v, x, 62, M('nm_ground', 0.6, 0.2))


BOWLS = {
    # oranges heaped in a wide blue bowl: o the fruit, O lit, p its highlight, q its shadow
    'oranges': (45, 42, ['....pO.....',
                         '...OOoq....',
                         '.pOqoqpO...',
                         '.OOopOOoq..',
                         'pOqpOopOopO',
                         'Oooqooqooqo',
                         'BBBbbbbbbbd',
                         '.BbbWbbbbd.']),
    'olives':  (57, 45, ['...gG..',
                         '.gGvgG.',
                         'GvgGvgv',
                         'CCCcccc',
                         '.Ccccc.']),
}


def goods(v):
    leg = {'O': C('#FF9C30'), 'o': C('#EE7A1C'), 'p': C('#FFD070'), 'q': C('#A84812'),
           'G': C('#A8B848'), 'g': C('#74862E'), 'v': C('#3E4A1E'),
           'B': M('nm_shirt', 6.6, 0.5), 'b': M('nm_shirt', 4.6, 0.5), 'd': M('nm_shirt', 2.8, 0.5),
           'W': M('nm_shirt', 8.0, 0.5),
           'C': M('nm_cream', 6.6, 0.5), 'c': M('nm_cream', 4.8, 0.5)}
    ck.sprite(v, 28, 46, DATES, dict(leg, D=C('#8A4A24'), e=C('#5A2A18')))
    for (x0, y0, rows) in BOWLS.values():
        ck.sprite(v, x0, y0, rows, leg)


def grill(v):
    """An iron grill on legs: skewers over its bars, the coals' bed, and their glow below."""
    for x in range(1, 12):
        put(v, x, 47, M('nm_iron', 6.4, 0.8))
        for y in range(48, 52):
            put(v, x, y, M('nm_iron', 3.6 if x == 1 else 2.4, 0.6))
    for y in range(52, 62):
        for x in (2, 10):
            put(v, x, y, M('nm_iron', 6.4, 0.8))
            if y < 53:
                put(v, x + (1 if x == 2 else -1), y, M('nm_iron', 1.6, 0.6))
    for x in range(3, 10):
        put(v, x, 58, M('nm_iron', 3.4, 0.8))
    # skewers: pieces of meat, pepper and onion on sticks, two lying across the bars
    for (x, c) in zip(range(0, 13), ['#8A6A44', '#B85A30', '#8A3A1E', '#D8B070', '#B85A30', '#8A3A1E', '#6E8A34',
                                     '#B85A30', '#8A3A1E', '#D8B070', '#B85A30', '#8A3A1E', '#8A6A44']):
        put(v, x, 45, C(c if x in (0, 12) else mix(c, '#FFC070', 0.25)))
        if 0 < x < 12:
            put(v, x, 46, C(mix(c, '#2A0E0A', 0.45)))


def coals(v, n=FRAMES):
    """The coals through the grill's grate, brightening and dimming once a loop."""
    out = []
    bed = {}
    for x in range(2, 11):
        for y in (48, 49, 50):
            if y == 50 and x % 3 == 2:
                continue
            bed[(x, y)] = noise(x, y, 17)
    for k in range(n):
        b = 0.5 - 0.5 * math.cos(2 * math.pi * (k / n + 0.35))
        f = {}
        for (x, y), s in bed.items():
            lv = 0.25 + 0.45 * b + 0.5 * (s - 0.5)
            f[(x, y)] = mix('#7A1C10', '#FF6A20', lv * 2) if lv < 0.5 else mix('#FF6A20', '#FFD070', lv * 2 - 1)
        out.append(f)
    return out


# ---- the clay pot and the cook

LID = ['....k....',
       '....K....',
       '...Lcs...',
       '..LLccs..',
       '..Lcccs..',
       '.LLcccss.',
       'LLccccsss']


def lid(f, v, dx, dy, k):
    """The pot's conical lid, (dx, dy) from its place on the pot."""
    leg = {'k': M('nm_clay', 7.6, 0.4), 'K': M('nm_clay', 5.0, 0.4), 'L': M('nm_clay', 7.4, 0.4),
           'c': M('nm_clay', 5.4, 0.4), 's': M('nm_clay', 3.6, 0.4)}
    for j, row in enumerate(LID):
        for i, ch in enumerate(row):
            if ch in leg:
                x, y = POT[0] - 4 + i + dx, POT[1] - 8 + j + dy
                f[(x, y)] = v.colour(leg[ch], x, y, k)


def dish(v):
    """The pot's open dish: what the steam rises from."""
    cx, y = POT
    for x in range(cx - 3, cx + 4):
        put(v, x, y - 2, C(['#E8A040', '#D86A24', '#8A9838', '#F0B858', '#C85A24', '#E8A040', '#8A9838'][x - cx + 3]))
    for x in range(cx - 5, cx + 6):
        put(v, x, y - 1, M('nm_clay', 7.0 if x < cx else 5.6, 0.4))
    for x in range(cx - 4, cx + 5):
        put(v, x, y, M('nm_clay', 4.6 if x < cx else 3.2, 0.4))


HEAD = {
    'us':   ['.HHHhh.',
             'hhhhhhg',
             'hSSSSSh',
             'sSeSeSs',
             'gSSnSSg',
             'gSmmmSg',
             '.ggggg.'],
    'pot':  ['.HHHhh.',
             'hhhhhhh',
             'SSSSSsh',
             'SeSeSss',
             'SnSSSgg',
             'gmmSgg.',
             '.gggg..'],
}


def cook(v, k, pose):
    """The cook in one held pose: 'rest', 'reach', 'knob', 'up', 'over' or 'aside'."""
    f = {}
    lean = {'rest': 0, 'reach': -1, 'knob': -2, 'up': -2, 'over': -1, 'aside': 0}[pose]
    cx = COOK + lean

    def dab(x, y, p):
        f[(x, y)] = v.colour(p, x, y, k)

    # shirt and apron
    for y in range(42, COUNTER):
        half = 4 if y == 42 else 5
        for x in range(cx - half, cx + half + 1):
            st = 4.6 + (0.8 if x < cx - 3 else -0.9 if x > cx + 3 else 0)
            dab(x, y, M('nm_shirt', st, 0.5))
            if y >= 44 and abs(x - cx) <= 3:
                dab(x, y, M('nm_cream', 6.2 - (0.9 if x > cx + 1 else 0) - (0.8 if y == 47 else 0), 0.4))
    for y in (42, 43):
        dab(cx - 2, y, M('nm_cream', 5.6, 0.4))
        dab(cx + 2, y, M('nm_cream', 5.0, 0.4))
    dab(cx, 42, M('nm_skin', 4.4, 0.4))
    # head
    rows = HEAD['us' if pose == 'rest' else 'pot']
    leg = {'h': C('#C2B4A8'), 'H': C('#E6DCCE'), 'g': C('#A6988E'), 'm': C('#8A4634'), 's': M('nm_skin', 5.2, 0.3),
           'S': M('nm_skin', 6.8, 0.3), 'e': C('#22120E'), 'n': M('nm_skin', 4.2, 0.3)}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in leg:
                dab(cx - 3 + i, 35 + j, leg[ch])
    # the far arm rests on the counter
    for (x, y) in ((cx + 6, 44), (cx + 6, 45), (cx + 6, 46), (cx + 6, 47)):
        dab(x, y, M('nm_shirt', 3.4, 0.5))
    # the working arm: shoulder to elbow to hand
    shoulder = (cx - 5, 43)
    elbow, hand = {'rest': ((cx - 7, 46), (cx - 5, 49)),
                   'reach': ((cx - 9, 46), (POT[0] + 9, 44)),
                   'knob': ((cx - 9, 45), (POT[0] + 1, 41)),
                   'up': ((cx - 9, 43), (POT[0] + 2, 38)),
                   'over': ((cx - 8, 44), (POT[0] + 7, 38)),
                   'aside': ((cx - 7, 44), (POT[0] + 11, 40))}[pose]
    off = {'up': (1, -3), 'over': (6, -3), 'aside': (10, -1)}.get(pose, (0, 0))
    lid(f, v, off[0], off[1], k)
    for a, b, ramp in ((shoulder, elbow, 'nm_shirt'), (elbow, hand, 'nm_skin')):
        m = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(m + 1):
            x, y = int(round(a[0] + (b[0] - a[0]) * i / m)), int(round(a[1] + (b[1] - a[1]) * i / m))
            dab(x, y, M(ramp, 6.0, 0.4))
            dab(x, y + 1, M(ramp, 4.2, 0.4))
    dab(hand[0], hand[1], M('nm_skin', 7.0, 0.4))
    return f


# the story, one pose a frame, each held at least two frames
POSES = (['rest'] * 9 + ['reach'] * 2 + ['knob'] * 2 + ['up'] * 2 + ['over'] * 2 + ['aside'] * 13 + ['over'] * 2 +
         ['up'] * 2 + ['knob'] * 2 + ['reach'] * 2 + ['rest'] * 6)

BREAD = ['.LLLLb.',
         'Lbbbbbd',
         'ddddddd',
         'LLLbbbd',
         'ddddddd']
DATES = ['..D..',
         '.DeDe',
         'CCccc',
         '.Ccc.']


def bread(v, f, k):
    """A stack of round flatbread before the cook, over his apron, and a bowl of dates."""
    leg = {'L': '#F6C060', 'b': '#CC7E30', 'd': '#6E3A1A'}
    for j, row in enumerate(BREAD):
        for i, ch in enumerate(row):
            if ch in leg:
                f[(37 + i, 45 + j)] = leg[ch]


# ---- steam and smoke

def wisp(v, n, path, y0, y1, start, climb, up, hold, down, strength, colour):
    """A plume from row y0 up to row y1: path(y) gives its middle and half width there. It
    reaches row y `climb` frames a row after `start`, brightens over `up` frames, holds, and
    fades over `down`: each pixel brightens once and fades once a loop. colour(x, y): its
    lit colour. Returns n frames of {(x, y): (colour, share)}."""
    out = [dict() for _ in range(n)]
    for y in range(y1, y0 + 1):
        mid, half = path(y)
        t = (y0 - y) / max(1, y0 - y1)
        top = strength * (1 - smoothstep((t - 0.45) / 0.55) * 0.85) * min(1.0, 0.6 + t * 4)
        for x in range(int(mid - half - 1), int(mid + half + 2)):
            edge = 1 - abs(x - mid) / (half + 0.8)
            if edge <= 0:
                continue
            arrive = start + (y0 - y) * climb + 1.4 * (1 - edge) + 1.6 * noise(x, y // 2, 3)
            for k in range(n):
                d = (k - arrive) % n
                if d < up:
                    lv = smoothstep(d / up)
                elif d < up + hold:
                    lv = 1.0
                elif d < up + hold + down:
                    lv = 1 - smoothstep((d - up - hold) / down)
                else:
                    continue
                a = round(top * min(1.0, edge * 1.5) * lv * 6) / 6              # a few clean levels
                if a > 0:
                    out[k][(x, y)] = (colour(x, y), a)
    return out


def over(v, frames, n=FRAMES):
    """A plume's frames mixed over the still picture behind it, kept off the clock."""
    out = []
    for k in range(n):
        f = {}
        for (x, y), (c, a) in frames[k].items():
            if not (0 <= x < 64 and 0 <= y < 64) or (not v.art and ck.near_calm(x, y)):
                continue
            p = v.base.get(x, y) or v.back.get(x, y)
            f[(x, y)] = mix(v.colour(p, x, y, 0), c, a)
        out.append(f)
    return out


def steam(v):
    top = 18 if v.art else 28

    def main(y):
        t = (46 - y) / (46 - top)
        return POT[0] + 1.9 * math.sin(t * 5.6) * min(1, t * 3), 1.5 + 0.1 * t

    def fork(y):                                     # a thinner curl that leaves the plume at its left
        return main(y)[0] - 4.6 * smoothstep((40 - y) / 8), 0.9 - 0.3 * (40 - y) / (40 - top)

    climb = 0.36 if v.art else 0.6
    warm = lambda x, y: mix('#FFE8BC', '#E8CCC8', (46 - y) / 30)                # noqa: E731
    out = wisp(v, FRAMES, main, 46, top, 14, climb, 3, 5, 7, 0.84, warm)
    other = wisp(v, FRAMES, fork, 40, top + 2, 17, climb, 3, 4, 7, 0.6, warm)
    for a, b in zip(out, other):
        for p, (c, share) in b.items():
            if p not in a or a[p][1] < share:
                a[p] = (c, share)
    return over(v, out)


def smoke(v):
    def line(x0, ph):
        return lambda y: (x0 + 1.3 * math.sin((44 - y) * 0.33 + ph), 0.5)

    frames = [dict() for _ in range(FRAMES)]
    for (x0, ph, start) in ((4, 0.4, 2), (7, 2.6, 24)):
        one = over(v, wisp(v, FRAMES, line(x0, ph), 43, 29 if v.art else 25, start, 0.8, 3, 3, 5, 0.42,
                           lambda x, y: '#C8B0B4'))
        for a, b in zip(frames, one):
            for p, c in b.items():
                a[p] = c if p not in a or ck.lum(c) > ck.lum(a[p]) else a[p]
    return frames


# ---- the picture

def paint(v):
    ck.sky(v, SKY)
    stars = ((3, 2), (61, 1), (20, 19), (38, 27), (25, 25)) if v.art else ((4, 4), (9, 11), (2, 14), (57, 2))
    for (x, y) in stars:
        v.back.put(x, y, C(mix(ck.stops_colour(SKY, y), '#E4ECFF', 0.42)))
    lanterns = LANTERNS_ART if v.art else LANTERNS_FACE
    for (cx, top, size, glass) in lanterns:
        lantern_glow(v, cx, top, size)
    ck.Light(6, 48, 14, 2.0, ck.breath(FRAMES, 0.3, 1, phase=0.1, speed_ms=SPEED), tint=0.6, colour='#6A2408',
             box=(1, 45, 11, 51)).apply(v)
    if not v.art:
        palm(v, 54, 8, 31)
    houses(v)
    far_stall(v, 0, 9, 35, 'nm_plum')
    if v.art:
        far_stall(v, 46, 8, 36, 'leaf')
        far_stall(v, 56, 9, 36, 'nm_shirt')
    else:
        house(v, 47, 63, 34, 1.1)                      # plain wall behind the near lanterns
    walker(v, 9, 44, 'nm_cream')
    walker(v, 12, 43, 'nm_shirt')
    ground(v)
    ax = AWNING_ART if v.art else AWNING_FACE
    for (x, top) in (((LEFT, 14), (62, 14)) if v.art else ((LEFT + 12, 33), (62, 33))):
        for y in range(top, COUNTER):
            put(v, x, y, M('wood', 4.6, 0.6))
    awning(v, ax)
    for (cx, top, size, glass) in lanterns:
        brass_lantern(v, cx, top, size, glass)
    counter(v)
    goods(v)
    dish(v)
    grill(v)
    v.anim('coals', coals(v), role='light', lit=False)
    v.anim('smoke', smoke(v), lit=False)
    st = steam(v)
    frames = []
    for k in range(FRAMES):
        f = dict(st[k])
        f.update(cook(v, k, POSES[k]))
        bread(v, f, k)
        frames.append(f)
    v.anim('cook', frames, lit=False)


if __name__ == '__main__':
    assert len(POSES) == FRAMES
    _, problems, code = ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    ck.finish(problems, code)
