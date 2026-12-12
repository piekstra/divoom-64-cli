"""eid-moon: the evening Ramadan ends. The new crescent has been seen low in the west: a thin
bright arc, lit on its lower left toward the sun gone down, its horns turned up and away,
the rest of its disc faint with earthshine, above the last rose of the sunset. Below, a town
of flat roofs at blue hour, windows lit warm, a small dome and a slim tower far off among
them.

In front, a family's rooftop terrace, dressed for Eid: a string of bulbs hung between two
poles, a pierced lantern of coloured glass hanging from each end of it, a kilim on the
floor. On a low table with an embroidered runner, a plate of date-filled cookies, a brass
teapot and two glasses of tea, and a tray of little sweets. A mother in a rose scarf sits on
a cushion at the left end, the grandfather in a pale robe at the right; between them a girl
in new green clothes stands at the table's end and reaches for a sweet. The figures are
small and seen from the side and behind; no faces drawn, no writing anywhere, the patterns on
the lanterns, runner and rug are geometric marks.

The story, 18 frames at 170 ms (a loop of 3.06 s): each bulb on the string breathes once a
loop at its own point in the breath, never all together; the two lanterns sway a pixel each
way on their cords, once a loop, and their glass breathes; steam curls up off the teapot in
two slow puffs a loop; the girl reaches out for the tray (frames 6-11) and draws back. On the
face the sky holds the clock and date and nothing moves beside them: the crescent sits low in
the left column. In the art version the crescent hangs higher, more stars are out.

Helpers of this design (not in the kit): moon() for the crescent, city() with block(),
dome() and tower() for the town, terrace() (parapet, poles, kilim), table() and its things,
figures() and girl_frames() for the family, string() and bulb_frames() for the lights,
lantern_frames() for the two coloured-glass lanterns, steam() for the tea."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'eid-moon'
FRAMES = 18
SPEED = 170
META = {"title": "Eid al-Fitr", "category": "holiday",
        "description": "A thin new moon over the rooftops, and a family sets out date cookies, sweets and tea "
                       "under string lights for Eid. Eid Mubarak! #eidmubarak #eidalfitr #pixelart"}

lk.paint_kit.register_ramps({
    # skin, warm brown
    'em_skin': ['#140A08', '#24120C', '#361C12', '#4A2818', '#5E3520', '#74432A', '#8C5436', '#A46644',
                '#BC7A54', '#D29068', '#E6A880'],
    # the mother's dress, deep teal
    'em_teal': ['#04100F', '#071A19', '#0B2524', '#103231', '#16403F', '#1D4F4D', '#255F5C', '#2F716C',
                '#3B847E', '#4A9890'],
    # the grandfather's robe, a pale cream cotton
    'em_robe': ['#18161A', '#252226', '#353035', '#474046', '#5B5258', '#71666A', '#887C7C', '#A09290',
                '#B8AAA4', '#D0C2B8', '#E6DACC', '#F6EEE2'],
    # the girl's new clothes, a bright leaf green
    'em_leaf': ['#06120A', '#0A1E10', '#102C17', '#163C1F', '#1E4D28', '#285F31', '#33723B', '#418646',
                '#509A52', '#62AE60', '#78C270'],
    # the kilim's madder red and its indigo border
    'em_madder': ['#14060A', '#22090E', '#320D13', '#441119', '#58161E', '#6C1C23', '#822429', '#982E30',
                  '#AE3A38', '#C44A42'],
    'em_indigo': ['#06071A', '#0A0C26', '#0F1234', '#151944', '#1C2256', '#252C68', '#2F377A', '#3B448C',
                  '#4A529E'],
    # the cookies (ma'amoul), pale baked dough dusted with sugar
    'em_dough': ['#1C140E', '#2C2016', '#40301E', '#564228', '#6E5634', '#886C42', '#A28452', '#BA9C66',
                 '#D0B47E', '#E4CA98', '#F4DEB4', '#FFF0D2'],
    # the terrace's whitewashed parapet, cool in the dusk and cream by the lights
    'em_wash': ['#0E0E18', '#161622', '#1F1E2C', '#2A2836', '#363242', '#433D4C', '#524A56', '#62585E',
                '#746864', '#887A6E', '#9E8E7C', '#B4A28C', '#CAB89E'],
    # the terrace floor, terracotta in shadow
    'em_floor': ['#100A0C', '#180E10', '#221314', '#2E1918', '#3B201D', '#4A2822', '#5A3128', '#6C3B2E',
                 '#7E4634'],
})

# ---- where things are (the face and the art version share them)
HORIZON = 34          # where the sky's glow ends, behind the town
COPING = 40           # the terrace's parapet: its coping, then its face down to FLOOR - 1
FLOOR = 44
POLES = (1, 62)       # the two poles the string of lights hangs between
POLE_TOP = (24, 25)
SAG = 8.0
TABLE = (17, 39, 47)  # the table's top: x0, x1, its far edge's row
MOON_FACE = (5.2, 17.2, 3.6)      # the crescent's disc: centre and radius, low in the left column
MOON_ART = (15.4, 10.4, 4.4)      # in the art version, higher
LANTERNS = (6, 58)    # the columns the two lanterns hang at from the string


def breath(n, phase=0.0, depth=0.12):
    return lk.breath(n, depth=depth, cycles=1, phase=phase, speed_ms=SPEED)


def string_y(x):
    return lk.cord_y(x, POLES[0], POLE_TOP[0], POLES[1], POLE_TOP[1], SAG)


# ---- sky and moon (fixed colours: far off, the terrace's lights do not light them)

def haze(v):
    """The town's light on the haze low in the sky, below the rows the clock sits on."""
    for y in range(27, HORIZON + 2):
        t = min(1.0, (y - 26) / (HORIZON - 27)) ** 1.6
        for x in range(N):
            p = v.back.get(x, y)
            if p:
                v.back.put(x, y, C(mix(p[1], '#3A4A8A', 0.4 * t)))


def moon(v):
    """The new crescent, an evening old: a thin arc lit on its lower left, toward the sun gone
    down in the west at the left, its horns turned up and to the right, the rest of its disc
    just showing with earthshine, a soft halo round it."""
    mx, my, r = MOON_ART if v.art else MOON_FACE
    sx, sy = 0.85, -1.15          # the dark disc's offset: up and to the right, away from the sun
    halo = r * 2.0
    for y in range(int(my - halo) - 1, int(my + halo) + 2):
        for x in range(int(mx - halo) - 1, int(mx + halo) + 2):
            base = v.back.get(x, y)
            if base is None:
                continue
            d = math.hypot(x + 0.5 - mx, y + 0.5 - my)
            bc = base[1]
            if d < halo:
                bc = mix(bc, '#323A78', 0.35 * (1 - d / halo) ** 2)
            cov = inside = 0
            for i in range(4):
                for j in range(4):
                    px, py = x + (i + 0.5) / 4, y + (j + 0.5) / 4
                    a = math.hypot(px - mx, py - my) <= r
                    b = math.hypot(px - mx - sx, py - my - sy) <= r * 1.03
                    inside += a
                    cov += a and not b
            c = bc
            if inside >= 9:
                c = mix(bc, '#262C5C', 0.4)          # earthshine on the dark of the disc
            if cov >= 7:
                c = '#FFF8E0'
            elif cov >= 3:
                c = '#E0C890'
            v.back.put(x, y, C(c))


# ---- the town

FAR = '#1A1C46'
MID = '#15163A'
NEAR = '#10112E'
WARM = ['#FFD27A', '#F6B050', '#E8963E', '#FFE6A8']


def block(v, x0, x1, top, colour, rnd, lit=0.35, every=2, wide=1, y1=COPING - 1, rim=0.22, dim=0.0):
    """A block of houses x0..x1 from row `top` down: the edge of its flat roof catching the
    sky, and rows of windows, some lit."""
    for x in range(x0, x1 + 1):
        lk.put(v, x, top, C(mix(colour, '#4E5A96', rim)))
        for y in range(top + 1, y1 + 1):
            lk.put(v, x, y, C(colour))
    y = top + 2
    while y <= y1:
        for x in range(x0 + 1, x1 - wide + 1, every):
            if rnd.random() < lit:
                c = mix(rnd.choice(WARM), colour, dim)
                for i in range(wide):
                    lk.put(v, x + i, y, C(c if i == 0 else mix(c, colour, 0.35)))
        y += 3


def dome(v, cx, base, r, colour, rim=None):
    for y in range(int(base - r) - 1, base + 1):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x + 0.5 - cx, (y + 0.5 - base) / 1.1
            if dx * dx + dy * dy <= r * r:
                lk.put(v, x, y, C(colour))
                if rim and dx < 0 and (dx - 1) ** 2 + dy * dy > r * r:
                    lk.put(v, x, y, C(rim))
    lk.put(v, int(math.floor(cx)), int(base - r * 1.1) - 1, C(colour))


def tower(v, x, top, bottom, colour, balcony=3):
    for y in range(top, bottom + 1):
        lk.put(v, x, y, C(colour))
    lk.put(v, x - 1, top + balcony, C(colour))
    lk.put(v, x + 1, top + balcony, C(colour))
    lk.put(v, x, top + balcony - 1, C('#D8B070'))      # a lamp lit in its gallery


def city(v):
    """The town at blue hour: a far roofline of flat roofs, a small dome and a slim tower far
    off among them, nearer blocks stepping down to the terrace, windows lit warm."""
    rnd = random.Random(14)
    for x in range(N):
        top = 31 - int(1.8 * lk.noise(x // 3, 2, 5))
        lk.put(v, x, top, C(mix(FAR, '#4E5A96', 0.15)))
        for y in range(top + 1, COPING):
            lk.put(v, x, y, C(FAR))
    # far off, right of the middle: a small dome on its drum and a slim tower beside it
    for x in range(38, 44):
        for y in range(29, 32):
            lk.put(v, x, y, C(FAR))
    dome(v, 41.0, 29, 2.4, '#1E2252', rim='#323872')
    tower(v, 46, 24 if v.art else 27, 31, FAR, balcony=3)
    for x in range(1, N - 1, 2):
        if rnd.random() < 0.3:
            lk.put(v, x, 32 + rnd.randint(0, 1), C(mix(rnd.choice(WARM[:3]), FAR, 0.5)))
    x = -1
    while x < N:
        w = rnd.randint(6, 10)
        block(v, x, min(N - 1, x + w - 2), 33 + rnd.randint(0, 2), MID, rnd, lit=0.3, dim=0.35)
        x += w
    x = -3
    while x < N:
        w = rnd.randint(9, 13)
        block(v, x, min(N - 1, x + w - 2), 36 + rnd.randint(0, 1), NEAR, rnd, lit=0.45, every=4, wide=2, dim=0.12)
        x += w


# ---- the terrace

def terrace(v):
    """The parapet at the far side of the terrace, whitewashed, its coping catching the light;
    the two wooden poles; the terracotta floor; a kilim laid under the table."""
    for x in range(N):
        lk.put(v, x, COPING, M('em_wash', 5.0, 1.0))
        for y in range(COPING + 1, FLOOR):
            lk.put(v, x, y, M('em_wash', 3.4 - 0.5 * (y - COPING - 1), 0.85))
        lk.put(v, x, FLOOR - 1, M('em_wash', 1.4, 0.6))          # the shadow along its foot
    for y in range(FLOOR, N):
        for x in range(N):
            r = y - FLOOR
            joint = r % 5 == 0 or (x + 3 * (r // 5)) % 8 == 0
            lk.put(v, x, y, M('em_floor', 1.8 + (0 if joint else 0.9) + 0.4 * lk.noise(x // 8, r // 5, 3), 0.9))
    kilim(v)
    for px, top in zip(POLES, POLE_TOP):
        for y in range(top - 1, FLOOR + 2):
            lk.put(v, px, y, M('teak', 3.6 if px < 32 else 2.4, 0.8))
        lk.put(v, px, top - 2, M('brass', 4.0, 0.8))


KILIM = (7, 57, 51, 61)


def kilim(v):
    """A flat-woven rug seen from above at a slant: an indigo border with a zigzag, a madder
    field with a row of stepped diamonds in cream round gold."""
    x0, x1, y0, y1 = KILIM
    cy = (y0 + y1) / 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            border = x in (x0 + 1, x1 - 1) or y in (y0 + 1, y1 - 1)
            if edge:
                p = M('em_indigo', 2.6, 0.8)
            elif border:
                p = M('em_indigo', 4.4 if (x + y) % 2 else 3.4, 0.9)
            else:
                p = M('em_madder', 3.8, 0.9)
                u = (x - x0 - 2) % 9 - 4
                d = abs(u) + abs(y - cy) * 1.25
                if 2.5 < d < 3.7:
                    p = M('em_dough', 6.2, 0.9)
                elif d < 1.4:
                    p = M('gilt', 5.4, 0.9)
            lk.put(v, x, y, p)


# ---- the table and its things

RUNNER = (23, 33)


def table(v):
    """A low wooden table, its top seen from a little above, an indigo runner down the middle
    embroidered with gold diamonds and fringed in gold where it hangs over the front."""
    x0, x1, top = TABLE
    r0, r1 = RUNNER
    for y in range(top, top + 4):
        for x in range(x0, x1 + 1):
            p = M('teak', 6.0 + (1.0 if y == top else 0) - (0.6 if x in (x0, x1) else 0), 0.95)
            if r0 <= x <= r1:
                p = M('em_indigo', 5.6, 0.95)
                if x in (r0, r1):
                    p = M('gilt', 4.6, 0.9)
                elif (x - r0 + y - top) % 4 == 1 and y in (top + 1, top + 2) and (x - r0) % 4 in (1, 2):
                    p = M('gilt', 6.0, 0.9)
            lk.put(v, x, y, p)
    for x in range(x0, x1 + 1):
        p = M('teak', 4.4, 0.8)
        if r0 <= x <= r1:
            p = M('em_indigo', 3.2, 0.8)            # the runner hangs over the front edge
        lk.put(v, x, top + 4, p)
        lk.put(v, x, top + 5, M('teak', 2.6, 0.6) if not (r0 <= x <= r1) else M('em_indigo', 3.4, 0.7))
    for x in range(r0, r1 + 1, 2):
        lk.put(v, x, top + 6, M('gilt', 4.4, 0.8))   # its fringe
    for x in (x0 + 1, x1 - 1):
        for y in (top + 6, top + 7):
            lk.put(v, x, y, M('teak', 3.0, 0.7))
    for x in range(x0 + 2, x1 - 1):
        if not (r0 <= x <= r1):
            lk.put(v, x, top + 6, M('ink', 1.0, 0.3))      # the shadow under it on the rug


# the plate of date-filled cookies: a white plate, the cookies round and domed, dusted pale.
# P plate rim lit, p plate, q its shadow; o a cookie's lit top, O cookie, u its shadow side
PLATE = ['...oO.oOu..',
         '.oOuoOuoOu.',
         'pOOupOupOOp',
         'PpppppppppP',
         '.qqqqqqqqq.']
PLATE_AT = (17, 44)
# the brass teapot: a knob, a domed lid, a round body with its curved spout up to the right,
# a handle at the left. k knob, L lid, B body lit, b body, d dark, s spout, h handle
POT = ['....k....',
       '...LLL...',
       '..dLWLd.s',
       '.hBWbbds.',
       'h.BBbbbs.',
       'h.Bbbbbd.',
       '.hBbbbdd.',
       '..dbbdd..',
       '...ddd...']
POT_AT = (25, 39)
SPOUT = (POT_AT[0] + 8, POT_AT[1] + 1)          # the steam rises from just above the spout's tip
# glasses of tea: a gold rim, the tea, its dark foot
GLASSES = ((24, 48), (35, 48))
# the tray of little sweets: a round brass tray, sweets in rose, pistachio, gold and cream
SWEETS = ['..rAcg..',
          '.gArcAr.',
          'BcgAragB',
          'bBBBBBBd',
          '.dddddd.']
SWEETS_AT = (32, 44)


def things(v):
    legend = {'P': M('em_robe', 8.6, 1.0), 'p': M('em_robe', 7.0, 0.9), 'q': M('em_robe', 3.4, 0.8),
              'o': M('em_dough', 8.0, 1.0), 'O': M('em_dough', 6.0, 0.95), 'u': M('em_dough', 3.6, 0.85)}
    lk.sprite(v, PLATE_AT[0], PLATE_AT[1], PLATE, legend)
    legend = {'r': M('rose', 6.6, 1.0), 'c': M('em_dough', 8.6, 1.0), 'A': M('gilt', 7.2, 1.0),
              'g': M('em_leaf', 6.8, 1.0), 'a': M('rose', 4.6, 0.9),
              'B': M('brass', 5.8, 1.0), 'b': M('brass', 3.8, 0.9), 'd': M('brass', 2.2, 0.8)}
    lk.sprite(v, SWEETS_AT[0], SWEETS_AT[1], SWEETS, legend)
    legend = {'k': M('gilt', 6.4, 1.0), 'L': M('brass', 4.8, 1.0), 'B': M('brass', 5.6, 1.0),
              'W': M('gilt', 8.4, 1.0), 'b': M('brass', 3.8, 0.95), 'd': M('brass', 2.0, 0.8),
              's': M('brass', 4.8, 0.9), 'h': M('brass', 3.2, 0.8)}
    lk.sprite(v, POT_AT[0], POT_AT[1], POT, legend)
    for gx, gy in GLASSES:
        lk.put(v, gx, gy, M('gilt', 6.6, 1.0))
        lk.put(v, gx, gy + 1, C('#D0601E'))
        lk.put(v, gx, gy + 2, C('#8E3412'))


# ---- the family

# the mother, seated on a cushion at the table's left end, seen from behind and her right side:
# her rose scarf over her head and shoulders, the edge of her cheek, her teal dress, her hand on
# the table's edge. S scarf lit, s scarf, x scarf shadow; k skin; D dress lit, d dress,
# e dress shadow; c cushion lit, C cushion
MOTHER = ['....xsSs...',
          '...xsSSSs..',
          '...xsSSSSk.',
          '...xsSSSSk.',
          '...xxsSSSs.',
          '..xxssSSSs.',
          '..xxsSSSSSs',
          '.eeddDDDDDk',
          '.eeddDDDDd.',
          '.eeddDDDD..',
          '.eeddDDDD..',
          'eeeddDDDDDD',
          'eeedddddDDd',
          'CccccccccC.',
          '.CCCCCCCC..']
MOTHER_AT = (7, 38)
# the grandfather, seated at the right end facing left: grey hair and beard, a pale robe, a
# glass of tea in his hand. h hair lit, H hair, w beard, k skin, R robe lit, r robe, q robe
# shadow; g the glass
GRANDPA = ['...hhH...',
           '..hhHHH..',
           '..kkhHH..',
           '..kkHHq..',
           '..wwkq...',
           '..rRRrq..',
           '.rRRRrrq.',
           'gkRRRRrrq',
           '..RRRRrrq',
           '..RRRRrrq',
           '.RRRRRrrq',
           'RRRRRrrrq',
           'rrrrrrrqq',
           'CccccccccC',
           '.CCCCCCCC.']
GRANDPA_AT = (48, 38)
# the girl, standing at the table's right end, seen from behind and her left, facing the tray:
# dark hair in a bun, her new green dress trimmed in gold, her arm (at her side, or reaching
# out for a sweet). H hair, h hair lit, k skin, L dress lit, l dress, A trim, n shoes
GIRL = ['..HH..',
        '.hHHH.',
        'khHHHH',
        'khHHHH',
        '.hHHH.',
        '..hH..',
        '.LLLl.',
        '.LLLll',
        '.LLlll',
        '.LLlll',
        'LLLlll',
        'LLLllll',
        'AAAAAAA',
        '.s..s.',
        '.s..s.',
        '.n..n.']
GIRL_AT = (41, 39)
# her arm: at her side, then reaching out over the tray
ARM_REST = [(41, 46, 'L'), (41, 47, 'L'), (41, 48, 'L'), (41, 49, 'k')]
ARM_REACH = [(40, 45, 'L'), (39, 44, 'L'), (38, 43, 'k')]
REACH = range(6, 12)


def figures(v):
    legend = {'S': M('rose', 6.2, 1.0), 's': M('rose', 4.8, 0.9), 'x': M('rose', 3.2, 0.7),
              'k': M('em_skin', 6.2, 0.9), 'D': M('em_teal', 5.6, 1.0), 'd': M('em_teal', 4.0, 0.9),
              'e': M('em_teal', 2.6, 0.7), 'c': M('em_madder', 6.4, 1.0), 'C': M('em_madder', 4.0, 0.8)}
    lk.sprite(v, MOTHER_AT[0], MOTHER_AT[1], MOTHER, legend)
    legend = {'h': M('em_robe', 6.8, 1.0), 'H': M('em_robe', 5.0, 0.9), 'w': M('em_robe', 7.4, 1.0),
              'k': M('em_skin', 4.6, 0.9),
              'R': M('em_robe', 8.0, 1.0), 'r': M('em_robe', 6.0, 0.9), 'q': M('em_robe', 3.8, 0.7),
              'g': C('#D8742A'), 'c': M('jade', 6.0, 1.0), 'C': M('jade', 3.6, 0.8)}
    lk.sprite(v, GRANDPA_AT[0], GRANDPA_AT[1], GRANDPA, legend)


GIRL_LEGEND = {'H': ('em_skin', 1.4, 0.8), 'h': ('em_skin', 2.8, 1.0), 'k': ('em_skin', 6.0, 0.9),
               's': ('em_robe', 7.4, 0.9),
               'L': ('em_leaf', 6.0, 1.0), 'l': ('em_leaf', 4.2, 0.9), 'A': ('gilt', 6.0, 1.0),
               'n': ('ink', 2.4, 0.6)}


def girl_frames(v, n):
    """The girl, still but for her arm: at her side, then held out over the tray for frames
    6-11 (a pose held six frames, a second), then back."""
    out = []
    for k in range(n):
        f = {}
        for j, row in enumerate(GIRL):
            for i, ch in enumerate(row):
                if ch in GIRL_LEGEND:
                    x, y = GIRL_AT[0] + i, GIRL_AT[1] + j
                    f[(x, y)] = v.colour(M(*GIRL_LEGEND[ch]), x, y, k)
        for (x, y, ch) in (ARM_REACH if k in REACH else ARM_REST):
            f[(x, y)] = v.colour(M(*GIRL_LEGEND[ch]), x, y, k)
        out.append(f)
    return out


# ---- the string of lights and the lanterns

# bulbs: (full, resting) warm white, gold, coral and mint, in turn along the string
BULBS = [('#FFF2C8', '#D8AE6A'), ('#FFC66A', '#C88438'), ('#FF9C8C', '#C05C50'), ('#C8F8AC', '#78A866')]


def string(v):
    """The string itself, dark, sagging between the poles."""
    for (x, y) in lk.cord(POLES[0], POLE_TOP[0], POLES[1], POLE_TOP[1], SAG):
        lk.put(v, x, y, M('ink', 5.0, 0.6))


def bulb_places():
    out = []
    for x in range(POLES[0] + 2, POLES[1] - 1, 3):
        y = int(round(string_y(x))) + 1
        if any(abs(x - lx) < 3 for lx in LANTERNS) or lk.near_calm(x, y):
            continue
        out.append((x, y))
    return out


def bulb_frames(v, n):
    """Each bulb breathes once a loop between a warm glow and full, at its own point in the
    breath (golden-ratio phases), so they never brighten together."""
    out = [dict() for _ in range(n)]
    for i, (bx, by) in enumerate(bulb_places()):
        hi, lo = BULBS[i % len(BULBS)]
        ph = (i * 0.618) % 1.0
        for k in range(n):
            t = 0.5 + 0.5 * math.sin(2 * math.pi * (k / n + ph))
            out[k][(bx, by)] = mix(lo, hi, t)
    return out


# a lantern of coloured glass in a pierced brass frame: a ring, a domed cap, the glass panes
# between brass ribs, a base and a drop. r ring, c cap lit, C cap, b rib, 1 the front pane,
# 2 the side panes, 3 the panes' lower half, t tip
FANOUS = ['..r..',
          '.cC..',
          'cCCCC',
          'b212b',
          'b212b',
          'b313b',
          'cbbbC',
          '.cCC.',
          '..t..']
GLASS_COLOURS = [  # (front pane, side pane, lower panes): one lantern ruby, the other emerald
    ('#FFE6A0', '#E8483C', '#B03030'),
    ('#FFEBB0', '#4CC678', '#2E9A5A'),
]
LANTERN_CORD = 2


def lantern_frames(v, n):
    """The two lanterns hanging from the string on short cords, each swaying a pixel each way
    once a loop (the right one half a loop behind the left), their glass breathing once a
    loop."""
    out = [dict() for _ in range(n)]
    for li, lx in enumerate(LANTERNS):
        top = int(round(string_y(lx))) + 1
        ph = 0.5 * li
        fl = breath(n, phase=0.25 + ph, depth=1.0)
        for k in range(n):
            dx = int(math.floor(1.0 * math.sin(2 * math.pi * (k / n + ph)) + 0.5))
            lift = fl(k) - 1.0          # -1 .. +1
            f = out[k]
            for i in range(LANTERN_CORD):
                f[(lx, top + i)] = lk.ramp_colour('ink', 4)
            y0 = top + LANTERN_CORD
            front, side, low = GLASS_COLOURS[li]
            for j, row in enumerate(FANOUS):
                for i, ch in enumerate(row):
                    if ch == '.':
                        continue
                    x, y = lx - 2 + i + dx, y0 + j
                    if ch in '123':
                        c = {'1': front, '2': side, '3': low}[ch]
                        c = mix(c, '#2A1408', 0.14 * (1 - lift))
                    elif ch == 'r':
                        c = lk.ramp_colour('brass', 3)
                    elif ch == 't':
                        c = lk.ramp_colour('brass', 4)
                    else:
                        step = {'c': 6.2, 'C': 4.0, 'b': 4.6}[ch] + (0.6 if i < 2 else 0)
                        c = lk.ramp_colour('brass', step)      # the metal keeps still; the glass breathes
                    f[(x, y)] = c
    return out


def lantern_centres():
    return [(lx, int(round(string_y(lx))) + 1 + LANTERN_CORD + 4) for lx in LANTERNS]


# ---- steam off the teapot's spout

def steam(v, n):
    """Two puffs a loop curling up off the spout, rising a row each three frames, palest a
    little above the spout and thinning out as they rise. Each pixel on the path is passed by
    a puff every nine frames (1.5 s) and holds it three frames or more, so nothing goes on and
    off quickly."""
    out = [dict() for _ in range(n)]
    period = 9                # frames between puffs
    rate = 3                  # frames a puff takes to rise a row
    height = 7
    x0, y0 = SPOUT
    for k in range(n):
        for hh in range(1, height + 1):
            u = (k / rate - hh) % (period / rate)       # where along this row's pass the puff is
            if u >= 1.67:
                continue
            fx = x0 + 0.7 * math.sin(hh * 0.95 + 0.3) + 0.2 * hh
            x = int(round(fx))
            y = y0 - hh
            t = hh / height
            alpha = 0.5 if t < 0.2 else 0.62 if t < 0.6 else 0.42 if t < 0.85 else 0.3
            p = v.base.get(x, y) or v.back.get(x, y)
            under = v.colour(p, x, y, k) if p else '#141538'
            out[k][(x, y)] = mix(under, '#F4EEE6', round(alpha * 8) / 8)
    return out


def paint(v):
    n = v.n
    stops = lk.night_sky(horizon=HORIZON)
    lk.sky(v, stops, glow_at=(0, HORIZON + 2, 30, '#C8664E'), stars=14 if v.art else 5, star_y=27, seed=11)
    haze(v)
    moon(v)
    city(v)
    terrace(v)
    string(v)
    table(v)
    things(v)
    figures(v)

    # the light: the string's bulbs a steady warm wash along the terrace; each lantern
    # breathing once a loop with its glass; a little more over the table
    for x in range(POLES[0] + 6, POLES[1] - 3, 9):
        lk.Light(x, string_y(x) + 5, 15, 1.1, None, tint=0.3, colour=lk.WINDOW_TINT).apply(v)
    for li, (cx, cy) in enumerate(lantern_centres()):
        lk.Light(cx, cy, 18, 1.6, breath(n, phase=0.25 + 0.5 * li, depth=0.1), tint=0.5,
                 colour=lk.CANDLE_TINT, box=(cx - 3, cy - 7, cx + 3, cy + 5)).apply(v)
    lk.Light(31, 44, 13, 0.9, None, tint=0.3, colour=lk.CANDLE_TINT).apply(v)

    v.anim('girl', girl_frames(v, n), lit=False)
    v.anim('steam', steam(v, n), lit=False)
    v.anim('lanterns', lantern_frames(v, n), lit=False)
    v.anim('bulbs', bulb_frames(v, n), role='light', lit=False)


def keys(frames=(0, 4, 8, 13)):
    """8x zooms of the key moments, face and art (the girl reaching at 8), each with the
    picture at 1x and 2x, and the story: the table, the family and the steam every third
    frame."""
    import json
    import pathlib
    import numpy as np
    from PIL import Image
    from lib import render_frames
    for name, rel in (('zoom-keys.png', 'scene.json'), ('zoom-art-keys.png', 'art/scene.json')):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, rel)).read_text())
        fr = render_frames(sc)
        ims = [Image.fromarray(np.asarray(fr[k]).astype('uint8')).resize((512, 512), Image.NEAREST) for k in frames]
        sheet = Image.new('RGB', (520 * len(ims) - 8, 512), (40, 40, 40))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * 520, 0))
        sheet.save(os.path.join(lk.DESIGNS, SLUG, name))
        im1 = Image.fromarray(np.asarray(fr[frames[2]]).astype('uint8'))
        one = Image.new('RGB', (64 + 16 + 128, 128), (40, 40, 40))
        one.paste(im1, (0, 0))
        one.paste(im1.resize((128, 128), Image.NEAREST), (80, 0))
        one.save(os.path.join(lk.DESIGNS, SLUG, name.replace('keys', '1x2x')))
    from night_kit import crop_sheet
    crop_sheet(SLUG, (4, 22, 60, 63), range(0, FRAMES, 3), scale=8, name='zoom-story.png')


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    keys()
