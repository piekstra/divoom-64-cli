"""voyage-to-the-moon: Voyage to the Moon, in Film III: Out There.

The picture. After Georges Melies, A Trip to the Moon (1902), drawn afresh as a paper stage. A big
plaster moon with heavy brows, a round nose and plump cheeks hangs before a painted sky, among
cut-out clouds on rods, hand-cut stars and a comet on strings. All of it is in silver and sepia, as
on old film, with two touches of hand tinting: the stars are pale yellow and the cheeks rose.

Face and art. The art version has the whole moon among the clouds. On the face the moon rises from the
bottom edge, below the clock, with its eyes, nose and mouth in view; stars and clouds keep to the sides.

The loop, 48 frames at 200 ms. The moon is drowsy. It sees a stubby riveted shell come round in an
arc, and the shell lands in its eye with a puff of plaster. The moon winces, holds it, fills its cheeks
and blows; the shell pops out and drops away, the moon glowers after it, and dozes off again. The
clouds slide by a pixel or two on their rods.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, mix, ot  # noqa: E402

SLUG = 'voyage-to-the-moon'
FRAMES, SPEED = 48, 200
META = {"title": "Voyage to the Moon", "category": "creative",
        "description": "After Georges Méliès, A Trip to the Moon (1902). A riveted shell lands in the eye of a grumpy "
                       "plaster moon, which puffs out its cheeks and blows it away. #moon #silentfilm #pixelart"}

ok.register_ramps({name: ok.make_ramp(keys) for name, keys in {
    'ot_voyage_plaster': ['#1A120E', '#4A3A2C', '#8C7A62', '#CDBD9C', '#FFF8E2'],
    'ot_voyage_paper':   ['#14100E', '#3A322C', '#70675C', '#ABA394', '#E4DECE'],
    'ot_voyage_shell':   ['#12141A', '#3C424C', '#78828C', '#B4BEC4', '#F4FAFA'],
}.items()})
STAR, STAR_LOW, ROSE, INK, WHITE = '#F4DC84', '#B8944C', '#E0806C', '#1E120E', '#FFF8E2'
FOLD = '#3A281E'
SKY = [(0, '#1C1511'), (24, '#271D17'), (44, '#3A2C22'), (63, '#4C3B2D')]


class Place:
    """Where things are. mx, my, r: the moon; way: the shell's path as a start, a bend and an end."""

    def __init__(self, art):
        self.art = art
        if art:
            self.mx, self.my, self.r = 29, 35, 20.0
            start, bend = (74, 18), (60, 10)
        else:
            self.mx, self.my, self.r = 30, 49, 22.0
            start, bend = (75, 41), (58, 33)
        self.eye = (self.mx + 9, self.my - 4)
        self.way = (start, bend, (self.eye[0] + 4, self.eye[1] - 2.6))


# ---- time: everything changes on even frames only, so that each pose of the shell is held for two. Held for one,
# its hatch and rivets would flicker over whatever they pass.

# the moon's faces, each held: drowsy, sees it, winces, winces harder, fills its cheeks, blows, glowers
FACES = [(0, 'drowsy'), (10, 'sees'), (18, 'wince'), (22, 'bear'), (26, 'fill'), (28, 'full'), (32, 'blow'),
         (36, 'glower'), (42, 'drowsy')]
FLY, LAND, FULL, POP = 8, 18, 28, 32
SLIDE = [(0, 0), (4, 1), (14, 2), (26, 1), (44, 0)]
PATH = (0.12, 0.34, 0.55, 0.74, 0.89)        # how far along its arc the shell is in each pose


# ---- the moon: a ball of plaster with a face modelled in it, lit from the upper left

# bumps as (u, v, how wide, how tall, height), all from the moon's middle
BASE = [(0, -3, 2.2, 4, 1.4), (0, 15.5, 5, 3, 1.6), (-8, -4, 4.2, 3.2, 1.2),
        (-8.5, -9, 6, 2.2, 1.2), (8.5, -9, 6, 2.2, 1.2), (-4, -16, 4, 2.4, 0.9)]
CRATERS = [(4.5, -15, 2.9), (-9.5, -14, 1.9), (-2.5, -16.5, 1.2), (-16.5, 1, 1.5)]
CHEEKS = {'drowsy': (5.2, 4.4, 2.2), 'sees': (5.2, 4.4, 2.2), 'wince': (5.6, 4.6, 3.2), 'bear': (5.8, 4.8, 3.4),
          'fill': (6.2, 5.4, 4.4), 'full': (6.8, 6.2, 5.6), 'blow': (5.0, 4.4, 2.6), 'glower': (5.2, 4.4, 2.4)}


@functools.lru_cache(maxsize=None)
def plaster(art, look):
    """The moon's surface under one expression: {(x, y): (step, rose, part)}."""
    pl = PLACES[art]
    wide, tall, high = CHEEKS[look]
    bumps = BASE + [(s * 11.5, 6.5, wide, tall, high) for s in (-1, 1)]
    if look not in ('wince', 'bear', 'fill', 'full'):
        bumps = bumps + [(9, -4, 4.2, 3.2, 1.2)]
    out = {}
    for y in range(N):
        for x in range(N):
            u, v = x - pl.mx, y - pl.my
            d = math.hypot(u, v)
            part = max(0.0, min(1.0, pl.r + 0.5 - d))
            if not part:
                continue
            over = max(1.0, d / (pl.r * 0.995))
            nx, ny = u / pl.r / over, v / pl.r / over
            nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
            nx, ny = nx * 0.8, ny * 0.8
            for a, b, w, h, up in bumps:
                g = up * math.exp(-((u - a) / w) ** 2 - ((v - b) / h) ** 2)
                nx += g * 2 * (u - a) / w ** 2 * 0.8
                ny += g * 2 * (v - b) / h ** 2 * 0.8
            size = math.sqrt(nx * nx + ny * ny + nz * nz)
            lit = (-0.46 * nx - 0.60 * ny + 0.66 * nz) / size
            step = 3.6 + 5.7 * max(-0.2, lit)
            for a, b, r in CRATERS:     # a shallow bowl: its near wall in shade, its far lip in light
                e, way = math.hypot(u - a, v - b), ((u - a) * 0.6 + (v - b) * 0.8)
                if e < r:
                    step += -1.9 + 1.2 * way / r
                elif e < r + 1.1:
                    step += 0.9 * way / r
            # the shadow the nose throws
            step -= 2.0 * math.exp(-((u - 1.6) / 4.6) ** 2 - ((v - 6.2) / 2.0) ** 2)
            rose = max(0.0, 1 - math.hypot((abs(u) - 11.8) / (wide + 0.6), (v - 6.5) / (tall + 0.4))) ** 0.7
            out[(x, y)] = (round(max(1.2, min(9.8, step)) * 2) / 2, round(rose * 6) / 6, part)
    return out


# the left eye's pictures; the right one's is the mirror, but that both look the same way
EYES = {
    'drowsy': (-4, -2, ['.hhhhhh.', 'hhhhhhhh', 'kkkkkkkk', '.wiiiiw.', '..mmmm..']),
    'sees':   (-4, -4, ['..mmmm..', '.kkkkkk.', 'kwwwiikk', 'mwwwiiwm', '.wwwiiw.', '..mmmm..']),
    'wince':  (-4, -2, ['kk......', '.kkkk...', '...kkkk.', '.kkkk...', 'kk......']),
    'glower': (-4, -2, ['hhhhhh..', 'kkkkhhhh', '.wwkkkkk', '.wwwiiw.', '..mmmm..']),
}
MOUTHS = {
    'drowsy': (-7, 10, ['....kkkkkkk....', '.kkk.......kkk.', 'kk...lllll...kk', '.....mmmmm.....']),
    'sees':   (-5, 10, ['..kkkkkkk..', '.kk.....kk.', 'kk.lllll.kk', '...mmmmm...']),
    'wince':  (-7, 9, ['.........kkkk..', '.kkk....kk..kk.', 'kk.kk..kk....kk', '....kkkk..ll...', '..llll...mm....', '...mmm.........']),
    'bear':   (-7, 9, ['..........kkkk.', 'kkkk....kkk..kk', 'k..kk..kk.....k', '....kkkk..ll...', '..llll...mm....', '...mmm.........']),
    'fill':   (-5, 8, ['m.........m', 'm..lllll..m', 'mk.......km', '..kkkkkkk..', '...lllll...', '...mmmmm...']),
    'full':   (-5, 8, ['m.........m', 'm...lll...m', 'm..lllll..m', 'm..kkkkk..m', 'm..lllll..m', '.m..lll..m.', '....mmm....']),
    'blow':   (-3, 8, ['..lll..', '.lkkkl.', 'lkkkkkl', 'lkkkkkl', '.lkkkl.', '..mmm..']),
    'glower': (-7, 10, ['...kkkkkkkkk...', '.kkk.......kkk.', 'kk...lllll...kk', '.....mmmmm.....']),
}
# the brows: the outer end, the inner end and how thick, for each side
BROWS = {
    'drowsy': (((-13, -8), (-4, -7.5)), ((13, -8), (4, -7.5))),
    'sees':   (((-13, -8.5), (-4, -9.5)), ((13, -10), (4, -10))),
    'wince':  (((-13, -8.5), (-3, -5.5)), ((13, -10), (3, -6))),
    'glower': (((-13, -9.5), (-3, -6)), ((13, -9.5), (3, -6))),
}


def brow(f, pl, ends, stepped=0.0):
    (xa, ya), (xb, yb) = ends
    px = set()
    for i in range(25):
        t = i / 24
        x, y = xa + (xb - xa) * t, ya + (yb - ya) * t - 1.4 * math.sin(math.pi * t)
        half = 0.7 + 0.9 * ease(t * 2.2)
        for j in range(-2, 3):
            if abs(j) <= half:
                px.add((math.floor(pl.mx + x + 0.5), math.floor(pl.my + y + j + 0.5)))
    for x, y in sorted(px):
        top, foot = (x, y - 1) not in px, (x, y + 1) not in px
        ok.lay(f, {(x, y): ot('ot_voyage_plaster', 4.6 if top else 1.8 if foot else 3.2)})


NOSE = ['...bbbb...', '..baaabc..', '.baaaabcc.', '.baaabbcd.', '.bbbbbccd.', 'cbbbbccdde', 'dcbccccdee', '.deeddeed.']


def nose(f, pl):
    """A round ball of a nose, with a wing on each side."""
    tones = {'a': 9.8, 'b': 8.2, 'c': 6.8, 'd': 5.0, 'e': 3.0}
    ok.lay(f, ok.sprite(NOSE, {ch: ot('ot_voyage_plaster', step) for ch, step in tones.items()}, pl.mx - 4, pl.my - 1))


def lids(f, pl, out):
    """The eye squeezed shut round the shell: a dark fold, puffed lids and creases that run out from them."""
    def fold(u, v):
        if ((u + 0.8) / 1.9) ** 2 + (v / 4.6) ** 2 < 1:
            return FOLD
        if ((u + 0.8) / 4.3) ** 2 + (v / 6.8) ** 2 < 1:
            return ot('ot_voyage_plaster', 8.6 if v < 1.5 else 7.4)
        return None
    ok.lay(f, ok.turned(pl.eye[0] + 0.5 + out, pl.eye[1] - out, TILT, fold, 9))


def moon(f, pl, look, stuck, out):
    for q, (step, rose, part) in plaster(pl.art, look).items():
        c = ot('ot_voyage_plaster', step)
        glaze(f, q, mix(c, ROSE, 0.42 * rose), part)
    ink = {'k': INK, 'i': '#3A2418', 'w': WHITE, 'h': ot('ot_voyage_plaster', 8.6), 'm': ot('ot_voyage_plaster', 4.0), 'l': ot('ot_voyage_plaster', 7.4)}
    shut = look in ('wince', 'bear', 'fill', 'full', 'blow')
    eye = 'wince' if shut else look
    brows = BROWS[eye]
    x0, y0, rows = EYES[eye]
    ok.lay(f, ok.sprite(rows, ink, pl.mx - 8 + x0, pl.my - 4 + y0))
    other = [row if eye == 'sees' else row[::-1] for row in rows]
    if stuck:
        lids(f, pl, out)
    else:
        ok.lay(f, ok.sprite(other, ink, pl.eye[0] + x0 + 1, pl.eye[1] + y0))
    nose(f, pl)
    x0, y0, rows = MOUTHS[look]
    ok.lay(f, ok.sprite(rows, ink, pl.mx + x0, pl.my + y0))
    for ends in brows:
        brow(f, pl, ends)


# ---- the shell

def shell_shape(angle, buried):
    """A stubby riveted shell, its nose at u = 8; lit from the upper left whatever its angle."""
    a = math.radians(angle)
    side = -0.6 * math.sin(a) * 1.0 - 0.8 * math.cos(a)    # how far the side v > 0 faces the light

    def shape(u, v):
        if u > 8.4 or (buried and u > 4.0):
            return None
        back = math.hypot((u + 8.4) / 1.9, v / 4.5)     # its flat back, a little towards us
        if back <= 1:
            return ot('ot_voyage_shell', 3.6 if back < 0.66 else 7.6)
        half = 4.2 if u < -1 else 4.2 * math.sqrt(max(0.0, 1 - ((u + 1) / 9.4) ** 1.8))
        if u < -6.6:
            half = 4.6
        if u < -8.4 or abs(v) > half:
            return None
        n = v / max(half, 0.1) * (1 if side > 0 else -1)
        step = 6.6 + 2.6 * n if n > -0.3 else 5.2 + 1.8 * n
        if -6.6 <= u < -5.7 or 1.4 <= u < 2.3:
            step -= 1.6
        return ot('ot_voyage_shell', round(max(2.5, min(9.2, step)) * 2) / 2)
    return shape


@functools.lru_cache(maxsize=None)
def shell_pose(angle, size, buried):
    """The shell round (0, 0): each pixel takes what most of it shows, with a dark edge round it."""
    shape, votes = shell_shape(angle, buried), {}
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            def small(u, v):
                return shape(u / size, v / size)
            for q, c in ok.turned(i / 3, j / 3, angle, small, 12).items():
                votes.setdefault(q, []).append(c)
    px = {q: max(sorted(set(cs)), key=cs.count) for q, cs in votes.items() if len(cs) >= 5}
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def at(u, v):
        return math.floor((u * c + v * s) * size + 0.5), math.floor((v * c - u * s) * size + 0.5)
    for d, step in ((4, 8.6), (2, 3.6)):        # the little round hatch
        for q in ok.disc(*at(-2.4, 0), d):
            px[q] = ot('ot_voyage_shell', step)
    for q in (at(1.8, -2.4), at(1.8, 0), at(1.8, 2.4), at(-6.1, -3), at(-6.1, 0), at(-6.1, 3)):     # rivets
        if q in px:
            px[q] = ot('ot_voyage_shell', 8.6)
    edge = {(a + i, b + j): ot('ot_voyage_shell', 1.2) for a, b in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if (a + i, b + j) not in px}
    return edge, px


TILT = 215      # the way its nose points as it lands: down to the left
DROP = [(2, 218), (4, 234), (6, 250), (99, 264)]


def shell_at(k, pl):
    """(x, y, angle, size, buried) or None."""
    (xa, ya), (xb, yb), (xc, yc) = pl.way
    if FLY <= k < LAND:
        pose = (k - FLY) // 2
        t = PATH[pose]
        x = (1 - t) ** 2 * xa + 2 * t * (1 - t) * xb + t * t * xc
        y = (1 - t) ** 2 * ya + 2 * t * (1 - t) * yb + t * t * yc
        return x, y, (166, 178, 192, 204, 212)[pose], (0.8, 0.85, 0.9, 0.95, 1.0)[pose], False
    if LAND <= k < POP:
        out = int(k >= FULL)
        return xc + out, yc - out, TILT, 1.0, True
    i = (k - POP) // 2 * 2
    if 0 <= i < 11:
        x, y = xc + 4 + 2.1 * i, yc - 3.5 - 0.9 * i + 0.62 * i * i
        return (x, y, [a for to, a in DROP if i < to][0], 1.0, False) if y < N + 10 else None
    return None


def shell(f, pl, k):
    at = shell_at(k, pl)
    if not at:
        return
    x, y, angle, size, buried = at
    edge, px = shell_pose(angle, size, buried)
    x, y = math.floor(x + 0.5), math.floor(y + 0.5)
    ok.lay(f, {(x + a, y + b): c for (a, b), c in edge.items()}, {(x + a, y + b): c for (a, b), c in px.items()})


def dust(f, pl, k):
    """The puffs of plaster it knocks off the moon."""
    x, y = pl.eye
    if LAND <= k < LAND + 6:
        t = ((k - LAND) // 2 + 1) / 4
        for a, b, way, r in ((2, -11, -1, 1.6), (12, 4, 1, 2.0), (6, -13, 0, 1.2)):     # off the moon's edge, over dark sky
            ok.soft_disc(f, x + a + 3 * way * t, y + b - 3 * t, r + 1.2 * t, '#E8DCC0', 0.8 * (1 - t), 1.4)


# ---- the paper stage

def cloud(f, lobes, foot, rods, slide, step=7.0, where=None):
    """A cut-out cloud: lobes (x, y, r) above a flat foot, with a pale cut edge, a painted curl in
    each lobe and a shadow on what is behind it. rods: (x, from y, to y)."""
    def inside(x, y):
        return y <= foot and any(math.hypot(x - a - slide, y - b) <= r + 0.3 for a, b, r in lobes)
    px = [(x, y) for y in range(N) for x in range(N) if inside(x, y) and (where is None or where(x, y))]
    for x, ya, yb in rods:
        for y in range(ya, yb + 1):
            ok.lay(f, {(x + slide, y): ot('ot_voyage_paper', 4.6)})
    solid = set(px)
    for x, y in px:
        if (x + 1, y + 1) not in solid:
            glaze(f, (x + 1, y + 1), '#0C0806', 0.55)
    for x, y in px:
        a, b, r = [l for l in lobes if math.hypot(x - l[0] - slide, y - l[1]) <= l[2] + 0.3][-1]
        dx, dy = (x - a - slide) / r, (y - b) / r
        s = step - 2.4 * (y - b + r) / (2 * r)
        far = math.hypot(dx, dy) * r
        if far > r - 0.75 and dy < 0.3:
            s = step + 1.8 - 1.2 * max(0, dx)            # the cut edge of the card catches the light
        elif abs(far - (r - 2.6)) < 0.5 and dx > 0.1 and -0.75 < dy < 0.2:
            s -= 1.3                                    # a painted curl
        if y == foot and foot < N - 1:
            s = step - 3.2
        ok.lay(f, {(x, y): ot('ot_voyage_paper', round(max(1, s) * 2) / 2)})


STAR_BIG = ['...a...', '...a...', '.aaaaab', 'aaaaabb', '.aaaab.', '.aabbb.', '.b...b.']
STAR_MID = ['..a..', 'aaaab', '.aab.', '.b.b.']


def star(f, x, y, rows, string=None):
    if string is not None:
        for j in range(string, y):
            ok.lay(f, {(x + len(rows[0]) // 2, j): ot('ot_voyage_paper', 3.4)})
    ok.lay(f, ok.sprite(rows, {'a': STAR, 'b': STAR_LOW}, x, y))


def comet(f, x, y):
    """A paper comet on two strings: a star with three tails of card."""
    for a, to in ((x + 3, y), (x + 14, y + 2)):
        for j in range(0, to):
            ok.lay(f, {(a, j): ot('ot_voyage_paper', 3.4)})
    for step, end, sag in ((4.6, (19, 8.4), 0), (6.4, (23, 4.4), 0), (8.2, (19, 1.6), 0)):
        for i in range(60):
            t = i / 59
            cx, cy = x + 3 + (end[0] - 3) * t, y + 3.4 + (end[1] - 3.4) * t + sag * math.sin(math.pi * t)
            for q in ok.disc(math.floor(cx + 0.5), math.floor(cy + 0.5), 3 if t < 0.5 else 2 if t < 0.85 else 1):
                ok.lay(f, {q: ot('ot_voyage_paper', step - 0.8 * t)})
    star(f, x, y, STAR_BIG)


def backcloth(pl):
    """The painted sky: sepia, with broad brushwork that is too soft to see beside the clock."""
    f = ok.ground(SKY)
    for x, y in list(f):
        d = math.hypot((x - pl.mx), (y - pl.my))
        glaze(f, (x, y), '#8A7050', 0.34 * max(0.0, 1 - (d - pl.r) / 15) * (1 if pl.art else ease((y - 20) / 22)))
    if pl.art:
        comet(f, 4, 4)
        star(f, 31, 3, STAR_MID, 0)
        star(f, 53, 2, STAR_BIG, 0)
        star(f, 2, 26, STAR_MID)
    else:
        star(f, 1, 8, STAR_BIG, 0)
        star(f, 56, 14, STAR_BIG, 0)
        star(f, 2, 22, STAR_MID)
    return f


def behind(f, pl, k):
    s = ok.held(k, SLIDE)
    if pl.art:
        cloud(f, [(15, 46, 4), (0, 45, 4), (7, 43, 6)], 47, [(3, 48, 63), (10, 48, 63)], s - 1, 6.0)
        cloud(f, [(48, 48, 4), (63, 47, 4), (56, 45, 6)], 49, [(53, 50, 63), (60, 50, 63)], 1 - s, 6.0)
    else:
        cloud(f, [(6, 36, 3), (0, 34, 5)], 37, [(3, 38, 63)], s - 1, 6.0)


def before(f, pl, k):
    s = ok.held(k, SLIDE)
    if pl.art:
        cloud(f, [(15, 65, 8), (41, 65, 8), (1, 62, 8), (28, 63, 8), (65, 64, 9), (53, 62, 8)],
              63, [], 1 - s, 8.0)
    else:
        cloud(f, [(7, 63, 4), (0, 60, 6)], 63, [], s - 1, 8.0)
        cloud(f, [(55, 63, 4), (63, 59, 7)], 63, [], 1 - s, 8.0)


def vignette(x, y):
    """How dark the old film is here: rounded dark corners and a soft fall to the edges."""
    ax, ay = abs(x - 31.5), abs(y - 31.5)
    corner = math.hypot(max(0, ax - 22.5), max(0, ay - 22.5)) - 9.6
    edge = 0.34 * ease((math.hypot(ax / 33, ay / 33) - 0.72) / 0.6)
    return max(edge, 0.92 * max(0.0, min(1.0, corner + 0.5)))


PLACES = {art: Place(art) for art in (False, True)}
VIEWS = {art: backcloth(p) for art, p in PLACES.items()}
DIM = {(x, y): vignette(x, y) for y in range(N) for x in range(N)}


def frame(k, art):
    pl, f = PLACES[art], dict(VIEWS[art])
    behind(f, pl, k)
    moon(f, pl, ok.held(k, FACES), LAND <= k < POP, int(k >= FULL))
    dust(f, pl, k)
    shell(f, pl, k)
    before(f, pl, k)
    for q, share in DIM.items():
        glaze(f, q, '#080504', share)
    return f


if __name__ == '__main__':
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED, keep=(STAR, STAR_LOW, INK, WHITE, FOLD))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 12, 16, 18, 24, 30, 32, 36), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 23, 30))
    ok.finish(problems, code)
