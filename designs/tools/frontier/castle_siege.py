"""castle-siege: Siege, the last weekday design of Film II: Frontier and Adventure (2027-04-09).

The picture. A medieval-epic siege of our own at sunset. A stone castle stands on a grassy
rise at the right: a square corner tower at its left, a curtain wall with crenellated
battlements, a gatehouse of two towers round a dark gate arch with its portcullis down, and
at the right a tall slender keep. A row of tiny archers lines the battlements, each a dark
head and shoulders in a crenel with the pale line of a bow. Long plain banners hang from the
gatehouse towers (deep blue with one gold stripe), and a long streamer of the same blue
flies from a pole on the keep; no heraldry, no emblem. The low sun sits half-set behind far
hills at the left, so the castle's stone glows warm on its sunward side and the wind, from
the west, blows everything to the right. Below the rise a besieging camp lies on the field:
round pavilion tents with conical roofs in plain red, blue and ochre over pale canvas
walls, their long shadows reaching right, two plain crimson pennants, and two campfires whose smoke rises and leans downwind. In the
foreground at the left a wooden trebuchet stands silhouetted against the sunset: an A-frame
on a heavy base, its long throwing arm, and a counterweight box hanging from the short arm.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless. The trebuchet throws once: its arm
rests cocked (pulled down to the ground, the stone in its sling), then swings in held poses,
mid-swing and then released high toward the castle, and comes back slowly in two held poses
to cocked. The stone leaves the sling and flies sub-pixel along a high arc toward the wall,
drops behind the crest of the rise at the foot of the corner tower and raises a small soft
puff of dust that rises and fades once per pixel. Nothing flashes, nothing burns, no one is
hurt: the stone is only ever in flight. The banners ripple in held poses, at most a pixel;
the campfire smoke rises and fades once per pixel; the archers stand still.

The face. The clock and date sit on the plain sunset sky (plum behind the text) over
x 12-52, y 4-24. The castle, the field and the trebuchet sit below row 26; only the keep
and its streamer rise in the right side column. The stone's arc stays below row 28.

The art version: the same scene with a taller castle (its walls, towers and keep rise into
the sky), streamers on the gatehouse towers too, long bands of sunset cloud lit from below,
and a higher arc: the stone climbs well above the battlements before it drops.

Helpers of this file the series kit might want: once() (a veil held at its level through a
dip where puffs overlap, after Broadside's) and arc() (a thrown thing's place each frame
from its start, its peak row and its landing).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'castle-siege'
FRAMES = 48
SPEED = 200
META = {"title": "Siege", "category": "creative",
        "description": "A wooden trebuchet lobs a stone toward a castle wall at sunset as banners snap "
                       "from the towers and archers line the battlements above a besieging camp. "
                       "#medieval #film #pixelart"}

STOPS = fk.SKY_SUNSET
SUN_AT = (13.0, 41.5)       # the sun's disc, half set behind the far hills
SUN_R = 3.6
WIND = 1                    # the wind blows toward +x

# ---- this picture's own colours

FIELD = fk.make_ramp(['#141218', '#28201E', '#4A3A26', '#7A5E30', '#C08A48'])   # dry turf in a low sun
BANNER = ('#1E2C66', '#33479A', '#E0B040')        # castle blue: shade, lit, the gold stripe
PENNANT = ('#6A1620', '#A8282C', '#D24A3A')       # the camp's plain crimson: shade, cloth, lit edge
WOOD_DK = '#2A1E22'         # the trebuchet backlit
WOOD = '#3E2C2A'
RIM = '#B8603A'             # the sun's rim on its upper edges
ROPE = '#8A6A4A'
STONE_SHOT = '#2E262A'      # the thrown stone
STONE_EDGE = '#4A3C3A'
SLIT = '#1E1622'            # arrow slits, the gate's dark
FIRE = ('#FFE08A', '#F49446', '#B8442A')
ARCHER = '#241A20'
BOW = '#B08A5A'


def field(step):
    return FIELD[max(0, min(len(FIELD) - 1, int(math.floor(step + 0.5))))]


def warm(c, t=0.22):
    """A colour in the low sun's light."""
    return mix(c, '#F08A48', t)


def stone(x, y, step, seed=5):
    """Castle stone: courses every three rows, a little grain, warmed by the sunset."""
    s = step - 1.0 + 0.6 * (noise(x // 2, y, seed) - 0.5) - 0.06 * max(0, y - 32)
    if y % 3 == 0:
        s -= 0.5
    c = warm(hexof('fr_stone', s), 0.16 + 0.035 * s)
    return mix(c, '#5A2A44', max(0.0, 0.22 - 0.03 * s))


# ---- geometry that differs between the face and the art version

class Plan:
    """Heights of the castle and the stone's peak: the art version's castle is taller and its
    arc higher."""

    def __init__(self, art):
        self.art = art
        self.wall_top = 22 if art else 30         # the parapet's walkway row
        self.gate_top = 16 if art else 26         # the gatehouse towers' merlon tops
        self.corner_top = 18 if art else 27       # the corner tower's merlon tops
        self.keep_top = 4 if art else 8
        self.peak = 12.0 if art else 28.9         # the stone's highest row (its centre)
        self.flight = 18 if art else 14           # frames in the air


# ---- the sky

def sky_colour(x, y, art):
    c = fk.sky_colour(STOPS, y)
    gx, gy = SUN_AT
    gr = 26.0 if art else 15.0
    d = math.hypot(x - gx, (y - gy) * 1.3)
    if d < gr:
        c = mix(c, '#FFD890', 0.7 * (1 - d / gr) ** 1.6)
    return c


def paint_sky(v):
    for y in range(N):
        for x in range(N):
            v.back.put(x, y, fk.C(sky_colour(x, y, v.art)))


def clouds(f, art):
    """Long bands of sunset cloud (art only), dark plum below and lit gold-orange on their
    undersides toward the sun."""
    if not art:
        return
    for (x0, y0, ln, th) in ((-2, 7, 26, 2), (30, 4, 30, 2), (14, 13, 22, 1), (40, 11, 26, 2), (0, 20, 16, 1)):
        for i in range(ln):
            x = x0 + i
            if not 0 <= x < N:
                continue
            taper = math.sin(math.pi * (i + 0.5) / ln)
            rows = th if taper > 0.45 else 1
            for j in range(rows):
                y = y0 + j
                if noise(x, y, 61) < 0.06:
                    continue
                base = sky_colour(x, y, art)
                body = mix(base, '#4A2040', 0.45 * taper)
                f[(x, y)] = body
            # the lit underside, brighter toward the sun at the left
            y = y0 + rows
            lit = 0.55 * taper * (1.0 - 0.6 * x / N)
            if lit > 0.12:
                f[(x, y)] = mix(sky_colour(x, y, art), '#FFB060', lit)


def sun(f):
    gx, gy = SUN_AT
    for y in range(int(gy - SUN_R - 1), int(gy + SUN_R + 2)):
        for x in range(int(gx - SUN_R - 1), int(gx + SUN_R + 2)):
            d = math.hypot(x + 0.5 - gx, y + 0.5 - gy)
            if d < SUN_R:
                f[(x, y)] = fk.SUN[0] if d < SUN_R - 1.4 else fk.SUN[1]
            elif d < SUN_R + 0.7:
                f[(x, y)] = mix(f.get((x, y), '#F8AE54'), fk.SUN[2], 0.6)


# ---- the land

def far_top(x):
    return 41.0 + 1.3 * math.sin(x / 5.0 + 1.0) + 0.6 * math.sin(x / 2.3)


def far_hills(f, art):
    """Low hills on the horizon, hazy violet, their tops catching a little sun."""
    for x in range(N):
        top = int(round(far_top(x)))
        for y in range(top, 48):
            c = mix('#4A2244', sky_colour(x, y, art), 0.42 - 0.04 * (y - top))
            if y == top:
                c = mix(c, '#F49446', 0.35 * max(0.0, 1 - abs(x - SUN_AT[0]) / 22))
            f[(x, y)] = c


def crest(x):
    """The top row of the castle's rise at column x (the field below it)."""
    if x < 21:
        return 47.0
    if x < 33:
        return 47.0 - (x - 21) * 0.6
    return 39.8 + 0.5 * math.sin(x / 6.0)


def rise(f):
    """The grassy rise the castle stands on: its sunward slope lit warm, its top in the
    castle's shadow, darkening down to the field."""
    for x in range(N):
        top = int(round(crest(x)))
        for y in range(top, 48):
            sunward = 21 <= x < 33
            step = (6.4 if sunward else 4.6) - 0.15 * (y - top) + 0.6 * (noise(x // 2, y, 7) - 0.5)
            if y == top:
                step += 1.2
            f[(x, y)] = field(step)


def meadow(f):
    """The field from the rise's foot to the near edge: warm far off, dark grass near."""
    for y in range(46, N):
        for x in range(N):
            if (x, y) in f and y < 48:
                continue
            t = (y - 46) / (N - 1 - 46)
            step = 6.0 - 3.6 * t + 0.8 * (noise(x // 2, y, 9) - 0.5) * (0.5 + t)
            # a beaten track from the camp toward the castle, paler
            track = 34 - (y - 46) * 1.4
            if abs(x - track) < 1.5 + 0.2 * (y - 46):
                step += 0.8
            f[(x, y)] = field(step)


# ---- the castle

CRENELS = []      # (x0, x1, top) of every run of merlons drawn, where archers may stand


def merlons(f, x0, x1, top, step, lit_left=True):
    """Crenellations along x0..x1: merlons two wide and two tall at rows top..top+1,
    crenels two wide between."""
    CRENELS.append((x0, x1, top))
    for x in range(x0, x1 + 1):
        if (x - x0) % 4 < 2:
            for y in (top, top + 1):
                s = step + (1.4 if (x - x0) % 4 == 0 and lit_left else 0)
                f[(x, y)] = stone(x, y, s)


def tower(f, x0, x1, top, base, step):
    """A square tower: merlons, a lit left face column, its front, a shade column at the
    right, two arrow slits."""
    merlons(f, x0, x1, top, step + 0.4)
    for y in range(top + 2, base + 1):
        for x in range(x0, x1 + 1):
            s = step
            if x == x0:
                s += 2.2
            elif x == x1:
                s -= 1.6
            f[(x, y)] = stone(x, y, s)
        f[(x0, top + 2)] = stone(x0, top + 2, step + 3.0)
    for x in range(x0, x1 + 1):
        f[(x, top + 2)] = stone(x, top + 2, step + 1.0 if x > x0 else step + 3.0)   # the cornice
    mid = (x0 + x1) // 2
    h = base - top
    for sy in (top + 5, top + 5 + max(4, h // 3)):
        if sy + 1 < base - 2:
            f[(mid, sy)] = SLIT
            f[(mid, sy + 1)] = SLIT


def castle(f, p):
    """The corner tower, curtain walls, the gatehouse and the keep, back to front."""
    base = 44
    CRENELS.clear()
    # the curtain wall, x 33-63, its walkway at wall_top behind a parapet
    for x in range(33, N):
        for y in range(p.wall_top, base):
            f[(x, y)] = stone(x, y, 4.8)
        f[(x, p.wall_top)] = stone(x, p.wall_top, 6.2)
    merlons(f, 34, 63, p.wall_top - 2, 5.2)
    # shade cast on the wall at the right of each tower
    # the corner tower at the left
    tower(f, 33, 38, p.corner_top, base, 5.8)
    for y in range(p.corner_top + 3, base):
        f[(39, y)] = stone(39, y, 3.0)
    # the gatehouse: two towers round a gate block
    gl, gr = (44, 48), (54, 58)
    tower(f, gl[0], gl[1], p.gate_top, base, 5.6)
    tower(f, gr[0], gr[1], p.gate_top, base, 5.6)
    for y in range(p.gate_top + 3, base):
        f[(gl[1] + 1, y)] = stone(gl[1] + 1, y, 3.2)
        f[(gr[1] + 1, y)] = stone(gr[1] + 1, y, 3.2)
    blk = p.gate_top + 2
    for x in range(gl[1] + 1, gr[0]):
        for y in range(blk + 2, base):
            if (x, y) not in f or y >= blk + 2:
                f[(x, y)] = stone(x, y, 5.0)
        f[(x, blk + 2)] = stone(x, blk + 2, 6.4)
    merlons(f, gl[1] + 2, gr[0] - 1, blk, 5.4)
    # the gate arch with its portcullis down
    ax0, ax1 = gl[1] + 2, gr[0] - 2
    arch_top = base - 8
    for y in range(arch_top, base):
        for x in range(ax0, ax1 + 1):
            if y == arch_top and x in (ax0, ax1):
                continue
            f[(x, y)] = SLIT
            if (x - ax0) % 2 == 1 or (y - arch_top) % 3 == 2:
                f[(x, y)] = '#4A3A38'
    for x in range(ax0 - 1, ax1 + 2):
        f[(x, arch_top - 1)] = stone(x, arch_top - 1, 7.0)
    # the keep, rising in the right column
    kx0, kx1 = 59, 63
    for y in range(p.keep_top + 2, base):
        for x in range(kx0, kx1 + 1):
            s = 5.4 + (2.4 if x == kx0 else 0) - (0.8 if x == kx1 else 0)
            f[(x, y)] = stone(x, y, s)
    for x in range(kx0, kx1 + 1):
        if (x - kx0) % 3 < 2:
            f[(x, p.keep_top)] = stone(x, p.keep_top, 6.2)
            f[(x, p.keep_top + 1)] = stone(x, p.keep_top + 1, 6.2)
        f[(x, p.keep_top + 2)] = stone(x, p.keep_top + 2, 7.4)
    for sy in range(p.keep_top + 6, p.wall_top - 1, 7):
        f[(61, sy)] = SLIT
        f[(61, sy + 1)] = SLIT


def archers(f, p):
    """A row of tiny archers along the battlements, one in each open crenel of the walls and
    towers: a dark head and shoulders, and the pale line of a bow held upright beside them."""
    seen = set()
    for (x0, x1, top) in CRENELS:
        for x in range(x0, x1 + 1):
            if (x - x0) % 4 != 2 or x in seen:
                continue
            if (x, top) in f or (x, top + 1) in f or (x + 1, top - 1) in f:
                continue
            seen.add(x)
            f[(x, top)] = ARCHER
            f[(x, top + 1)] = ARCHER
            f[(x + 1, top + 1)] = ARCHER
            f[(x + 1, top)] = BOW
            f[(x + 1, top - 1)] = BOW


# ---- the camp

def tent(f, cx, base, w, roof):
    """A round pavilion tent: a conical roof in one plain colour, a scalloped valance, walls of
    pale canvas lit on the sunward (left) side, a dark door, a finial on top, and its long
    shadow reaching right along the turf."""
    half = w / 2
    rh = int(round(w * 0.45))
    top = base - rh - 3
    for j in range(rh):
        y = top + 1 + j
        hw = (j + 1) / rh * half
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw))):
            lit = x + 0.5 < cx
            f[(x, y)] = mix(roof, '#F08A48', 0.25) if lit else mix(roof, '#1A1020', 0.35)
    f[(int(cx), top)] = hexof('fr_gold', 6.0)
    vy = top + 1 + rh
    for x in range(int(math.floor(cx - half)), int(math.ceil(cx + half))):
        if (x + int(cx)) % 2 == 0:
            f[(x, vy)] = mix(roof, '#1A1020', 0.2)
        for y in range(vy + (1 if (x + int(cx)) % 2 == 0 else 0), base + 1):
            lit = x + 0.5 < cx
            f[(x, y)] = warm(hexof('fr_cloth', 7.4 if lit else 4.2), 0.2 if lit else 0.05)
    f[(int(cx), base)] = '#1E1418'
    f[(int(cx), base - 1)] = '#1E1418'
    for i in range(0, int(w * 1.4)):
        for dy in (0, 1):
            q = (int(math.ceil(cx + half)) + i, base + dy)
            if q in f and (dy == 0 or i < w * 0.7):
                f[q] = fk.shade(f[q], 0.45 if i < w * 0.7 else 0.3)


def pennant(f, x, base, h):
    """A plain crimson pennant on a pole, flying right and tapering to a point."""
    for y in range(base - h, base + 1):
        f[(x, y)] = hexof('fr_wood', 2.4)
    f[(x, base - h - 1)] = hexof('fr_gold', 6.0)
    top = base - h
    for i in range(6):
        for j in range(3 - (i + 1) // 3 if i < 5 else 1):
            c = PENNANT[2] if j == 0 else PENNANT[1] if j == 1 else PENNANT[0]
            f[(x + 1 + i, top + j + (i // 4))] = c


def campfire(f, x, y):
    f[(x, y)] = FIRE[0]
    f[(x - 1, y)] = FIRE[1]
    f[(x + 1, y)] = FIRE[2]
    f[(x, y - 1)] = FIRE[1]
    f[(x - 1, y + 1)] = hexof('fr_wood', 2.0)
    f[(x + 1, y + 1)] = hexof('fr_wood', 2.0)
    for (dx, dy) in ((-2, 0), (2, 0), (0, 1), (-1, -1), (1, -1)):
        q = (x + dx, y + dy)
        if q in f:
            f[q] = mix(f[q], FIRE[1], 0.3)


ROOF_RED, ROOF_BLUE, ROOF_GOLD = '#9A2A2C', '#2E3E7E', '#B08A3A'
CAMP = [(23, 51, 6, ROOF_RED), (40, 52, 7, ROOF_GOLD), (29, 57, 9, ROOF_BLUE), (53, 58, 10, ROOF_RED),
        (61, 51, 6, ROOF_BLUE)]
FIRES = [(36, 58), (47, 53)]


def camp(f):
    for (cx, base, w, roof) in sorted(CAMP, key=lambda t: t[1]):
        tent(f, cx, base, w, roof)
    for (x, y) in FIRES:
        campfire(f, x, y)
    pennant(f, 33, 50, 6)
    pennant(f, 49, 48, 5)


# ---- the trebuchet

PIVOT = (14.0, 44.0)
ARM_LONG = 14.0
ARM_SHORT = 4.6
# poses: the long arm's angle (degrees, counter-clockwise from +x), held so nothing blinks
COCKED, MID, RELEASED, BACK1, BACK2 = 200.0, 102.0, 58.0, 118.0, 152.0


def arm_tip(angle, length=ARM_LONG):
    a = math.radians(angle)
    return PIVOT[0] + length * math.cos(a), PIVOT[1] - length * math.sin(a)


def thick_line(x0, y0, x1, y1, width0=2, width1=1):
    """Pixels of a beam from (x0, y0) to (x1, y1), width0 thick at its start tapering to width1."""
    out = {}
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    for i in range(steps + 1):
        t = i / steps
        w = width0 + (width1 - width0) * t
        cx, cy = x0 + dx * t, y0 + dy * t
        for o in ([0.0] if w < 1.5 else [-0.5, 0.5]):
            q = (int(math.floor(cx + nx * o)), int(math.floor(cy + ny * o)))
            side = o if w >= 1.5 else 0
            out[q] = min(out.get(q, 9), side)
    return out


def frame_back(f):
    """The trebuchet's base and its far A-frame, behind the arm: dark against the sun."""
    for x in range(1, 27):
        f[(x, 56)] = RIM if 2 < x < 26 and x % 6 else WOOD
        f[(x, 57)] = WOOD
        f[(x, 58)] = WOOD_DK
    for (lx, ly) in ((8.5, 56), (21.5, 56)):
        for (x, y) in fk.line(lx, ly, PIVOT[0] + 0.5, PIVOT[1]):
            f[(x, y)] = '#22181C'
    for wx in (5, 22):
        for (dx, dy) in ((-1, 0), (0, -1), (1, 0), (0, 1), (-1, 1), (1, 1), (-1, -1), (1, -1)):
            f[(wx + dx, 59 + dy)] = '#1A1214'
        f[(wx, 59)] = '#5A4030'
        f[(wx - 1, 58)] = RIM


def frame_front(f):
    """The near A-frame over the arm: two heavy legs from the base up to the axle, a cross
    brace, the axle's iron cap; only their sunward edges catch the light."""
    for (lx, ly) in ((6.0, 56), (22.0, 56)):
        pts = fk.line(lx, ly, PIVOT[0], PIVOT[1] + 0.5)
        for (x, y) in pts:
            f[(x, y)] = WOOD
            f[(x + 1, y)] = WOOD_DK
        if lx < PIVOT[0]:
            for (x, y) in pts[::2]:
                f[(x - 1, y)] = RIM
    for x in range(9, 20):
        f[(x, 51)] = WOOD
        f[(x, 52)] = WOOD_DK
    f[(9, 51)] = RIM
    px, py = int(PIVOT[0]), int(PIVOT[1])
    f[(px, py)] = hexof('fr_iron', 6.0)
    f[(px + 1, py)] = hexof('fr_iron', 3.0)
    f[(px, py + 1)] = hexof('fr_iron', 3.0)


def arm(f, angle, sling):
    """The throwing arm at `angle`, two pixels thick most of its length, its counterweight box
    hanging from the short end, and the sling: 'loaded' (the stone in it, on the ground),
    'trail' (swinging, the stone at its end), 'empty' (flicked forward)."""
    tx, ty = arm_tip(angle)
    sx, sy = arm_tip(angle + 180.0, ARM_SHORT)
    for (q, side) in thick_line(sx, sy, tx, ty, 2.4, 1.2).items():
        f[q] = WOOD_DK if side >= 0 else WOOD
    bx, by = int(round(sx)), int(round(sy))
    for y in range(by + 1, by + 6):
        for x in range(bx - 2, bx + 3):
            f[(x, y)] = WOOD if y < by + 5 else hexof('fr_iron', 2.0)
            if y == by + 3:
                f[(x, y)] = hexof('fr_iron', 3.0)
        f[(bx - 2, y)] = RIM if y < by + 5 else hexof('fr_iron', 3.4)
        f[(bx + 2, y)] = WOOD_DK
    for (x, y) in fk.line(bx, by, bx, by + 1):
        f[(x, y)] = hexof('fr_iron', 4.0)
    if sling == 'loaded':
        for (x, y) in fk.line(tx, ty, tx + 4, ty + 1):
            f[(x, y)] = ROPE
        for q in ((int(tx + 4), int(ty)), (int(tx + 5), int(ty)), (int(tx + 4), int(ty + 1)), (int(tx + 5), int(ty + 1))):
            f[q] = STONE_SHOT
    elif sling == 'trail':
        ex, ey = tx - 3, ty + 3
        for (x, y) in fk.line(tx, ty, ex, ey):
            f[(x, y)] = ROPE
        for q in ((int(round(ex)), int(round(ey)) + 1), (int(round(ex)) + 1, int(round(ey)) + 1)):
            f[q] = STONE_SHOT
    elif sling == 'empty':
        for (x, y) in fk.line(tx, ty, tx + 1, ty + 3):
            f[(x, y)] = ROPE


# ---- the stone's flight

def arc(start, peak_y, end, frames):
    """A thrown thing's centre at each of `frames` frames, from `start` (x, y) up to row
    peak_y and down to `end`: steady across, a parabola up and down."""
    (x0, y0), (x1, y1) = start, end
    r = math.sqrt((y0 - peak_y) / (y1 - peak_y))
    tp = frames * r / (1 + r)
    g = 2 * (y0 - peak_y) / tp ** 2
    v = g * tp
    out = []
    for t in range(frames):
        out.append((x0 + (x1 - x0) * t / (frames - 1), y0 - v * t + g * t * t / 2))
    return out


RELEASE = 18                 # the frame the stone leaves the sling
LANDING = (31.5, 41.5)


def stone_flight(p, n):
    pts = arc(arm_tip(RELEASED, ARM_LONG + 2.0), p.peak, LANDING, p.flight)
    legs = [(1, b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])] + [(1, 0.0, 0.0)]
    x0, y0 = pts[0]
    part = fk.particle_path(RELEASE, x0, y0, legs, STONE_SHOT, edge=STONE_EDGE, size=(1.6, 1.6), fade=0)
    return pts, part


# ---- veils

def once(frames, n, gap=3):
    """Make a veil's every pixel rise and fall once a visit (after Broadside's once()): where
    puffs overlap, a pixel holds its level through what would be a dip, and two visits fewer
    than `gap` clear frames apart are held into one."""
    seqs = {}
    for k, fr in enumerate(frames):
        for q, (a, c) in fr.items():
            seqs.setdefault(q, [(0.0, None)] * n)[k] = (a, c)
    out = [dict() for _ in range(n)]
    for q, s in seqs.items():
        al = [a for a, _ in s]
        col = next(c for _, c in s if c)
        if all(a > 0 for a in al):
            start = min(range(n), key=lambda k: al[k])
        else:
            start = next(k for k in range(n) if al[k] == 0)
        order = [al[(start + j) % n] for j in range(n)]
        lit = [j for j in range(n) if order[j] > 0]
        runs = []
        for j in lit:
            if runs and j - runs[-1][1] <= gap:
                runs[-1][1] = j
            else:
                runs.append([j, j])
        for a0, a1 in runs:
            seg = order[a0:a1 + 1]
            pk = seg.index(max(seg))
            up = [max(seg[:i + 1]) for i in range(pk + 1)]
            down = [max(seg[i:]) for i in range(pk, len(seg))]
            for i, a in enumerate(up + down[1:]):
                out[(start + a0 + i) % n][q] = (a, col)
    return out


# ---- banners

def keep_streamer(f, p, pose):
    """A long plain blue streamer flying right from a pole on the keep, tapering to a point;
    it ripples a pixel in held poses."""
    px = 60
    for y in range(p.keep_top - 5, p.keep_top):
        f[(px, y)] = hexof('fr_wood', 3.0)
    f[(px, p.keep_top - 6)] = hexof('fr_gold', 7.0)
    top = p.keep_top - 5
    for i in range(1, 4):
        x = px + i
        wob = 1 if (pose == 1 and i >= 2) or (pose == 2 and i == 3) else 0
        f[(x, top + wob)] = BANNER[1]
        f[(x, top + 1 + wob)] = BANNER[0]
        if i == 1:
            f[(x, top + 2)] = BANNER[0]


def gate_streamer(f, x, top, pose):
    """A long plain blue streamer on a pole above a tower (art only), rippling a pixel."""
    for y in range(top - 6, top):
        f[(x, y)] = hexof('fr_wood', 3.0)
    f[(x, top - 7)] = hexof('fr_gold', 7.0)
    y0 = top - 6
    for i in range(1, 10):
        wob = 1 if ((i + 2 * pose) % 6) in (3, 4, 5) and i > 2 else 0
        f[(x + i, y0 + wob)] = BANNER[1]
        if i < 7:
            f[(x + i, y0 + 1 + wob)] = BANNER[0]


def hanging_banner(f, x, top, length, pose):
    """A long banner hanging down a tower's face, deep blue with a gold stripe across it; its
    tail lifts a pixel to the right in the wind."""
    for j in range(length):
        y = top + j
        tail = 1 if (pose and j >= length - 3) else 0
        f[(x + tail, y)] = BANNER[1]
        f[(x + 1 + tail, y)] = BANNER[0]
        if j == 2:
            f[(x + tail, y)] = BANNER[2]
            f[(x + 1 + tail, y)] = mix(BANNER[2], BANNER[0], 0.4)
    f[(x - 1, top)] = hexof('fr_wood', 3.6)
    f[(x + 2, top)] = hexof('fr_wood', 3.6)


# ---- the versions

def compose_still(art, p):
    f = {}
    clouds(f, art)
    sun(f)
    far_hills(f, art)
    rise(f)
    meadow(f)
    castle(f, p)
    archers(f, p)
    camp(f)
    return f


def paint(v):
    n = v.n
    art = v.art
    p = Plan(art)
    paint_sky(v)
    still = compose_still(art, p)
    behind = lambda x, y: sky_colour(x, y, art)   # noqa: E731

    tre = fk.held(n, [MID, RELEASED, BACK1, BACK2, COCKED], [2, 4, 8, 8, 26], offset=16, speed_ms=SPEED)
    ban = fk.held(n, [0, 1, 2, 1], [12, 12, 12, 12], offset=3, speed_ms=SPEED)
    hang_l = fk.held(n, [0, 1], [24, 24], offset=6, speed_ms=SPEED)
    hang_r = fk.held(n, [0, 1], [24, 24], offset=20, speed_ms=SPEED)

    pts, part = stone_flight(p, n)
    hidden = lambda x, y: y < crest(x) - 0.2   # noqa: E731   the stone drops behind the rise
    shot, lit = fk.drift_frames([part], n, keep=lambda x, y: hidden(x, y) and (art or not fk.near_calm(x, y)))
    bad = fk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if art else 'face'}: the stone breaks the spacing rule: {bad[:4]}")

    land_k = (RELEASE + p.flight - 1) % n
    dust = [fk.puff(land_k, LANDING[0], crest(int(LANDING[0])) - 1.0, 12, 2.2, 1.6, vx=0.18, vy=-0.22, grow=0.12,
                    peak=0.6, colour="#F0C090")]
    dust_v = fk.veil_frames(dust, n, levels=5)
    smoke = []
    for i, (x, y) in enumerate(FIRES):
        smoke += fk.smoke(n, x + 0.5, y - 1.5, 3, '#9A8A8A', seed=11 + i, peak=0.42, size=1.0, rise=0.28,
                          drift=0.14, grow=0.06, life=int(n * 0.55))
    smoke_v = once(fk.veil_frames(smoke, n, levels=5), n)
    for name, vf in (('dust', dust_v), ('smoke', smoke_v)):
        bad = fk.veil_problems(vf, n)
        if bad:
            raise ValueError(f"{'art' if art else 'face'}: {name} breaks the veil rule: {bad[:4]}")

    gate_x = (45, 55)
    frames = []
    for k in range(n):
        f = dict(still)
        hanging_banner(f, gate_x[0], p.gate_top + 4, 9 if not art else 13, hang_l[k])
        hanging_banner(f, gate_x[1], p.gate_top + 4, 9 if not art else 13, hang_r[k])
        keep_streamer(f, p, ban[k])
        if art:
            gate_streamer(f, 46, p.gate_top, ban[(k + 10) % n] % 2)
            gate_streamer(f, 35, p.corner_top, ban[(k + 22) % n] % 2)
        f = fk.lay_veil(f, smoke_v[k], behind)
        f = fk.lay_veil(f, dust_v[k], behind)
        frame_back(f)
        a = tre[k]
        sling = {COCKED: 'loaded', MID: 'trail', RELEASED: 'empty', BACK1: 'empty', BACK2: 'empty'}[a]
        arm(f, a, sling)
        frame_front(f)
        f = fk.lay(f, shot[k], behind=behind)
        frames.append({q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N})
    fk.press(v, frames, 'siege', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    fk.review(SLUG, face_keys=(0, 16, 18, 24), art_keys=(0, 16, 18, 26))
    fk.crop_view(SLUG, (0, 24, 40, 63), range(14, 48, 2), 'face', scale=6, name='crop-throw.png')
    fk.crop_view(SLUG, (0, 4, 40, 63), range(14, 48, 2), 'art', scale=6, name='crop-throw-art.png')
    fk.crop_view(SLUG, (40, 0, 63, 50), range(0, 48, 6), 'face', scale=8, name='crop-banners.png')
    fk.crop_view(SLUG, (18, 44, 56, 62), range(0, 48, 4), 'face', scale=8, name='crop-camp.png')
    fk.finish(problems, code)
