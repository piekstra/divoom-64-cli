"""disco-floor: Disco Floor, Music I: Late Night Radio's disco night.

The dance floor of a club late at night, under a mirror ball. On the face the club's dark
ceiling (the kit's calm dark) runs off the panel's edges behind the clock, and the ball hangs
just under the date on a short rod that disappears into that dark: a silver sphere of small
square facets with dark seams between them, those turned up toward the spotlight blazing
silver, those turned down showing the floor's colours, the rest the dark room. Below it a fan
of thin rays, the spotlight thrown back off the facets, spreads through the haze.

The floor is square glass tiles in one-point perspective, four rows deep, each lit from below:
dark at its frame, glowing brightest in its middle, every other tile a little dimmer, so it
reads as a checkerboard; each row runs through magenta, amber, violet and teal, and the far
rows fade into the haze. Over the floor's back edge the haze glows rose and violet with the
floor's light, and three dancers of our own stand against it in silhouette, spaced across the
floor with air round the ball: dark shapes, every limb at least two pixels thick and every
head round on a narrow neck, each rimmed in the colour of the tile it stands on, strongly on
the side toward the middle of the room and on top. At the front left a man in flared trousers
with both arms up in a V, clear of his head; at the front right a woman turning, one arm raised
clear of her head and the other held out level, her skirt and long hair swinging; at the back
on the left, smaller, a woman in a short dress with a big round head of hair. No famous pose:
nobody points across the room.

The loop is two bars of the tune (20 frames of 200 ms, 120 bpm: a beat is 2.5 frames):
- the ball turns two facets a loop; four glints, set a beat apart, flare on facets across its
  lit side in turn (one every beat), each with a small four-point star;
- the rays turn with it, one ray's gap a loop, each fading in at one side and out at the other;
- sparkles (20 on the face, so the dark wall round the ball stays quiet, and 40 in the art
  version) drift slowly right across the walls, the dancers and the floor, each fading in and
  out over 12 frames;
- each tile swaps to the colour two along and back once each in the loop (every 2 s), the
  change spreading outward from under the ball in slow rings, so no step changes more than 5
  of the 44 tiles; the haze, the ball's lower facets and the dancers' rims follow the tiles;
- the dancers move a beat a pose, each pose held two or three frames: knees bent on beats one
  and three, a step to one side on two and to the other on four; the woman at the front turns
  once a bar (front, side on, her back, side on), and the woman at the back throws her arm up
  on the first beat of each bar (frames 0-1 and 10-11).
No pixel changes faster than twice a second, over the loop or in a single flicker: the dancers'
poses are held, the ball's facets hold their light through a dip shorter than half a second,
any sparkle that would make a pixel blink faster is left out, and wherever a pixel's light would
still go on, off and on again within half a second it holds instead. Each is measured with a
margin, and the scenes are read back after their colours are fitted to the palette and built
again with any flicker the fit made held too. Nothing changes in the clock's space or within
three pixels of it.

The art version hangs the ball higher and larger from a box truss across the ceiling, with
two cans on the side walls whose beams cross the haze up to it and its rays fanning out all
round, the floor and the dancers as on the face, and sparkles over the whole wall.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'disco-floor'
FRAMES = 20
SPEED = 200          # 20 frames of 200 ms: 4 s, two bars of the tune at 120 bpm (a beat is 2.5 frames)
BAR = 10             # frames a bar
META = {"title": "Disco Floor", "category": "creative",
        "description": "A mirror ball throws sparkles over a lit dance floor of coloured tiles and dancers "
                       "in silhouette. #disco #dancefloor #pixelart"}


def lit(c, k):
    """A colour scaled toward black (k < 1) or toward white (k > 1)."""
    return mix(c, '#000000', 1 - k) if k <= 1 else mix(c, '#FFFFFF', min(1.0, k - 1))


def avg(cs):
    cs = list(cs)
    return mk.hexc([sum(mk.rgb(c)[q] for c in cs) / len(cs) for q in range(3)])


# ---- the floor: square tiles in one-point perspective, lit from below

VX, VY = 32.0, 14.0      # the vanishing point (eye level, behind the clock)
FH = 50.0                # focal length x eye height: depth 1 is the panel's foot
FLOOR_TOP = 46           # the floor's back edge
ROWS = 4
Z_BACK = FH / (FLOOR_TOP - VY)
T = (Z_BACK - 1.0) / ROWS
F = 8.5 / T              # a tile at the front is 8.5 px wide

# each colour: a tile's edge, its body and its glowing middle
TILE = {
    'magenta': ('#3E0834', '#A81E84', '#FF6AC8'),
    'amber':   ('#4A1E06', '#BC6618', '#FFC060'),
    'violet':  ('#1C0C44', '#5C32B0', '#AE88FF'),
    'teal':    ('#062A34', '#11808C', '#70E4DC'),
}
CYCLE = ['magenta', 'amber', 'violet', 'teal']
CHANGE = 10              # frames between a tile's colour changes: one every 2 s, twice a loop
WAVE = 2.45              # frames the change takes to travel a tile outward
# where the wave starts: under the ball, a fifth of a tile off the middle, so tiles on either
# side change a frame apart and never more than 5 of the 44 change at once
CENTRE = (0.2, 1.5)
GROUT = '#0A0512'
HAZE = '#4A2058'         # what the far rows fade toward: the haze


def tile_at(x, y):
    """The tile under screen point (x, y): (i, j, u, w), u and w the point's place in it, 0..1."""
    z = FH / max(0.01, y - VY)
    X = (x - VX) * z / F
    j = (z - 1.0) / T
    i = X / T + 0.5
    return math.floor(i), math.floor(j), i - math.floor(i), j - math.floor(j)


def tile_name(i, j, k):
    """The colour tile (i, j) shows in frame k: every row runs through the four colours, the next
    row two along, and every CHANGE frames each tile swaps to the colour two along (magenta and
    violet, amber and teal, a change of hue at much the same lightness) and later swaps back, the
    change spreading outward from under the ball in rings."""
    ci, cj = CENTRE
    psi = int(math.floor(WAVE * math.hypot(i - ci, j - cj) + 0.5))
    swap = ((k - psi) // CHANGE) % 2
    return CYCLE[(i + 2 * j + 2 * swap) % 4]


def tile_rgb(i, j, k, part=1):
    return TILE[tile_name(i, j, k)][part]


def floor_frame(k, ss=3):
    """The floor in frame k: {(x, y): colour}, each tile a glowing pane in a dark frame."""
    out = {}
    g = 0.075                                      # the frame's half width, in tiles
    for y in range(FLOOR_TOP, N):
        for x in range(N):
            acc = [0.0, 0.0, 0.0]
            for sy in range(ss):
                for sx in range(ss):
                    i, j, u, w = tile_at(x + (sx + 0.5) / ss, y + (sy + 0.5) / ss)
                    if j >= ROWS or min(u, 1 - u, w, 1 - w) < g:
                        c = GROUT
                    else:
                        edge, body, hot = TILE[tile_name(i, j, k)]
                        e = max(abs(u - 0.5), abs(w - 0.5)) * 2
                        s = 1 - smoothstep((e - 0.05) / 0.95)
                        c = mix(edge, body, min(1.0, s / 0.55)) if s < 0.55 else mix(body, hot, (s - 0.55) / 0.45)
                        if (i + j) % 2:
                            c = lit(c, 0.8)                         # the checkerboard: every other pane a little dimmer
                        c = mix(c, HAZE, 0.38 * (j / (ROWS - 1)) ** 1.2)  # the far rows in the haze
                    r = mk.rgb(c)
                    for q in range(3):
                        acc[q] += r[q]
            out[(x, y)] = mk.hexc([a / (ss * ss) for a in acc])
    return out


# ---- the haze: the floor's coloured light in the air over it

HAZE_TOP = 28            # the haze over the floor fades out above this row


HAZE_C = '#7A2C6C'        # the haze's own colour where the floor lights it: a warm rose


def haze_colour(x, k):
    """The haze's colour over column x in frame k: its own violet, warmed by the tiles below."""
    cs = []
    for dx in range(-10, 11, 4):
        i, _, _, _ = tile_at(x + 0.5 + dx, FLOOR_TOP + 2.0)
        cs.append(tile_rgb(i, ROWS - 1, k, 2))
    return mix(HAZE_C, lit(avg(cs), 0.8), 0.45)


def haze_frame(v, k):
    """The floor's coloured light in the haze over it, strongest at the floor, in frame k."""
    out = {}
    for y in range(HAZE_TOP, FLOOR_TOP):
        a = 0.92 * smoothstep((y - HAZE_TOP) / (FLOOR_TOP - HAZE_TOP)) ** 1.25
        for x in range(N):
            if not v.art and near_calm(x, y):
                continue
            p = v.back.get(x, y)
            out[(x, y)] = mix(p[1], haze_colour(x, k), a)
    return out


# ---- the mirror ball

BALL_FACE = (32.5, 36.5, 8.0)        # centre x, y and radius on the face: low, under the date
BALL_ART = (32.5, 17.5, 9.0)         # the art version: high in the middle, hung from the rig
NF, NL = 16, 8                       # facets round the ball, and from pole to pole
DPHI, DLAM = 2 * math.pi / NF, math.pi / NL
# facets the ball turns a loop: its facets' pattern repeats every TURN facets round it, so the
# loop closes
TURN = 2


def hash01(*a):
    """A steady pseudo-random 0..1 from whole numbers (each facet's own shade)."""
    h = 0x811C9DC5
    for v in a:
        h = ((h ^ (int(v) & 0xFFFF)) * 0x1000193) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x2C1B3C6D) & 0xFFFFFFFF
    h ^= h >> 12
    return (h & 0xFFFF) / 65535.0


# the glints: a facet flares when it turns to face a light. Each is (the facet's place round the
# ball, in facets from the front; its latitude, rad; the frame it flares in): the lights are set
# so the flares come one after another across the lit side.
GLINTS = [(-1, 0.45, 0.0), (1, 0.1, 2.5), (-2, -0.2, 5.0), (0, 0.6, 7.5)]


def glint_lights():
    """The direction of each glint's light, so its facet flares in its frame (and again a half
    loop later, as the next facet but one comes round): a flare on every beat."""
    out = []
    for (fi, lam, kpk) in GLINTS:
        phi = DPHI * (fi + 0.5) - TURN * DPHI * kpk / FRAMES
        lam = (math.floor((lam + math.pi / 2) / DLAM) + 0.5) * DLAM - math.pi / 2
        n = (math.cos(lam) * math.sin(phi), -math.sin(lam), math.cos(lam) * math.cos(phi))
        out.append((2 * n[2] * n[0], 2 * n[2] * n[1], 2 * n[2] * n[2] - 1))
    return out


LIGHTS = glint_lights()
SPEC = (-0.42, -0.5, 0.76)           # where the spotlight's reflection is brightest: the upper left


def ball_frame(cx, cy, R, k):
    """The ball in frame k: {(x, y): colour}, and each glint's strength {glint: (x, y, 0..1)}.
    Each facet is a little flat mirror: what it shows depends on where it faces. Those turned
    up to the spotlight blaze silver, those turned down show the floor's colours, the rest the
    dark room, each a little different; dark seams run between them."""
    out, flare = {}, {}
    th = TURN * DPHI * k / FRAMES
    sl = math.sqrt(sum(a * a for a in SPEC))
    spec = tuple(a / sl for a in SPEC)
    for y in range(int(cy - R) - 1, int(cy + R) + 2):
        for x in range(int(cx - R) - 1, int(cx + R) + 2):
            dx, dy = (x + 0.5 - cx) / R, (y + 0.5 - cy) / R
            r2 = dx * dx + dy * dy
            if r2 > 1.0:
                continue
            nz = math.sqrt(1 - r2)
            phi = math.atan2(dx, nz) + th
            lam = math.asin(max(-1.0, min(1.0, -dy)))
            fi, fj = math.floor(phi / DPHI), math.floor((lam + math.pi / 2) / DLAM)
            pc = (fi + 0.5) * DPHI - th
            lc = (fj + 0.5) * DLAM - math.pi / 2
            n = (math.cos(lc) * math.sin(pc), -math.sin(lc), math.cos(lc) * math.cos(pc))
            # the facet's normal against the half vector between the eye and the spotlight
            hv = sum(a * b for a, b in zip(n, spec))
            rnd = hash01(fi % TURN, fj, 7)
            down = smoothstep((n[1] + 0.05) / 0.6)                # how squarely it faces the floor
            if hash01(fi % TURN, fj, 11) < down:
                fc = tile_rgb(int(hash01(fi % TURN, fj, 3) * 9) - 4, int(hash01(fi % TURN, fj, 5) * 4), k, 2)
                c = mix('#241C36', fc, 0.3 + 0.5 * rnd * (0.5 + 0.5 * down))   # turned down: the floor's colours
            else:
                c = mix('#1E1C30', '#5C5A7C', rnd)                # the dark room
            sheen = max(0.0, hv) ** 3
            c = mix(c, mix('#B8B8D4', '#F4F4FF', rnd), min(1.0, 1.25 * sheen))
            # the seams between facets
            u = phi / DPHI - fi
            w = (lam + math.pi / 2) / DLAM - fj
            seam = min(u, 1 - u) * nz * R * DPHI < 0.4 or min(w, 1 - w) * R * DLAM < 0.4
            if seam:
                c = lit(c, 0.62)
            if r2 > 0.82:
                c = lit(c, 0.7)
            # the glints: a facet flaring as it turns to face a light
            rr = (2 * n[2] * n[0], 2 * n[2] * n[1], 2 * n[2] * n[2] - 1)
            for gi, L in enumerate(LIGHTS):
                g = max(0.0, sum(a * b for a, b in zip(rr, L))) ** 140
                if g > 0.03:
                    c = mix(c, '#FFFFFF', min(1.0, g * 1.4))
                    if g > flare.get(gi, (0, 0, 0))[2]:
                        flare[gi] = (x, y, g)
            out[(x, y)] = c
    return out, flare


def stars(flare):
    """A four-point star round each glint as it flares: {(x, y): 0..1}."""
    out = {}
    for (gx, gy, g) in flare.values():
        if g < 0.35:
            continue
        arm = 1 if g < 0.6 else 2 if g < 0.9 else 3
        for d in range(1, arm + 1):
            a = min(1.0, 1.2 * g) * (1 - 0.28 * d)
            for (x, y) in ((gx + d, gy), (gx - d, gy), (gx, gy + d), (gx, gy - d)):
                out[(x, y)] = max(out.get((x, y), 0.0), a)
    return out


# ---- the rays: the spotlight's light thrown back off the facets, a fan of thin shafts in the haze

RAY_C = '#FFE6E0'
RAY_GAP = 17.0           # degrees between the rays
RAY_LEN = 28.0           # px a ray shows beyond the ball


def rays(v, cx, cy, R, k):
    """The fan of rays below the ball in frame k: {(x, y): 0..1}. The fan turns with the ball,
    one ray's gap a loop, each ray fading in at one side and out at the other."""
    lo, hi = (8.0, 172.0) if not v.art else (-24.0, 204.0)
    out = {}
    shift = RAY_GAP * k / FRAMES
    m = 0
    while True:
        a = lo + RAY_GAP * m - shift + RAY_GAP
        m += 1
        if a > hi + RAY_GAP:
            break
        if a < lo or a > hi:
            continue
        edge = smoothstep(min(a - lo, hi - a) / 22.0)
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        for y in range(N):
            for x in range(N):
                px, py = x + 0.5 - cx, y + 0.5 - cy
                t = px * ux + py * uy
                if t < R + 0.5 or t > R + RAY_LEN:
                    continue
                d = abs(px * uy - py * ux)
                s = math.exp(-(d / (0.45 + 0.03 * t)) ** 2)
                fade = (1 - (t - R) / RAY_LEN) ** 1.3 * smoothstep((t - R) / 3.0)
                val = (0.34 if v.art else 0.3) * s * fade * edge
                if val > 0.02:
                    out[(x, y)] = max(out.get((x, y), 0.0), val)
    return out


# ---- the spotlights: two small cans on the side walls, their beams through the haze to the ball

def beam(p0, p1, w0, w1):
    """A soft beam from p0 to p1, w0 px wide at p0 and w1 at p1, brightest along its middle and
    fading a little as it goes: {(x, y): 0..1}."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    out = {}
    for y in range(N):
        for x in range(N):
            px, py = x + 0.5 - x0, y + 0.5 - y0
            t = px * ux + py * uy
            if t < 0 or t > L:
                continue
            d = abs(px * uy - py * ux)
            hw = 0.5 * (w0 + (w1 - w0) * t / L)
            s = math.exp(-1.4 * (d / (hw + 0.6)) ** 2)
            if s > 0.04:
                out[(x, y)] = s * (1.0 - 0.35 * t / L)
    return out


LAMPS = [(2.0, 33.5), (62.0, 33.5)]   # the art version's cans, on the side walls


def lamps(v):
    """The two cans on the walls: a dark body, a bright lens toward the ball."""
    for (lx, ly), side in zip(LAMPS, (1, -1)):
        x, y = int(lx), int(ly)
        for (dx, dy, c) in ((0, -1, '#3A3248'), (0, 0, '#4A4058'), (0, 1, '#241E30'), (-side, 0, '#1A1626'),
                            (-side, -1, '#141020'), (-side, 1, '#141020'), (side, 0, '#FFF6DE'),
                            (side, -1, '#E8D0A8'), (side, 1, '#A88E70')):
            if 0 <= x + dx < N:
                v.base.put(x + dx, y + dy, C(c))


TRUSS = (2, 6)           # the art version's ceiling truss: its top and bottom rails' rows


def truss(v):
    """The art version's rig: a box truss across the ceiling, two rails with a zigzag of braces
    between them, lit faintly from below."""
    y0, y1 = TRUSS
    for x in range(N):
        v.base.put(x, y0 - 1, C('#1A1828'))
        v.base.put(x, y0, C('#4A4862'))
        v.base.put(x, y1, C('#5A5874'))
        v.base.put(x, y1 + 1, C('#22202E'))
        ph = x % 6
        yb = y0 + 1 + (ph if ph < 3 else 5 - ph) * (y1 - y0 - 2) / 2.0
        v.base.put(x, int(round(yb)), C('#34324A'))


# ---- the dancers: silhouettes of our own, drawn from joints so they move smoothly

def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy
    t = 0.0 if ll == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / ll))
    return math.hypot(px - ax - t * dx, py - ay - t * dy), t


def inside_poly(px, py, pts):
    c = False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > py) != (by > py) and px < ax + (bx - ax) * (py - ay) / (by - ay):
            c = not c
    return c


def raster(shapes, fx, fy, s):
    """The pixels a figure's shapes cover, placed with its feet at (fx, fy) and scaled by s:
    {(x, y): part}. shapes: ('cap', part, x0, y0, x1, y1, r0, r1), ('disc', part, x, y, rx, ry)
    or ('poly', part, [(x, y), ...]), in px of the figure at scale 1, y up from its feet."""
    out = {}
    for sh in shapes:
        kind, part = sh[0], sh[1]
        if kind == 'cap':
            _, _, x0, y0, x1, y1, r0, r1 = sh
            xs, ys = (x0, x1), (y0, y1)
            pad = max(r0, r1)
        elif kind == 'disc':
            _, _, cx, cy, rx, ry = sh
            xs, ys, pad = (cx,), (cy,), max(rx, ry)
        else:
            pts = sh[2]
            xs, ys, pad = [p[0] for p in pts], [p[1] for p in pts], 0
        X0 = int(math.floor(fx + s * (min(xs) - pad))) - 1
        X1 = int(math.ceil(fx + s * (max(xs) + pad))) + 1
        Y0 = int(math.floor(fy + s * (min(ys) - pad))) - 1
        Y1 = int(math.ceil(fy + s * (max(ys) + pad))) + 1
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                qx, qy = (x + 0.5 - fx) / s, (y + 0.5 - fy) / s
                if kind == 'cap':
                    d, t = seg_d(qx, qy, x0, y0, x1, y1)
                    hit = d <= r0 + (r1 - r0) * t
                elif kind == 'disc':
                    hit = ((qx - cx) / rx) ** 2 + ((qy - cy) / ry) ** 2 <= 1
                else:
                    hit = inside_poly(qx, qy, pts)
                if hit:
                    out[(x, y)] = part
    return out


def limb(part, pts, r0, r1=None):
    r1 = r0 if r1 is None else r1
    out = []
    n = len(pts) - 1
    for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
        out.append(('cap', part, ax, ay, bx, by, r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n))
    return out


# Each bar is four poses, one a beat, held two or three frames so no edge flickers: a dip on
# beats one and three (frames 0-1 and 5-6), a step right on two (2-4) and left on four (7-9).
SEG = [0, 0, 1, 1, 1, 2, 2, 3, 3, 3]
STEP = [0.0, 1.0, 0.0, -1.0]          # side to side, px, each beat
DIP = [1, 0, 1, 0]                    # knees bent on one and three


def man_arms_up(k):
    """A man with both arms up in a V, well clear of his head, stepping side to side in flared
    trousers."""
    s = SEG[k % BAR]
    u = STEP[s] * 1.0
    b = DIP[s] * 1.0
    hx = -0.35 * u
    sh = []
    for side in (-1, 1):
        sh += limb('leg', [(side * 1.5 + hx, -11.2 + b), (side * 2.2 + 0.3 * hx, -5.8 + 0.6 * b),
                           (side * 3.0, -0.7)], 1.3, 1.7)
        sh += limb('arm', [(side * 3.1 + u, -18.6 + b), (side * 4.5 + u, -22.2 + b),
                           (side * 5.7 + 1.1 * u, -26.3 + b)], 1.25, 1.2)
        sh.append(('disc', 'hand', side * 5.9 + 1.1 * u, -27.0 + b, 1.3, 1.35))
    sh.append(('poly', 'body', [(-3.9 + u, -19.9 + b), (3.9 + u, -19.9 + b), (2.5 + hx, -12.8 + b),
                                (-2.5 + hx, -12.8 + b)]))
    sh.append(('poly', 'body', [(-2.7 + hx, -13.4 + b), (2.7 + hx, -13.4 + b), (2.9 + hx, -10.6 + b),
                                (-2.9 + hx, -10.6 + b)]))
    sh.append(('cap', 'body', u, -19.6 + b, u, -21.0 + b, 1.0, 1.0))
    sh.append(('disc', 'head', u * 1.1, -23.1 + b, 2.15, 2.35))
    return sh


# her turn, a beat a pose: facing us, side on, her back to us (the first pose mirrored), side on
TWIRL_FACE = [1.0, 0.0, -1.0, 0.0]        # which way she faces: 1 front, -1 away, 0 side on
TWIRL_SKIRT = [1.0, 0.5, -1.0, -0.5]      # the skirt's swing as she goes round


def woman_twirl(k):
    """A woman turning once a bar: one arm raised clear of her head, the other held out level,
    her skirt flaring to one side and her long hair to the other. Seen from behind she is her
    own silhouette mirrored; side on she is narrower, the held-out arm short toward us."""
    s = SEG[k % BAR]
    m = TWIRL_FACE[s]
    side_on = m == 0
    sw = TWIRL_SKIRT[s]
    mx = 1.0 if m >= 0 else -1.0
    w = 0.66 if side_on else 1.0
    u = 0.4 * sw
    sh = []
    for side in (-1, 1):
        sh += limb('leg', [(side * 1.2 * w, -8.5), (side * 1.55 * w, -0.8)], 1.2, 1.15)
        sh.append(('cap', 'leg', side * 1.5 * w, -0.6, side * 1.5 * w + 1.1, -0.4, 0.8, 0.8))
    hem = (5.2 + 1.0 * abs(sw)) * (0.8 if side_on else 1.0)
    sh.append(('poly', 'skirt', [(-2.0 * w + u, -14.0), (2.0 * w + u, -14.0), (hem + 1.8 * sw, -7.4),
                                 (1.2 * sw, -6.7), (-hem + 1.8 * sw, -7.4)]))
    sh.append(('poly', 'body', [(-2.9 * w + u, -19.7), (2.9 * w + u, -19.7), (1.8 * w + u, -13.6),
                                (-1.8 * w + u, -13.6)]))
    sh.append(('cap', 'body', u, -19.5, u, -20.9, 0.95, 0.95))
    sh.append(('disc', 'head', u + 0.2 * mx, -22.8, 2.0 * (0.92 if side_on else 1.0), 2.25))
    sh.append(('cap', 'hair', u - 0.2 * mx, -23.2, u - 1.0 * sw - 1.0 * mx, -18.4, 1.7, 1.35))
    # the raised arm, on her left, a clear gap between it and her head
    sh += limb('arm', [(-2.5 * w * mx + u, -19.0), (-4.9 * mx + u, -22.4), (-4.6 * mx + u, -27.6)], 1.25, 1.15)
    sh.append(('disc', 'hand', -4.6 * mx + u, -28.2, 1.25, 1.3))
    # the other held out level at her right; side on it points at us, so it is short
    reach = 2.0 if side_on else REACH
    sh += limb('arm', [(2.5 * w * mx + u, -18.8), ((2.5 + 0.55 * reach) * mx + u, -19.4),
                       ((2.5 + reach) * mx + u, -19.9)], 1.25, 1.15)
    return sh


REACH = 4.4                       # how far the twirler's held-out arm reaches, facing us or away


THROW = [1, 0, 0, 0]              # her arm goes up on the first beat of each bar (frames 0-1, 10-11)
THROW_SIDE = -1                   # which arm goes up: 1 her right (our right), -1 her left (ours)
SWAY_PHASE = 0                    # beats her step side to side runs behind the man's


def woman_throw(k):
    """A woman in a short dress with a big round head of hair, stepping side to side, who throws
    one arm straight up, well clear of her head, on the first beat of each bar. She stands at the
    back of the floor, drawn smaller, so her shapes are made thicker to stay two pixels wide, and
    her neck is narrow so her head stays round and clear."""
    s = SEG[k % BAR]
    u = STEP[(s + SWAY_PHASE) % 4] * 1.1
    b = DIP[s] * 0.8
    t = THROW_SIDE
    sh = []
    for side in (-1, 1):
        sh += limb('leg', [(side * 1.3 - 0.3 * u, -9.0 + b), (side * 1.8, -0.7)], 1.55, 1.5)
    sh.append(('poly', 'skirt', [(-2.2 - 0.3 * u, -13.4 + b), (2.2 - 0.3 * u, -13.4 + b), (4.4 - 0.6 * u, -7.6 + b),
                                 (-4.4 - 0.6 * u, -7.6 + b)]))
    sh.append(('poly', 'body', [(-3.2 + u, -19.8 + b), (3.2 + u, -19.8 + b), (2.0, -12.8 + b), (-2.0, -12.8 + b)]))
    sh.append(('cap', 'body', u, -19.5 + b, u, -21.2 + b, 0.95, 0.95))
    sh.append(('disc', 'head', u, -24.0 + b, 2.95, 2.95))
    for side in (-1, 1):
        if THROW[s] and side == t:
            sh += limb('arm', [(side * 3.0 + u, -19.2 + b), (side * 5.9 + u, -23.4 + b), (side * 6.3 + u, -29.0 + b)],
                       1.55, 1.45)
            sh.append(('disc', 'hand', side * 6.35 + u, -29.8 + b, 1.6, 1.7))
        else:
            sh += limb('arm', [(side * 2.9 + u, -18.9 + b), (side * 3.7 + 0.6 * u, -15.2 + b),
                               (side * 3.5 + 0.3 * u, -11.4 + b)], 1.55, 1.45)
    return sh


# (pose, feet x, feet y, scale)
DANCERS = [(man_arms_up, 7.0, 63.0, 0.9), (woman_twirl, 56.5, 63.0, 0.9), (woman_throw, 19.0, 48.0, 0.69)]

TONE = {'leg': '#0D0816', 'body': '#140C20', 'skirt': '#1A0E24', 'arm': '#120A1E', 'hand': '#120A1E',
        'head': '#140C1E', 'hair': '#0C0612'}


def dancers_frame(k):
    """The dancers in frame k, nearest last: a {(x, y): part} each, and the tile each stands on."""
    out = []
    for (pose, fx, fy, s) in sorted(DANCERS, key=lambda d: d[2]):
        i, j, _, _ = tile_at(fx + 0.5, fy - 0.5)
        out.append((raster(pose(k), fx, fy, s), (i, max(0, min(ROWS - 1, j)))))
    return out


RIM_IN, RIM_TOP, RIM_OUT = 0.72, 0.5, 0.32      # the rim's strength: toward the middle, on top, outside


def shade_dancers(figs, k):
    """Colour the dancers: dark tones with a rim in the colour of the tile each stands on, lit
    from below. Above the floor's back edge the rim is strong on the side toward the middle of
    the room and on tops that face up (not the steps of a slanting arm, so an arm keeps a dark
    side), and fainter on the outer side where the shape is wide enough to keep its dark middle
    (never a head's, which would read as a ring); in front of the floor only a faint rim shows,
    as the tiles behind outline the legs already."""
    out = {}
    for px, (ti, tj) in figs:
        rim = TILE[tile_name(ti, tj, k)][2]
        for (x, y), part in px.items():
            c = TONE[part]
            inward = 1 if x < VX else -1
            toward, away = (x + inward, y), (x - inward, y)
            up = y <= FLOOR_TOP
            if toward not in px:
                c = mix(c, rim, RIM_IN if up else 0.3)
            elif up and not any((x + dx, y - 1) in px for dx in (-1, 0, 1)):
                c = mix(c, lit(rim, 1.15), RIM_TOP)          # a top that faces up: heads, shoulders, hands
            elif up and part != 'head' and away not in px and (x + 2 * inward, y) in px:
                c = mix(c, rim, RIM_OUT)
            out[(x, y)] = c
    return out


# ---- the sparkles: spots of light thrown by the ball, drifting slowly across the room

LIFE = 12                # frames a spot shows
DRIFT = 0.45             # px a frame, to the right as the ball turns


def sparkle_paths(v, count, avoid, seed=5):
    """Spots: (x0, y0, first frame, size) each, placed so that no pixel is lit by two spots
    within five frames of each other."""
    rnd = random.Random(seed)
    spots, used = [], {}
    tries = 0
    while len(spots) < count and tries < count * 300:
        tries += 1
        x0, y0 = rnd.uniform(-4, 60), rnd.uniform(0 if v.art else 0, 62)
        ph = rnd.randrange(FRAMES)
        size = 0.5 if rnd.random() < 0.65 else 0.75
        cells, ok = {}, True
        for t in range(LIFE):
            x, y = int(round(x0 + DRIFT * t)), int(round(y0))
            k = (ph + t) % FRAMES
            ring = ((x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            if any(p in avoid for p in ring) or (not v.art and any(near_calm(*p) for p in ring)):
                ok = False
                break
            for p in ring:
                for kk in used.get(p, ()):
                    if min((kk - k) % FRAMES, (k - kk) % FRAMES) < 5:
                        ok = False
                cells.setdefault(p, []).append(k)
        if not ok:
            continue
        for p, ks in cells.items():
            used.setdefault(p, []).extend(set(ks))
        spots.append((x0, y0, ph, size))
    return spots


def sparkle_light(v, spots, drop=()):
    """Each frame's spots: {(x, y): 0..1}, and which spot lights each pixel {(x, y): {spot}}."""
    out = [dict() for _ in range(FRAMES)]
    who = {}
    for si, (x0, y0, ph, size) in enumerate(spots):
        if si in drop:
            continue
        for t in range(LIFE):
            k = (ph + t) % FRAMES
            env = math.sin(math.pi * (t + 0.5) / LIFE) ** 1.5
            cx, cy = int(math.floor(x0 + DRIFT * t + 0.5)), int(round(y0))
            px = [((cx, cy), env)]
            if size > 0.6:
                px += [((cx + dx, cy + dy), 0.4 * env) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            for (x, y), a in px:
                if a > 0.07 and 0 <= x < N and 0 <= y < N and (v.art or not near_calm(x, y)):
                    out[k][(x, y)] = max(out[k].get((x, y), 0.0), a)
                    who.setdefault((x, y), set()).add(si)
    return out, who


SPOT_C = '#FFF4E2'
SPOTS = {False: 20, True: 40}      # the sparkles on the face and in the art version


# L*: our own checks count a smaller swing than the kit's 8, a margin for the palette fitting
# that comes after them
SWING = 4.0


def min_gap():
    """The fewest frames two of a pixel's peaks may be apart at this speed."""
    return int(math.ceil(1000.0 / (mk.BLINK_LIMIT_HZ * SPEED) - 1e-9))


TIE = 4.0            # L*: frames this close to a peak's light count as part of it


def close_peaks(L):
    """Pairs of a pixel's peaks (frames) too close together, measured as the kit measures them
    but leaving a margin: each peak spans the frames round it within TIE of its light (the
    palette fitted later can flatten a near-tie and move the peak to either end), and two peaks
    are as close as the end of one span to the start of the next."""
    import numpy as np
    i0 = int(np.argmin(L))
    pk = sorted((i0 + q) % FRAMES for q in mk.pixel_blinks(L, SWING))
    if len(pk) < 2:
        return []
    spans = []
    for p in pk:
        lo = hi = p
        while hi - p < FRAMES // 2 and L[(hi + 1) % FRAMES] >= L[p] - TIE:
            hi += 1
        while p - lo < FRAMES // 2 and L[(lo - 1) % FRAMES] >= L[p] - TIE:
            lo -= 1
        spans.append((p, lo, hi))
    out = []
    first = tuple(q + FRAMES for q in spans[0])
    for (a, alo, ahi), (b, blo, bhi) in zip(spans, spans[1:] + [first]):
        if min(b - a, blo - ahi) < min_gap():
            out.append((a, b))
    return out


def hold_fast(frames, rounds=6, only=None):
    """Make a layer blink-safe on its own: where a pixel's light peaks twice too close together,
    the dip between the two peaks is filled with the brighter peak's colour, so it holds its
    light instead of flickering. frames: a {(x, y): colour} per frame, edited in place."""
    import numpy as np
    keys = set.intersection(*[set(f) for f in frames])
    for p in (keys if only is None else keys & set(only)):
        for _ in range(rounds):
            seq = [frames[k][p] for k in range(FRAMES)]
            arr = np.array([[mk.rgb(c) for c in seq]], np.uint8).reshape(FRAMES, 1, 1, 3)
            L = mk.lightness(list(arr))[:, 0, 0]
            close = close_peaks(L)
            if not close:
                break
            a, b = close[0]
            src = seq[a % FRAMES] if L[a % FRAMES] >= L[b % FRAMES] else seq[b % FRAMES]
            for kk in range(a + 1, b):
                frames[kk % FRAMES][p] = src
    return frames


def too_fast(comp):
    """The pixels of a composed picture (a {(x, y): colour} per frame) that would blink faster
    than the kit allows, measured as blink_report measures a scene."""
    import numpy as np
    arr = np.zeros((FRAMES, N, N, 3), np.uint8)
    for k, f in enumerate(comp):
        for (x, y), c in f.items():
            if 0 <= x < N and 0 <= y < N:
                arr[k, y, x] = mk.rgb(c)
    L = mk.lightness(list(arr))
    out = []
    for y in range(N):
        for x in range(N):
            if close_peaks(L[:, y, x]):
                out.append((x, y))
    return out


# A single quick flicker: a pixel that goes on, off and on again (or off, on and off) within
# less than half a second, counted as the library's flicker check counts it: a change of 12 or
# more in luma, a change back, and a change again. Our own check counts every threshold from 8
# to 16, a margin for the palette fitted afterwards, which moves a pixel's luma a little.
GUARD_DELTAS = range(8, 17)


def luma(c):
    r, g, b = mk.rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def turns(seq, delta):
    """The frames where a pixel's luma (a list, one a frame) goes on or off: (frame, +1 or -1) for
    each change of `delta` or more whose direction differs from the last one counted."""
    n = len(seq)
    out = []
    for k in range(n):
        d = seq[(k + 1) % n] - seq[k]
        if abs(d) >= delta and (not out or out[-1][1] != (d > 0)):
            out.append((k, d > 0))
    if len(out) >= 2 and out[0][1] == out[-1][1]:
        out = out[1:]
    return out


def quick_cycle(seq):
    """A cycle too quick in a pixel's luma, as the frames of its three changes (the change from
    frame k to k + 1 counted at k; the last may run past the loop's end), or None."""
    n = len(seq)
    for delta in GUARD_DELTAS:
        t = turns(seq, delta)
        if len(t) < 3:
            continue
        ks = [k for k, _ in t] + [k + n for k, _ in t]
        for i in range(len(t)):
            if ks[i + 2] - ks[i] < min_gap():
                return ks[i], ks[i + 1], ks[i + 2]
    return None


def hold_quick(frames, rounds=8):
    """Take every quick flicker out of a layer on its own: where a pixel changes, changes back
    and changes again too soon, the short spell between the second and third change keeps the
    colour it had before the second, so the pixel holds instead of flickering. frames: a
    {(x, y): colour} per frame, edited in place."""
    keys = set.intersection(*[set(f) for f in frames])
    for p in keys:
        for _ in range(rounds):
            seq = [luma(frames[k][p]) for k in range(FRAMES)]
            q = quick_cycle(seq)
            if not q:
                break
            _, b, c = q
            src = frames[b % FRAMES][p]
            for kk in range(b + 1, c + 1):
                frames[kk % FRAMES][p] = src
    return frames


def quick_flickers(comp):
    """The pixels of a composed picture (a {(x, y): colour} per frame) with a quick flicker."""
    import numpy as np
    arr = np.zeros((FRAMES, N, N, 3), float)
    for k, f in enumerate(comp):
        for (x, y), c in f.items():
            if 0 <= x < N and 0 <= y < N:
                arr[k, y, x] = mk.rgb(c)
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    steps = np.abs(np.roll(lum, -1, axis=0) - lum).max(axis=0)
    out = []
    for y, x in zip(*np.nonzero(steps >= min(GUARD_DELTAS))):
        if quick_cycle([float(v) for v in lum[:, y, x]]):
            out.append((int(x), int(y)))
    return out


def unsafe(comp):
    """Every pixel of a composed picture that blinks too fast over the loop or flickers once too
    quickly."""
    return set(too_fast(comp)) | set(quick_flickers(comp))


# A flicker as the library's check counts it needs three changes in a row, one a frame, each the
# other way from the last. The palette fitted after painting can turn a change of a few luma into
# one of 12 or more, so the composed picture is held still wherever its luma zigzags over three
# steps in a row by even ZIG luma; and HOLDS carries what the fitted scenes of an earlier pass
# still showed: for each version, pixel -> frames that repeat the frame before.
ZIG = 1.0
HOLDS = {False: {}, True: {}}


def zigzag(seq, low):
    """The first step k (from frame k to k + 1) that starts three changes in a row of `low` or
    more luma, each the other way from the last, or None."""
    n = len(seq)
    d = [seq[(k + 1) % n] - seq[k] for k in range(n)]
    for k in range(n):
        a, b, c = d[k], d[(k + 1) % n], d[(k + 2) % n]
        if min(abs(a), abs(b), abs(c)) >= low and (a > 0) != (b > 0) and (b > 0) != (c > 0):
            return k
    return None


def steady(comp, holds):
    """Hold a composed picture still where it would flicker: each frame in `holds` repeats the
    frame before, then wherever the luma still zigzags, the frame after the zig repeats the one
    before it, until none is left. Returns the changed colours, a {(x, y): colour} per frame."""
    over = [dict() for _ in range(FRAMES)]
    for p in comp[0]:
        seq = [comp[k][p] for k in range(FRAMES)]
        orig = list(seq)
        for k in sorted(holds.get(p, ())):
            seq[k % FRAMES] = seq[(k - 1) % FRAMES]
        for _ in range(3 * FRAMES):
            k = zigzag([luma(c) for c in seq], ZIG)
            if k is None:
                break
            seq[(k + 2) % FRAMES] = seq[(k + 1) % FRAMES]
        for k in range(FRAMES):
            if seq[k] != orig[k]:
                over[k][p] = seq[k]
    return over


def scene_flickers(scene, delta=10):
    """In a written scene (its fitted colours), each pixel's frames that must repeat the frame
    before so no three changes of `delta` luma or more come in a row: {(x, y): {frame}}."""
    import numpy as np
    fr = mk.render_frames(dict(scene, device_text=[]))
    lum = np.array([f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114 for f in fr], float)
    out = {}
    for y in range(N):
        for x in range(N):
            k = zigzag(list(lum[:, y, x]), delta)
            if k is not None:
                out[(x, y)] = {(k + 2) % FRAMES}
    return out


# ---- the picture

def paint(v):
    mk.backdrop(v, mk.WALL)
    cx, cy, R = BALL_ART if v.art else BALL_FACE
    # the beams' haze, still, in the backdrop
    if v.art:
        beams = {}
        for (lx, ly) in LAMPS:
            for p, s in beam((lx, ly), (cx, cy), 1.0, 1.7 * R).items():
                beams[p] = max(beams.get(p, 0.0), s)
        for (x, y), s in beams.items():
            if y < FLOOR_TOP:
                p = v.back.get(x, y)
                v.back.put(x, y, C(mix(p[1], '#F4D8C8', 0.4 * s)))
        lamps(v)
        truss(v)
    # the rod the ball hangs from, and its cap
    top = int(cy - R)
    for y in range(TRUSS[1] + 2 if v.art else 26, top + 1):
        if v.free(32, y):
            v.base.put(32, y, C('#2E2A40'))
    for x in (31, 32, 33):
        v.base.put(x, top + 1, C('#4A4660' if x == 32 else '#2A2638'))

    floors = [floor_frame(k) for k in range(FRAMES)]
    hazes = [haze_frame(v, k) for k in range(FRAMES)]
    balls, flares = zip(*[ball_frame(cx, cy, R, k) for k in range(FRAMES)])
    balls = list(balls)
    for _ in range(4):
        hold_quick(balls)
        hold_fast(balls)
        if not unsafe([dict(b) for b in balls]):
            break
    # the rays, in the air over the wall and, fainter, over the floor
    for k in range(FRAMES):
        for (x, y), a in rays(v, cx, cy, R, k).items():
            if (x, y) in balls[k] or (not v.art and near_calm(x, y)) or not (0 <= x < N and 0 <= y < N):
                continue
            if y >= FLOOR_TOP:
                floors[k][(x, y)] = mix(floors[k][(x, y)], RAY_C, 0.55 * a)
            else:
                b = hazes[k].get((x, y)) or v.base.get(x, y) or v.back.get(x, y)
                b = b if isinstance(b, str) else b[1]
                hazes[k][(x, y)] = mix(b, RAY_C, a)
    under0 = {p: c[1] for p, c in v.back.px.items()}
    dancers = [shade_dancers(dancers_frame(k), k) for k in range(FRAMES)]

    def under(k):
        u = dict(under0)
        u.update({p: c[1] for p, c in v.base.px.items()})
        u.update(hazes[k])
        u.update(floors[k])
        u.update(dancers[k])
        return u

    ball_px = set().union(*[set(b) for b in balls])
    spots = sparkle_paths(v, 3 * SPOTS[v.art], ball_px)
    unders = [under(k) for k in range(FRAMES)]
    star_light = [stars(flares[k]) for k in range(FRAMES)]

    hushed = set()       # pixels where a glint's star arms would make the light blink too fast

    def sparkle_frames(drop):
        light, who = sparkle_light(v, spots, drop)
        out = []
        for k in range(FRAMES):
            u = unders[k]
            f = {}
            for (x, y), a in list(light[k].items()) + [(p, -a) for p, a in star_light[k].items() if p not in hushed]:
                if ((x, y) in balls[k] and a > 0) or not (0 <= x < N and 0 <= y < N):
                    continue
                a = abs(a)
                if not v.art and near_calm(x, y):
                    continue
                on_floor = (x, y) in floors[k] and (x, y) not in dancers[k]
                a2 = a * (0.5 if on_floor else 0.75 if (x, y) in dancers[k] else 1.0)
                f[(x, y)] = mix(f.get((x, y), balls[k].get((x, y)) or u.get((x, y), '#000000')), SPOT_C, min(1.0, a2))
            out.append(f)
        return out, who

    # drop any spot that makes a pixel blink faster than the limit (a pixel already that fast
    # without the sparkles is the dancers' or the floor's, and no spot is blamed for it), then
    # keep the first SPOTS of those left
    def composed(sp):
        comp = []
        for k in range(FRAMES):
            c = dict(unders[k])
            c.update(balls[k])
            c.update(sp[k])
            comp.append(c)
        return comp

    already = unsafe(composed([{}] * FRAMES))
    v.already = sorted(already)
    drop = set()
    for _ in range(16):
        sparkle, who = sparkle_frames(drop)
        fast = unsafe(composed(sparkle)) - already
        bad = {si for p in fast for si in who.get(p, ())}
        stars_bad = {p for p in fast if any(p in star_light[k] for k in range(FRAMES))} - hushed
        if not bad and not stars_bad:
            break
        drop |= bad
        hushed |= stars_bad
    keep = [si for si in range(len(spots)) if si not in drop][:SPOTS[v.art]]
    drop = set(range(len(spots))) - set(keep)
    sparkle, who = sparkle_frames(drop)
    comp = composed(sparkle)
    # hold still whatever would still flicker once, in the sparkles' layer, the top one; a hold
    # can move a pixel's peak a frame, so check the loop's rate again, and steady again after
    base = [dict(f) for f in comp]
    work = [dict(f) for f in comp]
    for _ in range(4):
        over = steady(work, HOLDS[v.art])
        for k in range(FRAMES):
            work[k].update(over[k])
        near = set(too_fast(work)) - already
        if not near:
            break
        hold_fast(work, only=near)
    held = 0
    for k in range(FRAMES):
        for p, c in work[k].items():
            if c != base[k][p]:
                sparkle[k][p] = c
                held += 1
    comp = composed(sparkle)
    v.held = held
    v.comp = comp
    # near_limit: pixels our own check, stricter than the kit's, still finds near 2 Hz
    v.notes = dict(spots=len(keep), hushed=len(hushed), near_limit=sorted(unsafe(comp) - already)[:12],
                   already=len(already))

    v.anim('haze', hazes, role='light', lit=False)
    v.anim('floor', floors, role='light', lit=False)
    v.anim('ball', list(balls), role='light', lit=False)
    v.anim('dancers', dancers, lit=False)
    v.anim('sparkle', sparkle, role='light', lit=False)


# ---- review sheets

OUT = os.path.join(mk.DESIGNS, SLUG)


def rendered(art=False):
    import json
    path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    with open(path) as fh:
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


# the calm dark behind the clock stays exact when the colours are fitted to the palette
KEEP = sorted({mk.stops_colour(mk.SKY_TOP, y).upper() for y in range(mk.SKY_TOP[-1][0] + 1)})


def paint_noted(v):
    paint(v)
    print('art' if v.art else 'face', 'sparkles:', v.notes, 'unsafe before the sparkles:', v.already,
          'pixel-frames held:', v.held)


def build():
    """Build, then read the fitted scenes back: while either still has three changes in a row
    somewhere, hold those frames too and build again."""
    import json
    for rnd in range(5):
        mk.build(SLUG, paint_noted, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
        found = 0
        for art in (False, True):
            path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
            with open(path) as fh:
                more = scene_flickers(json.load(fh))
            for p, ks in more.items():
                HOLDS[art].setdefault(p, set()).update(ks)
            found += len(more)
        print(f'pass {rnd + 1}: {found} pixel(s) in the fitted scenes still change three times in a row')
        if not found:
            break


if __name__ == '__main__':
    build()
    if '--quick' not in sys.argv:
        print(moments(frames=(0, 2, 5, 7), name='zoom-beats.png', cols=2))          # a bar's four beats
        print(moments(frames=(0, 2, 5, 7), name='zoom-beats-art.png', art=True, cols=2))
        print(crop((20, 25, 44, 46), name='zoom-ball.png', scale=8, cols=10))      # the ball's whole loop
        print(crop((0, 26, 63, 63), frames=(0, 1, 2, 5, 7, 10), name='zoom-dancers.png', scale=6, cols=3))
        print(crop((0, 44, 63, 63), frames=tuple(range(10)), name='zoom-floor.png', scale=5, cols=5))
