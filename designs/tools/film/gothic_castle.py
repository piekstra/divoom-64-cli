"""gothic-castle: Gothic Castle, a picture of Film I: After Dark.

A castle of clustered pointed towers stands on a sheer crag on the left; a thin bridge on
three pointed arches crosses the gorge to a gatehouse on a second crag, and a full moon
stands low over the bridge between them. Clouds slide across the moon: as they cover it
the silver edge it gives the towers, the rock and the bridge dies away, the sky round it
and the mist in the valley dim, and then it all comes back. A few windows keep their
candles. Below, a road winds down from the gatehouse and out past us through a black pine
forest in ground mist, and a small coach and two horses gallop along it with a lantern,
whose warm pool slides over the road, the mist and the trees; as it goes by, pairs of
yellow eyes open among the pines and blink. The face keeps the sky behind the clock plain,
with the tallest spire in the strip on the left; the art version raises the castle's great
spire into that space beside a larger, higher moon.

The moon is the one light: levels(), how much of it the clouds leave each frame, scales
the rim on every edge that faces it (Painter). The coach crosses the panel and is gone
for a few frames before the loop comes round; the clouds are a bank every LAP pixels, so
they come round with it.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix, noise, near_calm  # noqa: E402

SLUG = 'gothic-castle'
FRAMES = 20
SPEED = 180
META = {"title": "Gothic Castle", "category": "creative",
        "description": "A coach hurries by lantern light through a misty forest full of eyes, under a castle "
                       "on a crag and a moon sliding behind clouds. #gothic #castle #pixelart"}

fk.paint_kit.register_ramps({
    # the castle's stone and the crag: near black, its moonlit edges silver green
    'keep':  ['#06080B', '#0A0D11', '#0E1317', '#13191E', '#192226', '#283634',
              '#425852', '#678278', '#92AE9E', '#BED6C4', '#E4F2DE'],
    # roof slates: a violet cast in the dark
    'spire': ['#08070D', '#0D0B15', '#13101E', '#1A1628', '#231E34', '#332F46',
              '#4E5264', '#70807E', '#9AB2A4', '#C2D8C8', '#E4F2DE'],
    # mist by moonlight
    'mist':  ['#0E191B', '#152426', '#1D3132', '#263F3F', '#314F4C', '#3E605A',
              '#4D7269', '#60867A', '#789B8C', '#94B2A0', '#B4CAB6'],
    # the road's pale dirt
    'road':  ['#0C1010', '#141A18', '#1D2522', '#28322D', '#36423A', '#48544A',
              '#5C685A', '#727E6C', '#8A9680', '#A6B098', '#C4CCB2'],
    # pines standing in mist: black above, dissolving into it at their feet
    'wood':  ['#050A0B', '#081012', '#0B1618', '#101F20', '#172A2A', '#203735',
              '#2B4642', '#385750', '#48695F', '#5A7C70', '#708F80'],
})

# the sky: black behind the clock, then a green silver that brightens to the valley's mist
SKY = [(0, '#05080B'), (12, '#080E11'), (20, '#0B1518'), (26, '#142626'), (32, '#274643'), (40, '#446A62'),
       (52, '#587E74'), (63, '#5E8074')]
SKY_ART = [(0, '#070B0E'), (12, '#0D1619'), (24, '#1A2E2F'), (36, '#32534E'), (44, '#48706A'), (63, '#5E8074')]
MOON_C = ['#F4FAE6', '#DDEBD2', '#BDD2BC']
GLOW = '#A6D0BA'                  # the moon's halo in the sky

WINDOW = ['#FFD27A', '#E8983C']   # a candle in a window
EYES = ['#FFE24A', '#B08A1C']
LANTERN = '#FFE6A6'


def moon_of(v):
    """The moon's centre and radius: low over the bridge on the face, high and full in the art."""
    return (40.5, 18.5, 10.5) if v.art else (40.5, 34.5, 7.5)


# ---- painting with the moon's rim

class Painter:
    """Puts pixels into a version and keeps, for each, how many ramp steps the moon's light adds
    to it (its rim), forgotten when something later covers it."""

    def __init__(self, v):
        self.v = v
        self.mx, self.my, self.mr = moon_of(v)
        self.rim = {}

    def put(self, x, y, p, rim=0.0):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < 64 and 0 <= y < 64 and self.v.free(x, y):
            self.v.base.put(x, y, p)
            # what is beside the clock keeps still, so it takes the moon's middling light
            self.rim[(x, y)] = rim * 0.45 if not self.v.art and near_calm(x, y) else rim

    def shape(self, px, strength=6.0, top=0.5, second=0.25):
        """Paint px {(x, y): material}, its edges that face the moon rimmed: `strength` steps on an
        upright edge, `second` of that a pixel in from it, `top` of it on an edge facing up; less
        the farther from the moon."""
        for (x, y), p in px.items():
            side = 1 if x < self.mx else -1
            near = max(0.75, 1.0 - math.hypot(x - self.mx, (y - self.my) * 0.7) / 110)
            r = 0.0
            if (x + side, y) not in px:
                r = strength
            elif (x, y - 1) not in px:
                r = strength * top
            elif (x + 2 * side, y) not in px:
                r = strength * second
            self.put(x, y, p, r * near)


def tower(P, cx, hw, tip, eave, base, body=1.4, roof=1.8, rim=6.6):
    """A round tower with a pointed roof: the roof from `tip` flaring to a pixel past the walls at
    `eave`, the walls hw either side of cx down to `base`. A tower farther back has a paler body
    and roof and a fainter rim."""
    walls = {}
    for y in range(eave + 1, base + 1):
        for x in range(cx - hw, cx + hw + 1):
            walls[(x, y)] = M('keep', body + 0.6 * (x - cx) / max(1, hw))
    P.shape(walls, rim)
    cone = {}
    h = eave - tip
    for y in range(tip, eave + 1):
        w = (hw + 1.0) * ((y - tip) / h) ** 1.25
        for x in range(cx - int(w + 0.4), cx + int(w + 0.4) + 1):
            cone[(x, y)] = M('spire', roof)
    cone[(cx, tip - 1)] = M('spire', roof)                    # the finial
    P.shape(cone, rim, top=0.0, second=0.4)
    for x in range(cx - hw, cx + hw + 1):
        P.put(x, eave + 1, M('keep', 0.2), 0.0)               # the eaves' shadow


def wall(P, x0, x1, top, base, body=1.6, merlons=True, rim=4.5):
    """A battlemented wall."""
    px = {}
    for x in range(x0, x1 + 1):
        for y in range(top - (1 if merlons and (x - x0) % 2 == 0 else 0), base + 1):
            px[(x, y)] = M('keep', body)
    P.shape(px, rim, top=0.45, second=0.0)


def candle(P, x, y, tall=2):
    """A lit slit of a window."""
    for j in range(tall):
        P.put(x, y + j, C(WINDOW[min(j, 1)]))
    P.v.tints.append((fk.glow(x, y + 0.5, 3.2, 0.5), '#6A3A10'))


def crag(P, left, right, top, bottom=58, seed=1, face=1, width=46):
    """A sheer rock: left(y) and right(y) its outline, top(x) its upper edge. It breaks into tall
    slabs, each brighter toward the moon's side (face: +1 its right, -1 its left), and the rock is
    paler the nearer it is to the moonlit edge; the moonlight's share of all that is rim, so it
    goes when the moon does."""
    cells = [(i * 5.6 + 3.0 * noise(i, j, seed) + (2.8 if j % 2 else 0), 28 + j * 9 + 5 * noise(i, j, seed + 1),
              noise(i, j, seed + 2)) for i in range(-1, 16) for j in range(0, 5)]

    def cell(x, y):
        return min(cells, key=lambda c: (x - c[0] + 0.12 * (y - c[1]) * face) ** 2 + (0.42 * (y - c[1])) ** 2)
    for y in range(0, bottom + 1):
        l, r = int(round(left(y))), int(round(right(y)))
        for x in range(l, r + 1):
            if y < top(x):
                continue
            c = cell(x, y)
            d = (r - x) if face > 0 else (x - l)                # in from the moonlit edge
            fall = max(0.0, 1 - d / width)
            across = max(-1.0, min(1.0, (x - c[0]) * face / 2.4))
            step = 2.9 + 0.9 * c[2] + 0.8 * fall
            rim = max(0.0, 3.0 * fall * (0.5 + 0.9 * c[2]) + 1.2 * across * (0.4 + fall))
            if cell(x + face, y) is not c and across > 0.5:      # the crack between two slabs
                step, rim = 1.6, 0.0
            if d == 0:
                rim = 6.5
            P.put(x, y, M('keep', step), rim)


def lerp(pts):
    """A piecewise line through [(y, x), ...]."""
    def f(y):
        if y <= pts[0][0]:
            return pts[0][1]
        for (a, xa), (b, xb) in zip(pts, pts[1:]):
            if a <= y <= b:
                return xa + (xb - xa) * (y - a) / (b - a)
        return pts[-1][1]
    return f


# ---- the backdrop

SEAS = ((-0.36, -0.38, 0.34, 0.26), (-0.55, 0.02, 0.24, 0.32), (0.04, -0.50, 0.30, 0.16), (-0.28, 0.30, 0.24, 0.16),
        (0.50, 0.28, 0.16, 0.14))


def sky(v):
    fk.backdrop(v, SKY_ART if v.art else SKY)
    mx, my, mr = moon_of(v)
    disc = set()
    for y in range(64):
        for x in range(64):
            if math.hypot(x - mx, y - my) <= mr:
                disc.add((x, y))
                d = math.hypot(x - mx, y - my) / mr
                c = MOON_C[0] if d < 0.88 else MOON_C[1]
                for (ax, ay, rx, ry) in SEAS:
                    e = (((x - mx) / mr - ax) / rx) ** 2 + (((y - my) / mr - ay) / ry) ** 2
                    if e <= 1:
                        c = MOON_C[2] if e < 0.6 else MOON_C[1]
                v.back.put(x, y, C(c))
    if v.art:
        for (x, y) in ((4, 6), (11, 2), (8, 9), (58, 3), (61, 8), (27, 4), (34, 2)):
            v.back.put(x, y, C(mix(v.back.get(x, y)[1], '#DCE8E0', 0.45)))
    return disc


def halo_at(v, x, y):
    """How much of the moon's halo is in the sky at (x, y): none above its top on the face,
    where the clock's sky keeps still."""
    mx, my, mr = moon_of(v)
    d = max(0.0, math.hypot((x - mx) * 0.8, y - my) - mr)
    a = 0.62 * max(0.0, 1 - d / (mr * 2.0)) ** 1.5
    if not v.art:
        a *= max(0.0, min(1.0, (y - 26) / 5))
    return a


# ---- the clouds: a bank sliding 2 px a frame, another LAP px behind it, so the loop is seamless

LAP = 2 * FRAMES
# the bank's clouds in long layers (dx, dy, rx, ry), in pixels at the face's size from the moon's
# centre: flat feet, lumpy tops
PUFFS = [(-2, -4.8, 6, 0.9), (-16, 0.6, 4, 0.7), (15, -1.6, 4, 0.7),
         (0, 3.4, 10.5, 2.8), (-7, 1.4, 4, 2.0), (-2, -0.6, 3.6, 2.6), (3, 0.4, 3.4, 2.4), (6.5, -0.8, 3.0, 2.4),
         (-3, 5.4, 12, 2.6), (3, 6.6, 14, 2.4), (-10, 4.2, 3.4, 1.8)]


def bank(v):
    """The cloud's pixels about (0, 0), as {(x, y): tone}: 1 its lit upper edge, 2 its shoulder,
    3 its dark belly."""
    s = 1.4 if v.art else 1.0
    px = set()
    for y in range(-16, 17):
        for x in range(-LAP // 2, LAP // 2):
            for dx, dy, rx, ry in PUFFS:
                below = 0.55 if y > dy * s else 1.0             # flatter underneath
                wide = rx * (s + 1) / 2
                if ((x - dx * (s + 1) / 2) / wide) ** 2 + ((y - dy * s) / (ry * s * below)) ** 2 <= 1:
                    px.add((x, y))
    out = {}
    for (x, y) in px:
        d = 0
        while (x, y - d - 1) in px and d < 5:
            d += 1
        out[(x, y)] = 1 if d == 0 else 2 if d <= 2 else 3
    return out


def clouds(v, start):
    """[{(x, y): tone}] over the panel's sky for every frame."""
    mx, my, _ = moon_of(v)
    b = bank(v)
    out = []
    for k in range(FRAMES):
        f = {}
        for (bx, by), tone in b.items():
            x = (int(bx + start + 2 * k)) % LAP
            for xx in (x, x + LAP):
                y = int(round(my)) + by
                if xx < 64 and (v.art or not near_calm(xx, y)):
                    f[(xx, y)] = tone
        out.append(f)
    return out


def levels(disc, cl):
    """How much moonlight the clouds leave each frame, 1 at the clearest to near none."""
    cover = [sum(1 for p in disc if p in f) / len(disc) for f in cl]
    lo, hi = min(cover), max(cover)
    return [1.0 - 0.95 * (c - lo) / (hi - lo) for c in cover]


def cloud_colour(v, x, y, tone, disc):
    """Backlit: the edges shine near the moon, and the moon's face glows through the thinner parts."""
    mx, my, mr = moon_of(v)
    d = max(0.0, math.hypot(x - mx, y - my) - mr)
    lit = max(0.0, 1 - d / (mr * 1.6))
    if (x, y) in disc:
        return {1: '#C4DAC4', 2: '#5C7672', 3: '#3E5556'}[tone]
    behind = v.back.get(x, y)[1]
    if tone == 1:
        return mix(mix(behind, '#2A3C3E', 0.5), '#BCD2BE', 0.7 * lit)
    return mix(mix(behind, '#18242A', 0.75), '#48605F' if tone == 2 else '#324648', 0.6 * lit)


# ---- the castle

def castle(P):
    art = P.v.art
    # the far crag, its road, and the gatehouse on it
    crag(P, lerp([(43, 51), (47, 52), (51, 50), (60, 48)]), lambda y: 63, lambda x: 43, seed=4, face=-1, width=14)
    tower(P, 61, 1, 30, 36, 44, body=2.2, roof=2.6, rim=4.0)
    wall(P, 52, 63, 40, 44, merlons=False)
    tower(P, 56, 2, 19, 29, 44)
    candle(P, 56, 35)
    bridge(P)
    # the near crag, climbing to the left
    crag(P, lambda y: 0, lerp([(34, 14), (37, 24), (39, 34), (41, 34), (44, 33), (49, 34), (54, 36), (60, 38)]),
         lambda x: 32 if x < 8 else 35 if x < 17 else 38, seed=2, face=1)
    if art:
        tower(P, 13, 2, 22, 29, 38, body=2.2, roof=2.6, rim=4.5)
        tower(P, 25, 1, 21, 27, 40, body=2.2, roof=2.6, rim=4.5)
        tower(P, 5, 2, 16, 25, 34)
        tower(P, 20, 3, 3, 17, 40)
        tower(P, 30, 2, 14, 24, 40)
        wall(P, 8, 33, 35, 39)
        tower(P, 16, 1, 28, 33, 40)
        candle(P, 20, 23)
    else:
        tower(P, 14, 1, 29, 34, 35, body=2.2, roof=2.6, rim=4.5)
        tower(P, 26, 1, 30, 34, 38, body=2.2, roof=2.6, rim=4.5)
        tower(P, 9, 1, 21, 27, 35, body=2.2, roof=2.6, rim=4.5)
        tower(P, 5, 2, 4, 15, 34)
        tower(P, 20, 2, 26, 33, 38)
        tower(P, 32, 1, 27, 33, 38)
        wall(P, 8, 16, 34, 36)
        wall(P, 17, 33, 36, 39)
        candle(P, 5, 21)
    candle(P, 19, 37)
    candle(P, 32, 36)


def bridge(P):
    """A thin bridge on three tall pointed arches from the castle's rock to the gatehouse."""
    px = {}
    for x in range(30, 54):
        px[(x, 40)] = M('keep', 2.0)
        px[(x, 41)] = M('keep', 1.0)
    P.shape(px, 4.5, top=1.2, second=0.0)
    for pier in (39, 45):                                     # the piers, their feet in the mist
        for y in range(42, 57):
            P.put(pier, y, M('keep', 1.0) if y < 50 else M('wood', y - 48.0))
    for x0 in (35, 40, 46):                                   # each span, five wide, comes to a point
        for x, y in ((0, 42), (1, 42), (3, 42), (4, 42), (0, 43), (4, 43)):
            P.put(x0 + x, y, M('keep', 1.0))


# ---- the valley

ROAD_Y = 59                       # the row the wheels roll on
# the far pines' half widths, row by row from the tip
SMALL = {4: (0, 0, 1, 1), 5: (0, 0, 1, 1, 2), 6: (0, 0, 1, 1, 2, 2), 8: (0, 0, 1, 1, 2, 1, 2, 2),
         9: (0, 0, 1, 1, 1, 2, 1, 2, 2)}


def pine(P, cx, base, h, w, step, fog=0.0, rim=0.0):
    """A pine in silhouette: tiers of boughs, black at the top and `fog` steps paler at its foot."""
    px = {}
    for i in range(h):
        y = base - h + i
        t = (i + 1) / h
        if h in SMALL:
            hw = SMALL[h][i]
        else:                                                 # tiers of boughs, each spreading as it falls
            out = t * w / 2 + 1.4 * (2 * (i % 4) / 3 - 1)
            hw = int(max(0.0, min(w / 2, out))) if i > 1 else 0
        for x in range(cx - hw, cx + hw + 1):
            px[(x, y)] = M('wood', step + fog * max(0.0, t - 0.5) / 0.5, 1.0)
    P.shape(px, rim, top=0.3, second=0.0)
    return px


def valley(P):
    """The mist, the forest at the crags' feet, the road, the pines in front. Returns the pixels of
    what stands in front of the road (it hides the coach)."""
    # mist on the valley floor: pale where it lies against the rock, thinning toward us
    for y in range(42, 64):
        for x in range(64):
            lift = 1.6 * math.sin(x / 9.0 + 1.0) + 1.0 * math.sin(x / 4.0) + 3.0 * max(0.0, 1 - min(x, 63 - x) / 12)
            lift += 2.8 if x < 36 else 0
            t = (y + lift - 49) / 4
            if t <= 0:
                continue
            soft = 0.7 * math.sin(x / 7.0 + 0.5 * y) * math.sin(x / 11.0 - 0.6 * y + 2)
            P.put(x, y, M('mist', 3.0 + 2.2 * min(1.0, t) - 0.16 * max(0, y - 53) + soft, 0.8), 1.4)
    # the road: past us, round a bend behind the pines on the right, and up to the gatehouse
    for (x, y) in ((58, 57), (57, 56), (56, 56), (55, 55), (54, 55), (53, 55), (52, 54), (51, 54), (50, 54), (49, 54),
                   (48, 53), (47, 53), (46, 53), (45, 52), (45, 51), (46, 51), (47, 50), (48, 50), (49, 50), (50, 49),
                   (51, 49), (52, 48), (53, 48), (54, 47), (54, 46), (53, 45)):
        P.put(x, y, M('road', 5.0), 2.0)
    for (cx, base, h, w) in ((10, 52, 9, 5), (16, 51, 6, 4), (22, 52, 8, 5), (29, 52, 6, 4), (33, 52, 8, 4),
                             (41, 52, 4, 3), (52, 53, 5, 3)):
        pine(P, cx, base, h, w, 0.6, fog=5.0)
    # a meadow along the road's far side, rolling up into the mist, tufted
    for x in range(64):
        top = 53.6 + 1.5 * math.sin(x * 0.21 + 0.6) + 0.5 * math.sin(x * 0.6) + 0.5 * noise(x, 8, 3)
        for y in range(int(round(top)), 60):
            tuft = noise(x, y, 11) > 0.8 and noise(x, y + 1, 11) <= 0.8
            P.put(x, y, M('wood', 7.0 if y <= top + 0.5 else 6.6 if tuft else 5.7), 1.0)
    for x in range(64):
        mid = 60.0 - 2.4 * max(0.0, (x - 46) / 12) ** 2
        for y in range(54, 63):
            d = abs(y - mid + 0.5)
            if d <= 2.6:
                rut = y == int(mid) and noise(x // 3, 1, 3) > 0.45
                P.put(x, y, M('road', 4.6 if rut or d > 2.2 else 5.8, 1.0), 1.6)
    front = set()
    for cx, base, h, w in ((0, 64, 24, 12), (6, 67, 16, 10), (63, 65, 25, 12), (57, 67, 16, 10),
                           (14, 68, 8, 6), (49, 68, 8, 6)):
        front |= set(pine(P, cx, base, h, w, 0.2, rim=3.4))
    for x in range(64):
        top = 62.6 + 0.5 * math.sin(x * 0.9) + 0.6 * noise(x, 3, 2)
        for y in range(int(top), 64):
            P.put(x, y, M('wood', 0.2))
            front.add((x, y))
    return front


# ---- the coach

# the coach and its driver, facing right, a lantern on a bracket before him
COACH = [".........k...",
         ".rrrrrr.kkk..",
         "rrrrrrrr.f...",
         ".cccccc.kk.L.",
         ".cwwcwwckkd..",
         ".cwwcwwccd...",
         ".ooggggggoo..",
         "o..occcco..dd",
         "o..o....o..o.",
         ".oo......oo.."]
SPOKES = [[(1, 7), (2, 8), (9, 7), (10, 8)], [(2, 7), (1, 8), (10, 7), (9, 8)]]
# a horse at a gallop: the body, then four poses of the legs. Two run abreast, the far one a
# neck ahead and paler.
HORSE = ["..........h...",
         "..........hhh.",
         ".........hhhhh",
         "..thhhhhhhh...",
         ".tthhhhhhhh...",
         ".t.hhhhhhh...."]
LEGS = [[".hhh.....hhh..",
         "hh.........hh.",
         "h............h"],
        ["..hhh....hh...",
         ".hh.......hh..",
         ".h.........h.."],
        ["...hhh..hhh...",
         "....hh.hh.....",
         ".....hh.h....."],
        ["..hh.....hhh..",
         "..hh......h.h.",
         "...h......h..."]]
TEAM = 13                         # the near horse's left edge, from the coach's
COACH_C = {'k': '#0B0C12', 'f': '#B98A66', 'r': '#20262C', 'c': '#541C2A', 'w': '#F2AE4E', 'g': '#A87C34', 'L': LANTERN,
           'd': '#1A1512', 'h': '#080B0E', 't': '#080B0E', 'o': '#0B0D10', 's': '#4A4A3E'}
FAR = '#1C2829'
START, STEP = -21, 4              # the coach's left edge as its run starts, and how far it goes a frame
RUN0 = 12                         # the frame it starts its run


def coach_x(k):
    return START + STEP * ((k - RUN0) % FRAMES)


def coach(k, moonlight):
    """{(x, y): colour} of the coach in frame k, its roof and the horses' backs catching the moon."""
    x0, y0 = coach_x(k), ROAD_Y - 9
    out = {}

    def put(rows, ox, oy, only=None):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in COACH_C:
                    out[(x0 + ox + i, y0 + oy + j)] = only or COACH_C[ch]

    put([row if j < 3 else '.' * 9 + row[9:] for j, row in enumerate(HORSE)], TEAM + 2, 0, FAR)
    near = HORSE + LEGS[k % 4]
    put(near, TEAM, 1)
    for i in range(14):                                       # the near horse's lit edge
        top = min((j for j, row in enumerate(HORSE) if row[i] == 'h'), default=None)
        if top is not None:
            p = (x0 + TEAM + i, y0 + 1 + top)
            out[p] = mix(out[p], '#9CBCAC', 0.15 + 0.6 * moonlight)
    put(COACH, 0, 0)
    for i in range(8):
        for j in (1, 2):
            if COACH[j][i] == 'r' and (j == 1 or COACH[1][i] != 'r'):
                p = (x0 + i, y0 + j)
                out[p] = mix(out[p], '#9CBCAC', 0.15 + 0.6 * moonlight)
    for (i, j) in SPOKES[k % 2]:
        out[(x0 + i, y0 + j)] = COACH_C['s']
    return out


# ---- the ground mist: wisps (x, y, length, strength) drifting left, LAP px apart

WISPS = [(4, 57, 11, 0.30), (22, 60, 14, 0.34), (30, 59, 9, 0.26), (13, 62, 10, 0.26), (36, 58, 8, 0.3)]


def wisps(v, run, front):
    """Mist trailing over the road and the coach's wheels."""
    out = []
    for k in range(FRAMES):
        f = {}
        for (x0, y, n, a) in WISPS:
            for i in range(n):
                x = (x0 + i - 2 * k) % LAP
                soft = a * min(1.0, (i + 1) / 3, (n - i) / 3)
                for xx in (x, x + LAP):
                    if xx < 64 and (xx, y) not in front:
                        under = run[k].get((xx, y)) or v.colour(v.base.get(xx, y), xx, y, k)
                        f[(xx, y)] = mix(under, '#8FB0A2', soft)
        out.append(f)
    return out


# ---- the eyes: (x, y, gap, first frame open, frames open, frame of the blink)

PAIRS = [(1, 51, 2, 18, 11, 5), (5, 57, 2, 19, 10, 6), (61, 51, 2, 6, 12, 10), (56, 58, 2, 8, 11, 15),
         (21, 49, 2, 2, 9, 7), (51, 51, 2, 8, 9, 13)]


def eyes(v):
    out = [dict() for _ in range(FRAMES)]
    for (x, y, gap, a, n, blink) in PAIRS:
        for j in range(n):
            k = (a + j) % FRAMES
            if k == blink:
                continue
            c = EYES[1] if j in (0, n - 1) else EYES[0]
            out[k][(x, y)] = out[k][(x + gap, y)] = c
    return out


# ---- the picture

def paint(v):
    disc = sky(v)
    P = Painter(v)
    castle(P)
    before = dict(v.base.px)
    front = valley(P)
    floor = {p for p, m in v.base.px.items() if before.get(p) is not m} - front    # what the lantern lights
    cl = clouds(v, 26)
    lv = levels(disc, cl)
    print('moonlight' + (' (art)' if v.art else ''), [round(a, 2) for a in lv])
    rim = P.rim
    v.lights.append(lambda x, y, k: rim.get((x, y), 0.0) * lv[k or 0])

    def pool(x, y, k):
        """The lantern's light, moving with the coach over the valley floor."""
        if k is None or (x, y) not in floor:
            return 0.0
        d = math.hypot(x - coach_x(k) - 14.0, (y - ROAD_Y + 3.0) * 1.25)
        return max(0.0, 1 - d / 10.5) ** 1.2

    v.lights.append(lambda x, y, k: 1.6 * pool(x, y, k))
    v.tints.append((lambda x, y, k: 0.95 * pool(x, y, k), '#9A5410'))
    # the sky round the moon, and the clouds
    halo, cloud = [], []
    base = v.base.px
    for k in range(FRAMES):
        h, c = {}, {}
        for y in range(64):
            for x in range(64):
                if (x, y) in base or (not v.art and near_calm(x, y)):
                    continue
                if (x, y) in cl[k]:
                    c[(x, y)] = cloud_colour(v, x, y, cl[k][(x, y)], disc)
                elif (x, y) not in disc:
                    a = halo_at(v, x, y) * round((0.35 + 0.65 * lv[k]) * 6) / 6
                    if a > 0.02:
                        h[(x, y)] = mix(v.back.get(x, y)[1], GLOW, round(a * 24) / 24)
        halo.append(h)
        cloud.append(c)
    v.anim('halo', halo, role='light', lit=False)
    v.anim('clouds', cloud, lit=False)
    run = [{p: c for p, c in coach(k, lv[k]).items() if p not in front} for k in range(FRAMES)]
    v.anim('coach', run, lit=False)
    v.anim('mist', wisps(v, run, front), role='light', lit=False)
    v.anim('eyes', fk.spaced(eyes(v), [run]), lit=False)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
