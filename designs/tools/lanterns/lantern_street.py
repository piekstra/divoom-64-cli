"""lantern-street: a narrow old street at dusk on the eve of the Lunar New Year, looking down
its length. Two-storey shophouses line both sides, their ground floors open and lit gold,
long red signboards with gold lettering over them and couplets on their pillars, lattice
windows glowing under deep tiled eaves; a tall red sign hangs out over the street on each
side. Rows of round red lanterns with gold tassels are strung across the street, smaller
and smaller toward its far end, where the last of the day glows over the roofs. The
paving is lit where the shops' light falls on it.

The story: the street is still, then a breeze comes up it from the far end. The farthest
lanterns stir first, then each row nearer in turn, their light moving on the walls, and
last the two big lanterns in the top corners swing; then all settle before the loop
begins again. On the face the sky above the street holds the clock and the big lanterns
hang in its corners from the nearest string; in the art version that whole row of
lanterns hangs across the sky."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'lantern-street'
FRAMES = 20
SPEED = 170
META = {"title": "Lantern Street", "category": "holiday",
        "description": "Rows of red lanterns sway over a narrow street of lit shopfronts at dusk on the eve "
                       "of the Lunar New Year. #lunarnewyear #lanterns #pixelart"}

# ---- the street in perspective
# A pixel's ray meets a wall, an eave or the paving. s is how many pixels one unit (half the
# street's width) spans at that depth, so the walls stand at x = 32 -/+ s; heights Y are in
# the same units, the eye EYE above the paving.
VPX, VPY = 32.0, 50.0     # where the street's lines meet
EYE = 0.5
STRING_Y = 1.5            # where the strings of lanterns are tied, at the eaves
SAG = 0.12                # how far a string sags at its middle, in units
HAZE = '#4E2A52'          # the dusk the far end of the street fades into


class Building:
    """A shophouse along one side, from depth s_near to s_far: eaves at height H, the tiles'
    front `roof` above them, the eaves reaching `ov` into the street. kind: what its ground
    floor is ('goods': an open shop, its goods on shelves; 'tea': a teahouse, a warm room
    with a round paper lantern; 'shut': closed, its shutters up and light at the cracks)."""

    def __init__(self, s_near, s_far, H, kind='goods', wall='teak', wall_step=2.4, roof=0.2, ov=0.13, seed=0):
        self.s_near, self.s_far, self.H, self.kind = s_near, s_far, H, kind
        self.wall, self.wall_step, self.roof, self.ov, self.seed = wall, wall_step, roof, ov, seed

    def u(self, s):
        """0 at the near end .. 1 at the far end, even in depth."""
        a, b = 1 / self.s_near, 1 / self.s_far
        return (1 / s - a) / (b - a)


# Each side is a row built to one eave line, so the eaves run straight to the far end with a
# tip turned up at every party wall. On the face nothing may reach the clock's space (y 25
# at x 12-52): with the eaves at 1.45 the tiles' top is at y 27 there.
EAVE = 1.45
LEFT = [Building(60, 25, EAVE, 'goods', 'teak', 2.0, seed=1),
        Building(25, 16, EAVE, 'shut', 'greybrick', 2.4, seed=2),
        Building(16, 11, EAVE, 'tea', 'teak', 2.4, seed=3),
        Building(11, 7.5, EAVE, 'goods', 'stucco', 2.4, seed=4),
        Building(7.5, 5, EAVE, 'tea', 'greybrick', 2.6, seed=5),
        Building(5, 0.4, EAVE, 'goods', 'stucco', 2.6, seed=6)]
RIGHT = [Building(60, 27, EAVE, 'tea', 'greybrick', 2.0, seed=11),
         Building(27, 17.5, EAVE, 'goods', 'teak', 2.4, seed=12),
         Building(17.5, 11.5, EAVE, 'goods', 'stucco', 2.4, seed=13),
         Building(11.5, 8, EAVE, 'shut', 'teak', 2.6, seed=14),
         Building(8, 5, EAVE, 'goods', 'stucco', 2.6, seed=15),
         Building(5, 0.4, EAVE, 'tea', 'greybrick', 2.6, seed=16)]


def building_at(side, s):
    for b in side:
        if b.s_far <= s < b.s_near:
            return b
    return None


def screen_y(s, Y):
    return VPY + (EYE - Y) * s


def hit(cx, cy):
    """What the ray through pixel centre (cx, cy) meets first:
    (kind, s, building, u along it, Y, extra)."""
    dx = cx - VPX
    a = abs(dx)
    side = LEFT if dx < 0 else RIGHT
    best = None
    if a > 0:
        b = building_at(side, a)
        if b:
            Y = EYE - (cy - VPY) / a
            if 0 <= Y <= b.H:
                best = ('wall', a, b, b.u(a), Y, 0.0)
    for b in side:
        # the eaves' front: the tile ends, turned up toward each end of the building
        sf = a / (1 - b.ov) if a > 0 else 0
        if b.s_far <= sf < b.s_near:
            Y = EYE - (cy - VPY) / sf
            u = b.u(sf)
            if b.H - 0.02 <= Y <= b.H + b.roof and (best is None or sf > best[1]):
                best = ('fascia', sf, b, u, (Y - b.H) / b.roof, 0.0)
        # the eaves' underside, between the wall and the tile ends
        if cy < VPY and b.H > EYE:
            sh = (cy - VPY) / (EYE - b.H)
            if b.s_far <= sh < b.s_near:
                X = a / sh
                if 1 - b.ov <= X <= 1 and (best is None or sh > best[1]):
                    best = ('soffit', sh, b, b.u(sh), b.H, X)
    if cy > VPY:
        s = (cy - VPY) / EYE
        X = dx / s
        if abs(X) <= 1 and (best is None or s > best[1]):
            best = ('floor', s, None, 0.0, 0.0, X)
    return best


# ---- the facades

def ground_floor(b, u, Y, y, side):
    """A shophouse's ground floor at (u along it, Y up); y the screen row (for couplet marks)."""
    pil = 0.075
    if u < pil or u > 1 - pil:
        return M('lacquer', 3.4 + (0.5 if side < 0 else -0.3), 0.8)            # the pillar
    if Y > 0.76:
        return ('sign',)                                                       # the long signboard
    if Y > 0.72:
        return M('teak', 1.4, 0.5)
    if b.kind == 'shut':
        if Y < 0.05 or Y > 0.68:
            return C(lk.WINDOW[3])                                             # light at the cracks
        plank = int(u * 12) % 2
        return M('teak', 1.6 + 0.7 * plank, 0.35)                              # the shutters, up
    if Y < 0.18:
        return M('teak', 2.8 if Y > 0.14 else 1.8, 0.6)                        # the counter
    mid = 1 - abs(u - 0.5) * 2
    if b.kind == 'tea':
        # a warm room: a round paper lantern hanging inside, tables low in its light
        if abs(u - 0.5) < 0.1 and 0.48 < Y < 0.62:
            return C(lk.WINDOW[1] if abs(u - 0.5) < 0.05 and Y > 0.52 else lk.WINDOW[2])
        if Y < 0.36 and int(u * 12 + b.seed) % 3 == 0:
            return M('teak', 2.2, 0.5)
        return C(lk.WINDOW[4] if Y > 0.3 or mid > 0.5 else lk.WINDOW[5])
    # an open shop: a lamp in the middle, a shelf of goods, red goods hanging from the lintel
    if abs(Y - 0.42) < 0.025:
        return M('teak', 2.6, 0.6)
    if 0.56 < Y < 0.7 and int(u * 10 + b.seed) % 3 == 0:
        return M('silk', 5.6, 0.8)
    if 0.3 < Y < 0.4 and int(u * 14 + b.seed) % 2 == 0:
        return M('brass', 4.6, 0.8)
    if 0.62 < Y < 0.7 and abs(u - 0.5) < 0.05:
        return C(lk.WINDOW[0])                                                 # the lamp
    glow_ = mid * 0.6 + (Y - 0.2) * 0.9
    return C(lk.WINDOW[2 if glow_ > 0.75 else 3 if glow_ > 0.45 else 4 if glow_ > 0.2 else 5])


def upper_floor(b, u, Y):
    """The upper storey: paper screens lit dim from inside between dark posts, a rail under
    them and a strip of wall above."""
    top = b.H - 0.12
    if Y < 1.06:
        return M('teak', 2.2, 0.6)                                             # the rail
    if Y > top:
        rnd = lk.noise(int(u * 30), int(Y * 12), b.seed)
        return M(b.wall, b.wall_step + 0.4 * (rnd - 0.5), 0.8)
    bay = (u * 4) % 1.0
    if bay < 0.14 or u < 0.05 or u > 0.95:
        return M('teak', 1.8, 0.6)                                             # a post
    if abs(Y - (1.06 + top) / 2) < 0.025:
        return M('teak', 2.4, 0.6)                                             # the lattice's rail
    return C(lk.WINDOW[5] if 0.3 < bay < 0.85 else lk.WINDOW[6])


# The paving's cross joints, as depths 100 / s: wide apart near, and none drawn where they
# would come closer than two rows on the panel.
COURSES = [3.6, 4.35, 5.25, 6.4, 7.9]


def paving(s, X, y):
    """The street's stone at depth s, across X, on row y: long slabs laid in courses, the
    joints along the street running to the far end, a stone gutter each side."""
    d = 100.0 / s
    if abs(X) > 0.9:
        return M('paving', 1.2, 0.8)
    course = sum(1 for c in COURSES if d >= c)
    off = 0.25 if course % 2 else 0.0
    # a cross joint where this row's depth band holds a course boundary
    d_below = 100.0 / ((y + 1.5 - VPY) / EYE)           # the row below is nearer
    cross = any(d_below < c <= d for c in COURSES)
    lx = (X + 1) * 2.0 + off                 # slabs half a unit wide, staggered each course
    along = abs(lx - round(lx)) * 0.5 * s < 0.5 and s > 7
    st = 2.8 + 0.6 * (lk.noise(int(lx), course, 9) - 0.5) - 0.02 * (100 / s)
    if cross or along:
        return M('paving', st - 1.6, 0.9)
    return M('paving', st, 0.9)


def haze(c, s):
    """A colour mixed toward the dusk at the street's far end."""
    if s >= 10:
        return c
    t = min(1.0, (10 - s) / 8.0)
    return mix(c, HAZE, 0.75 * t)


def paint_street(v):
    """Walls, eaves and paving into the base; the sky shows where nothing is hit."""
    signs = []
    for y in range(N):
        for x in range(N):
            if not v.free(x, y):
                continue
            h = hit(x + 0.5, y + 0.5)
            if h is None:
                continue
            kind, s, b, u, Y, X = h
            side = -1 if x + 0.5 < VPX else 1
            if kind == 'wall':
                p = ground_floor(b, u, Y, y, side) if Y < 0.95 else \
                    M('teak', 1.4, 0.6) if Y < 1.0 else upper_floor(b, u, Y)
                if p[0] == 'sign':
                    signs.append((x, y, b, u, Y))
                    p = M('silk', 4.4, 0.8)
            elif kind == 'fascia':
                p = M('tile', 5.0, 0.9) if Y < 0.22 else M('tile', 2.0 + (1.0 if int(u * 48) % 2 else 0), 0.7)
            elif kind == 'soffit':
                p = M('teak', 1.0 + (0.7 if int(u * 50) % 2 else 0), 0.5)
            else:
                p = paving(s, X, y)
            if s < 10:
                p = C(haze(v.colour(p, x, y, 0), s))
            v.base.put(x, y, p)
    # gold lettering on the long signboards, seen along the wall: marks with gaps between
    for (x, y, b, u, Y) in signs:
        s = abs(x + 0.5 - VPX)
        if 0.82 < Y < 0.91 and 0.16 < u < 0.84 and int(u * 16 + b.seed) % 3 != 2:
            v.base.put(x, y, M('gilt', 6.8, 0.8) if s >= 10 else C(haze(lk.ramp_colour('gilt', 7), s)))


def eave_tips(v):
    """The eaves' corners turned up: at every party wall a tip of tile curls up and out
    toward the street from the eave line, lit on its edge."""
    for side, bs in ((-1, LEFT), (1, RIGHT)):
        for b in bs[1:]:
            s_end = b.s_near
            if s_end < 8:
                continue
            x = int(math.floor(VPX + side * (1 - b.ov) * s_end))
            y = int(math.floor(screen_y(s_end, b.H + b.roof)))
            inward = -side
            tip = [(0, 0, 4.2), (0, -1, 5.0), (inward, -2, 6.4)] if s_end > 18 else \
                [(0, 0, 4.2), (inward, -1, 6.0)]
            for (dx, dy, st) in tip:
                lk.put(v, x + dx, y + dy, M('tile', st, 0.9))


def blade_signs(v):
    """A tall red sign hung out over the street from an iron bracket on each side, facing
    down the street: (s, X0, X1, Y top, Y bottom, seed)."""
    for (s, X0, X1, Yt, Yb, seed) in ((30, -0.95, -0.8, 1.28, 0.55, 3), (27, 0.8, 0.96, 1.24, 0.6, 8)):
        x0, x1 = int(round(VPX + X0 * s)), int(round(VPX + X1 * s)) - 1
        y0, y1 = int(round(screen_y(s, Yt))), int(round(screen_y(s, Yb)))
        # the bracket: an iron arm from the wall to the sign's top
        wall_x = int(round(VPX + (-1 if X0 < 0 else 1) * s))
        for x in range(min(wall_x, x0), max(wall_x, x1) + 1):
            lk.put(v, x, y0 - 1, M('ink', 4.0, 0.6))
        lk.signboard(v, x0, y0, x1, y1, seed=seed, board_step=5.0)


# ---- the lanterns

def rows():
    """The rows of lanterns across the street, near to far: (depth s, size, where each hangs
    across the street (-1 .. 1), the frame the breeze reaches it)."""
    return [(24, 'M', [-0.6, -0.2, 0.2, 0.6], 5),
            (13, 'S', [-0.72, 0.0, 0.72], 4),
            (7.5, 'XS', [-0.5, 0.5], 2)]


def strings(v, n):
    """Each row's string across the street (still), and its lanterns (one anim layer), each
    swinging when the breeze reaches it."""
    frames = [dict() for _ in range(n)]
    lights = []
    for (s, size, xs, start) in rows():
        y0 = screen_y(s, STRING_Y)
        x0, x1 = VPX - s, VPX + s
        sag = SAG * s
        for (x, y) in lk.cord(x0, y0, x1 - 1, y0, sag):
            if v.free(x, y):
                v.base.put(x, y, C(haze(lk.ramp_colour('ink', 4), s - 2)) if s < 10 else M('ink', 3.0, 0.5))
        for j, X in enumerate(xs):
            ax = int(round(VPX + X * s - 0.5))
            ay = int(math.floor(lk.cord_y(ax, x0, y0, x1 - 1, y0, sag))) + 1
            cord = 1
            r = lk.lantern_rmid(size, cord)
            amp = {'M': 2.4, 'S': 2.0, 'XS': 1.4, 'dot': 1.0}[size]
            leans = lk.gust(n, start + (j % 2), amp, r, period=8, decay=6.0, speed_ms=SPEED)
            fr, centres = lk.swinging_lantern(n, ax, ay, size, cord=cord, leans=leans, lag=0.05)
            for k in range(n):
                for p, c in fr[k].items():
                    frames[k][p] = c if s >= 10 else haze(c, s + 4)
            if size in ('M', 'S'):
                lights.append(lk.lantern_light(centres, 7.0 if size == 'M' else 4.5, 1.0 if size == 'M' else 0.6,
                                               tint=0.8))
    return frames, lights


NEAR_STRING = 0.8      # the nearest string's sag on the face, in px: it runs along the top edge


def near_row(v, n):
    """The nearest string, along the top: on the face only its two end lanterns hang, in the
    corners beside the clock; in the art version its whole row hangs across the sky."""
    frames = [dict() for _ in range(n)]
    lights = []
    if v.art:
        x0, y0, x1, sag = -6, -1, 69, 6.5
        hang = [(5, 7, -2.0, 2.0), (19, 7, -2.0, 2.0), (32, 7, -2.0, 2.0), (45, 7, -2.0, 2.0), (59, 7, -2.0, 2.0)]
    else:
        x0, y0, x1, sag = -2, 0, 65, NEAR_STRING
        # the corners: the left lantern may swing out over the edge but only a pixel toward
        # the clock, the right one the same the other way
        hang = [(5, 7, -2.0, 1.0), (59, 7, -1.0, 2.0)]
    for (x, y) in lk.cord(x0, y0, x1, y0, sag):
        if 0 <= x < N and 0 <= y < N:
            v.base.put(x, y, M('ink', 3.4, 0.5))
    for (x, start, lo, hi) in hang:
        ay = int(math.floor(lk.cord_y(x, x0, y0, x1, y0, sag))) + 1
        r = lk.lantern_rmid('L', 2)
        leans = lk.gust(n, start, 3.0, r, period=8, decay=6.0, lo=lo, hi=hi, speed_ms=SPEED)
        fr, centres = lk.swinging_lantern(n, x, ay, 'L', cord=2, leans=leans, lag=0.05)
        for k in range(n):
            frames[k].update(fr[k])
        lights.append(lk.lantern_light(centres, 10.0, 1.3, tint=0.9))
    return frames, lights


def shop_lights(v):
    """The open shops' light on their pillars and signboards and on the paving before them."""
    out = []
    for side, bs in ((-1, LEFT), (1, RIGHT)):
        for b in bs:
            if b.s_far < 7:
                continue
            sm = min(30.0, (b.s_near * b.s_far) ** 0.5)
            strength = 0.5 if b.kind == 'shut' else 1.1
            out.append(lk.Light(VPX + side * sm * 0.92, screen_y(sm, 0.4), 0.5 * sm, strength, None,
                                tint=0.6 * strength, colour=lk.WINDOW_TINT))
            # its light thrown out across the paving
            out.append(lk.Light(VPX + side * sm * 0.7, screen_y(sm, 0.0), 0.42 * sm, 0.9 * strength, None,
                                tint=0.5 * strength, colour=lk.WINDOW_TINT, squash=1.8))
    # the lanterns' light caught on the wet stone down the middle of the street
    out.append(lk.Light(VPX, 61.0, 15.0, 0.8, None, tint=0.55, colour=lk.LANTERN_TINT, squash=2.2))
    return out


def paint(v):
    n = v.n
    stops = lk.dusk_sky(horizon=int(VPY))
    lk.sky(v, stops, glow_at=(32, VPY, 12, '#FF9A5A'), stars=9 if v.art else 0, star_y=22, seed=12)
    paint_street(v)
    eave_tips(v)
    blade_signs(v)
    for li in shop_lights(v):
        li.apply(v)
    lan, lights = strings(v, n)
    near, nlights = near_row(v, n)
    for li in lights + nlights:
        li.apply(v)
    v.anim('lanterns', lan, lit=False)
    v.anim('near', near, lit=False)


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
