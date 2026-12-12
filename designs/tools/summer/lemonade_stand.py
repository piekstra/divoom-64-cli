"""lemonade-stand: Lemonade Stand, the third of Summer Begins. Early morning on a front lawn. Two friends, a girl with
long braids and a boy in round glasses, keep a home-made stand under a yellow and white scalloped awning, its board
painted with one big lemon slice. On the counter stand a big glass pitcher, a stack of cups and a bowl of lemons.
Behind are a low hedge and one round tree, and a sprinkler leans slowly from side to side with a rainbow in its water.

The story, once a loop: a neighbour in a straw hat comes by with a lemon from her own tree, and puts it in the bowl.
The girl lifts the pitcher with both hands and pours, the boy hands the cup over, and the neighbour drinks: her eyes
go wide, her mouth puckers, then she beams and a heart rises over her cup. She waves and takes her cup along.
The boy squeezes a lemon into the pitcher until it is as full as before, and the girl puts a fresh cup on the stack.
So the lemon, the lemonade and the cup are all back for a reason when the loop joins.

On the face the stand stands lower, wholly below the date, and its board shows the top of the slice.
Everything changes on even frames only, so that each pose lasts two frames or more."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import summer_kit as sk  # noqa: E402
from summer_kit import INK, N, mix, noise, tone  # noqa: E402

SLUG = 'lemonade-stand'
META = {"title": "Lemonade Stand", "category": "everyday",
        "description": "Two friends pour a cup of lemonade for a neighbour on a bright summer morning, while the "
                       "sprinkler makes a rainbow on the lawn. #lemonade #summer #pixelart"}

EYE = '#2A1022'
LEMON, LEMON_D, LEMON_L = '#FFD428', '#E09C18', '#FFF07C'
DRINK, DRINK_D, DRINK_L = '#FFE45C', '#F4BC30', '#FFF6A8'
GLASS, GLASS_D, SHINE = '#D8F4F4', '#94CCD8', '#FFFFFA'
CUP, CUP_D, BAND = '#FFFFFA', '#CCC4D4', '#F0604C'
HEART = '#F0486C'

# ---- when things happen (frames, all even)
COME, GIVE, LIFT, TIP, POUR, SET, TAKE, DRINKS, WIDE, BEAM, LEAVE, GONE = 4, 10, 12, 14, 16, 22, 24, 26, 30, 34, 42, 46
SQUEEZE, TOPPED, FRESH = 34, 42, 42
FULL, POURED = 10.0, 6.8                      # how high the lemonade stands in the upright pitcher, in px


class Plan:
    """Where things stand in each version."""

    def __init__(self, art):
        self.art = art
        self.awning = (6, 11) if art else (28, 8)                 # its first row, and how deep it is
        self.counter = 41 if art else 56                         # the row things stand on
        self.kids = 18 if art else 37                            # the top of their heads
        self.guest = 20 if art else 36                           # the top of hers, under her hat
        self.floor = 60 if art else 73
        self.hedge = 28 if art else 37
        self.lawn = 33 if art else 42
        self.tree = (56, 13, 19) if art else (60, 25, 15)
        self.spray = (54, 46, 25) if art else (56, 54, 23)       # the sprinkler, and how high it throws


PLANS = {art: Plan(art) for art in (False, True)}


# ---- the morning

def garden(plan):
    f = sk.ground(sk.SKIES['morning'])
    d = {}
    cx, cy, wide = plan.tree                                     # one round tree, lit from the left
    trunk = range(cy + wide // 2 - 2, plan.lawn + 2)
    for y in trunk:
        for x in range(cx - 1, cx + 2):
            d[(x, y)] = tone('su_wood', 4.6 - .9 * (x - cx))
    for x, y in sk.disc(cx, cy, wide):
        u = ((x - cx) * .6 + (y - cy) * .8) / (wide / 2)
        u += .22 * math.sin(x * 1.1 + 2) * math.cos(y * 1.0)
        d[(x, y)] = tone('su_leaf', 8 if u < -.45 else 6.8 if u < .12 else 5.6 if u < .6 else 4.6)
    for x in range(N):                                           # the hedge, in soft round clumps
        top = plan.hedge + (0, 0, 1, 2, 1, 0, 0, 0, 1)[x % 9]
        for y in range(top, plan.lawn + 1):
            v = y - top
            d[(x, y)] = tone('su_leaf', 7 if v < 1 else 5.9 if v < 3 else 4.8)
    for y in range(plan.lawn, N):                                # the lawn, mown in wide soft bands
        for x in range(N):
            u = (y - plan.lawn) / (60 - plan.lawn)
            band = ((x - 32) / (1 + 1.5 * u) + 66) // 11 % 2
            d[(x, y)] = tone('su_grass', 8.1 - 1.1 * u - .55 * band)
    for i in range(44):                                          # daisies and buttercups
        x, y = int(noise(i, 1) * N), plan.lawn + 4 + int(noise(i, 2) * (N - plan.lawn - 5))
        if i % 3 == 0:
            c = ('#FFFFFA', '#FFE45C', '#FFFFFA', '#FFB4C4')[i // 3 % 4]
            d.update({(x, y): c, (x + 1, y): c, (x, y + 1): tone('su_grass', 5), (x + 1, y + 1): tone('su_grass', 5)})
    sk.lay(f, d)
    return f


def water(plan, k, f):
    """The sprinkler's water: a soft steady veil that leans slowly from side to side, a rainbow where it crosses one
    fixed arc, and a few drops a little brighter than the veil."""
    x0, y0, high = plan.spray
    lean = 1.05 * math.sin(2 * math.pi * k / 48)
    veil = {}

    def at(a, u):
        return (math.floor(x0 + 25 * a * u + .5), math.floor(y0 - high * (1 - .26 * a * a) * 4 * u * (1 - u) + .5))
    for i in range(-24, 25):
        for j in range(101):
            u = j / 100
            q = at(lean + i * .016, u)
            s = min(1, (25 - abs(i)) / 9) * min(1, (1.08 - u) * 2.2) * (1.0 if i % 12 == 0 else .72)
            veil[q] = max(veil.get(q, 0), s)
    for q, s in veil.items():
        if q in f and (plan.art or not sk.near_calm(*q)):
            c = mix(f[q], '#F6FFFA', .5 * s)
            r = math.hypot(q[0] - x0, (q[1] - y0 + 4) * 1.05) - (high - 12)
            if 0 <= r < 6 and q[1] < y0 - 4:
                c = mix(c, ('#A884F0', '#58C4F0', '#FFE860', '#FF8088')[min(3, int(r / 1.5))], .6 * min(1, s * 1.2))
            f[q] = c
    for i in (-12, 0, 12):                                       # drops, far apart on three paths
        for n in range(2):
            u = ((k / 2 + i / 3) / 12 + n / 2) % 1
            q = at(lean + i * .016, u)
            if q in f and u > .08 and (plan.art or not sk.near_calm(*q)):
                f[q] = mix(f[q], '#FFFFFF', .7)
    body = {**sk.rect(x0 - 2, y0 + 1, x0 + 2, y0 + 2, tone('su_coral', 5.5)), **sk.rect(x0 - 1, y0, x0 + 1, y0, tone('su_coral', 7.5))}
    sk.lay(f, sk.outlined(body))


# ---- the stand

def awning(plan):
    """Yellow and white stripes, each ending in a round scallop, lit from the left."""
    y0, deep = plan.awning
    d = {}
    for x in range(1, 46):
        i = (x - 1) // 5
        c, dark = ((LEMON, LEMON_D), ('#FFFFFA', '#D4D0DC'))[i % 2]
        j = (x - 1) % 5
        end = y0 + deep - 1 - (1 if j in (0, 4) else 0)
        for y in range(y0, end + 1):
            slope = max(0, (3 - (y - y0) + 1) // 2)              # the roof leans in at its top
            if not 1 + slope <= x <= 45 - slope:
                continue
            d[(x, y)] = LEMON_L if c == LEMON and y == y0 else dark if y >= y0 + deep - 4 and (j == 4 or y == y0 + deep - 4) else c
    return sk.outlined(d)


def slice_(cx, cy, r):
    """A slice of lemon as a child would paint it: rind, pith and six fat segments."""
    d = {}
    for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
            h = math.hypot(x - cx, y - cy)
            if h > r + .2:
                continue
            a = (math.atan2(y - cy, x - cx) + math.pi / 6) % (math.pi / 3)
            off = h * math.sin(min(a, math.pi / 3 - a))
            d[(x, y)] = LEMON_D if h > r - .9 else '#FFFBDC' if h > r - 2.0 or off < .62 else LEMON
    return d


def board(plan):
    """The counter's plank and the painted board under it."""
    d, top = {}, plan.counter + 1
    d.update(sk.rect(3, top + 2, 43, plan.floor, lambda x, y: ('#CDEBF0' if y == top + 3 or x == 43 else '#F0FBF6')))
    for x in (11, 35):                                           # the joins between its planks
        d.update({(x, y): '#C4DCE4' for y in range(top + 4, plan.floor + 1)})
    for x in (3, 42):                                            # its two legs
        d.update(sk.rect(x, top + 2, x + 1, plan.floor, lambda a, b, x=x: tone('su_wood', 7.6 if a == x else 5.2)))
    d.update(sk.rect(1, top, 45, top + 1, lambda x, y: tone('su_wood', 8.4 if y == top else 5.8)))
    d = sk.outlined(d)
    if plan.art:
        cx, cy = 23, top + 11
        d.update(slice_(cx, cy, 7.2))
        for x, y in ((cx + 5, cy - 6), (cx + 6, cy - 6), (cx + 6, cy - 7), (cx + 7, cy - 7), (cx + 7, cy - 6), (cx + 8, cy - 7), (cx + 8, cy - 8), (cx + 9, cy - 8), (cx + 9, cy - 7), (cx + 10, cy - 8)):
            d[(x, y)] = tone('su_leaf', 5.6)
    else:
        d.update({q: c for q, c in slice_(23, N + 3, 8.2).items() if q[1] > top + 2})
    return d


def posts(plan):
    d = {}
    for x in (2, 43):
        d.update(sk.rect(x, plan.awning[0] + 5, x + 1, plan.counter, lambda a, b, x=x: tone('su_wood', 7.6 if a == x else 5.2)))
    return sk.outlined(d)


def lemon(x, y):
    """A small lemon, 4 by 3, with its tip on the right."""
    return {(x + 1, y): LEMON_L, (x + 2, y): LEMON, (x, y + 1): LEMON, (x + 1, y + 1): LEMON, (x + 2, y + 1): LEMON,
            (x + 3, y + 1): LEMON_D, (x + 1, y + 2): LEMON_D, (x + 2, y + 2): LEMON_D}


def bowl(plan, extra):
    """A blue bowl of lemons; extra: the neighbour's lies on top."""
    d, y = {}, plan.counter + (0 if plan.art else 1)               # on the face it stands lower, clear of his chin
    for x0, up in ((34, 6), (37, 6)):
        d.update(lemon(x0, y - up))
    if extra:
        d.update(lemon(36, y - 8))
    d.update(sk.rect(33, y - 3, 41, y - 2, lambda a, b: tone('su_blue', 7 if a < 36 else 5.4)))
    d.update(sk.rect(34, y - 1, 40, plan.counter, lambda a, b: tone('su_blue', 5.6 if a < 37 else 4.2)))
    return sk.outlined(d)


def cup(x, y, full=0, tall=6):
    """A paper cup standing on row y, its left side at x; full: 0 to 1, seen at its rim."""
    d = {}
    for j in range(tall):
        inset = 1 if j < tall - 3 else 0
        for i in range(inset and 1, 5 - (1 if inset else 0)):
            row = y - j
            d[(x + i, row)] = CUP_D if i == (3 if inset else 4) else BAND if j in (2, 3) and tall > 3 else CUP
    if full:
        for i in range(1, 4):
            d[(x + i, y - tall + 1)] = DRINK
    return sk.outlined(d)


def stack(plan, n):
    """A stack of n cups, turned over, each with its rim showing."""
    d, y = {}, plan.counter
    for i in range(n):
        for q in range(2):
            for x in range(4, 9):
                d[(x, y - 2 * i - q)] = (CUP_D if x == 8 else CUP) if q == 0 else mix(BAND, '#903050', .3 if x == 8 else 0)
    top = y - 2 * n
    d.update({(x, top): CUP if x < 7 else CUP_D for x in (5, 6, 7)})
    return sk.outlined(d)


# ---- the pitcher

def jug_half(v):
    """Half the pitcher's width v px above its foot: full below, a neck, and a lip."""
    return 4.3 if v < 1 else 5.0 if v < 8 else 5.0 - .45 * (v - 8) if v < 10.5 else 4.4


class Jug:
    """The pitcher with its foot's middle at (x, y), leaning `lean` degrees to the right."""
    TALL = 13.5

    def __init__(self, x, y, lean=0):
        t = math.radians(lean)
        self.foot, self.right, self.up, self.lean = (x, y), (math.cos(t), math.sin(t)), (math.sin(t), -math.cos(t)), lean

    def at(self, a, v):
        """A place in the pitcher (a px right of its middle, v px above its foot) on the panel."""
        return (self.foot[0] + a * self.right[0] + v * self.up[0], self.foot[1] + a * self.right[1] + v * self.up[1])

    def local(self, x, y):
        dx, dy = x - self.foot[0], y - self.foot[1]
        return dx * self.right[0] + dy * self.right[1], dx * self.up[0] + dy * self.up[1]

    def pixels(self, level, bead=None, beads=True):
        glass, grip, hole = {}, {}, set()
        bx, by = self.foot
        for y in range(math.floor(by - 20), math.ceil(by + 14)):
            for x in range(math.floor(bx - 16), math.ceil(bx + 22)):
                a, v = self.local(x, y)
                lip = 2.2 * (v - 10.5) / 3 if v > 10.5 and a > 0 else 0
                if 0 <= v <= self.TALL and -jug_half(v) <= a <= jug_half(v) + lip:
                    glass[(x, y)] = (a, v)
                h = math.hypot((a + 5) / 4.7, (v - 6.6) / 4.2)
                if (x, y) not in glass and a < -4.6 and h <= 1.02:
                    if h > .56:
                        grip[(x, y)] = GLASS_D if v < 5 else SHINE
                    else:
                        hole.add((x, y))
        # the drink lies level however the pitcher leans: take its pixels from the lowest row up
        want = sum(1 for a, v in glass.values() if v >= 1) * level / self.TALL
        rows, top = {}, 999
        for (x, y), (a, v) in glass.items():
            if v >= .9:
                rows.setdefault(y, []).append((x, y))
        wet = set()
        for y in sorted(rows, reverse=True):
            if len(wet) + len(rows[y]) / 2 > want:
                break
            wet.update(rows[y])
            top = y
        d = {}
        for q, (a, v) in glass.items():
            w = jug_half(v)
            if q in wet:
                d[q] = DRINK_L if q[1] == top else DRINK_D if a > w - 2 or v < 1.4 else DRINK
            else:
                d[q] = SHINE if v > self.TALL - 1 else GLASS if a < w - 1.6 else GLASS_D
        if self.lean < 30:
            xs = [x for x, y in wet if y == top]
            mid = round(sum(xs) / len(xs))
            for x0, dy in ((mid - 3, -1), (mid + 1, 0)):         # two lumps of ice at the top
                for i in range(3):
                    for j in range(2):
                        if (x0 + i, top + dy + j) in d:
                            d[(x0 + i, top + dy + j)] = '#FFFFFF' if i + j < 2 else '#B4E4EC'
        cx, cy = self.at(.4, 4.2)                                 # a round of lemon against the glass
        cx, cy = round(cx), round(cy)
        for x, y in sk.disc(cx, cy, 4):
            d[(x, y)] = '#FFFBDC' if (x - cx in (0, 1) and y - cy in (0, 1)) else '#F0A018'
        edge = {q: c for q, c in sk.outlined({**grip, **d}).items() if q not in hole}
        for v in (3, 4, 5, 6, 7) if self.lean < 20 else ():  # the light down its left side
            x, y = self.at(-3.6, v)
            edge[(round(x), round(y))] = SHINE
        for a, v in ((-.8, 1.9), (2.6, 10.2)) if self.lean < 20 else ():   # beads of water on the cold glass
            x, y = self.at(a, v)
            edge[(round(x), round(y))] = '#FFFFFF'
        if bead is not None:                                      # one bead of water slides down
            x, y = self.at(3.2, bead)
            for j in (0, 1):
                edge[(round(x), round(y) + j)] = '#FFFFFF'
        return edge


# ---- the people

def who(skin, hair, top):
    return {'skin': skin, 'hair': hair, 'top': top}


GIRL = who('su_skin_d', 'su_hair_brown', 'su_coral')
BOY = who('su_skin_a', 'su_hair_copper', 'su_blue')
GUEST = who('su_skin_c', 'su_hair_grey', 'su_violet')

HEADS = {
    'girl': ['..hhhhhhh..',
             '.hHHhdhHHh.',
             'hHHhhdhhHHh',
             'hHhffdffhhh',
             'hhfffffffhh',
             'hfffffffffh',
             'hfffffffffh',
             'fffffffffff',
             '.fffffffff.',
             '.fffffffff.',
             '...fffff...'],
    'boy': ['...hHHhh.h.',
            '.hHHHhhhhh.',
            'hHHhhHhhhhh',
            'hHhhhhhhhdh',
            'hhfhhffhffh',
            'hfffffffffh',
            'ffffffffffF',
            'ffffffffffF',
            '.fffffffff.',
            '.fffffffff.',
            '...fffff...'],
    'guest': ['...........',
              '...........',
              '...........',
              '...........',
              'hfffffffffh',
              'hfffffffffh',
              'hfffffffffh',
              'hfffffffffh',
              '.hfffffffh.',
              '..fffffff..',
              '...fffff...'],
}


def face(g, kind, mood, way=0):
    """A head 11 px wide, its top left at (0, 0), and its dear pixels. mood: smile, happy, shut, sip, wide, pucker.
    way: -1, 0 or 1, where the eyes look."""
    skin = tone(g['skin'], 7)
    deep = 1.9 if kind == 'girl' else 0                            # her hair is a dark brown
    pal = {'h': tone(g['hair'], 4.6 - deep), 'H': tone(g['hair'], 6.4 - deep), 'd': tone(g['hair'], 2.6 - deep), 'f': skin, 'F': tone(g['skin'], 5.4)}
    d = sk.sprite(HEADS[kind], pal)
    dark = mix(tone(g['skin'], 3), '#A02040', .5)
    cheek = mix(skin, '#F0607C', .38)
    dear = {q: sk.HEAD for q in d}
    marks = {}
    glasses = kind == 'boy'
    for x in (1, 2, 8, 9):
        marks[(x, 8)] = cheek
    for side, x in ((-1, 2), (1, 7)):
        if mood in ('smile', 'happy'):
            at = x + way if not glasses else x + (1 if way > 0 else 0 if way < 0 else (side < 0))
            wide = 1 if glasses else 2
            for i in range(wide):
                for y in (6, 7):
                    marks[(at + i, y)] = EYE
            if not glasses:
                marks[(at + (0 if way < 1 else 1), 5)] = EYE
                marks[(at + (1 if way < 1 else 0), 5)] = EYE
                marks[(at, 5)] = '#FFFFFF'
        elif mood in ('shut', 'sip'):                              # happy arcs, or lids down over the cup
            up = mood == 'shut'
            a = 1 if side < 0 else 7
            marks.update({(a, 7 if up else 6): EYE, (a + 1, 6 if up else 7): EYE, (a + 2, 7 if up else 6): EYE})
        elif mood == 'wide':                                       # big and round, with two lights in each
            a = 2 if side < 0 else 6
            marks.update({(a + i, y): EYE for i in range(3) for y in range(4, 8)})
            marks.update({(a, 4): '#FFFFFF', (a, 5): '#FFFFFF', (a + 1, 4): '#FFFFFF', (a + 2, 7): '#E8C8D0'})
        else:                                                      # screwed up tight
            a, b = (2, 3) if side < 0 else (8, 7)
            marks.update({(a, 5): EYE, (b, 6): EYE, (a, 7): EYE})
    if glasses:
        for x0 in (1, 6):                                          # two round lenses and a bridge
            for x, y in [(x0 + i, j) for i in range(4) for j in (5, 8)] + [(x0 + i, j) for i in (0, 3) for j in (6, 7)]:
                marks[(x, y)] = '#3C68B0'
            for i in (1, 2):
                for y in (6, 7):
                    marks.setdefault((x0 + i, y), '#F0FCFF')
            if mood == 'shut':
                marks.update({(x0 + 1, 6): EYE, (x0 + 2, 6): EYE, (x0 + 1, 7): '#F0FCFF', (x0 + 2, 7): '#F0FCFF'})
        marks[(5, 6)] = '#3C68B0'
    if mood == 'smile' or glasses and mood == 'shut':
        marks.update({(4, 9): dark, (5, 9): dark, (6, 9): dark} if glasses else {(3, 8): dark, (7, 8): dark, (4, 9): dark, (5, 9): dark, (6, 9): dark})
        if glasses:
            marks.update({(4, 10): skin})
    elif mood in ('happy', 'shut'):
        marks.update({(x, 8): dark for x in range(3, 8)})
        marks.update({(x, 9): '#F0607C' for x in (4, 5, 6)})
    elif mood in ('wide', 'pucker'):
        marks.update({(5, 9): dark, (4, 9): dark, (5, 8): dark, (4, 8): dark})
    for q, c in marks.items():
        d[q] = c
        dear[q] = sk.EYES if c in (EYE, dark) else sk.HEAD
    return d, dear


def arm(shoulder, hand, sleeve, skin, bend=2.0, w=2.5):
    """An arm from shoulder to hand with a short sleeve, in its own outline."""
    (sx, sy), (hx, hy) = shoulder, hand
    e = ((sx + hx) / 2, (sy + hy) / 2 + bend)
    d = sk.thick([shoulder, e, hand], skin, w)
    d.update(sk.thick([shoulder, (sx + (e[0] - sx) * .7, sy + (e[1] - sy) * .7)], sleeve, w + .7))
    for i in (0, 1):
        for j in (0, 1):
            d[(math.floor(hx) + i, math.floor(hy) + j)] = skin
    return sk.outlined({(round(x), round(y)): c for (x, y), c in d.items()})


def child(plan, kind, mood, way, up=0):
    """A child behind the counter, without arms."""
    g, cx = (GIRL, 10) if kind == 'girl' else (BOY, 36)
    y0 = plan.kids - up
    top, dark, light = tone(g['top'], 5.6), tone(g['top'], 4), tone(g['top'], 7.4)
    d = {}
    for y in range(y0 + 10, plan.counter + 1):
        half = 3 if y == y0 + 10 else 5
        for x in range(cx - half, cx + half + 1):
            if kind == 'girl':                                     # coral dungarees on a white shirt
                strap = abs(x - cx) in (2, 3)
                c = top if y > y0 + 14 or strap else '#F6EEE4'
                if y > y0 + 14 and x > cx + 2:
                    c = dark
            else:                                                  # a blue shirt with one pale stripe
                c = light if x < cx - 2 else dark if x > cx + 2 else top
                if y in (y0 + 14, y0 + 15):
                    c = '#F6EEE4' if x <= cx + 2 else '#CCC4D4'
            d[(x, y)] = c
    f, dear = face(g, kind, mood, way)
    d.update({(x, y0 + 11): tone(g['skin'], 5.2) for x in (cx - 1, cx, cx + 1)})
    d.update(sk.moved(f, cx - 5, y0))
    d = sk.outlined(d)
    if kind == 'girl':                                             # two long braids with yellow ties
        for x in (cx - 6, cx + 4):
            b = {}
            for j, row in enumerate(('hHh', 'Hhd', '.d.', 'hHh', 'Hhd', '.d.', 'hHh', 'yyy', 'yyy', '.h.')):
                b.update(sk.sprite([row], {'h': tone(g['hair'], 3.2), 'H': tone(g['hair'], 5), 'd': tone(g['hair'], 1.6), 'y': LEMON}, x, y0 + 8 + j))
            d.update(sk.outlined(b))
        d.update(sk.moved({q: c for q, c in f.items() if 1 <= q[0] <= 9}, cx - 5, y0))
    return d, {(x + cx - 5, y + y0): w for (x, y), w in dear.items()}


def guest(plan, x, mood, way, step):
    """The neighbour, without arms: a straw hat with a ribbon, white hair, a lilac dress."""
    g, y0 = GUEST, plan.guest
    top, dark, light = tone(g['top'], 6), tone(g['top'], 4.4), tone(g['top'], 7.6)
    d, skin = {}, tone(g['skin'], 7)
    for n, side in enumerate((-1, 1)):                             # legs and shoes
        up = 2 if step == n + 1 else 0
        for y in range(y0 + 33, plan.floor + 2 - up):
            for i in (0, 1):
                d[(x + side * 2 + i, y)] = skin if side < 0 else tone(g['skin'], 5.2)
        for i in (-1, 0, 1):
            d[(x + side * 2 + i, plan.floor + 1 - up)] = tone('su_coral', 4.4)
    for y in range(y0 + 11, y0 + 34):
        u = (y - y0 - 11) / 22
        half = 4 if u == 0 else 5 if u < .45 else 5 + 2.2 * (u - .45) / .55
        for i in range(-8, 9):
            if abs(i) <= half:
                c = light if i < -half * .45 else dark if i > half * .4 else top
                if u > .55 and i in (-1, 3):
                    c = dark
                if .4 < u < .5:
                    c = tone(g['top'], 3.2)
                if u < .06:
                    c = '#FFFFFA'
                d[(x + i, y)] = c
    f, dear = face(g, 'guest', mood, way)
    d.update(sk.moved(f, x - 5, y0))
    straw, straw_d, straw_l = tone('su_wood', 8.4), tone('su_wood', 6.4), tone('su_wood', 9.6)
    for y, half in ((-4, 3), (-3, 4), (-2, 5), (-1, 5), (0, 5), (1, 5)):
        for i in range(-half, half + 1):
            d[(x + i, y0 + y)] = (tone('su_coral', 5.2 if i < 2 else 4) if y in (0, 1) else straw_l if i < -1 else straw_d if i > 2 else straw)
    for i in range(-8, 9):
        d[(x + i, y0 + 2)] = straw_l if i < 2 else straw
        if abs(i) < 8:
            d[(x + i, y0 + 3)] = straw_d
    return sk.outlined(d), {(a + x - 5, b + y0): w for (a, b), w in dear.items() if b > 3}


def heart(x, y, big):
    rows = ['.hh.hh.', 'hlhhhhh', 'hhhhhhh', '.hhhhh.', '..hhh..', '...h...'] if big else ['hh.hh', 'hhhhh', '.hhh.', '..h..']
    return sk.outlined(sk.sprite(rows, {'h': HEART, 'l': '#FFC4D0'}, x, y), '#FFF6F0')


# ---- a frame

LAND = {art: garden(PLANS[art]) for art in PLANS}


def walk(k):
    """How far to the right of her place the neighbour is, and which foot is up; None while she is away."""
    for since, far, step in ((GONE, None, 0), (LEAVE + 2, 13, 2), (LEAVE, 5, 1), (COME + 4, 0, 0), (COME + 2, 6, 2), (COME, 13, 1)):
        if k >= since:
            return far, step
    return None, 0


def frame(k, art):
    k = k // 2 * 2
    plan = PLANS[art]
    f = dict(LAND[art])
    water(plan, k, f)
    cy, ky, gy = plan.counter, plan.kids, plan.guest
    if art:                                                        # long soft morning shadows
        for y in range(plan.floor - 1, plan.floor + 4):
            for x in range(3, 50 + (y - plan.floor) * 2):
                if (x, y) in f:
                    f[(x, y)] = mix(f[(x, y)], '#2C6A4C', .4)
    worth = {}
    far, step = walk(k)
    here = far is not None

    # the children
    look = 1 if here else 0
    busy = LIFT <= k < SET
    girl_mood = 'happy' if WIDE + 2 <= k < GONE else 'smile'
    boy_mood = 'happy' if COME + 2 <= k < LIFT or BEAM <= k < LEAVE else 'smile'
    girl, dear = child(plan, 'girl', girl_mood, look)
    worth.update(dear)
    boy, dear = child(plan, 'boy', boy_mood, -1 if busy or SQUEEZE <= k < TOPPED else look)
    worth.update(dear)
    sk.lay(f, girl, boy, posts(plan), board(plan), awning(plan))

    # the pitcher
    spout = (29.5, cy - (12 if art else 10))
    lean = sk.at_frame([(0, 0), (LIFT, 0), (TIP, 24), (POUR, 42), (SET - 2, 44), (SET, 0)], k)
    level = sk.at_frame([(0, FULL), (POUR, 9.4), (POUR + 2, 8.2), (POUR + 4, POURED), (SQUEEZE + 2, 7.8),
                         (SQUEEZE + 4, 9), (SQUEEZE + 6, FULL)], k)
    jug = Jug(23, cy + .4, lean)
    if k == LIFT:
        jug = Jug(22, cy - 3.6, 0)
    elif lean:
        a, v = jug.at(7, 13)
        jug = Jug(23 + spout[0] - a, cy + .4 + spout[1] - v, lean)
    pouring = POUR <= k < SET
    cups = 2 if LIFT <= k < FRESH else 3
    bead = {0: 9, 2: 8, 4: 7, 6: 6, 8: 5, 10: 4}.get(k)
    sk.lay(f, stack(plan, cups), bowl(plan, GIVE <= k < SQUEEZE))

    skin_g, skin_b, skin_n = tone(GIRL['skin'], 6.6), tone(BOY['skin'], 6.6), tone(GUEST['skin'], 6.6)
    if LIFT <= k < SET:                                            # her far hand under the pitcher
        hand = jug.at(2.5, 1)
        sk.lay(f, arm((14, ky + 14), hand, '#F6EEE4', skin_g, 1.5))
    if LIFT <= k < SET:
        sk.lay(f, cup(30, cy, full=k >= POUR + 2))
    sk.lay(f, jug.pixels(level, bead))
    if LIFT <= k < SET:                                            # its fingers, round the foot
        x, y = (math.floor(q) for q in jug.at(.5, .8))
        sk.lay(f, sk.outlined({(x + i, y + j): skin_g for i in range(3) for j in range(2)}))
    if pouring:                                                    # the lemonade falls in a smooth curve
        px = {}
        x0, y0 = jug.at(7, 13)
        for j in range(21):
            u = j / 20
            x, y = x0 + 2.4 * math.sqrt(u), y0 + (cy - 5 - y0) * u
            px[(math.floor(x), math.floor(y))] = DRINK_L
            px[(math.floor(x) + 1, math.floor(y))] = DRINK_D
        sk.lay(f, px)
    # the girl's arms
    if LIFT <= k < SET:
        sk.lay(f, arm((7, ky + 14), jug.at(-8.5, 6), '#FFFFFA', skin_g, 2.5))
        # her face stays clear of it
        sk.lay(f, {q: girl[q] for q, w in worth.items() if q in girl and q[0] < 17 and w >= sk.HEAD})
    elif FRESH <= k < FRESH + 2:
        sk.lay(f, arm((8, ky + 14), (9, cy - 5), '#FFFFFA', skin_g, 1))
    # the boy's arms
    if SET <= k < TAKE:
        sk.lay(f, cup(41, cy - 5, full=1), arm((32, ky + 14), (40, cy - 8), tone('su_blue', 6.4), skin_b, 2))
    elif SQUEEZE <= k < TOPPED:
        jy = cy - 18 if art else cy - 17
        half = {(22 + i, jy + j): (LEMON if j < 2 else '#FFFBDC') for i in range(5) for j in range(3) if not (j == 0 and i in (0, 4))}
        half[(23, jy)] = LEMON_L
        sk.lay(f, arm((32, ky + 14), (27, jy + 1), tone('su_blue', 6.4), skin_b, 2), sk.outlined(half))
        if k < TOPPED - 2:                                         # its juice runs into the pitcher
            sk.lay(f, {(24, jy + 3 + j): DRINK for j in range(cy - 10 - jy - 3)})

    if here:
        x = 55 + far
        mood = ('happy' if k < GIVE + 2 else 'smile' if k < DRINKS else 'sip' if k < WIDE else 'wide' if k < WIDE + 2
                else 'pucker' if k < BEAM else 'shut' if k < LEAVE else 'happy')
        body, dear = guest(plan, x, mood, -1, step)
        if art:
            for i in range(-6, 9):
                for j in (1, 2):
                    if (x + i, plan.floor + j) in f:
                        f[(x + i, plan.floor + j)] = mix(f[(x + i, plan.floor + j)], '#2C6A4C', .4)
        sk.lay(f, body)
        worth.update(dear)
        lilac = tone('su_violet', 7.2)
        near, off = (x - 5, gy + 14), (x + 5, gy + 14)
        rest = arm(off, (x + 6, gy + 23), tone('su_violet', 5), skin_n, 0)
        if k < GIVE:
            sk.lay(f, rest, sk.outlined(lemon(x - 12, gy + 15)), arm(near, (x - 9, gy + 18), lilac, skin_n, 2))
        elif k < GIVE + 2:
            sk.lay(f, rest, arm(near, (42, cy - 7), lilac, skin_n, 1.5))
        elif k < SET:
            sk.lay(f, rest, arm(near, (x - 6, gy + 22), lilac, skin_n, 0))
        elif k < TAKE:
            sk.lay(f, rest, arm(near, (46, cy - 7), lilac, skin_n, 2))
        elif k < DRINKS:
            sk.lay(f, rest, arm(near, (x - 9, gy + 17), lilac, skin_n, 3), cup(x - 13, gy + 18, 1), {(x - 9, gy + 15 + j): skin_n for j in (0, 1)})
        elif k < WIDE:
            sk.lay(f, rest, cup(x - 4, gy + 14), arm(near, (x - 5, gy + 13), lilac, skin_n, 4))
        elif k < LEAVE:
            sk.lay(f, rest, arm(near, (x - 9, gy + 17), lilac, skin_n, 3), cup(x - 13, gy + 18, 1), {(x - 9, gy + 15 + j): skin_n for j in (0, 1)})
            if k >= BEAM:
                big = k >= BEAM + 2
                sk.lay(f, heart(x - (13 if big else 12), gy + (6 if big else 8) - (2 if k >= BEAM + 4 else 0), big))
        else:
            sk.lay(f, arm(near, (x - 10, gy + (6 if k < LEAVE + 2 else 8)), lilac, skin_n, 2))
            sk.lay(f, cup(x + 4, gy + 20, 1), arm(off, (x + 5, gy + 19), tone('su_violet', 5), skin_n, 3))
    return f, worth


KEEP = {INK, EYE, LEMON, LEMON_D, LEMON_L, DRINK, DRINK_D, DRINK_L, GLASS, GLASS_D, SHINE, CUP_D, BAND, HEART, '#3C68B0'}
KEYS = (0, 8, 12, 18, 26, 30, 32, 38)

if __name__ == '__main__':
    problems, code = sk.build(SLUG, frame, META, text='dark', keep=KEEP)
    sk.review(SLUG, KEYS)
    sk.finish(problems, code)
