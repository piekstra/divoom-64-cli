"""sledding-hill: Sledding Hill. The last of the afternoon on the village hill, the
sun just down: the sky still warm low over a far ridge of pines, the snow
catching pink where it faces the glow and blue in its shadows, frost glinting
here and there. A long run sweeps diagonally down the hill below a line of
snowy pines, packed smooth and grooved with sled tracks, the children's
footprints coming back up beside it. Two children wait their turn at the top.
A red runner sled whooshes down with one rider, snow spraying behind, hits the
snowbank at the bottom and tips: the rider sails over the crest headfirst in a
burst of snow, the sled flips after them, and for a while only a hat, two
kicking legs and the sled's runners stick out of the bank before they slide
down out of sight behind it. A wooden toboggan with two riders follows on the
lower track with a golden dog galloping alongside, and both whoosh out of the
picture. At the foot of the hill a warming hut glows, its lantern flickering
gold on the snow and smoke going up from its chimney. The art version fills
the clock's space with the sky, thin clouds lit from below, two long ridges
of pines and the first stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, N, mix, noise  # noqa: E402
import outdoors as od  # noqa: E402

SLUG = 'sledding-hill'
FR = 20
SPEED = 160
META = {"title": "Sledding Hill", "category": "seasons",
        "description": "Sleds whoosh down a snowy hill between the pines at sundown, and one tips its rider "
                       "headfirst into a snowbank. #sledding #winter #pixelart"}

HORIZON = 40                   # the valley floor meets the far ridge
SUN = (57, 39)                 # where the sun went down


def shoulder(x):
    """The hill's upper edge: flat on the top at the left, sweeping down to the right."""
    if x <= 11:
        return 26.0
    t = (x - 11) / 52.0
    return 26.0 + 23.0 * t ** 0.8


# ---- paths

def smooth(points, m=400):
    """A Catmull-Rom curve through points, resampled: [(x, y)] and the arc length at each."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for j in range(m):
            t = j / m
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                    + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3) for c in (0, 1)))
    out.append(points[-1])
    acc = [0.0]
    for a, b in zip(out, out[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return out, acc


def at(path, s):
    """The point at arc length s along a smoothed path, and the slope there (dy/dx)."""
    pts, acc = path
    s = max(0.0, min(acc[-1], s))
    lo, hi = 0, len(acc) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if acc[mid] < s:
            lo = mid
        else:
            hi = mid
    x0, y0 = pts[lo]
    j = min(len(pts) - 1, hi + 3)
    i = max(0, lo - 3)
    dx = pts[j][0] - pts[i][0]
    slope = (pts[j][1] - pts[i][1]) / dx if abs(dx) > 1e-6 else 0.0
    return x0, y0, slope


# The sleds' runs: the red sled's on the far side of the run into the bank, the toboggan's
# nearer, curving toward us and out at the bottom.
RUN_A = [(-12, 30.5), (0, 33.0), (12, 36.5), (24, 41.0), (36, 46.0), (46, 50.5), (52, 53.5)]
RUN_B = [(-14, 35.5), (0, 38.5), (12, 42.5), (22, 47.0), (31, 52.5), (38, 58.0), (44, 64.0), (48, 70.0)]
BANK = (53, 63, 50)            # the snowbank at the foot of the run: x0, x1, crest row


# ---- sprites (facing right, drawn upright; their sleds are sheared to the slope)

RIDER = ["..p..",
         ".hhh.",
         ".hss.",
         ".jjjm",
         "jjjll"]
FRONT = ["..p.",
         ".hhh",
         ".hss",
         "jjjm",
         "jjll"]
BACK = ["..p..",
        ".hhh.",
        ".hss.",
        "jjjjm",
        "jjjjj"]
REDKID = {'p': '#FFF2E0', 'h': '#F05A8A', 's': '#F0B48C', 'j': '#7A4AC8', 'm': '#F05A8A', 'l': '#3AA8E8'}
FRONTKID = {'p': '#F4F4FF', 'h': '#2E8ED8', 's': '#C88A64', 'j': '#F4BC34', 'm': '#2E8ED8', 'l': '#3A3050'}
BACKKID = {'p': '#FFF6D8', 'h': '#2EA864', 's': '#E2AA84', 'j': '#D8443A', 'm': '#2EA864', 'l': '#3A3050'}
RED_RUNNER = '#D8343A'
RED_DECK = ('#B07840', '#8A5A2C')
TOBOGGAN = ('#D09A58', '#A87038', '#7A4E26')

DOG = {                       # a golden dog at full stretch, then gathered
    'a': ["......e..",
          "......hhs",
          "t.bbbbch.",
          ".tbbbbb..",
          "l.....l.."],
    'b': ["......e..",
          "......hhs",
          "..bbbbch.",
          "ttbbbbb..",
          "...l.l..."],
}
DOGC = {'e': '#8A4E1C', 'h': '#D8903C', 's': '#24160E', 't': '#E0A04C', 'b': '#D08A3A', 'c': '#D8343A',
        'l': '#A8682A'}

SPRAY = ('#FFFFFF', '#F2F0FA', '#D8DCEE')


def stamp(d, rows, legend, x, y):
    """Put a sprite into frame d with its bottom-left at (x, y)."""
    h = len(rows)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.':
                d[(int(x) + i, int(y) - (h - 1 - j))] = legend[ch]


def sheared(d, x, y, length, slope, rows):
    """A sled's deck and runners, sheared to the slope: rows of colours from the deck down,
    each `length` long, the front (right) end curled up. (x, y) is the back of the deck."""
    for i in range(length):
        dy = int(round(i * slope))
        for j, c in enumerate(rows):
            if c:
                d[(int(x) + i, int(y) + dy + j)] = c
    return int(round((length - 1) * slope))


def red_sled(d, x, y, slope):
    """The red runner sled with its rider. (x, y): the back of the deck."""
    drop = sheared(d, x, y, 7, slope, (RED_DECK[0], None))
    for i in range(7):                                   # runners: a gap under the deck, then the steel
        if i in (1, 5):
            d[(int(x) + i, int(y) + int(round(i * slope)) + 1)] = RED_RUNNER
        d[(int(x) + i, int(y) + int(round(i * slope)) + 2)] = RED_RUNNER
    d[(int(x) + 7, int(y) + drop + 1)] = RED_RUNNER        # the curl at the front
    d[(int(x) + 7, int(y) + drop)] = RED_RUNNER
    stamp(d, RIDER, REDKID, x, y - 1 + int(round(2 * slope)))


def toboggan(d, x, y, slope):
    """The wooden toboggan, its front curled back over, and its two riders."""
    L = 11
    drop = sheared(d, x, y, L, slope, (TOBOGGAN[0], TOBOGGAN[2]))
    fx, fy = int(x) + L, int(y) + drop
    for (dx, dy, c) in ((0, 0, TOBOGGAN[1]), (0, -1, TOBOGGAN[1]), (0, -2, TOBOGGAN[0]), (-1, -2, TOBOGGAN[0])):
        d[(fx + dx, fy + dy)] = c
    stamp(d, BACK, BACKKID, x + 1, y - 1 + int(round(3 * slope)))
    stamp(d, FRONT, FRONTKID, x + 6, y - 1 + int(round(7.5 * slope)))


def spray(d, x, y, k, amount, seed):
    """Snow thrown up behind a sled's tail at (x, y): a fan of flakes, more the faster it goes."""
    rnd = random.Random(seed * 101 + k)
    for i in range(int(amount)):
        dx = -1 - int(rnd.random() * 3.5)
        dy = -int(rnd.random() * (1.5 + amount / 3))
        p = (int(x) + dx, int(y) + dy)
        if p not in d:
            d[p] = SPRAY[min(2, i // 2)]


# ---- the red sled's run and tumble

RED_RUN = 10                    # frames down the hill; then the tip, the plunge and the kicking legs


def red_frames(n):
    path = smooth(RUN_A)
    L = path[1][-1]
    out = []
    for k in range(n):
        d = {}
        if k < RED_RUN:
            u = (k + 0.6) / RED_RUN
            x, y, sl = at(path, L * u ** 1.5)
            red_sled(d, x - 3, y, sl)
            spray(d, x - 3, y, k, 1 + 4 * u, 1)
        else:
            tumble(d, k - RED_RUN)
        out.append(d)
    return out


def behind_bank(x, y):
    """Whether (x, y) is hidden by the snowbank (something on its far side, below its crest)."""
    top = bank_top(x)
    return top is not None and y >= top - 0.4


FLYER = ["......p",           # the rider sailing over headfirst, arms out ahead
         "m..hhhh",
         ".jjjjss",
         "lljjj.m"]


def tumble(d, t):
    """After the run: t frames since the sled hit the bank. The rider is pitched over the
    crest, plunges in headfirst behind it in a burst of snow, and for a while only the
    hat and two kicking legs show; then the legs slide down out of sight. The sled
    flips over after them and its runners stick up beside them until it slides down too."""
    kid = REDKID
    px = 58                                       # where they go in
    crest = bank_top(px)
    out = {}
    if t == 0:                                    # the nose digs in, the tail kicks up, the rider pitches forward
        sheared(out, 46, 51, 7, 0.45, (RED_DECK[0], RED_RUNNER))
        stamp(out, ["..p..", ".hhh.", "jhss.", "jjjjm", "..jll"], kid, 49, 50)
        for (x, y) in ((53, 51), (54, 50), (53, 49), (55, 51), (52, 49)):
            out[(x, y)] = SPRAY[0]
    elif t == 1:                                  # sailing over the crest; the sled flipping behind
        stamp(out, FLYER, kid, 52, 45)
        for (x, y, c) in ((49, 49, RED_RUNNER), (49, 48, RED_RUNNER), (50, 47, RED_DECK[0]), (50, 48, RED_DECK[0]),
                          (50, 49, RED_DECK[0]), (51, 50, RED_RUNNER), (48, 50, RED_RUNNER)):
            out[(x, y)] = c
        for (x, y) in ((53, 50), (55, 49), (51, 51)):
            out[(x, y)] = SPRAY[1]
    elif t == 2:                                  # in! a burst of snow; the sled turning over in the air
        for dy in range(-5, 1):
            for dx in range(-4, 5):
                r = math.hypot(dx, dy * 1.2 + 1.0)
                if r < 3.6 + 0.8 * noise(dx + 9, dy + 9, 5):
                    out[(px + dx, int(crest) - 1 + dy)] = SPRAY[0 if r < 2.2 else 1]
        for (x, y, c) in ((52, 45, RED_RUNNER), (53, 45, RED_RUNNER), (54, 45, RED_RUNNER), (55, 46, RED_RUNNER),
                          (52, 46, RED_DECK[0]), (53, 46, RED_DECK[0]), (54, 46, RED_DECK[0])):
            out[(x, y)] = c
    else:
        sink = max(0, t - 7)                      # t 8, 9: sliding down out of sight
        kick = t % 2
        if sink < 3:
            base = int(crest) - 1 + sink
            for (lx, h) in ((px - 1, 3 - kick), (px + 1, 2 + kick)):
                for j in range(h):
                    out[(lx, base - j)] = kid['l']
                out[(lx, base - h)] = '#2A2028'               # boots
            # the hat stuck in the snow just short of them, the runners sticking up just past them
            out[(px - 4, base + 1)] = kid['h']
            out[(px - 3, base + 1)] = kid['h']
            out[(px - 4, base)] = kid['p']
            for i in range(4):
                out[(px + 3 + i, base - 1 + (1 if i == 0 else 0))] = RED_RUNNER
            out[(px + 3, base - 2)] = RED_RUNNER
        if t in (3, 4):                           # the burst settling, drifting apart
            for (dx, dy) in ((-3, -4), (3, -5), (0, -6), (4, -2), (-4, -2))[:5 if t == 3 else 3]:
                p = (px + dx, int(crest) - 1 + dy - (t - 3))
                if p not in out:
                    out[p] = SPRAY[1 if t == 3 else 2]
        if t == 9:
            out[(px, int(crest) - 2)] = SPRAY[2]                # a last wisp where they went
    for (x, y), c in out.items():
        if t == 0 or not behind_bank(x, y):
            d[(x, y)] = c


# ---- the toboggan and the dog

TOB_START = 6
TOB_RUN = 13


def toboggan_frames(n):
    path = smooth(RUN_B)
    L = path[1][-1]
    out = []
    for k in range(n):
        d = {}
        t = (k - TOB_START) % n
        if t < TOB_RUN:
            u = (t + 0.5) / TOB_RUN
            x, y, sl = at(path, L * u ** 1.35)
            toboggan(d, x - 6, y, sl)
            spray(d, x - 6, y, k, 2 + 5 * u, 2)
        out.append(d)
    return out


DOG_OFF = (6, 9)


def dog_frames(n):
    """A dog galloping down beside the toboggan, a little behind it and nearer us."""
    path = smooth([(x - DOG_OFF[0], y + DOG_OFF[1]) for (x, y) in RUN_B])
    L = path[1][-1]
    out = []
    for k in range(n):
        d = {}
        t = (k - TOB_START) % n
        if t < TOB_RUN:
            u = (t + 0.2) / TOB_RUN
            x, y, sl = at(path, L * u ** 1.35)
            stamp(d, DOG['a' if k % 2 else 'b'], DOGC, x - 9, y)
        out.append(d)
    return out


# ---- the land

def sky(v):
    """The sky: indigo behind the clock, warm low where the sun went down. The art version
    lifts the warm band so the long ridge of pines stands against it."""
    if v.art:
        stops = od.dusk_stops(HORIZON - 3, top=8, last=63)
        glow = (SUN[0], SUN[1] - 4, 32.0, 13.0, '#FFC890', 0.55)
    else:
        stops = od.dusk_stops(HORIZON, last=63)
        glow = (SUN[0], SUN[1], 28.0, 11.0, '#FFC890', 0.55)
    od.paint_sky(v, stops, glow=glow)
    return stops, glow


def far_ridge(v, stops, glow, lift=0, dark='#1E2448', haze=0.32, seed=4, specks=0.0):
    """A long ridge of pines across the valley, blue with distance against the glow: little
    spires along a gently rolling line, the forest below them down to the valley floor,
    flecked with snow (specks) when it is near enough to see."""
    rnd = random.Random(seed)
    base = {}
    for x in range(N):
        base[x] = HORIZON - 3 - lift + 1.6 * math.sin(x / 9.0 + seed) + 1.0 * math.sin(x / 4.3 + seed * 0.5)
    tops = {x: base[x] for x in range(N)}
    x = -2
    while x < N + 2:
        h = (1.5 + rnd.random() * 5) * (0.7 + 0.3 * math.sin(x / 7.0 + seed)) + lift * 0.15
        w = 1.5 + rnd.random() * 2
        cx = x
        for xx in range(int(cx - w), int(cx + w) + 1):
            if 0 <= xx < N:
                tip = base[xx] - h * max(0.0, 1 - abs(xx - cx) / (w + 0.5))
                tops[xx] = min(tops[xx], tip)
        x += 1.5 + rnd.random() * 4
    for x in range(N):
        for y in range(int(math.ceil(tops[x])), HORIZON + 1):
            if not v.free(x, y):
                continue
            sky_c = od.sky_colour(stops, x, y, glow, 0)
            ridge = mix(dark, sky_c, haze + 0.1 * (y > base[x]))
            if specks and y > tops[x] + 1 and noise(x, y, seed + 7) < specks:
                ridge = mix(ridge, '#C8B8D8', 0.45)
            v.base.put(x, y, C(ridge))
    return tops


def valley(v):
    """The valley floor at the foot of the hill: snow lit pink by the afterglow."""
    for x in range(N):
        for y in range(HORIZON + 1, N):
            if y < shoulder(x):
                d = y - HORIZON
                v.base.put(x, y, M('snow', 5.8 + 0.12 * d + 0.4 * noise(x // 5, y, 3), 0.9))


def run_band():
    """The rows the run covers in each column: from a little above the red sled's track to a
    little below the toboggan's."""
    a, b = smooth(RUN_A)[0], smooth(RUN_B)[0]
    lo, hi = {}, {}
    for (x, y) in a:
        xi = int(round(x))
        lo[xi] = min(lo.get(xi, 99), y - 2.5)
    for (x, y) in b:
        xi = int(round(x))
        hi[xi] = max(hi.get(xi, -99), y + 2.5)
    return {x: (lo[x], hi.get(x, lo[x] + 10)) for x in lo}


def hill(v):
    """The hill's face from its shoulder down: brightest along the top, the near slope bluer
    as it turns away from the glow toward the bottom left; the run a smooth packed band
    down it, the snow either side of it heaped in soft drifts."""
    band = run_band()
    for x in range(N):
        top = shoulder(x)
        r0, r1 = band.get(x, (99, 99))
        for y in range(int(math.ceil(top)), N):
            d = y - top
            st = 8.0 - 0.07 * d
            st -= 1.6 * max(0.0, (44 - x) / 44.0) * min(1.0, d / 16.0)      # the near slope turns away
            if r0 <= y <= r1:
                st += 0.7 + 0.15 * math.sin(x / 7.0 + y * 0.3)              # packed smooth
            elif r0 - 1.5 <= y < r0:
                st += 1.3                                                   # the berm along its upper edge
            elif r1 < y <= r1 + 1.5:
                st -= 1.0                                                   # and its shadow along the lower
            else:
                st += 0.8 * math.sin(x / 4.0 + y * 1.1) * noise(x // 4, y // 2, 7) - 0.2
            if d < 1.2:
                st += 1.0
            v.base.put(x, y, M('snow', st, 0.9))


def grooves(v, run, offsets=(0, 3), depth=1.6):
    """Sled tracks pressed into the snow along a run: pairs of grooves a shade darker."""
    pts, acc = smooth(run)
    seen = set()
    for (x, y) in pts:
        for o in offsets:
            p = (int(round(x)), int(round(y + 1 + o * 0.35)))
            q = (p[0] + o, p[1])
            for r in (q,):
                if r in seen or not (0 <= r[0] < N and 0 <= r[1] < N):
                    continue
                seen.add(r)
                b = v.base.get(*r)
                if b and b[0] == 'm' and b[1] == 'snow':
                    v.base.put(r[0], r[1], M('snow', b[2] - depth, b[3]))


def bank_top(x):
    """The snowbank's upper edge: a heaped mound whose crest sits a little right of its middle."""
    x0, x1, crest = BANK
    cx, rx = (x0 + x1) / 2 + 2, (x1 - x0) / 2 + 3
    u = (x - cx) / rx
    if abs(u) >= 1:
        return None
    return crest + 7 * u * u - 1.5 * (1 - u * u) * noise(x // 3, 1, 8)


def footprints(v):
    """The children's footprints coming back up the hill beside the pines."""
    for i, x in enumerate(range(44, 8, -2)):
        y = int(round(shoulder(x) + 3.5 + (0.6 if i % 2 else -0.4)))
        b = v.base.get(x, y)
        if b and b[0] == 'm' and b[1] == 'snow':
            v.base.put(x, y, M('snow', b[2] - 1.5, b[3]))


def snowbank(v):
    """The snowbank the run ends in: a heaped mound at the bottom right, lit along its crest
    and on the side toward the glow, blue on the side the sleds come from."""
    x0, x1, crest = BANK
    cx = (x0 + x1) / 2 + 2
    for x in range(N):
        top = bank_top(x)
        if top is None:
            continue
        for y in range(int(round(top)), N):
            d = y - top
            side = max(-1.0, min(1.0, (x - cx) / 6.0))
            st = 9.8 if d < 1 else 6.0 + 1.6 * max(0.0, side) - 0.08 * d - (0.6 if d < 3 else 0)
            v.base.put(x, y, M('snow', st, 0.9))
    # its shadow along the foot, where it meets the run
    for x in range(N):
        top = bank_top(x)
        if top is None or x > cx:
            continue
        y = int(round(top)) - 1
        b = v.base.get(x, y)
        if b and b[0] == 'm':
            v.base.put(x, y, M('snow', b[2] - 1.0, b[3]))


def kids_on_top(v):
    """Two children waiting their turn at the top of the hill, against the sky: a wooden
    sled stood on its end beside them."""
    a = ["..p..",
         ".hhh.",
         ".sss.",
         "jjjjj",
         ".jjj.",
         ".l.l."]
    b = [".p..",
         "hhh.",
         "sss.",
         "jjjm",
         "jjj.",
         "l.l."]
    for rows, legend, x in ((a, {'p': '#F4F4FF', 'h': '#E05A2A', 's': '#E2AA84', 'j': '#2E7AC8', 'm': '#E05A2A',
                                 'l': '#2A2438'}, 2),
                            (b, {'p': '#FFF2E0', 'h': '#3EA0A0', 's': '#8E5C3E', 'j': '#D83470', 'm': '#3EA0A0',
                                 'l': '#2A2438'}, 8)):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != '.':
                    v.base.put(x + i, 25 - (len(rows) - 1 - j), C(legend[ch]))
    for y in range(19, 26):                                    # the sled on its end, its curl at the top
        v.base.put(0, y, C(TOBOGGAN[1] if y > 19 else TOBOGGAN[0]))
    v.base.put(1, 19, C(TOBOGGAN[0]))
    v.base.put(1, 20, C(TOBOGGAN[2]))


# ---- the picture

def paint(v):
    stops, glow = sky(v)
    if v.art:
        od.cloud_streaks(v, stops, [(26, 50, 16), (31, 45, 17), (4, 20, 13), (40, 62, 20), (45, 58, 21),
                                    (10, 26, 19)])
        od.faint_stars(v, [(12, 4), (24, 2), (37, 6), (48, 3), (60, 7), (30, 11), (8, 12), (52, 13)])
    else:
        od.faint_stars(v, [(4, 6), (59, 4), (61, 13), (7, 13)])
    if v.art:
        far_ridge(v, stops, glow, lift=10, dark='#2A2C58', haze=0.55, seed=9)
        far_ridge(v, stops, glow, lift=4, dark='#141A38', haze=0.25, seed=4, specks=0.1)
    else:
        far_ridge(v, stops, glow)
    valley(v)
    windows, chim = od.cottage(v, 49, 60, 46, 6, 4, windows=[(51, 41, 54, 44)], door=(57, 2), chimney=58, seed=3)
    glass, lamp = od.lantern_post(v, 47, 47, 8)
    hill(v)
    for (cx, h, w, seed) in ((16, 5, 4, 1), (21, 7, 6, 2), (26, 9, 7, 3), (31, 7, 6, 4), (36, 9, 7, 5),
                             (42, 8, 6, 6)):
        b = int(shoulder(cx)) + 3
        wk.pine(v, cx, b, h + 2 if v.art else min(h, b - 25), w + (1 if v.art else 0), seed=seed, base=1.6)
    grooves(v, RUN_A, depth=1.1)
    grooves(v, RUN_B, depth=1.1)
    footprints(v)
    snowbank(v)
    for (cx, base, h, w, seed) in ((3, 63, 19, 11, 5), (12, 63, 14, 9, 6), (20, 63, 8, 6, 7)):
        wk.pine(v, cx, base, h, w, seed=seed, base=1.4)
    kids_on_top(v)

    fl = wk.flicker(v.n, seed=2, depth=0.7)
    od.lamplight(v, lamp, 12, 0.3, fl, tint=1.0)
    for c in windows:
        od.lamplight(v, (c[0], c[1] + 2), 8, 0.4, None, tint=0.7)
    # the afterglow: snow facing the set sun takes its pink, the more the higher and nearer it is
    def afterglow(x, y, k):
        if y < 24:
            return 0.0
        d = math.hypot((x - SUN[0]) / 60.0, (y - SUN[1]) / 30.0)
        high = max(0.0, 1 - (y - shoulder(x)) / 16.0) if y >= shoulder(x) else 0.6
        a = max(0.0, 0.9 - d) * 0.45 + 0.55 * high
        p = v.base.get(x, y)
        return a * 0.3 if p and p[0] == 'm' and p[1] in ('pine', 'timber') else a
    v.tints.append((afterglow, '#4A1C34'))
    v.anim('flame', od.lantern_flames(v.n, glass, fl, lamp), role='light', lit=False)
    stars = [(3, 3), (9, 9), (58, 8), (62, 16)] if not v.art else \
        [(6, 5), (18, 8), (29, 4), (42, 9), (55, 5), (61, 12), (34, 15), (14, 14)]
    v.anim('stars', od.stars_coming_out(v.n, stars, show=0.6), role='light', lit=False)

    upper = {(x, y): 1.0 for x in range(N) for y in range(N)
             if 0 < y - shoulder(x) < 9 and not wk.near_calm(x, y) and v.base.get(x, y) and v.base.get(x, y)[1] == 'snow'}
    v.anim('glints', od.frost_glints(v.n, upper, (0, 26, 63, 63), count=6, seed=23), role='light', lit=False)
    red = red_frames(v.n)
    tob = toboggan_frames(v.n)
    dog = dog_frames(v.n)
    v.anim('red sled', red, lit=False)
    v.anim('toboggan', tob, lit=False)
    v.anim('dog', dog, lit=False)
    if chim:
        v.anim('smoke', wk.smoke(v.n, chim[0], chim[1] - 1, 10, lean=0.4, puffs=4, width=0.8,
                                 palette=('#B4B4CC', '#9A9AB8', '#8486A6', '#707496')))


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FR, speed_ms=SPEED)
