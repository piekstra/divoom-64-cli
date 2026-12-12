"""broadside: Broadside, the third design of Film II: Frontier and Adventure (2027-03-31).

The picture. Two square-rigged ships of our own pass on opposite courses on an open sea and
trade broadsides in a low gold sun. The near ship, at the left, sails right; the far ship,
smaller and higher on the water, sails left, and between their bowsprits the sun sits just
over the horizon under a dark storm sky, laying a broken gold path down the water. Their
hulls are dark wood with a painted ochre gunport stripe and a gold rail where the low sun
catches it; their sails are full and glow gold with the sun behind them, and a plain pennant
streams downwind from each main masthead, crimson on the near ship, sea-green on the far
one. No skull, no national flag, no name. Overhead the sky is a deep plum-slate storm sky
with towering clouds lit gold on their sides toward the sun; low cloud banks lie along the
horizon, lit gold from below. The sea rolls in long dark-blue swells with white caps. A few
gulls scatter.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless. Each ship fires one broadside a
loop, the near ship first and the far one half a loop later: at four gunports a tiny warm
glow fades in over three frames (never a flash), then a soft white puff of smoke blooms from
each and drifts downwind and up, growing as it thins; every smoke pixel rises and fades once
a visit (frontier_kit.veil_problems). The ships pitch: each upper rig leans a pixel toward
the bow and back, each pose held seconds long. The swells slide along their own lines, one
crest past any pixel a loop. Three gulls (four in the art version) glide sub-pixel away from the ships, fading in and
out, spaced so no pixel blinks (frontier_kit.spacing_problems).

The face. The clock and date sit on the plum-slate storm sky over x 12-52, y 4-24, which
holds nothing but its gradient. The ships sit below row 26 (their mastheads and pennants at
row 28), scaled small; the side columns carry towering clouds lit gold on the sun's side, a
gull before each.

The art version is the same moment with taller rigs (royals over the topgallants), the sky
opened up: two great towering clouds lit gold on their sun sides, and rays from the sun
fanning up the sky; nothing more moves in it than on the face.

Helpers of this design's own, which the kit could take: Ship (a square-rigger drawn from its
plan in hull units at any scale and heading), pitched() (a rig leaning a pixel, so a ship
pitches without a whole-ship jump), swell() (sea swells sliding one period a loop, so each
pixel sees one crest), once() (a veil's or particle's pixels held through a dip so each
rises and fades once a visit, where puffs overlap), heads_cloud() (cumulus of round heads
lit on the low sun's side) and gull_frames() (small sprites glided sub-pixel with two
coverage levels).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'broadside'
FRAMES = 48
SPEED = 200
META = {"title": "Broadside", "category": "creative",
        "description": "Two tall sailing ships pass on a rolling sea in a low gold sun, trading soft "
                       "clouds of cannon smoke as gulls scatter. #adventure #film #pixelart"}

HORIZON = 38            # the first row of sea
SUN = (34.5, 35.0)      # the sun's centre, just over the horizon between the bowsprits

# The storm sky: deep plum-slate behind the text (rows 4-25), warming to amber and gold at
# the horizon below row 26.
SKY = [(0, '#191730'), (10, '#232040'), (20, '#33284A'), (25, '#45304E'), (28, '#6E3C4C'),
       (32, '#B4603E'), (35, '#E6984A'), (37, '#F6C46C')]

fk.register_ramps({
    # the open sea in a storm light: navy troughs, slate-blue faces, pale caps
    'fr_broadside_sea': fk.make_ramp(['#08101E', '#122240', '#22406A', '#4A6E96', '#C8D8E4']),
})

# ---- this picture's own colours

HULL_DK = '#1E1518'       # the lower hull, in its own shadow
HULL = '#33231F'          # dark wood above the stripe
STRIPE = '#B07E2E'        # the painted gunport stripe, ochre
PORT = '#120C0E'          # a shut gunport
RAIL = '#D49A48'          # the rail where the low sun catches it
RIM = '#F2C068'           # a gold edge facing the sun
STERN_LIGHT = '#F6D88A'   # the stern gallery's windows
SPAR = '#2A1C1A'          # masts and yards against the light
RIGGING = '#3A2830'       # stays, drawn faint
SAIL_LT = '#FBE4A6'       # canvas with the sun through it
SAIL = '#E6B868'
SAIL_DK = '#B07A44'
SAIL_SH = '#7A4E3A'       # under a yard, the edge of a fold
PENNANT_A = '#C8302E'     # the near ship's plain crimson pennant
PENNANT_B = '#2E8A7A'     # the far ship's plain sea-green pennant
SMOKE = '#FAF2E4'         # gun smoke, pale and warm in the low sun
GLOW = '#E0783A'          # the tiny warm glow at a gunport before the smoke
GULL = '#2A1C2A'          # gulls dark against the bright sky
GULL_LT = '#F4DCB0'       # and lit by the sun against a cloud
FOAM = '#DCE4E8'


def sky_at(y):
    return fk.sky_colour(SKY, y)


# ---- the sky's clouds and the sun (still)

def lumpy(x, seed, base, amp, scale=5.0):
    """A cloud's lumpy edge at column x: base plus up to amp rows of smooth bumps."""
    return base + amp * (0.6 * smooth1(x / scale, seed) + 0.4 * smooth1(x / (scale * 0.45), seed + 7))


def smooth1(t, seed):
    i = math.floor(t)
    f = t - i
    f = f * f * (3 - 2 * f)
    return noise(i, 0, seed) * (1 - f) + noise(i + 1, 0, seed) * f


def sun_light(x, y):
    """How much the sun lights a cloud's edge at (x, y): strongest near it, along the horizon."""
    d = math.hypot((x + 0.5 - SUN[0]) / 1.6, y + 0.5 - SUN[1])
    return max(0.0, 1.0 - d / 30.0)


def horizon_banks(f, art):
    """Low cloud banks lying along the horizon, dark violet with gold-lit undersides, broken
    round the sun; on the face they start at row 28, under the text."""
    pix = set()
    for x in range(N):
        gap = abs(x + 0.5 - SUN[0])
        if gap < 7:
            continue
        top = lumpy(x, 51, 29.5 if art else 30.0, 3.0, 4.0)
        if gap < 11:
            top += (11 - gap) * 0.7
        bot = 34.0 - 1.5 * smooth1(x / 6.0, 53) + (0.4 if gap < 11 else 0)
        for y in range(int(round(top)), int(round(bot)) + 1):
            if not art and y < 28:
                continue
            pix.add((x, y))
    for (x, y) in pix:
        c = mix('#2E1E40', '#5A2C44', max(0.0, (y - 28) / 7.0))
        sx = 1 if x + 0.5 < SUN[0] else -1
        if (x, y + 1) not in pix or (x + sx, y) not in pix:
            c = mix(c, '#FFC478', 0.35 + 0.6 * sun_light(x, y))
        elif (x, y + 2) not in pix:
            c = mix(c, '#C86A4E', 0.4)
        f[(x, y)] = c
    # a thin gold streak under the banks either side of the sun
    for x in range(N):
        gap = abs(x + 0.5 - SUN[0])
        if 7 <= gap < 22 and (x, 35) not in pix:
            f[(x, 35)] = mix(sky_at(35), '#FFE2A0', 0.5 * (1 - gap / 22))


# Cumulus clusters: (flat base row, [(cx, cy, r) heads, back to front]).
FACE_CLOUDS = [(27, [(-1, 10, 4.5), (3, 15, 4.5), (8, 20, 3.4), (1, 21, 5.0), (6, 25, 3.2)]),
               (27, [(64, 10, 4.5), (60, 15, 4.5), (55, 20, 3.4), (62, 21, 5.0), (57, 25, 3.2)])]
ART_CLOUDS = [(29, [(5, 9, 4.0), (13, 9, 3.6), (9, 14, 5.0), (2, 17, 4.6), (16, 17, 4.2), (6, 22, 5.2),
                    (13, 23, 4.6), (20, 23, 3.6)]),
              (28, [(57, 9, 3.6), (52, 13, 4.2), (60, 14, 4.6), (47, 19, 3.6), (55, 20, 5.2), (62, 22, 4.4),
                    (49, 24, 3.4)])]
def heads_cloud(f, heads, base=99, keep=None, body=('#3E2A4E', '#8A4A52'), rows=(6, 28),
                lights=('#9A5052', '#D27A56', '#FFCE8A')):
    """A cloud of round heads (cx, cy, r), back to front, cut flat at row `base`: each pixel
    belongs to the frontmost head over it and is shaded by where it sits on that head
    toward the low sun: the far side in the body colour (dusky rose above, warmer below),
    then a warm band, a lit band, and a gold rim on the edge facing the sun."""
    for y in range(N):
        if y > base:
            continue
        for x in range(N):
            if keep is not None and not keep(x, y):
                continue
            hit = None
            for (cx, cy, r) in heads:
                if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= r:
                    hit = (cx, cy, r)
            if hit is None:
                continue
            cx, cy, r = hit
            px, py = x + 0.5 - cx, y + 0.5 - cy
            sx, sy = SUN[0] - cx, SUN[1] - cy
            sd = math.hypot(sx, sy) or 1.0
            e = math.hypot(px, py) / r
            t = (px * sx + py * sy) / (math.hypot(px, py) or 1.0) / sd
            lit = t * e
            c = mix(body[0], body[1], min(1.0, max(0.0, (y - rows[0]) / (rows[1] - rows[0]))))
            near = 0.6 + 0.4 * sun_light(x, y)
            if lit > 0.62:
                c = mix(c, lights[2], 0.8 * near)
            elif lit > 0.35:
                c = mix(c, lights[1], 0.75 * near)
            elif lit > 0.05:
                c = mix(c, lights[0], 0.6)
            f[(x, y)] = c


def rays(f, art):
    """Rays fanning up from the sun through the gaps in the clouds (art only): every other
    wedge a little paler, on the open sky only."""
    if not art:
        return
    for y in range(0, HORIZON):
        for x in range(N):
            if (x, y) in f:
                continue
            a = math.atan2(SUN[1] - (y + 0.5), x + 0.5 - SUN[0])
            wedge = math.sin(a * 11.0 + 0.4)
            d = math.hypot(x + 0.5 - SUN[0], y + 0.5 - SUN[1])
            if wedge > 0.35 and d > 4:
                f[(x, y)] = mix(sky_at(y), '#FFD890', 0.16 * max(0.0, 1 - d / 46))


def sun(f):
    """The sun's disc just over the horizon, with a soft glow round it (all below row 26)."""
    for y in range(26, HORIZON):
        for x in range(N):
            d = math.hypot(x + 0.5 - SUN[0], (y + 0.5 - SUN[1]) * 1.2)
            if d < 9.5:
                under = f.get((x, y), sky_at(y))
                f[(x, y)] = mix(under, '#FFE8A8', 0.6 * (1 - d / 9.5) ** 1.6)
            if d < 2.6:
                f[(x, y)] = fk.SUN[0] if d < 1.6 else fk.SUN[1]


# ---- the sea

def sea_base(x, y):
    """The sea's colour at (x, y) with no swell: near the horizon it holds the sky's warmth,
    then deep navy toward us; a gold path lies under the sun."""
    p = (y - HORIZON) / (N - 1 - HORIZON)
    step = 3.4 - 1.6 * p + 0.5 * (noise(x // 3, y, 81) - 0.5)
    c = hexof('fr_broadside_sea', step)
    if y <= HORIZON + 3:
        c = mix(c, '#6A4258', 0.55 * (1 - (y - HORIZON) / 4.0))
    g = glitter(x, y)
    if g > 0:
        c = mix(c, '#C88A44', 0.5 * g)
    return c


def glitter(x, y):
    """How much of the sun's path lies at (x, y): 0..1, widening toward us."""
    p = (y - HORIZON) / (N - 1 - HORIZON)
    hw = 2.0 + 7.0 * p
    return fk.smoothstep(1.0 - abs(x + 0.5 - SUN[0]) / hw)


CALM_SEA = set()          # sea pixels the smoke passes over: no crest there, so the smoke alone changes them


def swell(x, y, k, n):
    """The sea at (x, y) on frame k: swells sliding right along their own lines, each row's
    pattern repeating every P px and moving P px a loop, so one crest passes any pixel a
    loop. Far rows are fine and slow, near ones long and quicker; neighbouring rows are
    offset so the crests form long slanted lines. Crests are slate-blue, white-capped in
    the near rows, gold in the sun's path."""
    base = sea_base(x, y)
    r = y - HORIZON
    if r < 1 or (x, y) in CALM_SEA:
        return base
    P = 8 if r < 6 else 16 if r < 15 else 32
    # rows come in swell lines: a crest row, then a shaded back
    line = r % 3
    if line == 2:
        return mix(base, '#050A14', 0.25)
    phase = (r // 3) * P * 0.37 + (0.0 if line == 0 else P * 0.06)
    u = ((x + 0.5 - P * k / n + phase) % P) / P
    w = math.cos(2 * math.pi * u)
    c = max(0.0, w) ** (5 if P > 8 else 3)
    lv = round(c * 3) / 3
    if lv <= 0:
        return base
    g = glitter(x, y)
    p = r / (N - 1 - HORIZON)
    crest = mix('#4E78A0', '#FFE6A8', min(1.0, g * 1.3))
    out = mix(base, crest, lv * (0.55 + 0.35 * p))
    cap = P >= 16 and line == 0 and (r // 3) % 2 == 0
    if lv >= 1.0 and (cap or g > 0.5):
        out = FOAM if g <= 0.5 else '#FFF0C0'
    return out


# ---- the ships

def in_poly(u, v, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (ui, vi), (uj, vj) = poly[i], poly[j]
        if (vi > v) != (vj > v) and u < (uj - ui) * (v - vi) / (vj - vi) + ui:
            inside = not inside
        j = i
    return inside


# The hull in its own units: u along it from the stern post (0) to the stem (about 24.5),
# v up from the waterline. A raised poop aft, the waist, a forecastle rising to the bow.
HULL_POLY = [(-0.9, 8.9), (5.0, 8.9), (5.6, 7.6), (17.5, 7.4), (18.5, 8.2), (23.6, 8.4), (24.6, 7.6),
             (24.4, 5.2), (23.6, 3.0), (22.2, 1.2), (20.4, 0.0), (2.2, 0.0), (0.6, 1.6), (-0.4, 4.6)]
DECK = 7.5
STRIPE_V = (3.7, 5.3)
PORTS_U = [3.6, 6.0, 8.4, 10.8, 13.2, 15.6, 18.0, 20.4]
FIRING = [6.0, 10.8, 15.6, 20.4]       # the guns that fire, aft to fore


def plan(tall):
    """The rig in hull units: masts (u, top v) and their sails (v bottom, v top, half width
    at the foot, half width at the head). tall: the art version's taller rig with royals."""
    t = 1.32 if tall else 1.0
    masts = {'mizzen': (4.6, 19.0 * t), 'main': (12.2, 27.0 * t), 'fore': (18.6, 25.0 * t)}
    sails = {
        'main': [(9.6, 14.6, 4.3, 3.9), (15.4, 20.6, 3.7, 3.2), (21.4, 25.2, 2.8, 2.4)],
        'fore': [(9.6, 14.2, 3.8, 3.5), (15.0, 19.6, 3.3, 2.9), (20.4, 23.6, 2.5, 2.1)],
        'mizzen': [(13.6, 17.8, 2.6, 2.2)],
    }
    if tall:
        sails = {
            'main': [(9.6, 15.6, 4.3, 3.9), (16.6, 23.8, 3.8, 3.3), (24.8, 30.0, 3.0, 2.5), (31.0, 34.4, 2.2, 1.8)],
            'fore': [(9.6, 15.2, 3.8, 3.5), (16.2, 22.4, 3.4, 2.9), (23.4, 28.2, 2.6, 2.2), (29.2, 32.0, 1.9, 1.6)],
            'mizzen': [(14.0, 19.0, 2.6, 2.2), (19.8, 23.6, 2.0, 1.7)],
        }
    return t, masts, sails


class Ship:
    """A square-rigged ship drawn from its plan: stern post at panel column xs, heading d (+1
    right, -1 left), its waterline the panel row wl, s panel px a hull unit."""

    def __init__(self, xs, d, wl, s, pennant, tall):
        self.xs, self.d, self.wl, self.s, self.pennant = xs, d, wl, s, pennant
        self.t, self.masts, self.sails = plan(tall)

    def to_panel(self, u, v, dy=0):
        return self.xs + self.d * u * self.s, self.wl + dy + 1.0 - v * self.s

    def local(self, x, y, dy=0):
        return self.d * (x + 0.5 - self.xs) / self.s, (self.wl + dy - y + 0.5) / self.s

    def box(self, dy=0):
        xa, _ = self.to_panel(-2, 0)
        xb, _ = self.to_panel(31, 0)
        top = self.to_panel(0, self.masts['main'][1] + 2, dy)[1]
        return int(min(xa, xb)) - 1, int(top) - 1, int(max(xa, xb)) + 2, self.wl + dy + 1

    def port_xy(self, u, dy=0):
        x, y = self.to_panel(u, (STRIPE_V[0] + STRIPE_V[1]) / 2, dy)
        return int(math.floor(x)), int(math.floor(y))

    def draw(self, f, dy=0, behind=None):
        """Draw the ship into frame f, heaved dy rows: sails and spars, then the hull over them."""
        x0, y0, x1, y1 = self.box(dy)
        sun_side = 1 if self.xs < SUN[0] else -1     # which way, along the panel, the sun is
        hull = set()
        sails = {}
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if not (0 <= x < N and 0 <= y < N):
                    continue
                u, v = self.local(x, y, dy)
                if in_poly(u, v, HULL_POLY):
                    hull.add((x, y))
                    continue
                c = self.rig_at(u, v)
                if c is not None:
                    sails[(x, y)] = c
        # faint rigging first, so sails and spars cover it
        for (a, b) in self.stays():
            for q in fk.line(*self.to_panel(*a, dy), *self.to_panel(*b, dy)):
                if 0 <= q[0] < N and 0 <= q[1] < N and q not in hull and q not in sails:
                    under = f.get(q) or (behind(*q) if behind else None)
                    if under:
                        f[q] = mix(under, RIGGING, 0.5)
        for q, c in sails.items():
            f[q] = c
        # the pennant at the main masthead, streaming downwind (to the right)
        mu, mv = self.masts['main']
        px, py = self.to_panel(mu, mv, dy)
        px, py = int(math.floor(px)), int(math.floor(py))
        for i, ddy in enumerate((0, 0, 1, 1, 1)):
            q = (px + 1 + i, py + ddy)
            f[q] = self.pennant if i < 4 else mix(self.pennant, f.get(q) or sky_at(q[1]), 0.5)
        f[(px, py)] = SPAR
        # the hull
        for (x, y) in hull:
            u, v = self.local(x, y, dy)
            if v >= 7.0 and ((x, y - 1) not in hull):
                c = RAIL
            elif STRIPE_V[0] <= v < STRIPE_V[1]:
                c = STRIPE
            elif v >= STRIPE_V[1]:
                c = HULL
            else:
                c = mix(HULL_DK, HULL, 0.3 if v > 2.2 else 0.0)
            # the sun catches the end facing it
            if (x + sun_side, y) not in hull and v > 0.8:
                c = mix(c, RIM, 0.65)
            f[(x, y)] = c
        for u in PORTS_U:
            q = self.port_xy(u, dy)
            if q in hull:
                f[q] = PORT
        # stern gallery windows: two small warm lights high on the stern
        for (u, v) in ((0.4, 7.2),):
            x, y = self.to_panel(u, v, dy)
            q = (int(math.floor(x)), int(math.floor(y)))
            if q in hull:
                f[q] = STERN_LIGHT
        # a little white water at the stem and along the waterline
        bx, by = self.to_panel(21.5, 0, dy)
        for i in range(4):
            q = (int(math.floor(bx)) + self.d * i, int(math.floor(by)) + 1)
            if 0 <= q[0] < N and 0 <= q[1] < N:
                f[q] = mix(f.get(q, FOAM), FOAM, 0.75 - 0.15 * i)

    def stays(self):
        """The few lines of rigging worth a pixel: the forestay to the bowsprit's end, the
        bowsprit itself, the main and mizzen stays, a backstay to the stern."""
        mz, mn, fo = self.masts['mizzen'], self.masts['main'], self.masts['fore']
        return [((fo[0], fo[1] - 1.0), (29.5, 11.2)), ((mn[0], mn[1] - 1.0), (fo[0], fo[1] * 0.62)),
                ((mz[0], mz[1] - 0.5), (mn[0], mn[1] * 0.6)), ((mz[0], mz[1] - 0.5), (-0.6, 9.0))]

    def rig_at(self, u, v):
        """The colour of the rig at (u, v), or None: square sails glowing with the sun behind
        them (brightest at the middle of each, deeper at the edges and under the yard), the
        yards and masts dark across them, a jib on the forestay, a spanker aft, the bowsprit."""
        s = self.s
        px = 0.5 / s                              # half a panel pixel in hull units
        for name, (mu, top) in self.masts.items():
            for (vb, vt, wb, wt) in self.sails[name]:
                if vb - 0.6 <= v <= vt:
                    a = (v - vb) / (vt - vb)
                    hw = wb + (wt - wb) * a + 0.35 * math.sin(math.pi * min(1.0, max(0.0, a)))
                    # the foot bellies down in the middle
                    belly = 0.6 * (1 - ((u - mu) / max(0.1, wb)) ** 2)
                    if abs(u - mu) <= hw and v >= vb - belly:
                        if v >= vt - px * 1.6:
                            return SPAR                                    # the yard
                        rx = abs(u - mu) / hw
                        lv = 1.0 - 0.8 * rx ** 2 - 0.35 * max(0.0, (a - 0.75) / 0.25)
                        if a < 0.12:
                            lv -= 0.25
                        return (SAIL_LT if lv > 0.72 else SAIL if lv > 0.38 else SAIL_DK if lv > 0.1 else SAIL_SH)
            if abs(u - mu) <= px * 0.95 and DECK <= v <= top:
                return SPAR
        # the spanker: a fore-and-aft sail between the mizzen and the stern, on a gaff
        mz = self.masts['mizzen'][0]
        if -0.4 <= u <= mz - px and 9.0 <= v <= 11.0 + 2.6 * (u + 0.4) / (mz + 0.4) + 2.0:
            return SAIL if u > mz - 1.6 else SAIL_DK
        # the jib and fore staymsail on the forestay
        fu, ftop = self.masts['fore']
        if fu + px < u <= 29.2:
            stay = (ftop - 1.0) + (11.2 - (ftop - 1.0)) * (u - fu) / (29.5 - fu)
            foot = 8.6 + 1.0 * (u - fu) / (29.5 - fu)
            if foot <= v <= stay - 0.2 and v >= 10.0 and u >= 20.0 and v <= 0.62 * ftop + 2:
                return SAIL if (stay - v) > 1.2 else SAIL_LT
        # the bowsprit
        if 23.8 <= u <= 29.5:
            bv = 8.0 + 3.2 * (u - 23.8) / 5.7
            if abs(v - bv) <= px * 1.1:
                return SPAR
        return None

    def gunports(self, dy=0):
        return [self.port_xy(u, dy) for u in FIRING]


def ships(art):
    """The near ship at the left, heading right; the far ship at the right, smaller and higher
    on the water, heading left. On the face both rigs top out at row 28."""
    near = Ship(2.0, +1, 55, 1.0, PENNANT_A, art)
    far = Ship(61.0, -1, 50, 0.8, PENNANT_B, art)
    return near, far


def reflection(f, ship, dy):
    """The hull's dark broken reflection in the water under it."""
    xa, _ = ship.to_panel(1.0, 0)
    xb, _ = ship.to_panel(21.0, 0)
    for y in range(ship.wl + dy + 1, ship.wl + dy + 4):
        for x in range(int(min(xa, xb)), int(max(xa, xb)) + 1):
            if (x, y) in f and (x + y) % 3 != 0:
                f[(x, y)] = mix(f[(x, y)], '#060A14', 0.45 - 0.12 * (y - ship.wl - dy - 1))


# ---- the cannon: a slow warm glow, then smoke that blooms and drifts

def volley(ship, k0, n, seed):
    """One broadside: four guns fire together. At each port a tiny warm glow fades in over
    three frames from k0 and out under the smoke; a puff of smoke starts a frame later at
    the port, blooming and drifting downwind and up. Returns (glow {frame: {px: alpha}},
    smoke puffs)."""
    glows = {}
    puffs = []
    for i, (x, y) in enumerate(ship.gunports()):
        for j, a in enumerate((0.34, 0.67, 1.0, 1.0, 0.8, 0.5, 0.25)):
            glows.setdefault((k0 + j) % n, {})[(x, y)] = a
        sx = x + 0.5 + 0.4 * (noise(i, seed, 3) - 0.5)
        puffs.append(fk.puff(k0 + 1, sx, y - 0.6 - 0.8 * (i % 2), 26, 2.0, 1.6, vx=0.2, vy=-0.16, grow=0.17,
                             peak=1.0, colour=SMOKE))
    return glows, puffs


def once(frames, n, gap=3):
    """Make a veil's every pixel rise and fall once a visit: where puffs overlap, a pixel
    would dim between one and the next and brighten again; instead it holds its level
    (each visit becomes its rising running maximum up to its peak, then its falling one),
    and two visits fewer than `gap` clear frames apart are held into one. The smoke lingers
    a frame or two where puffs meet rather than pulsing."""
    seqs = {}
    for k, f in enumerate(frames):
        for q, (a, c) in f.items():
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


# ---- gulls: small dark sprites glided sub-pixel

GULL_ROWS = ["X...X", ".XXX."]


def gull_frames(gulls, n, keep=None):
    """Gulls glided sub-pixel: each (start, x, y, vx, vy, life) appears at frame `start`
    centred at (x, y) and moves (vx, vy) px a frame for `life` frames, fading in over its
    first three frames and out over its last three, held still while it does. A pixel it
    covers by 0.55 of a pixel or more is drawn full, by 0.2 at half. Returns (frames
    {(x, y): level}, lit {(x, y): {frame: level}}) for spacing_problems()."""
    cells = [(i - 2, j - 1) for j, row in enumerate(GULL_ROWS) for i, ch in enumerate(row) if ch == 'X']
    out = [dict() for _ in range(n)]
    lit = {}
    for (start, x, y, vx, vy, life) in gulls:
        for i in range(life):
            env = min(1.0, (i + 1) / 4.0, (life - i) / 4.0)
            m = min(max(i, 3), life - 4)
            cx, cy = x + vx * m, y + vy * m
            k = (start + i) % n
            cov = {}
            for (ci, cj) in cells:
                ox, oy = cx + ci, cy + cj
                for qx in (math.floor(ox), math.floor(ox) + 1):
                    for qy in (math.floor(oy), math.floor(oy) + 1):
                        w = fk.cover(ox + 0.5, qx, 1.0) * fk.cover(oy + 0.5, qy, 1.0)
                        if w > 0:
                            cov[(qx, qy)] = cov.get((qx, qy), 0.0) + w
            for q, w in cov.items():
                level = 1.0 if w >= 0.55 else 0.5 if w >= 0.2 else 0.0
                if env < 1.0:
                    level = min(level, 0.5)
                if not level or not (0 <= q[0] < N and 0 <= q[1] < N) or (keep and not keep(*q)):
                    continue
                if level > out[k].get(q, 0):
                    out[k][q] = level
                    lit.setdefault(q, {})[k] = level
    return out, lit


def flock(art):
    """Gulls scattering from the guns: one rising past the sun between the ships, one off
    to each side in front of the corner clouds (and one more high in the art version). On
    the face they keep out of the clock's space."""
    if art:
        return [(8, 33.5, 37.0, 0.04, -0.2, 40), (12, 8.0, 22.0, -0.16, -0.1, 34),
                (16, 56.0, 20.0, 0.17, -0.09, 34), (32, 40.0, 14.0, 0.2, -0.07, 30)]
    return [(8, 33.5, 37.0, 0.04, -0.12, 38), (12, 8.0, 21.0, -0.17, -0.1, 34),
            (16, 56.5, 19.0, 0.17, -0.09, 34)]


# ---- the versions

def compose_sky(art):
    f = {}
    for y in range(HORIZON):
        for x in range(N):
            f[(x, y)] = sky_at(y)
    rays_f = {}
    if art:
        rays(rays_f, art)
        for q, c in rays_f.items():
            if q in f and f[q] == sky_at(q[1]):
                f[q] = c
    if art:
        for base, heads in ART_CLOUDS:
            heads_cloud(f, heads, base)
    else:
        for base, heads in FACE_CLOUDS:
            heads_cloud(f, heads, base, keep=lambda x, y: not (11 <= x <= 53 and y <= 26))
    horizon_banks(f, art)
    sun(f)
    return f


def pitched(f, ship, lean, behind):
    """Draw the ship over frame f; with lean 1 its rig above the main course's yard stands a
    pixel toward the bow, as the ship pitches into a swell (a 1 px change, only on the upright
    edges of the upper sails, never a whole-ship jump)."""
    g = dict(f)
    ship.draw(g, 0, behind)
    if not lean:
        return g
    split = int(math.floor(ship.to_panel(0, ship.sails['main'][0][1])[1]))
    upper = {q: c for q, c in g.items() if q[1] < split and f.get(q) != c}
    for q in upper:
        g[q] = f.get(q) or behind(*q)
    for (x, y), c in upper.items():
        g[(x + ship.d, y)] = c
    return g


def paint(v):
    n = v.n
    art = v.art
    fk.sky(v, SKY)
    sky = compose_sky(art)
    near, far = ships(art)
    # the pitch: each ship's upper rig leans a pixel toward its bow and back, poses held seconds
    lean_near = fk.held(n, [0, 1], [22, 26], offset=14, speed_ms=SPEED)
    lean_far = fk.held(n, [0, 1], [26, 22], offset=36, speed_ms=SPEED)

    g_near, p_near = volley(near, 4, n, 1)
    g_far, p_far = volley(far, 28, n, 2)
    smoke_near = once(fk.veil_frames(p_near, n, levels=6), n)
    smoke_far = once(fk.veil_frames(p_far, n, levels=6), n)
    for name, vf in (('near smoke', smoke_near), ('far smoke', smoke_far)):
        bad = fk.veil_problems(vf, n)
        if bad:
            raise ValueError(f"{'art' if art else 'face'}: {name} breaks the veil rule: {bad[:4]}")
    CALM_SEA.clear()
    CALM_SEA.update(q for vf in (smoke_near, smoke_far) for fr in vf for q in fr)
    calm_ok = (lambda x, y: True) if art else (lambda x, y: not fk.near_calm(x, y))
    gulls, _ = gull_frames(flock(art), n, keep=calm_ok)
    held_g = once([{q: (lv, GULL) for q, lv in g.items()} for g in gulls], n, gap=4)
    gulls = [{q: a for q, (a, _) in g.items()} for g in held_g]
    lit = {}
    for k, g in enumerate(gulls):
        for q, a in g.items():
            lit.setdefault(q, {})[k] = a
    bad = fk.spacing_problems(lit, n)
    if bad:
        raise ValueError(f"{'art' if art else 'face'}: gulls break the spacing rule: {bad[:4]}")

    behind = lambda x, y: sky.get((x, y))   # noqa: E731
    frames = []
    for k in range(n):
        f = dict(sky)
        for y in range(HORIZON, N):
            for x in range(N):
                f[(x, y)] = swell(x, y, k, n)
        for ship, lean, glows, sm in ((far, lean_far[k], g_far, smoke_far), (near, lean_near[k], g_near, smoke_near)):
            reflection(f, ship, 0)
            f = pitched(f, ship, lean, behind)
            for (x, y), a in glows.get(k, {}).items():
                f[(x, y)] = mix(PORT, GLOW, 0.75 * a)
            f = fk.lay_veil(f, {(x, y): av for (x, y), av in sm[k].items()}, behind)
        for q, level in gulls[k].items():
            under = f.get(q) or sky.get(q)
            col = GULL if fk._luma(under) > 105 else GULL_LT     # dark on bright sky, lit on cloud
            f[q] = col if level >= 1.0 else mix(under, col, 0.5)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    fk.press(v, frames, 'sea', role='anim')


def check_text():
    found = fk.text_contrast(skies={'broadside': SKY})
    low = {k: min(v) for k, v in found.items() if min(v) < fk.MIN_TEXT_CONTRAST}
    if low:
        raise ValueError(f'text contrast under {fk.MIN_TEXT_CONTRAST}: {low}')


if __name__ == '__main__':
    check_text()
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, background={"gradient": [SKY[0][1], SKY[3][1]]})
    fk.review(SLUG, face_keys=(0, 6, 10, 30, 34), art_keys=(0, 6, 10, 30, 34))
    fk.crop_view(SLUG, (0, 36, 40, 63), range(3, 31, 3), 'face', scale=8, name='crop-near-volley.png')
    fk.crop_view(SLUG, (30, 34, 63, 56), list(range(27, 48, 3)) + [2, 5], 'face', scale=8, name='crop-far-volley.png')
    fk.crop_view(SLUG, (0, 38, 63, 63), range(0, 48, 8), 'face', scale=5, name='crop-sea.png')
    fk.finish(problems, code)
