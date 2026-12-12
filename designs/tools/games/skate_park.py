"""skate-park: Skate Park, a screen from a skating game of our own. Sunset over a park: a timber half-pipe with
a steel edge on both sides, seen from the side and a little from above, a low sun behind far city blocks and a
dark line of trees, and at the back a low wall painted with plain round shapes.

The skater has blue pigtails, a teal helmet, a loose yellow shirt and white knee pads. She is drawn from her
joints in the frame of her board, which turns with the slope; her head stays upright, as a skater's does.

The story, once a loop: she waits on the left platform, drops in, rolls through and up the other side, jumps off
the edge, hangs for a moment with one hand on the board, turns, lands and rolls back up to where she began. Two
friends on the right platform throw up their arms. In the art version the jump is high, its name and
points come up beside it and the third star of the meter fills; on the face all of it stays below row 28.

She moves every frame and changes pose only on even ones. calm() holds back the pixels that would turn
light, dark and light again as she passes."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageSequence  # noqa: E402
import games_kit as gk  # noqa: E402
from games_kit import (C, N, DESIGNS, TEXT, contrast, mix, rgb, near_calm, outlined, sprite,  # noqa: E402
                       stops_colour, text)

SLUG = 'skate-park'
FRAMES = 48
SPEED = 200
META = {"title": "Skate Park", "category": "creative",
        "description": "A skater drops into a timber half-pipe at sunset, hangs in the air with one hand on her board, "
                       "and her friends cheer. #skateboarding #sunset #pixelart"}
INK = '#2A1038'
MIN_TEXT_CONTRAST = 4.5
SKY = {False: [(0, '#2C1460'), (12, '#541C72'), (24, '#8C2A7C'), (31, '#CC4874'), (38, '#F87C58'), (46, '#FFC46C')],
       True: [(0, '#341868'), (12, '#6A2280'), (22, '#AC3480'), (30, '#E0566C'), (37, '#FA8C54'), (44, '#FFCC70')]}

# ---- when things happen (frames)
DROP, LAUNCH, HANG, TURN, LAND, HOME = 5, 21, 24, 28, 31, 47   # she hangs still from HANG to TURN
WORDS = (24, 34)                                     # the trick's name: the first frame of it, the first of its fade


class Plan:
    """Where things stand. The half-pipe's near edge runs from lip to lip; its far edge is `deep` rows higher."""

    def __init__(self, art):
        self.art = art
        self.left, self.right = (14, 49) if art else (13, 50)
        self.rim, self.floor = (43, 60) if art else (51, 62)
        self.bend = 14 if art else 12                # how far from a lip to the flat
        self.deep = 5 if art else 4
        self.mid = (self.left + self.right) / 2
        self.half = (self.right - self.left) / 2
        self.lift = 15 if art else 5                 # how high the board goes above the edge
        self.start = 8 if art else 7
        self.sun = (25, 35, 8) if art else (26, 41, 8)
        self.horizon = 45 if art else 50
        self.wall = (46, 55) if art else (51, 59)
        self.path = self._path()

    def edge(self, t):
        """The near edge at share t of its length across: a quarter turn down, the flat, a quarter turn up."""
        tall = self.floor - self.rim
        flat = self.right - self.left - 2 * self.bend
        turn = .5 * math.pi * (self.bend + tall) / 2
        go = t * (2 * turn + flat)
        if turn <= go <= turn + flat:
            return self.left + self.bend + go - turn, self.floor
        a = (go if go < turn else 2 * turn + flat - go) / turn * math.pi / 2
        x, y = self.bend * (1 - math.cos(a)), self.rim + tall * math.sin(a)
        return (self.left + x if go < turn else self.right - x), y

    def _path(self):
        """Where the wheels run, as (x, y, how far along): from the place she waits to the right lip."""
        pts = [(self.start + i * .5, self.rim) for i in range(int((self.left - self.start) * 2))]
        pts += [self.edge(i / 400) for i in range(401)]
        out, s = [], 0
        for i, (x, y) in enumerate(pts):
            if i:
                s += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
            out.append((x, y - 2, s))
        return out

    def along(self, u):
        """The place at share u of the path, and the slope there in degrees (right wall positive)."""
        want = u * self.path[-1][2]
        i = min(range(len(self.path)), key=lambda n: abs(self.path[n][2] - want))
        a = next((q for q in self.path[i::-1] if self.path[i][2] - q[2] >= 4), self.path[0])
        b = next((q for q in self.path[i:] if q[2] - self.path[i][2] >= 4), self.path[-1])
        return self.path[i][0], self.path[i][1], math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))


# ---- the skater

SKIN, SKIN_D = '#F2B492', '#CC8070'
HAIR, HAIR_D = '#4C70F0', '#3044B0'
SHIRT, SHIRT_D = '#FFE44C', '#F0B42C'
LEGS, LEGS_D = '#4E4298', '#3A2E74'
PAD, PAD_D = '#FFFFFF', '#C8C0E0'
HELMET, HELMET_L, HELMET_D = '#20C8C0', '#8CF4E4', '#128C9C'
DECK, WHEEL = '#FF4C6C', '#B4F83C'
SHOE = '#34D8CC'
HEAD_PAL = {'a': HELMET, 'A': HELMET_L, 'b': HELMET_D, 'f': SKIN, 'F': SKIN_D, 'e': '#2A1022', 'w': '#FFFFFF',
            'm': '#A03848', 'h': HAIR, 'H': HAIR_D}
HEAD = {True: ['...aaaa...',
               '.aAAaaaab.',
               'aAAaaaaabb',
               'aAaaaaaabb',
               'bbbbbbbbbb',
               'hfffffffff',
               'hfffefffef',
               'Ffffefffef',
               '.Fffmwwmf.',
               '..Ffffff..'],
        False: ['..aaaa..',
                'aAAaaaab',
                'bbbbbbbb',
                'hfffffff',
                'hfefffef',
                'Ffffffff',
                '.FmwwmF.']}

# Each pose, in the board's own frame, (right, up) from the middle of the deck, for the art version: hips, neck, knees
# (back, front), the back and the front arm as (elbow, hand), and how the pigtails hang (right, down).
POSES = {
    'stand':   ((-.5, 9), (0, 14.5), ((-3, 5), (3, 5)), ((-6, 11), (-6, 7.5)), ((6, 11), (6, 7.5)), (-1, 5)),
    'sway':    ((0, 8.5), (.5, 14), ((-3, 5), (3.5, 5)), ((-5.5, 10.5), (-5.5, 7)), ((6, 10.5), (6, 7)), (0, 5)),
    'ready':   ((-1, 7.5), (1, 13), ((-5, 4.5), (4, 5)), ((-6, 11), (-9, 9)), ((6, 11), (9, 11)), (-2, 4)),
    'roll':    ((-1.5, 6.5), (.5, 12), ((-5, 5), (4, 5)), ((-5.5, 12), (-8.5, 15.5)), ((6, 11.5), (9, 13)), (-4, 2)),
    'low':     ((-2, 5), (.5, 10.5), ((-6, 5), (4.5, 5.5)), ((-6, 9), (-10, 9)), ((6, 8), (9.5, 6)), (-5, 1)),
    'pop':     ((-1, 8), (0, 14), ((-4, 5), (3, 5.5)), ((-5, 15), (-8, 18)), ((6, 14), (9, 16)), (-2, 5)),
    'hop':     ((-1, 5.5), (0, 10.5), ((-4.5, 5), (3.5, 5)), ((-5, 12), (-8, 14)), ((6, 11), (9, 13)), (-3, 3)),
    'grab':    ((-2.5, 5.5), (-1, 11), ((-6, 5), (4, 6.5)), ((-6, 14), (-9.5, 17)), ((4.5, 7), (7, 1.5)), (-3, -2)),
    'tuck':    ((-2, 4), (-1, 8.5), ((-6, 4.5), (4, 5.5)), ((-6, 12), (-10, 15)), ((5, 6), (7, 1.5)), (-3, -2)),
    'drop':    ((-1.5, 6.5), (.5, 12), ((-5, 5), (4, 5)), ((-5, 8.5), (-8, 6)), ((6, 11.5), (9, 13)), (-4, 2)),
    'stomp':   ((-1.5, 5), (0, 10.5), ((-5.5, 4.5), (4.5, 5)), ((-5, 8), (-8, 6)), ((6, 10.5), (9, 13)), (-2, -3)),
}

SMALL = {'grab': 'tuck', 'pop': 'hop'}                # the face has less room for a jump


def thick(points, p, w=2.0):
    """A limb: every pixel within w / 2 of the line through the points."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        dx, dy = xb - xa, yb - ya
        far = dx * dx + dy * dy or 1
        for y in range(math.floor(min(ya, yb) - w), math.ceil(max(ya, yb) + w) + 1):
            for x in range(math.floor(min(xa, xb) - w), math.ceil(max(xa, xb) + w) + 1):
                u = max(0, min(1, ((x - xa) * dx + (y - ya) * dy) / far))
                if math.hypot(x - xa - u * dx, y - ya - u * dy) <= w / 2:
                    out[(x, y)] = p
    return out


def skater(art, pose, tilt, flip):
    """The skater round (0, 0), the place between her wheels. tilt: the slope in degrees, the right wall
    positive; flip: she faces left. Returns her pixels, and how dear those of her head are
    to calm(): her eyes and mouth most."""
    hip, neck, knees, back, front, tails = POSES[pose if art else SMALL.get(pose, pose)]
    size = 1 if art else .72
    turn = math.radians(tilt)
    lean = math.radians(tilt * .8)                   # she stands a little more upright than the slope
    m = -1 if flip else 1

    def board(r, u):
        return r * math.cos(turn) - u * math.sin(turn), -r * math.sin(turn) - u * math.cos(turn)

    bx, by = board(0, 3)

    def body(q):
        r, u = q[0] * size * m, (q[1] + .5) * size
        return bx + r * math.cos(lean) - u * math.sin(lean), by - r * math.sin(lean) - u * math.cos(lean)

    long = 6 if art else 5
    fig, face = {}, {}
    deck = thick([board(-long, 3.6), board(-long + 2, 2.6), board(long - 2, 2.6), board(long, 3.6)], DECK, 1.9)
    wheels = {}
    for r in (-long + 2.5, long - 2.5):
        x, y = board(r, .9)
        wheels.update({(math.floor(x) + i, math.floor(y) + j): WHEEL for i in (0, 1) for j in (0, 1)})
    fig.update(wheels)
    fig.update(deck)
    feet = [(-3.5, .8), (3.5, .8)]
    limb, sleeve = (2.2, 3.4) if art else (2.0, 2.7)
    for n in (0, 1) if pose == 'grab' else (1, 0):   # the back leg is the nearer one
        cloth = LEGS if n == 0 else LEGS_D
        hx = hip[0] + (-1.3, 1.3)[n]
        fig.update(thick([body((hx, hip[1])), body(knees[n]), body((feet[n][0], feet[n][1] + 1))], cloth,
                         3.4 if art else 2.7))
        fx, fy = body(feet[n])
        fig.update(thick([(fx - .4, fy), (fx + m * 1.4 * math.cos(turn), fy - m * 1.4 * math.sin(turn))], SHOE, 1.9))
        kx, ky = body(knees[n])
        fig.update(thick([(kx, ky), (kx, ky + .9)], PAD if n == 0 else PAD_D, 2.4 if art else 1.9))

    def arm(joints, side, skin, cloth):
        sx, sy = neck[0] + side * 3, neck[1] - 1.2
        (ex, ey), (wx, wy) = joints
        out = thick([body((sx, sy)), body((ex, ey)), body((wx, wy))], skin, limb)
        out.update(thick([body((sx, sy)), body((sx + (ex - sx) * .85, sy + (ey - sy) * .85))], cloth, sleeve))
        return out

    far_arm, near_arm = (arm(back, -1, SKIN, SHIRT), arm(front, 1, SKIN_D, SHIRT_D))
    if pose != 'grab':
        fig.update(near_arm)
    # the shirt: wider at its hem, its shaded side in front
    nx, ny = body(neck)
    hx, hy = body((hip[0], hip[1] - .8))
    dx, dy = hx - nx, hy - ny
    far = math.hypot(dx, dy)
    for y in range(math.floor(min(ny, hy)) - 5, math.ceil(max(ny, hy)) + 6):
        for x in range(math.floor(min(nx, hx)) - 6, math.ceil(max(nx, hx)) + 7):
            u = ((x - nx) * dx + (y - ny) * dy) / far
            w = ((x - nx) * dy - (y - ny) * dx) / far * m
            if -.5 <= u <= far + .6 and abs(w) <= (3.2 + 1.2 * u / far) * (1 if art else .85):
                fig[(x, y)] = SHIRT_D if w > 1.6 or u > far - .4 else SHIRT
    fig.update({q: c for q, c in outlined(far_arm, SHIRT_D).items() if q in far_arm or fig.get(q) == SHIRT})
    if pose == 'grab':
        front_arm = arm(front, 1, SKIN, SHIRT)
        fig.update({q: c for q, c in outlined(front_arm, SHIRT_D).items() if q in front_arm or fig.get(q) == SHIRT})
    # the head: upright, over the neck, looking the way she goes
    rows = HEAD[art]
    wide, tall = len(rows[0]), len(rows)
    cx, cy = body((neck[0] + .6, neck[1]))
    x0 = round(cx - wide / 2 + .01)
    y0 = round(cy - tall + (1 if art else 1.2) + .01)
    tx, ty = tails[0] * m * size, tails[1] * (1 if art else .95)
    for side in (-1, 1):
        rx = x0 + (wide - 1 if side > 0 else 0) + side * .3
        ry = y0 + tall * .62
        fig.update(thick([(rx, ry), (rx + side * 1.8 + tx * .4, ry + ty * .45 + .4), (rx + side * 1.6 + tx, ry + ty)],
                         HAIR if side * m < 0 else HAIR_D, 2.9 if art else 2.1))
    for (i, j), c in sprite(rows, HEAD_PAL).items():
        q = (x0 + (wide - 1 - i if flip else i), y0 + j)
        fig[q] = c
        face[q] = EYES if rows[j][i] in 'emw' else 5
    fig = {(round(x), round(y)): c for (x, y), c in fig.items()}
    # the low sun catches the edges that face it
    soft = {SHIRT, SHIRT_D, LEGS, LEGS_D, SKIN, SKIN_D, HAIR, HAIR_D}
    lit = {q: mix(c, '#FFE2B0', .30) if (q[0] - 1, q[1]) not in fig and c in soft else c for q, c in fig.items()}
    return outlined(lit, INK), face


def at_frame(timeline, k):
    """The last entry of [(frame, value)] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


POSE = [(0, 'stand'), (2, 'sway'), (4, 'ready'), (6, 'drop'), (12, 'low'), (16, 'roll'), (22, 'pop'), (HANG, 'grab'),
        (TURN, 'pop'), (30, 'stomp'), (34, 'low'), (38, 'roll'), (42, 'ready'), (46, 'stand')]


def skater_at(plan, k):
    """(x, y, slope, pose, facing left) in frame k."""
    pose = at_frame(POSE, k)
    if k < DROP or k >= HOME:
        x, y, _ = plan.along(0)
        return x, y, 0, pose, False
    if k < LAUNCH:
        u = ease((k - DROP + 1) / (LAUNCH - DROP))
        x, y, a = plan.along(u)
        return x, y, a, pose, False
    if k >= LAND:
        u = ease((HOME - k) / (HOME - LAND))
        x, y, a = plan.along(u)
        return x, y, a, pose, True
    x, y, _ = plan.along(1)
    hang = at_frame([(0, .30), (22, .60), (23, .85), (HANG, 1), (TURN, .80), (29, .55), (30, .28)], k)
    slope = at_frame([(0, 70), (22, 50), (23, 34), (24, 14), (28, 34), (29, 50), (30, 68)], k)
    return x - (3 if plan.art else 10) * hang, y - plan.lift * hang, slope, pose, k >= TURN


def ease(u):
    """A little slower at the top of both sides than at the bottom."""
    return u - .012 * math.sin(2 * math.pi * u)


# ---- the friends

FACES = {
    'boy': (['.hhhhh.',
             'hhhhhhh',
             'hhhhhhh',
             'hfffffh',
             'feffeff',
             'Fffffff',
             '.Fmmff.'],
            {'h': '#3A1C34', 'f': '#B8744C', 'F': '#8C4C3C', 'e': '#1C0C1C', 'm': '#FFF4F0'},
            ('#FF7A48', '#D04C48'), ('#3C6CC0', '#2C4C94')),
    'girl': (['.hhhhh.',
              'hHHhhhh',
              'hhhhhhh',
              'hhffffh',
              'hefffeh',
              'hffffff',
              'hFfmmfh'],
             {'h': '#F0B444', 'H': '#FFE28C', 'f': '#FFD4B0', 'F': '#E09C84', 'e': '#2A1022', 'm': '#B04050'},
             ('#54D88C', '#2C9C78'), ('#7C4CA0', '#5A3480')),
}


def friend(who, x, seat, up):
    """A friend sitting on the platform, x the left of the head: the girl on its near edge with her legs over it, the
    boy behind with his crossed. up: 0 hands down, 1 an arm half way up, 2 high."""
    rows, pal, (top, shade), (jeans, jeans_d) = FACES[who]
    fig = {}
    if who == 'boy':
        fig.update({(x + i, seat - 1 + j): jeans if j == 0 else jeans_d for i in range(-1, 7) for j in (0, 1)})
    else:
        for side in (0, 1):
            lx = x + 2 + side * 3
            fig.update({(lx + i, seat + j): (jeans, jeans_d)[i] for i in (0, 1) for j in range(-1, 4)})
            fig.update({(lx + i, seat + 4): '#FFF4E0' for i in (0, 1)})
    fig.update({(x + i, seat - 5 + j): shade if i == 5 or j == 3 else top for i in range(1, 6) for j in range(4)})
    out = -1 if who == 'boy' else 1                  # the arm that goes up is the one on the open side
    for side in (-1, 1):
        sx = x + 3 + side * 2
        lift = up if side == out else 0
        joints = [[(sx + side * 1.4, seat - 1)], [(sx + side * 2.6, seat - 4), (sx + side * 3, seat - 8)],
                  [(sx + side * 2.6, seat - 7), (sx + side * (2.4 if side < 0 else 1.6), seat - 15)]][lift]
        fig.update(thick([(sx, seat - 4)] + joints, pal['f'], 1.5 if lift == 0 else 2.1))
        if lift:
            fig.update(thick([(sx, seat - 4), joints[0]], top, 2.1))
        fig[(sx, seat - 4)] = top if side < 0 else shade
    fig.update({(x + i, seat - 12 + j): c for (i, j), c in sprite(rows, pal).items()})
    return outlined({(round(a), round(b)): c for (a, b), c in fig.items()}, INK)


def friends(plan, k):
    hands = {'boy': [(0, 0), (24, 1), (34, 2), (40, 1), (42, 0)],
             'girl': [(0, 0), (22, 1), (24, 2), (36, 1), (38, 0)]}
    out = {}
    seat = plan.rim
    out.update(friend('boy', 48, seat - 1, at_frame(hands['boy'], k)))
    out.update(friend('girl', 55, seat, at_frame(hands['girl'], k)))
    return out


# ---- the park

def blocks(plan):
    """Far city blocks: soft flat shapes in two tones, a few warm windows, no signs."""
    d = {}
    h = plan.horizon
    for x0, x1, tall, tone in ((0, 5, 13, 1), (6, 10, 9, 0), (11, 15, 15, 1), (16, 20, 8, 0), (32, 36, 10, 0),
                               (37, 42, 16, 1), (43, 46, 11, 0), (47, 52, 14, 1), (53, 57, 9, 0), (58, 63, 15, 1)):
        if not plan.art:
            tall = round(tall * .86)
        for y in range(h - tall, h + 1):
            for x in range(x0, x1 + 1):
                u = (y - (h - tall)) / 16
                c = mix(('#D8607C', '#B44C80')[tone], '#F08C68', min(1, u) * .7)
                d[(x, y)] = mix(c, '#FFC08C', .3) if x == x0 and y > h - tall else c
        for y in range(h - tall + 2, h - 3, 3):
            for x in range(x0 + 1, x1, 2):
                if gk.noise(x, y, 5) > .62:
                    d[(x, y)] = '#FFD890'
    return d


def trees(plan):
    """A line of round crowns, dark against the sky, a little light on their tops."""
    d = {}
    for cx, up, r in ((-1, 3, 4), (5, 4, 4), (12, 2, 5), (19, 3, 3.5), (25, 1, 4), (31, 3, 4), (38, 4, 4.5), (45, 2, 4),
                      (51, 4, 4), (58, 3, 5), (64, 4, 4)):
        for y in range(plan.horizon - up - 5, plan.horizon + 2):
            for x in range(max(0, round(cx - r)), min(N, round(cx + r) + 1)):
                far = math.hypot(x - cx, min(0, y - plan.horizon + up))
                if far <= r + .2:
                    d[(x, y)] = '#8C3C70' if far > r - .9 and y < plan.horizon - up and x <= cx else '#5C2862'
    for x in range(N):
        for y in range(plan.horizon - 2, plan.horizon + 2):
            d[(x, y)] = '#4C1E58'
    return d


def mural(plan):
    """The park's back wall, painted with plain round shapes in quiet colours."""
    d = {}
    y0, y1 = plan.wall
    for y in range(y0, N):
        for x in range(N):
            d[(x, y)] = '#A86C9C'
    for cx, cy, r, c in ((23, y1 + 1, 8, '#5878AC'), (23, y1 + 1, 5, '#58A0AC'), (41, y0 + 1, 7, '#8058A8'),
                         (41, y0 + 1, 4, '#9C6CBC'), (33, y0 + 4, 2.3, '#E8B088')):
        for y in range(y0 + 1, N):
            for x in range(N):
                if math.hypot(x - cx, y - cy) <= r:
                    d[(x, y)] = c
    for x in range(N):
        d[(x, y0)] = '#E8A8A8'
        for y in range(y1 + 1, N):
            d[(x, y)] = '#6C3C74'
    return d


def ramp(plan):
    """The half-pipe: its riding surface, the platforms' tops, the steel edges, and the open timber frame below."""
    d = {}
    far = .12                                        # how much narrower the far edge looks
    steps = 1400
    for i in range(steps + 1):
        x, y = plan.edge(i / steps)
        x1, y1 = plan.edge(min(1, i / steps + .01))
        x0, y0 = plan.edge(max(0, i / steps - .01))
        level = (x1 - x0) / math.hypot(x1 - x0, y1 - y0)
        c = mix('#C87460' if x < plan.mid else '#F09C64', '#FFDCA8', max(0, level) ** 1.5)
        seam = any(abs(i / steps - t) < .009 for t in (.2, .4, .6, .8))      # where two sheets meet
        for j in range(21):
            s = j / 20
            d[(round(plan.mid + (x - plan.mid) * (1 - far * s)), round(y - plan.deep * s))] = \
                mix(c, '#A8584C', .4) if seam else c
    half = (plan.right - plan.left) / 2
    for y in range(plan.rim - plan.deep, plan.rim):  # the platforms' tops
        wide = half * (1 - far * (plan.rim - y) / plan.deep)
        for x in range(N):
            if abs(x - plan.mid) >= wide:
                d[(x, y)] = '#F8BC84' if (y - plan.rim) % 2 else '#E0986C'
    top = {x: plan.rim for x in range(N)}
    for i in range(steps + 1):
        x, y = plan.edge(i / steps)
        top[round(x)] = max(top[round(x)], round(y)) if plan.left + 1 < x < plan.right - 1 else plan.rim
    posts = {2, 3, 10, 11, 18, 19, N - 4, N - 3, N - 12, N - 11, N - 20, N - 19}
    for x in range(N):
        for y in range(top[x], N):
            j = y - top[x]
            d[(x, y)] = ('#FFE8B8' if j == 0 else '#E08C58' if j == 1 else '#A0503C' if j == 2 else
                         '#54284C' if y >= N - 2 else
                         '#C4704C' if x in posts and x - 1 not in posts else '#8C4440' if x in posts else '#421A48')
    for x in range(N):                               # the curved edge has no gaps where it is steep
        for x2 in (x - 1, x + 1):
            if 0 <= x2 < N:
                for y in range(top[x], top[x2]):
                    if plan.left <= x <= plan.right and plan.left <= x2 <= plan.right and (x, y) in d:
                        j = y - top[x]
                        d[(x, y)] = '#FFE8B8' if j < top[x2] - top[x] else d[(x, y)]
    for lip, to in ((plan.left, 1), (plan.right, -1)):
        for j in range(plan.deep + 1):
            x = round(plan.mid + (lip - plan.mid) * (1 - far * j / plan.deep))
            y = plan.rim - j
            d[(x, y)] = '#FFFFFF'
            d[(x - to, y)] = '#A4B0D8'
    return d


STAR = ['...y...',
        '...y...',
        'yyyyyyy',
        '.yyyyy.',
        '.yy.yy.',
        '.y...y.']


def meter(k):
    """The game's meter: three stars, the third filling at the jump and emptying as she comes home."""
    out = {}
    full = at_frame([(0, 0), (25, .5), (26, 1), (42, .5), (43, 0)], k)
    for n in range(3):
        for i, j in sprite(STAR):
            c = '#FFE04A' if n < 2 else mix('#7C4494', '#FFE04A', full)
            out[(3 + n * 9 + i, 3 + j)] = c
    return outlined(out, INK)


def words(d, k):
    """The trick's name and its points: one step in, a hold, one step out."""
    start, end = WORDS
    a = .5 if k in (start, end) else 1 if start < k < end else 0
    if a:
        ink = text('NICE AIR', 3, 13, '#FFFFFF')
        ink.update(text('+500', 3, 20, '#FFE04A'))
        for p, c in outlined(ink, INK, diagonal=True).items():
            if p in d:
                d[p] = mix(d[p], c, a)


def sky_at(plan, x, y):
    c = stops_colour(SKY[plan.art], y)
    sx, sy, r = plan.sun
    far = math.hypot(x - sx, y - sy)
    if far <= r + .3:
        return '#FFF0B0' if far < r - 1.2 else '#FFE08C'
    for reach, a in ((r + 2, .45), (r + 4.5, .26), (r + 7.5, .12)):
        if far <= reach:
            return mix(c, '#FFC070', a)
    return c


def clouds(plan):
    d = {}
    for x0, x1, y in (((40, 60, 12), (44, 63, 13), (34, 47, 25), (30, 43, 26), (0, 9, 29), (0, 13, 30)) if plan.art else
                      ((56, 63, 30), (54, 62, 31), (0, 7, 29), (0, 10, 30))):
        for x in range(x0, x1 + 1):
            d[(x, y)] = mix(stops_colour(SKY[plan.art], y), '#FF9C88', .45)
    return d


def still(plan):
    d = {(x, y): sky_at(plan, x, y) for x in range(N) for y in range(N)}
    for part in (clouds(plan), blocks(plan), trees(plan), mural(plan), ramp(plan)):
        d.update(part)
    return gk.clip(d, 0, 0, N - 1, N - 1)


def compose(plan, k, back):
    d = dict(back)
    if plan.art:
        d.update(meter(k))
        words(d, k)
    x, y, slope, pose, flip = skater_at(plan, k)

    def lay(px):
        d.update({p: c for p, c in px.items() if p in d})
    lay(friends(plan, k))
    if not LAUNCH <= k < LAND:                       # her shadow on the timber
        for i in range(-6, 7):
            for j in (1, 2):
                p = (round(x + i * math.cos(math.radians(slope))), round(y + j - i * math.sin(math.radians(slope))))
                if p in d:
                    d[p] = mix(d[p], '#70304C', .45)
    her, face = skater(plan.art, pose, round(slope / 15) * 15, flip)
    ox, oy = round(x), round(y)
    lay({(ox + i, oy + j): c for (i, j), c in her.items()})
    still = 4 if HANG <= k < TURN else 1             # the picture to remember is not to be touched
    worth = {(ox + i, oy + j): still * face.get((i, j), 2.5 if c in (DECK, WHEEL) else 1.5 if c == INK else 2)
             for (i, j), c in her.items()}
    return d, worth


# ---- comfort

def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


EYES, BEHIND, SPECK = 12, 2, 350


def calm(frames, worth, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three frames running, by
    `step` luma or more each time, one of them takes the colour it has a frame before or after, or a
    neighbour's: the choice that is nearest to its own colour and leaves no speck on its own. worth: for each frame
    {pixel: how dear it is to change} (BEHIND where it is not named), so her eyes and mouth give way last.
    Returns how many were changed."""
    n, held = len(frames), 0

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        for _ in range(16):
            seq = [f[p] for f in frames]
            now = bad(seq)
            if not now:
                break
            best = None
            for k in now:
                for a in {(k + to) % n for to in range(4)}:
                    beside = [frames[a].get((p[0] + i, p[1] + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
                    here = rgb(seq[a])
                    apart = not any((p[0] + i, p[1] + j) in worth[a] for i in (-1, 0, 1) for j in (-1, 0, 1))
                    for c in {seq[(a - 1) % n], seq[(a + 1) % n], *(q for q in beside if q)} - {seq[a]}:
                        left = len(bad(seq[:a] + [c] + seq[a + 1:]))
                        far = sum(abs(i - j) for i, j in zip(here, rgb(c)))
                        kin = sum(sum(abs(i - j) for i, j in zip(rgb(c), rgb(q))) < 60 for q in beside if q)
                        lost = sum(sum(abs(i - j) for i, j in zip(here, rgb(q))) < 60 for q in beside if q)
                        speck = SPECK * (max(0, 3 - kin) + 7 * (kin < 2)) + (9000 if apart else 0)
                        score = ((far + 60) * worth[a].get(p, BEHIND) + speck + 12 * lost
                                 + 250 * left), a, c
                        if left < len(now) and (best is None or score < best):
                            best = score
            if best is None:
                break
            frames[best[1]][p] = best[2]
            held += 1
    return held


def all_frames():
    """Both versions' frames, {art: frames}, fitted to one set of colours, then calmed."""
    out, worth = {}, {}
    for art in (False, True):
        plan = Plan(art)
        back = still(plan)
        drawn = [compose(plan, k, back) for k in range(FRAMES)]
        out[art], worth[art] = [d for d, _ in drawn], [w for _, w in drawn]
    gk.fit_palette(out[False] + out[True], 236, keep=KEEP)
    for art in out:
        print('art' if art else 'face', 'pixels held back:', calm(out[art], worth[art]))
    return out


def paint(v):
    """Print the frames: what never changes goes into the backdrop, the rest into one layer."""
    frames = FITTED[v.art]
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            assert v.art or not near_calm(*p), f'{p} changes beside the clock'
            for k, c in enumerate(cs):
                moving[k][p] = c
    v.anim('skate', moving, role='light', lit=False)


# ---- sheets to look at

KEYS = (2, 10, 14, 19, 22, 26, 31, 36)


def sheets():
    """The key moments at 8x, every frame at 3x, and the panel at 1x and 2x, as the previews show them."""
    folder = os.path.join(DESIGNS, SLUG)
    shown = {}
    for name, path in (('face', 'preview.gif'), ('art', 'art/preview.gif')):
        with Image.open(os.path.join(folder, path)) as gif:
            shown[name] = [f.convert('RGB').resize((N, N), Image.NEAREST) for f in ImageSequence.Iterator(gif)]
        for out, ims, cols, scale in ((f'zoom-moments-{name}.png', [shown[name][k] for k in KEYS], 4, 8),
                                      (f'frames-{name}.png', shown[name], 8, 3)):
            side = N * scale + 4
            page = Image.new('RGB', (cols * side - 4, math.ceil(len(ims) / cols) * side - 4), (24, 24, 24))
            for i, im in enumerate(ims):
                page.paste(im.resize((N * scale, N * scale), Image.NEAREST), (i % cols * side, i // cols * side))
            page.save(os.path.join(folder, out))
    page = Image.new('RGB', (4 * (2 * N + 12) + 12, 3 * N + 36), (12, 12, 12))
    for i, (name, k) in enumerate((v, k) for v in shown for k in (2, 26)):
        page.paste(shown[name][k], (12 + i * (2 * N + 12), 12))
        page.paste(shown[name][k].resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    page.save(os.path.join(folder, 'panel.png'))


KEEP = {INK, *HEAD_PAL.values(), SHIRT, SHIRT_D, LEGS, LEGS_D, PAD, PAD_D, DECK, WHEEL, SHOE}

if __name__ == '__main__':
    FITTED = all_frames()
    _, problems, code = gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP,
                                 background={"gradient": [SKY[False][0][1], SKY[False][-1][1]]})
    sheets()
    low = min(contrast(rgb(t), rgb(stops_colour(SKY[False], y))) for t, rows in zip(TEXT, ((5, 16), (17, 25)))
              for y in range(*rows))
    print(f'text on the sky: {low:.2f}:1 at least')
    if low < MIN_TEXT_CONTRAST:
        problems = list(problems) + [f'text contrast {low:.2f}:1']
    gk.finish(problems, code)
