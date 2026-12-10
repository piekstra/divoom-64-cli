"""sledding-hill: Sledding Hill. The foot of the village sledding hill at sundown,
seen up close: the sky still warm low over a far ridge of pines, the snow pink
where it faces the glow and blue in its shadows. The hill comes down steeply
from the top left, packed smooth and grooved with sled tracks, to a big
snowbank at its foot. A red runner sled whooshes down with one rider, snow
spraying behind, hits the bank and tips: the rider sails over headfirst into
the bank in a burst of snow, and for a while only two kicking legs stick out,
the hat lying beside them, until a mitten pops up for the hat and everything
slides down out of sight. A wooden toboggan with two riders follows on the
near track with a golden dog galloping alongside, and they whoosh out of the
picture. At the bottom right a bonfire burns in front of the warming hut,
sparks rising: a grown-up and a child warm their hands at it, rim-lit
orange, and its flicker lights the snow, the bank and the sleds going by.
The hut's two windows glow, its door stands open with light spilling out,
and smoke goes up from its chimney. The art version fills the clock's space
with the sky, thin clouds lit from below, two long ridges of pines and the
first stars.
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
META = {"title": "Sledding Hill", "category": "nature",
        "description": "Sleds whoosh down the hill at sundown and one tips its rider headfirst into a snowbank, "
                       "beside a bonfire. #sledding #winter #pixelart"}

HORIZON = 40                   # the valley floor meets the far ridge
SUN = (30, 39)                 # where the sun went down, beyond the gap between hill and hut
FOOT = 45                      # the flat ground at the foot of the hill
FIRE = (54, 58)                # the bonfire's base
BANK = (31, 50, 12)            # the snowbank: centre x, crest row, half width


def shoulder(x):
    """The hill's upper edge, coming down steeply from the top left to the flat ground."""
    return min(FOOT, 24.0 + 0.62 * x)


def bank_top(x):
    """The snowbank's upper edge: a heaped mound at the foot of the run, or None."""
    cx, crest, hw = BANK
    u = (x - cx) / hw
    if abs(u) >= 1:
        return None
    return crest + 11 * u * u - 1.2 * (1 - u * u) * noise(x // 3, 1, 8)


def behind_bank(x, y):
    """Whether (x, y) is hidden by the snowbank (on its far side or inside it)."""
    top = bank_top(x)
    return top is not None and y >= top - 0.4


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


# Where the back of each sled's deck runs: the red sled's down the far track into the bank,
# the toboggan's down the near track past the bank's end and out at the bottom.
RUN_A = [(-13, 22.5), (0, 30.5), (10, 36.0), (18, 40.5), (22, 43.0)]
RUN_B = [(-24, 22.0), (0, 37.0), (8, 42.0), (14, 47.0), (18, 52.0), (21, 58.0), (23, 66.0), (24, 76.0)]


# ---- sprites: facing right, drawn upright; the sleds under them are sheared to the slope

RIDER = [".....pp...",
         "....hhhh..",
         "...hhhhhh.",
         "...cccccc.",
         "...rrsds..",
         "....sss...",
         "..tkkkkk..",
         ".t.jjjjjmm",
         "...Jjjjj..",
         "...llllbbb"]
BACK = [".....pp...",
        "....hhhh..",
        "...hhhhhh.",
        "...cccccc.",
        "...rrsds..",
        "....sss...",
        "..tkkkkk..",
        ".t.jjjjjjj",
        "...Jjjjjmm",
        "...llllbbb"]
FRONT = ["..pp...",
         ".hhhh..",
         "cccccc.",
         "rrsds..",
         ".sss...",
         "kkkkkk.",
         "jjjjjmm",
         "Jjjjj..",
         "lllllbb"]
FLYER = ["..........kk.pp...",          # the rider sailing over headfirst, arms out ahead
         "bb.......kk.hhhh..",
         "bllll.Jjjjjjchhhh.",
         "..lllljjjjjjrsdsmm",
         ".........jjm.ss..."]
PITCH = ["......pp..",                  # pitched forward over the front as the sled stops dead
         ".....hhhh.",
         "....chhhhh",
         "...ccsdsrr",
         "..kkkssss.",
         ".tjjjjjmm.",
         "t.jjjjj.mm",
         "..Jjjll...",
         "....llbb.."]
HAT = ["..p.",
       ".hh.",
       "hhhh",
       "cccc"]

REDKID = {'p': '#FFFFFF', 'h': '#E83A7A', 'c': '#F4E6EE', 'r': '#5A3020', 's': '#F2B890', 'd': '#2A1A1A',
          'k': '#FFC234', 't': '#FFC234', 'j': '#7A44C8', 'J': '#5A2EA0', 'm': '#FFC234', 'l': '#2A3C96',
          'b': '#161018'}
BACKKID = {'p': '#FFFFFF', 'h': '#2EA864', 'c': '#F4F4F4', 'r': '#3A2418', 's': '#E2AA84', 'd': '#1A1010',
           'k': '#F4F4F4', 't': '#F4F4F4', 'j': '#D83A3A', 'J': '#A82A2A', 'm': '#2EA864', 'l': '#2A3A6A',
           'b': '#1E1A22'}
FRONTKID = {'p': '#FFFFFF', 'h': '#2E8ED8', 'c': '#FFD04A', 'r': '#20140C', 's': '#8E5C3E', 'd': '#100808',
            'k': '#D83A3A', 'j': '#F4BC34', 'J': '#C8901C', 'm': '#D83A3A', 'l': '#3A3050', 'b': '#1E1A22'}
RED_RUNNER = '#D8343A'
RED_DECK = ('#B07840', '#8A5A2C')
TOBOGGAN = ('#D8A462', '#A87038', '#7A4E26')

DOG = {                       # a golden dog at full stretch, then gathered
    'a': ["........e..",
          ".......ehhs",
          "tt.bbbbbch.",
          "..bbbbbbB..",
          "..B.....B..",
          ".l.......l."],
    'b': ["........e..",
          ".......ehhs",
          "...bbbbbch.",
          "ttbbbbbbB..",
          "....B.B....",
          "....l.l...."],
}
DOGC = {'e': '#8A4E1C', 'h': '#D8903C', 's': '#24160E', 't': '#E0A04C', 'b': '#D08A3A', 'c': '#D8343A',
        'l': '#A8682A', 'B': '#B07030'}

SPRAY = ('#FFFFFF', '#F2F0FA', '#D8DCEE')


def stamp_bottom_left(d, rows, legend, x, y):
    """Put a sprite into frame d with its bottom-left at (x, y)."""
    h = len(rows)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.':
                d[(int(x) + i, int(y) - (h - 1 - j))] = legend[ch]


def deck_y(y, slope, i):
    return int(y) + int(round(i * slope))


def red_sled(d, x, y, slope):
    """The red runner sled, its rider sitting up with the steering bar in her mittens.
    (x, y): the back of the deck."""
    x = int(x)
    for i in range(10):
        dy = deck_y(y, slope, i)
        d[(x + i, dy)] = RED_DECK[i % 2]
        if i in (1, 4, 7):
            d[(x + i, dy + 1)] = RED_RUNNER
        d[(x + i, dy + 2)] = RED_RUNNER
    f = deck_y(y, slope, 10)
    for (dx, dy) in ((10, 1), (10, 0), (10, -1), (9, -1)):     # the runners curl up at the front
        d[(x + dx, f + dy)] = RED_RUNNER
    stamp_bottom_left(d, RIDER, REDKID, x, deck_y(y, slope, 4) - 1)


def toboggan(d, x, y, slope):
    """The wooden toboggan, its front curled up and back, a child in front and a bigger one
    behind with her arms round him. (x, y): the back of the deck."""
    x = int(x)
    L = 15
    for i in range(L):
        dy = deck_y(y, slope, i)
        d[(x + i, dy)] = TOBOGGAN[0]
        d[(x + i, dy + 1)] = TOBOGGAN[2]
    f = deck_y(y, slope, L)
    for (dx, dy, c) in ((0, 0, TOBOGGAN[1]), (0, -1, TOBOGGAN[1]), (0, -2, TOBOGGAN[1]), (0, -3, TOBOGGAN[0]),
                        (-1, -4, TOBOGGAN[0]), (-2, -4, TOBOGGAN[1])):
        d[(x + L + dx, f + dy)] = c
    stamp_bottom_left(d, BACK, BACKKID, x, deck_y(y, slope, 4) - 1)
    stamp_bottom_left(d, FRONT, FRONTKID, x + 8, deck_y(y, slope, 11) - 1)


def spray(d, x, y, k, amount, seed):
    """Snow thrown up behind a sled's tail at (x, y): a fan of flakes, more the faster it goes."""
    rnd = random.Random(seed * 101 + k)
    for i in range(int(amount)):
        dx = -1 - int(rnd.random() * (2 + amount / 2))
        dy = -int(rnd.random() * (2 + amount / 2))
        p = (int(x) + dx, int(y) + dy)
        if p not in d:
            d[p] = SPRAY[min(2, i // 3)]


# ---- the red sled's run and tumble

RED_RUN = 10                    # frames down the hill; then the tip, the plunge and the kicking legs
PLUNGE = 36                     # where the rider goes into the bank


def red_frames(n):
    path = smooth(RUN_A)
    L = path[1][-1]
    out = []
    for k in range(n):
        d = {}
        if k < RED_RUN:
            u = (k + 0.4) / RED_RUN
            x, y, sl = at(path, L * u ** 1.45)
            red_sled(d, x, y, sl)
            spray(d, x, y, k, 2 + 6 * u, 1)
            d = {p: c for p, c in d.items() if not behind_bank(*p)}
        else:
            tumble(d, k - RED_RUN)
        out.append(d)
    return out


def tumble(d, t):
    """After the run: t frames since the sled hit the bank. The rider is pitched over the
    front, sails over the crest and plunges in headfirst in a burst of snow; for a while
    only two kicking legs show, her hat lying beside them, until a mitten comes up for the
    hat and they slide down out of sight. The sled stays nose-down in the bank behind
    her, its tail sticking up, until it too slides down."""
    kid = REDKID
    px = PLUNGE
    crest = int(round(bank_top(px)))
    out = {}
    sled_tail = None
    if t == 0:                                    # stopped dead: the tail kicks up, the rider pitches forward
        sled_tail = 0
        stamp_bottom_left(out, PITCH, kid, 24, 44)
        for (x, y) in ((33, 45), (34, 44), (33, 43), (35, 46), (32, 42), (35, 43), (36, 45)):
            out[(x, y)] = SPRAY[0]
    elif t == 1:                                  # sailing over the crest
        sled_tail = 0
        stamp_bottom_left(out, FLYER, kid, 22, 42)
        for (x, y) in ((30, 46), (32, 47), (28, 47)):
            out[(x, y)] = SPRAY[1]
    elif t == 2:                                  # in! a burst of snow
        sled_tail = 0
        for dy in range(-7, 1):
            for dx in range(-6, 7):
                r = math.hypot(dx, dy * 1.25 + 1.5)
                if r < 5.0 + 1.0 * noise(dx + 9, dy + 9, 5):
                    out[(px + dx, crest - 1 + dy)] = SPRAY[0 if r < 3.2 else 1]
        for (x, y) in ((px - 2, crest - 8), (px + 3, crest - 8)):
            out[(x, y)] = kid['b']
    else:
        sled_tail = max(0, t - 3) * 2             # from t 4 it slides down behind
        sink = max(0, t - 6) * 2                  # t 7..9: sliding down out of sight
        kick = t % 2
        base = crest - 1 + sink
        # two legs in snow trousers, kicking in turn: each two wide, a boot on top toeing out
        for (lx, h, toe) in ((px - 2, 8 - 3 * kick, -1), (px + 1, 5 + 3 * kick, 1)):
            for j in range(h):
                lean = toe if j >= h - 2 and h > 6 else 0
                out[(lx + lean, base - j)] = kid['l']
                out[(lx + 1 + lean, base - j)] = kid['l']
            top = base - h
            lean = toe if h > 6 else 0
            for dx in (0, 1):
                out[(lx + lean + dx, top)] = kid['b']
                out[(lx + lean + dx, top - 1)] = kid['b']
            out[(lx + lean + (2 if toe > 0 else -1), top)] = kid['b']
        hx = px - 9                               # her hat, knocked off, lying on the bank
        hy = int(round(bank_top(hx + 1))) - 1
        if t < 6:
            stamp_bottom_left(out, HAT, kid, hx, hy)
        elif t == 6:                              # a mitten comes up and takes it
            stamp_bottom_left(out, HAT, kid, hx + 2, hy - 1)
            out[(hx + 4, hy)] = kid['m']
            out[(hx + 5, hy)] = kid['m']
        if t in (3, 4):                           # the burst settling, drifting apart
            for (dx, dy) in ((-4, -5), (4, -6), (0, -8), (5, -3), (-5, -3), (2, -9), (-2, -9))[:7 if t == 3 else 3]:
                p = (px + dx, crest - 1 + dy - (t - 3))
                if p not in out:
                    out[p] = SPRAY[1 if t == 3 else 2]
        if t == 9:
            out[(px, crest - 2)] = SPRAY[2]       # a last wisp where they went
    if sled_tail is not None:                     # the red sled, nose-down in the back of the bank
        sx, sy = 22, 45 + 3 * sled_tail
        for i in range(7):
            out[(sx + i, sy - 3 + int(round(i * 0.9)))] = RED_DECK[i % 2]
            out[(sx + i, sy - 1 + int(round(i * 0.9)))] = RED_RUNNER
        out[(sx - 1, sy - 2)] = RED_RUNNER
    for (x, y), c in out.items():
        if not behind_bank(x, y):
            d[(x, y)] = c


# ---- the toboggan and the dog

TOB_START = 12
TOB_RUN = 11


def toboggan_frames(n):
    path = smooth(RUN_B)
    L = path[1][-1]
    out = []
    for k in range(n):
        d = {}
        t = (k - TOB_START) % n
        if t < TOB_RUN:
            u = (t + 0.5) / TOB_RUN
            x, y, sl = at(path, L * u ** 1.3)
            toboggan(d, x, y, sl)
            spray(d, x, y, k, 3 + 7 * u, 2)
        out.append(d)
    return out


DOG_OFF = (-7, 12)


def dog_frames(n):
    """A dog galloping down beside the toboggan, a little behind it and nearer us."""
    path = smooth([(x + DOG_OFF[0], y + DOG_OFF[1]) for (x, y) in RUN_B])
    L = path[1][-1]
    out = []
    for k in range(n):
        d = {}
        t = (k - TOB_START) % n
        if t < TOB_RUN:
            u = (t + 0.3) / TOB_RUN
            x, y, sl = at(path, L * u ** 1.3)
            stamp_bottom_left(d, DOG['a' if k % 2 else 'b'], DOGC, x, y)
        out.append(d)
    return out


# ---- the bonfire and the people at it

PEOPLE = {
    'adult': (["...x...",
               "..xxx..",
               ".xxxxx.",
               "..xxx..",
               "..xxx..",
               ".xxxxxx",
               ".xxxxxx",
               ".xxxxx.",
               ".xxxxx.",
               "..xx.x.",
               "..x..x.",
               "..x..x.",
               ".xx.xx."], 43, 62),
    'child': (["..x..",
               ".xxx.",
               "xxxxx",
               ".xxx.",
               ".xxx.",
               "xxxxx",
               "xxxx.",
               ".xxx.",
               ".x.x.",
               ".x.x.",
               "xx.xx"], 59, 62),
}
SILHOUETTE = '#1C1424'


def people(v):
    """The grown-up and the child at the fire as dark shapes against the snow. Returns
    their rim: the pixels facing the fire, for the firelight."""
    fx = FIRE[0]
    rim = []
    for rows, x0, y1 in PEOPLE.values():
        h = len(rows)
        pts = {(x0 + i, y1 - (h - 1 - j)) for j, r in enumerate(rows) for i, ch in enumerate(r) if ch == 'x'}
        for (x, y) in pts:
            v.base.put(x, y, C(SILHOUETTE))
            step = 1 if fx > x else -1
            if (x + step, y) not in pts:
                rim.append((x, y, abs(fx - x)))
    # the child's sled, stood in the snow beside her
    for y in range(52, 63):
        v.base.put(63, y, C('#2A68C8' if y > 52 else '#4A88E8'))
    return rim


def rim_frames(n, rim, fl):
    """The people's edges toward the fire, lit orange and breathing with its flicker."""
    out = []
    for k in range(n):
        f = fl(k)
        d = {}
        for (x, y, dist) in rim:
            a = max(0.0, min(1.0, (f - 0.55) * 1.6 + 0.35 - 0.02 * dist))
            d[(x, y)] = mix('#5A2410', '#FFB050', a)
        out.append(d)
    return out


def logs(v):
    """Two logs crossed under the fire, charred and glowing where they meet."""
    fx, fy = FIRE
    for i in range(-5, 6):
        v.base.put(fx + i, fy + 2 + (1 if abs(i) > 3 else 0), M('timber', 2.6 - 0.1 * abs(i), 0.8))
        v.base.put(fx + i, fy + 1 - (1 if i > 3 else 0) + (1 if i < -3 else 0), M('timber', 3.2 - 0.1 * abs(i), 0.8))


def flames(n, fl):
    """The fire: tongues of flame leaping and falling from frame to frame, white-gold at the
    heart and red at the tips, embers glowing in the logs."""
    fx, fy = FIRE
    out = []
    for k in range(n):
        d = {}
        f = fl(k)
        for dx in range(-4, 5):
            tongue = 0.6 + 0.8 * noise(dx + 20, k, 17) + 0.5 * math.sin(2 * math.pi * (k / n * 3 + dx * 0.37))
            h = max(0.0, (7.5 - 1.5 * abs(dx)) * (0.55 + 0.35 * tongue) * f)
            for j in range(int(round(h))):
                t = j / max(1.0, h)
                c = wk.FLAME[0] if t < 0.25 and abs(dx) <= 1 else wk.FLAME[1] if t < 0.45 else \
                    wk.FLAME[2] if t < 0.65 else wk.FLAME[3] if t < 0.82 else wk.FLAME[4]
                d[(fx + dx, fy - j)] = c
        for dx in (-3, -1, 1, 3):
            d[(fx + dx, fy + 1)] = wk.LAMP[3] if noise(dx, k, 3) > 0.4 else wk.LAMP[5]
        out.append(d)
    return out


def sparks(n, count=6, rise=16, seed=5):
    """Sparks going up from the fire, each drifting and dimming as it climbs; each rises
    `rise` rows over the loop, so the loop is seamless."""
    rnd = random.Random(seed)
    fx, fy = FIRE
    out = [dict() for _ in range(n)]
    for i in range(count):
        ph = i / count + rnd.random() * 0.05
        sway = rnd.random()
        for k in range(n):
            u = (k / n + ph) % 1.0
            x = int(round(fx + 2.2 * math.sin(2 * math.pi * (u * 1.3 + sway)) + (i % 3 - 1)))
            y = int(round(fy - 7 - u * rise))
            out[k][(x, y)] = wk.LAMP[1] if u < 0.3 else wk.LAMP[3] if u < 0.65 else wk.LAMP[5]
    return out


# ---- the land

def sky(v):
    """The sky: indigo behind the clock, warm low where the sun went down. The art version
    lifts the warm band so the long ridges of pines stand against it."""
    if v.art:
        stops = od.dusk_stops(HORIZON - 3, top=8, last=63)
        glow = (SUN[0], SUN[1] - 4, 32.0, 13.0, '#FFC890', 0.55)
    else:
        stops = od.dusk_stops(HORIZON, last=63)
        glow = (SUN[0], SUN[1], 26.0, 10.0, '#FFC890', 0.55)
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


def ground(v):
    """The valley floor beyond the hill and the flat ground at its foot, in front of the hut."""
    for x in range(N):
        for y in range(HORIZON + 1, N):
            if y < shoulder(x) or x > 30:
                d = y - HORIZON
                v.base.put(x, y, M('snow', 4.8 + 0.06 * d + 0.5 * noise(x // 4, y // 2, 3), 0.9))


def run_band():
    """The rows the run covers in each column: a little above the red sled's track to a
    little below the toboggan's."""
    a, b = smooth(RUN_A)[0], smooth(RUN_B)[0]
    lo, hi = {}, {}
    for (x, y) in a:
        xi = int(round(x))
        lo[xi] = min(lo.get(xi, 99), y - 1.5)
    for (x, y) in b:
        xi = int(round(x))
        hi[xi] = max(hi.get(xi, -99), y + 3.5)
    return {x: (lo[x], hi.get(x, lo[x] + 10)) for x in lo}


def hill(v):
    """The hill's face from its shoulder down to the flat ground: brightest along the top,
    bluer low down where it turns away from the glow; the run a smooth packed band down
    it with a berm along each edge, the snow either side heaped in soft drifts."""
    band = run_band()
    for x in range(0, 34):
        top = shoulder(x)
        r0, r1 = band.get(x, (99, 99))
        for y in range(int(math.ceil(top)), N):
            d = y - top
            st = 8.2 - 0.09 * d - 1.4 * max(0.0, (30 - x) / 30.0) * min(1.0, d / 14.0)
            if r0 <= y <= r1:
                st += 0.7 + 0.15 * math.sin(x / 7.0 + y * 0.3)
            elif r0 - 1.5 <= y < r0:
                st += 1.3
            elif r1 < y <= r1 + 1.5:
                st -= 1.0
            else:
                st += 0.8 * math.sin(x / 4.0 + y * 1.1) * noise(x // 4, y // 2, 7) - 0.2
            if d < 1.2:
                st += 1.0
            v.base.put(x, y, M('snow', st, 0.9))


def grooves(v, run, offsets=(0, 4), depth=1.1, dy=2):
    """Sled tracks pressed into the snow along a run: pairs of grooves a shade darker."""
    pts, _ = smooth(run)
    seen = set()
    for (x, y) in pts:
        for o in offsets:
            r = (int(round(x)) + o, int(round(y + dy + o * 0.5)))
            if r in seen or not (0 <= r[0] < N and 0 <= r[1] < N):
                continue
            seen.add(r)
            b = v.base.get(*r)
            if b and b[0] == 'm' and b[1] == 'snow':
                v.base.put(r[0], r[1], M('snow', b[2] - depth, b[3]))


def snowbank(v):
    """The snowbank the run ends in: a heaped mound at the foot of the hill, lit along its
    crest, its near face in blue shadow."""
    cx = BANK[0]
    for x in range(N):
        top = bank_top(x)
        if top is None:
            continue
        for y in range(int(round(top)), N):
            d = y - top
            side = max(-1.0, min(1.0, (x - cx) / 7.0))
            u = abs(x - cx) / BANK[2]
            if d < 1 and u < 0.55:
                st = 9.4 - 4.0 * u * u                  # the crest lit
            else:
                st = 6.4 + 1.0 * max(0.0, side) - 0.06 * d - (0.5 if d < 3 else 0)
            v.base.put(x, y, M('snow', st, 0.9))


def hut(v):
    """The warming hut behind the fire: log walls under a deep snowy roof, two lit windows,
    the door standing open with lamplight inside, a lantern beside it. Returns the window
    centres, the door's light, the lantern (glass, centre) and the chimney top."""
    _, chim = od.cottage(v, 39, 63, FOOT, 10, 6, chimney=59, seed=3)
    wins = []
    for (x0, x1) in ((41, 46), (48, 52)):         # two wide windows, lit, a bar across the middle
        y0, y1 = 38, 41
        for y in range(y0 - 1, y1 + 2):
            for x in range(x0 - 1, x1 + 2):
                if x in (x0 - 1, x1 + 1) or y in (y0 - 1, y1 + 1):
                    v.base.put(x, y, M('timber', 4.4 if y == y1 + 1 else 3.6, 0.7))
                elif x == (x0 + x1) // 2 + 1:
                    v.base.put(x, y, M('timber', 3.0, 0.6))
                else:
                    v.base.put(x, y, C(wk.LAMP[2] if y < y1 else wk.LAMP[3]))
        wins.append(((x0 + x1) / 2, (y0 + y1) / 2))
    for y in range(37, FOOT + 1):                 # the open doorway: lamplight inside, the door swung in
        for x in range(55, 59):
            v.base.put(x, y, C(wk.LAMP[1] if x in (56, 57) and y > 39 else wk.LAMP[2] if y > 38 else wk.LAMP[3]))
        v.base.put(54, y, M('timber', 1.2, 0.6))
        v.base.put(59, y, M('timber', 4.2, 0.7))
    for x in range(54, 60):
        v.base.put(x, 36, M('timber', 3.6, 0.7))
    glass, lamp = od.lantern_post(v, 61, FOOT, 9)
    return wins, (56.5, FOOT + 1), (glass, lamp), chim


# ---- the picture

def paint(v):
    stops, glow = sky(v)
    if v.art:
        od.cloud_streaks(v, stops, [(26, 50, 16), (31, 45, 17), (4, 20, 13), (40, 62, 20), (45, 58, 21),
                                    (10, 26, 19)])
        od.faint_stars(v, [(12, 4), (24, 2), (37, 6), (48, 3), (60, 7), (30, 11), (8, 12), (52, 13)])
        far_ridge(v, stops, glow, lift=10, dark='#2A2C58', haze=0.55, seed=9)
        far_ridge(v, stops, glow, lift=4, dark='#141A38', haze=0.25, seed=4, specks=0.1)
    else:
        od.faint_stars(v, [(4, 6), (59, 4), (61, 13), (7, 13)])
        far_ridge(v, stops, glow)
    ground(v)
    for (cx, h, w, seed) in ((13, 6, 5, 1), (20, 9, 6, 2), (27, 11, 7, 3), (34, 10, 7, 4)):
        b = int(shoulder(cx)) + 2
        wk.pine(v, cx, b, h + 3 if v.art else min(h, b - 25), w, seed=seed, base=1.6)
    wins, door, (glass, lamp), chim = hut(v)
    hill(v)
    grooves(v, RUN_A)
    grooves(v, RUN_B)
    snowbank(v)
    logs(v)
    rim = people(v)

    # light: the bonfire's flicker over everything near it, the hut's windows, door and lantern
    fire = wk.flicker(v.n, seed=7, depth=1.4)
    lfl = wk.flicker(v.n, seed=2, depth=0.6)
    v.lights.append(wk.glow(FIRE[0], FIRE[1] - 3, 22, 1.0, fire, 1.0))
    v.tints.append((wk.glow(FIRE[0], FIRE[1] - 3, 30, 0.85, fire, 1.0), '#7A300A'))
    od.lamplight(v, lamp, 9, 0.4, lfl, tint=0.8)
    od.lamplight(v, door, 9, 0.5, None, tint=0.9, squash=1.6)
    for c in wins:
        od.lamplight(v, (c[0], c[1] + 3), 6, 0.6, None, tint=0.7)

    v.anim('flame', od.lantern_flames(v.n, glass, lfl, lamp), role='light', lit=False)
    v.anim('fire', flames(v.n, fire), role='light', lit=False)
    v.anim('sparks', sparks(v.n), role='light', lit=False)
    v.anim('rim', rim_frames(v.n, rim, fire), role='light', lit=False)
    stars = [(3, 3), (9, 9), (58, 8), (62, 16)] if not v.art else \
        [(6, 5), (18, 8), (29, 4), (42, 9), (55, 5), (61, 12), (34, 15), (14, 14)]
    v.anim('stars', od.stars_coming_out(v.n, stars, show=0.6), role='light', lit=False)
    upper = {(x, y): 1.0 for x in range(34) for y in range(N)
             if 0 < y - shoulder(x) < 8 and not wk.near_calm(x, y) and v.base.get(x, y)
             and v.base.get(x, y)[1] == 'snow'}
    v.anim('glints', od.frost_glints(v.n, upper, (0, 26, 63, 63), count=5, seed=23), role='light', lit=False)

    # the sleds and the dog take the firelight as they come down (the tints so far)...
    dog = dog_frames(v.n)
    tob = toboggan_frames(v.n)
    spaced = wk.spaced(tob, [dog])                # the spray thrown at the dog is lost behind it
    if not all(len(a) - len(b) <= 4 for a, b in zip(tob, spaced)):
        raise ValueError('the toboggan runs into the dog')
    v.anim('red sled', red_frames(v.n))
    v.anim('toboggan', spaced)
    v.anim('dog', dog)
    if chim:
        v.anim('smoke', wk.smoke(v.n, chim[0], chim[1] - 1, 12, lean=0.3, puffs=4, width=0.9,
                                 palette=('#B4B4CC', '#9A9AB8', '#8486A6', '#707496')))

    # ...but not the afterglow's pink, which only the snow takes: the more the higher it lies
    def afterglow(x, y, k):
        if y < 24:
            return 0.0
        d = math.hypot((x - SUN[0]) / 50.0, (y - SUN[1]) / 30.0)
        high = max(0.0, 1 - (y - shoulder(x)) / 14.0) if y >= shoulder(x) else (0.25 if y > HORIZON else 0.15)
        a = max(0.0, 0.9 - d) * 0.35 + 0.5 * high
        p = v.base.get(x, y)
        return a if p and p[0] == 'm' and p[1] == 'snow' else 0.0
    v.tints.append((afterglow, '#4A1C34'))


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FR, speed_ms=SPEED)
