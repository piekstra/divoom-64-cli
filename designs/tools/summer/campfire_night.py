"""campfire-night: Campfire Night, the fourth of Summer Begins and its one quiet picture. Deep night by a still lake:
a father and his daughter sit on logs on either side of a generous fire in a ring of stones, a marshmallow on a stick
each. Behind them an orange tent glows from the lantern inside it, pines stand along the far shore, and the sky is full
of stars.

The story, once a loop: the marshmallows turn from white to gold. A shooting star draws a long soft line; the girl
points, they both look up, and her forgotten stick sinks until the marshmallow catches a small flame. Her father sees
it, she lifts the stick and blows it out with puffed cheeks, and they laugh. They eat what they have toasted and each
puts a fresh white marshmallow on the stick, so the loop joins as it began.

The art version has the whole sky, with the Milky Way across it and the star below that, and a tall tent. On the face
the sky behind the clock is bare, the tent is low, and the star falls down the right-hand side. The fire, the glow and
the people change on even frames only. The firelight swells by moving the edges between near tones a little way."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import summer_kit as sk  # noqa: E402
from summer_kit import N, mix, noise, tone  # noqa: E402

SLUG = 'campfire-night'
META = {"title": "Campfire Night", "category": "seasons",
        "description": "Marshmallows toast at a lakeside campfire by a glowing tent. A shooting star passes, and one "
                       "catches fire while nobody looks. #camping #summer #pixelart"}

# ---- when things happen (frames, all even)
STAR, POINT, LOOK, CATCH, SEEN, GASP, LIFT, BLOW, OUT, LAUGH, EAT, CHEW, LOAD, REST = \
    8, 10, 12, 16, 20, 22, 24, 26, 28, 30, 36, 38, 42, 46
FADED = 22                                                  # the star's line has gone

EYE = '#1E0C20'
INK = '#1C0E2A'
FIRE = (33, 59)                                             # the middle of the fire's foot
NIGHT = [(0, '#080B2A'), (14, '#0C1236'), (27, '#142047'), (38, '#26386A'), (63, '#26386A')]
STICK = '#B98A58'
WHITE = '#FFFDF2'

TOASTED = ['#FFFDF2', '#FFF0CC', '#FBDCA0', '#F0BC6C', '#DC9844']   # a marshmallow's tones
CHARRED = '#7C4A34'


class Plan:
    """Where things stand in each version."""

    def __init__(self, art):
        self.art = art
        self.pines = 33 if art else 37                      # the far shore
        self.shore = 44
        self.tent = (14, 19, 45) if art else (13, 27, 45)   # its peak, and its lowest row
        self.wide = 14 if art else 12                   # half its width at the ground
        self.star = ((62, 11), (33, 22)) if art else ((63, 2), (56, 27))


PLANS = {art: Plan(art) for art in (False, True)}


# ---- the sky and the lake

def milky(x, y):
    """How bright the Milky Way is at a pixel, 0 to 1: a soft low arch high over the tent and the lake."""
    mid = 13 - 10 * math.sin(min(1.0, (x + 4) / 66) * math.pi / 2) + 1.2 * math.sin(x / 5)
    wide = 5.4 + 1.1 * math.sin(x / 7 + 1)
    v = max(0.0, 1 - abs(y - mid) / wide)
    rift = max(0.0, 1 - abs(y - mid - 1.2 - .6 * math.sin(x / 4)) / 1.3) if 8 < x < 58 else 0
    return max(0.0, v - .45 * rift)


ART_STARS = [(4, 3, 1), (12, 1, 0), (3, 23, 0), (27, 18, 1), (36, 15, 0), (57, 19, 0), (24, 23, 0), (6, 30, 0),
             (46, 24, 0), (61, 25, 1), (32, 27, 0), (47, 13, 0), (62, 1, 0), (20, 16, 0), (53, 27, 0)]
FACE_STARS = [(3, 4, 1), (8, 9, 0), (2, 15, 0), (7, 21, 1), (4, 28, 0), (57, 4, 0), (62, 21, 1), (55, 13, 0),
              (63, 13, 0), (36, 28, 0), (45, 30, 1), (25, 27, 0), (62, 31, 0)]
DUST = [(2, 13), (6, 10), (9, 13), (13, 8), (17, 11), (21, 6), (25, 9), (29, 4), (33, 8), (36, 3), (40, 6), (44, 2),
        (48, 5), (53, 3), (58, 6), (24, 4), (38, 9), (50, 8)]


def pine(x, foot, h):
    """A far pine in one dark tone, its edge stepped."""
    out = []
    for j in range(h):
        half = 0 if j < 2 else min(3, (j + 1) // 3 + (1 if j % 3 == 1 else 0))
        out += [(x + i, foot - h + 1 + j) for i in range(-half, half + 1)]
    return out


def backdrop(plan):
    f = sk.ground(NIGHT)
    if plan.art:
        for y in range(34):
            for x in range(N):
                v = milky(x, y)
                step = 0 if v < .12 else 1 if v < .34 else 2 if v < .58 else 3 if v < .8 else 4
                f[(x, y)] = mix(f[(x, y)], '#6F8FC4' if step < 3 else '#B4A4DC', (0, .14, .30, .44, .56)[step])
        for x, y in DUST:
            f[(x, y)] = '#C8D4F4' if (x + y) % 3 else '#FFF4E0'
    for x, y, big in ART_STARS if plan.art else FACE_STARS:
        f[(x, y)] = '#FFF8E0' if big else '#8FA4D8'
    p, s = plan.pines, plan.shore
    hill = {}
    for x in range(N):                                      # a low far ridge behind the pines
        for y in range(round(p - 4 - 1.5 * math.sin(x / 9 + 2)), p + 1):
            hill[(x, y)] = '#1B2B58'
    sk.lay(f, hill)
    trees = {}
    for i, x in enumerate(range(0, N + 2, 4)):
        h = (7, 10, 6, 8, 11, 7, 9, 6)[i % 8] - (0 if plan.art else 2)
        trees.update({q: '#0C1B34' for q in pine(x + (i * 7) % 3 - 1, p, h)})
    for x in range(N):
        trees[(x, p)] = trees[(x, p - 1)] = '#0C1B34'
    sk.lay(f, trees)
    for y in range(p + 1, s + 2):                           # still water, with the pines upside down in it
        for x in range(N):
            deep = (x, 2 * p + 1 - y + (y - p) // 3) in trees
            f[(x, y)] = '#142648' if deep else '#20386C' if y < s - 2 else '#27437A'
    for x0, y, w in ((47, p + 4, 6), (57, p + 7, 7), (40, s - 1, 5), (30, p + 3, 4), (60, p + 2, 4), (52, s, 6)):
        for x in range(x0, x0 + w):
            f[(x, y)] = '#4464A0'
    return f


def reflection(k, plan):
    """The fire's light on the lake: short level strokes behind it, which shift a pixel slowly."""
    out = {}
    for i, y in enumerate(range(plan.pines + 2, plan.shore + 1, 2)):
        half = 4 + (i * 2) % 3 + i
        at = FIRE[0] + 1 + (1 if (k // 8 + i) % 3 == 0 else 0)
        for x in range(at - half, at + half + 1):
            d = abs(x - at)
            out[(x, y)] = '#D07C44' if d < half - 4 else '#94544C' if d < half - 1 else '#543C60'
    return out


# ---- firelight

def blaze(k):
    """How strongly the fire shines, -1 to 1: one slow breath in 24 frames and a slower one over the loop."""
    u = 2 * math.pi * k / 48
    return .65 * math.sin(2 * u) + .35 * math.sin(u + 1)


GROUND = ['#1B1B34', '#2B2138', '#43293C', '#633638', '#884838', '#B0633A', '#D6873F']
EDGES = [42, 33, 25.5, 19, 13.5, 9.5]


def ground_tone(x, y, k):
    d = math.hypot(x - FIRE[0], (y - FIRE[1]) * 2.3)
    d += 2.2 * math.sin(x * .55 + y * 1.3) * .6 - 1.0 * blaze(k)
    return GROUND[sum(d < e for e in EDGES)]


def shore(k, plan):
    """The near bank, with tufts and pebbles that keep their place."""
    out = {}
    for x in range(N):
        top = plan.shore + round(.8 * math.sin(x / 8 + .5))
        for y in range(top, N):
            c = ground_tone(x, y, k)
            if y == top:
                c = mix(c, '#101C3C', .45)
            elif noise(x, y, 7) > .955 and y > 46:
                c = mix(c, '#FFC880', .16)
            elif noise(x, y, 9) > .95:
                c = mix(c, '#140C24', .28)
            out[(x, y)] = c
    return out


def flame(k):
    """One big flame with a shoulder on each side, in four nested tones round a steady core."""
    u = 2 * math.pi * k / 48
    fx, fy = FIRE
    out = {}
    tongues = [(0, 20 + 1.2 * math.sin(4 * u) + .7 * math.sin(3 * u + 2), 6.2, -1.3 + 1.2 * math.sin(3 * u + .6)),
               (-5.2, 11.5 + 1.5 * math.sin(3 * u + 1), 2.6, 1 + .6 * math.sin(2 * u)),
               (5, 13.5 + 1.5 * math.sin(4 * u + 3), 2.8, -1 + .6 * math.sin(3 * u + 2))]
    for c, size, wide, only in (('#DC4A20', 1, 1, 3), ('#F67E24', .82, .8, 3), ('#FFB83C', .62, .58, 1),
                                ('#FFE88C', .42, .38, 1), ('#FFFBDC', .24, .22, 1)):
        for cx, h, w, lean in tongues[:only]:
            if size < .62:                                  # the heart of the fire keeps still
                h, lean = 20, 0
            for j in range(int(h * size) + 1):
                t = j / (h * size)
                half = w * wide * (.8 + .8 * t if t < .25 else math.cos((t - .25) / .75 * math.pi / 2) ** 1.25)
                mid = fx + cx + lean * math.sin(t * 4.4) * (t + .3)
                for x in range(math.ceil(mid - half), math.floor(mid + half) + 1):
                    out[(x, fy - 1 - j)] = c
    return out


def hearth(k):
    """The fire in its ring: far stones, two short logs laid side by side, the flame, near stones."""
    fx, fy = FIRE
    out = {}

    def stone(x, y, w, h, lit):
        px = {}
        for j in range(h):
            for i in range(w):
                if (i in (0, w - 1)) and (j in (0, h - 1)) and w > 2:
                    continue
                px[(x + i, y + j)] = ('#E8B088' if lit else '#A87C78') if j == 0 else '#8C6A78' if j < h - 1 else '#54425C'
        return sk.outlined(px, INK)
    for x in (fx - 11, fx + 8):
        out.update(stone(x, fy - 3, 4, 3, True))
    logs = {}
    for x0, x1, y0 in ((fx - 7, fx + 7, fy - 2), (fx - 5, fx + 5, fy - 4)):
        for x in range(x0, x1 + 1):
            for j in range(3):
                logs[(x, y0 + j)] = '#B4602C' if j == 0 else '#7C3C2C' if j == 1 else '#4C2430'
        for x in (x0, x1):
            logs.update({(x, y0): '#F0B468', (x, y0 + 1): '#D08C4C'})
    out.update(sk.outlined(logs, INK))
    body = flame(k)
    out.update({q: c for q, c in body.items() if q[1] < fy - 3 or (c not in ('#DC4A20',) and q[1] < fy - 1)})
    for i, (x, w) in enumerate(((fx - 10, 4), (fx - 5, 5), (fx + 1, 4), (fx + 6, 5))):
        out.update(stone(x, fy + (0 if i in (0, 3) else 1), w, 3, i in (1, 2)))
    return out


SPARKS = [(-1, 0, -1), (3, 10, 0), (0, 20, 1), (4, 28, 1), (-4, 36, 0)]    # column, first frame, drift


def sparks(k):
    """Sparks climb a row every two frames and cool; none passes over a pixel twice."""
    out = {}
    for dx, first, drift in SPARKS:
        i = ((k - first) % 48) // 2
        if i < 8:
            y = FIRE[1] - 24 - i
            if y >= 28:
                out[(FIRE[0] + dx + drift * (i // 3), y)] = ('#FFD070', '#FFB050', '#F08840', '#B85C48')[i // 2]
    return out


# ---- the tent

def tent(plan):
    """A tent seen from the front: a plain triangle of canvas lit from inside, its way in cut in one curve and the
    loose flap folded back beside it, a lantern hanging within."""
    px, py, base = plan.tent
    h, wide = base - py, plan.wide
    out = {}
    lamp = (px - 1, py + round(h * .56))
    for y in range(py, base + 1):
        t = (y - py) / h
        half = 1 + t * (wide - 1)
        for x in range(math.ceil(px - half), math.floor(px + half) + 1):
            d = math.hypot(x - lamp[0], (y - lamp[1]) * .8) / h
            c = '#FF9C38' if d < .34 else '#F07C2C' if d < .50 else '#D65C28' if d < .70 else '#B84A2C'
            if x > px + half - 1.6:                         # the fire lights the edge on its side
                c = '#FFC070'
            out[(x, y)] = c
    top = py + round(h * .30)
    for y in range(top, base + 1):
        t = (y - top) / (base - top)
        x0, x1 = round(px - 1 - t * wide * .42), round(px + t ** .55 * wide * .34)
        for x in range(x0, x1 + 1):
            d = math.hypot(x - lamp[0], y - lamp[1]) / h
            out[(x, y)] = '#FFE08C' if d < .17 else '#FFC75C' if d < .30 else '#F8A640'
        out[(x1 + 1, y)] = '#A8402C'                        # the folded flap
        if t > .2 and plan.art:
            out[(x1 + 2, y)] = '#FFB458'
        if t > .6 and plan.art:
            out[(x1 + 3, y)] = '#FFB458'
    out.update(sk.rect(lamp[0] - 1, lamp[1] - 1, lamp[0] + 1, lamp[1] + (2 if plan.art else 1), '#FFFBDC'))
    return sk.outlined(out, '#32142C')


# ---- the people, drawn facing right with the fire before them

def look(skin, hair, top, cover, legs, shoe, rows):
    return {'skin': skin, 'hair': hair, 'top': top, 'cover': cover, 'legs': legs, 'shoe': shoe, 'rows': rows}


# h, H, d: hair, its light, its shade; f: skin; b: a ribbon
PEOPLE = {
    'girl': look('su_skin_c', 'su_hair_black', 'su_yellow', 'su_violet', 'su_blue', '#F0604C',
                 {'level': ['..hhhHHh..',
                            '.hhhhhHHh.',
                            'dhhhhhhhHh',
                            'dhhhffffhh',
                            'dhhffffffh',
                            'dhffffffff',
                            'dhffffffff',
                            '.dffffffff',
                            '.dffffffff',
                            '...ffffff.'],
                  'up': ['..hhHHhh..',
                         '.hhhhhhhh.',
                         'dhhhffffh.',
                         'dhhfffffff',
                         'dhffffffff',
                         'dhffffffff',
                         'dhffffffff',
                         'dhffffffff',
                         '.ddfffffff',
                         '..ddffff..']}),
    'father': look('su_skin_c', 'su_hair_brown', 'su_mint', 'su_coral', 'su_stone', '#8C5838',
                   {'level': ['..hhhhHHh.',
                              '.hhhhhhHHh',
                              'dhhhhhhhhh',
                              'dhhffffffh',
                              'dhffffffff',
                              'dhffffffff',
                              '.fffffffff',
                              '.dffffffff',
                              '.ddffffffd',
                              '..ddffffdd',
                              '...ddddd..'],
                    'up': ['..hhhHHh..',
                           '.hhhhhhHh.',
                           'dhhhfffffh',
                           'dhhfffffff',
                           'dhffffffff',
                           '.fffffffff',
                           '.fffffffff',
                           '.dffffffff',
                           '.ddffffffd',
                           '..ddffffdd',
                           '...ddddd..']}),
}


def face(mood):
    """{(column, row): e, c, m or t} on a head turned to the right: two eyes 2 high, a cheek, a mouth."""
    up = -1 if mood == 'up' else 0
    d = {(x, y + up): 'e' for x in (4, 7) for y in (4, 5)}
    d[(2, 7 + up)] = d[(9, 7 + up)] = 'c'
    if mood == 'smile':
        d.update({(4, 7): 'm', (7, 7): 'm', (5, 8): 'm', (6, 8): 'm'})
    elif mood == 'up':
        d.update({(5, 6): 'm', (6, 6): 'm', (5, 7): 'm', (6, 7): 'm'})
    elif mood == 'laugh':
        d.update({(x, 7): 'm' for x in (4, 5, 6, 7)})
        d.update({(5, 8): 't', (6, 8): 't'})
    elif mood == 'gasp':
        d.update({(x, y): 'm' for x in (5, 6) for y in (7, 8)})
    elif mood == 'puff':                                    # round cheeks and small lips
        d.update({(x, y): 'c' for x in (2, 3, 9, 10) for y in (7, 8)})
        d.update({(10, 6): 'f', (1, 7): 'f', (1, 8): 'f', (6, 8): 'm', (7, 8): 'm', (9, 6): 'f'})
    elif mood == 'chew':
        d.update({(8, 7): 'c', (8, 8): 'c', (9, 8): 'c', (5, 8): 'm', (6, 8): 'm', (4, 7): 'm'})
    return d


def marshmallow(x, y, stage, turn=0):
    """A marshmallow 5 by 4, its middle at (x, y); the side by the fire toasts first."""
    ahead, behind = TOASTED[min(4, stage + (stage > 0))], TOASTED[stage]
    px = {}
    for j in range(4):
        for i in range(5):
            if i in (0, 4) and j in (0, 3):
                continue
            px[(x - 2 + i, y - 2 + j)] = ahead if i > 2 - turn else behind
    for i in (1, 2, 3):
        px[(x - 2 + i, y + 1)] = mix(px[(x - 2 + i, y + 1)], '#B46C54', .28)
    return px


def person(who, mood, hand, tip, lit, food=None, free=None):
    """A seated figure round (0, 0), under the feet. hand: the hand on the stick; tip: the stick's end;
    food: pixels on the stick; free: where the other hand is; lit: 0 or 1, the firelight on the near edge.
    Returns (pixels, worth)."""
    g, big = PEOPLE[who], who == 'father'
    skin = tone(g['skin'], 7.2)
    t = [tone(g['top'], s) for s in (3.2, 5, 6.6)]
    cov = [tone(g['cover'], s) for s in (2.6, 4.2, 5.6)]
    leg = [tone(g['legs'], s) for s in (2.2, 3.4, 4.6)]
    hip, top, w = (-7, -16, 5) if big else (-6, -12, 4)
    fig = {}
    knee = 6 if big else 5
    for dx, shade in ((-3, 0), (0, 1)):                     # the far leg, then the near one
        fig.update(sk.thick([(-1 + dx, hip + 1), (knee + dx, hip + 2), (knee + dx, -2)], leg[shade], 2.4))
        x = knee + dx
        fig.update({(x + i, y): g['shoe'] if y else mix(g['shoe'], INK, .45) for i in (-1, 0, 1, 2) for y in (-1, 0)
                    if (i, y) != (2, -1)})
    for x in range(-1, knee):
        fig[(x, hip)] = leg[2]
    for y in range(top, hip + 3):                           # the jumper
        half = w - (1 if y == top else 0)
        for x in range(-half, half):
            fig[(x, y)] = t[2] if x >= half - 2 else t[1] if x > -1 else t[0]
    for y in range(top + (1 if big else 0), 1 + hip + (5 if big else 4)):   # a blanket round the back
        j = y - top
        out = w + 1 + min(2, j // 3)
        for x in range(-out, -w + 2 + (1 if j < 3 else 0)):
            fig[(x, y)] = cov[0] if x < -out + 2 else cov[2] if (y - top) % 5 == 3 else cov[1]
    if big:                                                 # and over the father's lap
        for x in range(-3, knee + 1):
            for y in range(hip - 1 + (x > knee - 1), hip + 4):
                fig[(x, y)] = cov[2] if y == hip - 1 or (x + 3) % 5 == 4 else cov[1] if y < hip + 3 else cov[0]
    fig = {(round(x), round(y)): c for (x, y), c in fig.items()}
    body = sk.outlined(fig, INK)

    rows = g['rows']['up' if mood == 'up' else 'level']
    pal = {'h': tone(g['hair'], 3.2), 'H': tone(g['hair'], 6.4), 'd': tone(g['hair'], 2), 'f': skin, 'e': EYE,
           'c': mix(skin, '#F0505C', .42), 'm': '#8C2434', 't': '#FF8C88', 'b': '#FF7CA8'}
    x0, y0 = -5, top - len(rows) + 1
    hd = sk.sprite(rows, pal, x0, y0)
    marks = {}
    if who == 'girl':                                       # a bunch of hair behind, tied with pink
        hd.update({(x0 - 1 - i, y0 + j): pal['h' if i < 1 else 'd'] for j, n in ((4, 1), (5, 2), (6, 3), (7, 3), (8, 2))
                   for i in range(n)})
        hd[(x0 - 1, y0 + 4)] = hd[(x0 - 1, y0 + 5)] = pal['b']
    hd = {q: mix(c, '#2A1440', .26) if q[0] < x0 + 3 and c == skin else c for q, c in hd.items()}
    warm = sk.rim(hd, '#FFD890', (1, 0), .62 if lit else .44)
    hd = sk.rim({q: warm[q] if q[0] > x0 + 2 else c for q, c in hd.items()}, '#FFB060', (0, -1), .12)
    for (i, j), ch in face(mood).items():
        hd[(x0 + i, y0 + j)] = pal[ch]
        marks[(x0 + i, y0 + j)] = sk.EYES if ch in 'em' else sk.HEAD
    worth = {q: marks.get(q, sk.HEAD) for q in hd}
    body.update(sk.outlined(hd, INK))

    sx, sy = w - 2, top + 3
    layers = []
    if free:                                                # the other arm, when it does something
        far = sk.thick([(sx - 1, sy), free], t[1], 2.6)
        far = {(round(x), round(y)): c for (x, y), c in far.items()}
        far.update({q: skin for q in sk.disc(round(free[0]), round(free[1]), 2)})
        if mood == 'up':                                    # a pointing finger
            far.update({(free[0] + 1, free[1] - 1): skin, (free[0] + 2, free[1] - 2): skin})
        layers.append(far)
    near = sk.thick([(sx - 2, sy + 1), (sx + 1, max(sy + 3, hand[1])), hand], t[2], 2.6)
    near = {(round(x), round(y)): c for (x, y), c in near.items()}
    stick = {q: STICK for q in sk.line(hand[0] - 1, hand[1] + 1, *tip)}
    grip = {q: skin for q in sk.disc(hand[0], hand[1] - 1, 2)}
    for arm in (*layers, near):                             # over the jumper an arm's edge is the jumper's shade
        body.update({q: c if q in arm else t[0] if q in fig else INK for q, c in sk.outlined(arm, INK).items()
                     if q in arm or q not in hd})
    body.update(stick)
    if food:
        body.update(sk.outlined(food, INK))
    body.update(grip)
    for q in body:
        worth.setdefault(q, sk.BODY)
    return body, worth


BURN = [['.o.', 'oyo', 'yyy'],
        ['..o..', '.oo..', '.oyo.', 'oyyyo', 'oywyo'],
        ['..o..', '..oo.', '.ooo.', 'ooyoo', 'oyyyo', 'oywyo']]
BURNS = {'o': '#F67E24', 'y': '#FFD060', 'w': '#FFFBDC'}


def toast_stage(k):
    return sk.at_frame([(0, 0), (4, 1), (8, 2), (14, 3), (20, 4)], k) if k < LOAD else 0


def girl(k):
    lit = blaze(k) > 0
    stage = min(3, toast_stage(k))
    hand, tip, mood, free, food, extra = (7, -8), (14, -13), 'smile', None, True, {}
    if POINT <= k < SEEN + 2:                               # she points, and the stick sinks into the heat
        mood, free = 'up', (11, -17)
        hand, tip = (7, -7), (14, -10) if k < CATCH - 2 else (15, -8)
    elif GASP <= k < LIFT:
        mood, hand, tip = 'gasp', (7, -7), (15, -8)
    elif LIFT <= k < OUT + 2:
        mood, hand, tip = 'puff' if k >= BLOW else 'gasp', (7, -8), (13, -11)
    elif LAUGH <= k < EAT:
        mood, hand, tip = 'laugh', (7, -8), (13, -13)
    elif EAT <= k < CHEW:
        mood, hand, tip = 'laugh', (8, -9), (8, -14)
    elif CHEW <= k < LOAD:
        mood, food, tip = 'chew', False, (14, -13)
    elif LOAD <= k < REST:                                  # a fresh one goes on, with the other hand
        tip = (14, -12)
        if k < LOAD + 2:
            hand, free = (7, -7), (10, -12)
    px = {}
    if food:
        px = marshmallow(*tip, stage)
        if CATCH <= k:
            if k < LOAD:                                    # scorched on top, gold below
                px.update({q: CHARRED if q[1] < tip[1] - 1 and k >= SEEN else '#B4703C' for q in px
                           if q[1] < tip[1] - (k < SEEN)})
        if CATCH <= k < OUT:
            n = 0 if k < CATCH + 2 or k >= OUT - 2 else 1 if k < GASP else 2
            rows = BURN[n]
            extra = sk.sprite(rows, BURNS, tip[0] - len(rows[0]) // 2, tip[1] - 1 - len(rows))
    body, worth = person('girl', mood, hand, tip, lit, px, free)
    body.update(extra)
    if BLOW <= k < OUT + 2:                                 # her breath
        for i, q in enumerate(((7, -14), (9, -13))):
            if k < OUT and q not in extra:
                body[q] = '#C8D8F0'
    if OUT <= k < OUT + 6:                                  # a curl of smoke rises from it
        j = (k - OUT) // 2
        for i in range(3):
            body[(tip[0] + (i + j) % 2, tip[1] - 5 - i - 2 * j)] = ('#8C88A8', '#6C6C94', '#484E7C')[j]
    return body, worth


def father(k):
    lit = blaze(k) > 0
    stage = toast_stage(k)
    hand, tip, mood, free, food = (8, -11), (13, -14), 'smile', None, True
    if LOOK <= k < SEEN:
        mood = 'up'
    elif SEEN <= k < OUT + 2:
        mood = 'gasp'
    elif LAUGH <= k < EAT:
        mood = 'laugh'
    elif EAT <= k < CHEW:
        mood, hand, tip = 'laugh', (9, -13), (8, -18)
    elif CHEW <= k < LOAD:
        mood, food = 'chew', False
    elif LOAD <= k < LOAD + 2:
        hand, free = (8, -9), (9, -14)
    px = marshmallow(*tip, stage) if food else None
    return person('father', mood, hand, tip, lit, px, free)


def seat(x0, x1, y, end):
    """A short thick log to sit on; end: the side its sawn end is on, towards the fire."""
    out = {}
    for x in range(x0, x1 + 1):
        for j in range(5):
            near = abs((x1 if end > 0 else x0) - x) < 5
            out[(x, y + j)] = (('#A06840' if near else '#6C4440'), ('#7C4838' if near else '#543440'), '#48303C',
                               '#3C2638', '#2C1C34')[j]
    ex = x1 if end > 0 else x0
    for q in sk.disc(ex, y + 2, 5):                         # the sawn end, with one ring
        out[q] = '#E0A868'
    for q in sk.disc(ex, y + 2, 3):
        out[q] = '#C08448'
    out[(ex, y + 2)] = '#E0A868'
    return sk.outlined(out, INK)


# ---- a frame

BACK = {}


def shooting_star(k, plan):
    """One long soft line, drawn in three steps, which then fades from its tail."""
    if not STAR <= k < FADED:
        return {}
    pts = sk.line(*plan.star[0], *plan.star[1])
    n, i = len(pts), (k - STAR) // 2
    reach = (.4, .75, 1, 1, 1, 1, 1)[i]
    out = {}
    for j, q in enumerate(pts[:int(n * reach)]):
        t = (j + 1) / n                                     # 1 at the head
        v = max(0, min(1, .3 + t * t * 1.0) * (1, 1, 1, .9, .6, .36, .18)[i])
        out[q] = (mix('#A8C4FF', '#FFF8E0', t), v)
    if i < 4 and out:                                       # its bright head, two pixels high
        x, y = list(out)[-1]
        out[(x, y - 1)] = out[(x, y)] = ('#FFFDF2', (1, 1, 1, .8)[i])
    return out


def frame(k, art):
    k = k // 2 * 2
    plan = PLANS[art]
    if art not in BACK:
        BACK[art] = backdrop(plan)
    f, worth = dict(BACK[art]), {}
    for q, (c, v) in shooting_star(k, plan).items():
        f[q] = mix(f[q], c, v)
    sk.lay(f, reflection(k, plan), shore(k, plan), tent(plan), seat(0, 18, 56, 1), seat(47, 64, 55, -1))
    sk.lay(f, hearth(k), sparks(k))
    (g, gw), (d, dw) = girl(k), father(k)
    gx, dx, foot = 9, 56, 61
    sk.lay(f, sk.moved(g, gx, foot))
    worth.update({(x + gx, y + foot): w for (x, y), w in gw.items()})
    sk.lay(f, {(dx - x, y + foot): c for (x, y), c in d.items()})
    worth.update({(dx - x, y + foot): w for (x, y), w in dw.items()})
    return f, worth


KEEP = {INK, EYE, WHITE, '#FFFBDC', '#FFE88C'}
KEYS = (0, 10, 14, 18, 22, 26, 32, 36)

if __name__ == '__main__':
    problems, code = sk.build(SLUG, frame, META, text='light', keep=KEEP)
    sk.review(SLUG, KEYS)
    sk.finish(problems, code)
