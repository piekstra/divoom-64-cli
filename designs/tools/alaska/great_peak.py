"""great-peak: Midnight Alpenglow, the last of Alaska. Midnight in high summer: the sun has slipped behind the tundra, and
only the highest mountain of all still has its light. The massif fills the panel from side to side, two summits
joined by a high saddle, long ridges and hanging glaciers, rose and coral and gold above and blue and violet below, over
foothills no higher than its toes. A still pond holds all of it upside down.

The story, once a loop. The pond is a mirror. The glow climbs the snow until the highest ridge is gold. A loon swims in
from the left, its wake opening behind it in a long thin V that crosses the reflection and bends it into slow bands.
Half way over it stops, lifts its head and calls, and one ring spreads from its breast. It dips its bill, swims on and
is gone behind the mossy point. The glow eases back, the bands settle, and the mirror is whole as the loop joins.

The mountain is our own, drawn from its shape and its light alone: a skyline, ridges that run down from it, and between
each two ridges a gully. Right of a ridge the snow is in blue shade as far as the gully, and left of the next one it is in
the light. The rows are those of the art version; the face draws the same mountain in three fifths of the height, so
that it stands broad below the date.

How it is kept calm. Everything changes on even frames only, but for the loon's head as its call ends. The pond is one
exact reflection of what stands above it; where the wake has been, each two rows slide by whole pixels in one slow wave, a
little drawn out along the water.
The glow takes seventeen frames to come and as long to go."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'great-peak'
META = {"title": "Midnight Alpenglow", "category": "nature",
        "description": "At midnight the sun paints a vast mountain rose and gold above a tundra pond, and a loon's wake "
                       "crosses the reflection. #alaska #mountains #pixelart"}

ak.register_ramps({name: ak.make_ramp(keys) for name, keys in {
    'ak_peak_glow': ['#51488A', '#8C5894', '#D06C8C', '#F48C7C', '#FFB878', '#FFDC94', '#FFF4CC'],
    'ak_peak_shade': ['#302E68', '#494A8E', '#6A68AE', '#9688C6', '#C6ACD4'],
    'ak_peak_moss': ['#121C30', '#1E3A38', '#3E5E3C', '#7E8644', '#D8B860'],
    'ak_peak_russet': ['#24182E', '#54283A', '#92443A', '#CC7848', '#F8BC78'],
}.items()})

SHORE = {True: 31, False: 44}       # the last row of land on the far shore
TOP = {True: 3, False: 28}          # the row of the highest summit
SKY = {True: [(0, '#262C62'), (6, '#3C3870'), (10, '#64447E'), (14, '#A8607F'), (18, '#F49A86'), (22, '#FFC090'),
              (63, '#FFC890')],
       False: [(0, '#272D62'), (12, '#3A376F'), (25, '#5A4079'), (31, '#93557F'), (37, '#E88C80'), (42, '#FFC08C'),
               (63, '#FFC890')]}


def level(y, art):
    """A panel row as a row of the art version's mountain: 3 at the highest summit, 31 at the shore."""
    return y if art else 3 + (y - TOP[False]) * 28 / (SHORE[False] - TOP[False])


# ---- the mountain, in the art version's rows

SKYLINE = [(-4, 21), (3, 19), (8, 16), (12, 14.6), (16, 11), (20, 7.6), (23, 4.4), (26, 3), (29, 3.4), (32, 6),
           (35, 7.4), (38, 7), (41, 5), (43, 5.2), (46, 8), (50, 10), (54, 13), (58, 14.4), (63, 18), (68, 20)]
# each ridge, (column, row) down from the skyline or from where it leaves the snow, and the share of the snow between it
# and the next that lies in its shade
RIDGES = [([(-3, 20), (-9, 28), (-9, 32)], 0.5),
          ([(8, 16), (5, 21), (0, 26), (-3, 32)], 0.4),
          ([(16, 11), (12, 16), (10, 21), (5, 27), (4, 32)], 0.36),
          ([(22, 5.4), (20, 10), (20, 14), (15, 20), (14, 25), (10, 32)], 0.26),
          ([(23, 17), (21, 22), (19, 27), (17, 32)], 0.34),
          ([(27, 3), (29, 7), (27, 12), (28, 17), (25, 22), (25, 27), (23, 32)], 0.58),
          ([(35, 13), (37, 18), (35, 23), (36, 28), (35, 32)], 0.36),
          ([(42, 5), (43, 9), (46, 14), (45, 19), (49, 25), (49, 32)], 0.52),
          ([(52, 18), (54, 23), (56, 28), (57, 32)], 0.42),
          ([(54, 13), (57, 17), (59, 22), (63, 28), (65, 32)], 0.5),
          ([(63, 18), (68, 24), (72, 32)], 0.6)]
# hanging glaciers: the middle of each, [(x, row, half width)], down to the cliff where it breaks off
GLACIERS = [[(36, 7.5, 1.6), (38, 11, 1.5), (40, 15, 1.7), (40, 19, 1.9), (42, 23, 1.6)],
            [(31, 9, 0.6), (32, 12, 1.4), (31, 15.5, 1.6)],
            [(15, 14, 0.5), (14, 17, 1.3), (13, 20, 1.3)],
            [(51, 12, 0.6), (51, 15, 1.1), (50, 17, 1.0)]]


def along(pts, at, by=0, get=1):
    """The value `get` of a line of points where its value `by` is `at`; None outside it."""
    for a, b in zip(pts, pts[1:]):
        if a[by] <= at <= b[by]:
            return a[get] + (b[get] - a[get]) * (at - a[by]) / (b[by] - a[by])
    return None


def massif(art, glow):
    """The mountain with the light at `glow`, 0 rose to 1 gold."""
    out, shore = {}, SHORE[art]
    for x in range(N):
        sky = along(SKYLINE, x) + 0.9 * (vnoise(x, 1, 1.6, 5) - 0.5) * (abs(x - 27) > 3)
        first = None
        for y in range(TOP[art], shore + 1):
            v = level(y, art)
            if v < sky - (0.5 if art else 0.9):
                continue
            first = y if first is None else first
            edges = []
            for i, (r, share) in enumerate(RIDGES):
                if v >= r[0][1] - 1:
                    e = along(r, min(32, max(v, r[0][1])), 1, 0) + 1.5 * (vnoise(v, i * 7, 3.0, 3) - 0.5)
                    edges.append((e, i, share, r[0][1]))
            left = max((e for e in edges if e[0] < x), default=None)
            right = min((e for e in edges if e[0] >= x), default=None)
            part, lit = 0.0, left is None
            if left:
                wide = (right[0] if right else left[0] + 12) - left[0]
                part = (x - left[0]) / max(1.0, wide)
                lit = part > left[2] + 0.22 * (vnoise(v, left[1] * 5, 3.0, 11) - 0.5) and right is not None
            lean = 0.9 if lit else -0.6
            rib = vnoise(x + lean * v, v * 0.3, (1.5, 1.6), 7)
            if lit:
                s = 7.0 - 0.19 * (v - 3) + 2.4 * (rib - 0.5) + 2.6 * glow * max(0, 1 - (v - 3) / 20)
                if right and right[0] - x < 1.1:
                    s += 1.1                                    # the snow along a ridge is the brightest
                c = tone('ak_peak_glow', s)
                if rib < 0.2 and 8 < v and x - sky > 2:
                    c = mix(c, tone('ak_peak_shade', 5.5), 0.6)         # a furrow in the snow
            else:
                s = 5.6 - 0.08 * (v - 3) + 3.2 * (rib - 0.5)
                if left and x - left[0] < 1.3 and v > 7 and vnoise(v, left[1], 2.0, 21) > 0.4:
                    s = min(s, 2.4)                             # bare rock under a ridge
                if y == first:
                    s += 2.2                                    # the sky's light on the crest
                c = tone('ak_peak_shade', s)
            for g in GLACIERS:
                mid, half = along(g, v, 1, 0), along(g, v, 1, 2)
                if mid is not None and abs(x - mid) <= half:
                    last = g[-1][1] - v < (1.2 if art else 1.8)
                    c = tone('ak_peak_shade', 3.2 if last else 8.4 + 1.4 * (x < mid) - 0.5 * (y % 3 == 0))
            out[(x, y)] = mix(c, '#75649F', 0.45 * max(0, (v - 19) / 11))      # the air at its feet
    return out


# low dark hills: (column of the top, rows high, rows down for each column out)
HILLS = [(3, 5.6, 0.3), (14, 3.4, 0.22), (25, 4.4, 0.26), (38, 3.0, 0.2), (49, 4.6, 0.3), (61, 6.0, 0.34)]


def foothills(art):
    """Low dark hills, and before them the tundra of the far shore with a few spruces no higher than a pixel or two:
    they give the mountain its size."""
    out, shore, size = {}, SHORE[art], 1 if art else 0.72
    for x in range(N):
        tall, own = max((h - abs(x - c) * s, -c) for c, h, s in HILLS)
        tall = round(size * (tall + 0.9 * (vnoise(x, 3, 1.8, 32) - 0.4)))
        for j in range(tall + 1):
            sun = x < -own and j > tall - 2
            out[(x, shore - j)] = mix('#2E2C58', '#8A5078', (0.5 if sun else 0.12) * (0.4 + 0.6 * j / max(1, tall)))
        near = round(0.7 + 1.5 * vnoise(x, 4, 9, 35))
        near += (2 if noise(x, 1, 77) > 0.9 else 1) * (noise(x // 3, 2, 78) > 0.45 and noise(x, 3, 79) > 0.45)
        for j in range(near + 1):
            out[(x, shore - j)] = tone('ak_peak_moss', 1.0 + 1.2 * vnoise(x, j, (3, 1.2), 38))
        if vnoise(x, 0, 3.4, 40) > 0.5:
            out[(x, shore)] = tone('ak_peak_russet', 2.4 + 2.6 * vnoise(x, 0, 2.5, 41))
    return out


# ---- the near banks

def bank_top(x, art):
    """The top row of the moss in column x: a corner on the left, a point that runs out from the right."""
    left = (55 if art else 58) + (x / 13) ** 2 * 7 if x < 15 else 99
    right = (45 if art else 51) + ((63 - x) / 12.5) ** 2 * (16 if art else 11) if x > 48 else 99
    return round(min(left, right) + 1.1 * (vnoise(x, 1, 2.3, 51) - 0.5))


# cotton grass: (column, height, lean, which tuft) of each stem, its foot on the moss; the tufts all hang one way
TUFTS = [{(0, 0): '#FFF0DC', (1, 0): '#FFE0C8', (0, -1): '#FFF8E8', (1, 1): '#D8A4B8'},
         {(0, 0): '#FFF0DC', (1, 0): '#F8D0C0', (0, -1): '#FFF8E8', (1, -1): '#FFE8D0', (1, 1): '#CC98B4'},
         {(0, 0): '#FFE8D4', (1, 0): '#E0ACB8', (0, -1): '#FFF4E0'}]
COTTON = [(1, 3, 0, 0), (5, 4, 0, 1), (8, 3, 1, 2), (12, 4, 0, 0),
          (51, 4, 0, 0), (54, 4, 0, 2), (60, 5, 0, 0), (62, 8, 0, 1)]


def banks(f, art):
    for x in range(N):
        top = bank_top(x, art)
        for y in range(top, N):
            d = y - top
            red = vnoise(x, y * 1.6, 3.4, 55)
            s = (6.4 if d == 0 else 4.4 if d == 1 else 2.9) + 1.8 * (vnoise(x, y, (2.4, 1.4), 57) - 0.5) - 0.1 * d
            f[(x, y)] = tone('ak_peak_russet' if red > 0.6 else 'ak_peak_moss', s)
        for i in range(round(2.6 * noise(x, 5, 61) - 0.6) if top < N else 0):             # short blades of sedge
            f[(x, top - 1 - i)] = tone('ak_peak_moss', 4.2 + 1.6 * i)
    for x, h, lean, kind in COTTON:
        foot = bank_top(x, art)
        if foot >= N:
            continue
        for i in range(h):
            f[(x + (lean if i > h * 0.6 else 0), foot - i)] = tone('ak_peak_moss', 3.6 + 2.4 * i / h)
        for (i, j), c in TUFTS[kind].items():
            if 0 <= x + lean + i < N:
                f[(x + lean + i, foot - h + j)] = c


# ---- the story's times

CALL, LOWER = 22, 27                # the call lasts five frames
RUN = {True: 50, False: 56}         # the row of the loon's waterline


def glow_at(k):
    return ak.ease((k - 4) / 17) * (1 - ak.ease((k - 29) / 17))


def loon_x(k):
    """The loon's left column at even frame k: it slows to a stop half way, waits, and swims on."""
    speed = {18: 4, 20: 2, 22: 0, 24: 0, 26: 0, 28: 0, 30: 2, 32: 3, 34: 4}
    return -11 + sum(speed.get(t, 5) for t in range(4, k + 1, 2))


GONE = 40                           # the frame at which the mossy point has hidden it
LOON = {'k': '#10142C', 'K': '#2A3452', 'w': '#F6EEE8', 'W': '#C4BCD0', 'v': '#9890B8', 'r': '#B82C40', 'b': '#10142C'}
SWIM = ["......kk...",
        ".....kkrk..",
        ".....kkkkbb",
        ".....wkw...",
        "..kWkWkkw..",
        "KkWkWkWkww.",
        ".kkkkkkkkv."]
CALLS = [".........b.",
         "......kkb.b",
         ".....krkkb.",
         ".....kkkk..",
         ".....kkk...",
         ".....wkw...",
         "..kWkWkkw..",
         "KkWkWkWkww.",
         ".kkkkkkkkv."]
DIPS = [".......kk..",
        ".....wkkrk.",
        "..kWkWwkkkk",
        "KkWkWkWkwkb",
        ".kkkkkkkkvb"]


def loon(f, worth, k, art):
    x = loon_x(ak.even(k))
    if not 4 <= k < GONE:
        return
    rows = CALLS if CALL <= k < LOWER else DIPS if 28 <= k < 30 else SWIM
    top = RUN[art] - len(rows) + 1
    wet = lambda a, b: b < bank_top(a, art) if 0 <= a < N else False     # noqa: E731
    for j, row in enumerate(reversed(SWIM)):                             # its own reflection, short and dark
        for i, ch in enumerate(row):
            p = (x + i, RUN[art] + 1 + j)
            if ch != '.' and p in f and j < 4 and wet(*p):
                f[p] = mix(f[p], '#1E2450', 0.6 - 0.13 * j)
    ak.place(f, worth, rows, LOON, x, top, eyes='r', head='kbw', where=wet)


# ---- the pond

_LAND, _GLOW = {}, {}
NEAR, FAR = 0.36, 0.2               # rows a frame that the two arms of the wake spread, towards us and away


def passing():
    """For each column, the frame at which the loon's breast went by."""
    went = [(k, loon_x(k) + 8) for k in range(4, 48, 2)]
    out = {}
    for x in range(N):
        a = [(p, q) for p, q in zip(went, went[1:]) if p[1] <= x <= q[1] and q[1] > p[1]]
        out[x] = a[0][0][0] + 2 * (x - a[0][0][1]) / (a[0][1][1] - a[0][0][1]) if a else 4
    return out


PASS = passing()


def wake(x, y, k, art):
    """(how broken the water is, 0..1; the wake's crest, -1..1)."""
    ago, out = k - PASS[x], y - RUN[art]
    if k < 4 or ago < 0:
        return 0.0, 0.0
    rest = 1 - ak.ease((k - 33) / 14)
    inside = 0.3 + (NEAR if out > 0 else FAR) * ago - abs(out)       # rows inside the arm
    crest = max(0.0, min(1.0, 1.35 - abs(inside) / 0.8)) - 0.8 * max(0.0, 1 - abs(inside - 1.7) / 1.0)
    return ak.ease(inside / 3.5) * rest, crest * rest * max(0.3, 1 - ago / 34)


def ring(x, y, k, art):
    """The one ring of the call, -1..1."""
    t = k - CALL
    if not 0 <= t < 14:
        return 0.0
    r = math.hypot(x - loon_x(CALL) - 8, (y - RUN[art]) * 2.7)
    off = r - (4 + 1.2 * t)
    return (max(0.0, 1 - abs(off) / 1.5) - 0.6 * max(0.0, 1 - abs(off + 3) / 1.6)) * (1 - t / 14)


def land(art, g):
    """All that stands above the water, with the light at step g of 16."""
    if (art, g) not in _LAND:
        f = ak.ground(SKY[art])
        ak.lay(f, massif(art, g / 16), foothills(art))
        _LAND[(art, g)] = f
    return _LAND[(art, g)]


def mirror(f, x, y, art):
    """The still pond at a pixel: what stands above it, a little deeper and bluer towards us."""
    j = y - SHORE[art]
    r, g, b = ak.rgb(f[(min(N - 1, max(0, x)), max(0, SHORE[art] + 1 - j))])
    deep = j / (N - SHORE[art])
    c = ak.hexc((round(r * (0.95 - 0.1 * deep)), round(g * (0.88 - 0.12 * deep)), round(b * (0.96 - 0.04 * deep))))
    return mix(c, '#E8A09C', 0.26) if j == 1 else mix(c, '#4A4494', 0.04 + 0.08 * deep)


def pond(f, k, art):
    above = dict(f)
    flat = {(x, y): mirror(above, x, y, art) for y in range(SHORE[art] + 1, N) for x in range(N)}

    def band(x, y):
        """The reflection drawn out along the water: three pixels of the two rows that slide together."""
        row = max(SHORE[art] + 1, y // 2 * 2)
        near = [ak.rgb(flat[(min(N - 1, max(0, x + i)), min(N - 1, r))]) for i in range(-1, 2) for r in (row, row + 1)]
        return ak.hexc(tuple(round(sum(c[i] for c in near) / len(near)) for i in range(3)))
    for (x, y), c in flat.items():
        broken, crest = wake(x, y, k, art)
        if broken > 0.04:
            turn = 2 * math.pi * ((y // 2) / 3 - k / 24)
            dx = round(4 * broken * math.sin(turn))
            c = mix(flat[(min(N - 1, max(0, x + dx)), y)], band(x + dx, y), min(1.0, 1.5 * broken))
            c = mix(c, '#FFC0AC' if math.sin(turn + 1) > 0 else '#302E78', 0.26 * broken * abs(math.sin(turn + 1)))
        light = max(-1.0, min(1.0, crest + ring(x, y, k, art)))
        if abs(light) > 0.04:
            c = mix(c, '#FFE6D4' if light > 0 else '#2A2C68', (0.7 if light > 0 else 0.5) * abs(light))
        f[(x, y)] = c


def frame(k, art):
    worth, pose = {}, ak.even(k)
    f = dict(land(art, round(16 * glow_at(pose))))
    pond(f, pose, art)
    for x, y, a in ((57, 4, 0.5), (6, 7, 0.36)):                 # the first two stars, too faint for the water
        f[(x, y)] = mix(f[(x, y)], '#FFF0E0', a)
    loon(f, worth, k, art)
    banks(f, art)
    return f, worth


KEYS = [0, 10, 16, 24, 28, 34, 40, 46]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='light')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
