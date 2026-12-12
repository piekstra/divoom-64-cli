"""midsummer: Midsummer, the first of Summer Begins. A meadow of wild flowers late in the longest day, the sun low
and gold over far hills. A pole wound with leaves and flowers, one round wreath of flowers at its top, and long
ribbons running from the wreath to the hands of the people who dance round it: in the art version a ring of five,
from a small girl to a grandmother, and on the face three round a shorter pole that stands wholly below the date.

The story, once a loop: the ribbons hang loosely and sway. The dancers take hands and step round, each to the next
one's place, and the ribbons wind into a bright braid down the pole. They lift their hands and hold the moment, then
turn and step back the way they came, and the ribbons unwind to where they began.

In the art version neighbours hold a ribbon between them, so that ribbons run between people and never over a face.
A ribbon goes behind the people at the back wherever it would cross a face. Nobody stops behind the pole, and the two
at the back hold hands low, in a V: arms held level there would make a crossbar.
Everything changes on even frames only, so that each pose and each place of a ribbon lasts two frames or more."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import summer_kit as sk  # noqa: E402
from summer_kit import N, mix, noise, tone  # noqa: E402

SLUG = 'midsummer'
META = {"title": "Midsummer", "category": "holiday",
        "description": "Late sun on a flower meadow, and friends of all ages dance round the maypole until its ribbons "
                       "make a braid. #midsummer #summer #pixelart"}

# ---- when things happen (frames, all even)
HANDS, OUT, TOP, BACK, LOOSE = 6, 10, 22, 28, 42     # take hands, step out, the braid is done, step back, let go
STEPS = 7                                            # from one place in the ring to the next


def step_at(k):
    """How many steps round the dancers are: 0 to STEPS and back."""
    if k < OUT or k >= LOOSE:
        return 0
    if k < BACK:
        return min(STEPS, (k - OUT) // 2 + 1)
    return max(0, STEPS - 1 - (k - BACK) // 2)


class Plan:
    """Where things stand in each version. Angles run from 0 at the right, through 90 at the front."""

    def __init__(self, art):
        self.art = art
        self.horizon = 41 if art else 43
        self.sun = (10, 22, 11) if art else (5, 27, 9)
        self.wreath = (32, 9) if art else (32, 32)
        self.wide = 15 if art else 12                          # the wreath, across
        self.pole = (14, 52) if art else (36, 56)
        self.braid = (18, 30) if art else (39, 44)             # its first row, its last when it is wound
        self.ring = (32, 53.5, 21.5, 8.5) if art else (32, 57, 21, 6)
        self.size = 1.0 if art else 0.9
        if art:
            # nobody stops behind the pole, where it would hide a face
            self.angles = [[90, 101, 106, 118, 130, 142, 153, 163], [163, 174, 180, 196, 207, 219, 230, 241],
                           [241, 248, 250, 256, 287, 291, 295, 299], [299, 301, 328, 338, 348, 358, 368, 377],
                           [17, 27, 56, 64, 71, 78, 84, 90]]      # the last two pass each other in one step
            self.who = ['girl', 'woman', 'youth', 'grandma', 'man']
        else:
            self.angles = [[158, 168, 179, 190, 201, 214, 228, 241], [241, 248, 256, 289, 305, 326, 354, 382],
                           [22, 41, 60, 80, 100, 120, 139, 158]]
            self.who = ['man', 'woman', 'girl']

    def spot(self, i, step):
        """(x, sole, how near: -1 at the back to 1 at the front) of dancer i after `step` steps."""
        a = math.radians(self.angles[i][step])
        cx, cy, rx, ry = self.ring
        return cx + rx * math.cos(a), cy + ry * math.sin(a), math.sin(a)


# ---- the people

def look(skin, hair, top, under=None, long=False, tall=1.0):
    """skin, hair, top, under: ramps. Without `under` the top is a dress. long: hair to the shoulders."""
    return {'skin': skin, 'hair': hair, 'top': top, 'under': under, 'long': long, 'tall': tall}


PEOPLE = {
    'girl':    look('su_skin_a', 'su_hair_copper', 'su_yellow', long=True, tall=.70),
    'woman':   look('su_skin_c', 'su_hair_black', 'su_coral', long=True, tall=.97),
    'youth':   look('su_skin_b', 'su_hair_blond', 'su_violet', 'su_white', tall=.92),
    'grandma': look('su_skin_b', 'su_hair_grey', 'su_blue', tall=.90),
    'man':     look('su_skin_e', 'su_hair_black', 'su_white', 'su_blue', tall=1.04),
}
# Heads by size. p, y, w: the crown's flowers; g: its leaves; h: hair, f: skin, c: cheek, e: eye, m: mouth.
HEADS = {
    'big': ['.hhhhhh.',
            'hppgyygw',
            'gppgyyww',
            'hffffffh',
            'hfeffefh',
            'hfeffefh',
            'hcmffmch',
            '.ffmmff.',
            '..ffff..'],
    'mid': ['.hhhhhh.',
            'hppgyygw',
            'gppgyyww',
            'hffffffh',
            'hfeffefh',
            'hfeffefh',
            'hcmffmch',
            '.ffmmff.'],
    'far': ['.hhhh.',
            'ppgyyg',
            'hffffh',
            'feffef',
            'fmffmf',
            '.fmmf.'],
}
TURNED = {'hfeffefh': {-1: 'heffeffh', 1: 'hffeffeh'}}                # eyes to the left, or to the right
EYE = '#2A1022'
CROWN = {'p': '#FF6C94', 'y': '#FFDC50', 'w': '#FFFFFA', 'g': tone('su_leaf', 5.5)}


def scale(who, size, near):
    """How big a dancer is drawn: smaller towards the back of the ring, in three sizes."""
    return size * PEOPLE[who]['tall'] * (1 if near > -.15 else .86 if near > -.55 else .74)


def dancer(who, size, near, hands, pose, way, swing):
    """A dancer round (0, 0), the place between the feet, and how dear each pixel is to calm().
    hands: {side: (x, y)}, where each hand is; pose: the feet; way: -1, 0 or 1, where they look;
    swing: how far the skirt's hem swings."""
    g = PEOPLE[who]
    s = scale(who, size, near)
    skin, skin_d = tone(g['skin'], 7), tone(g['skin'], 4.8)
    top, top_d, top_l = tone(g['top'], 6.2), tone(g['top'], 4.4), tone(g['top'], 7.8)
    up = {'stand': (0, 0), 'left': (2, 0), 'right': (0, 2)}[pose]
    fig = {}
    hip, shoulder, spread = -6.5 * s, -12.6 * s, 2.0 * max(.8, s)
    under = g['under']
    for n, side in enumerate((-1, 1)):
        foot = (side * spread * 1.15, -1 - up[n])
        leg = tone(under, 5.5 if side < 0 else 4.2) if under else (skin if side < 0 else skin_d)
        fig.update(sk.thick([(side * spread * .9, hip), foot], leg, 2.9 * s if under else 1.9))
        shoe = tone('su_wood', 3.2)
        for i in (0, 1):
            fig[(math.floor(foot[0]) + i, -up[n])] = shoe
    hem = hip if under else -3.6 * s
    for y in range(math.floor(shoulder), math.ceil(hem) + 1):
        u = (y - shoulder) / (hem - shoulder)
        waist = .42
        half = (2.9 if under else 2.7 - 1.0 * (u / waist) if u < waist else 1.9 + 3.4 * (u - waist) / (1 - waist)) * max(.82, s)
        mid = 0 if under or u < waist else swing * (u - waist) / (1 - waist)
        for x in range(-9, 10):
            if abs(x - mid) <= half:
                v = (x - mid) / half
                c = top_l if v < -.45 else top_d if v > .4 else top
                if not under and u > .62 and abs(v - .05) < .12:
                    c = top_d                                       # a fold
                if not under and abs(u - waist) < .5 / (hem - shoulder):
                    c = tone(g['top'], 3.6)                         # a sash
                fig[(x, y)] = c
    for side, (hx, hy) in hands.items():
        sx, sy = side * 2.7 * max(.8, s), shoulder + .9
        ex, ey = (sx + hx) / 2, (sy + hy) / 2 + 1.6                 # the elbow hangs a little
        w = 2.1 if s > .7 else 1.7
        fig.update(sk.thick([(sx, sy), (ex, ey), (hx, hy)], skin if side < 0 else skin_d, w))
        fig.update(sk.thick([(sx, sy), (sx + (ex - sx) * .6, sy + (ey - sy) * .6)], top_l if side < 0 else top_d, w + .5))
    kind = 'big' if near > -.15 and size == 1 else 'mid' if near > -.55 and size == 1 or near > .1 else 'far'
    rows = HEADS[kind]
    wide, tall = len(rows[0]), len(rows)
    x0, y0 = -(wide // 2), math.floor(shoulder) + 1 - tall
    pal = dict(CROWN, h=tone(g['hair'], 5), f=skin, c=mix(skin, '#F0607C', .32), e=EYE,
               m=mix(tone(g['skin'], 3.6), '#D03048', .55))
    if g['long']:
        for side, x in ((-1, x0), (1, x0 + wide - 1)):
            for y in range(y0 + 2, y0 + tall + (3 if kind == 'big' else 2)):
                fig[(x, y)] = tone(g['hair'], 5.6 if side < 0 else 4)
                if y >= y0 + tall - 2:
                    fig[(x + side, y)] = tone(g['hair'], 5 if side < 0 else 4)
    worth = {}
    for j, row in enumerate(rows):
        row = TURNED.get(row, {}).get(way, row)
        for i, ch in enumerate(row):
            if ch == 'h' and under and j >= 5:
                ch = 'f'                                            # short hair ends above the cheeks
            if ch in pal:
                fig[(x0 + i, y0 + j)] = pal[ch]
                worth[(x0 + i, y0 + j)] = sk.EYES if ch in 'em' else sk.HEAD
    fig = {(round(x), round(y)): c for (x, y), c in fig.items()}
    hair = {tone(g['hair'], v) for v in (4, 5, 5.6)}
    spare = {EYE, pal['m'], *CROWN.values(), *hair}
    out = sk.outlined(sk.rim(fig, spare=spare, amount=.3))
    return out, {q: worth.get(q, sk.BODY) for q in out}


# ---- the pole, its wreath and its ribbons

RIBBONS = [('#FF7058', '#C8384C'), ('#FFD838', '#D08C20'), ('#58B4F0', '#2C74C4'), ('#FFFFFA', '#B8A8D0')]


def ribbon(start, end, sag, pair):
    """A ribbon 2 px wide, light above and shaded below, hanging `sag` px under the straight line."""
    (xa, ya), (xb, yb) = start, end
    n = 80
    pts = [(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n + 4 * sag * (i / n) * (1 - i / n)) for i in range(n + 1)]
    light, dark = {}, {}
    for (x, y), (x2, y2) in zip(pts, pts[1:]):
        q = (math.floor(x + .5), math.floor(y + .5))
        light[q] = pair[0]
        flat = abs(x2 - x) > abs(y2 - y)
        dark[(q[0], q[1] + 1) if flat else (q[0] + (1 if xb >= xa else -1), q[1])] = pair[1]
    return {**dark, **light}


def pole(plan):
    """The pole: pale wood wound with leaves, a flower here and there."""
    d = {}
    y0, y1 = plan.pole
    cx = plan.wreath[0]
    for y in range(y0, y1 + 1):
        for x in range(cx - 2, cx + 3):
            if abs(x - cx) == 2:
                d[(x, y)] = tone('su_leaf', 1.2)
            else:
                turn = (y + 2 * (x - cx)) % 8
                d[(x, y)] = tone('su_leaf', 6.5 - (x - cx)) if turn < 5 else tone('su_wood', 8 - (x - cx))
    for i, y in enumerate(range(y0 + 14 if plan.art else y0 + 10, y1 - 3, 6)):
        x = cx - 2 if i % 2 else cx + 1
        c = (CROWN['p'], CROWN['w'], CROWN['y'])[i % 3]
        d.update({(x + a, y + b): c for a in (0, 1) for b in (0, 1)})
    return d


def braid(plan, down):
    """The ribbons wound round the pole from under the wreath to row `down`."""
    d = {}
    cx = plan.wreath[0]
    for y in range(plan.braid[0], down + 1):
        for x in range(cx - 2, cx + 3):
            if abs(x - cx) == 2:
                d[(x, y)] = sk.INK
            else:
                pair = RIBBONS[((y + x - cx) // 3) % 4]
                d[(x, y)] = pair[1] if x - cx == 1 else pair[0]
    return d


def wreath(plan):
    """One round wreath of leaves, thick with flowers, standing on the pole: the sky shows through it."""
    cx, cy = plan.wreath
    r = plan.wide / 2
    d = {}
    mid = r - 2.1
    n = 14 if plan.art else 10
    for i in range(n):                                              # tufts of leaves make a soft edge
        t = 2 * math.pi * i / n
        x, y = round(cx + mid * math.cos(t)), round(cy + mid * math.sin(t))
        for p in (-1, 0, 1):
            for q in (-1, 0, 1):
                d[(x + p, y + q)] = tone('su_leaf', 6.2 - .9 * (p + q) - 1.4 * math.sin(t))
    cs = [(CROWN['p'], CROWN['y']), (CROWN['w'], '#FFC040'), (CROWN['y'], '#E87038'), (tone('su_coral', 6), '#FFE890')]
    n, big = (8, 1) if plan.art else (7, 0)
    for i in range(n):                                              # blossoms: 3 px with a heart, or 2 px
        t = 2 * math.pi * (i + .5) / n
        x, y = cx + (mid + .3) * math.cos(t), cy + (mid + .3) * math.sin(t)
        c, heart = cs[(i * 3) % 4]
        if big:
            x, y = round(x), round(y)
            d.update({(x + p, y + q): c for p in (-1, 0, 1) for q in (-1, 0, 1)})
            d[(x, y)] = heart
            d[(x + 1, y + 1)] = mix(c, '#A03860', .35)
        else:
            x, y = round(x - .5), round(y - .5)
            d.update({(x + p, y + q): c for p in (0, 1) for q in (0, 1)})
    out = sk.outlined(d, tone('su_leaf', .6))
    if not plan.art:                                                # the small wreath's hole is square, not a cross
        out.update({(cx + p, cy + q): sk.stops_colour(sk.SKIES['late sun'], cy) for p in (-1, 0, 1) for q in (-1, 0, 1)})
    return out


# ---- the meadow

def sky(plan, level):
    """The sky and the sun; level: how far its glow has swelled, 0 to 1."""
    f = sk.ground(sk.SKIES['late sun'])
    sx, sy, d = plan.sun
    r = d / 2
    for (x, y), c in list(f.items()):
        here = level if plan.art or not sk.near_calm(x, y) else 0
        far = math.hypot(x - sx, y - sy)
        for reach, a in ((r + 1.8, .62), (r + 4.2, .40), (r + 7.4, .2)):
            if far <= reach + 1.6 * here:
                f[(x, y)] = mix(c, '#FFF3B4' if y < 60 else c, min(1, a * (1 + .45 * here)))
                break
    sk.lay(f, {q: '#FFFBE0' for q in sk.disc(sx, sy, d)}, {q: '#FFF3B8' for q in sk.ring(sx, sy, d)})
    return f


def land(plan):
    """Far hills, a line of round trees, the meadow and its flowers."""
    d, h = {}, plan.horizon
    for x in range(N):
        far = h - 4 - 3 * math.sin((x + 8) / 11) - 1.5 * math.sin(x / 5 + 1)
        for y in range(math.floor(far), h + 1):
            d[(x, y)] = mix('#E8A49C', '#F2C49C', (y - far) / 8) if y > far + 1 else '#F0B09C'
    for cx, up, r in ((1, 1, 3), (6, 2, 3), (18, 1, 3), (23, 2, 3), (42, 2, 3), (47, 1, 3), (53, 3, 4), (60, 4, 5)):
        for y in range(h - up - r, h + 2):
            for x in range(cx - r, cx + r + 1):
                q = math.hypot(x - cx, min(0, y - h + up))
                if q <= r + .2 and 0 <= x < N:
                    d[(x, y)] = '#A8B868' if x <= cx - 1 and q > r - 1.4 else '#7C9C5C'
    for y in range(h, N):
        for x in range(N):
            u = (y - h) / (N - h)
            s = 8.2 - 2.3 * u + .5 * math.sin(x / 9 + y / 3.5)
            d[(x, y)] = mix(tone('su_grass', round(s * 3) / 3), '#FFE08C', .25 * (1 - u))
    put = []
    for i in range(900):
        x, y = int(noise(i, 1) * N), h + 2 + int(noise(i, 2) ** .8 * (N - h - 2))
        if len(put) < 58 and all(abs(x - a) + 1.4 * abs(y - b) > 5 for a, b in put):
            put.append((x, y))
    for i, (x, y) in enumerate(put):
        c = (CROWN['w'], CROWN['p'], '#FFE45C', '#B48CE8', '#FF8468')[int(noise(i, 3) * 5)]
        c = mix(c, d[(x, y)], .15)
        near = y > h + 9
        d[(x, min(63, y + (2 if near else 1)))] = tone('su_leaf', 4.5)
        for a in (0, 1):
            d[(x + a, y)] = c
            if near and y + 1 < N:
                d[(x + a, y + 1)] = mix(c, '#904070', .22)
    return {q: c for q, c in d.items() if 0 <= q[0] < N and 0 <= q[1] < N}


PETALS = {True: [(21, 17, 0, 1), (46, 13, 6, -1), (40, 19, 24, 1), (17, 24, 30, 1), (57, 20, 16, -1)],
          False: [(22, 40, 0, 1), (43, 40, 14, -1), (60, 22, 4, -1), (3, 12, 20, 1), (56, 30, 30, 1)]}


def petals(plan, k):
    """Petals that let go of the wreath and the trees, falling a pixel every second frame."""
    d = {}
    for i, (x, y, since, way) in enumerate(PETALS[plan.art]):
        age = ((k - since) % 48) // 2
        if age < 17:
            px = x + way * ((age + 1) // 3) + (age // 3) % 2
            py = y + age
            for a in (0, 1):
                if plan.art or not sk.near_calm(px + a, py):
                    d[(px + a, py)] = '#FF8CAC' if i % 2 else '#FFB4C4'
    return d


# ---- a frame

def hold_hands(plan, k, spots, heights):
    """Where each dancer's hands are, {i: {side: (x, y) from the feet}}, and where each ribbon ends."""
    n, step = len(spots), step_at(k)
    joined = HANDS <= k < LOOSE + 2
    high = TOP <= k < BACK
    lift = -5 if high else -1.5 if joined and (k // 2) % 2 else -.5 if joined else 1.5
    hands, ends = {i: {} for i in range(n)}, []
    if plan.art:
        for i in range(n):
            j = (i + 1) % n                                         # the next one round, to the left at the front
            (xa, ya, _), (xb, yb, _) = spots[i], spots[j]
            right = 1 if xb > xa else -1
            mx, my = (xa + xb) / 2, (ya + heights[i] + yb + heights[j]) / 2 + lift
            if max(spots[i][2], spots[j][2]) < -.5:                 # behind the pole: hands low, in a V, as arms held
                my = (ya + heights[i] + yb + heights[j]) / 2 + 6    # level would make a crossbar
            if k < HANDS or k >= LOOSE + 2:                         # apart: one hand holds a ribbon, one hangs
                a = (xa + right * 7.5, ya + heights[i] - .5)
                hands[i][right] = (a[0] - xa, a[1] - ya)
                ends.append((a, i))
                hands[j].setdefault(-right, (-right * 4.2, heights[j] + 6.5))
            else:
                for q, side in ((i, right), (j, -right)):
                    hands[q][side] = (mx - spots[q][0], my - spots[q][1])
                ends.append(((mx, my), i))
        return hands, ends, joined
    for i, (x, y, _) in enumerate(spots):
        side = 1 if x < plan.wreath[0] else -1
        a = (side * 6, heights[i] + (3 if joined else 1))           # low, so that no ribbon runs level from the pole
        hands[i][side] = a
        if high:
            hands[i][-side] = (-side * 6.5, heights[i] - 3)
        elif joined and step:
            hands[i][-side] = (-side * 5.5, heights[i] + 3 + (k // 2) % 2)
        else:
            hands[i][-side] = (-side * 4, heights[i] + 5.5)
        ends.append(((x + a[0], y + a[1]), i))
    return hands, ends, joined


PLANS = {art: Plan(art) for art in (False, True)}
LAND = {art: land(PLANS[art]) for art in PLANS}


def frame(k, art):
    k = k // 2 * 2
    plan, step = PLANS[art], step_at(k)
    level = round(6 * (.5 - .5 * math.cos(2 * math.pi * k / 48))) / 6
    f = sky(plan, level)
    sk.lay(f, LAND[art])
    n = len(plan.who)
    spots = [plan.spot(i, step) for i in range(n)]
    spots = [(round(x), round(y), near) for x, y, near in spots]
    for x, y, near in spots:                                        # long soft shadows, away from the sun
        for a in range(-4, 11):
            for b in (0, 1):
                q = (x + a + b, y + b)
                if q in f and q[1] >= plan.horizon and abs(a - 3) < 7 - 2 * b:
                    f[q] = mix(f[q], '#2C6A4C', .42)
    moving = OUT <= k < TOP or BACK <= k < LOOSE
    way = -1 if OUT <= k < TOP else 1 if BACK <= k < LOOSE else 0
    feet = ('left', 'right')[(k // 2) % 2] if moving else 'stand'

    def heights(i):                                                 # a dancer's shoulders, from the feet
        return -12.6 * scale(plan.who[i], plan.size, spots[i][2])
    hands, ends, joined = hold_hands(plan, k, spots, [heights(i) for i in range(n)])
    first, last = plan.braid
    down = first - 1 + round((last - first + 1) * step / STEPS)
    cx, cy = plan.wreath
    sway = (0, 1, 1, 0, -1, -1)[(k // 4) % 6] if not joined else 0
    front, behind = [], []
    for end, i in ends:
        u = (end[0] - cx) / 22
        reach = max(-1, min(1, u * 1.6)) * .72                      # tied round the lower half of the wreath
        start = (cx + reach * plan.wide / 2, cy + plan.wide / 2 * math.sqrt(1 - reach ** 2) - 1) if step == 0 else \
                (cx + (2 if u > 0 else -2), down + 1)
        sag = (3.5 if art else 2) + sway if not joined else 1.2 if step else 2
        px = ribbon(start, end, sag, RIBBONS[i % 4 if i < 4 else 1])
        near = max(spots[i][2], spots[(i + 1) % n][2]) > .5
        clear = not any(abs(x - a) < 6 and y + heights(j) - 8 < b < y + heights(j) + 2
                        for a, b in px for j, (x, y, back) in enumerate(spots) if back < 0)
        (front if near and clear else behind).append(px)            # in front, but never over a face
        if not art and i == 2:                                      # the small girl has two
            side = 1 if u > 0 else -1
            behind.append(ribbon((start[0] + side * (2 if not step else 0), start[1] - (1 if not step else 2)), end,
                                 sag - 3.2, RIBBONS[3]))
    worth = {}
    sk.lay(f, petals(plan, k), *behind)

    def person(i):
        x, y, near = spots[i]
        turn = way if near > 0 else -way
        px, dear = dancer(plan.who[i], plan.size, near, hands[i], feet, turn, -turn * 1.4)
        sk.lay(f, sk.moved(px, x, y))
        worth.update({(x + a, y + b): w for (a, b), w in dear.items()})
    order = sorted(range(n), key=lambda i: spots[i][2])
    for i in order:
        if spots[i][2] < 0:
            person(i)
    sk.lay(f, pole(plan), braid(plan, down) if step else {}, wreath(plan), *front)
    for i in order:
        if spots[i][2] >= 0:
            person(i)
    return f, worth


KEEP = {sk.INK, EYE, *CROWN.values(), *(c for pair in RIBBONS for c in pair)}
KEYS = (0, 8, 10, 14, 18, 24, 32, 42)

if __name__ == '__main__':
    problems, code = sk.build(SLUG, frame, META, text='dark', keep=KEEP)
    sk.review(SLUG, KEYS)
    sk.finish(problems, code)
