"""harbour-monster: Harbour Monster, in Film III: Out There.

The picture. Night over a small harbour town of our own: low warehouses, houses with warm
round-topped windows, a clock tower with a blank lit dial, a crane, a lighthouse on its rock, and a
ferry and a tug at the quay. Behind the roofs, waist-deep in the bay, stands a giant crab-like creature
of our own: a barnacled shell like a red and violet hill, one big claw and one small, weed along its
edge, and two round amber eyes on stalks. Searchlights on the quay find it through the mist.

Face and art. In the art version it towers over the town and the beams cross in the sky. On the face
it stands deeper, below the clock, and the beams stay low; its big claw goes up at the right-hand side.

The loop, 48 frames at 200 ms. Only the eyes show above the bay, and a small red fishing boat goes out
through the harbour mouth. The creature rises, dripping, and its wave leaves the boat adrift. The beams
swing on to it; it screws up its eyes, and raises the big claw. Everything waits. Then it looks down,
picks the boat out of the sea with great care, sets it down beside the quay, is pleased, and sinks
again. The boat puts out once more, so the loop joins.

The creature, the boat and the claw change on even frames only, so every pose is held for two.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, held, mix, ot, shine  # noqa: E402

SLUG = 'harbour-monster'
FRAMES, SPEED = 48, 200
META = {"title": "Harbour Monster", "category": "creative",
        "description": "A giant barnacled crab rises behind a harbour town as searchlights find it, and gently sets a "
                       "lost fishing boat down at the quay. #monster #scifi #pixelart"}

ok.register_ramps({name: ok.make_ramp(keys) for name, keys in {
    'ot_harbour_shell': ['#150824', '#431440', '#8A2240', '#CE4A3A', '#FFB888'],
    'ot_harbour_claw':  ['#1C0A26', '#5A1838', '#A82C38', '#E8663E', '#FFD09C'],
    'ot_harbour_sea':   ['#030C14', '#08222C', '#10404A', '#2C7478', '#A4DCD0'],
    'ot_harbour_town':  ['#040A12', '#0A1A26', '#16323E', '#305460', '#7C9C9C'],
}.items()})
AMBER, AMBER_LOW, AMBER_HI, PUPIL = '#FFB02C', '#D8701C', '#FFE89C', '#1C0A14'
WINDOW, WINDOW_LOW, BEAM = '#FFC458', '#C87C30', '#D4F4E8'
HULL, HULL_LOW, CABIN, LANTERN = '#D83C30', '#8C1E2C', '#F4ECD4', '#FFD070'
CREAM = '#E8D8BC'
SKY = [(0, '#02070F'), (22, '#051420'), (38, '#0B2A34'), (50, '#164048'), (63, '#164048')]


class Place:
    """Where things are. mx, top: the creature's middle and the top of its shell when it stands; sea: the bay's
    waterline behind the town; quay: the top of the quay; mouth: the open water between quay and rock."""

    def __init__(self, art):
        self.art = art
        self.mx, self.top, self.sea = (30, 18, 47) if art else (29, 29, 50)
        self.quay = 55
        self.flat = 0 if art else 4         # on the face its shell is this much lower, so that more shows below it
        self.lamps = ((9, 52), (43, 51)) if art else ((9, 54), (43, 53))
        self.out = (52, self.sea + 1)       # the boat's keel in the bay
        self.home = (50, 60)                # and beside the quay


# ---- time

# how far it has sunk, in px, and how much further its eyes stand up on their stalks
SINK = {True: [(0, 34), (8, 27), (10, 19), (12, 11), (14, 4), (16, 0), (42, 6), (44, 18), (46, 34)],
        False: [(0, 26), (8, 21), (10, 15), (12, 9), (14, 4), (16, 0), (42, 5), (44, 17), (46, 26)]}
EYES = [(0, 'open'), (4, 'shut'), (6, 'open'), (20, 'shut'), (24, 'half'), (26, 'open'), (40, 'glad'), (44, 'open')]
LOOK = [(0, (1, 0)), (8, (0, 0)), (16, (-1, 1)), (22, (0, 0)), (28, (1, 1)), (36, (1, 1)), (44, (1, 0))]
CLAW = [(0, 'rest'), (22, 'lift'), (24, 'up'), (28, 'over'), (30, 'reach'), (32, 'grip'), (34, 'carry'), (36, 'high'),
        (38, 'down'), (40, 'free'), (42, 'rest')]
# the big claw's joints from the creature's middle and its shell's top: elbow, wrist, the claw's angle, how far it opens
JOINTS = {
    True: {'rest': ((17.5, 24), (15, 28), 98, 14), 'lift': ((23, 19), (22, 12), 84, 22), 'up': ((23, 13), (22, 3), 80, 34),
           'over': ((22, 11), (25, 5), -48, 30), 'reach': ((20, 10), (22, 12), -90, 30), 'grip': ((20, 10), (22, 12), -90, 12),
           'carry': ((20, 7), (22, 6), -88, 12), 'high': ((20, 3), (21, 0), -90, 12),
           'down': ((19, 16), (20, 21), -90, 12), 'free': ((20, 12), (21, 14), -88, 30)},
    False: {'rest': ((21, 18), (20, 23), 92, 14), 'lift': ((24, 14), (27, 14), 84, 14), 'up': ((25, 11), (31.5, 8), 88, 14),
            'over': ((21, 12), (21, 6), -34, 30), 'reach': ((20, 7), (23, 5), -90, 30), 'grip': ((20, 7), (23, 5), -90, 12),
            'carry': ((19, 8), (19, 4), -74, 12), 'high': ((18, 8), (16, 4), -60, 12),
            'down': ((19, 8), (21, 13), -90, 12), 'free': ((19, 7), (21, 6), -88, 30)}}
HELD = ('grip', 'carry', 'high', 'down')


# ---- solid parts: a limb is a chain of balls, each pixel lit by the ball it is deepest in

def limb(pts, per=8):
    """Samples (x, y, r) along points (x, y, r)."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(per):
            t = i / per
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1, 2)))
    return out + [tuple(map(float, pts[-1]))]


def solid(balls, ramp, base=4.2, outline=True, pale=None):
    """{(x, y): colour} of a limb; light from the upper left, with a dark line round it.
    pale(i): how far sample i, 0 to 1 along the limb, goes towards cream."""
    out, n = {}, len(balls)
    x0, x1 = math.floor(min(b[0] - b[2] for b in balls)) - 1, math.ceil(max(b[0] + b[2] for b in balls)) + 1
    y0, y1 = math.floor(min(b[1] - b[2] for b in balls)) - 1, math.ceil(max(b[1] + b[2] for b in balls)) + 1
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            deep, i = max((1 - math.hypot(x - a, y - b) / r if math.hypot(x - a, y - b) < r else r - math.hypot(x - a, y - b), j)
                          for j, (a, b, r) in enumerate(balls))
            if deep <= 0:
                if outline and deep > -0.9:
                    out[(x, y)] = ot(ramp, 0.6)
                continue
            a, b, r = balls[i]
            nx, ny = (x - a) / r, (y - b) / r
            step = base + 3.4 * max(-0.9, -0.5 * nx - 0.75 * ny + 0.25 * math.sqrt(max(0, 1 - nx * nx - ny * ny)))
            c = ot(ramp, round(max(1, min(9.5, step)) * 2) / 2)
            if pale:
                c = mix(c, CREAM, pale(i / max(1, n - 1)))
            out[(x, y)] = c
    return out


def claw(wx, wy, angle, gap, size, flip=1):
    """A claw from its wrist: a round palm, a fixed finger and a moving one that opens by `gap` degrees.
    flip: -1 puts the moving finger on the other side."""
    def at(u, v, turn=0.0, pivot=(0, 0)):
        t = math.radians(turn)
        du, dv = u - pivot[0], v - pivot[1]
        u, v = pivot[0] + du * math.cos(t) + dv * math.sin(t), pivot[1] - du * math.sin(t) + dv * math.cos(t)
        a = math.radians(angle)
        u, v = u * size, v * size * flip
        return wx + u * math.cos(a) + v * math.sin(a), wy - u * math.sin(a) + v * math.cos(a)

    def chain(pts, turn=0.0, pivot=(0, 0)):
        return limb([(*at(u, v, turn, pivot), r * size) for u, v, r in pts])
    tip = lambda i: 0.0 if i < 0.7 else 0.5    # noqa: E731
    palm = solid(chain([(0, 0, 2.4), (3.5, 0.2, 4.2), (7, 0.5, 4.7)]), 'ot_harbour_claw')
    fixed = solid(chain([(7, 3.2, 2.6), (11, 4.9, 2.1), (15, 4.4, 1.5), (18, 2.0, 0.9)]), 'ot_harbour_claw', 3.8, pale=tip)
    moving = solid(chain([(7, -2.4, 2.9), (11, -4.4, 2.5), (15.4, -3.8, 1.8), (18.6, -0.8, 0.9)], gap, (7, -2)), 'ot_harbour_claw', 4.8, pale=tip)
    px = {}
    for part in (fixed, moving, palm):
        edge = ot('ot_harbour_claw', 0.6)
        for q, c in part.items():
            if c == edge and px.get(q, edge) != edge:
                continue        # the joint has no line across it
            px[q] = c
    bx, by = at(5.0, -0.6)
    for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):   # a wart on its back
        q = (math.floor(bx) + i, math.floor(by) + j)
        if q in px:
            px[q] = ot('ot_harbour_claw', 8.6 - 2 * (i + j))
    return px


# ---- the creature, drawn round (0, 0) = the middle of the top of its shell

BARNACLES = [(-3, 5, 3), (4, 2, 2), (-13, 13, 3), (13, 13, 3), (2, 10, 2), (-2, 14, 3)]
WEED = [(-12, 19, 4), (-9, 20, 6), (-8, 21, 4), (-1, 21, 4), (0, 21, 7), (5, 21, 4), (9, 20, 6), (10, 20, 4), (15, 18, 5)]


def rim(u):
    """The row of the shell's front edge at u: lowest in the middle, with knobs along it."""
    return 21.5 - 5.0 * (abs(u) / 18.5) ** 2.2 + 0.7 * math.cos(u * 1.45)


@functools.lru_cache(maxsize=None)
def shell(flat):
    out = {}
    for y in range(0, 26):
        for x in range(-21, 22):
            a, b = abs(x) / 18.8, (17.5 - flat - y) / (17.8 - flat)
            if b > 0 and a ** 1.75 + b ** 1.9 > 1 or a > 1 or y > rim(x) - flat:
                continue
            nx, ny = x / 18.8, -max(0, b)
            nz = math.sqrt(max(0.0, 1 - min(1, nx * nx + ny * ny)))
            lit = -0.5 * nx - 0.55 * ny + 0.45 * nz
            # broad plates that run over the hill, and low bumps
            lump = ok.noise(math.floor((x + 40) / 4), math.floor((y + 2 * (x % 8 < 4)) / 4), 9) - 0.5
            step = 2.2 + 3.2 * max(0, lit) + 0.9 * lump
            edge = rim(x) - flat - y
            if edge < 1:
                step = 2.0
            elif edge < 2.6:
                step += 2.6                                  # the rolled front edge catches the light
            elif edge < 3.6:
                step -= 1.1
            if a ** 1.75 + max(0, b) ** 1.9 > 0.9 and b > 0.1:
                step += 1.6 if x < 8 else 0.9
            out[(x, y)] = ot('ot_harbour_shell', round(max(0.8, min(9, step)) * 2) / 2)
    for x, y, d in BARNACLES:       # little pale cones with a dark mouth
        y = round(y * (1 - flat / 18))
        rows = ['.ab.', 'abdc', 'abcc'] if d == 3 else ['ab', 'bc']
        out.update(ok.sprite(rows, {'a': '#F4E0C0', 'b': '#C8A890', 'c': '#84586C', 'd': '#3C1C34'}, x - 1, y - 1))
    for rows, x, y in ((['.ab.', 'abca', 'ccca'], 6, 3), (['ab', 'ca'], -9, 6)):      # small shells that live on it
        out.update(ok.sprite(rows, {'a': '#E8A890', 'b': '#FFE4C4', 'c': '#A85C68'}, x, y - flat // 4))
    return out


@functools.lru_cache(maxsize=None)
def underside():
    """Below the shell: a dark face with mouth plates, the pale belly, and the tops of the legs."""
    out = {}
    for s in (-1, 1):
        for leg in ([(s * 9, 22, 2.6), (s * 15, 23, 2.2), (s * 17.5, 30, 1.8), (s * 17.5, 40, 1.4)],
                    [(s * 7, 25, 2.6), (s * 13, 28, 2.2), (s * 15, 36, 1.8)]):
            out.update(solid(limb(leg), 'ot_harbour_claw', 2.4))
    for y in range(17, 44):
        half = 12.5 - 0.22 * max(0, y - 22)
        for x in range(-13, 14):
            if abs(x) <= half:
                step = 2.6 - 1.4 * (abs(x) / half) ** 2 + (0.9 if y > 27 and y % 4 else 0)
                out[(x, y)] = ot('ot_harbour_shell', round(step * 2) / 2)
    out.update(ok.sprite(['.aa.aa.', 'abb.bba', 'abb.bba', '.bb.bb.', '..c.c..'],
                         {'a': ot('ot_harbour_claw', 6), 'b': ot('ot_harbour_claw', 4.4), 'c': ot('ot_harbour_claw', 3)}, -3, 24))
    return out


def weed(sway):
    out = {}
    for i, (x, y, n) in enumerate(WEED):
        for j in range(n):
            lean = sway if j >= n - 2 else 0
            out[(x + lean, y + j)] = ot('ot_leaf', 7.0 - 2.4 * j / n - (i % 2))
    return out


EYE = {
    'open': ['.ooaao.', 'oahhaao', 'ahhaaao', 'aahaaaa', 'aaaaaao', 'oaaaaoo', '.ooooo.'],
    'lid':  ['.lllll.', 'lmmmlll', 'lmmllll', 'lllllll', 'lllllld', 'llllldd', '.ddddd.'],
}


def eye(state, look):
    """An eye's 7 x 7 pixels round (0, 0)."""
    ink = {'o': AMBER_LOW, 'a': AMBER, 'h': AMBER_HI, 'l': ot('ot_harbour_claw', 5), 'm': ot('ot_harbour_claw', 7),
           'd': ot('ot_harbour_claw', 2.6)}
    opened, lid = (ok.sprite(EYE[name], ink, -3, -3) for name in ('open', 'lid'))
    if state in ('open', 'half'):
        px = dict(opened)
        for i, j in ((0, -1), (1, -1), (0, 0), (1, 0), (0, 1), (1, 1)):
            px[(look[0] + i, look[1] + j)] = PUPIL
        px[(look[0], look[1] - 1)] = AMBER_HI if state == 'open' else PUPIL
        if state == 'half':
            px.update({q: c for q, c in lid.items() if q[1] < -1})
            px.update({(i, -1): PUPIL for i in range(-3, 4)})
        return px
    px = dict(lid)
    bow = (1, 0, -1, -1, -1, 0, 1) if state == 'glad' else (0, 1, 1, 1, 1, 1, 0)
    px.update({(i - 3, j + (state == 'glad')): PUPIL for i, j in enumerate(bow)})
    return px


def stalk_top(pl, sunk):
    """Where the eyes' middles are, from the shell's top: they stand up further as it sinks."""
    full = SINK[pl.art][0][1]
    return 5 - round((5 + full - (pl.sea - pl.top) + 5) * ease(sunk / (0.7 * full)))


@functools.lru_cache(maxsize=None)
def creature(art, k):
    """The creature at (even) frame k without its big claw, on the panel: (pixels, eyes' middles, glowing pixels)."""
    pl = PLACES[art]
    sunk = held(k, SINK[art])
    ox, oy = pl.mx, pl.top + sunk
    sway = held(k, [(0, 0), (12, -1), (18, 0), (24, 1), (34, 0), (38, -1), (44, 0)])
    flat = pl.flat
    px = {(x, y - flat): c for (x, y), c in underside().items()}
    px.update(shell(pl.flat))
    px.update({(x, y - flat): c for (x, y), c in weed(sway).items()})
    # the small claw, folded in front, gives a little lift when it is pleased
    up = held(k, [(0, 0), (22, 1), (28, 0), (40, 3), (42, 0)])
    px.update(solid(limb([(-12, 23 - flat, 2.2), (-16.5, 25 - up - flat, 2.2), (-16, 28 - up - flat, 2.0)]), 'ot_harbour_claw'))
    px.update(claw(-16, 28 - up - flat, 92 + 4 * up, 16 + 5 * up, 0.74, -1))
    top, glow, mids = stalk_top(pl, sunk), set(), []
    for cx in (-9, 8):      # the stalks: short when it stands, long when it peers over the water
        for y in range(top + 4, (9 if not sunk else 14) - flat // 4):
            for i, step in ((-2, 1), (-1, 6), (0, 5), (1, 3.4), (2, 1)):
                px[(cx + i, y)] = ot('ot_harbour_claw', step)
    for s in (-1, 1):
        cx, cy = (-9, top) if s < 0 else (8, top)
        ball = eye(held(k, EYES), held(k, LOOK))
        for i in range(-4, 5):
            for j in range(-4, 5):
                if math.hypot(i, j) < 4.4 and (i, j) not in ball:
                    px[(cx + i, cy + j)] = ot('ot_harbour_claw', 0.8)
        for (i, j), c in ball.items():
            px[(cx + i, cy + j)] = c
            if c in (AMBER, AMBER_LOW, AMBER_HI):
                glow.add((cx + i + ox, cy + j + oy))
        mids.append((cx + ox, cy + oy))
    return {(x + ox, y + oy): c for (x, y), c in px.items()}, mids, glow


@functools.lru_cache(maxsize=None)
def big_claw(art, k):
    """The big claw and its arm on the panel, and where the boat's keel is when it is held."""
    pl, pose = PLACES[art], held(k, CLAW)
    (ex, ey), (wx, wy), angle, gap = JOINTS[art][pose]
    ox, oy = pl.mx, pl.top + held(k, SINK[art])
    px = solid(limb([(ox + 12, oy + 22 - pl.flat, 2.8), (ox + ex, oy + ey, 2.7), (ox + wx, oy + wy, 2.4)]), 'ot_harbour_claw')
    px.update(claw(ox + wx, oy + wy, angle, gap, 1.0))
    if not art:     # its dark outline stops at the calm ground beside the clock
        px = {q: c for q, c in px.items() if not ok.near_calm(*q)}
    a = math.radians(angle)
    return px, (math.floor(ox + wx + 17 * math.cos(a) + 0.5), math.floor(oy + wy - 17 * math.sin(a) + 0.5) + 3)


# ---- the boat, the town, the water

BOAT = ['...m.....', '...m.....', '..ccc....', '..cwc...r', 'rrrrrrrrr', '.hrrrrrh.', '..hhhhh..']


def boat(f, x, y, tilt=0, rows=BOAT):
    """A small fishing boat, the row of its keel at y and its middle at x."""
    ink = {'m': '#B49C80', 'c': CABIN, 'w': LANTERN, 'r': HULL, 'h': HULL_LOW}
    for (i, j), c in ok.sprite(rows, ink, -4, -6).items():
        ok.lay(f, {(x + i, y + j + (tilt if i > 1 else -tilt if i < -1 else 0)): c})


def boat_at(k, pl):
    """(x, y, tilt) of the boat at (even) frame k, when no claw has it."""
    (xa, ya), (xb, yb) = pl.home, pl.out
    if 38 <= k < 48:
        return xa, ya, 0
    u = ease(k / 12)
    bob = held(k, [(0, 0), (8, -1), (12, 1), (16, -1), (20, 0), (24, 1), (28, 0)])
    tilt = held(k, [(0, 0), (10, -1), (14, 1), (18, 0)])
    return round(xa + (xb - xa) * u), round(ya + (yb - ya) * u) + bob, tilt


# houses: left, right, the eaves' height above the quay, roof, windows as (x, height)
HOUSES = [(0, 2, 6, 'flat', []), (10, 15, 6, 'gable', [(12, 5)]), (16, 25, 5, 'round', [(17, 4), (20, 4), (23, 4)]),
          (26, 30, 7, 'gable', [(27, 6)]), (31, 37, 4, 'flat', [(32, 4), (35, 4)])]


def window(f, x, y):
    """A small round-topped window, two wide."""
    ok.lay(f, {(x, y): WINDOW_LOW, (x + 1, y): WINDOW_LOW, (x, y + 1): WINDOW, (x + 1, y + 1): WINDOW,
               (x, y + 2): WINDOW, (x + 1, y + 2): WINDOW})


def town(pl):
    """The quay and all that stands on it, as pixels to lay over the bay."""
    f, q = {}, pl.quay
    wall, roof, edge = ot('ot_harbour_town', 2.2), ot('ot_harbour_town', 1.2), ot('ot_harbour_town', 5.6)
    for a, b, high, kind, lights in HOUSES:
        ok.lay(f, ok.rect(a, q - high, b, q - 1, wall))
        mid, half = (a + b) / 2, (b - a) / 2 + 1
        for x in range(a - (kind == 'gable'), b + 1 + (kind == 'gable')):
            up = {'flat': 1, 'gable': math.floor(half - abs(x - mid) + 0.5) + 0, 'round': round(2.6 * math.sqrt(max(0, 1 - ((x - mid) / (half + 0.4)) ** 2)))}[kind]
            for j in range(up):
                ok.lay(f, {(x, q - high - 1 - j): edge if j == up - 1 else roof})
        for x, h in lights:
            window(f, x, q - h)
    ok.lay(f, ok.rect(29, q - 13, 30, q - 10, roof), {(29, q - 13): edge, (30, q - 13): edge})     # a chimney
    # the clock tower, with a plain lit dial
    high = 17 if pl.art else 16
    ok.lay(f, ok.rect(3, q - high + 4, 8, q - 1, wall))
    for j in range(6):
        half = j // 2 + 1
        ok.lay(f, {(x, q - high - 2 + j): edge if x == 6 - half else roof for x in range(6 - half, 6 + half)})
    for i in range(4):
        for j in range(4):      # round, with half-lit corners: without them it would be a cross
            ok.lay(f, {(4 + i, q - high + 6 + j): '#5E5C50' if i in (0, 3) and j in (0, 3) else '#FFE8B0'})
    window(f, 5, q - 6)
    # the crane at the quay's end, its jib up at a slant
    for x, y in ok.line(41, q - 1, 41, q - 6) + ok.line(42, q - 1, 42, q - 6):
        ok.lay(f, {(x, y): wall})
    ok.lay(f, ok.rect(39, q - 9, 43, q - 6, roof), ok.rect(39, q - 9, 43, q - 9, edge))
    window(f, 42, q - 8)
    for i, (x, y) in enumerate(ok.line(43, q - 9, 48, q - 16 if pl.art else q - 14)):
        ok.lay(f, {(x, y): ot('ot_harbour_town', 7), (x + 1, y): roof})
    # the quay's wall
    for y in range(q, q + 3):
        for x in range(0, 46):
            ok.lay(f, {(x, y): ot('ot_harbour_town', 5.0 if y == q else 2.6 if (x + 3 * (y - q)) % 7 else 1.6)})
    return f


def rock(pl):
    """The lighthouse on its rock, across the harbour's mouth."""
    f, q = {}, pl.quay
    for x in range(57, 64):
        for y in range(q + 1 - round(1.6 * math.sin((x - 56.5) / 4.6)), q + 5):
            ok.lay(f, {(x, y): ot('ot_harbour_town', 3.4 if (x + y) % 5 else 2.0)})
    for j in range(13):
        half = 1 if j < 9 else 2
        for x in range(60 - half, 61 + half):
            band = (j // 3) % 2
            c = mix(CREAM, '#1A3440', 0.5 + 0.12 * (x > 60)) if band else ot('ot_harbour_shell', 4.4 - (x > 60))
            ok.lay(f, {(x, q - 12 + j): c})
    ok.lay(f, ok.rect(59, q - 15, 61, q - 13, LANTERN), ok.rect(58, q - 12, 62, q - 12, ot('ot_harbour_town', 5)),
           ok.rect(59, q - 16, 61, q - 16, ot('ot_harbour_town', 3)), {(60, q - 17): ot('ot_harbour_town', 3)})
    return f


FERRY = ['......ff........', '......fg........', '..cccccccccc....', '..cwcwcwcwcd....', '.cccccccccccd...',
         'cwwcwwcwwcwwcd..', 'bbbbbbbbbbbbbbbb', '.kbbbbbbbbbbbbk.', '..kkkkkkkkkkkk..']
TUG = ['....ff...', '.cc.fg...', 'ccccfg...', 'cwwcccd..', 'bbbbbbbbb', 'kbbbbbbbk', '.kkkkkkk.']


def moored(f, k):
    ink = {'f': '#C0503C', 'g': '#7C2C34', 'c': '#B8C4B8', 'd': '#6C8488', 'w': WINDOW, 'b': '#2C5868', 'k': '#143440'}
    ok.lay(f, ok.sprite(FERRY, ink, 9, 53 + held(k, [(0, 0), (12, 1), (26, 0), (36, 1), (44, 0)])))
    ink.update(b='#3C6C4C', k='#1C3C34', f='#C89848', g='#80582C')
    ok.lay(f, ok.sprite(TUG, ink, 30, 55 + held(k, [(0, 0), (16, 1), (30, 0), (38, 1), (46, 0)])))


def water(pl, k):
    """The bay behind the town and the harbour before it, with a slow swell in close tones."""
    f = {}
    for y in range(pl.sea, N):
        t = (y - pl.sea) / (N - pl.sea)
        for x in range(N):
            s = ok.dash(x + 5 * math.sin(y * 2.1), k, FRAMES, 16, 0.45, 1, ok.noise(y, 1, 4), 3.0)
            f[(x, y)] = ot('ot_harbour_sea', round((3.4 - 1.3 * t + 0.9 * s) * 4) / 4)
    return f


def reflect(f, x, y0, y1, colour, share, k, wide=1):
    """A light's broken path on the water."""
    for y in range(y0, min(N, y1 + 1)):
        fade = 1 - (y - y0) / (y1 - y0 + 1)
        dx = round(0.8 * math.sin(y * 1.9 + 2 * math.pi * held(k, [(i, i) for i in range(0, FRAMES, 4)]) / FRAMES))
        for i in range(-wide, wide + 1):
            if (y + i) % 3 or not i:
                glaze(f, (x + dx + i, y), colour, share * fade * (1 if not i else 0.5))


# ---- the searchlights and the mist

# each beam's angle: (from, to), then the frames it swings on to the creature and away again
SWING = {True: ((-66, -44), (-142, -112)), False: ((-99, -27), (-58, -146))}


def calm_air(x, y):
    """How much of a beam shows on the face: it melts away well before the clock, on every side, so that the calm
    ground has no edge. It may stand taller in the side columns."""
    side = ease((9 - x) / 7) if x < 32 else ease((x - 55) / 7)
    return 0.0 if ok.near_calm(x, y) else max(ease((y - 26) / 13), side * ease((y + 2) / 34))


def beams(art, k):
    """{pixel: strength}, in three steps, of both beams in the air."""
    pl, out = PLACES[art], {}
    u = ease((k - 8) / 14) - ease((k - 32) / 14)
    for i, ((x0, y0), (a, b)) in enumerate(zip(pl.lamps, SWING[art])):
        ang = math.radians(a + (b - a) * u)
        c, s = math.cos(ang), math.sin(ang)
        length = (110, 96)[i] if art else 80
        for y in range(pl.quay):
            for x in range(N):
                d, v = (x - x0) * c + (y - y0) * s, abs((y - y0) * c - (x - x0) * s)
                if 0 <= d < length and v < 14:
                    half = (1.0 + 0.12 * d) if art else (1.0 + 0.1 * d)
                    g = math.ceil(3 * max(0.0, min(1.0, 0.5 + (half - v) / 3.6)) - 0.3) / 3 * (1 - d / length)
                    if not art:
                        g *= calm_air(x, y)
                    if g > 0:
                        out[(x, y)] = max(out.get((x, y), 0), g)
    return out


def mist(f, pl, k):
    for y in range(pl.sea - 7, pl.sea + 6):
        band = 1 - abs(y - pl.sea + 0.5) / 7.0
        if not pl.art and y < 30:
            continue
        for x in range(N):
            a = 2 * math.pi * (x / 32 - k / FRAMES)
            b = 2 * math.pi * (x / 21.33 + k / FRAMES)
            g = 0.5 + 0.28 * math.sin(a + y * 0.5) + 0.22 * math.sin(b - y * 0.7)
            glaze(f, (x, y), '#5C9494', 0.6 * max(0, band) * g)


PLACES = {art: Place(art) for art in (False, True)}


def sky(pl):
    f = ok.ground(SKY)
    ok.stars(f, 20 if pl.art else 16, seed=5, box=(0, 0, 63, 38), apart=6,
             avoid=lambda x, y: not pl.art and 8 <= x <= 56 and y < 30, colours=('#D8F4F0', '#A8D8DC', '#FFE9C4'))
    return f


SKIES = {art: sky(p) for art, p in PLACES.items()}
TOWNS = {art: town(p) for art, p in PLACES.items()}
ROCKS = {art: rock(p) for art, p in PLACES.items()}


def drips(pl, k):
    """Sea water that runs off the shell's edge as it rises, in drops two pixels long."""
    out = {}
    if 8 <= k < 24:
        for i, u in enumerate((-17, -11, -5, 4, 12, 18)):
            j = (k - 8) // 2 + i % 3
            out.update({(pl.mx + u, pl.top + held(k, SINK[pl.art]) + 22 + (j * 3) % 9 + m): '#8CC8C4' for m in (0, 1)})
    return out


def frame(k, art):
    pl, f, e = PLACES[art], dict(SKIES[art]), k // 2 * 2
    air = beams(art, k)
    for q, g in air.items():
        shine(f, q, BEAM, 0.42 * g, 0.75)
    f.update(water(pl, k))
    body, mids, glow = creature(art, e)
    pose = held(e, CLAW)
    arm, grip = big_claw(art, e)
    sunk = held(e, SINK[art])
    lit = held(e, [(0, 0), (12, 1), (18, 2), (22, 3), (40, 2), (44, 1), (46, 0)]) / 3

    def light(q, c):
        """The creature's colours: dim at night, and full where the beams are on it."""
        if q in glow:
            return c
        g, haze = 0.64 + 0.18 * lit + 0.8 * lit * air.get(q, 0), 0.09 * lit * air.get(q, 0)
        return ok.hexc([min(255, v * g) * (1 - haze) + w * haze for v, w in zip(ok.rgb(c), ok.rgb(BEAM))])

    def line(x):
        return pl.sea + 1 + (1 if math.sin(x * 0.7 + 2 * math.pi * e / 24) > 0.4 else 0)
    wet = {q: c for q, c in body.items() if q[1] < line(q[0])}
    ok.lay(f, {q: light(q, c) for q, c in wet.items()})
    low = pose in ('rest', 'lift')
    ok.lay(f, {q: light(q, c) for q, c in arm.items() if q[1] < line(q[0]) or not low})
    ok.lay(f, {q: c for q, c in drips(pl, e).items() if q[1] < pl.sea})
    for x in range(N):      # the sea breaks softly round it
        if (x, line(x) - 1) in wet:
            glaze(f, (x, line(x)), '#A4DCD0', 0.5)
    shut = held(e, EYES) in ('shut', 'glad')
    for x, y in mids:
        if not shut:
            for j in range(-9, 10):
                for i in range(-9, 10):
                    d = math.hypot(i, j)
                    if 3.6 < d < 9 and y + j < pl.sea and (art or y + j >= 29):
                        shine(f, (x + i, y + j), AMBER, 0.3 * (1 - d / 9) * (1 if art else ease((y + j - 27) / 6)), 0.5)
            reflect(f, x, pl.sea + 1, pl.sea + 7, AMBER, 0.75 if sunk > 15 else 0.4, k)
    mist(f, pl, k)
    held_boat = pose in HELD
    bx, by, tilt = boat_at(e, pl)
    if not held_boat and by < 56:
        boat(f, bx, by, tilt)
    f.update(TOWNS[art])
    for (x, y) in pl.lamps:
        ok.lay(f, ok.sprite(['.ab', 'aac', '.d.'], {'a': '#8CA8A8', 'b': '#E8FFF4', 'c': '#E8FFF4', 'd': '#305460'}, x - 1, y - 1))
    for x in (5, 21, 28, 41):
        reflect(f, x, pl.quay + 3, 63, WINDOW, 0.5, k)
    reflect(f, 60, pl.quay + 5, 63, LANTERN, 0.5, k)
    moored(f, k)
    if not held_boat and by >= 56:
        boat(f, bx, by, tilt)
    if held_boat:
        boat(f, *(pl.home if pose == 'down' else grip))
    if not low:     # it reaches through the harbour's mouth, past the end of the quay
        ok.lay(f, {q: light(q, c) for q, c in arm.items() if q[0] >= 45})
    if held_boat:   # the claw has it by the cabin, so the hull hangs in full view
        boat(f, *(pl.home if pose == 'down' else grip), rows=['.' * 9] * 4 + BOAT[4:])
    f.update(ROCKS[art])
    return f


if __name__ == '__main__':
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(AMBER, AMBER_LOW, AMBER_HI, PUPIL, WINDOW, HULL, HULL_LOW, CABIN, LANTERN))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 10, 18, 24, 30, 36, 38, 40), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 24, 36))
    ok.finish(problems, code)
