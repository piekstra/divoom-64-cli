"""penguin-pebble: two gentoo penguins on an ice floe at the end of an Antarctic day, in
falling snow. The sun has just gone under the sea at the left; its pink-gold light lies
on the floe and catches the penguins' backs and fronts, the floe's edge glows blue where
the light comes through the ice, and the dark sea glints under the afterglow. Above, the
series' violet sky.

The story, as gentoos court: he comes back across the floe with a smooth grey pebble in
his bill, bows, and sets it at her feet. She looks down at it, bows back, and they bow
together; then they lean in until their bills nearly meet, and a small heart rises
between them and fades. She bends and tucks the pebble in under her, to the nest she is
gathering, while he turns, waddles back to the gravel at the floe's end, picks out
another pebble and turns to bring it, and the loop begins again.

On the face the clock sits in the empty sky and the snow falls only beside it and below
the date; in the art version the snow falls across the whole sky, where a few long
clouds catch the last light."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'penguin-pebble'
FRAMES = 20
SPEED = 200
META = {"title": "The Pebble", "category": "holiday",
        "description": "A gentoo penguin sets a smooth pebble at his partner's feet with a bow on an ice floe in "
                       "falling snow at dusk. #valentinesday #penguins #pixelart"}
OUT = os.path.join(lk.DESIGNS, SLUG)

lk.register_ramps({
    # a gentoo's black: blue-black feathers, shadow .. sunlit edge
    'pebble_plumage': ['#05060B', '#0A0C14', '#10131D', '#171B28', '#1F2434', '#292F42', '#353C52', '#434B62',
                       '#545C74', '#686F86', '#80869A'],
    # a gentoo's white front and head patch, in shadow .. sunlit
    'pebble_belly': ['#2C2A42', '#3C3A56', '#504D6C', '#666282', '#7E7A98', '#9894AE', '#B2AEC4', '#CAC6D8',
                     '#DEDBE8', '#EEEBF4', '#FFFCFF'],
    # the bill's orange-red, shadow .. lit
    'pebble_bill': ['#2E0E08', '#4A160A', '#6C200C', '#922C10', '#BA3C14', '#DE5018', '#F86A22', '#FF8A3A',
                    '#FFAA5C'],
    # the feet's peach-orange
    'pebble_feet': ['#2E140E', '#4A2016', '#6A3020', '#8E422A', '#B05636', '#CE6C44', '#E88656', '#FAA26C',
                    '#FFBE88'],
    # a smooth grey pebble
    'pebble_stone': ['#121216', '#1C1C22', '#28282F', '#36363E', '#46464F', '#585862', '#6C6C76', '#82828C',
                     '#9A9AA2', '#B4B4BA', '#CECED2'],
    # snow on the floe: the sky's blue in shadow up to pink-white in the last sun
    'pebble_floe': ['#16182E', '#1E2240', '#282E54', '#343C68', '#424C7C', '#545E90', '#6870A2', '#7E86B4',
                    '#989CC4', '#B2B4D4', '#CACAE2', '#E0DCEE', '#F2ECF6', '#FFFAFC'],
    # the floe's face, where light comes through the ice: deep blue .. glowing turquoise
    'pebble_iceface': ['#04121C', '#071C2C', '#0A283E', '#0F3652', '#154868', '#1C5C80', '#267298', '#348AB0',
                       '#46A2C6', '#62BAD8', '#86D2E8', '#B2E6F4'],
    # the afterglow caught on the sea: mauve .. gold
    'pebble_glitter': ['#2A1A30', '#3E2440', '#56304E', '#70405A', '#8C5262', '#A86868', '#C4806C', '#DE9C72',
                       '#F2BA80', '#FFD69C', '#FFF0C6'],
    # the sea at dusk: near black .. the sky's violet caught on it
    'pebble_sea': ['#04050C', '#070914', '#0B0E1D', '#101528', '#161C34', '#1D2442', '#262E52', '#303A62',
                   '#3C4774', '#4A5688', '#5A669C'],
})

# ---- where things are

G = 52            # the row the penguins' feet stand on
HZ = 41           # the horizon
SUN = (4.0, 43.0)  # where the sun has just gone down
SUN_TINT = '#6A3418'      # the last sun's pink-gold on snow, ice and feathers
NEAR, FAR, HER = 24, 17, 42   # his place beside her, his place at the gravel, hers (feet)
GRAVEL = [(7, 50), (9, 51), (6, 52)]
SKY = lk.dusk_sky(horizon=HZ)

# ---- the penguins

# A gentoo: black head and back, the white patch over each eye that meets across the
# crown, an orange bill with a dark tip, a white front, orange feet and a long stiff tail.
# Each pose is drawn facing right on an 18 x 21 grid, the feet on the last row with the
# point between them at column 6: K black, L the flipper, l its white trailing edge, T the
# tail, H the white head patch, E the eye, W white front, w white front in shadow, O the
# bill, o its dark tip, F a foot, f a foot in shadow. stand, walk1 and walk2 (a waddling
# step), look (head down to something at the feet), bow, stoop (a deep bow, the bill to
# the ice a body's length ahead), tuck (head down to the ice just ahead of the feet),
# lean (toward the other) and front (turned to face us, halfway through turning round).
POSES = {
    'stand': [
        '.....KKK..........',
        '....HHHKK.........',
        '...KKKHHHK........',
        '...KKKKKEKOOo.....',
        '...KKKKKKKOO......',
        '....KKKKKK........',
        '....KKKKKW........',
        '...KKKKKKWW.......',
        '...KKKKKKWWW......',
        '..KKKKKLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKKlLLWWW.....',
        '..KKKKKlLLWWW.....',
        '..KKKKKKlLWWW.....',
        '..KKKKKKKlWWW.....',
        '..KKKKKKWWWW......',
        '.TKKKKKWWWW.......',
        'TTTKKKwwww........',
        '....fFFFFF........',
    ],
    'walk1': [
        '..................',
        '......KKK.........',
        '.....HHHKK........',
        '....KKKHHHK.......',
        '....KKKKKEKOOo....',
        '....KKKKKKKOO.....',
        '.....KKKKKK.......',
        '....KKKKKKW.......',
        '...KKKKKKKWW......',
        '...KKKKKLLWWW.....',
        '..KKKKKlLLWWWW....',
        '..KKKKKlLLWWWW....',
        '..KKKKKlLLWWWW....',
        '..KKKKKKlLLWWW....',
        '..KKKKKKlLLWWW....',
        '..KKKKKKKlLWWW....',
        '..KKKKKKKKWWW.....',
        '..KKKKKKWWWW......',
        '.TKKKKKWWWW.......',
        'TTTKKKwwww........',
        '...fFF..FFFF......',
    ],
    'walk2': [
        '.....KKK..........',
        '....HHHKK.........',
        '...KKKHHHK........',
        '...KKKKKEKOOo.....',
        '...KKKKKKKOO......',
        '....KKKKKK........',
        '....KKKKKW........',
        '...KKKKKKWW.......',
        '...KKKKKKWWW......',
        '..KKKKKLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKKlLLWWW.....',
        '..KKKKKlLLWWW.....',
        '..KKKKKKlLWWW.....',
        '..KKKKKKKlWWW.....',
        '..KKKKKKWWWW......',
        '.TKKKKKWWWW.......',
        'TTTKKKwwwwF.......',
        '....fFFF..........',
    ],
    'look': [
        '..................',
        '.....KKK..........',
        '....HHHKK.........',
        '...KKKHHHK........',
        '...KKKKKKKK.......',
        '...KKKKKKEKO......',
        '...KKKKKKKKOO.....',
        '....KKKKKKWOo.....',
        '...KKKKKKWW.......',
        '..KKKKKLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKlLLWWWW.....',
        '..KKKKKlLLWWW.....',
        '..KKKKKlLLWWW.....',
        '..KKKKKKlLWWW.....',
        '..KKKKKKKlWWW.....',
        '..KKKKKKWWWW......',
        '.TKKKKKWWWW.......',
        'TTTKKKwwww........',
        '....fFFFFF........',
    ],
    'bow': [
        '..................',
        '..................',
        '........KKK.......',
        '......HHHKK.......',
        '.....KKKHHHK......',
        '.....KKKKKKEKO....',
        '.....KKKKKKKKOO...',
        '....KKKKKKKKWOo...',
        '....KKKKKKKWWW....',
        '...KKKKKLLWWWW....',
        '...KKKKlLLWWWWW...',
        '..KKKKKlLLWWWWW...',
        '..KKKKKlLLWWWWW...',
        '..KKKKKKlLLWWWW...',
        '..KKKKKKKlLWWW....',
        '..KKKKKKKKWWWW....',
        '..KKKKKKKWWWW.....',
        '.TKKKKKKWWWW......',
        'TTKKKKKWWWW.......',
        '.TTKKKwwww........',
        '....fFFFFF........',
    ],
    'stoop': [
        '..................',
        '..................',
        '..................',
        '..................',
        '..................',
        '..................',
        '..................',
        '.........KKK......',
        '.......KKKKKKK....',
        '......KKKKKKKKK...',
        '.....KKKKKKKKKKK..',
        '....KKKKKLLKKHHHK.',
        '....KKKKlLLWKKHHK.',
        '...KKKKKlLLWWKKEK.',
        '...KKKKKKlLWWKKKK.',
        '..KKKKKKKlWWWWOOK.',
        '..KKKKKKKWWWWW.OO.',
        '.TKKKKKKWWWWW...o.',
        'TTKKKKKWWWWW......',
        '.TTKKKwwwww.......',
        '....fFFFFF........',
    ],
    'tuck': [
        '..................',
        '..................',
        '..................',
        '..................',
        '..................',
        '..................',
        '......KKK.........',
        '.....KKKKKK.......',
        '....KKKKKKKK......',
        '....KKKKKKKKK.....',
        '...KKKKKLLKKKK....',
        '...KKKKlLLWWKKK...',
        '..KKKKKlLLWWKKKK..',
        '..KKKKKlLLWWKHHK..',
        '..KKKKKKlLWKHHHK..',
        '.TKKKKKKKWWKKKEK..',
        'TTKKKKKKWWWKKKKK..',
        'TTKKKKKWWWWWKOO...',
        '.TKKKKWWWWWW.OO...',
        '...KKwwwww...o....',
        '....fFFFFF........',
    ],
    'lean': [
        '..................',
        '.......KKK........',
        '......HHHKK.......',
        '.....KKKHHHK......',
        '.....KKKKKEKOOo...',
        '.....KKKKKKKOO....',
        '......KKKKKK......',
        '.....KKKKKKW......',
        '....KKKKKKWWW.....',
        '...KKKKKKLLWWW....',
        '...KKKKKlLLWWW....',
        '..KKKKKKlLLWWWW...',
        '..KKKKKKlLLWWWW...',
        '..KKKKKKKlLLWWW...',
        '..KKKKKKKlLLWW....',
        '..KKKKKKKKlLWW....',
        '..KKKKKKKKKWWW....',
        '..KKKKKKKWWWW.....',
        '.TKKKKKKWWWW......',
        'TTTKKKwwww........',
        '....fFFFFF........',
    ],
    'front': [
        '......KKK.........',
        '.....HHHHH........',
        '....KHKKKHK.......',
        '....KEKKKEK.......',
        '....KKKOKKK.......',
        '....KKKOKKK.......',
        '....KKKKKKK.......',
        '...KKKWWWKKK......',
        '..LKKWWWWWKKL.....',
        '..LKWWWWWWWKL.....',
        '.LLKWWWWWWWKLL....',
        '.LLKWWWWWWWKLL....',
        '.LLKWWWWWWWKLL....',
        '.L.KWWWWWWWK.L....',
        '.L.KWWWWWWWK.L....',
        '...KWWWWWWWK......',
        '...KKWWWWWKK......',
        '...KKwWWWwKK......',
        '....KwwwwwK.......',
        '.....KwwwK........',
        '...FFF...FFF......',
    ],
}
ANCHOR = 6         # the column between the feet
# Where a pebble held in the bill sits in each pose (its top-left), facing right.
HOLD = {'stand': (12, 4), 'walk1': (13, 5), 'walk2': (12, 4), 'bow': (14, 7), 'front': (6, 6),
        'look': (12, 7), 'lean': (14, 5)}
# Where the stoop's bill meets the ice (the pebble is set down there), facing right.
GROUND = {'stoop': (16, 18)}

# A material for each pose character: (ramp, step); the sun adds to these on the lit side.
LEGEND = {'K': ('pebble_plumage', 3.2), 'L': ('pebble_plumage', 4.4),
          'l': ('pebble_belly', 3.0), 'T': ('pebble_plumage', 2.4), 'H': ('pebble_belly', 9.4),
          'E': ('pebble_bill', 1.2), 'W': ('pebble_belly', 7.0), 'w': ('pebble_belly', 5.0),
          'O': ('pebble_bill', 6.0), 'o': ('pebble_bill', 2.6), 'F': ('pebble_feet', 6.0),
          'f': ('pebble_feet', 4.2)}
PLUMAGE = set('KLT')
# A small heart, its middle top at (0, 0).
HEART = [(-2, 0), (-1, 0), (1, 0), (2, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (0, 2), (1, 2),
         (0, 3)]
# The pebble, 3 x 2, lit from the upper left: P its highlight, p grey, q its shadow side.
PEBBLE = [('P', 0, 0), ('p', 1, 0), ('p', 0, 1), ('p', 1, 1), ('q', 2, 1), ('q', 2, 0)]
PEBBLE_STEP = {'P': 9.2, 'p': 6.8, 'q': 4.6}


def pose_pixels(name, ax, facing):
    """{(x, y): char} of a pose standing with its feet at column ax on row G, facing
    1 (right) or -1 (left)."""
    rows = POSES[name]
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            x = ax + (i - ANCHOR) * facing
            out[(x, G - (len(rows) - 1) + j)] = ch
    return out


def place(pt, ax, facing, rows=21):
    """A point of a pose's grid (i, j) on the panel."""
    i, j = pt
    return ax + (i - ANCHOR) * facing, G - (rows - 1) + j


def add(c, t, a):
    """Colour c with a of colour t added on top (light falling on it)."""
    r0, r1 = lk.rgb(c), lk.rgb(t)
    return lk.hexc([r0[i] + r1[i] * a for i in range(3)])


def shade(px, ch, x, y):
    """The colour of a penguin's pixel: its material, lit on the edge that faces the low
    sun (the left), a little from the sky above, and warmed by the sun on that side."""
    ramp, step = LEGEND[ch]
    lit_left = (x - 1, y) not in px
    lit_top = (x, y - 1) not in px
    if ch in PLUMAGE:
        step += 2.6 if lit_left else 0.0
        step += 0.8 if lit_top else 0.0
        if not lit_left and (x - 2, y) not in px:
            step += 0.9           # the feathers' sheen just inside the sunlit edge
        if (x + 1, y) not in px and not lit_left:
            step += 1.0           # the violet sky's light on the far edge
    elif ch in 'WwH':
        step += 1.6 if lit_left else 0.0
        if (x + 1, y) not in px:
            step -= 0.8
        if ch != 'H' and y >= G - 4:
            step -= 0.5 * (y - (G - 5))
    elif ch in 'OF':
        step += 0.8 if lit_left else 0.0
    c = lk.ramp_colour(ramp, step)
    if ch in PLUMAGE and (x + 1, y) not in px and not lit_left:
        c = add(c, '#1C1440', 0.6)
    warm = 0.5 if lit_left else 0.0
    if ch in 'Ww' and lit_left:
        warm = 0.8
    if warm:
        c = add(c, SUN_TINT, warm)
    return c


def pebble_pixels(x, y):
    """A pebble's pixels with its top-left at (x, y)."""
    return {(x + dx, y + dy): lk.ramp_colour('pebble_stone', PEBBLE_STEP[ch]) for ch, dx, dy in PEBBLE}


# ---- the story, frame by frame

# The small heart that rises between them as they lean together and fades; False leaves
# their gesture to say it alone.
WITH_HEART = True


def heart(y, strength):
    """The heart at row y (its top), between their bills, as strong as `strength` (0..1)."""
    return (33, y, strength) if WITH_HEART else None


def story():
    """Each frame: (his pose, his facing, his feet's column, her pose, where the pebble is:
    'his' in his bill, (x, y) on the ice, or None, and the heart: (x, y, strength) or None)."""
    on_ice = (place(GROUND['stoop'], NEAR, 1)[0], G - 1)
    return [
        ('walk1', 1, 19, 'stand', 'his', None),
        ('walk2', 1, 22, 'stand', 'his', None),
        ('stand', 1, NEAR, 'stand', 'his', None),
        ('bow', 1, NEAR, 'stand', 'his', None),
        ('stoop', 1, NEAR, 'stand', on_ice, None),
        ('stand', 1, NEAR, 'look', on_ice, None),
        ('stand', 1, NEAR, 'bow', on_ice, None),
        ('bow', 1, NEAR, 'bow', on_ice, None),
        ('lean', 1, NEAR, 'lean', on_ice, None),
        ('lean', 1, NEAR, 'lean', on_ice, heart(31, 0.45)),
        ('lean', 1, NEAR, 'lean', on_ice, heart(30, 0.9)),
        ('lean', 1, NEAR, 'lean', on_ice, heart(29, 0.65)),
        ('lean', 1, NEAR, 'lean', on_ice, heart(28, 0.3)),
        ('stand', 1, NEAR, 'tuck', on_ice, None),
        ('front', 1, NEAR - 1, 'tuck', None, None),
        ('walk1', -1, 20, 'look', None, None),
        ('walk2', -1, FAR, 'stand', None, None),
        ('stoop', -1, FAR, 'stand', None, None),
        ('bow', -1, FAR, 'stand', 'his', None),
        ('front', 1, FAR + 1, 'stand', 'his', None),
    ]


def penguin_frames(v):
    """The two penguins, the pebble, their shadows on the floe and the heart: one layer."""
    frames = []
    for k, (pose, facing, ax, her, pebble, heart) in enumerate(story()):
        f = {}
        him = pose_pixels(pose, ax, facing)
        hers = pose_pixels(her, HER, -1)
        body = dict(him)
        body.update(hers)
        # shadows: the low sun behind and to the left throws them forward and right
        for (x, y) in body:
            d = G - y
            sx, sy = int(round(x + d * 0.42)), int(round(G + 0.5 + d * 0.1))
            if on_floe(sx, sy) and (sx, sy) not in body:
                f[(sx, sy)] = floe_colour(v, sx, sy, shadow=True)
        # a pebble on the ice lies behind their feet; one in his bill is in front of him
        held = {}
        if pebble == 'his':
            hx, hy = place(HOLD[pose], ax, facing)
            held = pebble_pixels(hx - (2 if facing < 0 else 0), hy)
        elif pebble is not None:
            f.update(pebble_pixels(*pebble))
            for sx, sy in ((pebble[0] + 3, pebble[1] + 1), (pebble[0] + 3, pebble[1])):
                if on_floe(sx, sy):
                    f[(sx, sy)] = floe_colour(v, sx, sy, shadow=True)
        for (x, y), ch in him.items():
            f[(x, y)] = shade(him, ch, x, y)
        for (x, y), ch in hers.items():
            f[(x, y)] = shade(hers, ch, x, y)
        f.update(held)
        if heart:
            hx, hy, a = heart
            for (dx, dy) in HEART:
                f[(hx + dx, hy + dy)] = mix(lk.stops_colour(SKY, hy + dy), '#F27A92', a)
        frames.append(f)
    return frames


# ---- the floe, the sea and the sky

def floe_back(x):
    """The floe's far edge, row by column: a long straight edge, a little ragged."""
    return 47 + (1 if lk.noise(x // 3, 0, 21) > 0.82 else 0)


def floe_front(x):
    """The floe's near lip, row by column (its face runs below), turned up at the ends."""
    return 55 - (1 if x <= 5 or x >= 58 else 0)


def floe_x(y):
    """The floe's left and right ends on row y: the far end narrower, in perspective."""
    t = max(0.0, min(1.0, (y - 46) / 9.0))
    return 7 - 5 * t, 56 + 5 * t


def on_floe(x, y):
    x0, x1 = floe_x(y)
    return x0 <= x <= x1 and floe_back(x) <= y <= floe_front(x)


def floe_colour(v, x, y, shadow=False):
    return v.colour(floe_material(x, y, shadow), x, y, 0)


def floe_material(x, y, shadow=False):
    """The floe's snow: a smooth plane, the far edge and the near lip catching the light,
    faint wind ridges along it."""
    d = y - floe_back(x)
    st = 9.0 - 0.12 * d
    if 1 < d and y < floe_front(x) - 1 and lk.noise(x // 5, y, 13) > 0.78:
        st -= 0.5
    if y == floe_back(x):
        st += 1.4
    if y == floe_front(x):
        st += 1.0
    if shadow:
        return M('pebble_floe', st - 2.4, 0.3)
    return M('pebble_floe', st, 0.9)


FACE = 3          # rows of the floe's face above the water


def paint_floe(v):
    for y in range(44, N):
        for x in range(N):
            if on_floe(x, y):
                v.base.put(x, y, floe_material(x, y))
                ICE.add((x, y))
    # the face: from the lip down to the water, glowing where the light comes through
    for x in range(N):
        x0, x1 = floe_x(floe_front(x))
        if not (x0 <= x <= x1):
            continue
        top = floe_front(x) + 1
        for d in range(FACE):
            y = top + d
            st = 8.8 - 1.5 * d + 0.7 * (lk.noise(x // 2, d, 8) - 0.5) - 0.04 * x
            v.base.put(x, y, M('pebble_iceface', st, 0.9))
            ICE.add((x, y))
        # its reflection, broken by the swell
        for d in range(3):
            y = top + FACE + d
            if (x + 2 * d) % (3 + d) != 0 and lk.noise(x, y, 4) > 0.2 + 0.2 * d:
                v.base.put(x, y, M('pebble_iceface', 4.4 - 1.2 * d - 0.03 * x, 0.6))
    # his footprints between the gravel and her, a little darker than the snow
    for x in (11, 13, 16, 18, 21):
        y = G + (1 if x % 2 else 0)
        st = floe_material(x, y)[2] - 1.4
        v.base.put(x, y, M('pebble_floe', st, 0.6))
    for (x, y) in GRAVEL:
        v.base.put(x, y, M('pebble_stone', 4.6, 0.2))
        v.base.put(x + 1, y, M('pebble_stone', 2.6, 0.2))


# The sun's path on the sea under where it went down: (row, first column, last column,
# step), broken into dashes that shorten and dim away from it.
PATH = [(42, 1, 7, 8.2), (43, 3, 6, 7.2), (44, 0, 1, 5.8), (44, 5, 7, 6.2), (45, 2, 4, 5.4), (46, 6, 7, 4.6)]
ICE = set()       # the pixels the last sun lights: the floe, its face and the berg


def paint_sea(v):
    """The sea from the horizon down: the afterglow's colour on it near the horizon, dark
    in front, a lighter crest of swell here and there, and the sun's path at the left."""
    for y in range(HZ + 1, N):
        for x in range(N):
            d = (y - HZ) / (N - HZ)
            st = 6.0 - 4.6 * d ** 0.6
            if lk.noise(x // 3 + y * 7, y, 5) > 0.72:
                st += 0.9
            v.base.put(x, y, M('pebble_sea', st, 1.0))
    for (y, x0, x1, st) in PATH:
        for x in range(x0, x1 + 1):
            end = x in (x0, x1) and x1 > x0
            v.base.put(x, y, M('pebble_glitter', st - (1.2 if end else 0.0), 1.0))


def paint_bergs(v):
    """A low tabular berg far out on the horizon at the right, its face to the sun pink."""
    for x in range(52, N):
        top = 38 + (1 if x < 54 else 0)
        for y in range(top, HZ + 1):
            st = 6.8 if x < 55 else 5.0
            if y == top:
                st += 1.0
            v.base.put(x, y, M('pebble_floe', st - 0.4 * (y - top), 0.9))
            ICE.add((x, y))


def sun_light(v):
    """The last sun's light, from below the horizon at the left: steps and a pink-gold
    tint on the ice only (the sea takes the sky's colours, painted)."""
    sun = lk.Light(SUN[0], SUN[1], 46.0, 1.4, None, tint=0.9, colour=SUN_TINT, squash=1.0)
    add, spill = sun.add(), sun.spill()
    v.lights.append(lambda x, y, k: add(x, y, k) if (x, y) in ICE else 0.0)
    v.tints.append((lambda x, y, k: spill(x, y, k) if (x, y) in ICE else 0.0, SUN_TINT))


def glints(n):
    """Light that sparkles on the sea: on the sun's path and once or twice out on the dark
    water, each point brightening and dimming over four frames once a loop (0.8 s)."""
    pts = [(3, 42, 0), (4, 43, 6), (5, 44, 12), (2, 45, 16), (6, 46, 9), (13, 62, 3), (50, 61, 11), (60, 44, 17)]
    env = [1.0, 2.6, 1.6, 0.6]

    def f(x, y, k):
        if k is None:
            return 0.0
        for (gx, gy, t) in pts:
            if y == gy and gx <= x <= gx + 1:
                i = (k - t) % n
                if i < len(env):
                    return env[i] * (1.0 if x == gx else 0.6)
        return 0.0
    return f


# ---- snow

def snow(v, n, avoid):
    """Soft flakes falling a pixel a frame on swaying paths, faint where each path starts
    and ends. On the face none falls within two pixels of the clock and date's space:
    those over it begin below the date. None shows on the floe's snow or beside a
    penguin."""
    rnd = random.Random(17)
    out = [dict() for _ in range(n)]
    flakes = 46 if v.art else 34
    for i in range(flakes):
        fx = (i * 64.0 / flakes + rnd.random() * 2.0) % 64
        side = fx < 10 or fx > 54
        lo = -6 if (v.art or side) else 28
        top = rnd.randint(lo, 50)
        ph = rnd.randrange(n)
        sp = rnd.random()
        close = i % 4 == 0
        for k in range(n):
            s = (k + ph) % n
            y = top + s
            x = int(round(fx + 0.8 * math.sin(2 * math.pi * (s / n + sp))))
            if not (0 <= x < N and 0 <= y < N):
                continue
            if not v.art and lk.near_calm(x, y):
                continue
            if on_floe(x, y) or (x, y) in avoid[k]:
                continue
            if any((x + dx, y + dy) in out[k] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue
            ends = s in (0, n - 1)
            out[k][(x, y)] = '#8E94BC' if ends else ('#F4F2FF' if close else '#C8CCE6')
    return out


def near(frames):
    """Each frame's pixels and every pixel beside them."""
    return [{(x + dx, y + dy) for (x, y) in f for dx in (-1, 0, 1) for dy in (-1, 0, 1)} for f in frames]


def clouds(v):
    """In the art version, long thin clouds high in the sky: flat undersides lit rose and
    gold by the sun below the horizon (more on the left, nearer it), violet above, thin
    and fading at their ends."""
    if not v.art:
        return
    for (cx, cy, w, h, seed) in ((16, 9, 28, 2.6, 1), (48, 14, 22, 2.2, 2), (27, 20, 16, 1.6, 3)):
        for x in range(int(cx - w / 2), int(cx + w / 2) + 1):
            t = abs(x - cx) / (w / 2)
            if t > 1:
                continue
            thick = h * (1 - t * t) ** 0.6 + 0.6 * (lk.noise(x // 2, cy, seed) - 0.5)
            rows = max(1, int(round(thick)))
            fade = 1 - t ** 3
            sun = max(0.0, 1 - x / 70.0)
            for j in range(rows):
                y = cy - j
                base = lk.stops_colour(SKY, y)
                if j == 0:
                    c = mix(base, mix('#B85A7A', '#E89A78', sun), 0.75 * fade)
                elif j == 1:
                    c = mix(base, '#7A4A86', 0.6 * fade)
                else:
                    c = mix(base, '#4A3474', 0.5 * fade)
                v.back.put(x, y, C(c))


def paint(v):
    n = v.n
    lk.sky(v, SKY, glow_at=(SUN[0], HZ, 20, '#FFB46A'))
    clouds(v)
    paint_sea(v)
    paint_bergs(v)
    paint_floe(v)
    sun_light(v)
    v.lights.append(glints(n))
    pen = penguin_frames(v)
    v.anim('penguins', pen, lit=False)
    v.anim('snow', snow(v, n, near(pen)), lit=False)


# ---- looking at it

def sheet(names=None, scale=10):
    """Every pose, facing right and then left, shaded as in the picture, on the dusk sky
    and the floe, side by side at `scale`, to look at."""
    from PIL import Image
    names = names or list(POSES)
    w, h = 22, 24
    im = Image.new('RGB', (w * scale * len(names), 2 * h * scale), (40, 40, 40))
    for row, facing in enumerate((1, -1)):
        for i, name in enumerate(names):
            ax = 8 if facing > 0 else 13
            px = pose_pixels(name, ax, facing)
            for y in range(h):
                for x in range(w):
                    yy = G - h + 2 + y
                    c = lk.stops_colour(SKY, yy) if yy < G - 5 else '#D8CCE0'
                    p = px.get((x, yy))
                    if p:
                        c = shade(px, p, x, yy)
                    im.paste(lk.rgb(c), ((i * w + x) * scale, (row * h + y) * scale,
                                         (i * w + x + 1) * scale, (row * h + y + 1) * scale))
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, 'sprites.png')
    im.save(p)
    return p


# The story's key frames: he comes with the pebble, bows, sets it down; she looks at it and
# bows back; they bow together; they lean in and the heart rises; she tucks the pebble in;
# he picks out another at the gravel; he turns back to her with it.
MOMENTS = (0, 3, 4, 5, 6, 7, 10, 13, 17, 19)


def moments(frames=MOMENTS, name='zoom-moments.png', art=False, scale=8, cols=None):
    """The face's (or the art version's) key frames at `scale`, in two rows."""
    import json
    import pathlib
    from PIL import Image
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'landscape'))
    from lib import render_frames
    path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    sc = json.loads(pathlib.Path(path).read_text())
    fr = render_frames(sc)
    cols = cols or (len(frames) + 1) // 2
    rows = (len(frames) + cols - 1) // cols
    s = 64 * scale
    out = Image.new('RGB', (cols * (s + 8) - 8, rows * (s + 8) - 8), (40, 40, 40))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k].astype('uint8')).resize((s, s), Image.NEAREST)
        out.paste(im, ((i % cols) * (s + 8), (i // cols) * (s + 8)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


def loop_sheet(art=False, scale=4):
    """Every frame of the loop at `scale`, five to a row, numbered by position."""
    return moments(tuple(range(FRAMES)), 'loop-art.png' if art else 'loop.png', art, scale, cols=5)


def blink_report():
    """How fast anything on the panel brightens and dims again, face and art: each pixel's
    relative luminance over the loop, its peaks (a rise and fall of at least 0.06), and the
    shortest time between two peaks of one pixel as a rate, for the pixels only the light
    changes (the glints) and for all of them (snow passing, penguins moving); and the
    largest change in the whole panel's mean brightness from one frame to the next."""
    import json
    import pathlib
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'landscape'))
    from lib import render_frames
    for rel, art in (('scene.json', False), ('art/scene.json', True)):
        sc = json.loads(pathlib.Path(os.path.join(OUT, rel)).read_text())
        fr = np.array(render_frames(dict(sc, device_text=[]))).astype(float) / 255.0
        lin = np.where(fr <= 0.04045, fr / 12.92, ((fr + 0.055) / 1.055) ** 2.4)
        L = lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722
        n = L.shape[0]
        v = lk.Version(art, FRAMES)
        paint(v)
        where = {}
        for name, frames, _ in v.anims:
            for f in frames:
                for p in f:
                    where.setdefault(p, set()).add(name)
        best = {'light': (0.0, None), 'snow': (0.0, None), 'penguins': (0.0, None)}
        for y in range(N):
            for x in range(N):
                s = L[:, y, x]
                if s.max() - s.min() < 0.06:
                    continue
                peaks = []
                for k in range(n):
                    if not (s[k] >= s[(k - 1) % n] and s[k] > s[(k + 1) % n]):
                        continue
                    lows = []
                    for sign in (-1, 1):
                        lo = s[k]
                        for d in range(1, n):
                            q = s[(k + sign * d) % n]
                            if q > s[k]:
                                break
                            lo = min(lo, q)
                        lows.append(lo)
                    if s[k] - max(lows) >= 0.06:
                        peaks.append(k)
                if not peaks:
                    continue
                gaps = [((peaks[(i + 1) % len(peaks)] - peaks[i]) % n) or n for i in range(len(peaks))]
                hz = 1000.0 / (min(gaps) * SPEED)
                for key in where.get((x, y), {'light'}):
                    if hz > best[key][0]:
                        best[key] = (hz, (x, y))
        mean = L.mean(axis=(1, 2))
        flash = max(abs(mean[(k + 1) % n] - mean[k]) for k in range(n))
        line = ', '.join(f'{k} {hz:.2f} Hz at {p}' for k, (hz, p) in best.items())
        print(f'{rel}: fastest up-and-down of one pixel: {line}; largest step in mean brightness {flash:.4f}')


KEEP = sorted({lk.stops_colour(lk.SKY_TOP, y).upper() for y in range(lk.SKY_TOP[-1][0] + 1)})

if __name__ == '__main__':
    if '--sheet' in sys.argv:
        print(sheet(sys.argv[2:] or None))
        sys.exit(0)
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    print(moments())
    print(moments(name='zoom-moments-art.png', art=True))
    print(loop_sheet())
    blink_report()
