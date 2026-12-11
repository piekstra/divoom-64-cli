"""pinball-table: Pinball Table, the lower half of a pinball table of our own, seen from above.
An octopus is painted on its deep-sea playfield, coral on blue, and its two big yellow eyes
are pop bumpers: their pupils follow the ball. The ball rolls onto the left flipper, which
snaps and sends it up; it knocks the left eye and then the right, and each squeezes shut,
flares, and throws a ring of gold light on the lacquer. It goes slowly over the top of the
left eye as the lane's arrows light one after another, runs down the lane and the chrome
guide, faster and faster, and is back on the flipper. One arm holds up the third bumper, a
pearl, which lights when the ball is down the lane; red rubber slingshots stand above the
flippers. On the face the table fades into the dark above. The art version is the whole
table: a score along the top, the pearl on the octopus's head, where the ball knocks it too,
a curl of lane lights at the left and a blue ramp at the right."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
import paint_kit  # noqa: E402
from games_kit import M, C, N, mix, sprite, at, clip, outlined  # noqa: E402

SLUG = 'pinball-table'
FRAMES = 20
SPEED = 130
META = {"title": "Pinball Table", "category": "creative",
        "description": "A pinball table from above: the flipper snaps, and the ball knocks off the glowing eyes of "
                       "a painted octopus and rolls home down the lane. #pinball #octopus #pixelart"}

MID = 31.5                                    # the table's middle column
INK = '#05050C'


def finer(colours, between=3):
    """A ramp with colours mixed in between its own, so a wide soft light shows no bands."""
    out = []
    for a, b in zip(colours, colours[1:]):
        out += [mix(a, b, i / (between + 1)) for i in range(between + 1)]
    return out + [colours[-1]]


# the playfield's blue, from the dark at the top of the face (41 steps)
SEA = finer(['#05050C', '#060A1C', '#081430', '#0A2046', '#0C2E5C', '#0E3E76', '#125290', '#1A6AAA', '#2C8AC4',
             '#58B0DC', '#A0DCF4'])
paint_kit.register_ramps({
    'sea': SEA,
    'coral': ['#1C0618', '#3A0A20', '#6A1428', '#9C2230', '#CC3A38', '#F05A42', '#FF7C50', '#FFA066', '#FFC690',
              '#FFECC8'],
    'apron': ['#05050C', '#0A0816', '#120E22', '#1C1430', '#281C40', '#382852', '#4C3868', '#665084', '#8870A4',
              '#B09CC8'],
})

NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ---- shapes: crisp pixels from outlines

def area(inside, x0=0, y0=0, x1=N - 1, y1=N - 1, need=8):
    """The pixels of a rectangle at least need/16 covered by a shape: inside(x, y) is true in it."""
    sub = (-0.375, -0.125, 0.125, 0.375)
    return {(x, y) for y in range(int(y0), int(y1) + 1) for x in range(int(x0), int(x1) + 1)
            if sum(bool(inside(x + i, y + j)) for i in sub for j in sub) >= need}


def polygon(points):
    """inside(x, y) of a polygon."""
    def inside(x, y):
        hit = False
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
                hit = not hit
        return hit
    return inside


def along(a, b, x, y):
    """How far along a..b the point nearest (x, y) is (0..1), and how far off it is."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return t, math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


def curve(pts, step=0.25):
    """A smooth line through points (x, y, ...), as points about `step` px apart."""
    pts = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):
        count = max(2, int(math.dist(p1[:2], p2[:2]) / step))
        for j in range(count):
            t = j / count
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [pts[-1]]


def mirrored(p):
    """A point (x, y, ...) on the other side of the table."""
    return (2 * MID - p[0], *p[1:])


def disc(cx, cy, r):
    """The pixels within r of (cx, cy): {(x, y): (distance, how far it faces the light at the upper left, -1..1)}."""
    n = int(r) + 1
    out = {}
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            d = math.hypot(dx, dy)
            if d <= r:
                out[(cx + dx, cy + dy)] = (d, (-dx - 1.2 * dy) / (1.5 * r))
    return out


# ---- the table: where everything is, and where the ball goes

class Table:
    LANE = 4.3                                # the column the ball rolls down
    PIVOT, LONG = (16.5, 57.0), 11.6          # the left flipper
    THICK = (3.0, 1.7)                        # half its thickness, at its pivot and its tip
    REST, RAISED = 19, -30                    # its slope in degrees
    EYE, PEARL, BALL = 5.4, 4.5, 2.5          # radii

    def __init__(self, art):
        self.art = art
        ey = 33 if art else 41
        self.eyes = [(20, ey), (43, ey)]
        self.pearl = (31, 13) if art else (55, 32)
        self.arrows = [(4, y, 'down') for y in (28, 34, 40)]
        if art:
            self.arrows = [(17, 12, 'left'), (10, 14, 'bend'), (5, 20, 'down'), (4, 27, 'down'), (4, 34, 'down')]
        self.hits = (3, 5)                    # the frames the ball strikes the left eye and the right
        self.pearl_lit = 7 if art else 14     # and the pearl lights
        # the frame the first arrow lights, and how many later each of the others does
        self.arrow_at, self.arrow_gap = (7, 1) if art else (8, 2)
        # the chrome guide from the lane to the flipper
        self.guide = self.on_flipper(0.5)
        self.slope = math.tan(math.radians(21))
        self.corner = (self.LANE, self.guide[1] - (self.guide[0] - self.LANE) * self.slope)
        self.path = self.ball_path()

    def on_flipper(self, s):
        """The ball's middle, s px along the left flipper at rest."""
        a = math.radians(self.REST)
        r = self.THICK[0] + (self.THICK[1] - self.THICK[0]) * s / self.LONG + self.BALL
        return (self.PIVOT[0] + s * math.cos(a) + r * math.sin(a), self.PIVOT[1] + s * math.sin(a) - r * math.cos(a))

    def ball_path(self):
        """The ball's middle in each frame. It flies from bumper to bumper under one gravity (slow at
        the top), then rolls down the lane, the guide and the flipper, gathering speed."""
        (lx, ly), (rx, ry) = self.eyes
        touch = self.EYE + self.BALL
        left, right = (lx + touch, ly + 0.8), (rx - touch, ry - 1.4)
        stops = [(0, self.on_flipper(9)), (self.hits[0], left), (self.hits[1], right)]
        if self.art:
            a, r = math.radians(26), self.PEARL + self.BALL
            stops.append((self.pearl_lit, (self.pearl[0] - r * math.sin(a), self.pearl[1] + r * math.cos(a))))
            stops.append((12, (self.LANE, 34.0)))
        else:
            stops.append((13, (self.LANE, 38.2)))
        g = 1.1
        out = []
        for (t0, a), (t1, b) in zip(stops, stops[1:]):
            vx, vy = (b[0] - a[0]) / (t1 - t0), (b[1] - a[1]) / (t1 - t0) - g * (t1 - t0) / 2
            out += [(a[0] + vx * t, a[1] + vy * t + g * t * t / 2) for t in range(t1 - t0)]
        t0, a = stops[-1]
        line = [a, self.corner] + [self.on_flipper(s) for s in (0.5, 3, 6, 9)]
        run = [0.0]
        for p, q in zip(line, line[1:]):
            run.append(run[-1] + math.dist(p, q))
        for k in range(t0, FRAMES):
            u = (k - t0) / (FRAMES - t0)
            s = run[-1] * (0.8 * u + 0.2 * u * u)
            i = max(j for j in range(len(run) - 1) if run[j] <= s)
            t = (s - run[i]) / (run[i + 1] - run[i])
            out.append(tuple(p + (q - p) * t for p, q in zip(line[i], line[i + 1])))
        return out


# ---- the octopus

def arm_steps(pts, side):
    """An arm along a smooth line of (x, y, radius): {(x, y): its step in the coral ramp}. side: which
    side its suckers are on (1 right, -1 left, going along it)."""
    line = curve(pts)
    px = {}
    for y in range(N):
        for x in range(N):
            d, j = min((math.hypot(x - q[0], y - q[1]) - q[2], j) for j, q in enumerate(line))
            if d <= 0.1:
                q = line[j]
                lit = (-(x - q[0]) * 0.45 - (y - q[1]) * 0.9) / max(q[2], 0.8)
                px[(x, y)] = 6.2 if lit > 0.45 else 5.2 if lit > -0.35 else 4.0
    gone, last = 0.0, line[0]
    for j, q in enumerate(line):
        gone += math.dist(q[:2], last[:2])
        last = q
        if gone > 3.1 and q[2] > 1.1:
            a, b = line[max(0, j - 3)], line[min(len(line) - 1, j + 3)]
            tx, ty = b[0] - a[0], b[1] - a[1]
            r = (q[2] - 0.8) * side / (math.hypot(tx, ty) or 1)
            p = (int(round(q[0] - ty * r)), int(round(q[1] + tx * r)))
            if p in px:
                px[p] = 8
            gone = 0.0
    return px


def octopus(tb):
    """The octopus painted on the playfield: {(x, y): material}."""
    ey = tb.eyes[0][1]
    W, power = (17.5, 2.15) if tb.art else (16.5, 2.1)
    cy, foot = ey - 4, ey + 7.5
    H = cy - (15.5 if tb.art else 26.5)

    def head(x, y):
        dx = abs(x - MID)
        if y <= cy:
            return (dx / W) ** power + ((cy - y) / H) ** power <= 1
        t = (y - cy) / (foot - cy)
        return t <= 1 and dx <= W - 5.0 * t ** 1.8
    pic = {}

    def lay(px):
        for p in outlined(px, None):
            pic[p] = M('coral', px.get(p, 0), 0.8 if p in px else 0.2)
    Y = foot
    if tb.art:
        arms = ((((19, Y - 2, 2.4), (14.8, Y + 0.4, 2.2), (10.8, Y - 1, 1.9), (9, Y - 5, 1.6), (10.8, Y - 8, 1.2),
                  (12.8, Y - 6.2, 0.8)), 1),
                (((28, Y - 1, 2.4), (27.4, Y + 4, 2.1), (29.0, Y + 8.4, 1.6), (31, Y + 7, 1.0)), 1),
                (((23, Y - 2, 2.4), (21.5, Y + 4, 2.1), (18.6, Y + 8, 1.8), (19.5, Y + 11.5, 1.4),
                  (22.5, Y + 10.5, 0.9)), -1))
    else:
        arms = ((((17, Y - 8, 2.4), (12.5, Y - 8.4, 2.3), (9.2, Y - 11, 2.0), (8.6, Y - 14.5, 1.7),
                  (10.2, Y - 17.4, 1.3), (12.6, Y - 16.6, 0.9)), 1),
                (((22, Y - 2, 2.4), (20, Y + 2.2, 2.2), (16, Y + 2.6, 1.8), (13.2, Y + 1.6, 1.3)), 1),
                (((28, Y - 1, 2.4), (25.6, Y + 3, 2.0), (25.5, Y + 6, 1.6), (28.2, Y + 7, 1.2),
                  (29, Y + 4.8, 0.8)), -1))
    for m in (False, True):
        for i, (pts, side) in enumerate(arms):
            px = arm_steps([mirrored(p) if m else p for p in pts], -side if m else side)
            # those below hang in the head's shade
            lay(px if i == 0 else {p: s - 0.9 for p, s in px.items()})
    steps = {}
    for (x, y) in area(head):
        lit = -0.5 * (x - MID) / W - 0.75 * (y - cy) / (H if y < cy else 11)
        steps[(x, y)] = 6.2 if lit > 0.38 else 5 if lit > -0.42 else 4
    # the light on its brow, and its freckles
    for x in (21, 22, 23, 24, 26, 27):
        steps[(x, round(cy - H * (1 - (abs(MID - x) / W) ** power) ** (1 / power) + 2.2))] = 8.5
    for x, y in ((37, -7), (38, -7), (37, -6), (38, -6), (41, -5), (42, -5), (41, -4), (42, -4), (38, -3)):
        steps[(x, cy + y)] = 4
    # its smile
    for x, y in ((28, 0), (29, 1), (30, 2), (31, 2), (32, 2), (33, 2), (34, 1), (35, 0)):
        steps[(x, ey + 3 + y)] = 0
    lay(steps)
    return pic


# ---- the still table

def scales(x, y):
    """The apron's pattern, a step in its ramp: little waves like fish scales."""
    row = y // 4
    d = math.hypot((x + 4 * (row % 2)) % 8 - 3.5, (y % 4) - 3.2)
    return 3.4 if 2.9 < d < 4.0 else 2


BUBBLES = ((57, 40, ['.oo.', 'ow.o', 'o..o', '.oo.']), (59, 46, ['oo', 'oo']))      # painted in the right-hand lane
BALL_ICON = ['.WW.', 'WwsS', 'WssS', '.SS.']
SLING = [(8.6, 41.4), (8.6, 45.5), (15.4, 48.2)]
POSTS = ((8, 40), (8, 46), (16, 48))


def paint_table(v, tb):
    for y in range(N):
        for x in range(N):
            fade = 1.0 if v.art else max(0.0, min(1.0, (y - 20) / 18))
            lamp = max(0.0, 1 - math.hypot((x - MID) / 38, (y - 46) / (44 if v.art else 34)))
            v.back.put(x, y, M('sea', 0.8 + (12.0 + 15 * lamp) * fade, 0.0))
    for (x, y), p in octopus(tb).items():
        gk.put(v, x, y, p)
    if not v.art:
        for x, y, rows in BUBBLES:
            gk.art_rows(v, x, y, rows, {'o': M('sea', 25, 0), 'w': M('sea', 34, 0)})
    cx, cy = tb.corner
    for m in (False, True):
        def spot(x, y):
            return (63 - x, y) if m else (x, y)
        # the side rail, a steel edge and a chrome one, out of the dark on the face
        for y in range(8 if v.art else 14, N):
            fade = 1.0 if v.art else max(0.0, min(1.0, (y - 16) / 16))
            gk.put(v, *spot(0, y), M('trim', 3 * fade, 0.5))
            gk.put(v, *spot(1, y), M('trim', 1 + 7 * fade, 0.5))
        # the chrome guide to the flipper, and the apron below it
        for x in range(1, 17):
            y0 = int(round(cy + (x - cx) * tb.slope + Table.BALL / math.cos(math.atan(tb.slope))))
            for d, y in enumerate(range(y0, N)):
                gk.put(v, *spot(x, y), M('trim', (9, 5)[d], 0.5) if d < 2
                       else M('apron', scales(x, y) if d > 2 else 0, 0.6))
        # the slingshot: a cream plastic in a red rubber ring round three posts
        tri = {p: 1 for p in area(polygon(SLING))}
        rubber = outlined(tri, 2)
        for (x, y), what in outlined(rubber, 3).items():
            gk.put(v, *spot(x, y), C({1: '#FFEEC4', 2: '#F4324A', 3: '#12081C'}[what]))
        for x, y in POSTS:
            gk.put(v, *spot(x, y), C('#FFFFFF'))
    if v.art:
        whole_table(v)


def whole_table(v):
    """What only the art version shows: the score's glass, the arch, and the ramp."""
    for x in range(N):
        for y in range(7):
            gk.put(v, x, y, C(INK))
        gk.put(v, x, 7, M('trim', 8, 0.5))
    # the arch: round corners at the top
    for m in (False, True):
        for y in range(8, 19):
            for x in range(2, 13):
                d = math.hypot(x - 12.5, y - 18.5)
                if d > 10.6:
                    gk.put(v, 63 - x if m else x, y, M('trim', 7, 0.5) if d < 11.7 else M('apron', 3, 0.5))
    # the ramp: blue plastic between chrome rails, curling over the top right and down the lane
    mid = curve([(42, 11.5), (50, 11.5), (56.5, 15), (58.8, 22), (58.8, 44)])
    for y in range(8, 46):
        for x in range(40, 62):
            d, j = min((math.hypot(x - q[0], y - q[1]), j) for j, q in enumerate(mid))
            if d <= 1.0:
                gk.put(v, x, y, C('#2C8AC4'))
            elif d <= 2.2:
                outer = (x - 51) ** 2 + (y - 20) ** 2 > (mid[j][0] - 51) ** 2 + (mid[j][1] - 20) ** 2
                gk.put(v, x, y, M('trim', 6 if outer else 8.5, 0.5))
            elif d <= 3.1:
                gk.put(v, x, y, M('sea', 8, 0))


# ---- what moves

BALL = sprite(['.WWs.',
               'WwwsS',
               'WwssS',
               'sssSD',
               '.SSD.'], {'W': '#F0F6FF', 'w': '#FFFFFF', 's': '#B8C6E4', 'S': '#7886A8', 'D': '#3C4464'})
GHOST = '#A8B4D0'

# a bumper's cap (upper left, middle, lower right), its skirt (lit, in shade), its edge
GOLD = (('#FFF0B0', '#FFCE48', '#E8962A'), ('#F4E8D4', '#B08C84'), '#2A0A1C')
GOLD_LIT = (('#FFFFF0', '#FFF8B8', '#FFE25C'), ('#FFFFFF', '#FFF0D0'), '#2A0A1C')
AQUA = (('#B8F4FF', '#38D0F0', '#1488BC'), ('#F4E8D4', '#A89CA8'), '#081026')
AQUA_LIT = (('#FFFFFF', '#B4F8FF', '#70E8FF'), ('#FFFFFF', '#E8F4FF'), '#081026')


def bumper(cx, cy, r, colours):
    """A pop bumper from above: a lit cap in a pale skirt."""
    cap, skirt, edge = colours
    px = {}
    for p, (d, lit) in disc(cx, cy, r + 1).items():
        if d <= r - 1.15:
            px[p] = cap[0 if lit > 0.42 else 1 if lit > -0.35 else 2]
        elif d <= r:
            px[p] = skirt[0 if lit > -0.35 else 1]
        else:
            px[p] = edge
    return px


def eye(cx, cy, ball, age):
    """The octopus's eye, `age` frames since the ball struck it: shut tight and bright, then open and
    bright, then watching the ball."""
    px = bumper(cx, cy, Table.EYE, GOLD_LIT if age < 3 else GOLD)
    if age < 2:
        for dx, dy in ((-3, 1), (-2, 0), (-1, -1), (0, -1), (1, -1), (2, 0), (3, 1)):
            px[(cx + dx, cy + dy)] = '#3A0A20'
        return px
    far = math.hypot(ball[0] - cx, ball[1] - cy)
    ox, oy = cx + int(round(1.4 * (ball[0] - cx) / far)), cy + int(round(1.4 * (ball[1] - cy) / far))
    for p in disc(ox, oy, 2.3):
        px[p] = '#1C0A20'
    px[(ox - 1, oy - 1)] = px[(ox, oy - 1)] = '#FFFFFF'
    return px


def flipper(slope, right=False):
    """A flipper at a slope: a cream blade in a red rubber ring, on a steel pivot."""
    (x0, y0), a = Table.PIVOT, math.radians(slope)
    tip = (x0 + Table.LONG * math.cos(a), y0 + Table.LONG * math.sin(a))
    px = {}
    for y in range(40, N):
        for x in range(10, 34):
            t, d = along((x0, y0), tip, x, y)
            d -= Table.THICK[0] + (Table.THICK[1] - Table.THICK[0]) * t
            up = y < y0 + t * (tip[1] - y0)
            if d <= -1.1:
                px[(x, y)] = '#FFF6DC' if up else '#E8D8B0'
            elif d <= 0.25:
                px[(x, y)] = '#FF4A54' if up else '#B4142E'
            elif d <= 1.2:
                px[(x, y)] = '#12081C'
    for dx, dy, c in ((0, 0, '#8C96B4'), (1, 0, '#4A5274'), (0, 1, '#4A5274'), (1, 1, '#2C3454')):
        px[(int(x0) + dx, int(y0) + dy)] = c
    return {(63 - x, y): c for (x, y), c in px.items()} if right else px


ARROWS = {'down': [(x, y) for y, w in enumerate((2, 1, 0)) for x in range(-w, w + 1)],
          'left': [(x, y) for x, w in ((1, 2), (0, 1), (-1, 0)) for y in range(-w, w + 1)],
          'bend': [(x, y) for y in range(-2, 2) for x in range(-2, y + 1)]}
SNAP = (Table.REST, 0, Table.RAISED, Table.RAISED, 0)      # the left flipper's slope from frame 0


def since(k, frame):
    """How many frames ago `frame` was, round the loop."""
    return (k - frame) % FRAMES


def arrow_lit(tb, i, k):
    return since(k, tb.arrow_at + tb.arrow_gap * i) < 8


def action(v, tb):
    """Everything that plays, one layer: n frames."""
    out = []
    for k in range(FRAMES):
        d = {}

        def behind(p):
            return d.get(p) or gk.under(v, *p, k)
        for i, (ax, ay, way) in enumerate(tb.arrows):
            for dx, dy in ARROWS[way]:
                d[(ax + dx, ay + dy)] = '#FFE04A' if arrow_lit(tb, i, k) else '#94681E'
        d.update(bumper(*tb.pearl, Table.PEARL, AQUA_LIT if since(k, tb.pearl_lit) < 4 else AQUA))
        for (cx, cy), hit in zip(tb.eyes, tb.hits):
            d.update(eye(cx, cy, tb.path[k], since(k, hit)))
        # where the ball was a frame ago
        gx, gy = (int(round(c)) for c in tb.path[k - 1])
        for p in at(BALL, gx - 2, gy - 2):
            d[p] = mix(behind(p), GHOST, 0.4)
        d.update(flipper(Table.REST, right=True))
        d.update(flipper(SNAP[k] if k < len(SNAP) else Table.REST))
        # the ball, its shadow at its lower right
        x, y = (int(round(c)) for c in tb.path[k])
        ball = at(BALL, x - 2, y - 2)
        for p in outlined({**at(BALL, x - 1, y - 1), **ball}, None):
            if p not in ball:
                d[p] = mix(behind(p), '#000010', 0.45 if p[0] < x - 1 or p[1] < y - 1 else 0.55)
        d.update(ball)
        if v.art:
            glad = any(since(k, f) < 3 for f in (*tb.hits, tb.pearl_lit))
            d.update(gk.hud(42500, lives=2, colours=('o', 'y' if glad else 'w'), life=BALL_ICON))
        out.append(clip(d, 0, 0 if v.art else 26, N - 1, N - 1))
    return out


# ---- light

def ring_of_light(v, cx, cy, start, colour, strength=0.9):
    """A ring of light spreading over the playfield from (cx, cy) for four frames from `start`."""
    def share(x, y, k):
        age = since(k, start)
        if age > 3:
            return 0.0
        w = max(0.0, 1 - abs(math.hypot(x - cx, y - cy) - (7.5, 9.5, 12.0, 14.5)[age]) / 2.0)
        s = (1.0, 0.8, 0.55, 0.3)[age] * w
        if not v.art:
            s *= max(0.0, min(1.0, (y - 27) / 4))             # never up beside the date
        return round(s * 4) / 4
    v.lights.append(lambda x, y, k: 1.6 * share(x, y, k))
    v.tints.append((lambda x, y, k: strength * share(x, y, k), colour))


def paint(v):
    tb = Table(v.art)
    for (cx, cy), hit in zip(tb.eyes, tb.hits):
        ring_of_light(v, cx, cy, hit, '#E8A020')
    if v.art:
        ring_of_light(v, *tb.pearl, tb.pearl_lit, '#1890C8')
    paint_table(v, tb)
    v.anim('action', action(v, tb), lit=False)


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
