"""vaporwave-mall: Empty Mall, Music I: Late Night Radio's vaporwave night.

The genre's dreamlike empty shopping mall at dusk, nobody there. We stand on the atrium floor:
a chequered pink and white marble floor runs away to the far wall in one-point perspective,
and the wall rises two storeys in pastel pink, mint and lilac: a ground storey of shuttered
shopfronts under a fascia, the gallery's slab and mint handrail over glass, an upper storey of
shutters, and plain glowing signs (bars of colour, never a word or a logo) whose light lies in
the floor. In the middle a round tiered fountain: a wide marble basin of aqua water, a lower
bowl, a top bowl and a small crown jet; its water arcs out over the top bowl and falls from each
bowl's lip into the one below. At the left a potted palm in a marble planter leans its crown
over the room; at the right a marble bust on a mint-capped plinth: a generic young man of our
own, sculpted as a small 3-D model (his head turned a little to our right, short close curls,
blank eyes, broad shoulders with a cloak's fold over his left shoulder), catching the pink of
the sunset on his lit side. Above it all a glass barrel vault on steel ribs, its panes a sunset
from violet at the crown to peach at the cornice.

On the face the vault's crown is the kit's calm night dark over the clock and date (x 12-52,
y 4-24) and only takes the sunset's colour toward the panel's sides and below the date, so the
dark has no edge; nothing moves within a pixel of it. The art version shows the whole vault:
the ribs and purlins over the clock's space, a few early stars in its top panes, and two pale
beams of sunlight slanting down from the vault across the room.

The loop is 20 frames of 200 ms, 4 s, and only small things move:
  the water: beads of light run up the jet, over the arcs and down the four falls, each pixel
    brightening once a second; two soft rings spread in the basin from each fall's landing,
    one from frame 0 and one from frame 10, fading as they widen;
  the light: two shafts of sunset light from the vault drift a pixel and a half either way,
    rightmost at frame 5 and leftmost at frame 15 (on the face they start below the cornice);
  the floor: a glint slides along the front tiles from left to right once a loop, brightest
    at frame 10 and gone at the loop's ends;
  the palm: one frond, the one drooping to the right, lifts by 6 degrees over frames 4 to 9,
    holds, and settles over frames 11 to 16.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'vaporwave-mall'
FRAMES = 20
SPEED = 200          # 20 frames of 200 ms: a slow 4 s loop
META = {"title": "Empty Mall", "category": "creative",
        "description": "An empty pastel mall at dusk: a tiered fountain on a chequered marble floor, a potted "
                       "palm, a marble bust and the sunset through a glass vault. #vaporwave #mall #pixelart"}


def grade(*anchors, n=11):
    """n colours evenly through the anchors, darkest first: a ramp."""
    out = []
    for i in range(n):
        t = i * (len(anchors) - 1) / (n - 1)
        j = min(int(t), len(anchors) - 2)
        out.append(mix(anchors[j], anchors[j + 1], t - j).upper())
    return out


mk.register_ramps({
    'mall_pink':   grade('#140912', '#3A1630', '#6A2E50', '#9E5274', '#C87898', '#E8A2B6', '#FAD0DA', '#FFF0F2'),
    'mall_mint':   grade('#04100E', '#0E322E', '#1E5C52', '#3A8C7A', '#68BCA2', '#A2E2C6', '#E0FFF0'),
    'mall_lilac':  grade('#0A0818', '#1E1640', '#3A2C6C', '#5E4C98', '#8A74C0', '#B8A2E0', '#E4D6FA', '#FAF6FF'),
    'mall_marble': grade('#0E0C18', '#2A2440', '#4A4264', '#706688', '#988EAC', '#C0B6CC', '#E2DAE8', '#FFFAFC'),
    'mall_trunk':  grade('#100806', '#28180E', '#46301C', '#66482C', '#86623E', '#A87E54', '#CC9E72'),
})


def ell(x, y, cx, cy, rx, ry):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2


def phase(k):
    return k / FRAMES


# ---- the view: frontal across the atrium, eye level with the far gallery's floor

VX, VY = 31.5, 38.0        # the vanishing point; the horizon is row 38, the gallery's floor
FLOOR_TOP = 47             # the far wall's foot
FOC = 63.5 - VY            # px: y - VY = FOC * (1 - h) / z, x - VX = FOC * X / z; the panel's foot is z 1
ZFAR = FOC / (FLOOR_TOP - VY)
HS = 2.0                   # the vault springs from the far cornice, two storeys up
RV = ZFAR / 2              # the barrel's radius, the atrium's half depth
ZC = ZFAR - RV


def project(X, h, z):
    return VX + FOC * X / z, VY - FOC * (h - 1.0) / z


# ---- the vault: a glass barrel vault over the atrium, the sunset through its panes

VAULT_ART = [(0, '#1C1040'), (6, '#2A1660'), (12, '#4A2078'), (17, '#7C2C86'), (21, '#B2428C'), (24, '#DE648E'),
             (26, '#F68A8E'), (28, '#FFB490')]
# on the face the panes over the clock keep the series' calm dark, a little violet low down,
# and the sunset shows at the vault's foot and up its sides
VAULT_FACE = [(0, '#0A0716'), (12, '#100A22'), (20, '#1A0F36'), (25, '#2A1450'), (26, '#4E1E6C'), (27, '#A03E88'),
              (28, '#F08A8E')]
CORNICE = 29               # the far cornice's top row; the vault's foot is the row above
RIB_X = [(i + 0.5) * 0.7 for i in range(-6, 6)]
PURLINS = [15, 30, 45, 60, 75]
MULLION = '#E8D8F4'
ART_STARS = [(9, 2), (22, 5), (40, 3), (55, 6), (31, 1)]


def vault(v):
    """The glass vault into the backdrop: the sunset's gradient through its panes, violet
    overhead to peach at its foot, and its ribs and purlins in pale steel. On the face the
    panes over the clock keep the series' calm dark, the sunset rising only up the sides,
    and the steel fades out toward the clock."""
    segs = []
    for X in RIB_X:
        prev = None
        for i in range(41):
            th = math.radians(90 * i / 40)
            z = ZC + RV * math.cos(th)
            p = project(X, HS + RV * math.sin(th), z)
            if prev:
                segs.append((prev[0], prev[1], p[0], p[1], 0.3 * ZFAR / z))
            prev = p
    ribs = mk.strokes(segs)
    rows = {}
    for a in PURLINS:
        th = math.radians(a)
        z = ZC + RV * math.cos(th)
        _, yy = project(0, HS + RV * math.sin(th), z)
        w = 0.55 * ZFAR / z
        for y in range(int(yy - w) - 1, int(yy + w) + 2):
            cov = max(0.0, min(y + 0.5, yy + w / 2) - max(y - 0.5, yy - w / 2))
            rows[y] = max(rows.get(y, 0.0), min(1.0, cov))
    for y in range(CORNICE):
        for x in range(N):
            art = mk.stops_colour(VAULT_ART, y)
            if v.art:
                c, wm = art, 1.0
            else:
                dx = max(12 - x, x - 52, 0)
                side = smoothstep(dx / 12.0) * smoothstep((y - 4) / 14.0)
                c = mix(mk.stops_colour(VAULT_FACE, y), art, side)
                wm = smoothstep((dx - 1) / 7.0) * smoothstep((y - 6) / 10.0)
                if y >= 26:
                    wm = max(wm, 0.3 * (y - 25))
            m = max(ribs.get((x, y), 0.0), 0.75 * rows.get(y, 0.0))
            if m > 0 and wm > 0:
                c = mix(c, mix(MULLION, c, 0.3), min(1.0, m) * wm * 0.75)
            v.back.put(x, y, C(c))
    if v.art:
        for (x, y) in ART_STARS:
            if ribs.get((x, y), 0.0) < 0.2 and rows.get(y, 0.0) < 0.2:
                v.back.put(x, y, C(mix(v.back.get(x, y)[1], '#F4E8FF', 0.45)))
    # under the far wall and the floor too, so the panel's check counts it as the backdrop
    for y in range(CORNICE, N):
        for x in range(N):
            v.back.put(x, y, C(mk.SKY_TOP[-1][1]))


# ---- the far side of the atrium: two storeys of shuttered shops, a gallery rail between

COLS = [-1, 10, 21, 42, 53, 64]          # each pilaster's left column (two wide): a wide bay behind the fountain
UP = CORNICE + 2                         # the upper storey's fascia, two rows
RAIL = UP + 3                            # the gallery's handrail, glass panels under it
SLAB = RAIL + 3                          # the gallery slab's lit lip, its face, its shadow
GROUND = SLAB + 3                        # the ground storey: its fascia (two rows), then shutters


def wall(v):
    put = mk.put
    for x in range(N):
        put(v, x, CORNICE, M('mall_lilac', 5.6, 1.0))               # the cornice, lit from the glass
        put(v, x, CORNICE + 1, M('mall_lilac', 2.4, 0.5))
        put(v, x, UP, M('mall_pink', 3.8, 0.8))                     # the upper fascia
        put(v, x, UP + 1, M('mall_pink', 3.4, 0.8))
        put(v, x, UP + 2, M('mall_lilac', 2.4, 0.6))                # shutters, behind the rail
        put(v, x, RAIL, M('mall_mint', 5.8, 1.0))                   # the handrail
        put(v, x, RAIL + 1, M('mall_lilac', 2.9, 0.7))              # glass panels, the shutters through them
        put(v, x, RAIL + 2, M('mall_lilac', 2.5, 0.7))
        put(v, x, SLAB, M('mall_pink', 5.6, 1.0))                   # the slab's lip
        put(v, x, SLAB + 1, M('mall_pink', 3.6, 0.8))
        put(v, x, SLAB + 2, M('mall_pink', 1.4, 0.3))               # its underside, in shadow
        put(v, x, GROUND, M('mall_pink', 2.2, 0.5))                 # the ground floor's fascia
        put(v, x, GROUND + 1, M('mall_pink', 2.0, 0.5))
        for y in range(GROUND + 2, FLOOR_TOP):
            put(v, x, y, M('mall_lilac', 2.0 if (y - GROUND) % 2 else 1.7, 0.5))   # shutters
    for c0 in COLS:
        for y in range(UP, RAIL):
            put(v, c0, y, M('mall_mint', 4.6, 1.0))
            put(v, c0 + 1, y, M('mall_mint', 3.4, 0.8))
        for y in range(RAIL + 1, SLAB):
            put(v, c0, y, M('mall_mint', 4.4, 0.9))
            put(v, c0 + 1, y, M('mall_mint', 3.2, 0.7))
        for y in range(GROUND, FLOOR_TOP):
            put(v, c0, y, M('mall_mint', 2.8, 0.6))
            put(v, c0 + 1, y, M('mall_mint', 2.0, 0.5))


# glowing shop signs: plain shapes in pastel neon, no words: (x0, y0, w, h, colour)
SIGNS = [(13, UP, 7, 2, '#FF9CCB'), (45, UP, 6, 2, '#9CFFE0'), (2, GROUND, 7, 1, '#C8B0FF'),
         (13, GROUND, 6, 1, '#FFC89C'), (44, GROUND, 6, 1, '#FF9CCB')]


def signs(v):
    for (x0, y0, w, h, col) in SIGNS:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                corner = (x in (x0, x0 + w - 1)) and h > 1 and (y in (y0, y0 + h - 1))
                mk.put(v, x, y, C(mix(col, '#FFFFFF', 0.15) if not corner else mix(col, '#3A1A40', 0.4)))
        mk.light(v, x0 + w / 2, y0 + h / 2, 6, 1.6, tint=col, tint_share=0.2)


# ---- the floor: a chequer of pink and white marble in perspective

TILE = 0.36
FLOOR_PINK, FLOOR_WHITE, GROUT = '#A8537A', '#E0D2E0', '#5A3A5C'
FLOOR_FAR = '#5E3A64'


def floor_colour(x, y, ss=3):
    acc = [0.0, 0.0, 0.0]
    for sy in range(ss):
        for sx in range(ss):
            px, py = x + (sx + 0.5) / ss, y + (sy + 0.5) / ss
            z = FOC / max(0.3, py - VY)
            X = (px - VX) * z / FOC
            u, w = X / TILE + 0.5, (z - 1.0) / TILE
            fu, fw = u - math.floor(u), w - math.floor(w)
            c = FLOOR_PINK if (math.floor(u) + math.floor(w)) % 2 else FLOOR_WHITE
            if min(fu, 1 - fu) < 0.035 or min(fw, 1 - fw) < 0.035:
                c = mix(c, GROUT, 0.5)
            c = mix(c, FLOOR_FAR, 0.5 * smoothstep((z - 1.0) / (ZFAR - 1.0)))
            r = mk.rgb(c)
            for q in range(3):
                acc[q] += r[q]
    return mk.hexc([a / (ss * ss) for a in acc])


def floor(v):
    """The chequer, polished: the ground floor's signs glow in it under them, the fountain's
    water lights it aqua round the basin, and its front fades a little into shadow."""
    cx, cy, rx, ry = BASIN
    for y in range(FLOOR_TOP, N):
        for x in range(N):
            c = floor_colour(x, y)
            for (x0, y0, w, h, col) in SIGNS:
                if y0 >= GROUND and x0 - 1 <= x <= x0 + w and y < FLOOR_TOP + 4:
                    edge = 0.5 if x in (x0 - 1, x0 + w) else 1.0
                    c = mix(c, col, 0.3 * edge * (1 - (y - FLOOR_TOP) / 4))
            e = math.sqrt(ell(x, y, cx, cy + 1.5, rx, ry + 1.5))
            if e > 1:
                c = mix(c, '#58C8C0', 0.32 * max(0.0, 1 - (e - 1) / 0.45))
            c = mix(c, '#2A1630', 0.3 * smoothstep((y - 57) / 6.0))
            v.base.put(x, y, C(c))


# ---- the fountain: a round basin, two tiers of bowls on a stem, a jet at its top

BASIN = (31.5, 53.5, 13.5, 3.6)          # the rim's outer ellipse: centre x, y, half width, half height
POOL = (31.5, 53.2, 11.9, 2.4)           # the water inside it
WATER_DEEP, WATER, WATER_LIT = '#1E7E86', '#3CB8B4', '#9CF4E4'
MID_RIM = 43                             # the lower bowl's rim row; its water is the row above
TOP_RIM = 36                             # the top bowl's


def fountain(v):
    cx, cy, rx, ry = BASIN
    pcx, pcy, prx, pry = POOL
    for y in range(int(cy - ry) - 1, N):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            e = ell(x, y, cx, cy, rx, ry)
            inner = ell(x, y, pcx, pcy, prx, pry)
            if e <= 1 and inner > 1:
                v.base.put(x, y, M('mall_marble', 6.8 if y > cy else 5.0, 1.0))
            elif e <= 1:
                t = math.sqrt(inner)
                v.base.put(x, y, C(mix(WATER_LIT, WATER, min(1.0, t * 1.1)) if t < 0.55 else
                                   mix(WATER, WATER_DEEP, (t - 0.55) / 0.45)))
            elif y > cy and any(ell(x, y - k, cx, cy, rx, ry) <= 1 for k in (1, 2, 3)):
                side = (x + 0.5 - cx) / rx
                low = ell(x, y + 1, cx, cy - 3, rx, ry) > 1
                v.base.put(x, y, M('mall_marble', 4.8 - 1.6 * side - (1.4 if low else 0), 0.8))
    # the pedestal from the water to the lower bowl
    for y in range(MID_RIM + 3, int(pcy) + 1):
        for x in range(30, 34):
            v.base.put(x, y, M('mall_marble', [4.6, 5.4, 3.6, 2.4][x - 30], 0.9))
    for x in range(29, 35):
        v.base.put(x, int(pcy), M('mall_marble', 4.0 if x > 31 else 5.6, 0.8))
    # the lower bowl, seen from a little above: its rim, then its sides narrowing to the stem
    for (dy, x0, x1, step) in ((0, 24, 39, 7.2), (1, 25, 38, 5.6), (2, 27, 36, 4.2)):
        for x in range(x0, x1 + 1):
            s = step + (0.8 if x < 31 else -0.5 * (x - 31) / 4)
            v.base.put(x, MID_RIM + dy, M('mall_marble', s, 1.0))
    for x in range(26, 38):
        v.base.put(x, MID_RIM - 1, C(mix(WATER_LIT, WATER, 0.5 + 0.08 * abs(x - 31.5))))   # its water, brimming
    # the stem and the top bowl
    for y in range(TOP_RIM + 2, MID_RIM - 1):
        for x in (31, 32):
            v.base.put(x, y, M('mall_marble', 6.2 if x == 31 else 4.2, 0.9))
    for (dy, x0, x1, step) in ((0, 28, 35, 7.2), (1, 29, 34, 5.4)):
        for x in range(x0, x1 + 1):
            v.base.put(x, TOP_RIM + dy, M('mall_marble', step + (0.6 if x < 31 else -0.4), 1.0))
    for x in range(29, 35):
        v.base.put(x, TOP_RIM - 1, C(mix(WATER_LIT, WATER, 0.4)))
    for (x, y, s) in ((31, TOP_RIM - 2, 6.6), (32, TOP_RIM - 2, 4.6), (31, TOP_RIM - 3, 7.0), (32, TOP_RIM - 3, 5.0)):
        v.base.put(x, y, M('mall_marble', s, 1.0))
    mk.light(v, cx, cy - 1, 20, 2.0, tint='#18A0A0', tint_share=0.3, squash=1.8)


# ---- the water: a jet that opens over the top bowl, two falls from each bowl, ripples

JET = [(31.5, TOP_RIM - 3.0, 31.5, 29.2)]                       # the rising jet
ARCS = [(30.9, 29.4, 28.6, TOP_RIM - 0.9), (32.1, 29.4, 34.4, TOP_RIM - 0.9)]
FALLS = [(28.0, TOP_RIM + 0.6, 26.4, MID_RIM - 0.8), (35.0, TOP_RIM + 0.6, 36.6, MID_RIM - 0.8),
         (24.2, MID_RIM + 0.6, 21.6, 51.8), (38.8, MID_RIM + 0.6, 41.4, 51.8)]
STREAM, BEAD = '#C8FFF4', '#FFFFFF'
BEADS = 2                # beads on each path at once
LAPS = 4                 # spacings each bead moves a loop: a pixel brightens every FRAMES / LAPS frames
BLUR = [(-0.5, 0.25), (0.0, 0.5), (0.5, 0.25)]   # a bead's positions over its frame, weighted:
                                                  # it fades in and out over two frames, never a flash
BEAD_GAIN = 1.3


def path(x0, y0, x1, y1, kind, n=40):
    """Points along water from (x0, y0) to (x1, y1): 'rise' straight up, 'arc' leaving the
    top of its arc and falling away, 'fall' dropping off a rim, moving outward and steepening."""
    pts = []
    for i in range(n + 1):
        t = i / n
        if kind == 'rise':
            pts.append((x0, y0 + (y1 - y0) * t))
        elif kind == 'arc':
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t * t))
        else:
            pts.append((x0 + (x1 - x0) * (math.sqrt(t) * 0.35 + t * 0.65), y0 + (y1 - y0) * t))
    return pts


def along(pts, s):
    """The point s px along a path."""
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= d:
            t = s / max(d, 1e-9)
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        s -= d
    return pts[-1]


def length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def deposit(acc, x, y, a):
    """Spread brightness a at (x, y) over the four pixels round it (so a bead glides)."""
    x0, y0 = math.floor(x - 0.5), math.floor(y - 0.5)
    fx, fy = x - 0.5 - x0, y - 0.5 - y0
    for (dx, dy, w) in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        p = (x0 + dx, y0 + dy)
        acc[p] = acc.get(p, 0.0) + a * w


def paths():
    out = [path(*j, 'rise') for j in JET]
    out += [path(*a, 'arc') for a in ARCS]
    out += [path(*f, 'fall') for f in FALLS]
    return out


SPLASH = [(26.4, MID_RIM - 1), (36.6, MID_RIM - 1), (21.6, 52.0), (41.4, 52.0)]
RIPPLE_AT = [(21.6, 52.2), (41.4, 52.2)]


def water(v):
    """The water each frame: each path a faint stream with brighter beads gliding along it
    (the jet up, then over and down; the falls down), a little foam where each lands, and in
    the basin rings spreading from where the falls land, two at a time, fading as they go."""
    ps = paths()
    stream = {}
    for pts in ps:
        segs = [(a[0], a[1], b[0], b[1], 0.42) for a, b in zip(pts, pts[1:])]
        for p, a in mk.strokes(segs).items():
            stream[p] = max(stream.get(p, 0.0), a)
    pcx, pcy, prx, pry = POOL
    frames = []
    for k in range(FRAMES):
        beads = {}
        for i, pts in enumerate(ps):
            L = length(pts)
            gap = L / BEADS
            for j in range(BEADS):
                for (dt, w) in BLUR:
                    s = (gap * (j + LAPS * phase(k + dt)) + 0.37 * i * gap) % L
                    x, y = along(pts, s)
                    fade = smoothstep(s / 1.2) * smoothstep((L - s) / 1.2)
                    deposit(beads, x, y, BEAD_GAIN * w * fade)
        rings = {}
        for (lx, ly) in RIPPLE_AT:
            for r in range(2):
                age = (phase(k) + r * 0.5) % 1.0
                R = 0.8 + 6.4 * age
                a = 0.9 * (1 - age) ** 1.1
                for y in range(int(ly - 3), int(ly + 3)):
                    for x in range(int(lx - R) - 2, int(lx + R) + 3):
                        d = math.hypot(x + 0.5 - lx, (y + 0.5 - ly) / 0.32)
                        w = max(0.0, 1 - abs(d - R) / 0.75)
                        if w > 0 and ell(x, y, pcx, pcy, prx, pry) <= 0.92:
                            rings[(x, y)] = max(rings.get((x, y), 0.0), a * w)
        f = {}
        for p in set(stream) | set(beads) | set(rings):
            x, y = p
            if not (0 <= x < N and 0 <= y < N):
                continue
            base = mk.under(v, x, y)
            c = base
            if p in rings:
                c = mix(c, '#E8FFFA', min(1.0, rings[p]))
            if stream.get(p, 0) > 0.12:
                c = mix(c, STREAM, min(0.72, 0.2 + 0.6 * stream[p]))
            if p in beads and (stream.get(p, 0) > 0.05 or p in rings):
                c = mix(c, BEAD, min(1.0, beads[p]))
            if c != base:
                f[p] = c
        for (sx, sy) in SPLASH:
            x, y = int(sx), int(sy)
            for (dx, a) in ((-1, 0.35), (0, 0.7), (1, 0.35)):
                q = (x + dx, y)
                f[q] = mix(f.get(q, mk.under(v, *q)), '#F0FFFA', a)
        frames.append(f)
    return frames


# ---- the potted palm at the left

# Its crown: each frond (angle in degrees from pointing right, counter-clockwise; length px;
# droop px at its tip; how far its leaflets hang, px), drawn back to front.
PALM_FRONDS = [(200, 15, 8, 3.2), (166, 16, 10, 3.6), (128, 14, 7, 3.2), (98, 12, 4, 2.2),
               (68, 12, 6, 3.0), (32, 15, 10, 3.6), (-4, 15, 9, 3.2), (-36, 10, 4, 2.0)]
STIRRING = 6                             # the frond that stirs: the one drooping to the right
STIR = 6.0                               # degrees it lifts at most
LEAF = {'lit': '#9ADCAA', 'top': '#52A882', 'body': '#2C7862', 'fringe': '#184C44', 'heart': '#3A2A26'}
PALM_FOOT = (6.5, 51.0)                  # the trunk's foot
CROWN = (6.0, 27.0)                      # where the fronds spring from
PLANTER = (6.5, 52.5, 5.8, 1.5)


def frond(cx, cy, ang, length, droop, hang, stir=0.0):
    """One frond as {(x, y): tone}: a one-pixel rib arching out from (cx, cy) and drooping
    `droop` px by its tip, and a comb of leaflets hanging from it, every other one longer,
    longest at its middle (up to `hang` px); a frond pointing up carries them either side.
    The rib catches the light near the crown. stir: degrees the frond is lifted."""
    a = math.radians(ang + stir)
    ca, sa = math.cos(a), math.sin(a)
    out = {}
    rib = []
    for s in range(1, int(round(length)) + 1):
        f = s / length
        p = (int(round(cx + ca * s)), int(round(cy - sa * s + droop * f * f)))
        if p not in rib:
            rib.append(p)
    n = len(rib)
    out_x = 1 if ca > 0.2 else -1 if ca < -0.2 else 0
    for i, (x, y) in enumerate(rib):
        f = (i + 1) / n
        if not (0.15 < f < 0.97):
            continue
        full = hang * math.sin(math.pi * f) ** 0.7
        ln = max(1, int(round(full if i % 2 == 0 else 0.55 * full)))
        if out_x == 0:
            for side in (-1, 1):
                for j in range(1, min(2, ln) + 1):
                    out.setdefault((x + side * j, y + j - 1), 'fringe' if j == ln else 'body')
            continue
        for j in range(1, ln + 1):
            q = (x + (out_x if j >= 3 else 0), y + j)
            out[q] = 'fringe' if j == ln else 'body'
    for i, p in enumerate(rib):
        out[p] = 'top'
    for i, (x, y) in enumerate(rib):
        if 0.1 < (i + 1) / n < 0.6 and (x, y - 1) not in out:
            out[(x, y)] = 'lit'
    return out


def crown(stir=0.0):
    """The whole crown, back fronds first, as {(x, y): tone}, the stirring frond lifted by stir."""
    out = {}
    for i, (ang, ln, dr, hg) in enumerate(PALM_FRONDS):
        out.update(frond(CROWN[0], CROWN[1], ang, ln, dr, hg, stir if i == STIRRING else 0.0))
    hx, hy = int(round(CROWN[0])), int(round(CROWN[1]))
    for (dx, dy) in ((0, 0), (-1, 1), (0, 1), (1, 1)):
        out[(hx + dx, hy + dy)] = 'heart'
    return out


def stir_at(k):
    """How far the frond is lifted in frame k: it rises once a loop and settles, held still
    for most of it, the air never quick."""
    u = phase(k)
    return STIR * smoothstep((u - 0.2) / 0.25) * (1 - smoothstep((u - 0.55) / 0.25))


def palm(v):
    """The trunk, the planter and the crown's still pixels into the picture; returns the
    crown's changing pixels each frame (the stirring frond)."""
    fx, fy = PALM_FOOT
    cx, cy = CROWN
    for y in range(int(cy) + 1, int(fy) + 1):
        t = (fy - y) / (fy - cy)
        x0 = fx + (cx - fx) * t ** 1.4
        ring = (y % 3 == 1)
        for x, s in ((int(math.floor(x0 - 0.5)), 5.6), (int(math.floor(x0 + 0.5)), 3.6)):
            v.base.put(x, y, M('mall_trunk', s - (1.4 if ring else 0), 0.9))
    # the planter: a round marble pot with a mint band
    pcx, pcy, rx, ry = PLANTER
    for y in range(int(pcy - ry), N):
        for x in range(int(pcx - rx) - 1, int(pcx + rx) + 2):
            e = ell(x, y, pcx, pcy, rx, ry)
            body = y >= pcy and abs(x + 0.5 - pcx) <= rx - 0.5 * max(0, y - pcy) / 4
            if e <= 1 and y < pcy and ell(x, y, pcx, pcy, rx - 1.2, ry - 0.6) <= 1:
                v.base.put(x, y, M('mall_trunk', 1.6, 0.5))            # soil
            elif e <= 1 or body:
                side = (x + 0.5 - pcx) / rx
                band = int(pcy) + 3 <= y <= int(pcy) + 4
                s = 5.6 - 2.6 * side + (1.2 if e <= 1 else 0)
                v.base.put(x, y, M('mall_mint' if band else 'mall_marble', s, 0.9))
    crowns = [crown(stir_at(k)) for k in range(FRAMES)]
    area = set().union(*crowns)
    frames = []
    for k in range(FRAMES):
        f = {}
        for p in area:
            if 0 <= p[0] < N and 0 <= p[1] < N and v.free(*p):
                f[p] = LEAF[crowns[k][p]] if p in crowns[k] else None
        frames.append(f)
    still = {p for p in frames[0] if all(fr.get(p) == frames[0][p] for fr in frames) and frames[0][p]}
    for p in still:
        v.base.put(*p, C(frames[0][p]))
    moving = []
    for k, fr in enumerate(frames):
        moving.append({p: (c or mk.under(v, *p, k)) for p, c in fr.items() if p not in still})
    if not v.art:
        assert not any(near_calm(*p) for fr in moving for p in fr), 'the frond stirs beside the clock'
    return moving


# ---- the marble bust on its plinth, at the right: a generic young man of our own, sculpted
# (a small signed-distance model, ray-cast and lit from the upper left), his head turned a
# little to our right, short close curls, blank eyes, a cloak over his left shoulder

def sd_ell(p, c, r):
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def sd_sph(p, c, r):
    return np.linalg.norm(p - c, axis=-1) - r


def sd_cap(p, a, b, r):
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


HEAD_AT = (0.0, -5.9, 0.2)      # the head's centre (x right, y down, z toward us; 1 = a pixel)
HEAD_TURN = -22.0               # degrees the head is turned (to our right)
CURLS = 26


def bust_sdf(p):
    """The bust as a signed distance field: the head (skull, jaw, brow, nose, eye sockets, the
    line of the mouth, chin, ears and a cap of short curls), the neck, the chest and shoulders
    cut off round below, and two folds of a cloak over his left shoulder."""
    c, s = math.cos(math.radians(HEAD_TURN)), math.sin(math.radians(HEAD_TURN))
    q = p - np.array(HEAD_AT)
    h = np.stack([q[..., 0] * c - q[..., 2] * s, q[..., 1], q[..., 0] * s + q[..., 2] * c], -1)
    v3 = np.array
    d = sd_ell(h, v3([0, -0.2, 0.0]), v3([3.9, 4.4, 4.0]))
    d = smin(d, sd_ell(h, v3([0, 2.4, 1.2]), v3([2.3, 2.3, 2.4])), 0.8)
    d = smin(d, sd_ell(h, v3([0, -0.6, 3.3]), v3([2.5, 0.55, 0.7])), 0.5)
    d = smin(d, sd_cap(h, v3([0, -0.4, 3.5]), v3([0, 1.4, 4.4]), 0.58), 0.35)
    for sx in (-1.3, 1.3):
        d = smax(d, -sd_sph(h, v3([sx, 0.3, 4.15]), 0.62), 0.45)
    d = smax(d, -sd_cap(h, v3([-0.7, 2.4, 3.7]), v3([0.7, 2.4, 3.7]), 0.18), 0.15)
    d = smin(d, sd_sph(h, v3([0, 3.5, 2.4]), 1.0), 0.6)
    for sx in (-3.35, 3.35):
        d = smin(d, sd_ell(h, v3([sx, 0.4, -0.2]), v3([0.5, 1.0, 0.7])), 0.3)
    rng = np.random.RandomState(4)
    for _ in range(CURLS):
        th, ph = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 1.25)
        cx, cy, cz = 3.4 * math.sin(ph) * math.cos(th), -0.2 - 4.1 * math.cos(ph), 3.7 * math.sin(ph) * math.sin(th)
        if cz > 2.0 and cy > -2.6:
            continue
        d = smin(d, sd_sph(h, v3([cx, cy, cz]), 0.85), 0.25)
    d = smin(d, sd_cap(p, v3([0.0, -2.6, -0.3]), v3([0.0, 2.0, -0.3]), 1.75), 0.7)
    chest = sd_ell(p, v3([0.0, 5.2, -0.4]), v3([5.6, 3.8, 3.2]))
    for sx in (-4.7, 4.7):
        chest = smin(chest, sd_ell(p, v3([sx, 3.4, -0.6]), v3([2.5, 2.0, 2.4])), 1.2)
    chest = smin(chest, sd_ell(p, v3([0.0, 2.2, -0.8]), v3([3.8, 1.4, 2.2])), 1.0)
    chest = smax(chest, -sd_ell(p, v3([0.0, 9.6, 0.0]), v3([9.5, 3.4, 9.0])), 0.6)
    d = smin(d, chest, 1.2)
    d = smin(d, sd_cap(p, v3([5.2, 2.6, 1.4]), v3([0.6, 6.6, 2.4]), 1.5), 0.9)
    return d


BUST_SIZE = (16, 23)
BUST_LIGHT = (-0.7, -0.45, 0.55)


def sculpt(sdf, size, origin, light=BUST_LIGHT, lo=2.2, span=7.4, ss=3):
    """A sprite of a sculpture: {(i, j): ramp step} for each pixel the shape covers at least
    half of, seen straight on (looking down z), lit from `light`: each pixel's shading mostly
    from its centre (crisp features), a little from its 3 x 3 samples (smooth edges)."""
    W, H = size
    xs = (np.arange(W * ss) + 0.5) / ss + origin[0]
    ys = (np.arange(H * ss) + 0.5) / ss + origin[1]
    X, Y = np.meshgrid(xs, ys)
    zhit = np.full(X.shape, np.nan)
    for z in np.arange(10.0, -10.0, -0.05):
        d = sdf(np.stack([X, Y, np.full(X.shape, z)], -1))
        new = np.isnan(zhit) & (d < 0)
        zhit[new] = z
    hit = ~np.isnan(zhit)
    p = np.stack([X, Y, np.where(hit, zhit, 0.0)], -1)
    e = 0.06
    n = np.stack([sdf(p + [e, 0, 0]) - sdf(p - [e, 0, 0]), sdf(p + [0, e, 0]) - sdf(p - [0, e, 0]),
                  sdf(p + [0, 0, e]) - sdf(p - [0, 0, e])], -1)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    lv = np.array(light) / np.linalg.norm(light)
    sh = 0.12 + 0.88 * np.clip(n @ lv, 0, 1)
    cov = hit.reshape(H, ss, W, ss).mean(axis=(1, 3))
    mean = (sh * hit).reshape(H, ss, W, ss).sum(axis=(1, 3)) / np.maximum(hit.reshape(H, ss, W, ss).sum(axis=(1, 3)), 1)
    val = np.where(hit[1::ss, 1::ss], 0.65 * sh[1::ss, 1::ss] + 0.35 * mean, mean)
    out = {(i, j): lo + span * float(val[j, i]) for j in range(H) for i in range(W) if cov[j, i] >= 0.5}
    for (i, j) in list(out):                     # a darker edge on the shadow side, against the wall
        if (i + 1, j) not in out or (i, j + 1) not in out:
            out[(i, j)] -= 1.0
    return out


BUST_AT = (47, 34)                        # the sprite's top-left on the panel
BUST_PINK = 0.3                           # how much pink the marble catches
PLINTH = (49, 56, 60, 63)                 # x0, y0 (its cap), x1, y1
SOCLE = [(54, 52, 57, 5.6), (55, 51, 58, 4.8)]   # the bust's round foot: row, x0, x1, step
_BUST = []


def bust(v):
    if not _BUST:
        _BUST.append(sculpt(bust_sdf, BUST_SIZE, (-BUST_SIZE[0] / 2, -11.5)))
    x0, y0 = BUST_AT
    for (i, j), step in _BUST[0].items():
        v.base.put(x0 + i, y0 + j, M('mall_marble', step, 1.0))
    # the pink of the sunset caught on the marble, strongest on its lit left side
    on = {(x0 + i, y0 + j): smoothstep(1 - i / BUST_SIZE[0]) for (i, j) in _BUST[0]}
    v.tints.append((lambda x, y, k: BUST_PINK * on.get((x, y), 0.0), '#FF5E9E'))
    for (y, a, b, st) in SOCLE:
        for x in range(a, b + 1):
            v.base.put(x, y, M('mall_marble', st + 1.6 * (1 - (x - a) / max(1, b - a)) - 0.8, 0.9))
    px0, py0, px1, py1 = PLINTH
    for y in range(py0, py1 + 1):
        for x in range(px0 - 1, px1 + 2):
            cap = y in (py0, py0 + 1)
            if not cap and x in (px0 - 1, px1 + 1):
                continue
            side = (x - px0) / (px1 - px0)
            s = (7.6 if y == py0 else 5.4) if cap else 6.2 - 3.4 * side
            v.base.put(x, y, M('mall_mint' if cap else 'mall_marble', s, 0.9))


# ---- the light through the vault: two soft shafts from its sunset side, drifting a little

SHAFTS = [(6.6, 3.0, 1.5), (14.6, 3.0, 1.1)]      # where each crosses row 0 (x), its slant (rows a column), half width
SHAFT_C = '#FFC8B4'
SHAFT_DRIFT = 1.5                                 # px either way the shafts drift over the loop


def shaft_cover(k):
    """How much of each pixel the shafts light in frame k: 0..1."""
    dx = SHAFT_DRIFT * math.sin(2 * math.pi * phase(k))
    out = {}
    for (x0, slant, hw) in SHAFTS:
        for y in range(N):
            cx = x0 + dx + y / slant
            for x in range(int(cx - hw) - 2, int(cx + hw) + 3):
                d = abs(x + 0.5 - cx) - hw
                a = 1.0 if d <= 0 else max(0.0, 1 - d / 1.2)
                a *= smoothstep((y - 2) / 10.0) * (1 - smoothstep((y - 44) / 14.0))
                if a > 0 and 0 <= x < N:
                    out[(x, y)] = max(out.get((x, y), 0.0), a)
    return out


def shafts(v):
    """The shafts' light each frame. On the face they come out of the cornice: none beside
    the clock, fading in over the rows under it."""
    out = []
    for k in range(FRAMES):
        f = {}
        for (x, y), a in shaft_cover(k).items():
            if not v.art:
                if near_calm(x, y) or (y < 28 and x > 4):
                    continue
                if 9 <= x <= 56:
                    a *= smoothstep((y - 27) / 5.0)
            f[(x, y)] = a
        out.append(f)
    return out


# ---- the floor's glint: the sunset caught on the polished marble, drifting along it

GLINT_PATH = ((19.0, 61.5), (30.0, 61.5))        # from, to over the loop
GLINT_C = '#FFE8F0'


def glint(v):
    out = []
    (x0, y0), (x1, y1) = GLINT_PATH
    for k in range(FRAMES):
        u = phase(k)
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        a = 0.75 * math.sin(math.pi * u) ** 1.5
        acc = {}
        deposit(acc, x, y, a)
        deposit(acc, x - 1.2, y, 0.45 * a)
        deposit(acc, x + 1.2, y, 0.45 * a)
        out.append(acc)
    return out


# ---- the picture

def paint(v):
    vault(v)
    wall(v)
    signs(v)
    floor(v)
    fountain(v)
    bust(v)
    mk.light(v, -2, 14, 80, 1.6, tint='#D0507A', tint_share=0.16, squash=1.0)      # the sunset from the vault
    fronds = palm(v)
    sh = shafts(v)
    lit = [{p: mix(mk.under(v, *p, k), SHAFT_C, min(1.0, 0.3 * a)) for p, a in sh[k].items() if a > 0.02}
           for k in range(FRAMES)]
    still, changing = mk.still_and_moving(lit)
    for p, c in still.items():
        if v.base.get(*p):
            v.base.put(*p, C(c))
        else:
            v.back.put(*p, C(c))
    v.anim('shafts', changing, role='light', lit=False)
    v.anim('frond', fronds, lit=False)
    v.anim('water', water(v), lit=False)
    gl = glint(v)
    v.anim('glint', [{p: mix(mk.under(v, *p, k), GLINT_C, min(1.0, a)) for p, a in gl[k].items() if a > 0.03}
                     for k in range(FRAMES)], role='light', lit=False)
    held = steady(v)
    v.notes = sum(1 for p in held[0])
    if any(held):
        v.anim('steady', held, role='light', lit=False)


# ---- the flicker guard: no pixel goes on, off and on again (three changes of luma) in under
# half a second, the owner's 2 Hz. Where layers that are each slow enough add up to a quick
# cycle (a bead passing where a shaft's edge drifts, two ripples crossing), the pixel holds its
# light through the gap. The picture is fitted to 240 colours after it is drawn, and the fit can
# turn a wobble of 4 into a flip of 13 wherever two of its colours meet; so the guard counts a
# change wherever a pixel's luma crosses any level, the way the fit could split it.

FLICKER_LUMA = 12                    # the luma change the library's single-flicker check counts
MIN_CYCLE = math.ceil(500.0 / SPEED - 1e-9)   # frames one on-off-on cycle must span at least


def compose(v):
    """The picture each frame, every layer drawn in turn: {(x, y): colour} per frame."""
    out = [dict() for _ in range(FRAMES)]
    for layer in v.layers():
        for k in range(FRAMES):
            out[k].update(layer[2][k])
    return out


def luma(c):
    r, g, b = mk.rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def turns(lum, delta):
    """A pixel's turns over the loop: [(k, +1 or -1)] for each change of at least delta from
    frame k to the next whose direction differs from the turn before (as flicker.py counts)."""
    n = len(lum)
    out = []
    for k in range(n):
        d = lum[(k + 1) % n] - lum[k]
        if abs(d) >= delta and (not out or out[-1][1] != (1 if d > 0 else -1)):
            out.append((k, 1 if d > 0 else -1))
    if len(out) >= 2 and out[0][1] == out[-1][1]:
        out = out[1:]
    return out


def shortest_cycle(lum, delta=FLICKER_LUMA):
    """A pixel's shortest on-off-on cycle in frames, as flicker.py counts it (None: none)."""
    t = turns(lum, delta)
    if len(t) < 3:
        return None
    n = len(lum)
    ks = [k for k, _ in t] + [k + n for k, _ in t]
    return min(ks[i + 2] - ks[i] for i in range(len(t)))


def quick_crossing(lum):
    """The first on-off-on cycle shorter than MIN_CYCLE frames that any level could make of
    this pixel: (k1, k2, k3, level), the three frames whose step crosses the level, or None."""
    n = len(lum)
    vals = sorted(set(round(x, 3) for x in lum))
    for lo, hi in zip(vals, vals[1:]):
        level = (lo + hi) / 2
        cross = [k for k in range(n) if (lum[k] > level) != (lum[(k + 1) % n] > level)]
        if len(cross) < 3:
            continue
        ext = cross + [k + n for k in cross]
        for i in range(len(cross)):
            if ext[i + 2] - ext[i] < MIN_CYCLE:
                return ext[i], ext[i + 1], ext[i + 2], level
    return None


def steady(v):
    """Each frame's colours for the pixels some level could split into a quick cycle, with the
    shorter gap of each such cycle filled by the colour before it (a dark gap by the light
    before it when the two are as long)."""
    comp = compose(v)
    keys = set().union(*comp)
    out = [dict() for _ in range(FRAMES)]
    for p in keys:
        seq = [comp[k].get(p, '#000000') for k in range(FRAMES)]
        if len(set(seq)) == 1:
            continue
        changed = False
        for _ in range(40):
            lum = [luma(c) for c in seq]
            q = quick_crossing(lum)
            if q is None:
                break
            k1, k2, k3, level = q
            first_dark = lum[(k1 + 1) % FRAMES] < level
            if (k2 - k1 < k3 - k2) or (k2 - k1 == k3 - k2 and first_dark):
                src, span = seq[k1 % FRAMES], range(k1 + 1, k2 + 1)
            else:
                src, span = seq[k2 % FRAMES], range(k2 + 1, k3 + 1)
            for kk in span:
                seq[kk % FRAMES] = src
            changed = True
        if changed:
            for k in range(FRAMES):
                out[k][p] = seq[k]
    return out


def written_flicker():
    """flicker.py's count on the scenes as written (after the palette fit): for the face and
    the art version, the pixels whose shortest on-off-on cycle is under half a second."""
    import json
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'landscape'))
    from lib import render_frames
    out = {}
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        with open(os.path.join(OUT, rel)) as fh:
            sc = json.load(fh)
        fr = render_frames(dict(sc, device_text=[]))
        lum = np.stack([0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in fr])
        bad = {}
        for y in range(N):
            for x in range(N):
                c = shortest_cycle(list(lum[:, y, x]))
                if c is not None and c * sc['speed_ms'] < 500:
                    bad[(x, y)] = c * sc['speed_ms'] / 1000.0
        out[name] = bad
    return out


# ---- review sheets

OUT = os.path.join(mk.DESIGNS, SLUG)


def rendered(art=False):
    import json
    path_ = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    with open(path_) as fh:
        sc = json.load(fh)
    return mk.render_frames(sc)


def moments(frames=(0, 5, 10, 15), name='zoom-moments.png', art=False, scale=8, cols=None):
    from PIL import Image
    fr = rendered(art)
    cols = cols or len(frames)
    rows = (len(frames) + cols - 1) // cols
    s = 64 * scale
    out = Image.new('RGB', (cols * (s + 8) - 8, rows * (s + 8) - 8), (40, 40, 40))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k].astype('uint8')).resize((s, s), Image.NEAREST)
        out.paste(im, ((i % cols) * (s + 8), (i // cols) * (s + 8)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


def crop(box, frames=tuple(range(FRAMES)), name='zoom-crop.png', scale=12, art=False, cols=10):
    from PIL import Image
    fr = rendered(art)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    rows = (len(frames) + cols - 1) // cols
    out = Image.new('RGB', (cols * (w + 6) - 6, rows * (h + 6) - 6), (60, 60, 60))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8')).resize((w, h), Image.NEAREST)
        out.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


def small(name='zoom-small.png'):
    """The face and the art version at 1x, 2x and 3x, as they read from across a room."""
    from PIL import Image
    ims = []
    for art in (False, True):
        f = Image.fromarray(rendered(art)[0].astype('uint8'))
        ims += [f, f.resize((128, 128), Image.NEAREST), f.resize((192, 192), Image.NEAREST)]
    out = Image.new('RGB', (2 * (64 + 128 + 192 + 24), 200), (40, 40, 40))
    x = 0
    for im in ims:
        out.paste(im, (x, 0))
        x += im.size[0] + 8
    p = os.path.join(OUT, name)
    out.save(p)
    return p


KEEP = sorted({mk.stops_colour(mk.SKY_TOP, y).upper() for y in range(mk.SKY_TOP[-1][0] + 1)})

def paint_noted(v):
    paint(v)
    print('face' if not v.art else 'art', 'pixels held against a quick flicker:', v.notes)


if __name__ == '__main__':
    mk.build(SLUG, paint_noted, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    fl = written_flicker()
    for name, bad in fl.items():
        if bad:
            worst = min(bad, key=bad.get)
            print(f'{name} flicker: {len(bad)} px cycle on-off-on in under 0.5 s; worst {worst} {bad[worst]:.2f} s')
        else:
            print(f'{name} flicker: none under 0.5 s')
    if '--quick' not in sys.argv:
        print(moments(frames=(0,), name='zoom-1.png', scale=10))
        print(moments(frames=(0,), name='zoom-1-art.png', art=True, scale=10))
        print(small())
        print(crop((18, 27, 45, 60), frames=tuple(range(0, FRAMES, 2)), name='zoom-fountain.png', scale=8, cols=5))


def motion_map(art=False, name='zoom-motion.png', scale=6):
    """Where the loop moves: each pixel's biggest change from its own mean over the loop,
    bright where it changes most, beside frame 0."""
    import numpy as np_
    from PIL import Image
    fr = np_.stack(rendered(art)).astype(float)
    dev = np_.abs(fr - fr.mean(axis=0)).max(axis=0).max(axis=-1)
    heat = np_.clip(dev * 3, 0, 255).astype('uint8')
    a = Image.fromarray(fr[0].astype('uint8')).resize((64 * scale, 64 * scale), Image.NEAREST)
    b = Image.fromarray(heat).convert('RGB').resize((64 * scale, 64 * scale), Image.NEAREST)
    out = Image.new('RGB', (128 * scale + 8, 64 * scale), (40, 40, 40))
    out.paste(a, (0, 0))
    out.paste(b, (64 * scale + 8, 0))
    p = os.path.join(OUT, name)
    out.save(p)
    return p
