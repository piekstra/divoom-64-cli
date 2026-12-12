"""surf-game: Surf Game, a screen from a surfing game of our own. One huge turquoise wave fills the picture, seen
from its side and a little in front: the lip throws over from the crest and comes down on the left as a bright
curtain, the tube behind it is deep blue-green, ribs of light climb the open face to the right, and the water lands
in a mound of thick foam. A surfer with copper hair and a coral suit rides a yellow board in the mouth of the tube.
Behind the wave's shoulder are a summer sky, a small sun and a green headland; in the art version a gull glides past.

The story, once a loop: the surfer trims along the wave, drops down the face, turns hard at the bottom with a fan of
spray, climbs, and slips back into the tube as the curtain falls across it. The curtain draws back and out they
come with one arm up, while the score counts up in five slow steps; then they settle where they began. The score
keeps its total over the join, and goes back to nought as the next run starts down the face.

The tube is a set of ellipses that shrink to a point far inside it (Wave.depth): a pixel's ellipse gives its tone,
deep water inside and glassy water outside, and the angle round it is how far up the face it lies, along which the
ribs climb, 1 px in two frames."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, rgb, sprite, at, near_calm, stops_colour, text  # noqa: E402

SLUG = 'surf-game'
FRAMES = 48
SPEED = 200
META = {"title": "Surf Game", "category": "creative",
        "description": "A surfer drops down a huge turquoise wave, turns in a fan of spray and shoots out of the "
                       "barrel with one arm up. #surfing #wave #pixelart"}

INK = '#14203C'
TEXT = ('#0A1840', '#5C0A38')                     # the series' daytime pair: the clock navy, the date plum
SKY = [(0, '#78C4EC'), (34, '#D4F0EC')]
SKY_ART = [(0, '#3C9CE0'), (34, '#D0F0EC')]

# the water, from deep inside the tube to the thin bright lip
WATER = ['#083060', '#0A4476', '#0C5C8A', '#10769C', '#1890AA', '#28AAB6', '#46C2C0', '#70D8CA', '#A0EADA', '#D0F8EC']
FOAM = ['#FFFFFF', '#E2F6F6', '#B6E2EA', '#84C6D8']


def curve(points, x):
    """A smooth line through points (x, y), as a row for column x."""
    if x <= points[0][0]:
        return points[0][1]
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
        if x <= x1:
            before, after = points[max(0, i - 1)], points[min(len(points) - 1, i + 2)]
            m0 = (y1 - before[1]) / (x1 - before[0])
            m1 = (after[1] - y0) / (after[0] - x0)
            w, u = x1 - x0, (x - x0) / (x1 - x0)
            return ((2 * u ** 3 - 3 * u * u + 1) * y0 + (u ** 3 - 2 * u * u + u) * w * m0
                    + (3 * u * u - 2 * u ** 3) * y1 + (u ** 3 - u * u) * w * m1)
    return points[-1][1]


class Wave:
    """The wave's shape in one version. crest: its outline against the sky; under: the lower edge of the lip where it
    leaves the crest; the mouth of the tube is the ellipse (cx, cy, rx, ry), which shrinks to (vx, vy) far inside."""

    def __init__(self, art):
        self.art = art
        if art:
            self.crest = [(0, 14), (8, 11), (18, 9), (27, 9), (36, 12), (46, 19), (55, 27), (63, 32)]
            self.under = [(24, 14.5), (30, 14.5), (36, 16.5), (42, 20), (48, 24), (53, 26.5)]
            self.cx, self.cy, self.rx, self.ry, self.vx, self.vy = 29, 34, 19, 20, 15.5, 39
            self.foot, self.horizon = 55, 27
        else:
            self.crest = [(0, 21.4), (5, 24.2), (10, 27.8), (16, 28.6), (28, 28.4), (38, 30), (48, 35), (57, 41), (63, 44)]
            self.under = [(24, 33), (30, 33), (36, 34), (42, 36.5), (48, 39.5), (53, 41)]
            self.cx, self.cy, self.rx, self.ry, self.vx, self.vy = 29, 46, 20, 13.5, 15, 49
            self.foot, self.horizon = 58, 38
        self.top = [curve(self.crest, x) for x in range(N)]

    def depth(self, x, y):
        """Which of the tube's ellipses a pixel lies on: 1 the mouth, 0 its far end, more than 1 the open face."""
        a, b = (x - self.vx) / self.rx, (y - self.vy) / self.ry
        p, q = (self.cx - self.vx) / self.rx, (self.cy - self.vy) / self.ry
        # |(a, b) / m - (p, q)| = 1, solved for 1 / m
        A, B, G = a * a + b * b, -2 * (a * p + b * q), p * p + q * q - 1
        if A < 1e-9:
            return 0.0
        return 2 * A / (-B + math.sqrt(B * B - 4 * A * G))

    def up(self, x, y, m):
        """How far up the face a pixel lies, in px along its ellipse at the mouth's size: 0 at the foot."""
        m = max(m, 1e-3)
        ex = (x - self.vx) / m - (self.cx - self.vx)
        ey = (y - self.vy) / m - (self.cy - self.vy)
        return (math.atan2(ex / self.rx, ey / self.ry) % (2 * math.pi)) * (self.rx + self.ry) / 2

    def edge(self, y):
        """The column where the curtain ends at row y: the left side of the mouth."""
        s = 1 - ((y - self.cy) / self.ry) ** 2
        if y > self.cy:
            s = max(s, 0.5)                                    # it lands well to the left
        return max(self.cx - self.rx + 1, self.cx - self.rx * math.sqrt(s)) if s > 0 else self.cx


# ---- the story: (from this frame on, value); everything changes on even frames

def step(track, k):
    val = track[0][1]
    for f, w in track:
        if k >= f:
            val = w
    return val


# the surfer: pose, and the place of the board's middle in the art version and on the face
RIDE = [(0, 'trim', (39, 47), (40, 55)), (4, 'trim', (40, 47), (41, 55)), (8, 'trim', (39, 47), (40, 55)),
        (10, 'drop', (41, 49), (42, 56)), (12, 'drop', (43, 52), (43, 57)),
        (14, 'turn', (45, 54), (44, 57)), (20, 'climb', (43, 52), (42, 57)), (22, 'climb', (40, 48), (39, 55)),
        (24, 'tuck', (35, 46), (34, 54)), (26, 'tuck', (26, 45), (26, 54)), (28, 'tuck', (16, 45), (16, 54)),
        (30, 'tuck', (10, 45), (9, 54)), (32, 'cheer', (22, 47), (22, 55)), (34, 'cheer', (29, 48), (29, 56)),
        (36, 'cheer', (34, 49), (34, 56)), (38, 'cheer', (37, 49), (37, 56)), (42, 'trim', (38, 48), (39, 56)),
        (46, 'trim', (39, 47), (40, 55))]
# how many columns further the curtain reaches
FALL = [(0, 0), (20, 2), (22, 5), (24, 9), (26, 13), (28, 16), (30, 14), (32, 9), (34, 5), (36, 2), (38, 0)]
SCORE = [(0, 1250), (10, 0), (32, 250), (35, 500), (38, 750), (41, 1000), (44, 1250)]
TURN = 14


# ---- the surfer, drawn from joints: (0, 0) is the middle of the board's deck, x to the right, the way they ride

HEAD = ['...hhhhh..',
        '.hhhhhhhh.',
        'hhhhffhhhh',
        'hhhffffffh',
        '.hhfKffKf.',
        '.hhfKffKf.',
        '..hgfwwff.',
        '...ggfff..']
CHEER_HEAD = HEAD[:6] + ['..hgwwwwf.',
                         '...gfwwf..']
FIG = {'h': '#E8843C', 'H': '#B4542C', 'f': '#F0B484', 'g': '#CC8458', 'K': '#1C1C38', 'w': '#FFFFFF',
       'suit': '#F4506C', 'suit2': '#B82C5C', 'short': '#FFF0D8', 'short2': '#D8B8C0', 'board': '#FFD83C', 'board2': '#E89C24',
       'stripe': '#F4583C'}
# tilt: the board's slope (rows down over a column to the right); then the joints
POSES = {
    'trim': dict(tilt=0.06, hip=(-1, -8), neck=(1, -12), back=((-4, -12), (-9, -14)), front=((7, -11), (11, -10)), hair=0),
    'drop': dict(tilt=0.36, hip=(-3, -7), neck=(-1, -11), back=((-6, -12), (-10, -15)), front=((5, -11), (9, -12)), hair=1),
    'turn': dict(tilt=-0.34, hip=(-4, -6), neck=(-4, -10), back=((-9, -8), (-12, -3)), front=((2, -12), (6, -14)), hair=0),
    'climb': dict(tilt=-0.46, hip=(-1, -8), neck=(1, -12), back=((-4, -11), (-9, -11)), front=((6, -13), (10, -15)), hair=1),
    'tuck': dict(tilt=0.0, hip=(-2, -6), neck=(1, -9), back=((-4, -9), (-8, -8)), front=((7, -8), (11, -9)), hair=0),
    'cheer': dict(tilt=-0.04, hip=(-1, -8), neck=(0, -12), back=((-5, -11), (-9, -9)), front=((6, -15), (7, -21)), hair=1),
}


def limb(d, a, b, wide, colour):
    """A straight limb from a to b, `wide` px thick."""
    steps = int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 2) + 1
    for i in range(steps + 1):
        x, y = a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps
        for v in range(wide):
            for u in range(wide):
                d[(int(math.floor(x - (wide - 1) / 2 + 0.5)) + u, int(math.floor(y - (wide - 1) / 2 + 0.5)) + v)] = colour


def surfer(pose):
    """The surfer and the board in a pose, outlined: {(x, y): colour}."""
    p = POSES[pose]
    tilt = p['tilt']
    board = {}
    for x in range(-12, 13):
        mid = tilt * x - (0.10 * max(0, x - 6) ** 1.5)          # the nose turns up
        half = 1 if abs(x) < 11 else 0
        for y in range(-half, half + 1):
            board[(x, round(mid) + y + 1)] = FIG['board'] if y < 1 else FIG['board2']
        if -8 <= x <= 8 and half:
            board[(x, round(mid) + 1)] = FIG['stripe'] if x < -4 or x > 5 else FIG['board']

    def deck(x):
        return (x, round(tilt * x) - 1)
    hip, neck = p['hip'], p['neck']
    far, near, skin = {}, {}, {}
    feet = deck(-6), deck(5)
    knees = (-7, (feet[0][1] + hip[1]) // 2 + 0), (6, (feet[1][1] + hip[1]) // 2)
    body = {}
    limb(body, knees[0], feet[0], 2, FIG['g'])
    limb(body, knees[1], feet[1], 2, FIG['f'])
    limb(body, (hip[0] - 1, hip[1] + 1), knees[0], 2, FIG['g'])
    limb(body, (hip[0] + 1, hip[1] + 1), knees[1], 2, FIG['f'])
    for knee, side, c in ((knees[0], -1, 'short2'), (knees[1], 1, 'short')):      # the shorts reach half way to the knee
        a = (hip[0] + side, hip[1] + 1)
        limb(body, a, (a[0] + (knee[0] - a[0]) * 0.5, a[1] + (knee[1] - a[1]) * 0.5), 3, FIG[c])
    limb(far, (neck[0] - 1, neck[1] + 1), p['back'][0], 2, FIG['suit2'])
    limb(far, p['back'][0], p['back'][1], 2, FIG['g'])
    limb(near, (hip[0], hip[1] - 1), neck, 4, FIG['suit'])
    for (x, y) in list(near):
        if x < (hip[0] + neck[0]) / 2 - 0.6:
            near[(x, y)] = FIG['suit2']
    limb(near, (neck[0] + 1, neck[1] + 1), p['front'][0], 2, FIG['suit'])
    limb(skin, p['front'][0], p['front'][1], 2, FIG['f'])
    head = at(sprite(CHEER_HEAD if pose == 'cheer' else HEAD, FIG), neck[0] - 4, neck[1] - 8)
    hair = {}
    hx, hy = neck[0] - 4, neck[1] - 6
    lift = p['hair']
    for i in range(6):                                         # blown back, in two locks
        y = hy + (1 if i < 2 else 0) - (lift if i > 3 else 0)
        hair[(hx - i, y)] = FIG['h']
        hair[(hx - i, y + 1)] = FIG['h'] if i < 4 else FIG['H']
        if i < 4:
            hair[(hx - i, y + 2)] = FIG['H']
    out = {}
    for part in (board, far, body, near, skin, hair, head):
        for (x, y) in part:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if part in (board, head) or (x + i, y + j) not in out:
                    out[(x + i, y + j)] = INK
        out.update(part)
    return out


SURFER = {name: surfer(name) for name in POSES}


# ---- the water

def water(w, k):
    """The tube and the open face: {(x, y): colour} from the crest down to the foot of the wave."""
    d = {}
    for (x, y), (m, s) in w.field.items():
        high = min(1.0, max(0.0, (w.foot - y) / (w.foot - w.top[x])))
        rib = int(m * 7 + 0.5)                                 # broad bands that follow the face up and over
        base = rib / 7
        tone = 1.0 + 3.8 * min(base, 1.15) + 1.2 * max(0, base - 1.15)
        tone += 2.0 * max(0, high - 0.45) * min(1, m)          # the light comes through the thin top
        if m > 0.3 and rib % 2:
            lit = math.sin(2 * math.pi * (s / 24 - k / FRAMES + rib * 0.31))
            tone += 1.3 if lit > 0.35 else 0.7 if lit > -0.3 else 0
        d[(x, y)] = WATER[max(0, min(7, int(tone)))]
    return d


def lip(w, k, reach):
    """The lip, in two parts: what runs along the crest, behind the surfer, and the curtain that falls down the left
    and `reach` px further across the mouth, in front of them."""
    over, d = {}, {}
    for x in range(N):
        for y in range(math.floor(w.top[x] + 0.5), w.foot + 3):
            if x >= w.cx - 4:
                low = curve(w.under, x)
                inside = low - w.top[x] >= 4 and y < low       # thinner than that it is only the crest's line
                gap = low - y
            else:
                inside, gap = False, -1
            push = reach * min(1, max(0, (y - w.cy + w.ry) / (w.ry * 0.7)))
            side = (w.edge(y) if y > w.cy - w.ry else w.cx) + push
            if x < side and (not inside or side - x > gap):
                inside, gap = True, side - x
                if y < w.cy:
                    gap = max(0.5, (math.hypot((x - push - w.cx) / w.rx, (y - w.cy) / w.ry) - 1) * w.rx)
            if not inside:
                continue
            crown = y - w.top[x]
            fall = gap * 0.9 + (0.35 * math.sin(y * 0.35 + x * 0.2) if x < w.cx - 2 else 0)
            if gap < 1.2:
                c = FOAM[0]
            elif gap < 2.4 and x < w.cx - 2:
                c = WATER[9]
            else:
                band = int(fall / 2.2) % 3 if x < w.cx - 2 else 0
                c = WATER[(8, 7, 6)[band]] if fall < 9 else WATER[(6, 7, 5)[band]]
                glow = math.sin(2 * math.pi * (y / 24 - k / FRAMES + band * 0.3))
                if glow > 0.5 and x < w.cx - 2:
                    c = WATER[min(9, WATER.index(c) + 1)]
            if crown < 1:
                c = FOAM[0]
            elif crown < 2 and gap > 2 and x < w.cx - 2:
                c = WATER[9]
            (over if x >= w.cx - 4 and y < low else d)[(x, y)] = c
    return over, d


def blobs(d, items, k, floor=N):
    """Soft lumps of foam, (x, y, radius, when): each swells and sinks once or twice a loop, lit from above."""
    px = {}
    for x, y, r, ph in sorted(items, key=lambda b: b[1]):
        u = math.sin(2 * math.pi * (k / FRAMES + ph))
        cy, rr = y - round(0.9 * u), r + 0.3
        for j in range(-int(r) - 1, int(r) + 2):
            for i in range(-int(r) - 1, int(r) + 2):
                e = math.hypot(i, j)
                if e <= rr and cy + j < floor:
                    lit = (j * 0.9 + i * 0.35) / rr
                    px[(x + i, cy + j)] = FOAM[0 if lit < -0.08 else 1 if lit < 0.42 else 2]
    d.update({p: c for p, c in px.items() if p in d})


def mound(w):
    f = w.foot
    if w.art:
        return [(-1, f - 10, 6, 0.1), (5, f - 7, 6, 0.5), (12, f - 4, 5, 0.85), (0, f - 2, 7, 0.3), (8, f + 1, 6, 0.0),
                (17, f, 4, 0.4), (15, f + 4, 5, 0.65), (22, f + 4, 4, 0.15), (3, f + 6, 6, 0.8), (27, f + 7, 4, 0.5)]
    return [(-1, f - 9, 5, 0.1), (5, f - 6, 5, 0.5), (11, f - 3, 4, 0.85), (0, f - 2, 6, 0.3), (7, f, 5, 0.0),
            (16, f + 1, 3, 0.4), (13, f + 3, 4, 0.65), (2, f + 4, 5, 0.8), (20, f + 4, 4, 0.15), (26, f + 6, 3, 0.6)]


def sea(w, d, k):
    """The flat water in front of the wave, with long slow lights."""
    for x in range(N):
        line = w.foot + 1.3 * math.sin(x * 0.16 + 1)
        for y in range(round(line), N):
            g = y - line
            v = math.sin(2 * math.pi * (x / 32 + y * 0.21 - k / FRAMES))
            d[(x, y)] = WATER[5 if v > 0.72 else 4 if v > -0.1 or g < 1 else 3]


def trail(d, x, y, tilt, k):
    """The white wake behind the board, running back and thinning into the water of the tube."""
    for i in range(0, 22):
        xx = x - 9 - i
        yy = y + 1 + round(-tilt * (9 + i * 0.5) * 1.0 - 0.012 * i * i)
        thick = 3 - i // 8 + (1 if 3 < (i - k // 4) % 12 < 10 and i < 12 else 0)
        for j in range(thick):
            p = (xx, yy + 1 - j)
            if p in d:
                d[p] = FOAM[0 if j < thick - 1 or i < 8 else 1] if i < 15 else FOAM[2]


def fan(d, x, y, i):
    """The fan of spray the hard turn throws back, in six held stages, and the few drops that fall from it. It goes
    up in rays, white at the root; then it leaves the water, and pales and shrinks from below."""
    if not 0 <= i < 12:
        return
    n = i // 2
    size, root, pale = ((9, 0, 0), (16, 0, 0), (22, 0, 0), (24, 5, 1), (24, 12, 2), (23, 17, 2))[n]
    for yy in range(y - 25, y + 4):
        for xx in range(x - 31, x - 3):
            if (xx, yy) not in d or (yy < 29 and 9 < xx < 55):
                continue
            dx, dy = x - 6 - xx, y + 2 - yy
            r, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) + 0.5 * math.hypot(dx, dy)     # the rays bow over
            if not 14 < a < 88:
                continue
            ray = math.cos(math.radians((a - 14) * 360 / 18.5))
            if root <= r < size * (0.90 - 0.10 * ray):
                tone = (0 if r < size * 0.45 else 0 if ray < 0.2 else 1) + (r > size * 0.82) + pale
                d[(xx, yy)] = FOAM[min(3, tone)]
    for dx, up, t0 in ((-22, 15, 2), (-15, 19, 3), (-9, 20, 2)):     # each falls once
        t = n - t0
        if 0 <= t < 3:
            for p in ((x + dx, y - up + 3 * t * t), (x + dx, y - up + 3 * t * t + 1)):
                if p in d and (p[0] > 54 or p[1] > 28):
                    d[p] = FOAM[0]


# ---- behind the wave

GULL = [['ww...ww', '..w.w..', '...W...'], ['.......', 'www.www', '...W...']]
GULL_PAL = {'w': '#FFFFFF', 'W': '#8CA4BC'}


def scenery(w, k):
    d = {}
    sky = SKY_ART if w.art else SKY
    for y in range(N):
        for x in range(N):
            d[(x, y)] = stops_colour(sky, min(34, round(y / 2.6) * 2.6))
    sx, sy = (55, 9) if w.art else (59, 5)
    for y in range(N):
        for x in range(N):
            r = math.hypot(x - sx, y - sy)
            if r < 3.4:
                d[(x, y)] = '#FFF6C0' if r < 2.3 else '#FFE48C'
            elif r < 5.2 and (w.art or x > 54):
                d[(x, y)] = mix(d[(x, y)], '#FFF6D0', 0.45)
    h = w.horizon
    for x in range(38, N):                        # the headland, and the sea under it
        top = h - 5.2 * math.sin(min(1.0, max(0, x - 45) / 15) * math.pi / 2) ** 1.2 - 0.6 * math.sin(x * 1.1)
        for y in range(N):
            if y >= h:
                d[(x, y)] = '#3C9CBC' if y > h + 1 else '#64B8CC'
            elif x > 45 and y >= round(top):
                d[(x, y)] = '#8CCC84' if y < top + 1.2 else '#5CA878' if y < h - 1 else '#E8D8A4'
    if w.art and 4 <= k < 46:
        i = (k - 4) // 2
        pose = GULL[(0, 1, 0, 0, 1, 0)[i // 4 % 6]]
        for p, c in at(sprite(pose, GULL_PAL), 64 - i, 17 - i // 5).items():
            if p in d:
                d[p] = c
    return d


def compose(w, k):
    even = k // 2 * 2
    d = scenery(w, k)
    d.update(water(w, k))
    reach = step(FALL, k)
    over, curtain = lip(w, k, reach)
    d.update(over)
    for x in range(w.cx + 4, N):           # the crest of the open shoulder: a thin white edge
        y = math.floor(w.top[x] + 0.5)
        d[(x, y)] = FOAM[0]
        d[(x, y + 1)] = WATER[8]
    sea(w, d, k)
    _, pose, a, f = [r for r in RIDE if r[0] <= k][-1]
    x, y = a if w.art else f
    trail(d, x, y, POSES[pose]['tilt'], even)
    fan(d, *[r for r in RIDE if r[1] == 'turn'][0][2 if w.art else 3], k - TURN)
    d.update({p: c for p, c in {(x + i, y + j): c for (i, j), c in SURFER[pose].items()}.items() if p in d})
    d.update(curtain)
    landing = [(round(w.edge(w.foot - 4)) + reach - back, w.foot + 2 - up, size, 0.2 * back)
               for back, up, size in ((1, 0, 4), (6, 1, 5), (3, 6, 3), (11, 2, 4))] if reach > 2 else []
    blobs(d, landing, k)
    blobs(d, mound(w), k)
    if w.art:
        hud(d, k)
    return d


def hud(d, k):
    """The art version's corner of a game screen: the score."""
    px = text('SCORE', 2, 1, '#FFFFFF')
    px.update(text(str(step(SCORE, k)).rjust(5, '0'), 24, 1, '#FFE45C'))
    for x, y in list(px):
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            if (x + i, y + j) in d and (x + i, y + j) not in px:
                d[(x + i, y + j)] = '#1C3C7C'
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


def wave(art):
    """The wave of one version, with every water pixel's ellipse and how far up it lies worked out once."""
    w = Wave(art)
    w.field = {}
    for x in range(N):
        for y in range(math.floor(w.top[x] + 0.5), N):
            m = w.depth(x, y)
            w.field[(x, y)] = (m, w.up(x, y, m))
    return w


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    w = wave(v.art)
    frames = [compose(w, k) for k in range(FRAMES)]
    print('art' if v.art else 'face', 'pixels held back:', calm(frames))
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('ride', moving, role='light', lit=False)


KEEP = {INK, *WATER, *FOAM, *FIG.values()}


if __name__ == '__main__':
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, text=TEXT, keep=KEEP)
    gk.finish(problems, code)
