"""kart-race: Kart Race, a screen from a go-kart game of our own, seen from low behind the last of three karts.
Pale tarmac bends along a beach: a red and cream kerb on both sides, sand, parasols and the sea with a sailing
boat on the left, a low wall, tyre stacks and palms on the right, a chequered arch far off at the
bend, a striped blimp in a clear summer sky.

The karts are round and chunky, drawn from strings at the size nearest to us (HEAD, BODY, TYRE) and cut down by
taking out columns and rows, so that a kart further off keeps crisp edges. The drivers are people.

The story, once a loop: the rival eases back until the karts are side by side, they bump softly and a puff of
sand goes up, both drivers look at each other, our kart noses ahead; on the next bend the rival takes the place back,
which is where the loop began.

The road moves in true perspective: a thing at depth z stands z away at row HORIZON + A / z. Kerb, wall and
tarmac repeat along z, so each pixel of them changes at one slow rate wherever it is (a kerb block is six frames
long), and where a block would be thinner than a pixel and a half its two colours run together."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, hexc, sprite, at, noise, near_calm, stops_colour, text  # noqa: E402

SLUG = 'kart-race'
FRAMES = 48
SPEED = 200
META = {"title": "Kart Race", "category": "creative",
        "description": "Three go-karts race round a bend by the sea: two bump side by side, the drivers trade a look, "
                       "and a striped blimp floats over the beach. #gokart #racing #pixelart"}

INK = '#20203C'
TEXT = ('#0A1840', '#5C0A38')                     # the series' daytime pair: the clock navy, the date plum
SKY = [(0, '#70BCE4'), (32, '#BCECF0')]           # the face: the lower, paler half of the art version's sky, in one even slope
SKY_TONES = 11
SKY_ART = [(0, '#1C70C4'), (12, '#3C9CDC'), (25, '#BCECF0')]
SEA = [(0, '#1C7CB0'), (3, '#2494BC'), (9, '#3CB8C4'), (16, '#6CD4CC')]
SAND = ['#E8C888', '#F0D498', '#F6DFAA']
ROAD = ['#A6A8B4', '#AEB0BC']
KERB = ['#DC5450', '#F2DCC8']
WALL = ['#EFE6DC', '#8CCCD4']
GRASS = ['#58A850', '#68B858']


# ---- the road in perspective

class View:
    """Where the road lies: its horizon, how fast rows spread (a: a kerb pair is 1 long in z), how wide it
    is, and how far its far end bends to the right."""

    def __init__(self, art):
        self.art = art
        self.horizon = 25 if art else 32
        self.deep = N - 1 - self.horizon          # rows from the horizon to the foot of the panel
        self.a = 62.0 if art else 46.0
        self.half = 0.80 if art else 0.98         # half the road's width, in px a row of depth
        self.bend = 9

    def centre(self, dy):
        u = max(0.0, 1 - dy / self.deep)
        return 29 + self.bend * u * u

    def x(self, dy, lat):
        """The column of a place `lat` half-roads right of the middle, dy rows below the horizon."""
        return self.centre(dy) + lat * self.half * dy


KERB_LOOPS = 4                                    # kerb pairs that go by in a loop
KERB_OUT = 1.17                                   # its outer edge, in half-roads


def ground(v, k, x, y):
    """The colour of the land, the sea or the road at (x, y) in frame k."""
    dy = y - v.horizon + 0.5
    z = v.a / dy + KERB_LOOPS * k / FRAMES
    lat = (x + 0.5 - v.centre(dy)) / (v.half * dy)
    px = v.a / (dy * dy)                          # how much of z one row covers here
    if abs(lat) <= 1:
        return ROAD[int(z * 0.5 % 1 < 0.5)] if px < 0.8 else ROAD[0]
    if abs(lat) <= KERB_OUT or abs(lat) * v.half * dy < v.half * dy + 1:
        on = int(z % 1 < 0.5)
        return mix(KERB[on], mix(KERB[0], KERB[1], 0.5), min(1, max(0, (px - 0.10) / 0.22)))
    if lat < 0:
        shore = -2.7 - 0.10 * math.sin(dy * 1.1)
        if lat < shore:
            edge = (shore - lat) * v.half * dy
            if edge < 1.5 and dy > 1.5:
                return '#E4F8F0'
            return stops_colour(SEA, int(dy))
        if (shore - lat) * v.half * dy > -1.6 and dy > 2:
            return '#D4B47C'                      # wet sand
        return SAND[1 + (noise(int(z * 2), int(lat * 3), 3) > 0.6)] if px < 0.35 and lat < -1.35 else SAND[1]
    if lat < 1.42:
        return SAND[0]
    return GRASS[int(z * 0.5 % 1 < 0.5)] if px < 0.4 else GRASS[0]


def wall(v, d, k):
    """The low wall along the inland side: wide panels, cream and pale aqua, with a lit top."""
    for x in range(N):
        best = None
        if v.x(1, 1.42) >= x + 0.5:
            continue                              # left of where the wall comes into sight
        for i in range(8, 10 * v.deep):           # the depth at which the wall's foot crosses this column
            dy = i / 8
            if v.x(dy, 1.42) >= x + 0.5:
                best = dy
                break
        if best is None or best > v.deep + 12:
            continue
        foot, tall = v.horizon + best, max(1.6, 0.27 * best)
        z = v.a / best + KERB_LOOPS * k / FRAMES
        on = WALL[int(z * 0.5 % 1 < 0.5)]
        c = mix(on, mix(*WALL, 0.5), min(1, max(0, (2.2 - 0.06 * best * best * v.a / 46) / 2.2)))
        for y in range(int(round(foot - tall)), int(round(foot)) + 1):
            if 0 <= y < N:
                d[(x, y)] = '#FFFFFF' if y == int(round(foot - tall)) and best > 5 else \
                    mix(c, '#405070', 0.30) if y >= int(round(foot)) and best > 5 else c


# ---- things beside the road, drawn at any size: h their height and x, y the middle of their foot

def parasol(h, x, y, tone):
    """A beach parasol on a pole, its panels striped, and a towel in its shade."""
    d = {}
    r, top = max(2, round(h * 0.52)), round(y - h)
    if h > 7:
        for i in range(-r, round(r * 0.4) + 1):
            d[(x + i, y + 1)] = '#D0AC74'
    for j in range(top, y + 1):
        d[(x, j)] = '#F4F0E8'
        if h > 15:
            d[(x + 1, j)] = '#B8A890'
    deep = max(2, round(h * 0.42))
    for j in range(deep):
        w = int(round(r * math.sqrt(1 - (1 - (j + 0.8) / deep) ** 2)))
        for i in range(-w, w + 1):
            u = i / max(1, w)
            panel = int((u + 1) / 2 * 4.99) % 2
            c = tone if not panel else '#FFF4E0'
            if u > 0.55 or j == deep - 1:
                c = mix(c, '#503060', 0.18)
            d[(x + i, top + j)] = c
    d[(x, top - 1)] = '#F4F0E8'
    return d


def palm(h, x, y, lean):
    """A palm: a bowed trunk, seven arching fronds in three greens, the sun on the left."""
    d = {}
    w = h / 14
    cx, cy = x, y
    for j in range(round(h * 0.74) + 1):
        t = j / max(1, h * 0.74)
        cx, cy = x + lean * h * 0.16 * t * t, y - j
        half = max(0.5, w * (1 - 0.45 * t))
        for i in range(int(round(cx - half + 0.01)), int(round(cx + half + 0.01))):
            d[(i, cy)] = '#C89058' if i < cx - half * 0.1 else '#8C5C40'
    fronds = [(-0.50, 0.12, 0), (0.50, 0.14, 0), (-0.44, -0.14, 1), (0.44, -0.12, 1), (-0.20, -0.26, 2), (0.24, -0.25, 2)]
    thick = max(1.0, h / 11)
    for fx, fy, t in fronds:
        steps = int(h * 2) + 4
        for s in range(steps + 1):
            u = s / steps
            px = cx + fx * h * u
            py = cy + (fy * u - 0.22 * (u - u * u) * 2) * h
            half = thick * (1 - 0.75 * u)
            for j in range(int(round(py - half * 0.4)), int(round(py + half)) + 1):
                d[(int(round(px)), j)] = ('#2C7C50', '#3C9C54', '#6CC45C')[t] if j < py + half * 0.5 else \
                    ('#1E6048', '#2C7C50', '#3C9C54')[t]
    if h > 12:
        d[(round(cx), cy + 1)] = '#A06038'
        d[(round(cx) + 1, cy + 1)] = '#704030'
    return d


def tyres(h, x, y):
    """A stack of three fat tyres, the middle one painted cream."""
    d = {}
    w = max(2, round(h * 0.42))
    each = h / 3
    for j in range(max(3, round(h))):
        n = min(2, int(j / each))
        u = (j - n * each + 0.5) / each
        half = w - (1 if (u < 0.22 or u > 0.82) and h > 7 else 0)
        for i in range(-half, half + 1):
            s = i / w
            base = ('#4A4C68', '#F0DCC8', '#4A4C68')[n]
            c = mix(base, '#FFFFFF', 0.22) if s < -0.35 and u < 0.7 else mix(base, '#181830', 0.34) if s > 0.5 or u > 0.78 else base
            d[(x + i, y - round(h) + 1 + j)] = c
    if h > 6:
        for i in range(-w + 2, w - 1):
            d[(x + i, y - round(h) + 1)] = '#2C2C48'
    return d


# what stands beside the road: its kind, its place across (in half-roads), where in the loop it comes, its height a row
SPACING = 4                                       # KERB_LOOPS: everything moves one place on in a loop
THINGS = [('parasol', -1.95, 0.4, 0.78, '#EC5C6C'), ('parasol', -2.25, 2.3, 0.78, '#3C9CC8'),
          ('tyres', 1.27, 1.5, 0.36, None), ('palm', 2.1, 0.2, None, -1),
          ('palm', 2.7, 2.2, None, 1)]


def roadside(v, k):
    """The things beside the road in frame k: (how many rows below the horizon, how solid, its pixels)."""
    out = []
    for kind, lat, phase, tall, extra in THINGS:
        tall = tall or (1.6 if v.art else 1.28)
        for m in range(8):
            z = phase + SPACING * m - KERB_LOOPS * k / FRAMES
            if z < 0.9:
                continue
            dy = v.a / z
            start = 8 if kind == 'parasol' else 5.5      # it comes out of the sea air here
            if dy < start:
                continue
            show = min(1, math.ceil((dy - start) * 1.6) / 4)
            dy = round(dy)
            x, y, h = round(v.x(dy, lat)), v.horizon + dy, tall * dy
            if not -24 < x < N + 24:
                continue
            px = parasol(h, x, y, extra) if kind == 'parasol' else palm(h, x, y, extra) if kind == 'palm' else tyres(h, x, y)
            if not v.art:
                px = {p: c for p, c in px.items() if not near_calm(*p)}
            far = round(max(0, 1 - (dy - 5) / 7) * 5) / 5 * 0.45
            out.append((dy, show, {p: mix(c, '#B8DCDC', far) for p, c in px.items()}))
    return out


# ---- far off

BOAT = ['....w....',
        '...ww....',
        '...wwW...',
        '..wwwW...',
        '.wwwwWW..',
        '.wwwwWWW.',
        '....m....',
        'rrrrrrrrr',
        '.RRRRRRR.']
SMALL_BOAT = ['..w..', '..wW.', '.wwW.', '.wwWW', 'rrrrr', '.RRR.']
BLIMP = ['.......ccccrrrrcccc......tt',
         '....cccccccrrrrrccccccc.ttt',
         '..rrccccccrrrrrrrcccccccTTT',
         '.rrrrccccrrrrrrrrrccccrrrTT',
         'rrrrrccccrrrrrrrrrccccrrrrr',
         'rrrrrccccrrrrrrrrrccccrrrrr',
         '.RRRRCCCCRRRRRRRRRCCCCRRRTT',
         '..RRRCCCCCRRRRRRRCCCCCCCTTT',
         '....CCCCCCCRRRRRCCCCCCC.TTT',
         '.......CCCCRRRRCCCC......TT',
         '..........ggGGgg...........',
         '...........GGGG............']
SMALL_BLIMP = ['..ccrrcc...', '.rccrrccrt.', 'rrccrrccrrt', '.RCCRRCCRT.', '..CCRRCC...', '....GG.....']
BLIMP_PAL = {'c': '#FFF4DC', 'C': '#D8C8C8', 'r': '#F4705C', 'R': '#C44C5C', 't': '#FFC848', 'T': '#D89838', 'g': '#F0F4FF',
             'G': '#44507C'}
ARCH = ['rrrrrrrrrrrrrrrrrr',
        'kkwwkkwwkkwwkkwwkk',
        'kkwwkkwwkkwwkkwwkk',
        'wwkkwwkkwwkkwwkkww',
        'wwkkwwkkwwkkwwkkww',
        'rR..............rR']


def breath(k, size, turns=1, phase=0.0):
    return int(round(size * math.sin(2 * math.pi * (turns * k / FRAMES + phase))))


def cloud(cx, foot, blobs):
    d = {}
    for dx, dy, r in blobs:
        for y in range(-r, r + 1):
            for x in range(-r - 1, r + 2):
                if math.hypot(x, y) <= r + 0.3 and foot - dy + y <= foot:
                    q = (cx + dx + x, foot - dy + y)
                    d[q] = '#FFFFFF'
    return {(x, y): '#D4EAF4' if y >= foot - 1 and (x, y - 3) in d or (x + 1, y) not in d and (x, y - 1) in d else c
            for (x, y), c in d.items()}


def face_sky(y):
    """The face's sky at row y: a colour of PALETTE where one is all but the same, so that both versions
    together stay within the 240 colours the kit keeps exact."""
    tone = rgb(stops_colour(SKY, round(y * SKY_TONES / 32) * 32 / SKY_TONES))
    near = min(PALETTE, key=lambda c: max(abs(a - b) for a, b in zip(rgb('#' + c), tone)))
    return '#' + near if max(abs(a - b) for a, b in zip(rgb('#' + near), tone)) <= 2 else hexc(tone)


def scenery(v, k):
    """Sky, clouds, hills, sea, road and everything beside it."""
    d = {}
    for y in range(N):
        for x in range(N):
            d[(x, y)] = ground(v, k, x, y) if y >= v.horizon else stops_colour(SKY_ART, y) if v.art else face_sky(y)
    h = v.horizon
    over = []
    if v.art:
        over.append(cloud(27, 22, [(-5, 1, 2), (0, 2, 3), (5, 1, 2)]))
        over.append(cloud(52, 14, [(-5, 1, 2), (-1, 3, 3), (4, 2, 3), (8, 0, 2)]))
        over.append(cloud(3, 19, [(-3, 1, 2), (1, 2, 2), (4, 0, 1)]))
    else:
        over.append({p: c for p, c in cloud(60, 15, [(-3, 0, 1), (0, 2, 2), (4, 1, 3)]).items() if p[0] > 54})
    hills = {}
    for x in range(36, N):                        # a green headland behind the bend
        top = h - (1.5 + 4.2 * math.sin((x - 36) / 27 * 1.9) + 0.7 * math.sin(x * 0.9))
        for y in range(round(top), h + 2):
            hills[(x, y)] = '#88C8B4' if y <= round(top) else '#6CB49C'
    over.append(hills)
    boat = sprite(BOAT if v.art else SMALL_BOAT, {'w': '#FFC850', 'W': '#F09038', 'm': '#8C6048', 'r': '#E85850', 'R': '#A83C50'})
    over.append(at(boat, 11 if v.art else 4, (h - 7 if v.art else h - 4) + (breath(k, 1, 2) > 0)))
    for px in over:
        d.update({p: c for p, c in px.items() if p in d and (v.art or not near_calm(*p))})
    # glints on the water, each a slow breath
    for i, (x, dy) in enumerate([(2, 2), (20, 3), (9, 6), (1, 8), (25, 1)]):
        s = max(0, math.sin(2 * math.pi * (k / FRAMES + i * 0.37)))
        for j in range(3):
            p = (x + j, h + dy)
            if d[p] in {stops_colour(SEA, q) for q in range(20)}:
                d[p] = mix(d[p], '#FFFFFF', round(s * 3) / 3 * 0.45)
    ax, ay = round(v.x(7, 0)), h + 7
    top = 28 if not v.art else 17
    arch = at(sprite(ARCH + ARCH[-1:] * (ay - top - 5), {'k': '#505478', 'w': '#FFF8EC', 'r': '#F07058', 'R': '#B84858'}), ax - 9, top)
    wall(v, d, k)
    for _, show, px in sorted([(7.5, 1, arch)] + roadside(v, k), key=lambda q: q[0]):
        d.update({p: mix(d[p], c, show) for p, c in px.items() if p in d})
    if v.art:
        d.update({p: c for p, c in at(sprite(BLIMP, BLIMP_PAL), 5 + breath(k, 2), 7 + breath(k, 1, 1, 0.2)).items() if p in d})
    else:
        d.update({p: c for p, c in at(sprite(SMALL_BLIMP, BLIMP_PAL), -1, 11 + breath(k, 1, 1, 0.2)).items()
                  if p in d and p[0] < 10})
    return d


# ---- the karts: each half is drawn and mirrored, the middle column last; the right side is then a tone darker

TYRE = ['..kkkk..',
        '.kuuttk.',
        'kuutttTk',
        'kvuttTTk',
        'kuutttTk',
        'kuutttTk',
        'kvuttTTk',
        'kuutttTk',
        'kuutttTk',
        'kvuttTTk',
        'kTttTTTk',
        '.kTTTTk.',
        '..kkkk..']
# from the shoulders down; the rear tyres stand in front of its sides
BODY = ['.........kSSSS',
        '....kkk.kSSSSS',
        '...kuttkkSSSSS',
        '...kuttkSSkkkk',
        '...kuttkSkccCC',
        '...kuttLSkccCC',
        '...kkkBLLkcccc',
        '......BBLLLLLL',
        '......BBBBLLWW',
        '......BBBBBBWW',
        '......BBBBBBWW',
        '......BbbbbbWW',
        '......kkkkkkkk',
        '....MMMMMMMMMM',
        '.....kmmkeekmm',
        '........keek..',
        '.........kk...']
HEAD_BACK = ['....kkkkk....',
             '..kkJJWHHkk..',
             '.kJJJHWHHHhk.',
             '.kJJHHWHHHhk.',
             'kJJHHHWHHHhhk',
             'kJHHHHWHHHhhk',
             'kHHHHHWHHHhhk',
             'kHHHHHWHHHhhk',
             '.kHHHHWHHhhk.',
             '.khhhhwhhhhk.',
             '..kkkkkkkkk..']
# looking to the right, over the shoulder: the visor up, a face with two eyes
HEAD_SIDE = ['....kkkkk....',
             '..kkJWHHHkk..',
             '.kJJJWHHHHHk.',
             '.kJJHHWHHHHhk',
             'kJJHHHWkkkkkk',
             'kJHHkfffffgk',
             'kHHHkfKffKfk',
             'kHHHkfKffKfk',
             '.kHHkqfnnfqk',
             '.khhhkffffk.',
             '..kkkkkkkkk..']

# sizes: the columns of the half body, the rows, and the head's columns and rows that are left out
SIZES = {
    27: ((), (), (), ()),
    25: ((4,), (9,), (), ()),
    23: ((4, 10), (9, 2), (3,), (3,)),
    21: ((4, 10, 12), (9, 2, 4), (3, 9), (3,)),
    19: ((4, 10, 12, 5), (9, 2, 4, 14), (3, 9), (3, 7)),
}
TYRE_CUT = {27: ((), ()), 25: ((3,), (7,)), 23: ((3,), (7, 4)), 21: ((3, 5), (7, 4)), 19: ((3, 5), (7, 4, 1))}


def cut(rows, cols, lines):
    return [''.join(c for i, c in enumerate(r) if i not in cols) for j, r in enumerate(rows) if j not in lines]


TEAMS = {
    'sun':   {'L': '#FFE478', 'B': '#FFC02C', 'b': '#D88820', 'W': '#F4583C', 'C': '#5C4C74', 'c': '#3C345C',
              'S': '#3C88D8', 'Z': '#2860A8',
              'J': '#FFFFFF', 'H': '#ECE8F0', 'h': '#B4B0CC', 'w': '#C84034', 'V': '#F4583C',
              'f': '#C88454', 'g': '#A86840', 'q': '#E07C5C', 'n': '#7C2C34', 'scarf': ('#FF7050', '#D03C48')},
    'berry': {'L': '#FF94C0', 'B': '#E8488C', 'b': '#A82C74', 'W': '#FFF0DC', 'C': '#5C4C74', 'c': '#3C345C',
              'S': '#F0ECE4', 'Z': '#B8B4C8',
              'J': '#8C8CF0', 'H': '#5C5CD4', 'h': '#40409C', 'w': '#E0C890', 'V': '#FFE8A8',
              'f': '#FFD0A8', 'g': '#E0A480', 'q': '#F49C8C', 'n': '#A83C48', 'scarf': ('#6CE0C8', '#2CA49C')},
}


def kart(team, size, up=0, lean=0, look=0, wave=0):
    """A kart and its driver seen from behind, {(x, y): colour} with (0, 0) the middle of the ground under
    it. size: its width (SIZES). up: how far the body rides up on its wheels; lean: the body and driver
    pushed sideways. look: 0 at the road, 1 to the right, -1 to the left. wave: the scarf's pose."""
    pal = {**TEAMS[team], 'k': INK, 'u': '#74789C', 'v': '#686C90', 't': '#4C4E70', 'T': '#383A58', 'M': '#E4ECF4',
           'm': '#9CA4C0', 'e': '#48384C', 'K': INK}
    bc, br, hc, hr = SIZES[size]
    rows = cut(BODY, bc, br)
    body = {}
    half = len(rows[0])
    for j, row in enumerate(rows):
        for i, ch in enumerate(row + row[-2::-1]):
            if ch == '.':
                continue
            right = i > half - 1
            if right:
                ch = {'L': 'B' if i > half + 3 else 'L', 'S': 'Z' if i > half + 2 else 'S', 'M': 'm' if i > half + 4 else 'M'}.get(ch, ch)
            body[(i - half + 1, j - len(rows) + 1)] = pal[ch]
    tyre = cut(TYRE, *TYRE_CUT[size])
    wide, tall = len(tyre[0]), len(tyre)
    wheels = {}
    for side in (0, 1):
        x0 = -(size // 2) if side == 0 else size // 2 - wide + 1
        wheels.update({(x0 + i, y - tall + 1): c for (i, y), c in sprite(tyre, pal).items()})
    head = cut(HEAD_SIDE if look else HEAD_BACK, hc, hr)
    if look < 0:
        head = [r[::-1] for r in head]
        # the light stays on the left
        head = [r.replace('J', 'H') for r in head]
    hw, hh = len(head[0]), len(head)
    top = -len(rows) + 1
    hx = -(hw // 2) + (1 if look > 0 else -1 if look < 0 else 0)
    driver = {(hx + i, top - hh + 2 + y): c for (i, y), c in sprite(head, {**pal, 'W': TEAMS[team]['V']}).items()}
    c0, c1 = pal['scarf']
    neck = top + 1
    scarf = {(i, neck): c0 if i < 1 else c1 for i in range(-3, 4)}
    s = -1 if team == 'sun' else 1                # each scarf flies out on the side away from the other kart
    long = round(size * 0.40)
    for i in range(long):
        yy = neck + round(1.3 * math.sin(i * 0.8 - wave * math.pi / 2) * min(1, i / 3) - 0.42 * i)
        x = s * (3 + i)
        scarf[(x, yy)] = c0
        scarf[(x, yy + 1)] = c1 if i > 1 and (i + 4 - wave * 2) % 8 > 3 else c0
        if i in (long - 3, long - 2):
            scarf[(x, yy + 2)] = c1
    upper = {(x + lean, y - up - 1): c for (x, y), c in {**body}.items()}
    crew = {(x + lean + (lean > 0) - (lean < 0), y - up - 1): c for (x, y), c in {**scarf, **driver}.items()}
    return {**upper, **wheels, **crew}


FAR = ['.....ggg.....',
       '....gGGgk....',
       '....gGGgk....',
       '...kssssk....',
       '.kkkccccckkk.',
       '.ktLLLLLLLtk.',
       'kttBBWWBBttTk',
       'kttBBWWBBttTk',
       'kttmmmmmmmtTk',
       '.kk.......kk.']
FAR_PAL = {'g': '#E88C30', 'G': '#FFC060', 'k': INK, 's': '#F4F0E8', 'c': '#3C345C', 't': '#585A7C', 'T': '#383A58',
           'L': '#8CF0B8', 'B': '#2CB480', 'W': '#FFF4DC', 'm': '#C8D0E0'}


# ---- the story: (from this frame on, value). The karts change only on even frames, so every pose is held
# for two frames or more and no edge of them can flicker.

def step(track, k):
    val = track[0][1]
    for f, w in track:
        if k >= f:
            val = w
    return val


# which of RIVAL's places the rival is in: 0 ahead .. 6 level with us, 8 behind
BACK = [(0, 0), (8, 1), (10, 2), (12, 3), (14, 4), (16, 5), (18, 6), (30, 7), (32, 8), (36, 6), (38, 5), (40, 4), (42, 3),
        (44, 2), (46, 1)]
RIVAL = [(42, 51, 19), (42, 52, 19), (43, 53, 21), (43, 54, 21), (43, 55, 23), (44, 56, 23), (44, 58, 25), (45, 60, 25), (46, 61, 25)]
OURS = [(0, (18, 61)), (14, (18, 60)), (30, (18, 58)), (32, (18, 57)), (38, (18, 58)), (40, (18, 59)), (42, (18, 60)), (44, (18, 61))]
PUSH = [(0, 0), (20, -1), (22, 1), (24, 0), (26, 1), (28, 0)]     # leaning away, the bump, apart, a softer bump, apart
LOOK = [(0, 0), (22, 1), (30, 0)]
BUMP = 22


def dust(d, x, y, i):
    """A puff of sand between the wheels: three soft shapes, two frames each."""
    if not 0 <= i < 8:
        return
    i //= 2
    for dx, dy, r in (((0, 0, 2.2), (2, 1, 1.5)), ((-3, 0, 1.8), (0, -1, 2.3), (3, 0, 1.8)),
                      ((-4, -2, 2.0), (3, -4, 2.2), (0, -1, 2.0)), ((-5, -4, 1.4), (4, -6, 1.5)))[i]:
        for v in range(-3, 4):
            for u in range(-3, 4):
                p = (x + dx + u, y + dy + v)
                if math.hypot(u, v) <= r and p in d:
                    d[p] = mix(d[p], '#FFF0CC' if v < 0 else '#E8CC98', (0.95, 0.9, 0.75, 0.45)[i])


def ride(k, phase):
    """The soft one-pixel bounce on the wheels: four frames up, four down."""
    return int((k + phase) % 8 < 4)


def shadow(d, x, y, wide):
    for yy in range(y - 2, y + 2):
        for xx in range(x - wide // 2 - 1, x + wide // 2 + 3):
            if (xx, yy) in d and math.hypot((xx - x - 0.5) / (wide / 2 + 1.5), (yy - y + 0.5) / 2.4) <= 1:
                d[(xx, yy)] = mix(d[(xx, yy)], '#34345C', 0.5)


def compose(v, k):
    d = scenery(v, k)
    dy = 8 if v.art else 7                        # the leader, far ahead, swaying a pixel on the bend
    fx, fy = round(v.x(dy, -0.25)) + breath(k // 2 * 2, 1), v.horizon + dy + 1
    shadow(d, fx, fy, 11)
    far = at(sprite(FAR, FAR_PAL), fx - 6, fy - 9)
    rx, ry, size = RIVAL[step(BACK, k)]
    push = step(PUSH, k)
    look = step(LOOK, k)
    ox, oy = step(OURS, k)
    wave = k // 4 % 4
    both = [(fy, far),
            (ry, at(kart('berry', size, ride(k, 2), -push, -look, (k + 2) // 4 % 4), rx - (push > 0), ry)),
            (oy, at(kart('sun', 27, ride(k, 0), push, look, wave), ox + (push > 0), oy))]
    shadow(d, rx, ry, size)
    shadow(d, ox, oy, 27)
    for _, px in sorted(both, key=lambda q: q[0]):
        d.update({p: c for p, c in px.items() if p in d})
    dust(d, 32, 58, k - BUMP)
    if v.art:
        hud(d, k)
    return d


def hud(d, k):
    """The art version's corner of a game screen: the lap, our place, which changes as we pass and are
    passed, and a still speed bar."""
    ink, edge = '#FFFFFF', '#1C3C7C'
    px = text('LAP 2', 2, 1, ink)
    px.update({(21 + i, 5 - j): ink for i, j in ((0, 0), (0, 1), (1, 2), (2, 3), (2, 4))})
    px.update(text('3', 25, 1, ink))
    place = '2ND' if 30 <= k < 40 else '3RD'
    px.update(text(place, 50 - (place == '2ND'), 1, '#FFE45C'))
    near = {(x + i, y + j) for x, y in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1))}
    for p in near:
        if p in d:
            d[p] = edge
    d.update(px)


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
    view = View(v.art)
    frames = [compose(view, k) for k in range(FRAMES)]
    print('art' if v.art else 'face', 'pixels held back:', calm(frames))
    printed(frames, {c.upper() for c in KEEP} | (set() if v.art else {face_sky(y).upper() for y in range(view.horizon)}))
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('race', moving, role='light', lit=False)


KEEP = {INK, '#FFFFFF', *KERB, *WALL, *ROAD} | {c for t in TEAMS.values() for c in t.values() if isinstance(c, str)}

# the colours the picture is printed in, besides KEEP and the face's sky: a fixed list, so that a change
# to one version never moves a colour of the other
PALETTE = '''
D5BC8E C8D0E0 C29899 DFD1C9 987F6A 72A95E 58A850 96D4EA D4EAF4 52C4C8 B6D7D8 C4A57C B6A181 34ACC1 505478 E38077
E76876 FFC060 5AAEE1 9CA4C0 C89058 30A6C0 94735C 48384C 3896D9 3CB8C4 289ABD 98B093 3D9CC7 7AC873 A37189 F7E9C6
D0AC74 90D3DD D9E0DA 8E7E72 949CA9 8DAA6C E88C30 85CB8C F0D498 7E839D 47A2C9 68B858 6AB296 1F84B4 F09038 F9F2E0
A47656 C59E70 43BCC5 3491D6 1C7CB0 928782 C4DAD7 A26B47 B57489 52A86C 71728C 82C6E5 5DAD79 3C9C54 75A7B6 383A58
5B9785 585A7C 4AC0C6 69A05A 519ABF 38B2C3 FFC848 73C668 8C5C40 A83C50 54A9C4 60A287 3C9CDC 6AB38B F07058 E85850
6DBBE4 D49B93 A69995 82B297 39855D 858F9F C9B799 2C86D0 6D6E88 218CB8 CE6074 D03C48 836A5E 686C90 458D69 E7988C
4191BA DC5652 A4D2D6 AAA6A2 7A9964 D89838 2CA0BF 74C9D5 66B1CE 4A4C68 46A2DE 648476 2C6B55 529676 A8AA7A FFF8EC
F3F0E8 1E6048 FFE45C 9EDAEB 7FC0A7 73B999 50A8DF 1C70C4 AFC4C8 488170 7AC093 D4B47C 444961 FF7050 C44C5C 7D5C4F
938791 CFC4B1 247BCA B84858 3A7663 2C7C50 E4ECF4 704030 EFDCC7 4089B5 4C4E70 88C8B4 A68164 2CA49C 8CF0B8 2076C7
A06038 F4705C D0546A 90684E 81CA7F 91D0D2 318DD4 C0AA89 BAB9BC 6CC45C B2E6EE C79764 65AA90 80B6C4 1C3C7C 6CE0C8
47A260 8BCDE8 2881CD 44507C ACAD8D E4F8F0 A5A8B2 2F8AD2 2C2C48 74789C 6CB49C FFC850 2494BC 764E3F 2CB480 63B5E2
E8C888 D8C8C8 85BFD8 884456 A8E0ED 8AC0CD FFF4DD F0F4FF F6DFAA 77C1E5 EBC2B0 F2E4D4 8D926F DFC595 EC5C6C 4D8FB5
9C8A78
'''.split()


def printed(frames, exact):
    """The frames with every colour but those in `exact` taken to the nearest one in PALETTE."""
    to = {**{c: c for c in exact}, '#4995BB': '#4D8FB5'}     # a far parasol's blue, all but midway between two

    def far(a, b):
        return sum((i - j) ** 2 for i, j in zip(rgb(a), rgb(b)))
    for f in frames:
        for p, c in f.items():
            c = c.upper()
            if c not in to:                          # two as near as each other: the lower in number
                to[c] = min(('#' + q for q in PALETTE), key=lambda q: (far(q, c), int(q[1:], 16)))
            f[p] = to[c]


if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT, keep=KEEP)
    gk.finish(problems, code)
