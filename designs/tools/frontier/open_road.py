"""open-road: Open Road, Film II: Frontier and Adventure (2027-04-08).

The picture. A two-lane desert highway at golden hour, seen from a camera riding low behind
a turquoise open-top convertible as it cruises toward the sunset. The road runs straight to
a vanishing point on the horizon left of centre, where the low sun sits half-set between
red mesas; its reflection lies in a warm path down the asphalt and its glare gold along the
far road. The car fills the lower right in a three-quarter rear view, built as a small 3D
model and ray-cast in the road's own perspective: its rear deck and round red tail lamps
toward us, its left flank running toward the sun, chrome trim, tyres turning, and in the
open cockpit, against the far mesa, two small figures on an ivory bench seat: the driver
in a pale straw hat, the passenger in a coral headscarf whose long scarf streams up and back
in the wind. It is a generic car of our own: no make, no badge, no real model's grille or
fins. A dashed centre line runs beside it to the horizon. Telephone poles march along the
left shoulder into the sun, their wires silhouetted against the glow; sagebrush and
creosote dot the sand either side, each trailing a short shadow toward us; the car's own
long shadow lies back across the road. Far ahead on the right, by a low motel with two lit
windows, a tall motel sign stands on its pole: a gold star on top and a red arrow pointing
down, with a pale neon line inside and bulbs round its outline. It carries a shape, never
letters. A flat-topped mesa with a lower shoulder and a butte stand dark red against the
orange sky, cliffs over talus, rim-lit on top, banded and cut by gullies.

The loop, 48 frames at 150 ms (7.2 s), calm and seamless. The car stays in place as the road
streams past it: the centre dashes, the poles and the scrub slide toward us sub-pixel,
growing as they come, the world moving exactly one dash period and one pole spacing (12 m) a
loop. Each moving family's coverage of a pixel rises and falls once a pass (unimodal()),
and steady() holds any pixel through a crossing quicker than the comfort rule. The wheels
turn in held poses (2 frames each); the scarf's wave runs down it in held poses (4 frames
each); a little dust trails off the rear tyres and fades once per pixel; the sign's bulbs
chase slowly, each fading on and off once a loop, staggered along the outline.

The face. The clock and date sit on the plum-crimson sunset sky over x 12-52, y 4-24. The
mesas top out at row 28 or lower in the middle; the motel sign rises in the right column
(x 54-63) and the poles grow tall only in the left column (x 0-9).

The art version is the same road with a fuller sky: taller mesas with a spire, thin bars of
cloud lit pink-gold from below and a first evening star; nothing more moves in it than on
the face.

Helpers of this file's own that other designs might want in the kit: family() and
unimodal() (sub-pixel coverage of a sliding thing made to rise and fall once a pass),
steady() (holding a pixel through a quick crossing of two moving things), and the small
ray-caster (car_ray, render_car) for a solid model seen in a GroundView's perspective.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, hexof, rgb, noise  # noqa: E402

SLUG = 'open-road'
FRAMES = 48
SPEED = 150
META = {"title": "Open Road", "category": "creative",
        "description": "A turquoise convertible cruises down an empty desert highway into the sunset, past red "
                       "mesas, telephone poles and a starry motel sign. #roadtrip #film #pixelart"}

STOPS = fk.SKY_SUNSET
H = 40                   # the horizon row
VPX = 18.0               # where the road vanishes: straight ahead of the camera
VIEW = fk.GroundView(H, VPX, 48.0, 1.7)
SUN = (17.0, 37.0)       # the sun's centre, half-set on the horizon
SUN_R = 3.2

# the road runs straight away from the camera (one-point perspective, so the car's back is
# square to us and its flank runs to the vanishing point)
CA, SA = 1.0, 0.0
D_CAM = -0.8             # the camera rides low over the centre line, just left of it
LANE = 3.6
PERIOD = 12.0            # m the world moves a loop: one dash period, one pole spacing
DASH = (12.0, 3.4)       # dash period and length, m
STEP = PERIOD / FRAMES

fk.register_ramps({
    # asphalt in a low sun: violet-black near, warm grey, then the glare far off
    'fr_road_asphalt': fk.make_ramp(['#151018', '#2A2028', '#4A3A40', '#8A6A5A', '#E0B478']),
    # sagebrush and creosote: dusty grey-greens
    'fr_road_sage': fk.make_ramp(['#1A1A1C', '#36382E', '#5E6446', '#8E946A', '#C8C89A']),
    # the car's turquoise paint
    'fr_road_teal': fk.make_ramp(['#0C2026', '#16464C', '#257A7A', '#4EB4A8', '#B4F0DC']),
})


# ---- the world seen from the camera

def world(s, d, h=0.0):
    """Road coordinates (s metres ahead along the road, d metres right of the centre line, h
    up) to the camera's (X, Y, Z)."""
    u = d - D_CAM
    return (u * CA + s * SA, h, s * CA - u * SA)


def proj(s, d, h=0.0):
    return VIEW.project(*world(s, d, h))


def road_at(px, py):
    """The road coordinates (s, d) of the ground seen at panel point (px, py), below the horizon."""
    X, _, Z = VIEW.ground(px, py)
    u = X * CA - Z * SA
    s = X * SA + Z * CA
    return s, u + D_CAM


def scale_at(s, d):
    """Pixels per metre for something standing at (s, d)."""
    _, _, Z = world(s, d)
    return VIEW.f / Z


# ---- the sky

def sky_at(x, y, art=False):
    c = fk.sky_colour(STOPS, y)
    gx, gy = SUN
    d = math.hypot(x + 0.5 - gx, (y + 0.5 - gy) * 1.3)
    r = 16.0 if art else 10.0
    if d < r:
        c = mix(c, '#FFD27A', 0.75 * (1 - d / r) ** 1.6)
    return c


def paint_sky(v):
    for y in range(N):
        for x in range(N):
            v.back.put(x, y, fk.C(sky_at(x, y, v.art)))


def sun_disc(f):
    gx, gy = SUN
    for y in range(int(gy - SUN_R - 1), H):
        for x in range(int(gx - SUN_R - 1), int(gx + SUN_R + 2)):
            d = math.hypot(x + 0.5 - gx, y + 0.5 - gy)
            if d < SUN_R:
                f[(x, y)] = fk.SUN[0] if d < SUN_R - 1.2 else fk.SUN[1]
            elif d < SUN_R + 0.8:
                f[(x, y)] = mix(f[(x, y)], fk.SUN[2], 0.6)


def clouds(f):
    """Art only: long thin bars of cloud across the sunset, dark plum above, their undersides
    lit pink-gold by the sun below the horizon; they taper at their ends."""
    for (x0, y0, ln, th, seed) in ((-4, 9, 30, 2, 1), (33, 6, 34, 2, 2), (10, 15, 20, 1, 3), (38, 13, 26, 2, 4),
                                   (2, 21, 18, 1, 5), (44, 20, 22, 1, 6), (22, 24, 14, 1, 7)):
        for i in range(ln):
            x = x0 + i
            if not 0 <= x < N:
                continue
            u = (i + 0.5) / ln
            w = math.sin(math.pi * u) ** 0.5
            th_i = th if 0.2 < u < 0.8 else 1
            lift = 1 if noise(x // 3, y0, seed) > 0.75 and 0.25 < u < 0.75 else 0
            under = mix('#E86A4A', '#FFB86A', min(1.0, y0 / 24))
            body = mix('#4A2050', '#8A3456', min(1.0, y0 / 24))
            for j in range(th_i):
                y = y0 - lift + j
                f[(x, y)] = mix(f[(x, y)], body, 0.6 * w)
            y = y0 - lift + th_i
            if w > 0.35:
                f[(x, y)] = mix(f[(x, y)], under, 0.65 * w)


# ---- the land

def mesa(x, x0, x1, top, cliff=4.0, talus=0.85, skirt=0.5):
    """The skyline of one mesa at column x: a flat cap over x0..x1 at row `top`, cliffs
    dropping `cliff` rows a column to where the talus begins (`skirt` of the way down to the
    horizon), then the talus spreading `talus` rows a column to the horizon. None off it."""
    foot = top + skirt * (H - top)
    if x0 <= x <= x1:
        return top
    d = x0 - x if x < x0 else x - x1
    y = top + cliff * d
    if y <= foot:
        return y
    dc = (foot - top) / cliff
    y = foot + talus * (d - dc)
    return y if y < H else None


def mesa_top(x, art):
    """The near mesas' skyline: a butte left of the sun, a big flat-topped mesa to its right
    with a lower shoulder; in the art version both stand taller, and a slim spire rises off
    the shoulder."""
    tops = []
    if art:
        parts = [(31, 43, 17, 3.5), (46, 50, 25, 3.0), (6, 9, 22, 3.5)]
    else:
        parts = [(31, 43, 28, 2.5), (46, 50, 31, 2.0), (6, 9, 30, 2.5)]
    for (x0, x1, top, cliff) in parts:
        y = mesa(x, x0, x1, top, cliff)
        if y is not None:
            tops.append(y + (1 if x in (35, 36, 41) and x0 == 31 else 0))
    if art and 52 <= x <= 53:
        tops.append(21 + (x - 52))                              # the spire
    return min(tops) if tops else None


def far_top(x):
    """The far range: low pale mesas along the horizon."""
    return H - 3.0 - 1.4 * (math.sin(x / 6.0) > 0.3) - 1.0 * (math.sin(x / 2.7 + 1) > 0.6)


def land(f, art):
    """The far range, pale with distance, then the near mesas: backlit, so their faces toward
    us are deep red in their own shade, banded with strata and cut by darker gullies, a thin
    rim of sunset light along each cap and a paler talus skirt at the foot."""
    for x in range(N):
        ft = far_top(x)
        for y in range(int(round(ft)), H):
            f[(x, y)] = fk.aerial(hexof('fr_adobe', 4.6), STOPS, H - 2, 0.62)
        t = mesa_top(x, art)
        if t is None:
            continue
        top = int(round(t))
        gully = noise(x // 2, 3, 17) < 0.3 or x % 7 == 3
        for y in range(top, H):
            depth = (y - top) / max(1, H - top)
            band = 0.8 if (y - top) % 4 == 2 else (0.3 if (y - top) % 4 == 3 else 0.0)
            step = 2.6 + 0.5 * noise(x, y // 2, 5) - band - (0.7 if gully and depth > 0.12 else 0.0)
            if depth > 0.72:
                step += 1.4 * (depth - 0.72) / 0.28              # the talus skirt, paler
            c = hexof('fr_adobe', step)
            c = fk.aerial(c, STOPS, y, 0.24 + 0.12 * depth)
            if y == top:
                c = mix(hexof('fr_sunset', 8.4), c, 0.2)        # the rim the sun lights
            elif y == top + 1:
                c = mix(hexof('fr_sunset', 6.2), c, 0.6)
            f[(x, y)] = c


# ---- the ground: sand and road, sampled 4 x 4 a pixel

SUB = 4


def ground_colour(s, d, row):
    """The colour of the ground at road point (s, d), seen on row `row`: road, its edge lines,
    the gravel shoulder, the sand. The low sun ahead lays a glare far off along the road."""
    t = min(1.0, (row - H) / (N - H))                 # 0 at the horizon, 1 at the bottom
    px = proj(max(s, 1.0), d)[0]
    glare = math.exp(-((row - H) / 3.2)) * math.exp(-abs(px - SUN[0]) / 14.0)
    # the sun's reflection: a warm path down the asphalt under it, widening and fading toward us
    path = math.exp(-((px - SUN[0]) / (2.5 + 0.55 * (row - H))) ** 2) * math.exp(-(row - H) / 10.0)
    ad = abs(d)
    if ad <= LANE:
        if LANE - 0.22 <= ad:
            c = mix('#E8D2B0', '#6A5048', 0.25 * t)       # the edge lines
        else:
            c = hexof('fr_road_asphalt', 4.8 - 1.8 * t)
            c = mix(c, '#3A2A3A', 0.15)
            c = mix(c, '#E89A5A', 0.55 * path)
        return mix(c, '#FFD890', min(0.85, 1.4 * glare))
    if ad <= LANE + 0.9:
        c = hexof('fr_sand', 4.6 - 1.6 * t)               # the gravel shoulder
    else:
        c = hexof('fr_sand', 6.6 - 3.0 * t)
        c = mix(c, hexof('fr_sunset', 6.0), 0.18 * (1 - t))
    c = mix(c, '#2C2444', 0.25 * t)
    return mix(c, '#FFD08A', min(0.8, 1.2 * glare))


SHADOW_LEN = 9.0         # m: the car's shadow, toward us under a low sun ahead


def in_car_shadow(s, d):
    """Is road point (s, d) in the car's shadow: under it, and stretched back toward us?"""
    a0, a1 = CAR_S - SHADOW_LEN, CAR_S + 4.6 * CAR_K
    if not a0 <= s <= a1:
        return False
    half = 0.98 * CAR_K
    if s < CAR_S:
        half *= 1.0 - 0.35 * (CAR_S - s) / SHADOW_LEN
    return abs(d - CAR_D + 0.08 * (CAR_S - s)) <= half


def ground(f):
    for y in range(H, N):
        for x in range(N):
            acc = [0, 0, 0]
            for i in range(SUB):
                for j in range(SUB):
                    px, py = x + (i + 0.5) / SUB, y + (j + 0.5) / SUB
                    if py <= H + 0.05:
                        c = sky_at(x, y)
                    else:
                        s, d = road_at(px, py)
                        c = ground_colour(s, d, py)
                        if in_car_shadow(s, d):
                            c = mix(c, '#0C0812', 0.6)
                    r = rgb(c)
                    acc = [acc[k] + r[k] for k in range(3)]
            f[(x, y)] = fk.hexc([a / SUB / SUB for a in acc])


# ---- things on the road that slide past
#
# Each moving thing is a family: its copies, one every PERIOD metres (the dashes: every DASH
# period), so it repeats exactly round the loop. A family's coverage of each pixel is sampled
# 6 x 6 a frame, then smoothed into one rise and one fall each time it passes (unimodal()),
# so sampling never makes a pixel waver as an edge slides across it, and rounded to quarter
# steps.

FSUB = 6


def unimodal(seq):
    """A looping series made to rise once and fall once: from its lowest point, each value
    is at least the one before it up to the peak, and at least the one after it beyond."""
    m = len(seq)
    lo = min(range(m), key=lambda i: seq[i])
    r = [seq[(lo + i) % m] for i in range(m)]
    pk = max(range(m), key=lambda i: r[i])
    for i in range(1, pk + 1):
        r[i] = max(r[i], r[i - 1])
    for i in range(m - 2, pk - 1, -1):
        r[i] = max(r[i], r[i + 1])
    out = [0.0] * m
    for i in range(m):
        out[(lo + i) % m] = r[i]
    return out


def family(cover_at, cycle=FRAMES, levels=4):
    """n frames of {(x, y): coverage} for one family: cover_at(k) gives the raw sampled
    coverage at frame k (k < cycle; the motion repeats every `cycle` frames)."""
    raw = [cover_at(k) for k in range(cycle)]
    pix = set().union(*raw)
    out = [dict() for _ in range(cycle)]
    for q in pix:
        seq = unimodal([raw[k].get(q, 0.0) for k in range(cycle)])
        for k in range(cycle):
            a = round(min(1.0, seq[k]) * levels) / levels
            if a > 0:
                out[k][q] = a
    return [out[k % cycle] for k in range(FRAMES)]


def sample(x, y, inside):
    got = 0
    for i in range(FSUB):
        for j in range(FSUB):
            if inside(x + (i + 0.5) / FSUB, y + (j + 0.5) / FSUB):
                got += 1
    return got / FSUB / FSUB


def dash_cover(k):
    out = {}

    def inside(px, py):
        if py <= H + 0.2:
            return False
        s, d = road_at(px, py)
        return abs(d) <= 0.17 and (s + STEP * k) % DASH[0] < DASH[1]
    for y in range(H + 1, N):
        xc = VPX + (0.0 - D_CAM) * (y + 0.5 - H) / VIEW.eye
        for x in range(int(xc) - 3, int(xc) + 4):
            a = sample(x, y, inside)
            if a:
                t = (y - H) / (N - H)
                out[(x, y)] = min(1.0, a * (1.3 + t))
    return out


POLE_D = -9.0
POLE_H = 7.6
ARM_H = 7.0


def pole_places(k):
    """The poles' distances ahead at frame k: one every PERIOD metres."""
    return [s for s in (j * PERIOD + 6.0 - STEP * k for j in range(30)) if s > 2.0]


def pole_cover(k):
    """Telephone poles on the right shoulder: a post with a crossarm near its top."""
    out = {}
    for s in pole_places(k):
        sc = scale_at(s, POLE_D)
        bx, by = proj(s, POLE_D)
        if bx > N + 3:
            continue
        w = max(0.3, 0.32 * sc)
        ty = proj(s, POLE_D, POLE_H)[1]
        ay = proj(s, POLE_D, ARM_H)[1]
        th = max(0.3, 0.16 * sc)
        aw = 1.0 * sc

        def inside(px, py, bx=bx, by=by, ty=ty, ay=ay, w=w, th=th, aw=aw):
            return ((ty <= py <= by and abs(px - bx) <= w / 2) or
                    (abs(py - ay) <= th / 2 and abs(px - bx) <= aw))
        for y in range(int(ty) - 1, int(by) + 2):
            for x in range(int(bx - aw) - 1, int(bx + aw) + 2):
                if 0 <= x < N and 0 <= y < N:
                    a = sample(x, y, inside)
                    if a:
                        out[(x, y)] = max(out.get((x, y), 0), min(1.0, a * 1.4))
    return out


def wires(f, art):
    """The wires: from the crossarms' ends to the vanishing point, still (they run along the
    poles as the poles slide along them)."""
    for dd in (-0.9, 0.9):
        x0, y0 = proj(18.0, POLE_D + dd, ARM_H + 0.1)
        x1, y1 = proj(3000.0, POLE_D + dd, ARM_H + 0.1)
        for (x, y) in fk.line(x0, y0, x1, y1):
            if 0 <= x < N and 0 <= y < N and y < H:
                f[(x, y)] = mix(f.get((x, y)) or sky_at(x, y, art), '#3A2030', 0.5)


def scrub_list():
    """Sagebrush and creosote, one period's worth, repeated every PERIOD metres: (s, d, size,
    sage?, seed)."""
    rnd = random.Random(11)
    out = []
    for side, n, lo, hi in ((-1, 4, LANE + 1.2, 12.0), (1, 3, LANE + 1.5, 30.0)):
        for i in range(n):
            s = (i + rnd.random() * 0.8) * PERIOD / n
            d = side * (lo + rnd.random() * (hi - lo))
            out.append((s, d, 0.6 + rnd.random() * 0.4, rnd.random() < 0.6, rnd.randrange(1000)))
    return out


SCRUB = scrub_list()


def bush_parts(size, sage, seed):
    """A clump's shape as domes (u, r, h) in metres: sagebrush a low rounded mound of a few
    domes, creosote a taller, looser, upright clump."""
    rnd = random.Random(seed)
    if sage:
        return [(0.0, 0.55 * size, 0.75 * size), (-0.45 * size, 0.38 * size, 0.5 * size),
                (0.42 * size, 0.36 * size, 0.55 * size)]
    return [(0.0, 0.35 * size, 1.5 * size), (-0.35 * size, 0.28 * size, 1.1 * size),
            (0.33 * size, 0.26 * size, 1.25 * size + 0.1 * rnd.random())]


def scrub_cover(i, shadow=False):
    s0, d, size, sage, seed = SCRUB[i]
    parts = bush_parts(size, sage, seed)

    def at(k):
        out = {}
        for j in range(-1, 30):
            s = s0 + j * PERIOD - STEP * k
            if s < 3.0:
                continue
            sc = scale_at(s, d)
            bx, by = proj(s, d)
            if bx < -12 or bx > N + 12 or by > N + 4:
                continue
            if shadow:
                L = 6.0 * size

                def inside(px, py):
                    if py <= H + 0.3:
                        return False
                    ss, dd = road_at(px, py)
                    t = (s - ss) / L
                    return 0.0 <= t <= 1.0 and abs(dd - d) <= 0.55 * size * (1 - 0.6 * t)
                xs = [proj(max(1.0, s - L), d + e)[0] for e in (-size, size)] + [bx - 2, bx + 2]
                y0, y1 = int(by) - 1, int(min(N - 1, proj(max(1.0, s - L), d)[1] + 1))
                x0, x1 = int(min(xs)) - 1, int(max(xs)) + 2
            else:
                ps = [(bx + u * sc, by, max(0.4, r * sc), max(0.4, h * sc)) for (u, r, h) in parts]

                def inside(px, py, ps=ps):
                    for (cx, cy, rx, hy) in ps:
                        uu, ww = (px - cx) / rx, (cy - py) / hy
                        if ww >= -0.12 and uu * uu + ww * ww <= 1.0:
                            return True
                    return False
                x0 = int(min(p[0] - p[2] for p in ps)) - 1
                x1 = int(max(p[0] + p[2] for p in ps)) + 2
                y0 = int(min(p[1] - p[3] for p in ps)) - 1
                y1 = int(by) + 2
            for y in range(max(0, y0), min(N, y1 + 1)):
                for x in range(max(0, x0), min(N, x1 + 1)):
                    a = sample(x, y, inside)
                    if a:
                        out[(x, y)] = max(out.get((x, y), 0), min(1.0, a * 1.3))
        return out
    return at


_FAMILIES = {}


def families():
    """Every moving family's frames, worked out once for both versions."""
    if not _FAMILIES:
        _FAMILIES['dash'] = family(dash_cover, cycle=int(FRAMES * DASH[0] / PERIOD))
        _FAMILIES['pole'] = family(pole_cover)
        for i in range(len(SCRUB)):
            _FAMILIES[('shadow', i)] = family(scrub_cover(i, True), levels=3)
            _FAMILIES[('scrub', i)] = family(scrub_cover(i))
    return _FAMILIES


DASH_COL = '#F2C860'
POLE_COL = '#2A1A22'
SCRUB_SHADOW = '#2C1E36'


def lay_family(f, frames, k, colour, strength=1.0, behind=None):
    for q, a in frames[k].items():
        under = f.get(q) or (behind(*q) if behind else None)
        if under:
            f[q] = mix(under, colour, a * strength)


def scrub_colour(i):
    sage = SCRUB[i][3]
    return hexof('fr_road_sage', 3.6) if sage else hexof('fr_road_sage', 2.2)


# ---- the motel sign and the motel, far ahead on the left

def star_pixels(cx, cy, R, r):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    out = set()
    for y in range(int(cy - R) - 1, int(cy + R) + 2):
        for x in range(int(cx - R) - 1, int(cx + R) + 2):
            if _inside(x + 0.5, y + 0.5, pts):
                out.add((x, y))
    return out, pts


def _inside(px, py, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > py) != (y1 > py) and px < (x1 - x0) * (py - y0) / (y1 - y0) + x0:
            c = not c
    return c


SIGN_CX = 58
STAR = star_pixels(SIGN_CX + 0.5, 5.6, 4.9, 2.1)
# the arrow: a tall board under the star, its foot an arrowhead pointing down at the motel
ARROW_ROWS = {11: (-2, 2), 12: (-3, 3)}
ARROW_ROWS.update({y: (-3, 3) for y in range(13, 24)})
ARROW_ROWS.update({24: (-4, 4), 25: (-4, 4), 26: (-3, 3), 27: (-2, 2), 28: (-1, 1), 29: (0, 0)})
SIGN_POLE_X = SIGN_CX


def arrow_pixels():
    return {(SIGN_CX + x, y) for y, (x0, x1) in ARROW_ROWS.items() for x in range(x0, x1 + 1)}


ARROW_PX = arrow_pixels()
# the neon inside it: a pale tube down the board and a chevron in the head
NEON = ({(SIGN_CX, y) for y in range(14, 25)} |
        {(SIGN_CX - 1, 24), (SIGN_CX + 1, 24), (SIGN_CX - 2, 23), (SIGN_CX + 2, 23), (SIGN_CX, 26)})


def outline(px):
    return sorted(p for p in px if any((p[0] + dx, p[1] + dy) not in px
                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))


def bulbs():
    """The bulbs: every other pixel round the arrow's outline and the star's, in order round
    each so the chase runs along them."""
    out = []
    for px, (cx, cy) in ((ARROW_PX, (SIGN_CX + 0.5, 20.0)), (STAR[0], (SIGN_CX + 0.5, 5.6))):
        ring = outline(px)
        ring.sort(key=lambda p: math.atan2(p[1] + 0.5 - cy, p[0] + 0.5 - cx))
        out += ring[::2]
    return [q for q in out if not paint_kit_near(q)]


def paint_kit_near(q):
    return fk.near_calm(*q)


BULBS = bulbs()
BULB_ON = '#FFF6D2'
BULB_OFF = '#9A5236'


def sign(f):
    """The sign's still parts: its pole, the arrow board in red with its neon, the star in
    gold, and a soft glow round it all."""
    shape = ARROW_PX | STAR[0]
    for (x, y) in {(x + dx, y + dy) for (x, y) in shape for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - shape:
        if 0 <= x < N and 0 <= y < N and not fk.near_calm(x, y):
            f[(x, y)] = mix(f[(x, y)], '#FF9A5A', 0.16)
    for y in range(10, 11):
        f[(SIGN_POLE_X, y)] = '#3A2228'
    for y in range(30, H + 1):
        f[(SIGN_POLE_X, y)] = '#2A1A22'
    for (x, y) in ARROW_PX:
        f[(x, y)] = '#C23A3C' if x >= SIGN_CX else '#9A2A36'
    for q in NEON:
        f[q] = '#FFD0B8'
    for (x, y) in STAR[0]:
        f[(x, y)] = '#F6CA50' if x >= SIGN_CX else '#D89A3A'
    for q in BULBS:
        f[q] = BULB_OFF


def bulbs_lit(f, k):
    nb = len(BULBS)
    for i, q in enumerate(BULBS):
        b = 0.5 - 0.5 * math.cos(2 * math.pi * (k / FRAMES - 3 * i / nb))
        f[q] = mix(BULB_OFF, BULB_ON, round(b * 5) / 5)


def motel(f):
    """A low motel far ahead on the right, at the sign's foot: a long flat roof, a row of
    doors, two windows warm with lamplight."""
    for x in range(50, N):
        f[(x, H - 3)] = '#7A4440'
        for y in range(H - 2, H + 1):
            f[(x, y)] = '#8A5448' if y < H else '#5A3438'
        if x % 3 == 0:
            f[(x, H - 1)] = '#3A2228'
            f[(x, H)] = '#3A2228'
    for x in (52, 61):
        f[(x, H - 1)] = fk.LANTERN[1]


# ---- the car: a small model of our own, ray-cast in the road's perspective

# Car-local coordinates, metres before CAR_K: a along the car from the rear bumper, b to its
# right, h up. A generic open two-seater: a long flat rear deck, an open cockpit with a bench
# seat, a raked windshield, a long hood; round tail lamps, a chrome bumper, white-wall tyres.
CAR_K = 1.15
CAR_S = 4.6              # the rear bumper's distance ahead, m
CAR_D = 1.8              # the car's centre, m right of the centre line (the right lane)
BODY_W = 0.98
WHEELS = ((0.85, 1), (3.9, 1), (0.85, -1), (3.9, -1))
WHEEL_R, WHEEL_H = 0.38, 0.38


def _box(o, dv, lo, hi):
    """Slab test: (t, axis, sign) of where the ray o + t dv enters the box, or None."""
    t0, t1, ax, sg = -1e9, 1e9, -1, 0
    for i in range(3):
        if abs(dv[i]) < 1e-12:
            if not lo[i] <= o[i] <= hi[i]:
                return None
            continue
        a, b = (lo[i] - o[i]) / dv[i], (hi[i] - o[i]) / dv[i]
        s = -1 if a < b else 1
        if a > b:
            a, b = b, a
        if a > t0:
            t0, ax, sg = a, i, s
        t1 = min(t1, b)
    if t0 > t1 or t1 < 0 or t0 < 0:
        return None
    return t0, ax, sg


def _sphere(o, dv, c, r):
    oc = [o[i] - c[i] for i in range(3)]
    A = sum(v * v for v in dv)
    B = 2 * sum(oc[i] * dv[i] for i in range(3))
    C = sum(v * v for v in oc) - r * r
    disc = B * B - 4 * A * C
    if disc < 0:
        return None
    t = (-B - math.sqrt(disc)) / (2 * A)
    return t if t > 0 else None


def _wheel(o, dv, ac, side):
    """A wheel: its tread (a cylinder across b) and its outer face, a disc at its outer side."""
    b_in, b_out = (0.70, 0.93) if side > 0 else (-0.93, -0.70)
    best = None
    # the tread
    A = dv[0] ** 2 + dv[2] ** 2
    B = 2 * ((o[0] - ac) * dv[0] + (o[2] - WHEEL_H) * dv[2])
    C = (o[0] - ac) ** 2 + (o[2] - WHEEL_H) ** 2 - WHEEL_R ** 2
    disc = B * B - 4 * A * C
    if A > 0 and disc >= 0:
        t = (-B - math.sqrt(disc)) / (2 * A)
        if t > 0 and b_in <= o[1] + t * dv[1] <= b_out:
            best = (t, 'tread')
    # its two side faces: the outer one carries the hubcap, the inner one is plain tyre wall
    if abs(dv[1]) > 1e-12:
        for bf, kind in ((b_out, 'face') if side > 0 else (b_in, 'face'), (b_in, 'wall') if side > 0 else (b_out, 'wall')):
            t = (bf - o[1]) / dv[1]
            if t > 0:
                pa, ph = o[0] + t * dv[0] - ac, o[2] + t * dv[2] - WHEEL_H
                if pa * pa + ph * ph <= WHEEL_R ** 2 and (best is None or t < best[0]):
                    best = (t, kind)
    return best


PRIMS = [
    # name, lo (a, b, h), hi
    ('deck', (0.0, -BODY_W, 0.50), (1.15, BODY_W, 0.90)),
    ('hood', (3.05, -BODY_W, 0.50), (5.0, BODY_W, 0.86)),
    ('door_r', (1.15, 0.80, 0.50), (3.05, BODY_W, 0.90)),
    ('door_l', (1.15, -BODY_W, 0.50), (3.05, -0.80, 0.90)),
    ('floor', (1.15, -0.80, 0.50), (3.05, 0.80, 0.58)),
    ('boot', (1.15, -0.80, 0.50), (1.45, 0.80, 1.00)),       # the folded top under its cover
    ('seat', (1.95, -0.78, 0.50), (2.12, 0.78, 1.04)),
    ('cushion', (2.12, -0.78, 0.50), (2.60, 0.78, 0.64)),
    ('torso_l', (2.02, -0.66, 0.64), (2.36, -0.20, 1.20)),
    ('torso_r', (2.02, 0.18, 0.64), (2.36, 0.62, 1.16)),
    ('bumper', (-0.07, -0.97, 0.46), (0.04, 0.97, 0.57)),
    ('hat', (2.0, -0.70, 1.50), (2.42, -0.16, 1.55)),        # the driver's straw hat: its brim
    ('crown', (2.08, -0.58, 1.55), (2.32, -0.28, 1.70)),
    ('screen', (2.98, -0.86, 0.86), (3.05, 0.86, 1.28)),
]
HEADS = (('head_l', (2.20, -0.43, 1.40), 0.22), ('head_r', (2.20, 0.40, 1.36), 0.22))


def car_ray(px, py):
    """What the ray through panel point (px, py) meets on the car, in car-local terms:
    (name, face, (a, b, h)) or None. The windshield is glass: it is reported as ('screen',
    ...) with what lies behind it."""
    dx, dy = (px - VIEW.cx) / VIEW.f, -(py - VIEW.horizon) / VIEW.f
    ds, dd = dx * SA + CA, dx * CA - SA
    o = ((0.0 - CAR_S) / CAR_K, (D_CAM - CAR_D) / CAR_K, VIEW.eye / CAR_K)
    dv = (ds / CAR_K, dd / CAR_K, dy / CAR_K)
    hits = []
    for name, lo, hi in PRIMS:
        r = _box(o, dv, lo, hi)
        if r:
            t, ax, sg = r
            hits.append((t, name, 'abh'[ax] + ('+' if sg > 0 else '-')))
    for name, c, r in HEADS:
        t = _sphere(o, dv, c, r)
        if t:
            hits.append((t, name, 'round'))
    for ac, side in WHEELS:
        r = _wheel(o, dv, ac, side)
        if r:
            hits.append((r[0], 'wheel_r' if side > 0 else 'wheel_l', r[1] + ('%.2f' % ac)))
    if not hits:
        return None
    hits.sort()
    t, name, face = hits[0]
    p = tuple(o[i] + t * dv[i] for i in range(3))
    # a wheel arch: the ray through the body's side inside the arch goes on to the wheel
    if name in ('deck', 'hood', 'door_l') and face == 'b-':
        for ac, side in WHEELS:
            if side < 0 and (p[0] - ac) ** 2 + (p[2] - WHEEL_H) ** 2 < 0.46 ** 2:
                rest = [h for h in hits[1:] if h[1] == 'wheel_l']
                if rest:
                    t, name, face = rest[0]
                    p = tuple(o[i] + t * dv[i] for i in range(3))
                else:
                    return ('well', 'b-', p)
    if name == 'screen':
        rest = [h for h in hits[1:] if h[1] != 'screen']
        behind = None
        if rest:
            t2, n2, f2 = rest[0]
            behind = (n2, f2, tuple(o[i] + t2 * dv[i] for i in range(3)))
        return ('screen', face, p, behind)
    return (name, face, p)


TEAL = 'fr_road_teal'
CHROME = '#E6DCC8'
CHROME_HI = '#FFF6DE'
CHROME_LO = '#8A7E74'


def car_colour(hit, wheel_pose):
    """The colour of a car hit: the low sun is ahead, so the back of the car is in its own
    shade, lit by the sky; the left flank (toward us) takes the light at a graze and the flat
    tops catch the sunset's gold."""
    if hit[0] == 'screen':
        face, p, behind = hit[1], hit[2], hit[3]
        a, b, h = p
        if abs(b) > 0.78 or h > 1.24:
            return CHROME if b < 0 else CHROME_LO          # its chrome frame
        under = car_colour(behind, wheel_pose) if behind else '#F0A868'
        return mix(under, '#FFD49A', 0.35)
    name, face, p = hit
    a, b, h = p
    if name in ('deck', 'hood', 'door_r', 'door_l'):
        if face == 'a-':                                    # the rear panel
            for sb in (-1, 1):                              # round tail lamps
                dl = math.hypot((b - sb * 0.70) / 1.0, (h - 0.76) / 1.0)
                if dl < 0.07:
                    return '#FF8A66'
                if dl < 0.135:
                    return '#C02A2C'
            if h > 0.86:
                return hexof(TEAL, 6.6)                     # the deck's rounded edge, catching the sky
            if 0.66 <= h <= 0.70 and abs(b) < 0.5:
                return CHROME_LO                            # a chrome strip across the lid's lip
            return hexof(TEAL, 3.3 + 0.8 * (h - 0.5))
        if face == 'b-' and name != 'door_r':               # the left flank, toward us
            if 0.66 <= h <= 0.72:
                return CHROME_HI if a > 2.2 else CHROME      # the side trim
            if h > 0.86:
                return hexof(TEAL, 8.4)
            return hexof(TEAL, 5.6 - 1.2 * (0.6 - h) / 0.1 if h < 0.6 else 5.6)
        if face == 'h+':                                    # the tops: deck, door tops, hood
            if name in ('door_r', 'door_l'):
                return hexof(TEAL, 8.6) if name == 'door_l' else hexof(TEAL, 7.0)
            if name == 'deck' and abs(a - 0.65) < 0.05:
                return hexof(TEAL, 5.2)                     # the lid's seam
            c = hexof(TEAL, 5.8 if name == 'deck' else 6.8)
            return mix(c, '#F6C27A', 0.22 if name == 'deck' else 0.4)
        if face in ('b-', 'b+'):                            # the inside of the far door, across the cockpit
            return hexof(TEAL, 4.2)
        return hexof(TEAL, 4.0)
    if name == 'floor':
        return '#3A2A2E'
    if name == 'boot':
        return '#E8D2A8' if face == 'h+' else '#B89A78'       # the folded top's cream cover
    if name in ('seat', 'cushion'):
        return '#F4E8D2' if face == 'h+' else ('#B8A890' if face == 'a-' else '#DCCCB0')   # ivory leather
    if name == 'torso_l':
        return '#E8E4DA' if face != 'a-' else '#B8B4B0'      # a white shirt
    if name == 'torso_r':
        return '#F2A23A' if face != 'a-' else '#C8762A'      # a marigold blouse
    if name == 'head_l':
        return '#3A2418'                                    # dark hair under the hat
    if name in ('hat', 'crown'):
        if name == 'crown' and face == 'a-' and h < 1.6:
            return '#7A3A2A'                                # the hat's band
        return '#F0DCA8' if face == 'h+' else '#C8AC78'
    if name == 'head_r':
        return '#E8584A' if h > 1.2 else '#B83A36'           # a coral headscarf
    if name == 'bumper':
        if face == 'h+':
            return CHROME_HI
        return CHROME if h > 0.39 else CHROME_LO
    if name == 'well':
        return '#140E14'
    if name.startswith('wheel'):
        if face.startswith('tread'):
            # the tread's grooves turn with the wheel, in held poses
            ac = float(face[5:])
            ang = math.atan2(h - WHEEL_H, a - ac)
            g = (ang * 3 / math.pi + wheel_pose / 3.0) % 1.0
            return '#4A4048' if g < 0.34 else '#2A2230'
        if face.startswith('wall'):
            return '#1E1820'
        ac = float(face[4:])
        r = math.hypot(a - ac, h - WHEEL_H)
        if r < 0.08:
            return CHROME
        if r < 0.19:
            ang = math.atan2(h - WHEEL_H, a - ac) + wheel_pose * 2 * math.pi / 9
            return '#B4A898' if math.cos(3 * ang) > 0 else '#5E5652'   # a three-spoke cap, turning
        return '#16101A'
    return '#FF00FF'


CAR_SUB = 3


BODY_PARTS = ('deck', 'hood', 'door_r', 'door_l', 'bumper', 'well', 'screen')


def render_car(wheel_pose):
    """The car at one wheel pose: {(x, y): colour}, a pixel the car's when most of it is.
    Each pixel takes the colour most of its samples see (the centre counting double), never
    a blend; the body's edge is then darkened a little toward a deep teal-black."""
    out, part = {}, {}
    for y in range(34, N):
        for x in range(0, N):
            cols, names = {}, {}
            n_car = 0
            for i in range(CAR_SUB):
                for j in range(CAR_SUB):
                    hit = car_ray(x + (i + 0.5) / CAR_SUB, y + (j + 0.5) / CAR_SUB)
                    if hit is None:
                        continue
                    n_car += 1
                    c = car_colour(hit, wheel_pose)
                    w = 2 if (i == 1 and j == 1) else 1
                    cols[c] = cols.get(c, 0) + w
                    names[c] = hit[0]
            if n_car * 2 > CAR_SUB * CAR_SUB:
                c = max(cols, key=cols.get)
                out[(x, y)], part[(x, y)] = c, names[c]
    edge = {}
    for (x, y), c in out.items():
        if any((x + dx, y + dy) not in out for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            if part[(x, y)] in BODY_PARTS:
                edge[(x, y)] = mix(c, '#0A1418', 0.4)
    out.update(edge)
    return out


def car_point(a, b, h):
    """Panel point of a car-local point."""
    return proj(CAR_S + a * CAR_K, CAR_D + b * CAR_K, h * CAR_K)


SCARF = ['#FFC0A4', '#FF7E62', '#E2524A']


def scarf(f, pose):
    """The passenger's long coral scarf, streaming back from her neck over the rear deck in
    the wind of the drive: a ribbon with a wave running down it, in three held poses."""
    ph = pose / 3.0
    prev = None
    for i in range(41):
        u = i / 40
        a = 2.12 - 1.1 * u
        b = 0.52 + 0.85 * u
        h = 1.28 + 0.38 * u + 0.12 * u * math.sin(2 * math.pi * (1.3 * u - ph))
        w = 0.03 * (1 - 0.4 * u)
        top, bot = car_point(a, b, h + w), car_point(a, b, h - w)
        twist = math.cos(2 * math.pi * (1.4 * u - ph))
        col = SCARF[0] if twist > 0.35 else SCARF[1] if twist > -0.5 else SCARF[2]
        for (x, y) in fk.line(top[0], top[1], bot[0], bot[1]):
            f[(x, y)] = col
        if prev:
            for (x, y) in fk.line(prev[0], prev[1], top[0], top[1]):
                f[(x, y)] = col
        prev = top


_CAR_CACHE = {}


def car(f, k, wheel_pose, scarf_pose):
    if wheel_pose not in _CAR_CACHE:
        _CAR_CACHE[wheel_pose] = render_car(wheel_pose)
    f.update(_CAR_CACHE[wheel_pose])
    scarf(f, scarf_pose)


def car_area():
    """Every pixel the car covers, in any pose."""
    if 0 not in _CAR_CACHE:
        _CAR_CACHE[0] = render_car(0)
    return set(_CAR_CACHE[0])


DUST = '#E8B880'


def dust_veil():
    """A little dust off the tyres, trailing back toward us and out, fading once per pixel."""
    rl = car_point(0.85, -0.85, 0.0)
    rr = car_point(0.85, 0.85, 0.0)
    puffs = []
    for j, s in enumerate(fk._even(4, FRAMES, 21)):
        puffs.append(fk.puff(s, rr[0] + 1.0, rr[1] - 1.0, 16, 1.6, 1.0, vx=0.32, vy=0.12, grow=0.1,
                             peak=0.42, colour=DUST))
    for j, s in enumerate(fk._even(3, FRAMES, 22)):
        puffs.append(fk.puff(s, rl[0] - 1.0, rl[1] - 0.5, 14, 1.4, 0.9, vx=-0.28, vy=0.14, grow=0.09,
                             peak=0.32, colour=DUST))
    body = car_area()
    v = fk.veil_frames(puffs, FRAMES, levels=5, keep=lambda x, y: (x, y) not in body and y > H + 2)
    bad = fk.veil_problems(v, FRAMES)
    if bad:
        raise ValueError(f'dust breaks the veil rule: {bad[:4]}')
    return v


# ---- the versions

_STILL = {}


def compose_frame(art, k):
    """The whole picture at frame k, as {(x, y): colour} (the sky included)."""
    if art not in _STILL:
        f = {}
        for y in range(N):
            for x in range(N):
                f[(x, y)] = sky_at(x, y, art)
        if art:
            clouds(f)
        sun_disc(f)
        land(f, art)
        motel(f)
        ground(f)
        sign(f)
        _STILL[art] = f
    fam = families()
    wheel = fk.held(FRAMES, [0, 1, 2] * 8, 2, speed_ms=SPEED)
    scarf_p = fk.held(FRAMES, [0, 1, 2] * 4, 4, speed_ms=SPEED)
    f = dict(_STILL[art])
    lay_family(f, fam['dash'], k, DASH_COL)
    for i in range(len(SCRUB)):
        lay_family(f, fam[('shadow', i)], k, SCRUB_SHADOW, 0.45)
    order = sorted(range(len(SCRUB)), key=lambda i: -((SCRUB[i][0] - STEP * k) % PERIOD))
    for i in order:
        lay_family(f, fam[('scrub', i)], k, scrub_colour(i))
    lay_family(f, fam['pole'], k, POLE_COL)
    wires(f, art)
    car(f, k, wheel[k], scarf_p[k])
    if 'dust' not in _FAMILIES:
        _FAMILIES['dust'] = dust_veil()
    f = fk.lay_veil(f, _FAMILIES['dust'][k])
    bulbs_lit(f, k)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def _luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def steady(frames, delta=6.0, short=4, skip=()):
    """Where two moving things cross (a clump over another's shadow, a pole past a clump), a
    pixel could brighten and dim (or dim and brighten) again within a moment. For each pixel,
    an excursion between two opposite turns (each a luma change of `delta` or more) under
    `short` frames apart is held out: those frames keep the colour before it. Repeats until
    none is left. Returns the number of pixels it changed."""
    n = len(frames)
    changed = set()
    for q in set().union(*frames) - set(skip):
        for _ in range(16):
            cs = [f.get(q) for f in frames]
            if any(c is None for c in cs):
                break
            lu = [_luma(c) for c in cs]
            turns = []
            for k in range(n):
                d = lu[(k + 1) % n] - lu[k]
                if abs(d) >= delta and (not turns or turns[-1][1] != (d > 0)):
                    turns.append((k, d > 0))
            if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
                turns = turns[1:]
            bad = None
            m = len(turns)
            for i in range(m if m >= 2 else 0):
                ka, kb = turns[i][0], turns[(i + 1) % m][0]
                if kb <= ka:
                    kb += n
                if kb - ka < short:
                    bad = (ka, kb)
                    break
            if not bad:
                break
            ka, kb = bad
            for k in range(ka + 1, kb + 1):
                frames[k % n][q] = cs[ka % n]
            changed.add(q)
    return len(changed)


def paint(v):
    paint_sky(v)
    frames = [compose_frame(v.art, k) for k in range(v.n)]
    skip = car_area() | set(BULBS)
    for pose in range(3):
        sf = {}
        scarf(sf, pose)
        skip |= set(sf)
    held_px = steady(frames, skip=skip)
    print(f"{'art' if v.art else 'face'}: steady() held {held_px} px through a quick crossing")
    fk.press(v, frames, 'road', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    fk.review(SLUG, face_keys=(0, 12, 24, 36), art_keys=(0, 12, 24, 36))
    fk.crop_view(SLUG, (22, 34, 63, 58), range(0, 12), 'face', scale=8, name='crop-car.png')
    fk.crop_view(SLUG, (52, 0, 63, 31), range(0, 48, 4), 'face', scale=8, name='crop-sign.png')
    fk.crop_view(SLUG, (0, 38, 40, 63), range(0, 48, 4), 'face', scale=6, name='crop-road.png')
    fk.finish(problems, code)
