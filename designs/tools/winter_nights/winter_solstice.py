"""winter-solstice: Longest Night. Stonehenge on the evening of the winter
solstice, seen from the north-east along its axis, from the rise of the hill.
The great trilithon stands on the axis with a lintel of snow, the inner
horseshoe either side of it (whole on the left; on the right a stone with its
tenon bare, its partner snapped off and their lintel lying in the grass), and
the near side of the outer circle with its lintels framing the picture, open
over the entrance where the Slaughter Stone lies in the snow. Beyond the ring,
snowfields shine under the afterglow up to the dark downs and their barrows.

The sun's last sliver sits on the downs in the gap between the great
trilithon's uprights. Its light runs through the gap and the slots between the
stones across the frost toward the viewer, rose-gold between long blue shadows.
The sliver shimmers, the afterglow and a sun pillar breathe above it, the
stones' sun-facing edges glow, frost glints in the light, a pair of jackdaws
wheels over the stones, and the first stars come out one by one beside the
clock. The art version fills the clock's space with the rest of the evening:
a young crescent moon with earthshine, the evening planet, thin clouds still
lit from below, the sun pillar rising above the lintel, more stars, and three
jackdaws.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, N, mix, rgb, noise  # noqa: E402
from night_kit import lum  # noqa: E402

SLUG = 'winter-solstice'
FR = 16
SPEED = 200
META = {"title": "Longest Night", "category": "holidays",
        "description": "At Stonehenge on the longest night, the great trilithon frames the last sliver of the "
                       "midwinter sunset as the first stars come out over the frost. "
                       "#wintersolstice #stonehenge #pixelart"}

H = 43            # the far horizon: the first row of land
SUN_X = 32        # the sun sets on the ring's axis, in the great trilithon's gap
SUN = (SUN_X, H + 1.4, 3.9)    # disc centre and radius: only its top sliver clears the downs

# Colours the ground and stones add where the low sun reaches them.
SUNSET_TINT = '#8A4416'     # rose-gold on sunlit frost
RIM_TINT = '#B8501C'        # the sun's rim on a stone's edge


# ---- pieces other dusk designs can reuse (skating-pond, sledding-hill)

def dusk_stops(horizon, stops=wk.SKY_DUSK, top=26, last=58):
    """The kit's dusk sky with everything below the shared top rows pressed into
    top..horizon, so its warm band reaches the horizon of a picture whose land starts
    above the bottom of the panel. Stops past `last` are left to the sun's own glow."""
    kept = [(y, c) for y, c in stops if y <= last]
    end = kept[-1][0]
    return [(y if y <= top else top + (y - top) * (horizon - top) / (end - top), c) for y, c in kept]


def sky_colour(stops, x, y, glow=None, k=None):
    """The sky at (x, y): the stops' gradient, plus a warm glow around the sun
    glow = (gx, gy, rx, ry, colour, strength(k), pillar): pillar (0..1) adds a sun
    pillar, the column of light ice crystals raise above a winter sun."""
    c = wk.stops_colour(stops, y)
    if glow:
        gx, gy, rx, ry, gc, s = glow[:6]
        a = s(k) if callable(s) else s
        d = math.hypot((x - gx) / rx, (y - gy) / ry)
        if d < 1:
            c = mix(c, gc, min(1.0, a * (1 - d) ** 1.7))
        pillar = glow[6] if len(glow) > 6 else 0
        if pillar and y < gy:
            w = max(0.0, 1 - abs(x - gx) / 1.6)
            h = max(0.0, 1 - (gy - y) / (pillar * 30.0))
            if w > 0 and h > 0:
                c = mix(c, '#FFE6B0', min(1.0, 0.55 * a * w * h ** 1.3))
    return c


def paint_sky(v, stops, y1=N - 1, glow=None):
    """The sky in the backdrop, rows 0..y1, as it is in frame 0."""
    for y in range(0, y1 + 1):
        for x in range(N):
            v.back.put(x, y, C(sky_colour(stops, x, y, glow, 0)))


def breathing_sky(v, stops, glow, y_max, covered):
    """The sky pixels the breathing glow changes from frame to frame: a `light` layer
    of only those pixels, never near the clock on the face."""
    out = [dict() for _ in range(v.n)]
    gx, gy, rx, ry = glow[:4]
    for y in range(max(0, int(gy - ry) - 1), y_max + 1):
        for x in range(max(0, int(gx - rx) - 1), min(N, int(gx + rx) + 2)):
            if (x, y) in covered or (not v.art and wk.near_calm(x, y)):
                continue
            cs = [sky_colour(stops, x, y, glow, k) for k in range(v.n)]
            if len(set(cs)) > 1:
                for k in range(v.n):
                    out[k][(x, y)] = cs[k]
    return out


def stars_coming_out(n, points, seed=13, colours=('#FFFFFF', '#E4EAFF', '#AEB8E0', '#6E78A8'), show=0.7):
    """Stars that come out one at a time across the loop: star i rises from nothing to
    full at its own frame (spread evenly over the loop), holds a twinkle, and sinks
    again, showing for `show` of the loop. Returns n frames."""
    rnd = random.Random(seed)
    order = list(range(len(points)))
    rnd.shuffle(order)
    out = [dict() for _ in range(n)]
    span = max(3, int(round(n * show)))
    for rank, i in enumerate(order):
        x, y = points[i]
        start = int(round(rank * n / max(1, len(points))))
        for j in range(span):
            k = (start + j) % n
            u = j / (span - 1)
            env = math.sin(math.pi * u) ** 0.7     # rise, hold, sink
            tw = 0.85 + 0.15 * math.cos(2 * math.pi * (j / 3.0 + rnd.random() * 0.2))
            lv = env * tw
            c = colours[0] if lv > 0.8 else colours[1] if lv > 0.55 else colours[2] if lv > 0.3 else colours[3]
            out[k][(x, y)] = c
    return out


def wheeling_birds(n, cx, cy, rx, ry, flock=((0, 0),), phase=0.0, colour='#141220', flap=4, clear=()):
    """Birds circling lazily on an ellipse (centre, radii) as a little flock: each keeps
    its offset from the first (jackdaws fly in pairs), so they never run into one another,
    their wings beating up and down out of step (`flap` frames a beat). A closed path,
    so the loop is seamless. `clear`: pixels a bird must never cross (the stones), checked
    rather than clipped, since a clipped bird reads as a speck. Returns n frames."""
    up = ((-1, -1), (0, 0), (1, -1))       # a V
    down = ((-1, 1), (0, 0), (1, 1))       # wings swept down
    out = [dict() for _ in range(n)]
    for k in range(n):
        a = 2 * math.pi * (k / n + phase)
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        for b, (ox, oy) in enumerate(flock):
            xi, yi = int(round(x + ox)), int(round(y + oy))
            pose = up if ((k + b * flap // 2 + b) // (flap // 2)) % 2 == 0 else down
            for dx, dy in pose:
                p = (xi + dx, yi + dy)
                assert p not in clear and 0 <= p[0] < N, ('bird crosses', p, k)
                out[k][p] = colour
    return out


def low_sun_light(footprints, horizon=H, sun_x=SUN_X, spread=tuple(range(-5, 6)), y1=N - 1):
    """How much of the low sun reaches each ground pixel (0..1): light comes along the
    ground straight from the sun, so a stone's shadow runs from its footprint
    (x0, x1, base_y) toward the viewer, widening away from the sun as the ground
    nears. Sampled across the sun's width (`spread`, half-pixel steps) for soft edges."""
    lit = {}
    for y in range(horizon, y1 + 1):
        for x in range(N):
            got = 0
            for s in spread:
                vx = sun_x + s * 0.5
                r = (x + 0.5 - vx) / (y - horizon + 0.5)
                hit = False
                for (x0, x1, base) in footprints:
                    if y <= base:
                        continue
                    db = base - horizon + 0.5
                    if (x0 - vx) / db <= r <= (x1 + 1 - vx) / db:
                        hit = True
                        break
                got += 0 if hit else 1
            lit[(x, y)] = got / len(spread)
    return lit


# ---- the stones

class Stone:
    """A sarsen block in screen space: x0..x1, top..base, how far back it stands
    (0 far .. 4 near), lean (px its top shifts toward +x) and a tenon (the knob
    a missing lintel sat on)."""

    def __init__(self, x0, x1, top, base, depth, kind='upright', seed=0, cap=True, lean=0, tenon=False,
                 broken=0):
        self.x0, self.x1, self.top, self.base = x0, x1, top, base
        self.depth, self.kind, self.seed, self.cap = depth, kind, seed, cap
        self.lean, self.tenon, self.broken = lean, tenon, broken

    def pixels(self):
        pts = set()
        h = max(1, self.base - self.top)
        for y in range(self.top, self.base + 1):
            sh = int(round(self.lean * (self.base - y) / h))
            for x in range(self.x0, self.x1 + 1):
                pts.add((x + sh, y))
        if self.kind == 'upright' and self.x1 - self.x0 >= 3 and self.cap:
            # dressed but not square: the top corners worn round
            sh = self.lean
            pts.discard((self.x0 + sh, self.top))
            pts.discard((self.x1 + sh, self.top))
        if self.kind == 'lying':
            # a fallen block lying half sunk in the turf: square-ended, a corner worn off
            pts = set()
            for y in range(self.top, self.base + 1):
                for x in range(self.x0, self.x1 + 1):
                    pts.add((x, y))
            pts.discard((self.x0, self.top))
            pts.discard((self.x1, self.top))
            pts.discard((self.x1 - 1, self.top))
            return pts
        if self.broken:
            # snapped off: its top falls away in a slant (broken > 0: lower to the right)
            w = max(1, self.x1 - self.x0)
            for x in range(self.x0, self.x1 + 1):
                drop = int(round(abs(self.broken) * ((x - self.x0) / w if self.broken > 0 else (self.x1 - x) / w)))
                for y in range(self.top, self.top + drop):
                    pts.discard((x, y))
        if self.tenon:
            m = (self.x0 + self.x1) // 2 + self.lean
            pts |= {(m, self.top - 1), (m + 1, self.top - 1)} if self.x1 - self.x0 >= 3 else {(m, self.top - 1)}
        return pts

    def footprint(self):
        return (self.x0, self.x1, self.base)


# How the stone's face reads against the sky: hazier (lighter, nearer the sky's colour) the farther it stands.
BODY = {0: 4.2, 1: 2.4, 2: 2.2, 3: 1.3, 4: 1.6}


def sky_lum(stops, glow, x, y):
    return lum(rgb(sky_colour(stops, x, y, glow, 0)))


def paint_stones(v, stones, stops, glow, rim_pts):
    """Paint the stones far to near: dark backlit faces with weathered seams, lighter at
    the foot and on the side turned to the afterglow; a warm rim on edges that face the
    sun across open sky, strongest low down and near the sun, softer where the sky behind
    is already bright; and a thin snow on whatever stands open to the sky. Collects the
    rim pixels for the rim tint."""
    pl = v.base
    occ = {}
    order = sorted(stones, key=lambda s: s.depth)
    for s in order:
        for p in s.pixels():
            occ[p] = s
    for s in order:
        pts = s.pixels()
        b = BODY[s.depth]
        cx = (s.x0 + s.x1) / 2 + s.lean / 2
        toward = 1 if cx < SUN_X else -1          # +1: its right edge faces the sun
        for (x, y) in pts:
            if occ.get((x, y)) is not s or not v.free(x, y):
                continue
            st = b
            if s.kind != 'lintel' and noise(x, y // 3, 31 + s.seed) < 0.16:
                st -= 0.6                           # weathered seams
            if s.kind == 'lintel' and y == s.base:
                st -= 0.5                           # its underside, in shade
            if s.kind == 'upright':
                h = max(1, s.base - s.top)
                st += 0.7 * ((y - s.top) / h) ** 2      # the snow throws cool light up onto its foot
                w = s.x1 - s.x0
                if w >= 3 and (x - (s.x0 + s.x1 + s.lean) / 2) * toward > w / 6:
                    st += 0.45                          # the face turned toward the afterglow
            if s.kind == 'lying' and y == s.top:
                st += 0.6
            rim = 0.0
            near_sun = max(0.0, 1 - abs(x - SUN_X) / 34.0) ** 0.8
            near_sun *= max(0.0, min(1.0, (y - (H - 15)) / 9.0)) ** 1.2    # strongest low, near the sun
            for dx, dy, wgt in ((toward, 0, 1.0), (0, -1, 0.5), (0, 1, 0.3)):
                q = (x + dx, y + dy)
                if q in occ or q[1] >= H or not (0 <= q[0] < N):
                    continue
                if dy < 0 and s.cap or dy > 0 and s.kind != 'lintel':
                    continue                        # snow sits on top; only a lintel has an underside
                bright = max(0.0, min(1.0, (sky_lum(stops, glow, *q) - 0.18) / 0.3))
                a = near_sun * wgt * (1 - 0.6 * bright)   # against the brightest sky an edge reads by its dark
                rim = max(rim, a)
            if s.depth == 0:
                rim *= 0.4
            if rim > 0.08:
                st += 2.0 * rim
                rim_pts[(x, y)] = rim
            pl.put(x, y, M('stone', st, 0.8))
        if s.cap:
            for (x, y) in pts:
                ys = y - 1
                if (x, ys) in pts or (x, ys) in occ or not v.free(x, ys):
                    continue
                if s.kind == 'upright' and (x, y) not in pts:
                    continue
                ends = x in (s.x0, s.x1 + s.lean) or (s.x1 - s.x0 > 6 and x in (s.x0 + 1, s.x1 - 1))
                if ends and noise(x, ys, 17 + s.seed) < 0.35:
                    continue
                st = (6.6 if s.depth <= 2 else 7.0) - (1.2 if s.depth == 0 else 0)
                pl.put(x, ys, M('snow', st, 0.9))
                side = (x - SUN_X) * toward
                if side > -12:
                    rim_pts[(x, ys)] = 0.25


def trilithon(stones, x0, x1, gap, top, base, depth, lintel_h=3, overhang=1, seed=0):
    """Two uprights and the lintel across them; gap: the slot between the uprights."""
    w = (x1 - x0 + 1 - gap) // 2
    stones.append(Stone(x0, x0 + w - 1, top + lintel_h, base, depth, seed=seed, cap=False))
    stones.append(Stone(x1 - w + 1, x1, top + lintel_h, base, depth, seed=seed + 1, cap=False))
    stones.append(Stone(x0 - overhang, x1 + overhang, top, top + lintel_h - 1, depth, kind='lintel', seed=seed + 2))


def ring_layout():
    """The stones in screen space, far to near, and their footprints for the shadows."""
    st = []
    # the far side of the outer circle, small and hazy beyond the horseshoe
    st.append(Stone(8, 10, 42, 47, 0, seed=8, cap=False))
    st.append(Stone(3, 5, 42, 47, 0, seed=5))
    st.append(Stone(52, 54, 42, 47, 0, seed=52))
    # the great trilithon on the axis
    trilithon(st, 24, 40, 7, 28, 50, 1, lintel_h=3, seed=10)
    # the inner horseshoe: whole on the left; on the right one upright stands with its
    # tenon bare and its partner is snapped off, their lintel fallen in the grass
    trilithon(st, 12, 20, 1, 32, 51, 2, lintel_h=2, seed=20)
    st.append(Stone(43, 46, 34, 51, 2, seed=30, tenon=True))
    st.append(Stone(48, 51, 39, 51, 2, seed=31, broken=3))
    # the near side of the outer circle, open over the entrance
    st.append(Stone(-2, 2, 37, 55, 3, seed=40, cap=False))
    st.append(Stone(5, 9, 37, 54, 3, seed=41, cap=False))
    st.append(Stone(-3, 10, 35, 36, 3, kind='lintel', seed=42))
    st.append(Stone(55, 59, 37, 54, 3, seed=50, cap=False))
    st.append(Stone(62, 66, 37, 55, 3, seed=51, cap=False))
    st.append(Stone(54, 67, 35, 36, 3, kind='lintel', seed=52))
    # the fallen lintel, and the Slaughter Stone lying by the entrance
    st.append(Stone(41, 49, 53, 54, 2, kind='lying', seed=60))
    st.append(Stone(10, 20, 58, 59, 4, kind='lying', seed=61))
    foot = [s.footprint() for s in st if s.kind in ('upright', 'lying')]
    return st, foot


# ---- the land

def paint_ground(v):
    """The far downs dark against the afterglow with two round barrows on their
    skyline, the snowfields below them shining with the sunset, then the frosted
    plateau the ring stands on, bluer toward the viewer."""
    pl = v.base
    for x in range(N):
        for bx, r in ((15, 2.6), (58, 2.2)):
            if abs(x - bx) <= r:
                pl.put(x, H - 1, M('stone', 3.4, 0.5))
    for y in range(H, N):
        for x in range(N):
            d = y - H
            if d <= 1:
                pl.put(x, y, M('stone', 3.4 + d * 0.9, 0.5))
                continue
            if d <= 6:
                # far fields catching the glow: brightest under the sun
                near = max(0.0, 1 - abs(x - SUN_X) / 30.0)
                st = 5.4 + 0.25 * d - 0.9 * (1 - near)
                pl.put(x, y, C(mix(wk.ramp_colour('snow', st), '#F0A070', 0.55 * near * (1 - d / 8))))
                continue
            st = 5.4 - 0.15 * (d - 7)
            st += 0.3 * math.sin(x / 4.0 + y * 1.3) * noise(x // 5, y // 2, 7)
            st -= 1.1 * max(0.0, math.hypot((x - SUN_X) / 34.0, (y - N) / 16.0 + 0.2) - 0.55)
            pl.put(x, y, M('snow', st, 0.8))


# ---- the sun

def sun_frames(n):
    """The last sliver on the downs: it holds, its limb shimmering in the cold air."""
    sx, sy, r = SUN
    out = []
    for k in range(n):
        u = k / n
        d = {}
        for y in range(H - 3, H):
            for x in range(SUN_X - 5, SUN_X + 6):
                wob = 0.35 * math.sin(2 * math.pi * (2 * u + y * 0.37))
                dd = math.hypot(x + 0.5 - (sx + 0.5) - wob, y + 0.5 - sy)
                if dd <= r:
                    core = dd < r - 1.4
                    shimmer = 0.5 + 0.5 * math.sin(2 * math.pi * (u * 2 + x * 0.23))
                    if core:
                        c = wk.LAMP[0]
                    elif shimmer > 0.5:
                        c = wk.LAMP[1]
                    else:
                        c = wk.LAMP[2]
                    d[(x, y)] = c
        out.append(d)
    return out


def breath(n, depth=0.12, seed=0.0):
    """A slow swell once a loop: 1 at its brightest, 1 - depth at its dimmest; seed shifts it."""
    def f(k):
        if k is None:
            return 1.0
        u = k / n
        return 1.0 - depth * (0.5 - 0.5 * math.cos(2 * math.pi * (u + seed)))
    return f


# ---- the sky's furniture

CRESCENT = [
    "......+.",
    ".......#",
    ".......#",
    "......##",
    ".....##.",
    "...###..",
    ".++.....",
]


def crescent(v, x0, y0, rows=CRESCENT):
    """A young moon two days old, its lit limb toward the set sun (lower right), the
    rest of its disc faint with earthshine, a soft halo around it."""
    pts = {(x0 + i, y0 + j): ch for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != '.'}
    cx = x0 + 3.6
    cy = y0 + 2.4
    for y in range(y0 - 3, y0 + len(rows) + 3):
        for x in range(x0 - 3, x0 + len(rows[0]) + 3):
            b = v.back.get(x, y)
            if not b or b[0] != 'c' or (x, y) in pts:
                continue
            d = math.hypot(x - cx, y - cy)
            if d <= 3.9:
                v.back.put(x, y, C(mix(b[1], '#4A5288', 0.32)))       # the old moon in the new moon's arms
            elif d <= 6.5:
                v.back.put(x, y, C(mix(b[1], '#8E96C8', 0.16 * (1 - (d - 3.9) / 2.6))))
    for (x, y), ch in pts.items():
        v.back.put(x, y, C(wk.MOON[0] if ch == '#' else wk.MOON[2]))


def planet_frames(n, x, y):
    """The evening planet: a steady bright point whose four-way glint breathes."""
    out = []
    for k in range(n):
        u = 0.5 + 0.5 * math.cos(2 * math.pi * k / n)
        d = {(x, y): '#FFF8E8'}
        if u > 0.35:
            arm = '#C8C4D8' if u > 0.7 else '#7E7EA8'
            for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                d[q] = arm
        out.append(d)
    return out


def cloud_streaks(v, stops, streaks):
    """Long thin clouds high in the dusk, still lit rose-gold from below by the sun that
    has set for the ground: each streak (x0, x1, y) one row tall, tapering to nothing
    at both ends; streaks a row apart read as one bank."""
    for (x0, x1, y) in streaks:
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            body = math.sin(math.pi * t) ** 0.5
            if body < 0.3:
                continue
            sky = wk.stops_colour(stops, y)
            warm = max(0.0, min(1.0, (y - 14) / 14.0))       # lower streaks catch more of the sun
            lit = mix('#6A4E86', '#E08C8A', warm)
            v.back.put(x, y, C(mix(sky, lit, 0.62 * body)))


def frost_glints(n, lit, area, count=7, seed=19):
    """Frost catching the last light: points where the sun reaches the snow, each glinting
    for two frames once a loop."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    cands = [(x, y) for (x, y), a in lit.items() if a > 0.6 and x0 <= x <= x1 and y0 <= y <= y1]
    pts = []
    rnd.shuffle(cands)
    for p in cands:
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 4 for q in pts):
            pts.append(p)
        if len(pts) >= count:
            break
    return wk.glints(n, pts, seed=seed, colour='#FFF0D8', on=2)


# ---- the picture

def star_points(v):
    """Stars that come out during the loop: the corners beside the clock on the face,
    the whole upper sky in the art version (more of them high up, fewer in the glow)."""
    if v.art:
        return [(4, 3), (19, 5), (27, 12), (35, 4), (44, 9), (51, 2), (58, 8), (61, 17), (3, 16),
                (24, 22), (54, 22), (38, 17), (9, 24), (40, 25)]
    return [(3, 3), (8, 10), (4, 19), (9, 25), (58, 4), (55, 13), (61, 21)]


def still_stars(v):
    """Faint stars that are simply there, between the ones coming out."""
    if v.art:
        pts = [(12, 2), (30, 2), (41, 3), (1, 10), (23, 8), (49, 14), (31, 19), (61, 11), (16, 17), (56, 2),
               (8, 6), (39, 10)]
    else:
        pts = [(6, 6), (2, 14), (61, 9), (58, 17)]
    for (x, y) in pts:
        b = v.back.get(x, y)
        if b and b[0] == 'c':
            v.back.put(x, y, C(mix(b[1], '#C8D0F0', 0.4)))


def paint(v):
    stops = dusk_stops(H)
    glow = (SUN_X, H - 1, 22.0, 9.0, '#FFC878', breath(v.n, 0.14), 1.0 if v.art else 0.38)
    paint_sky(v, stops, glow=glow)
    still_stars(v)
    if v.art:
        cloud_streaks(v, stops, [(0, 13, 24), (4, 24, 25), (14, 21, 23),
                                 (44, 63, 21), (38, 55, 22), (50, 58, 20)])
        crescent(v, 9, 7)
    stones, foot = ring_layout()
    lit = low_sun_light(foot)
    paint_ground(v)
    rim = {}
    paint_stones(v, stones, stops, glow, rim)

    sun_breath = breath(v.n, 0.18, 0.3)

    def ground_light(x, y, k):
        if y < H + 7:
            return 0.0
        a = lit.get((x, y), 0)
        if a <= 0:
            return 0.0
        fall = max(0.0, 1 - (y - H - 7) / 17.0) ** 1.3
        side = max(0.0, 1 - abs(x - SUN_X) / (6 + 1.2 * (y - H)))
        return a * (0.35 + 0.65 * side) * fall * sun_breath(k)

    ground = {p for p, q in v.base.px.items() if p[1] >= H + 7 and q[0] == 'm' and q[1] == 'snow'}
    v.lights.append(lambda x, y, k: 1.8 * ground_light(x, y, k) if (x, y) in ground else 0.0)
    v.tints.append((lambda x, y, k: 1.0 * ground_light(x, y, k) if (x, y) in ground else 0.0, SUNSET_TINT))
    v.tints.append((lambda x, y, k: rim.get((x, y), 0) * (0.8 + 0.2 * sun_breath(k)), RIM_TINT))

    covered = set(v.base.px)
    v.anim('afterglow', breathing_sky(v, stops, glow, H - 1, covered), role='light', lit=False)
    sun = [{p: c for p, c in f.items() if p not in covered} for f in sun_frames(v.n)]
    v.anim('sun', sun, lit=False)
    stars = stars_coming_out(v.n, star_points(v))
    v.anim('stars', stars, role='light', lit=False)
    if v.art:
        v.anim('planet', planet_frames(v.n, 47, 18), role='light', lit=False)
        birds = wheeling_birds(v.n, 52, 27.5, 5, 1.5, flock=((0, 0), (4, 2), (-4, 1)), clear=covered)
    else:
        birds = wheeling_birds(v.n, 54, 30.0, 4, 1.2, flock=((0, 0), (4, 1)), clear=covered)
    v.anim('birds', birds, lit=False)
    glints = frost_glints(v.n, {p: a for p, a in lit.items() if p in ground}, (16, 51, 48, 60))
    v.anim('frost', glints, lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FR, speed_ms=SPEED)
