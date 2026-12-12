"""tower-defense: Tower Defense, a screen from a tower-defense game of our own, seen from high above
and a little in front. A stone path winds through a dark mossy garden to a small castle gate, and
toy-like towers stand along it, each lit by its own light: a violet crystal held in a stone spire, a
tower under a teal mushroom cap with a warm lamp, and in the art version also a round tower with a
brass bell and a little windmill.

The line of slimes is ours: low gumdrops of clear jelly with a seedling on top, two small eyes and a shine.
They ripen like fruit as they go, lime where they come in, then tangerine, then raspberry at the
head of the line. That is also what makes the loop join: every slime moves up exactly one place in a loop, and
by the end it has the colour of the one that stood there at the start.

The story, once a loop: the crystal gathers its glow, a soft violet beam swells and fades between it
and the slime in front, the slime shrinks to a puff, and three gold coins pop up, land and fade.
The slimes hop in step in whole pixels with held poses; calm() holds back the few pixels that would
otherwise turn light, dark and light again."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, hexc, sprite, at, outlined, noise, near_calm, stops_colour, text  # noqa: E402

SLUG = 'tower-defense'
FRAMES = 48
SPEED = 200
META = {"title": "Tower Defense", "category": "creative",
        "description": "Dusk in a mossy garden: a crystal tower beams at a line of hopping slimes on the way "
                       "to the castle gate, and gold coins pop. #towerdefense #slime #pixelart"}

INK = '#0A0C1C'                        # the dark edge round towers, slimes and coins
DEEP = '#131228'                       # the dark inside a doorway

# ---- when things happen (frames)

HOP = 6                                # frames in a hop; FRAMES / HOP hops carry a slime one place on
GATHER = 3                             # the crystal begins to glow
BEAM = 10                              # the beam begins to show
GRIP = 12                              # from here the slime in front stands still in it
SHRINK = 16                            # it shrinks, two frames a size
PUFF = 22                              # it is gone in a puff
COINS = 22                             # the coins are in the air
GLOW = [(0, 0), (GATHER, 0), (GATHER + 8, 4), (SHRINK, 4), (SHRINK + 12, 0), (FRAMES, 0)]
BEAMS = [1, 2, 3, 4, 5, 5, 5, 4, 3, 2, 1]


def glow_at(k):
    """How far the crystal has gathered its light: 0 (its own soft glow) .. 4."""
    for (a, u), (b, w) in zip(GLOW, GLOW[1:]):
        if a <= k <= b:
            return int(round(u + (w - u) * (k - a) / (b - a)))


def lamp_at(k):
    """The mushroom tower's lamp, 0 .. 2: one slow breath in a loop."""
    return int(round(1 + math.cos(2 * math.pi * k / FRAMES)))


# ---- the two layouts

class Plan:
    """Where everything stands: the path's middle line (along which the slimes go), the towers'
    feet, how far apart the slimes are, and where the one in front is when the beam takes it."""

    def __init__(self, art):
        self.art = art
        if art:
            pts = [(37, -30), (37, -8), (37, 4), (40, 16), (39, 27), (32, 37), (21, 41), (11, 45), (9, 52),
                   (16, 58), (26, 59), (40, 59), (60, 59)]
            self.width, self.step = 4.3, 2
            self.crystal, self.mushroom = (25, 35), (54, 62)
            self.bell, self.mill, self.gate = (54, 37), (9, 26), (34, 57)
            self.lead = (12, 45)
            self.lands, self.pop = ((20, 60), (11, 57), (2, 50)), 13
        else:
            pts = [(96, 39), (70, 39), (52, 38), (36, 40), (24, 39), (17, 44), (17, 51), (23, 57), (34, 58), (46, 58),
                   (58, 58), (70, 58)]
            self.width, self.step = 4.6, 3
            self.crystal, self.mushroom = (5, 51), (55, 46)
            self.bell = self.mill = None
            self.gate = (55, 60)
            self.lead = (24, 57)
            self.lands, self.pop = ((44, 57), (37, 60), (30, 57)), 10
        self.gap = self.step * FRAMES // HOP         # from one slime to the next
        self.line = trace(pts)
        near = min(range(len(self.line)), key=lambda i: math.dist(self.line[i], self.lead))
        hops = GRIP // HOP
        self.first = near - hops * self.step * SUB   # the front slime's place at frame 0


SUB = 8                                # points on the path's line to a pixel


def trace(pts):
    """A smooth line through pts, as points 1/SUB px apart."""
    raw = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1:i + 3]
        for j in range(400):
            t = j / 400
            raw.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    out, gone = [raw[0]], 0.0
    for a, b in zip(raw, raw[1:]):
        gone += math.dist(a, b)
        while gone >= 1 / SUB:
            gone -= 1 / SUB
            out.append(b)
    return out


# ---- the garden

MOSS = ['#0B1B22', '#0F2629', '#143230', '#1B4036']
STONE = ['#3A3A5A', '#4C4C6E', '#5C5C80', '#6C6C90', '#7E7EA2']


def patch(x, y, seed):
    """Noise with soft edges: the random value at each whole (x, y), eased between them."""
    i, j = math.floor(x), math.floor(y)
    u, w = (t * t * (3 - 2 * t) for t in (x - i, y - j))
    a, b, c, e = (noise(i + m, j + n, seed) for m, n in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return (a * (1 - u) + b * u) * (1 - w) + (c * (1 - u) + e * u) * w


def garden(plan):
    """The mossy ground in soft patches, the night beyond the hedge on the face, and the path."""
    d = {}
    for y in range(N):
        for x in range(N):
            v = 0.65 * patch(x / 11, y / 7, 11) + 0.35 * patch(x / 4.5, y / 2.6, 12)
            d[(x, y)] = MOSS[1 if v < 0.50 else 2 if v < 0.68 else 3]
    if not plan.art:
        for x in range(N):                           # the night, then a low hedge in two tones
            top = round(27.5 + 1.2 * math.sin(x * 0.55) + 0.8 * math.sin(x * 1.3 + 1))
            for y in range(32):
                if y < top:
                    d[(x, y)] = stops_colour([(0, '#06060F'), (18, '#090B18'), (29, '#0E1526')], y)
                elif y < 31:
                    d[(x, y)] = '#0F2A2C' if y == top else '#0B1D24'
    tufts = [(3, 33), (14, 31), (2, 59), (44, 41), (61, 41), (26, 47), (48, 50), (43, 3), (30, 3)] if plan.art else \
            [(27, 46), (43, 45), (38, 52), (14, 33), (60, 33), (12, 61)]
    for x, y in tufts:
        for i, j in ((0, 0), (1, -1), (2, 0), (3, -1), (4, 0)):
            if (x + i, y + j) in d:
                d[(x + i, y + j)] = '#26564A'
    # the path: worn flagstones, lit along the top edge, a dark lip under the bottom one
    on = {}
    for px, py in plan.line[::4]:
        for y in range(int(py) - 6, int(py) + 7):
            for x in range(int(px) - 6, int(px) + 7):
                r = math.hypot(x - px, (y - py) * 1.08)
                if 0 <= x < N and 0 <= y < N and r < on.get((x, y), 99):
                    on[(x, y)] = r
    path = {p for p, r in on.items() if r <= plan.width}
    for (x, y) in path:
        row = (y + 1) // 3
        joint = (y + 1) % 3 == 0 or (x + row * 3) % 6 == 0
        t = 1 + (noise(((x + row * 3) // 6) * 3.1, row * 2.7, 5) > 0.55)
        d[(x, y)] = mix(STONE[t + 1], STONE[0], 0.36) if joint else STONE[t + 1]
        if (x, y - 1) not in path:
            d[(x, y)] = STONE[4]
        if (x, y + 1) not in path and y + 1 < N:
            d[(x, y + 1)] = '#0A1420'
            d[(x, y)] = STONE[1]
    return d, path


SHROOM = ['.pp.', 'pPpp', '.ww.', '.ww.']
FLOWER = ['.p.', 'pyp', '.p.', '.g.']


def growing(d, plan):
    """Small mushrooms and flowers, few and low, where the garden is empty."""
    blue = {'p': '#4C88B0', 'P': '#A0D8E8', 'w': '#A8A4B8'}
    rose = {'p': '#B0608C', 'y': '#E8C070', 'g': '#26564A'}
    pale = {'p': '#7C80B8', 'y': '#E8C070', 'g': '#26564A'}
    if plan.art:
        items = [(SHROOM, blue, 22, 47), (FLOWER, rose, 29, 46), (FLOWER, pale, 1, 37), (FLOWER, rose, 46, 40),
                 (FLOWER, pale, 20, 2), (FLOWER, rose, 4, 60)]
    else:
        items = [(SHROOM, blue, 31, 47), (FLOWER, rose, 38, 46), (FLOWER, pale, 26, 49)]
    for rows, pal, x, y in items:
        d.update({p: c for p, c in at(sprite(rows, pal), x, y).items() if p in d})


# ---- the towers: each a dict of pixels, from its foot's middle (cx, foot)

GREY = ['#23233F', '#363659', '#4E4E76', '#6C6C96', '#9292B8']
CREAM = ['#4A3448', '#7C5A5C', '#B08C78', '#DCBC98', '#F8E4BC']
BLUE = ['#142448', '#1E3C70', '#2C5C9C', '#4484C4', '#80B8E4']
BRASS = ['#6C3C18', '#A8681C', '#E0A02C', '#FFD050', '#FFF0A8']
TEAL = ['#0C3C48', '#14606A', '#1E8C8C', '#3CBCAC', '#8CECD0']
CLAY = ['#582030', '#88343C', '#BC5444', '#E07C54', '#F8AC78']


def tone(u):
    """Which of five tones a round wall shows, u from -1 (its left side) to 1: the light is on the left."""
    return 3 if u < -0.72 else 4 if u < -0.30 else 3 if u < 0.22 else 2 if u < 0.68 else 1


def drum(out, cx, y0, y1, w0, w1, ramp, course=0):
    """A round wall from row y0 to y1, w0 px either side of cx at the top and w1 at the foot, its
    bottom edge bowed; course: how many rows of stone lie between two joints."""
    for y in range(y0, y1 + 1):
        half = w0 + (w1 - w0) * (y - y0) / max(1, y1 - y0)
        h = int(round(half))
        for x in range(cx - h, cx + h + 1):
            if y == y1 and abs(x - cx) > h - 1:
                continue
            t = tone((x - cx) / (half + 0.3))
            if course:                               # the joints: a level one a tone darker, the short ones only in the light
                row, j = divmod(y - y0, course)
                if j == course - 1 or t > 2 and (x - cx + 2 * (row % 2)) % 4 == 0 and abs(x - cx) < h:
                    t = max(0, t - 1)
            out[(x, y)] = ramp[t]


GEM = ['#4A1E8C', '#6E34C4', '#9A58F0', '#C08CFF', '#E4C8FF']


# one tall crystal and a small one each side of it, growing from the cup: a .. e are the tones
# of GEM, dark to light
CLUSTER = ['....e....',
           '...eed...',
           '...eedc..',
           '..eeddc..',
           '..eddcc..',
           '..eddcc..',
           '..eddcc..',
           '..eddcca.',
           '..eddccae',
           'e.eddcaed',
           'edaddcaed',
           'eddadcaed',
           'eddadcadc',
           'eddadcadc',
           'ddcaccacb',
           '.dcaccacb',
           '..cbbbba.']


def gem_colour(t, g):
    """Tone t of the crystal when it has gathered g (0 .. 4) of its light."""
    return mix(GEM[t], '#F0D4FF' if t > 2 else GEM[t + 2], (0.14 if t else 0.05) * g)


def crystal_tower(cx, foot, tall, g):
    """The crystal on its stone spire, its foot held by two curved stone claws. g: 0 .. 4, how far
    it has gathered its light. Returns its pixels and the gem's middle."""
    stone, gem = {}, {}
    top = foot - tall
    gh = 17 if tall > 34 else 15                     # the gem's rows
    base = top + gh + 1
    drum(stone, cx, base + 2, foot, 1.6, 4.5, GREY, 4)
    for x in range(cx - 3, cx + 4):                  # the collar under the gem, and the claws
        stone[(x, base)] = GREY[4] if x < cx else GREY[3]
        if abs(x - cx) < 3:
            stone[(x, base + 1)] = GREY[2] if x < cx else GREY[1]
    for y in (-1, -2):                               # the dark of the cup
        for x in range(-3, 4):
            stone[(cx + x, base + y)] = GREY[1]
    for s, t in ((-1, 4), (1, 3)):
        for y in (-1, -2, -3):
            stone[(cx + s * 4, base + y)] = GREY[t]
    for y in range(foot - 4, foot + 1):
        for x in (-1, 0, 1):
            if y > foot - 4 or x == 0:
                stone[(cx + x, y)] = DEEP
    rows = CLUSTER if tall > 34 else CLUSTER[:4] + CLUSTER[6:]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                t = 'abcde'.index(ch)
                gem[(cx - 4 + i, base - len(rows) + 1 + j)] = gem_colour(t, g)
    out = {**outlined(gem, INK), **outlined(stone, INK)}
    return {**out, **stone, **gem}, (cx, top + gh // 2 + 1)


def mushroom_tower(cx, foot, wide, level, lamp_side=-1):
    """A cream tower under a broad teal mushroom cap, with a round door, a window and a lantern
    hung under the cap's edge."""
    wall, cap = {}, {}
    ch = 10
    top = foot - 20
    drum(wall, cx, top + ch, foot, 4.2, 5.2, CREAM)
    for x in range(cx - 5, cx + 6):                  # the shade under the cap
        if (x, top + ch) in wall:
            wall[(x, top + ch)] = CREAM[0]
        if (x, top + ch + 1) in wall:
            wall[(x, top + ch + 1)] = mix(wall[(x, top + ch + 1)], CREAM[1], 0.6)
    for j in range(ch):
        u = (j + 0.6) / (ch - 1)
        h = int(round(wide * min(1.0, math.sqrt(max(0, 1 - (1 - min(1, u)) ** 2.2)))))
        if j == ch - 1:
            h = wide - 1
        for i in range(-h, h + 1):
            v = i / wide * 0.8 + (j / ch - 0.5) * 0.7
            t = 4 if v < -0.62 else 3 if v < -0.20 else 2 if v < 0.36 else 1
            if j == ch - 1:
                t = 0
            cap[(cx + i, top + j)] = TEAL[t]
    for x, y, big in ((-4, 4, True), (2, 2, False), (4, 6, True), (-1, 6, False)):   # pale spots
        for i, j in (((0, 0), (1, 0), (0, 1), (1, 1)) if big else ((0, 0), (1, 0))):
            cap[(cx + x + i, top + y + j)] = '#C8F0D8' if x < 2 else '#84CCC0'
    # the door, and a lit round window over it
    for y in range(foot - 5, foot + 1):
        for x in (-1, 0, 1):
            if y > foot - 5 or x == 0:
                wall[(cx + x + 1, y)] = '#7A3C34' if x < 1 else '#54283A'
    wall[(cx + 2, foot - 2)] = BRASS[3]
    out = {**outlined(wall, INK), **outlined(cap, INK), **{p: c for p, c in wall.items() if p not in cap}, **cap}
    lx, ly = cx + lamp_side * (wide - 1), top + ch   # the lantern
    glass = [mix(a, b, level / 2) for a, b in (('#F8B040', '#FFC860'), ('#FFDC80', '#FFF4C0'))]
    lamp = {(lx + i, ly + 2 + j): glass[1 if i == 0 else 0] for i in (-1, 0, 1) for j in (0, 1, 2)}
    lamp.update({(lx, ly): BRASS[1], (lx - 1, ly + 1): BRASS[1], (lx, ly + 1): BRASS[2], (lx + 1, ly + 1): BRASS[1],
                 (lx - 1, ly + 5): BRASS[1], (lx, ly + 5): BRASS[1], (lx + 1, ly + 5): BRASS[0]})
    out.update(outlined(lamp, INK))
    return out, (lx, ly + 3)


BELL = ['...y...',
        '..yYo..',
        '..yYo..',
        '.yYyoo.',
        '.yYyoO.',
        'yYyyooO',
        'OOOOOOB',
        '...o...']


def bell_tower(cx, foot):
    """A squat round tower of blue stone with a big brass bell hung in the open under its roof."""
    out = {}
    drum(out, cx, foot - 8, foot, 5.6, 6.2, BLUE, 3)
    for x in range(cx - 7, cx + 8):                  # the ledge the posts stand on
        out[(x, foot - 9)] = BLUE[4] if x < cx + 1 else BLUE[3]
        out[(x, foot - 8)] = BLUE[1]
    for y in range(foot - 5, foot + 1):
        for x in (-1, 0, 1):
            if y > foot - 5 or x == 0:
                out[(cx + x, y)] = '#FFC860' if y < foot - 1 and x < 1 else '#E89838'
    inside = {(x, y): DEEP for x in range(cx - 5, cx + 6) for y in range(foot - 18, foot - 9)}
    for y in range(foot - 18, foot - 9):             # the posts
        out[(cx - 6, y)] = BLUE[4]
        out[(cx - 5, y)] = BLUE[2]
        out[(cx + 5, y)] = BLUE[3]
        out[(cx + 6, y)] = BLUE[1]
    roof = {}
    for j in range(5):
        h = (1, 3, 5, 7, 8)[j]
        for x in range(cx - h, cx + h + 1):
            t = 4 if x - cx < -h * 0.4 else 3 if x - cx < h * 0.3 else 2
            roof[(x, foot - 23 + j)] = CREAM[t] if j < 4 else CREAM[1]
    bell = at(sprite(BELL, {'y': BRASS[3], 'Y': BRASS[4], 'o': BRASS[2], 'O': BRASS[1], 'B': BRASS[0]}), cx - 3, foot - 18)
    body = {**inside, **out, **roof}
    return {**outlined(body, INK), **bell}


def windmill(cx, foot):
    """A little cream mill with a clay cap and a lit window; the sails are sails()."""
    out = {}
    drum(out, cx, foot - 13, foot, 3.4, 5.8, CREAM)
    for j in range(8):
        h = (1, 2, 3, 4, 5, 5, 6, 5)[j]
        for x in range(cx - h, cx + h + 1):
            t = 2 if x - cx < -h * 0.3 else 1              # dark, so that the pale sails stand out on it
            out[(x, foot - 21 + j)] = CLAY[t] if j < 7 else CLAY[0]
    for y in range(foot - 4, foot + 1):
        for x in (-1, 0, 1):
            if y > foot - 4 or x == 0:
                out[(cx + x, y)] = '#FFC860' if y < foot and x < 1 else '#E89838'
    return outlined(out, INK), (cx, foot - 13)


def sails(hub, turn):
    """The mill's four sails at `turn` degrees: an arm with a cloth on one side of it."""
    arm, cloth = {}, {}
    hx, hy = hub
    for q in range(4):
        a = math.radians(turn + 90 * q)
        ux, uy = math.cos(a), math.sin(a)
        for i in range(0, 35):
            r = i / 4
            if r >= 2.6:
                for s in range(0, 11):
                    w = s / 4
                    p = (int(round(hx + ux * r - uy * w)), int(round(hy + uy * r + ux * w)))
                    cloth.setdefault(p, '#E8E0D8' if q in (2, 3) else '#C4BCCC')
            arm[(int(round(hx + ux * r)), int(round(hy + uy * r)))] = '#8C5844'
    out = outlined({**cloth, **arm}, INK)
    for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        out[(hx + i, hy + j)] = BRASS[3] if (i, j) == (0, 0) else BRASS[1]
    return out


GATE = ['..r.........r..',
        '.rRr.......rRr.',
        'rrRrr.....rrRrr',
        'ccccc.....ccccc',
        '.lmd.l.l.l.lmd.',
        '.lmdlllllmmlmd.',
        '.lmdllbbbmmlmd.',
        '.lydlbyybbmlyd.',
        '.lmdlbYybbmlmd.',
        '.lmdlbYybbmlmd.',
        '.lmdlbYyybmlmd.',
        '.lmdlbYyybmlmd.']


def castle_gate(cx, foot):
    pal = {'r': '#B83C58', 'R': '#F07C84', 'c': '#5C2444', 'l': '#B4B4D0', 'm': '#8888AC', 'd': '#58587C',
           'b': '#3C2430', 'y': '#F0A040', 'Y': '#FFD470'}
    return outlined(at(sprite(GATE, pal), cx - 7, foot - 11), INK)


# ---- the slimes

LIME = ['#2C6C24', '#62B82C', '#A0E840', '#E4FFA0']
LEMON = ['#7C6410', '#D0B020', '#F8E448', '#FFFCC0']
TANGERINE = ['#A03C10', '#EC7818', '#FFA83C', '#FFE8A8']
RASPBERRY = ['#7C1044', '#CC2460', '#F84C84', '#FFC0D0']

# low gumdrops of clear jelly, a seedling's two leaves on a short stem, sitting in a puddle of
# themselves: standing, stretched on the way up, squashed as they land; then shrinking. The light
# gathers low in them (l), with a bubble or two inside (w).
SMALL = {
    'stand':   ['..GG.gg..', '....G....', '...bbb...', '.bbwwbbb.', '.bwbbbbb.', '.bbkbbkb.', 'abbkbbkba', 'aalllwlaa'],
    'stretch': ['..GG.gg..', '....G....', '...bbb...', '..bwwbb..', '..bwbbb..', '..bkbbkb.', '..bkbbkb.', '.abllwlb.', 'aalllllaa'],
    'squash':  ['..GG.gg....', '....GG.....', '...bbbbb...', '.bbwwbbbbb.', 'bbbkbbbkbbb', 'abbkllbkwba', 'aaalllllaaa'],
    'small':   ['.GG.gg.', '...G...', '..bbb..', '.bwbbb.', '.bkbkb.', 'aalllaa'],
    'tiny':    ['.G.g.', '.bbb.', '.kbk.', 'aalaa'],
}
LARGE = {
    'stand':   ['..GG...gg..', '....GGg....', '....bbb....', '..bbwwbbb..', '.bbwwbbbbb.', '.bbbkbbkbb.', '.bbbkbbkbb.',
                'abbllllwlba', 'aaalllllaaa'],
    'stretch': ['..GG...gg..', '....GGg....', '....bbb....', '...bwwbb...', '..bwwbbbb..', '..bbkbbkb..',
                '..bbkbbkb..', '.abblllwba.', 'aaalllllaaa'],
    'squash':  ['..GG....gg...', '....GGGg.....', '....bbbbb....', '..bbwwbbbbb..', '.bbwwbbbbbbb.', 'bbbbkbbbkbbbb', 'abbbkllbkwbba',
                'aaaalllllaaaa'],
    'small':   ['.GG...gg.', '...GGg...', '...bbb...', '..bwbbb..', '.bbkbkbb.', '.bbkbkbb.', 'aallwllaa'],
    'tiny':    ['.GG.g.', '...G..', '..bbb.', '.bkbkb', 'aallaa'],
}
LEAF = {'G': '#A8F4A8', 'g': '#54C87C'}


def ripe(u):
    """A slime's four colours in place u of the line: raspberry in the first, then tangerine, then lime."""
    stops = [(1.0, RASPBERRY), (2.0, TANGERINE), (2.5, TANGERINE), (3.0, LEMON), (3.5, LIME)]
    if u <= stops[0][0]:
        return RASPBERRY
    for (a, p), (b, q) in zip(stops, stops[1:]):
        if u <= b:
            t = (u - a) / (b - a)
            return [mix(c, e, round(t * 8) / 8) for c, e in zip(p, q)]
    return LIME


def slime(size, pose, cx, foot, colours):
    rows = size[pose]
    pal = dict(LEAF, **{'a': colours[0], 'b': colours[1], 'l': colours[2], 'w': colours[3], 'k': INK})
    return outlined(at(sprite(rows, pal), cx - max(len(r) for r in rows) // 2, foot - len(rows) + 1), INK)


def hop(k):
    """Which pose the slimes hold in frame k, how high, and how many steps of a hop they have gone."""
    i = k % HOP
    if i < 2:
        return 'stand', 0, 0
    if i < 4:
        return 'stretch', 2, 1
    return 'squash', 0, 2


def slimes(plan, k):
    """Every slime in frame k, from the front of the line: its pixels and the row of its feet."""
    size = SMALL if plan.art else LARGE
    out = []
    for i in range(9):
        pose, up, half = hop(k)
        gone = k // HOP * plan.step + (plan.step * half) // 2
        held = False
        if i == 0 and k >= GRIP:
            gone, pose, up, held = GRIP // HOP * plan.step, 'stand', 0, True
            if k >= PUFF:
                continue
            if k >= SHRINK:
                pose = ('squash', 'small', 'tiny')[(k - SHRINK) // 2]
        s = plan.first + (gone - i * plan.gap) * SUB
        if s < 0:
            break
        x, y = plan.line[min(len(plan.line) - 1, s)]
        colours = ripe(i + 1 - (k // HOP) / (FRAMES // HOP))
        if held and k >= BEAM + 3:
            colours = [mix(c, '#C898FF', (0.15, 0.3, 0.45)[min(2, (k - BEAM - 3) // 2)]) for c in colours]
        foot = int(round(y)) + 2
        out.append((slime(size, pose, int(round(x)), foot - up, colours), foot))
    return out


# ---- the beam, the puff and the coins

def beam(d, a, b, level, hidden):
    """A soft line of violet light from a to b: its heart two pixels wide, a fainter edge each side."""
    n = 160
    heart, edge = set(), set()
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        for j in (0, 1):
            heart.add((int(round(x + j - 0.5)), int(round(y))))
        for j in (-1, 2):
            edge.add((int(round(x + j - 0.5)), int(round(y))))
    for px, colour, top in ((edge - heart, '#8C48F0', 0.11), (heart, '#D4A4FF', 0.18)):
        for p in px:
            if p in d and p not in hidden:
                d[p] = mix(d[p], colour, level * top)


COIN = ['.yyo.', 'yYyyo', 'yYyyo', 'yyyoO', '.ooO.']


def coins(plan, k, x0, floor):
    """Three plump coins popping up from (x0, floor): out at once, over the top, down to where
    each lands, then still on the ground until they fade. Returns (pixels, how far each has faded)."""
    pal = {'y': BRASS[3], 'Y': BRASS[4], 'o': BRASS[2], 'O': BRASS[1]}
    out = []
    for late, (x1, y1) in enumerate(plan.lands):
        i = k - COINS - 2 * late                     # each place in the air is held for two frames
        if i < 0:
            continue
        rise = ((0.45, 0.25), (1.0, 0.5), (1.0, 0.75), (0.5, 0.92))
        up, t = rise[i // 2] if i < 2 * len(rise) else (0, 1.0)
        rest = i - 2 * len(rise) - 3
        fade = 0 if rest < 0 else (rest // 2 + 1) * 0.25
        if fade >= 1:
            continue
        x, y = x0 + (x1 - x0) * t, floor + (y1 - floor) * t - up * plan.pop
        out.append((outlined(at(sprite(COIN, pal), int(round(x)) - 2, int(round(y)) - 4), INK), fade))
    return out


def puff(d, cx, cy, i):
    """The slime's end: a soft lilac cloud that opens into five blobs, lifts a little and thins away."""
    if not 0 <= i < 8:
        return
    i //= 2
    if i == 0:
        cloud = {(cx + u, cy + w) for u in range(-4, 5) for w in range(-3, 3) if math.hypot(u / 4.3, (w + 0.4) / 2.7) < 1}
    else:
        r, size = (0, 4.4, 6.2, 7.4)[i], (0, 1.5, 1.1, 0.6)[i]
        cloud = set()
        for q in range(5):
            t = math.radians(72 * q - 90)
            x, y = round(cx + math.cos(t) * r), round(cy - i + math.sin(t) * r * 0.7)
            cloud |= {(x + u, y + w) for u in (-1, 0, 1) for w in (-1, 0, 1) if math.hypot(u, w) <= size}
    for p in cloud:
        if p in d:
            top = (p[0], p[1] - 1) not in cloud
            d[p] = mix(d[p], '#ECD4FF' if top else '#B890E8', (0.85, 0.75, 0.5, 0.3)[i])


# ---- a frame

def counter(d, plan):
    coin = sprite(['.yy.', 'yYyo', 'yyyo', '.oo.'], {'y': BRASS[3], 'Y': BRASS[4], 'o': BRASS[2]})
    if plan.art:
        hearts = sprite(gk.HEART, {'r': '#F0446C', 'w': '#FFC4D0'})
        for i in range(3):
            d.update(outlined(at(hearts, 45 + 6 * i, 2), INK))
        d.update(outlined(at(coin, 49, 8), INK))
        d.update(outlined(text('25', 55, 8, '#FFF4DC'), INK))
    else:
        d.update(outlined(at(coin, 1, 57), INK))
        d.update(outlined(text('25', 6, 57, '#FFF4DC'), INK))


def lit(d, plan, depth, x0, y0, reach, colour, strength, owner=None):
    """Light from (x0, y0) on what is round it: added in even steps, gone at `reach`."""
    for (x, y), c in d.items():
        if not plan.art and (near_calm(x, y) or y < 28 and depth.get((x, y), 0) < 0):
            continue
        r = math.hypot(x - x0, (y - y0) * 1.1) / reach
        if r >= 1 or c == INK:
            continue
        a = round(strength * (1 - r) ** 1.3 * 8) / 8
        if a <= 0:
            continue
        if owner is not None and depth.get((x, y)) == owner:
            a *= 0.5
        e, f = rgb(c), rgb(colour)
        lift = luma(c) / 255                         # what is pale already takes less
        d[(x, y)] = hexc([min(255, e[i] + f[i] * a * (0.45 + 0.8 * e[i] / 255) * (1 - 0.65 * lift)) for i in range(3)])


def still(plan, g, level):
    """The picture without what moves, with the crystal at glow g and the lamp at `level`: its
    pixels, how far forward each stands (its tower's foot), and where the gem and the hub are."""
    d, path = garden(plan)
    growing(d, plan)
    if not plan.art:
        depth = {p: -1 for p in d if p[1] < 31}
    else:
        depth = {}
    for spot in (plan.crystal, plan.mushroom, plan.bell, plan.mill, plan.gate):   # a shadow at each foot
        if spot:
            for x in range(spot[0] - 8, spot[0] + 9):
                for y in range(spot[1] - 1, spot[1] + 3):
                    if (x, y) in d and math.hypot((x - spot[0]) / 7.5, (y - spot[1]) / 2.4) < 1:
                        d[(x, y)] = mix(d[(x, y)], INK, 0.55)
    if not plan.art:                                 # a dark shrub at the panel's edge, where the path comes in
        for y in range(31, 46):
            for x in range(58, N):
                if math.hypot((x - 63) / 5.5, (y - 39) / 7.5) < 1:
                    d[(x, y)] = '#16382F' if noise(x // 2, y // 2, 4) > 0.6 and y < 41 else '#0F282B'
                    depth[(x, y)] = plan.mushroom[1]
    hub = None
    tall = 29 if plan.art else 43
    parts = []
    px, gem = crystal_tower(*plan.crystal, tall, g)
    parts.append((px, plan.crystal[1]))
    px, lamp = mushroom_tower(*plan.mushroom, 9 if plan.art else 8, level)
    parts.append((px, plan.mushroom[1]))
    if plan.art:
        parts.append((bell_tower(*plan.bell), plan.bell[1]))
        px, hub = windmill(*plan.mill)
        parts.append((px, plan.mill[1]))
    parts.append((castle_gate(*plan.gate), plan.gate[1]))
    for px, foot in sorted(parts, key=lambda q: q[1]):
        for p, c in px.items():
            if p in d:
                d[p] = c
                depth[p] = foot
    lit(d, plan, depth, *gem, 17 if plan.art else 19, '#A044F8', 0.50 + 0.14 * g, plan.crystal[1])
    lit(d, plan, depth, lamp[0], lamp[1] + 3, 14, '#E08828', 0.80 + 0.08 * level)
    gx, gy = plan.gate
    lit(d, plan, depth, gx, gy + 1, 11, '#D07828', 0.7)
    if plan.art:
        lit(d, plan, depth, plan.mill[0], plan.mill[1] + 1, 10, '#D08030', 0.7)
        lit(d, plan, depth, plan.bell[0], plan.bell[1] + 1, 10, '#D08030', 0.7)
    counter(d, plan)
    return d, depth, gem, hub


def compose(k, plan, cache):
    key = (glow_at(k), lamp_at(k))
    if key not in cache:
        cache[key] = still(plan, *key)
    land, depth, gem, hub = cache[key]
    d = dict(land)
    if hub:
        d.update({p: c for p, c in sails(hub, 15 + 15 * (k // 8)).items() if p in d})
    x, y = plan.line[plan.first + GRIP // HOP * plan.step * SUB]
    x, floor = int(round(x)), int(round(y)) + 2
    if BEAM <= k < BEAM + len(BEAMS):
        target = (x, floor - 4)
        dx, dy = target[0] - gem[0], target[1] - gem[1]
        far = math.hypot(dx, dy)
        start = (gem[0] + dx / far * 2, gem[1] + dy / far * 7)
        beam(d, start, target, BEAMS[k - BEAM], {p for p in d if not plan.art and near_calm(*p)
                                                           or math.hypot(p[0] - gem[0], (p[1] - gem[1]) / 2) < 6})
    for px, foot in reversed(slimes(plan, k)):
        for p, c in px.items():
            if p in d and depth.get(p, 0) <= foot:
                d[p] = c
    puff(d, x, floor - 3, k - PUFF)
    for px, fade in coins(plan, k, x, floor):
        for p, c in px.items():
            if p in d:
                d[p] = mix(c, land[p], fade)
    return d


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left (from Fishing Pier)."""
    n, held = len(frames), 0

    def alike(k, p, c):
        here = rgb(c)
        near = [frames[k].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
        return sum(sum(abs(a - b) for a, b in zip(here, rgb(q))) < 70 for q in near if q)

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(12):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            k = now[0]
            best = None
            for to in range(4):
                a = (k + to) % n
                beside = [frames[a].get((p[0] + i, p[1] + j)) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                for c in [seq[(a - 1) % n], seq[(a + 1) % n]] + [q for q in beside if q]:
                    trial = seq[:a] + [c] + seq[a + 1:]
                    score = (-len(bad(trial)), alike(a, p, c) - alike(a, p, seq[a]))
                    if c != seq[a] and (best is None or score > best[0]):
                        best = (score, a, c)
            frames[best[1]][p] = best[2]
            held += 1
    return held


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    plan, cache = Plan(v.art), {}
    frames = [compose(k, plan, cache) for k in range(FRAMES)]
    print('art' if v.art else 'face', 'pixels held back:', calm(frames))
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('garden', moving, role='light', lit=False)


KEEP = {gem_colour(t, g) for t in range(5) for g in range(5)} | set(LIME) | set(TANGERINE) | set(RASPBERRY) | set(BRASS) | {INK}

if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    gk.finish(problems, code)
