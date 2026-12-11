"""heist-vault: The Vault Job, a picture of Film I: After Dark.

A bank vault at night, head on. A huge round steel door stands in the back wall under
the clock: a thick frame ring set with bolts, the door in it with four spoke handles and
a big combination dial, hinged on its left; the polished black floor cuts across its
foot and mirrors it. Walls of safe-deposit boxes run back to it on both sides, in shadow.
Red laser beams slant down from emitters on the side walls and cross in front of the
door, below its dial, each ending in a hot spot on the floor.

Over the loop the beams sweep (each turns on its emitter, its spot sliding over the
floor) while the dial turns click by click, right, back left, right again. When it lands
the beams stutter out, the spokes turn in the dark, and the door swings out on its hinge:
its thick edge shows the round ends of its bolts, and gold light pours through the gap,
off gold bars stacked inside, over the floor and the deposit boxes on the right. The door
eases shut, the dial spins back, and the beams stutter on again at the seam.

The face keeps the wall behind the clock dark and still. The art version steps closer, so
the top of the door fills the clock's space, with two ceiling lights over it and a second
pair of beams sweeping the ceiling: the dial sits in the middle of the net.

Framing holds what differs between the two. The room is worked out with film_kit.Camera
(one unit is a pixel at the back wall); the door is seen from further off (its door_d), so
as it swings it opens a gap instead of looming over its own frame.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, N, mix  # noqa: E402

SLUG = 'heist-vault'
FRAMES = 20
SPEED = 190
META = {"title": "The Vault Job", "category": "creative",
        "description": "Red laser beams sweep a dark bank vault while the dial clicks round and the round steel door "
                       "swings open on gold. #heist #vault #pixelart"}

# ---- the loop: what each frame shows

# the lasers: on, a stutter at each end of the dark
BEAM = [1] * 10 + [.5] + [0] * 8 + [.5]
# the dial, in clicks: four right, three left, two right, and back as the door shuts
DIAL = [0, 1, 2, 3, 4, 3, 2, 1, 2] + [3] * 9 + [2, 1]
# the spoke handles, turned to unlock
SPIN = [0] * 10 + [.3] + [1] * 8 + [.3]
# the door
OPEN = [0] * 12 + [.4, .8, 1, 1, 1, .8, .4, 0]
CLICK = math.radians(45)
SPIN_ANGLE = math.radians(40)
THETA = math.radians(52)      # how far the door opens

NEON = fk.NEON['red']
RED = fk.GLOW['red']
GOLD = '#D88E1C'
DOWNLIGHT = '#26303E'         # the ceiling lights' cool tint
DIST = 50.0                   # the eye's distance from the back wall


class Framing:
    """Where things stand on the panel: the door's centre (cx, cy), its radius and its frame
    ring's, the dial's, the side walls, the floor's first row, the ceiling's last (or None),
    and the beams: (emitter, where its end sweeps from and to), right-hand ones mirrored."""

    def __init__(self, cy, r_door, r_ring, r_dial, wall, floor, ceiling, beams):
        self.cx, self.cy = 32.5, cy
        self.r, self.ring, self.dial = r_door, r_ring, r_dial
        self.wall_l, self.wall_r = wall, 65 - wall
        self.floor, self.ceiling = floor, ceiling
        self.beams = beams
        self.eye = float(floor - cy)                       # the eye's height over the floor
        self.cam = fk.Camera((self.cx, self.eye, DIST), (self.cx, cy), DIST)
        self.thick = r_door * 0.28                         # the door's thickness
        self.hinge = self.cx - r_door                      # it turns about its left edge
        self.door_d = r_door * 11

    def polar(self, x, y):
        a, s = x + 0.5 - self.cx, y + 0.5 - self.cy
        return math.hypot(a, s), math.atan2(s, a)


# a beam: emitter (x, y), its end's row, its end's column at either limit of the sweep, and
# its phase; each also has a mirror image, half a loop behind
FACE = Framing(45.5, 15.4, 18.9, 6.4, 11.0, 57, None,
               [((1.0, 41.5), 61, 42.0, 57.0, 0.10), ((3.0, 51.5), 61, 17.0, 30.0, 0.35)])
ART = Framing(34.5, 19.4, 23.4, 8.0, 8.0, 56, 5,
              [((1.0, 41.5), 60, 42.0, 57.0, 0.10), ((2.0, 51.0), 60, 15.0, 27.0, 0.35),
               ((1.0, 27.5), 5, 42.0, 57.0, 0.22)])


# ---- the room

BOX_H, BOX_Z = 5.5, 5.5       # a deposit box's height, and its width along the wall


def surface(g, x, y):
    """What the eye sees through pixel (x, y): (name, u, w), its place on that surface."""
    px, py = x + 0.5, y + 0.5
    top = 1e9 if g.ceiling is None else g.floor - g.ceiling
    X, Y = px, g.floor - py
    if g.wall_l <= px <= g.wall_r and 0 <= Y <= top:
        return 'back', X, Y
    if not g.wall_l <= px <= g.wall_r:
        p = g.cam.on(px, py, 'x', g.wall_l if px < g.wall_l else g.wall_r)
        if p and 0 <= p[1] <= top:
            return ('left' if px < g.wall_l else 'right'), p[1], p[2]
    p = g.cam.on(px, py, 'y', 0.0 if py > g.cy else top)
    return ('floor' if py > g.cy else 'ceiling'), p[0], p[2]


def room(v, g):
    """The back wall (the backdrop), the walls of deposit boxes, the floor and, on the art
    version, the ceiling. Returns {pixel: surface}."""
    where = {(x, y): surface(g, x, y) for y in range(N) for x in range(N)}
    box = {p: (s[0], int(s[1] // BOX_H), int(s[2] // BOX_Z)) for p, s in where.items() if s[0] in ('left', 'right')}
    boxes = {}
    for (x, y), s in where.items():
        if s[0] == 'back':
            v.back.put(x, y, M('iron', 1.6, 1.0))
        elif s[0] == 'floor':
            v.base.put(x, y, M('asphalt', 1.0, 1.0))
        elif s[0] == 'ceiling':
            v.base.put(x, y, M('iron', 1.1, 1.0))
        else:
            c = box[(x, y)]
            inward = 1 if s[0] == 'left' else -1
            if any(box.get(q, c) != c for q in ((x, y + 1), (x + inward, y))):
                v.base.put(x, y, M('iron', 0.9, 0.7))           # the gap between two boxes
            else:
                v.base.put(x, y, M('chrome', 1.8, 0.9))
                boxes.setdefault(c, []).append((x, y))
    for px in boxes.values():                                  # a handle on each door
        xs, ys = sorted({x for x, _ in px}), sorted({y for _, y in px})
        at = (xs[len(xs) // 2], ys[len(ys) // 2])
        if len(xs) > 1 and len(ys) > 2 and at in px:
            v.base.put(*at, M('chrome', 2.9, 0.9))
    return where


# ---- the door, its frame ring and what is behind it

def lit(ang):
    """How squarely a bevel at angle ang (0 right, pi/2 down) faces the upper left: -1..1."""
    return math.cos(ang + 0.75 * math.pi)


BOLTS = 16


def bolt_pixels(g):
    """The frame's bolt heads: the pixel nearest each of their places round the ring."""
    r = (g.r + g.ring) / 2 + 0.2
    return {(int(g.cx + r * math.cos(t)), int(g.cy + r * math.sin(t)))
            for t in (2 * math.pi * (i + 0.5) / BOLTS for i in range(BOLTS))}


def ring(g, x, y, bolts, open_):
    """The frame ring's material at (x, y), or None off it: a seam round the door, black
    until gold shows through it as the door opens, a smooth band set with bolts, a bright
    outer edge."""
    r, ang = g.polar(x, y)
    if r < g.r or r > g.ring or y >= g.floor:
        return None
    if r < g.r + 1.05:
        if open_ > 0 and math.cos(ang) > 0.35:
            return M('brass', 7.0, 0.5)
        return M('chrome', 0.4, 0.5)
    if (x, y) in bolts:
        return M('chrome', 7.0 + lit(ang), 1.0)
    if r > g.ring - 1.0:
        return M('chrome', 5.0 + 1.6 * lit(ang), 1.0)
    return M('chrome', 3.2 + 0.8 * lit(ang), 1.0)


def dial(g, a, s, clicks):
    """The combination dial at (a, s) from its centre: a chrome rim, a black face with
    white marks and a red zero that turn with it, a chrome knob."""
    r, ang = math.hypot(a, s), math.atan2(s, a)
    R = g.dial
    if r > R - 1.1:
        return M('chrome', 6.0 + 1.6 * lit(ang), 1.0)
    for i in range(8):
        t = -math.pi / 2 + i * math.pi / 4 + clicks * CLICK
        for rr in ((R - 1.9, R - 2.9) if i == 0 else (R - 1.9,)):
            if math.hypot(a - rr * math.cos(t), s - rr * math.sin(t)) < (0.75 if i == 0 else 0.56):
                return C(NEON[1]) if i == 0 else M('paper', 8.6 if i % 2 == 0 else 5.6, 1.0)
    if r < R * 0.4:
        return M('chrome', 7.0 + 2.0 * lit(ang), 1.0)
    return M('bakelite', 0.8, 1.0)


def face(g, a, s, clicks, spin):
    """The door's face at (a, s) from its centre (a right, s down, in pixels)."""
    r, ang = math.hypot(a, s), math.atan2(s, a)
    if r > g.r - 1.3:
        return M('chrome', 4.2 + 2.2 * lit(ang), 1.0)            # the rim
    if r < g.dial:
        return dial(g, a, s, clicks)
    ball = g.r * 0.72
    for i in range(4):                                            # the spokes: a bar out to a ball
        t = math.pi / 4 + i * math.pi / 2 + spin * SPIN_ANGLE
        along = a * math.cos(t) + s * math.sin(t)
        across = -a * math.sin(t) + s * math.cos(t)
        off = math.hypot(along - ball, across)
        if off < 1.55:
            return M('chrome', 8.2 if off < 0.8 else 6.0, 1.0)
        if 0 < along < ball and abs(across) < 0.95:
            return M('chrome', 5.6, 1.0)
        # their shadow on the door, down and to the right
        sa, ss = a - 1.0, s - 1.0
        along = sa * math.cos(t) + ss * math.sin(t)
        across = -sa * math.sin(t) + ss * math.cos(t)
        if 0 < along < ball + 1.2 and abs(across) < 0.95:
            return M('chrome', 1.4, 1.0)
    return M('chrome', 3.1 + 0.95 * math.cos(2 * (ang + 0.75 * math.pi)), 1.0)     # brushed: it shines in two wedges


def door_hit(g, x, y, theta):
    """Where the ray through pixel (x, y) meets the door turned theta on its hinge: ('face',
    a, s) or ('edge', angle, depth), or None; nothing under the floor."""
    D = g.door_d
    dx, dy = (x + 0.5 - g.cx) / D, -(y + 0.5 - g.cy) / D
    nx, nz = -math.sin(theta), math.cos(theta)           # the door's normal and its run, in X and Z
    ex, ez = math.cos(theta), math.sin(theta)

    def on(w):
        hx, hz = g.hinge - w * nx, -w * nz
        t = ((hx - g.cx) * nx + (hz - D) * nz) / (dx * nx - nz)
        X, Y, Z = g.cx + dx * t, g.eye + dy * t, D - t
        return (X - hx) * ex + (Z - hz) * ez - g.r, g.eye - Y, Y >= 0
    for i in range(25 if theta > 1e-3 else 1):
        w = g.thick * i / 24
        a, s, above = on(w)
        if above and math.hypot(a, s) <= g.r:
            return ('face', a, s) if i == 0 else ('edge', math.atan2(s, a), w)
    return None


def edge(g, ang, w):
    """The door's thick edge, which shows as it opens: steel, warm with the gold, with the
    round bright ends of the locking bolts every 30 degrees."""
    k = ((ang / math.radians(30) + 0.5) % 1.0 - 0.5) * math.radians(30) * g.r
    off = math.hypot(k, w - g.thick * 0.5)
    if off < 1.5:
        return M('chrome', 8.6 if off < 0.8 else 6.4, 1.0)
    return M('chrome', 4.6 - 2.4 * w / g.thick, 1.0)


BAR_W, BAR_H = 6, 3
GLINTS = {15: (0.48, 1), 16: (0.70, 2)}       # a bar flashing while the door stands open: frame, how far across, row


def bars(g):
    """The gold bars inside, stacked like bricks to about the dial's height: each a pale
    top and a gold front, a dark seam round it. {pixel: material}."""
    out = {}
    foot = int(g.cy + g.eye * 0.84)
    for y in range(int(g.cy) - 1, foot + 1):
        row, up = divmod(foot - y, BAR_H)
        for x in range(int(g.cx), N):
            col = (x + (row % 2) * BAR_W // 2) % BAR_W
            seam = up == 0 or col == 0
            out[(x, y)] = M('brass', 4.2 if seam else 10.0 if up == BAR_H - 1 else 7.4, 1.0)
    return out


def inside(g, x, y, stack):
    """What shows through the opening when the door is open: the tunnel through the wall,
    gold with the light, and the vault beyond."""
    r, ang = g.polar(x, y)
    if r > g.r * 0.9:
        return M('brass', 5.0 + 1.4 * math.cos(ang), 1.0)
    if (x, y) in stack:
        return stack[(x, y)]
    t = (y + 0.5 - (g.cy - g.r)) / (g.r + g.eye)
    return C(mix('#FFD27A', '#E08A2C', max(0.0, min(1.0, t * 1.3))))


def hinge_pixels(g):
    """The two knuckles of the hinge, on the frame's left."""
    out = {}
    x0 = int(g.cx - g.ring) - 1
    h = 5
    for y0 in (int(g.cy - g.r * 0.42) - h // 2, int(g.cy + g.r * 0.42) - h // 2):
        for j in range(h):
            for i in range(6):
                if j == 0:
                    st = 5.6
                elif j == h - 1:
                    st = 1.2
                else:
                    st = (1.4, 4.4, 5.8, 4.4, 3.4, 2.6)[i]
                out[(x0 + i, y0 + j)] = M('chrome', st, 1.0)
    return out


def door_map(g, open_, clicks, spin):
    """Every pixel of the door, its frame and its hinge. Returns ({pixel: material}, the
    pixels of the door's edge)."""
    theta = THETA * open_
    bolts, hinge, stack = bolt_pixels(g), hinge_pixels(g), bars(g)
    out, edges = {}, set()
    for y in range(int(g.cy - g.ring) - 1, N):
        for x in range(int(g.cx - g.ring) - 2, int(g.cx + g.ring) + 3):
            h = door_hit(g, x, y, theta)
            if (x, y) in hinge:
                m = hinge[(x, y)]
            elif h and h[0] == 'face':
                m = face(g, h[1], h[2], clicks, spin)
            elif h:
                m = edge(g, h[1], h[2])
                edges.add((x, y))
            elif y < g.floor and g.polar(x, y)[0] < g.r:
                m = inside(g, x, y, stack)
            else:
                m = ring(g, x, y, bolts, open_)
            if m is not None:
                out[(x, y)] = m
    return out, edges


# ---- the lasers

def all_beams(g):
    out = []
    for (ex, ey), row, lo, hi, ph in g.beams:
        out.append(((ex, ey), row, lo, hi, ph))
        out.append(((63 - ex, ey), row, 63 - lo, 63 - hi, ph + 0.5))     # its mirror, half a loop behind
    return out


def beam(b, k):
    """A beam's two ends in frame k: its emitter, and the spot it is sweeping."""
    (ex, ey), row, lo, hi, ph = b
    return (ex, ey), (lo + (hi - lo) * (0.5 - 0.5 * math.cos(2 * math.pi * (k / FRAMES + ph))), float(row))


def line(p0, p1):
    """A beam's pixels, one per column."""
    (x0, y0), (x1, y1) = sorted([p0, p1])
    x0, x1 = int(round(x0)), int(round(x1))
    return {(x, int(round(y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)))) for x in range(x0, x1 + 1)}


def lasers(g):
    """Each frame's beams: (their pixels, their spots, the red they throw per pixel)."""
    frames = []
    for k in range(FRAMES):
        core, spots, red = set(), set(), {}
        if BEAM[k] > 0:
            for b in all_beams(g):
                p0, p1 = beam(b, k)
                core |= line(p0, p1)
                spots.add((int(round(p1[0])), int(p1[1])))
            for (x, y) in core:
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        a = BEAM[k] * max(0.0, 1 - math.hypot(dx, dy) / 3.4) ** 1.5
                        if a > red.get((x + dx, y + dy), 0):
                            red[(x + dx, y + dy)] = a
        frames.append((core, spots, red))
    return frames


# ---- the picture

def composite(v, layers, k, p):
    """The colour at p in frame k: the topmost of the given anim frames, else the picture."""
    for fr in layers:
        if p in fr[k]:
            return fr[k][p]
    pl = v.base.get(*p) or v.back.get(*p)
    return v.colour(pl, p[0], p[1], k) if pl else '#000000'


def mirrored(v, g, where, layers, strength=0.5):
    """The polished floor's reflection of everything above it, frame by frame, fading with
    distance: a `light` layer."""
    out = []
    for k in range(FRAMES):
        f = {}
        for (x, y), s in where.items():
            if s[0] != 'floor':
                continue
            d = y - g.floor
            src = composite(v, layers, k, (x, g.floor - 1 - d))
            under = composite(v, [], k, (x, y))
            f[(x, y)] = mix(under, src, strength * max(0.0, 1 - d / 8.0) * (0.35 + 0.65 * fk.lum3(src)))
        out.append(f)
    return out


def gold(v, g, where, maps):
    """The gold light out of the gap: spill(x, y, k), 0..1. A wedge on the floor, the deposit
    boxes on the right, the frame and the wall beside the gap."""
    gx, gy = g.cx + g.r - 2, g.cy + 3
    foot = g.cx + max(g.r * 0.62, math.sqrt(max(0.0, g.r ** 2 - (g.floor - g.cy) ** 2)))   # the gap's right end, below

    def spill(x, y, k):
        if k is None or OPEN[k] <= 0:
            return 0.0
        s = where[(x, y)][0]
        px, py = x + 0.5, y + 0.5
        near = max(0.0, 1 - math.hypot(px - gx, (py - gy) * 0.8) / 26.0)
        if s == 'floor':
            d = py - g.floor
            lo, hi = foot - g.r * 0.5 - 0.8 * d, foot + 1 + 1.9 * d
            a = max(0.0, min(1.0, (px - lo) / 3.0)) * max(0.0, min(1.0, (hi - px) / 3.0)) * 1.25 * max(0.0, 1 - d / 11)
        elif s == 'right':
            a = 0.75 * near ** 0.8
        elif (x, y) in maps[k][1]:
            a = 0.25
        elif g.polar(x, y)[0] >= g.r and px > g.cx + g.r * 0.35:
            a = 0.8 * near ** 1.5 if g.polar(x, y)[0] <= g.ring else 0.5 * near ** 2
        else:
            a = 0.0
        if not v.art:                                    # nothing changes level with the clock
            a *= max(0.0, min(1.0, (y - 26) / 6.0))
        a = round(OPEN[k] * a * 12) / 12                  # in steps, so its fall-off costs few colours
        return a
    return spill


CEILING_LIGHTS = (21, 43)


def ceiling_lights(v, g):
    """The art version's two ceiling lights, burning low: they catch the top of the door."""
    for x in CEILING_LIGHTS:
        for dx in range(-2, 3):
            v.base.put(x + dx, g.ceiling - 2, M('iron', 3.0, 0.5))
            v.base.put(x + dx, g.ceiling - 1, C('#C4D4E4' if abs(dx) < 2 else '#7C8C9E'))
        lamp = fk.glow(x, g.ceiling, 17.0, 3.0, squash=0.8)
        v.lights.append(lambda px, py, k, f=lamp: f(px, py, k) if py >= g.ceiling else 0.0)
        v.tints.append((lambda px, py, k, f=lamp: 0.4 * f(px, py, k) / 3.0 if py >= g.ceiling else 0.0, DOWNLIGHT))


def emitters(v, g):
    """The little black boxes on the side walls the beams come from."""
    for (ex, ey), *_ in all_beams(g):
        x, y = int(round(ex)), int(round(ey))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                v.base.put(x + dx, y + dy, M('iron', 3.4 if dy == -1 else 1.0, 0.5))


def paint(v):
    g = ART if v.art else FACE
    where = room(v, g)
    maps = [door_map(g, OPEN[k], DIAL[k], SPIN[k]) for k in range(FRAMES)]
    closed = maps[0][0]
    for (x, y), m in closed.items():
        v.base.put(x, y, m)
    emitters(v, g)
    if v.art:
        ceiling_lights(v, g)
    beams = lasers(g)
    # the steel and the floor catch the beams: close by, and as a red wash from below
    v.lights.append(lambda x, y, k: 1.0 * beams[k][2].get((x, y), 0.0))
    v.tints.append((lambda x, y, k: 0.4 * beams[k][2].get((x, y), 0.0), RED))

    def wash(x, y, k):
        if where[(x, y)][0] in ('floor', 'ceiling'):
            return 0.0
        return 0.2 * BEAM[k] * max(0.0, min(1.0, (y - g.cy + 2) / 14.0))
    v.tints.append((wash, RED))
    spill = gold(v, g, where, maps)
    v.lights.append(lambda x, y, k: 4.0 * spill(x, y, k))
    v.tints.append((lambda x, y, k: 0.65 * spill(x, y, k), GOLD))
    # the door's frames: what differs from the closed door
    door = [{p: v.colour(m, p[0], p[1], k) for p, m in maps[k][0].items() if closed.get(p) != m}
            for k in range(FRAMES)]
    for k, (across, row) in GLINTS.items():
        gx, gy = int(g.cx + g.r * across), int(g.cy + g.eye * 0.84) - row * BAR_H - 2
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
            if (gx + dx, gy + dy) in door[k]:
                door[k][(gx + dx, gy + dy)] = fk.LAMP[0] if dx or dy else '#FFFFFF'
    # the beams: a bright line with a faint glow either side, a hot spot where each lands
    shots = []
    for k in range(FRAMES):
        core, spots, _ = beams[k]
        lv = BEAM[k]
        f = {}
        for (x, y) in core:
            for q in ((x, y - 1), (x, y + 1)):
                f[q] = mix(composite(v, [door], k, q), NEON[2], 0.22 * lv)
        for p in core:
            f[p] = NEON[1] if lv >= 0.75 else NEON[2]
        for (x, y) in spots:
            f[(x, y)] = NEON[0] if lv >= 0.75 else NEON[1]
            for q in ((x - 1, y), (x + 1, y)):
                f[q] = NEON[1] if lv >= 0.75 else NEON[2]
        for (ex, ey), *_ in all_beams(g):
            f[(int(round(ex)), int(round(ey)))] = NEON[0] if lv >= 0.75 else NEON[1] if lv > 0 else NEON[4]
        shots.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    floor = mirrored(v, g, where, [shots, door])
    floor = [{p: c for p, c in f.items() if p not in door[k]} for k, f in enumerate(floor)]
    v.anim('door', door, lit=False)
    v.anim('floor', floor, role='light', lit=False)
    v.anim('lasers', shots, role='light', lit=False)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
