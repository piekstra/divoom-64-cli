"""sled-dogs: Sled Dogs. A team of four huskies in harness bounds toward us down a
spruce-lined trail at night under a green aurora. The lead pair runs nearest and
largest, a black-and-white dog beside a grey-and-white one, red harnesses on; the
wheel pair behind them in blue, then the sled, its musher standing on the runners in
a red parka, a headlamp on her hood that swings slowly from side to side and lays a
pool of warm light on the trail. Each dog has a pale mask, pricked ears and a tail
curled over its back; they run in a bounding gallop, legs stretching out and
gathering under, each pose held two frames. Their breath steams in puffs that rise
and fade, powder kicked up by their hind feet flies back and falls, and the churned
snow of the trail slides toward us under them. Spruces line the trail, a tall one at
the left and a dark wall of them along the far side; above them the aurora hangs in a
curtain with a bright green hem and rays fading up to violet, rippling slowly. On the
face it climbs the side columns and lies low behind the trees in the middle, leaving
the clock's space dark; the art version sweeps it across the whole sky in folds, with
more stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, N, mix, noise, rgb, hexc  # noqa: E402

SLUG = 'sled-dogs'
FR = 16
SPEED = 170
META = {"title": "Sled Dogs", "category": "nature",
        "description": "A team of huskies in harness bounds down a spruce-lined trail under a green aurora, "
                       "the musher's headlamp swinging behind them. #huskies #sleddogs #pixelart"}

# ---- the trail: it comes out of the forest at the far left and widens toward us at the bottom right

def far_edge(x):
    """The trail's far edge (the row where the far bank meets it)."""
    return 37.5 + 0.06 * x


def near_edge(x):
    """The trail's near edge, running steeply off the bottom of the panel by x 10: the
    trail fills the bottom of the picture, a wedge of the near bank at the left."""
    return 40.0 + 2.4 * x


VP = (-2.0, 37.5)              # where the trail goes out of sight
DEPTH_K = 46.0                 # depth = DEPTH_K / distance from VP along the trail (near the bottom right: 1)


def trail_coords(x, y):
    """(along, across) the trail in screen px from where it goes out of sight: along its
    middle line and across it, across scaled by the trail's width there (-1 far edge, 1 near)."""
    a = math.hypot(x - VP[0], (y - VP[1]) * 1.0)
    f, n = far_edge(x), near_edge(x)
    across = (2 * (y - f) / max(1.0, n - f)) - 1
    return a, across


# ---- colours

SKY = wk.SKY_NIGHT
GREEN = (40, 220, 120)
TEAL = (20, 150, 140)
VIOLET = (110, 50, 170)

COATS = {
    # saddle, side, white, white in shade, mask, the neck ruff
    'black': {'K': '#1C1E28', 'G': '#363A4A', 'W': '#EEF2FA', 'S': '#9CA6BE', 'M': '#F6F8FF', 'U': '#6E7588'},
    'grey': {'K': '#555D70', 'G': '#7C8498', 'W': '#EEF2FA', 'S': '#A2AABE', 'M': '#F6F8FF', 'U': '#B8BFD0'},
}
COMMON = {'E': '#12121A', 'N': '#0E0E14', 'P': '#EE6E86'}
HARNESS = {'red': ('#E03A36',), 'blue': ('#3A7CE8',)}
GANGLINE = '#262030'

# ---- the huskies, facing right (toward us and down the trail): a body (head, back, curled
# tail) over one of four leg poses of the bounding gallop.
# K saddle, G side, W white, S white in shade (far legs), M mask, E eye, N nose,
# P tongue, H harness.

LEAD_BODY = [
    "...............K..K..",
    "..KKK..........KK.KK.",
    ".KWWWK........KKKKKK.",
    "KWW.KKK......UKKMEKK.",
    "KW...KKKKKKKUUKKMMMMN",
    ".K...KKKKKKKKUUKMMMP.",
    ".....HHHHHHHHHUWW....",
    ".....GKKKKKKGHWWWW...",
    ".....GGGG..GGHWWWW...",
    "......WW....WWWWW....",
]
LEAD_LEGS = [
    # 0: stretched out in the air, forelegs reaching, hind legs streaming back
    [".....WWS.....SWW.....",
     "....WWS.......SWW....",
     "...WW.S........S.WW..",
     "..WW..S.........S..W.",
     ".WW..S...........S.WW",
     "WW..SS............SS."],
    # 1: forefeet land under the chest, hind legs swinging forward
    [".....WWS.....WWS.....",
     "......WWS....WW.S....",
     ".......WWS..WW..S....",
     "........WS..WW...S...",
     "........WWS.W....S...",
     ".........W.SWW...SS.."],
    # 2: gathered: hind feet reach under the belly, forelegs fold back under the chest
    [".....WWS.....WWW.....",
     "......WWS...WW.S.....",
     ".......WWS.WWSS......",
     "........WWS..........",
     "........WW.S........."],
    # 3: hind feet push off, forelegs lift and fold forward
    [".....WWS......WWW....",
     "....WW.S.......WWW...",
     "...WW..S........SSW..",
     "..WW..S.........S....",
     ".WW..S...............",
     "WW..SS..............."],
]
LEAD_BOB = [0, 1, -1, 0]

WHEEL_BODY = [
    "...........K..K.",
    ".KKK.......KKKK.",
    "KWWKK.....UKMEK.",
    "KW..KKKKKKUKKMMN",
    "....HHHHHHHUKMP.",
    "....GKKKKGHWWW..",
    "....GG...GHWW...",
    ".....W....WWW...",
]
WHEEL_LEGS = [
    ["...WWS....SWW...",
     "..WW.S.....S.WW.",
     ".WW..S......S..W",
     "WW..S........S.."],
    ["....WWS...WWS...",
     ".....WWS..W.S...",
     "......WS.WW..S..",
     "......WWSW...SS."],
    ["....WWS...WWW...",
     ".....WWS.WWS....",
     "......WWS.......",
     "......WW.S......"],
    ["....WWS....WWW..",
     "...WW.S.....WWW.",
     "..WW..S.....SS..",
     ".WW..SS........."],
]
WHEEL_BOB = [0, 1, -1, 0]


def dog_pixels(body, legs, coat, harness, pose, shade=0.0, far=False):
    """{(dx, dy): colour} of one husky in a pose, relative to its body's top-left (bob added).
    shade: 0..1 darkens it toward the night. far: the far dog of a pair, whose legs are
    hidden behind its partner's body, so are left out."""
    pal = dict(COATS[coat])
    pal.update(COMMON)
    pal['H'] = HARNESS[harness][0]
    out = {}
    bob = (LEAD_BOB if body is LEAD_BODY else WHEEL_BOB)[pose]
    for j, row in enumerate(body + ([] if far else legs[pose])):
        for i, ch in enumerate(row):
            if ch in pal:
                c = pal[ch]
                if shade:
                    c = mix(c, '#141A34', shade)
                out[(i, j + bob)] = c
    return out


# ---- the musher and the sled, small and far, facing right

MUSHER = [
    "...RRR........",
    "..RRFFLl......",
    "..RFfF........",
    "..RRFF........",
    "..RRRRR.......",
    ".RRRRRRaa.....",
    ".RRRRR..ab....",
    "..RRRR...b...c",
    "..ppp....bBBBc",
    "..p.p....bBBBc",
    "..p..p...bbbbc",
    ".cccccccccccc.",
    "c.............",
]
MUSHER_C = {'L': '#FFFBEA', 'l': '#FFE6A0', 'F': '#E2D2B8', 'R': '#D8442E', 'f': '#E8B890', 'a': '#B23422',
            'p': '#2A2E44', 'b': '#8A6038', 'B': '#3A6AC8', 'c': '#B8885A'}
LAMP_AT = (6.5, 1.0)          # the headlamp in the musher sprite


# ---- where everything stands (body top-left), the pairs' phases in the gallop

SLED = (4, 32)
WHEEL_FAR = (18, 35)
WHEEL_NEAR = (17, 42)
LEAD_FAR = (33, 38)
LEAD_NEAR = (35, 47)
PHASE = {'lead_near': 0, 'lead_far': 1, 'wheel_near': 2, 'wheel_far': 3}


def pose_at(k, phase):
    return (k // 2 + phase) % 4


# ---- the sky and the aurora

def sky_colour(y):
    return wk.stops_colour(SKY, y)


def curtain(add, k, n, hem, top, gain, seed):
    """One curtain of the aurora in frame k, its light added into `add` {(x, y): [r, g, b]}:
    a bright green lower hem(x, k), rays climbing to top(x) and fading through teal to
    violet, brighter in bands that drift along it one band's width a loop, and a soft
    glow a few rows below the hem."""
    for x in range(N):
        yb = hem(x, k)
        yt = top(x)
        span = max(yb - yt, 1.0)
        band = 0.5 + 0.5 * math.sin(2 * math.pi * (x / 15.0 - k / n + seed * 0.37))
        band2 = 0.5 + 0.5 * math.sin(2 * math.pi * (x / 7.0 + 0.3 + seed * 0.21))
        ray = (0.35 + 0.5 * band ** 1.3 + 0.15 * band2) * (0.8 + 0.2 * noise(x, seed, 5))
        for y in range(max(0, int(math.floor(yt))), min(N, int(math.ceil(yb)) + 5)):
            d = yb - y
            if d < 0:
                s = 0.0
                inten = 0.7 * max(0.0, 1 + d / 4.0) ** 1.5
            else:
                s = d / span
                inten = math.exp(-1.6 * s) * max(0.0, 1 - s ** 2.4)
                inten = max(inten, 1.0 - 0.25 * d)
            inten *= ray * gain
            if inten < 0.04:
                continue
            gw = max(0.0, 1 - s) ** 1.5
            vw = s ** 1.3
            tw = max(0.0, 1 - abs(s - 0.4) * 2.6)
            a = add.setdefault((x, y), [0.0, 0.0, 0.0])
            for i in range(3):
                a[i] += inten * (GREEN[i] * gw + TEAL[i] * tw * 0.5 + VIOLET[i] * vw * 1.5)


def aurora(v, curtains, clip):
    """The aurora over the loop: its curtains [(hem, top, gain)] over the sky, leaving out
    the pixels clip(x, y) names. Each pixel's light is smoothed to one slow swell a loop
    (its mean and first harmonic over the loop), so it brightens and dims once and never
    jitters. Returns n frames of {(x, y): colour}."""
    n = v.n
    adds = []
    for k in range(n):
        add = {}
        for i, (hem, top, gain) in enumerate(curtains):
            curtain(add, k, n, hem, top, gain, i)
        adds.append(add)
    pts = set().union(*[set(a) for a in adds])
    out = [dict() for _ in range(n)]
    cs = [math.cos(2 * math.pi * k / n) for k in range(n)]
    sn = [math.sin(2 * math.pi * k / n) for k in range(n)]
    for p in pts:
        if clip(*p):
            continue
        base = rgb(sky_colour(p[1]))
        series = [adds[k].get(p, [0.0, 0.0, 0.0]) for k in range(n)]
        smooth = [[0.0] * 3 for _ in range(n)]
        for i in range(3):
            vals = [s[i] for s in series]
            m = sum(vals) / n
            a = 2 * sum(vv * c for vv, c in zip(vals, cs)) / n
            b = 2 * sum(vv * s_ for vv, s_ in zip(vals, sn)) / n
            for k in range(n):
                smooth[k][i] = max(0.0, m + a * cs[k] + b * sn[k])
        for k in range(n):
            if max(smooth[k]) >= 4:
                out[k][p] = hexc([base[i] + smooth[k][i] for i in range(3)])
    return out


def face_hem(x, k):
    u = (x - 32) / 32.0
    return 30.0 - 11.0 * u * u + 0.9 * math.sin(2 * math.pi * (x / 23.0 - k / FR))


def face_top(x):
    if x < 12:
        return 25 - (12 - x) * 2.6
    if x > 52:
        return 25 - (x - 52) * 2.6
    return 12.0             # where the rays would reach: they are cut off below the clock


def art_hem(x, k):
    return 29.5 + 2.0 * math.sin(x / 10.0 + 0.4) - 2.0 * math.exp(-((x - 50) / 9.0) ** 2) \
        + 0.9 * math.sin(2 * math.pi * (x / 23.0 - k / FR))


def art_top(x):
    return 8.0 + 2.5 * math.sin(x / 8.0 + 1.2)


def art_hem2(x, k):
    """A second, fainter fold high in the sky, sloping down to the left."""
    return 17.0 - 0.1 * x + 2.0 * math.sin(x / 6.5 + 2.0) + 0.7 * math.sin(2 * math.pi * (x / 19.0 - k / FR + 0.4))


def art_top2(x):
    return 0.0


# ---- the land

def forest(v):
    """The far side of the trail: a narrow snowbank, then a dark wall of spruces, their
    spires against the sky."""
    rnd = random.Random(3)
    # the mass of the forest behind the spires, down to the far bank
    for x in range(N):
        bottom = int(far_edge(x)) - 3
        top = int(round(33.5 - 1.5 * math.sin(x / 7.0)))
        for y in range(top, bottom + 1):
            if v.free(x, y):
                v.base.put(x, y, M('pine', 1.2 + 0.5 * math.sin(x * 1.3 + y * 0.7) + 0.3 * math.sin(x * 0.5), 0.6))
    # the spires: spruces along the far bank, the nearer ones taller
    x = -1
    while x < N + 2:
        base = int(far_edge(x)) - 3
        h = 6 + int(rnd.random() * 5) + (2 if x > 44 else 0)
        if 10 <= x <= 54 and not v.art:
            h = min(h, base - 29)
        wk.pine(v, x, base, h, 5 + int(rnd.random() * 2), snowy=0.25, seed=x, base=1.2)
        x += 3 + int(rnd.random() * 2)
    # the far bank: a strip of snow between the trees and the trail
    for x in range(N):
        f = far_edge(x)
        for y in range(int(f) - 3, int(math.ceil(f))):
            d = y - (int(f) - 3)
            v.base.put(x, y, M('snow', 7.4 - 0.4 * d + 0.5 * noise(x, y, 8), 0.9))


def trail(v):
    """The trail: packed snow in blue shadow, its edges heaped a shade brighter. Returns its
    pixels."""
    cells = set()
    for x in range(N):
        for y in range(int(math.ceil(far_edge(x))), N):
            if y > near_edge(x):
                continue
            a, c = trail_coords(x, y)
            st = 3.6 + 0.03 * (y - 38) + 0.3 * math.sin(x * 0.31 + y * 0.83) + 0.25 * math.sin(x * 0.13 - y * 0.41)
            if abs(c) > 0.82:
                st += 1.0
            v.base.put(x, y, M('snow', st, 0.9))
            cells.add((x, y))
    return cells


def near_bank(v):
    """The near side: a bank of fresh snow, brightest along its crest at the trail's edge."""
    cells = set()
    for x in range(N):
        e = near_edge(x)
        for y in range(int(math.floor(e)) + 1, N):
            d = y - e
            st = 8.6 - 0.12 * d + 0.6 * math.sin(x / 4.0 + y * 0.7) * noise(x // 4, y // 3, 9)
            if d < 1.5:
                st += 1.2
            v.base.put(x, y, M('snow', st, 0.9))
            cells.add((x, y))
    return cells


def big_spruces(v):
    """The tall spruce at the left, near us, and one on the far bank at the right."""
    wk.pine(v, 1, 63, 50 if not v.art else 56, 11, snowy=0.7, seed=31, base=1.8)
    wk.pine(v, 61, int(far_edge(61)) + 1, 22 if not v.art else 34, 9, snowy=0.65, seed=37, base=1.6)


# ---- light

def headlamp_dir(k, n):
    base = math.atan2(18.0, 26.0)
    return base + 0.16 * math.sin(2 * math.pi * k / n)


def beam(lx, ly, n, reach=34.0, half=0.26):
    """The headlamp's light where it falls: a cone from (lx, ly) along headlamp_dir(k),
    0..1, soft at its edges and fading with distance."""
    def f(x, y, k):
        if k is None:
            k = 0
        k -= k % 2
        dx, dy = x - lx, y - ly
        d = math.hypot(dx, dy)
        if d < 2.0 or d > reach:
            return 0.0
        a = math.atan2(dy, dx) - headlamp_dir(k, n)
        a = (a + math.pi) % (2 * math.pi) - math.pi
        edge = wk.smoothstep(1 - abs(a) / half)
        return edge * (1 - d / reach) ** 1.1 * min(1.0, (d - 2) / 4)
    return f


def churn(cells, n):
    """The churned snow of the trail sliding toward us: soft darker ripples, two a loop
    past any pixel, strongest near us and gone in the distance. Returns a light (steps)."""
    def f(x, y, k):
        if (x, y) not in cells or k is None:
            return 0.0
        k -= k % 2
        a, c = trail_coords(x, y)
        depth = DEPTH_K / max(a, 1.0)
        fade = wk.smoothstep((a - 24) / 16.0)
        if fade <= 0:
            return 0.0
        lat = noise(int((c + 1) * 3), 0, 19)
        ph = depth / 0.2 + 2 * k / n
        w = 0.5 + 0.5 * math.cos(2 * math.pi * ph)
        return -1.3 * fade * (0.45 + 0.55 * lat) * w ** 2
    return f


# ---- the team, frame by frame

def splat(acc, x, y, w):
    """Add weight w at sub-pixel (x, y), shared bilinearly over the four pixels around it."""
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    for (dx, dy, a) in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        p = (x0 + dx, y0 + dy)
        acc[p] = acc.get(p, 0.0) + w * a


def blob(acc, x, y, r, w):
    """A soft round puff of radius r at (x, y), weight w at its middle."""
    for yy in range(int(y - r - 1), int(y + r + 2)):
        for xx in range(int(x - r - 1), int(x + r + 2)):
            d = math.hypot(xx - x, yy - y)
            if d < r + 0.5:
                a = w * max(0.0, min(1.0, (r + 0.5 - d) / 1.0)) * (1 - 0.35 * d / (r + 0.5))
                acc[(xx, yy)] = acc.get((xx, yy), 0.0) + a


# each dog: (name, body, legs, coat, harness, body top-left, shade, muzzle in body, hind foot)
DOGS = [
    ('wheel_far', WHEEL_BODY, WHEEL_LEGS, 'black', 'blue', WHEEL_FAR, 0.0, (15, 3), (1, 11)),
    ('wheel_near', WHEEL_BODY, WHEEL_LEGS, 'grey', 'blue', WHEEL_NEAR, 0.0, (15, 3), (1, 11)),
    ('lead_far', LEAD_BODY, LEAD_LEGS, 'grey', 'red', LEAD_FAR, 0.0, (20, 4), (0, 15)),
    ('lead_near', LEAD_BODY, LEAD_LEGS, 'black', 'red', LEAD_NEAR, 0.0, (20, 4), (0, 15)),
]


def held_open(acc, n, span=4):
    """Weights frame by frame [{(x, y): w}], with every dip at a pixel shorter than `span`
    frames filled in (round the loop): so a pixel two puffs cross in quick succession
    stays lit between them instead of blinking."""
    pts = set().union(*[set(a) for a in acc])
    out = [dict() for _ in range(n)]
    for p in pts:
        w = [acc[k].get(p, 0.0) for k in range(n)]
        changed = True
        while changed:
            changed = False
            for i in range(n):
                for g in range(2, span + 1):
                    lo = min(w[i], w[(i + g) % n])
                    for j in range(1, g):
                        if w[(i + j) % n] < lo - 1e-9:
                            w[(i + j) % n] = lo
                            changed = True
        for k in range(n):
            if w[k] > 0:
                out[k][p] = w[k]
    return out


def team_frames(v, under):
    """The sled, the musher and the four dogs, with their gangline, steaming breath and the
    powder their feet throw up, frame by frame. Every pose is held two frames; the breath
    and the powder move a little every frame and never cover a pixel a dog ever takes.
    under(k): the frame's picture beneath, for the soft things to mix with."""
    n = v.n
    frames = []
    for k in range(n):
        f = {}
        # the sled and the musher
        sx, sy = SLED
        for j, row in enumerate(MUSHER):
            for i, ch in enumerate(row):
                if ch in MUSHER_C:
                    f[(sx + i, sy + j)] = MUSHER_C[ch]
        # the gangline: from the sled's brushbow to the wheel pair, then on to the lead pair
        wn = pose_at(k, PHASE['wheel_near'])
        ln = pose_at(k, PHASE['lead_near'])
        a = (sx + 12, sy + 11)
        b = (WHEEL_NEAR[0] + 4, WHEEL_NEAR[1] + 4 + WHEEL_BOB[wn])
        c = (WHEEL_NEAR[0] + 11, WHEEL_NEAR[1] + 5 + WHEEL_BOB[wn])
        d = (LEAD_NEAR[0] + 5, LEAD_NEAR[1] + 6 + LEAD_BOB[ln])
        for p, q in ((a, b), (c, d)):
            m = max(abs(q[0] - p[0]), abs(q[1] - p[1]), 1)
            for t in range(m + 1):
                f[(int(round(p[0] + (q[0] - p[0]) * t / m)), int(round(p[1] + (q[1] - p[1]) * t / m)))] = GANGLINE
        for (name, body, legs, coat, harness, at, shade, _, _) in DOGS:
            pose = pose_at(k, PHASE[name])
            for (dx, dy), col in dog_pixels(body, legs, coat, harness, pose, shade, name.endswith('far')).items():
                f[(at[0] + dx, at[1] + dy)] = col
        frames.append(f)

    # breath: a puff in front of each muzzle once a stride, rising and spreading as it fades
    steam = [dict() for _ in range(n)]
    for (name, body, legs, coat, harness, at, shade, muzzle, foot) in DOGS:
        big = body is LEAD_BODY
        for stride in range(n // 8):
            k0 = stride * 8 + (2 * PHASE[name]) % 8
            for age in range(7):
                k = (k0 + age) % n
                life = age / 6.0
                x = at[0] + muzzle[0] + 2.0 + 0.2 * age
                y = at[1] + muzzle[1] + 0.2 - 0.5 * age
                r = (0.5 + 0.28 * age) * (1.0 if big else 0.75)
                w = (0.95 if big else 0.75) * math.sin(math.pi * min(1.0, (age + 0.5) / 7.0)) * (1 - 0.3 * life)
                blob(steam[k], x, y, r, w)

    # powder: thrown back and up by the hind feet as they push off, falling as it fades
    powder = [dict() for _ in range(n)]
    for (name, body, legs, coat, harness, at, shade, muzzle, foot) in DOGS:
        big = body is LEAD_BODY
        flecks = [(-1.3, -1.0), (-1.1, -0.4), (-0.6, -1.3), (-1.5, -0.1)] if big else \
            [(-0.9, -0.7), (-0.6, -0.95), (-1.0, -0.2)]
        for stride in range(n // 8):
            # the push-off pose is pose 3: frames where (k // 2 + phase) % 4 == 3
            k0 = (stride * 8 + 2 * ((3 - PHASE[name]) % 4)) % n
            fx, fy = at[0] + foot[0] + 1.0, at[1] + foot[1] + LEAD_BOB[3]
            for i, (vx, vy) in enumerate(flecks):
                for age in range(6):
                    k = (k0 + age) % n
                    x = fx + vx * age
                    y = fy + vy * age + 0.2 * age * age
                    w = (1.6 if big else 1.3) * math.sin(math.pi * (age + 0.5) / 6.0)
                    splat(powder[k], x, y, w)
            # a low soft cloud where the feet tore into the snow
            for age in range(5):
                k = (k0 + age) % n
                blob(powder[k], fx + 1.5 - 0.5 * age, fy - 0.3 - 0.25 * age, 0.6 + 0.3 * age,
                     (0.45 if big else 0.35) * math.sin(math.pi * (age + 0.5) / 5.0))

    ever = set().union(*[set(f) for f in frames])
    powder = held_open(powder, n)
    steam = held_open(steam, n)
    unders = [under(k) for k in range(n)]
    out = []
    for k in range(n):
        base = unders[k]
        f = dict(frames[k])
        team = ever
        for acc, col, over in ((powder[k], '#F4F8FF', False), (steam[k], '#DCE4F4', False)):
            for p, w in acc.items():
                if p in team or not (0 <= p[0] < N and 0 <= p[1] < N) or w < 0.04:
                    continue
                if not v.art and wk.near_calm(*p):
                    continue
                beneath = f.get(p) or base.get(p, '#000000')
                f[p] = mix(beneath, col, min(0.9, w))
        out.append(f)
    return no_quick_dips(out, unders, set().union(*[set(a) for a in powder + steam]) - ever)


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def no_quick_dips(frames, unders, pts, span=4):
    """Where the powder and the breath pass over a picture that itself changes (the churned
    trail, the swinging lamp), a pixel could brighten, dim and brighten again quickly; at
    each such pixel a dip shorter than `span` frames takes the colour of the dimmer of
    the frames either side, so it holds instead of blinking."""
    n = len(frames)
    for p in pts:
        cols = [frames[k].get(p) or unders[k].get(p) for k in range(n)]
        if any(c is None for c in cols):
            continue
        lum = [luma(c) for c in cols]
        changed = True
        while changed:
            changed = False
            for i in range(n):
                for g in range(2, span + 1):
                    j = (i + g) % n
                    lo = i if lum[i] <= lum[j] else j
                    for t in range(1, g):
                        m = (i + t) % n
                        if lum[m] < lum[lo] - 0.5:
                            cols[m], lum[m] = cols[lo], lum[lo]
                            changed = True
        for k in range(n):
            if cols[k] != unders[k].get(p):
                frames[k][p] = cols[k]
            else:
                frames[k].pop(p, None)
    return frames


# ---- the picture

def paint(v):
    n = v.n
    stars = wk.sky(v, SKY, stars=30 if v.art else 10, seed=17)
    star_cols = {p: v.back.get(*p) for p in stars}
    forest(v)
    cells = trail(v)
    bank = near_bank(v)
    big_spruces(v)

    # the aurora's green on the snow, a little; the headlamp's warm pool, swinging
    def green_cast(x, y, k):
        p = v.base.get(x, y)
        if not p or p[0] != 'm' or p[1] != 'snow':
            return 0.0
        return 0.45 * max(0.0, 1 - (y - 36) / 30.0)
    v.tints.append((green_cast, '#0A2A1A'))
    lx, ly = SLED[0] + LAMP_AT[0], SLED[1] + LAMP_AT[1]
    lamp = beam(lx, ly, n)
    v.tints.append((lambda x, y, k: 0.8 * lamp(x, y, k), '#5A4E30'))
    v.lights.append(churn(cells | bank, n))

    # the aurora: on the face it keeps out of the clock's space; on the art version it
    # sweeps the sky
    if v.art:
        curtains = [(art_hem, art_top, 1.0), (art_hem2, art_top2, 0.5)]

        def clip(x, y):
            return (x, y) in v.base.px
    else:
        curtains = [(face_hem, face_top, 1.0)]

        def clip(x, y):
            return (x, y) in v.base.px or (10 <= x <= 54 and y < 27)
    lights = aurora(v, curtains, clip)
    v.anim('aurora', lights, role='light', lit=False)

    # a few stars breathe where the aurora is not
    lit = set().union(*[set(f) for f in lights])
    shining = [p for p in stars if p not in lit and p not in v.base.px and v.back.get(*p) == star_cols[p]][::2]
    v.anim('twinkle', wk.twinkle(n, shining, seed=5, period=1), role='light', lit=False)

    # the picture beneath the team, frame by frame, for the breath and powder to mix with
    def under(k):
        pic = v.compose(v.back, k)
        pic.update(v.compose(v.base, k))
        pic.update(lights[k])
        return pic

    team = team_frames(v, under)
    # the headlamp's light on the dogs' backs as the beam swings over them
    def warm(c, a):
        r0, r1 = rgb(c), rgb('#5A4E30')
        return hexc([r0[i] + r1[i] * 0.8 * a for i in range(3)])
    team = [{p: warm(c, lamp(p[0], p[1], k)) for p, c in f.items()} for k, f in enumerate(team)]
    v.anim('team', team, lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FR, speed_ms=SPEED)
