"""fishing-pier: Fishing Pier, a screen from a fishing game of our own. First light on a mountain
lake, seen side on: a wooden pier with a lantern and a tackle box on it, our small angler in a
mustard coat and a berry-red bobble hat sitting at its end with her legs over the edge, a rowing
boat tied up below, pine hills, a far snowy peak with the gold of the dawn low behind it, mist on
the water, reeds and lily pads. At the right stands the game's tension meter, green to red, and a
row of icons shows the day's catch: two small fish and an old boot.

The story, once a loop: the bobber rides still, dips, and goes under; the line runs out and the rod
bends while the meter's marker climbs; a big coral and gold fish leaps toward the pier, shakes off
the hook and falls back with a splash; the rings spread, the bobber comes up among them, and the
marker eases down to green. On the face the dark of the night sky is still over the hills behind
the clock and the fish leaps under it; in the art version the sky is lit, the peak is large and the
fish is larger and leaps in front of it.

How it holds still enough for a wall: small figures keep to whole-pixel poses, each drop falls on its
own line and takes no pixel another has lit within RELIGHT frames (Drops), and calm() holds
back the few pixels that the passing fish would turn light, dark and light again."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, sprite, at, outlined, noise, near_calm, stops_colour  # noqa: E402

SLUG = 'fishing-pier'
FRAMES = 48
SPEED = 200
META = {"title": "Fishing Pier", "category": "creative",
        "description": "First light on a mountain lake: the bobber dips, the rod bends and a big coral fish "
                       "leaps beside the pier. #fishing #lake #pixelart"}

INK = '#0B1626'                        # the dark edge round people and things
SHORE = 39                             # the far shore: the first row of water
DECK = 47                              # the top of the pier
WET = 53                               # the row where things break the water
FLOAT = (42, 37)                       # where the bobber rides, on the face and in the art version
BURST = (50, 44)                       # where the fish comes out

# ---- when things happen (frames)

NIBBLE = range(8, 11)                  # the bobber a pixel down
UNDER = 13                             # it goes under
LEAP = 19                              # the fish is out of the water
POSES = (1, 2, 2, 2, 2, 2, 1)           # the poses of its leap, and how many frames each is held
AIR = sum(POSES)
LAND = LEAP + AIR                      # it is back in
UP = LAND + 4                          # the bobber comes up again


# ---- the land and the sky

NIGHT = [(0, '#060A16'), (16, '#081120'), (24, '#0A1A2A'), (26, '#0E2E3E'), (28, '#1C5862'), (30, '#4C9088'),
         (32, '#A8C090'), (34, '#F8DC90'), (39, '#FFC874')]
DAWN = [(0, '#14485E'), (8, '#1F6672'), (14, '#459690'), (19, '#88BC9C'), (24, '#D0D49C'), (29, '#FCE094'),
        (39, '#FFC470')]
PINE = ['#0B2630', '#103640', '#174A4C', '#24625A']
FAR = ['#235660', '#2F6E72']
SNOW = {'l': '#FFF0D4', 'm': '#F4CFB4', 's': '#8FAEC0', 'd': '#5F86A0', 'r': '#4A7088', 'R': '#B48E88'}


def peak(d, cx, top, foot, spread):
    """The far mountain: its right side lit by the dawn, its left in blue shade, a spur down each
    side, and bare rock under a ragged snow line."""
    tall = foot - top
    for y in range(top, foot + 1):
        h = y - top
        left = cx - 0.9 - h * spread * (0.8 + 0.2 * h / tall) - (1 if h % 7 > 3 else 0)
        right = cx + 0.9 + h * spread * (0.85 + 0.2 * h / tall) + (1 if h % 6 > 2 else 0)
        ridge = cx + (h // 3) % 2 + h * 0.10
        for x in range(math.ceil(left), math.floor(right) + 1):
            if not 0 <= x < N:
                continue
            lit = x > ridge
            spur = ridge + (h - tall * 0.22) * (0.50 if lit else -0.55)     # a lesser ridge
            snow = tall * 0.60 + (2.2 if (x // 2) % 3 == 0 else 0) - (1.5 if (x // 2) % 3 == 1 else 0)
            if lit:
                c = SNOW['l'] if x < spur else SNOW['m'] if h > tall * 0.22 else SNOW['l']
                if h > snow:
                    c = SNOW['R']
            else:
                c = SNOW['s'] if x > spur or h <= tall * 0.22 else SNOW['d']
                if h > snow:
                    c = SNOW['r']
            d[(x, y)] = mix(c, '#88A89C', max(0, round((h / tall - 0.62) * 14)) / 10)


def pine(d, x, foot, h, lit):
    """A pine h rows tall: tiers that step out and in, its edge on the side of the dawn (lit: -1
    left, 1 right) a tone lighter."""
    for j in range(h):
        w = 0 if j < 2 else (j - 1) // 3 + (1 if (j - 2) % 3 < 2 else 0)
        w = min(w, 3)
        for i in range(-w, w + 1):
            p = (x + i, foot - h + 1 + j)
            if 0 <= p[0] < N and p[1] >= 0:
                d[p] = PINE[3] if i == lit * w and w else PINE[2] if i * lit > 0 else PINE[1]


def hills(d, art):
    """A hazy far ridge, then a pine-covered hill at each side with the gap of the dawn between."""
    for x in range(N):
        t = (36.8 if not art else 34.5) - 0.9 * math.sin(x * 0.21 + 0.6) - 0.5 * math.sin(x * 0.5)
        t = round(t) - (1 if x % 3 == 0 else 0) - (1 if x % 7 == 2 else 0)
        for y in range(t, SHORE):
            d[(x, y)] = FAR[1] if y <= t + 1 else FAR[0]
    gap = 33
    reach = (12.0, 11.0) if not art else (10.0, 10.0)
    trees = []
    for x in range(N):
        left = x < gap
        u = (gap - 8 - x) / 16 if left else (x - gap - 11) / 14
        u = max(0.0, min(1.0, u))
        ht = (reach[0] - 5 if left else reach[1] - 3) * (u * u * (3 - 2 * u))
        for y in range(round(SHORE - ht), SHORE):
            d[(x, y)] = PINE[0]
        if ht > 0.2:
            trees.append((x, ht, -1 if not left else 1))
    for row in range(3):                         # trees standing up the hill, the nearest row last
        for x, ht, lit in trees:
            if (x + row * 2) % 5 == 0:
                foot = round(SHORE - 1 - ht * (2 - row) / 2.0)
                pine(d, x, min(SHORE - 1, foot), 6 + int(noise(x, row, 3) * 3), lit)


WATER = [(39, '#1B5460'), (46, '#124350'), (55, '#0C3140'), (63, '#08222F')]


def lake(d, k):
    """The lake: the land and the sky upside down in it, fading into the deep. Each row of the
    reflection moves over a pixel and back once a loop, in its own time."""
    up = {}
    for y in range(SHORE):                       # the water blurs what it holds a little sideways
        row = [rgb(d[(min(N - 1, max(0, x)), y)]) for x in range(-2, N + 2)]
        for x in range(N):
            up[(x, y)] = gk.hexc([sum(row[x + i][j] for i in range(5)) / 5 for j in range(3)])
    for y in range(SHORE, N):
        dep = y - SHORE
        a = max(0.0, 0.80 - dep * 0.036)
        over = round(1.1 * math.sin(y * 1.9)) + (1 if (k + y * 11) % FRAMES < FRAMES // 2 else 0)
        for x in range(N):
            c = stops_colour(WATER, y)
            src = up[(max(0, min(N - 1, x + over)), max(0, SHORE - 1 - round(dep * 1.15)))]
            d[(x, y)] = mix(c, src, round(a * 12) / 12)


GLINTS = [(38, 43, 4), (44, 45, 5), (36, 47, 3), (34, 45, 3), (47, 48, 3), (28, 44, 4), (30, 48, 3)]


def glints(d, k):
    """Gold of the dawn on the water, in short level strokes that swell and fade, each in its turn."""
    for i, (x, y, w) in enumerate(GLINTS):
        s = 0.5 + 0.5 * math.sin(2 * math.pi * (k // 2 * 2 / FRAMES + i * 0.37))
        for j in range(w):
            a = round(5 * s * (0.6 if j in (0, w - 1) else 1)) / 10
            d[(x + j, y)] = mix(d[(x + j, y)], '#FFD890', a)


def mist(d, k):
    """Two thin sheets of mist on the far water, drifting one wave to the side in a loop."""
    for y0, wave, way, deep in ((SHORE - 1, 32, 1, 1.0), (SHORE + 4, 32, -1, 0.5)):
        for j, s in ((-2, 0.25), (-1, 0.6), (0, 1.0), (1, 0.7), (2, 0.25)):
            for x in range(N):
                u = 2 * math.pi * (x + way * (k // 3 * 3) * wave / FRAMES + j * 4) / wave
                a = deep * s * (0.36 + 0.26 * math.sin(u))
                a = round(a * 8) / 8
                if a > 0:
                    d[(x, y0 + j)] = mix(d[(x, y0 + j)], '#F4E4B8', a)


# ---- the pier and what is on it

WOOD = ['#2A1C28', '#4C3034', '#75483C', '#A46C48', '#D09A60', '#F2C888']


def pier(d):
    end = 19
    for x0 in (1, 15):                           # the posts and their reflections
        for y in range(DECK + 3, N):
            wet = y > 55
            for i, t in enumerate((1, 2, 3)):
                c = WOOD[t]
                if wet:
                    c = mix(c, stops_colour(WATER, y), min(0.85, 0.4 + 0.07 * (y - 55)))
                d[(x0 + i + (round(math.sin(y * 2.1)) if wet else 0), y)] = c
    for y in range(DECK + 3, DECK + 5):          # the beam between them, in the deck's shade
        for x in range(0, end - 1):
            d[(x, y)] = WOOD[1] if y == DECK + 3 else WOOD[0]
    for x in range(0, end + 1):
        d[(x, DECK)] = WOOD[5] if x % 5 else WOOD[4]
        d[(x, DECK + 1)] = WOOD[3] if x % 5 else WOOD[1]
        d[(x, DECK + 2)] = WOOD[2] if x % 5 else WOOD[1]
    d[(end + 1, DECK + 1)] = WOOD[4]


# a post with a hook, and the lantern that hangs from it
LANTERN = ['pkkkk..',
           'P...k..',
           'P..kkk.',
           'P.kGgGk',
           'P.kgwgk',
           'P.kGgGk',
           'P.kkkkk']
BOX = ['..kkk..',
       '.k...k.',
       'TTTTTTT',
       'tttyttt',
       'ddddddd']


BOAT = ['w.................w',
        'wWc....bbb....cccWw',
        '.WWWWWWWWWWWWWWWWW.',
        '.rrrrrrrrrrrrrrrrR.',
        '..WwwwwwwwwwwwwWW..',
        '...sssssssssssss...']


def boat(d, k):
    """The rowing boat tied to the pier: it lifts a pixel for half the loop."""
    y = 57 if 6 <= (k % 24) < 18 else 56
    px = at(sprite(BOAT, {'w': '#F2E6C8', 'W': '#C8B898', 'r': '#3C88A8', 'R': '#2A6484', 'b': WOOD[3],
                          'c': WOOD[2], 's': '#5C6C74'}), 1, y)
    d.update(outlined(px, INK))
    for x in range(3, 19):
        d[(x, 63)] = mix(d[(x, 63)], '#C8B898', 0.2)


ANGLER = ['...ww........',
          '...ww........',
          '..RRrr.......',
          '.RRrrrr......',
          '.RRrrrrr.....',
          '.PppppppP....',
          '.HHhffff.....',
          '.HHffkfk.....',
          '.HHfffffo....',
          '..Hofffo.....',
          '..GgggG......',
          '.YYyyyy......',
          'YYyyyyyyy....',
          'YYyYYYyyyff..',
          'YYyyyYYYYff..',
          'YYyyyyy......',
          '.YYyyybbbbb..',
          '..YYybbbbbbb.',
          '........BBbb.',
          '........BBb..',
          '........BBb..',
          '........Oooo.',
          '........OOOOo']
ANGLER_PAL = {'w': '#FFF2DC', 'R': '#94264C', 'r': '#CC3E62', 'P': '#E88CA0', 'p': '#FFC0C4', 'H': '#5C3028', 'h': '#8A4C34',
              'f': '#FFCFA0', 'o': '#E89C78', 'k': '#2A1830', 'G': '#2E7C78', 'g': '#54B0A0', 'Y': '#C07C20',
              'y': '#F6BC3C', 'b': '#3C5C8C', 'B': '#2A4068', 'O': '#6C3C2C'}


def angler(lean, wow):
    """Our angler, from the pom of her hat to her boots, sitting on the deck; lean: how many pixels
    she leans back against the pull; wow: her mouth open at the sight."""
    px = at(sprite(ANGLER, ANGLER_PAL), 8, DECK - 18)
    if wow:
        px[(15, DECK - 9)] = '#8C2C40'
    out = {}
    for (x, y), c in px.items():
        j = y - (DECK - 18)
        out[(x - (lean if j < 13 else 0), y)] = c
    return out


HAND = (20, DECK - 5)
# the rod's bend, from still to its deepest: the middle of its curve, and its tip
ROD = [((26, 35), (33, 29)), ((26, 33), (34, 31)), ((27, 31), (34, 34)), ((27, 29), (33, 37))]


def curve(a, b, c, steps=80):
    """The pixels of a quadratic curve from a to c, pulled toward b, with no corners doubled."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        p = tuple(int(round((1 - t) ** 2 * a[j] + 2 * t * (1 - t) * b[j] + t * t * c[j])) for j in (0, 1))
        if not pts or pts[-1] != p:
            pts.append(p)
    i = 1
    while i < len(pts) - 1:
        (x0, y0), (x1, y1) = pts[i - 1], pts[i + 1]
        if abs(x1 - x0) == 1 and abs(y1 - y0) == 1:
            pts.pop(i)
        else:
            i += 1
    return pts


def rod(bend, art):
    mid, tip = ((x - 2 * art, y) for x, y in ROD[bend])   # a little shorter beside the larger fish
    pts = curve((HAND[0] - 2, HAND[1] + 2), mid, tip)
    out = {}
    for i, p in enumerate(pts):
        out[p] = '#8A4A34' if i < 4 else '#E0A060' if i < len(pts) * 0.65 else '#FFE0A8'
    out[(HAND[0], HAND[1] + 1)] = '#9CB4B4'            # the reel
    return out, tip


# ---- the fish

CORAL = ['#A82A44', '#E4484C', '#FF7058', '#FF9C74']
GOLD = ['#E89830', '#FFC040', '#FFE07C', '#FFF4BC']


def inside(p, poly):
    x, y = p
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def fish(cx, cy, angle, bend, length, flap=0.0):
    """Our fish, heading left: its middle at (cx, cy), its nose up by `angle` degrees, its body bowed
    so that it heads `bend` degrees lower at the nose than at the tail. Returns its pixels and where its mouth is.

    It is worked out along its spine: t runs 0 at the nose to 1 where the tail fin begins, and v from
    -1 at the back to 1 at the belly. The back is coral, the belly gold, the fins wide."""
    body = length * 0.78
    half = body * 0.235
    n = 120
    spine = []                                   # (x, y, heading) from the nose to the tail's root
    x = y = 0.0
    for i in range(n + 1):
        t = i / n
        h = math.radians(angle - bend * (0.5 - t))
        spine.append((x, y, h))
        x += math.cos(h) * body / n
        y += math.sin(h) * body / n
    mx, my, _ = spine[int(n * 0.55)]
    spine = [(a - mx + cx, b - my + cy, h) for a, b, h in spine]

    def wide(t):
        return half * max(0.0, (math.sin(math.pi * min(1, t ** 0.62 * 0.93 + 0.035))) ** 0.85) + 0.35

    def frame(t, v):
        """The point v pixels off the spine at t (minus: toward the back)."""
        if t > 1:
            a, b, h = spine[-1]
            return (a + math.cos(h) * (t - 1) * body - math.sin(h) * v, b + math.sin(h) * (t - 1) * body + math.cos(h) * v)
        a, b, h = spine[max(0, min(n, int(round(t * n))))]
        return a - math.sin(h) * v, b + math.cos(h) * v
    w = length / 16.0
    out = {}

    def fin(pts, colour):
        poly = [frame(t, v * w) for t, v in pts]
        for yy in range(int(min(q[1] for q in poly)) - 1, int(max(q[1] for q in poly)) + 2):
            for xx in range(int(min(q[0] for q in poly)) - 1, int(max(q[0] for q in poly)) + 2):
                if inside((xx + 0.01, yy + 0.01), poly):
                    out[(xx, yy)] = colour(xx, yy)

    def rays(a, b, root):
        rx, ry = frame(*root)
        return lambda xx, yy: a if int(math.degrees(math.atan2(yy - ry, xx - rx)) // 16) % 2 else b
    f = flap
    # the tail, in two lobes; the sail on its back; the small fins under it
    fin([(0.92, -0.9), (1.14, -3.4 + f), (1.42, -5.0 + f), (1.36, -2.2 + f), (1.24, 0.0 + f / 2), (1.36, 2.2 + f), (1.42, 4.6 + f),
         (1.14, 3.0 + f), (0.92, 0.9)], rays(CORAL[2], CORAL[1], (0.9, 0)))
    fin([(0.32, -2.0), (0.50, -5.4), (0.66, -5.2), (0.84, -3.4), (0.80, -1.0)], rays(CORAL[1], CORAL[0], (0.5, 0)))
    if length > 19:
        fin([(0.72, 1.4), (0.88, 4.4), (0.98, 3.6), (0.88, 0.8)], rays(GOLD[0], GOLD[0], (0.6, 0)))
    for yy in range(int(cy - length), int(cy + length) + 1):
        for xx in range(int(cx - length), int(cx + length) + 1):
            best = min(range(n + 1), key=lambda i: (spine[i][0] - xx) ** 2 + (spine[i][1] - yy) ** 2)
            a, b, h = spine[best]
            t = best / n
            v = -(xx - a) * math.sin(h) + (yy - b) * math.cos(h)
            along = (xx - a) * math.cos(h) + (yy - b) * math.sin(h)
            if abs(along) > 0.75 or abs(v) > wide(t):
                continue
            u = v / wide(t)
            if u < -0.62:
                c = CORAL[0] if t > 0.22 else CORAL[1]
            elif u < -0.12:
                c = CORAL[1]
            elif u < 0.18:
                c = CORAL[2]
            elif u < 0.5:
                c = GOLD[1]
            else:
                c = GOLD[2]
            if 0.27 < t < 0.27 + 1.0 / body and abs(u) < 0.75:
                c = CORAL[0] if u < 0.2 else GOLD[0]          # the gill
            out[(xx, yy)] = c
    # the wide fin at its side
    fin([(0.32, 1.2), (0.46, 4.4 - f), (0.64, 6.0 - f), (0.64, 3.4 - f), (0.52, 1.2)], rays(GOLD[0], CORAL[2], (0.3, 0)))
    ex, ey = (int(round(q)) for q in frame(0.15, -0.22 * half))
    out[(ex, ey)] = INK
    out[(ex + 1, ey)] = '#FFFFFF'
    if length > 19:
        out[(ex, ey - 1)] = INK
        out[(ex + 1, ey - 1)] = '#FFFFFF'
    m = spine[0]
    return out, (int(round(m[0])) - 1, int(round(m[1])))


def path(art):
    """Where the fish is in each frame of its leap: its middle, the angle of its nose, its bow."""
    x0, x1, high = (BURST[0], FLOAT[0], 19) if not art else (BURST[1], FLOAT[1] - 3, 34)
    out = []
    for i, hold in enumerate(POSES):
        t = (i + 0.5) / len(POSES)
        y = WET + 2 - high * (1 - (2 * t - 1) ** 2)
        out += [(x0 + (x1 - x0) * t, y, 62 * math.cos(math.pi * t), 26)] * hold
    return out


# ---- water: rings, splashes and drops

FOAM = ['#E6FBF0', '#A8E4DC', '#5CB0B4', '#2E7C88']


def ring(d, cx, cy, r, s, gap=0):
    """An oval ring on the water of half-width r, mixed s strong into it: its near edge lighter."""
    if s <= 0:
        return
    ry = r * 0.3
    for x in range(int(cx - r), int(cx + r) + 1):
        u = (x - cx) / r
        e = ry * math.sqrt(max(0.0, 1 - u * u))
        for y, a in ((round(cy - e), 0.75), (round(cy + e), 1.0)):
            if (x, y) in d and y > SHORE + 3:
                d[(x, y)] = mix(d[(x, y)], FOAM[1], round(s * a * 10) / 10)


SPLASH = [['.....a.....', '...a.a..a..', '..bab.aab..', '.bbabbbabb.', 'ccbbabbabcc'],
          ['a....a....a', '.a..aa...a.', '.ba.ab..ab.', '.bbaabbaab.', 'cbbbabbabbc', 'ccbbbbbbbcc'],
          ['.....a.....', '.a...b...a.', '.b..bb..b..', 'cbbbcbbcbbc', '.ccbcbcbcc.'],
          ['...........', '.....b.....', '.b.cbcbc.b.', '.cccbcbccc.']]


def splash(d, cx, cy, i):
    """The water thrown up, i frames after: its first shape for one frame, the rest for two each."""
    i = (i + 1) // 2 if i >= 0 else -1
    if 0 <= i < len(SPLASH):
        rows = SPLASH[i]
        for (x, y), c in sprite(rows, {'a': FOAM[0], 'b': FOAM[1], 'c': FOAM[2]}).items():
            p = (cx - 5 + x, cy + 1 - len(rows) + 1 + y)
            if p in d:
                d[p] = c


RELIGHT = 5


class Drops:
    """Drops of spray, each thrown from a place at a frame and falling on its own line; one that
    would light a pixel another lit within RELIGHT frames is not thrown."""

    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.seen = {}                           # pixel: the frames it is lit
        self.frames = [dict() for _ in range(FRAMES)]

    def throw(self, k, x, y, vx, vy, floor, g=0.62):
        pts = []
        j = 0
        while y <= floor and j < 14:
            p = (int(round(x)), int(round(y)))
            if not 0 <= p[0] < N or p[1] < 0:
                return False
            pts.append((k + j, p))
            x, y, vy, j = x + vx, y + vy, vy + g, j + 1
        for kk, p in pts:
            for dx in (-1, 0, 1):
                for q in self.seen.get((p[0] + dx, p[1]), ()):
                    if abs(q - kk) < (RELIGHT if dx == 0 else 1):
                        return False
        if len({p for _, p in pts}) < len(pts) - 1 or len(pts) < 3:
            return False
        for i, (kk, p) in enumerate(pts):
            self.seen.setdefault(p, []).append(kk)
            self.frames[kk % FRAMES][p] = FOAM[0] if i < len(pts) * 0.6 else FOAM[1]
        return True

    def spray(self, k, cx, cy, count, spread, up, floor):
        made = 0
        for _ in range(count * 12):
            if made == count:
                break
            a = self.rnd.uniform(-1, 1)
            made += self.throw(k + self.rnd.randrange(2), cx + a * 4, cy + self.rnd.uniform(-2, 1), a * spread, -self.rnd.uniform(0.3, 1) * up, floor + self.rnd.choice((-1, 0, 1)))


# ---- the game's parts

ZONES = [('#7C1C38', '#F0404C', '#FF8070'), ('#8C5818', '#F8C038', '#FFE88C'), ('#14603C', '#34B85C', '#8CE884')]


class Meter:
    """The tension meter: a brass-framed tube, red over yellow over green, and a white pointer."""

    def __init__(self, art):
        self.x, self.y0, self.y1 = (58, 29, 60) if not art else (58, 14, 60)
        self.span = self.y1 - self.y0 - 3

    def zone(self, u):
        return 0 if u > 0.76 else 1 if u > 0.46 else 2

    def row(self, u):
        return int(round(self.y1 - 2 - u * self.span))

    def draw(self, d, u):
        x, y0, y1 = self.x, self.y0, self.y1
        px = {}
        for y in range(y0, y1 + 1):
            for i in range(5):
                if y in (y0, y1) or i in (0, 4):
                    if not (y in (y0, y1) and i in (0, 4)):
                        px[(x + i, y)] = '#F0D090' if i == 0 or y == y0 else '#A87844'
                else:
                    z = self.zone((y1 - 1 - y) / (y1 - y0 - 2))
                    px[(x + i, y)] = ZONES[z][(2, 1, 1)[i - 1]]
        d.update({p: c for p, c in outlined(px, INK).items() if p[0] < N})
        m = self.row(u)
        for i in (1, 2, 3):
            d[(x + i, m)] = INK
        mark = {(x - 1 - i, m + j): '#FFFFFF' for i in range(3) for j in range(-i, i + 1)}
        d.update(outlined(mark, INK, diagonal=True))


def tension(k):
    """How hard the line pulls: 0 slack .. 1 breaking. The pointer holds each place for two frames."""
    k = k // 2 * 2
    keys = [(0, .20), (4, .24), (8, .20), (9, .28), (12, .24), (14, .42), (16, .52), (19, .68), (22, .80), (25, .84), (29, .80),
            (33, .62), (37, .42), (42, .24), (45, .20), (48, .20)]
    for (a, u), (b, w) in zip(keys, keys[1:]):
        if a <= k <= b:
            return u + (w - u) * (k - a) / (b - a)


ICONS = [(['..aaa..', 'b.aaaa.', 'bbaaaka', 'b.cccc.', '..cc...'], {'a': '#6CB8F0', 'b': '#3C7CC0', 'c': '#D8F0FF'}),
         (['..aaa..', 'b.aaaa.', 'bbaaaka', 'b.cccc.', '..cc...'], {'a': '#8CD068', 'b': '#4C9850', 'c': '#F0F4B0'}),
         (['.aaa...', '.abb...', '.abb...', '.abbbb.', '.ccccc.'], {'a': '#E0A468', 'b': '#A86840', 'c': '#5C3430'})]


def catch(d, x, y):
    """The day's catch: two small fish and an old boot."""
    for i, (rows, pal) in enumerate(ICONS):
        d.update(outlined(at(sprite(rows, dict(pal, k=INK)), x + i * 9, y), INK))


# ---- what grows in the shallows

REED = {'s': '#5C8C4C', 'l': '#98BC5C', 'd': '#2C5C44', 'h': '#8C5434', 'H': '#C0804C'}


def reeds(d, stems, k):
    """Bulrushes: each stem from its foot up, its head a pixel over for a third of the loop."""
    for i, (x, foot, h, lean, head) in enumerate(stems):
        sway = 1 if 16 <= (k + i * 7) % FRAMES < 32 else 0
        px = {}
        for j in range(h):
            xx = x + int(round(lean * (j / h) ** 2 * 2)) + (sway if j > h * 0.6 else 0)
            px[(xx, foot - j)] = REED['l'] if j > h * 0.45 else REED['s'] if j > 2 else REED['d']
            if head and h - 6 <= j < h - 1:
                px[(xx, foot - j)] = REED['H']
                px[(xx - 1, foot - j)] = REED['h']
        for p, c in px.items():
            if p in d:
                d[p] = c


PAD = ['..lllg...', 'lggggg.lg', 'ggggg.ggd', '.ddggggd.']
PADS = ['.llg.', 'lg.gd', '.ddd.']
FLOWER = ['..w..', 'pwywp', '.ppp.']


def pads(d, spots, flower):
    pal = {'l': '#8CC868', 'g': '#4C9858', 'd': '#286850', 'w': '#FFF4F4', 'p': '#F4A4C4', 'y': '#FFD860'}
    for x, y, big in spots:
        d.update({p: c for p, c in at(sprite(PAD if big else PADS, pal), x, y).items() if p in d})
    if flower:
        d.update(at(sprite(FLOWER, pal), *flower))


# ---- a frame

def backdrop(art):
    d = {}
    for y in range(N):
        for x in range(N):
            d[(x, y)] = stops_colour(DAWN if art else NIGHT, y)
    if art:
        for x0, x1, y, c in ((40, 57, 6, '#E8B49C'), (44, 63, 7, '#B89C9C'), (0, 10, 16, '#F4C8A0'), (0, 7, 17, '#C8AC9C'),
                             (50, 60, 18, '#FCE0B4'), (46, 63, 19, '#E8B898')):
            for x in range(x0, x1 + 1):
                d[(x, y)] = c
        peak(d, 32, 9, SHORE - 1, 0.80)
    else:
        peak(d, 36, 27, SHORE - 1, 0.85)
        for x, y, c in ((5, 9, '#5C7C94'), (58, 6, '#8CA8B4'), (3, 20, '#34546C'), (61, 19, '#3C5C74'), (56, 1, '#34546C'), (9, 2, '#3C5C74')):
            d[(x, y)] = c
    hills(d, art)
    return d


def line(d, pts, s=0.75):
    for p in pts:
        if p in d:
            d[p] = mix(d[p], '#F0F4E4', s)


BOBBER = ['.k.', 'rrr', 'rRR', 'wwW']


def bobber(d, x, y, sunk=0):
    """The float with its waterline at row y: `sunk` of its rows are under."""
    px = at(sprite(BOBBER, {'k': '#F8F0D8', 'r': '#FF4A48', 'R': '#C02840', 'w': '#FFFFFF', 'W': '#C8D8DC'}), x - 1, y - 3 + sunk)
    d.update({p: c for p, c in px.items() if p[1] <= y})


def bend_at(k):
    """The rod's bend: deepest while the fish pulls below, easing as it flies."""
    for first, bend in ((LAND + 2, 0), (LAND + 1, 1), (LAND - 3, 2), (LEAP + 3, 1), (LEAP + 1, 2), (UNDER + 4, 3),
                        (UNDER + 2, 2), (UNDER, 1)):
        if k >= first:
            return bend
    return 0


def compose(k, art, land, spray, way):
    d = dict(land)
    lake(d, k)
    glints(d, k)
    mist(d, k)
    fx, fy = FLOAT[art], WET
    out_x = BURST[art]
    bend = bend_at(k)
    if art:
        pads(d, [(23, 58, True), (33, 61, True), (30, 53, False)], (28, 56))
    else:
        pads(d, [(31, 53, False)], (31, 51))
    # rings: a slow one round the resting float, then those the fish leaves
    for start in (0, 8, UP + 5):
        i = (k - start) // 2
        if 0 <= i < 4:
            ring(d, fx, fy, 3 + 2 * i, (0.5, 0.4, 0.28, 0.14)[i])
    for at_x, start, lives in ((out_x, LEAP, 6), (fx, LAND, 8), (fx, LAND + 4, 6)):
        i = (k - start) // 2
        if 0 <= i < lives:
            ring(d, at_x, fy, 4 + 2.5 * i, 0.75 * (1 - i / lives))
    pier(d)
    glow = {(x, y): 0.5 * (1 - math.hypot(x - 4, (y - DECK + 8) * 1.1) / 9) for x in range(14) for y in range(DECK - 17, DECK + 3)}
    for p, a in glow.items():
        if a > 0:
            d[p] = mix(d[p], '#FFB050', round(a * 8) / 8)
    d.update(at(sprite(LANTERN, {'p': WOOD[4], 'P': WOOD[2], 'k': '#1C2030', 'G': '#F8A83C', 'g': '#FFD468', 'w': '#FFF8D0'}), 0, DECK - 12))
    d.update(outlined(at(sprite(BOX, {'k': '#C8D4D0', 'T': '#7CD0B4', 't': '#3C9484', 'y': '#FFD868', 'd': '#286860'}), 0, DECK - 5), INK))
    for x in range(0, 20):
        d[(x, DECK)] = WOOD[5] if x % 5 else WOOD[4]
    boat(d, k)
    stick, tip = rod(bend, art)
    # the line, the float and the fish
    i = k - LEAP
    swim = None
    if 0 <= i < AIR:
        cx, cy, ang, bow = way[i]
        swim, mouth = fish(cx, cy, ang, bow, 15 if not art else 20)
        line(d, curve(tip, ((tip[0] + mouth[0]) / 2, (tip[1] + mouth[1]) / 2), mouth)[1:] if mouth[1] <= fy else curve(tip, (fx, (tip[1] + fy) / 2), (mouth[0], fy))[1:])
        bx, by = ((tip[0] + mouth[0]) / 2, (tip[1] + mouth[1]) / 2)
        if not art and math.dist(tip, mouth) > 8:
            d.update(outlined(at(sprite(['rr', 'ww'], {'r': '#FF4A48', 'w': '#FFFFFF'}), int(bx), int(by)), INK))
        body = outlined(swim, INK)
        d.update({p: c for p, c in body.items() if p[1] <= fy and p in d})
    elif UNDER <= k < LEAP:
        run = fx + round((out_x - fx) * min(1, (k - UNDER) // 2 * 2 / (LEAP - UNDER - 2)))
        line(d, curve(tip, ((tip[0] + run) / 2, (tip[1] + fy) / 2), (run, fy))[1:])
        ring(d, run, fy, 2, 0.6)
    elif LAND <= k < UP:
        line(d, curve(tip, (tip[0] + 1, fy - 5), (fx, fy))[1:], 0.6)
    else:
        sunk = 1 if k in NIBBLE or k == UP + 1 or k in (UP + 4, UP + 5) else 2 if k == UP else 0
        line(d, curve(tip, (tip[0] + 2, fy - 6), (fx, fy - 3 + sunk))[1:-1], 0.6)
        bobber(d, fx, fy, sunk)
    splash(d, out_x, fy, k - LEAP)
    splash(d, fx, fy, k - LAND + 1)
    for p, c in spray[k].items():
        if swim is None or p not in swim:
            d[p] = c
    d.update(outlined(angler(1 if UNDER + 4 <= k < LAND else 0, LEAP <= k < LAND + 4), INK))
    d.update(stick)
    for q, c in sprite(['ff', 'ff'], {'f': '#FFCFA0'}).items():
        d[(HAND[0] - 2 + q[0], HAND[1] + q[1])] = c
    Meter(art).draw(d, tension(k))
    if art:
        reeds(d, [(48, 63, 11, -1, True), (51, 63, 15, 0, True), (53, 63, 9, 1, False), (50, 63, 7, -1, False)], k)
        catch(d, 3, 3)
    else:
        reeds(d, [(23, 63, 10, -1, False), (25, 63, 13, 0, True), (27, 63, 8, 1, False)], k)
        catch(d, 32, 58)
    return {p: c for p, c in d.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def calm(frames, step=6):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three
    frames running, by `step` luma or more each time, one of them takes the colour it has a
    frame before or after, or a neighbour's: the choice that looks most like the pixels round it,
    so that no stray dot is left in the air."""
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


def pictures(art):
    land = backdrop(art)
    way = path(art)
    drops = Drops(7)
    fy = WET
    up = 3.0 if not art else 4.2
    drops.spray(LEAP, BURST[art], fy - 4, 5 if not art else 7, 0.9, up, fy)
    for i in (2, 5, 8):                          # what runs off the fish as it flies
        cx, cy, _, _ = way[i]
        drops.spray(LEAP + i, cx + 5, cy + 5, 2, 0.4, 0.6, fy)
    drops.spray(LAND, FLOAT[art], fy - 4, 7 if not art else 9, 1.1, up, fy)
    frames = [compose(k, art, land, drops.frames, way) for k in range(FRAMES)]
    print('art' if art else 'face', 'pixels held back:', calm(frames))
    return frames


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    frames = pictures(v.art)
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('lake', moving, role='light', lit=False)


KEEP = set(CORAL) | set(GOLD) | {c for z in ZONES for c in z} | set(ANGLER_PAL.values()) | {INK, '#FFFFFF'}

if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    gk.finish(problems, code)
