"""synthwave-drive: Synthwave Drive, Music I: Late Night Radio's synthwave night.

A convertible of our own, seen from behind, drives a neon grid highway toward a big
striped sun sinking at the horizon. The sky runs from the night's plum at the top, where
the clock sits on the series' calm sky with a few dim stars in the corners beside it,
through violet and magenta to a hot pink at the horizon; three dark gaps band the sun's
lower half. Wireframe mountains in cyan neon stand either side of it, and palms line the
road, near-black silhouettes lit pink along their tops by the sunset. The highway is a
magenta grid with cyan edges and white lane dashes, and the whole of it runs toward the
viewer.

The car is a generic 80s convertible: a long flat trunk, two wide tail lights glowing red,
a chrome bumper, the folded top under its cover, and two people in it seen from behind, the
driver at the left and a passenger whose long hair and gold scarf stream out in the wind.

The loop: the grid's lines and the lane dashes run toward the viewer and the palms pass on
both sides, all moving exactly one palm's spacing a loop, so frame 15 runs into frame 0;
the tail lights breathe once a loop and one slow ripple runs down the scarf. The palms are
anti-aliased and blurred by their speed, so the nearest glide out past the panel's edges
instead of flickering: no pixel changes faster than twice a second. The art version fills
the sky over the sun: more stars, twinkling slowly, three long thin clouds lit pink from
below, and a shooting star once a loop (frames 5 to 9).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'synthwave-drive'
FRAMES = 16
SPEED = 150          # a frame is a sixteenth note at the tune's 100 bpm: the loop is one bar
META = {"title": "Synthwave Drive", "category": "creative",
        "description": "A convertible drives a neon grid highway toward a striped sunset sun, past palms "
                       "and wireframe mountains. #synthwave #retrowave #pixelart"}

# ---- the view: a camera low over the road, looking at the vanishing point

VX, VY = 31.5, 39.5          # the vanishing point: the horizon is between rows 39 and 40
LANE = 1.25                  # the car's lane lines run out LANE px a row below the horizon
EDGE = 3 * LANE              # the road's edges (three lanes)
PALM_AT = 4.6                # the palms stand out this far
PALM_H = 2.4                 # and are this tall, px a row below the horizon
GRID_X = LANE / 3            # the grid's lines running away, between the lanes
LINES = 1                    # grid lines that pass a pixel each loop
TRAVEL = 0.05                # how far the world moves a loop, in 1/depth: one palm's spacing
GAP = TRAVEL / LINES         # the grid's line spacing, in 1/depth
DASHES = 1                   # lane dashes a loop


# ---- the sky and the sun

SUN_R = 14.0
SUN = [(0.0, '#FFF2A8'), (0.22, '#FFD85C'), (0.45, '#FFA844'), (0.7, '#FF6C52'), (1.0, '#FF3C86')]
# rows of the sun left open, widening toward its foot
SUN_GAPS = {30, 33, 35}


def sun(v):
    """The big sun sinking at the horizon, pale gold at its crown to hot pink at its foot,
    banded by gaps that open wider toward the horizon, with a warm glow round it."""
    for y in range(int(VY - SUN_R) - 7, int(VY) + 1):
        for x in range(N):
            d = math.hypot(x - VX, y - VY)
            p = v.back.get(x, y)
            if p is None:
                continue
            if d <= SUN_R and y not in SUN_GAPS:
                t = (y - (VY - SUN_R)) / SUN_R
                v.back.put(x, y, C(mk.stops_colour([(s * 100, c) for s, c in SUN], t * 100)))
            elif d <= SUN_R + 8 and y >= 25:
                g = 0.5 * (1 - (d - SUN_R) / 8) ** 1.6 if d > SUN_R else 0.22
                g *= smoothstep((y - 24) / 5.0)
                v.back.put(x, y, C(mix(p[1], '#FF4E8C', g)))


# ---- the mountains: wireframe, cyan neon on their ridges

LEFT = [(-2, 22), (4, 19), (9, 28), (14, 26), (19, 33), (25, 39.5)]
RIGHT = [(38, 39.5), (44, 32), (48, 27), (53, 30), (59, 18), (66, 24)]
INNER_L = [((4, 19), (0, 39.5)), ((4, 19), (11, 39.5)), ((14, 26), (11, 39.5)), ((14, 26), (19, 39.5)),
           ((9, 28), (5, 39.5))]
INNER_R = [((59, 18), (63, 39.5)), ((59, 18), (53, 39.5)), ((48, 27), (53, 39.5)), ((48, 27), (45, 39.5)),
           ((53, 30), (58, 39.5))]


def ridge_y(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
    return None


def line_px(a, b):
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    return {(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))) for i in range(n + 1)}


def mountains(v):
    """Two ranges either side of the sun: dark violet faces, a wireframe of dim violet lines
    down them, and cyan neon along their ridges with a softer glow under it."""
    for pts, inner in ((LEFT, INNER_L), (RIGHT, INNER_R)):
        tops = {}
        for x in range(N):
            t = ridge_y(pts, x)
            if t is None:
                continue
            tops[x] = t
            for y in range(int(math.ceil(t)), int(VY) + 1):
                h = (y - t) / max(1.0, VY - t)
                mk.put(v, x, y, C(mix('#2E1C66', '#8A3088', smoothstep(h) ** 1.3)))
        for a, b in inner:
            for (x, y) in line_px(a, b):
                if x in tops and y > tops[x] + 1.2 and y <= VY:
                    mk.put(v, x, y, C(mix('#6656D8', '#B04CA8', (y - tops[x]) / max(1, VY - tops[x]))))
        ridge = set()
        for a, b in zip(pts, pts[1:]):
            ridge |= {(x, y) for (x, y) in line_px(a, b) if 0 <= x < N and y <= VY}
        for (x, y) in ridge:
            if (x, y + 1) not in ridge and y + 1 <= VY:
                mk.put(v, x, y + 1, C('#2A6ED0'))
        for (x, y) in ridge:
            mk.put(v, x, y, C('#58ECFF'))


# ---- the grid highway

PLAIN, PLAIN_FAR = '#12061F', '#3A0C44'      # the ground between the lines, near and at the horizon
ROAD, ROAD_FAR = '#0C0619', '#300C40'
GRIDLINE = '#FF38BE'
HORIZON = '#FFB0D8'
EDGE_C = '#46E8FF'
DASH_C = '#FFF0F6'


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def across(d0, d1, period, shift, thick, duty=None):
    """How much of a row (depths d0..d1 below the horizon) lines across the ground cover:
    lines every `period` in 1/depth, moved toward the viewer by `shift` of a period, each
    `thick` of a period thick (at least a pixel), or dashes `duty` of a period long."""
    cov = 0.0
    j = 1
    while j < 600:
        w = period * (j - shift)
        j += 1
        if w <= 0:
            continue
        if duty is None:
            yc = 1.0 / w
            if yc < d0 - 4:
                break
            hw = max(0.5, 0.5 * thick * period / (w * w))
            cov += overlap(yc - hw, yc + hw, d0, d1) / min(1.0, 2 * hw)
        else:
            a, b = 1.0 / (w + period * duty), 1.0 / w
            if b < d0:
                break
            cov += overlap(a, b, d0, d1)
    return min(1.0, cov)


def run(slope, d0, d1, x, hw):
    """How much of pixel x a line running away from the vanishing point (`slope` px across a
    row below the horizon) covers in the row between depths d0 and d1: its whole run across
    the row, hw px either side, so a steep line is unbroken."""
    a, b = sorted((VX + slope * max(0.0, d0), VX + slope * d1))
    return overlap(a - hw, b + hw, x - 0.5, x + 0.5) / min(1.0, b - a + 2 * hw)


def ground(k):
    """The grid highway in frame k: {(x, y): colour} for every row under the horizon."""
    o = (LINES * k / FRAMES) % 1.0
    od = (DASHES * k / FRAMES) % 1.0
    out = {}
    for y in range(int(VY + 0.5), N):
        d0, d1 = y - 0.5 - VY, y + 0.5 - VY
        dc = (d0 + d1) / 2
        haze = smoothstep(1 - dc / 8.0)
        # lines across: crisp where they are far enough apart, a soft glow where they crowd
        res = min(1.0, max(0.0, (dc * dc * GAP - 1.2) / 2.0))
        h = res * across(d0, d1, GAP, o, 0.06) + (1 - res) * 0.22 * smoothstep(1 - dc / 7.0)
        dash = across(d0, d1, TRAVEL / DASHES, od, 0, duty=0.5)
        for x in range(N):
            X = (x - VX) / max(0.25, dc)
            on_road = abs(X) <= EDGE
            base = mix(ROAD if on_road else PLAIN, ROAD_FAR if on_road else PLAIN_FAR, haze)
            # lines running away: the nearest one's run across this row
            g = round(X / GRID_X) * GRID_X
            vline = run(g, d0, d1, x, max(0.5, 0.035 * dc))
            vline *= min(1.0, max(0.0, (GRID_X * dc - 1.0) / 2.0))
            inten = 1 - (1 - h) * (1 - 0.8 * vline)
            c = mix(base, GRIDLINE, (0.62 if on_road else 0.85) * inten)
            for lx, col, dashed in ((-EDGE, EDGE_C, False), (EDGE, EDGE_C, False),
                                    (-LANE, DASH_C, True), (LANE, DASH_C, True)):
                cov = run(lx, d0, d1, x, max(0.5, 0.05 * dc))
                if cov > 0:
                    c = mix(c, col, min(1.0, cov * (dash if dashed else 0.75)))
            if y == int(VY + 0.5):
                c = mix(c, HORIZON, 0.55)
            out[(x, y)] = c
    return out


# ---- the palms

PALM_NEAR, PALM_FAR = '#06020A', '#2A0C3A'     # a palm's silhouette, near and in the haze
PALM_EDGE = '#F04C9E'                          # the sunset behind it, along its edges toward the sun


def palm_place(side, i, t):
    """Where the i-th palm on a side stands at time t (in frames): its depth below the horizon
    and the foot of its trunk, or None when it is too far or past the panel."""
    off = 0.5 if side < 0 else 0.0
    w = TRAVEL * (i + off + 1 - t / FRAMES)
    if w <= 0:
        return None
    d = 1.0 / w
    if d < 2.6 or d > 16:
        return None
    x0 = VX + side * PALM_AT * d
    if x0 - 0.6 * PALM_H * d > N + 2 or x0 + 0.6 * PALM_H * d < -3:
        return None
    return d, x0, VY + d


def palm_coverage(k):
    """Every palm's coverage in frame k, anti-aliased and blurred by its motion: the faster
    a palm moves, the longer it is blurred, far ones crisp and the nearest over three frames.
    {(x, y): [coverage, haze x coverage, lit edge x coverage]}."""
    acc = {}
    for side in (-1, 1):
        jit = 4 if side > 0 else 7
        for i in range(-1, 16):
            here = palm_place(side, i, k)
            if here is None and palm_place(side, i, k + 0.5) is None and palm_place(side, i, k - 0.5) is None:
                continue
            d = here[0] if here else 16
            speed = PALM_AT * d * d * TRAVEL / FRAMES          # px a frame across the panel
            spread = min(1.5, max(0.375, 1.6 * speed))
            count = max(4, int(round(spread * 10)))
            moments = [k + spread * (2 * j / (count - 1) - 1) for j in range(count)]
            for t in moments:
                pl = palm_place(side, i, t)
                if pl is None:
                    continue
                dd, x0, y0 = pl
                haze = smoothstep(1 - (dd - 2.6) / 5.0)
                cov = mk.palm(x0, y0, PALM_H * dd, lean=side * 0.14, jitter=random.Random(jit))
                for (x, y), c in cov.items():
                    lit = max(0.0, c - cov.get((x, y - 1), 0.0))     # its top edge, toward the sun
                    a = acc.setdefault((x, y), [0.0, 0.0, 0.0])
                    a[0] += c / len(moments)
                    a[1] += haze * c / len(moments)
                    a[2] += lit * (1 - haze) / len(moments)
    return acc


def palms(v, hidden, grounds):
    """The palms either side of the road, every frame: almost black, the sunset glowing pink
    along their tops, far ones fading into the haze, mixed over what is under them (grounds:
    the grid in each frame). Each pixel's coverage is smoothed over its neighbouring frames
    (a quarter, a half, a quarter), so where crowns cross at the panel's edges nothing
    flickers, while a slow far palm is unchanged."""
    raw = [palm_coverage(k) for k in range(FRAMES)]
    keys = set().union(*raw)
    zero = [0.0, 0.0, 0.0]
    out = []
    for k in range(FRAMES):
        f = {}
        for (x, y) in keys:
            if not (0 <= x < N and 0 <= y < N) or (x, y) in hidden:
                continue
            if not v.art and near_calm(x, y):
                continue
            a, b, c3 = (raw[(k + j) % FRAMES].get((x, y), zero) for j in (-1, 0, 1))
            c, hz, lit = (0.25 * a[i] + 0.5 * b[i] + 0.25 * c3[i] for i in range(3))
            if c < 0.1:
                continue
            haze = hz / c
            under = grounds[k].get((x, y)) or mk.under(v, x, y)
            body = mix(PALM_NEAR, PALM_FAR, 0.7 * haze)
            col = mix(body, PALM_EDGE, min(0.45, 0.5 * lit / c))
            f[(x, y)] = mix(under, col, min(1.0, c * 1.5))
        out.append(f)
    return out


# ---- the car: a generic 80s convertible from behind, 30 px wide

mk.register_ramps({
    # its paint: a deep teal that the sunset warms along every edge facing it
    'teal_paint': ['#061416', '#0A1E22', '#0E2A30', '#13363E', '#19444E', '#20545E', '#286670', '#327A84',
                   '#3E9098', '#4EA8AE', '#64C2C4'],
})

CAR_X, CAR_Y = 17, 37
CAR = [
    # 0    5    10   15   20   25
    "........ea..........ae........",   # 37 the backs of their heads, lit at the edge toward the sun
    ".......hhha........ahhh.......",   # 38
    ".......hhhh........hhhhh......",   # 39 her hair is long and blows out to the right
    "....wwwhhhhwwwwwwwwhhhhhhw....",   # 40 the windscreen's top rail, beyond them
    "...w....hh..........hhhh.w....",   # 41 their necks
    "..w.sSSSSSSsiiiiiisSSSSSSs.w..",   # 42 the seat backs' lit tops, the dash dark between
    ".rrrssssssssiiiiiissssssssrrr.",   # 43 the tops of the rear wings catch the sunset
    "rQQQbbbbbbbbbbbbbbbbbbbbbbQQQr",   # 44 the folded top under its cover
    "QPPPPPPPPPPPPPPPPPPPPPPPPPPPPQ",   # 45 the trunk lid, lit by the sky
    "QPPPPPPPPPPPPPPPPPPPPPPPPPPPPQ",   # 46
    "qggggggggggggggggggggggggggggq",   # 47 the crease where the lid turns down
    "qppppppppppppppppppppppppppppq",   # 48
    "qmllllllmppppppppppppmllllllmq",   # 49 the tail lights
    "qmLLLLLLmpppnnnnnnpppmLLLLLLmq",   # 50 and a plain plate between them
    "qmllllllmpppnnnnnnpppmllllllmq",   # 51
    "qqqqqqqqqqqqqqqqqqqqqqqqqqqqqq",   # 52
    "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCC",   # 53 the bumper
    "kcccccccccccccccccccccccccccck",   # 54
    ".uttttuxxuuuuuuuuuuuuuuuttttu.",   # 55 under it, the tyres and the exhaust's tip
    "..tttt..................tttt..",   # 56
    "..tttt..................tttt..",   # 57
]
CAR_LEGEND = {
    'h': C('#160717'), 'a': C('#F07C96'), 'e': C('#7A2A52'),
    'w': C('#A898CC'),
    's': M('leather', 1.6, 0.5), 'S': M('leather', 4.0, 0.6), 'i': C('#0C0610'),
    'b': M('vinyl', 2.0, 0.5),
    'r': C('#FFB4A6'),
    'Q': M('teal_paint', 3.6, 0.6), 'P': M('teal_paint', 5.0, 0.6), 'g': C('#6CB2B6'),
    'p': M('teal_paint', 3.0, 0.9), 'q': M('teal_paint', 1.8, 0.9),
    'm': M('vinyl', 2.6, 0.6),
    'n': M('ivory', 4.6, 0.7),
    'C': M('chrome', 8.0, 0.9), 'c': M('chrome', 5.0, 0.9), 'k': M('chrome', 2.5, 0.9),
    'u': C('#08040C'), 't': M('vinyl', 1.5, 0.4), 'x': M('chrome', 4.5, 0.9),
}
TAIL = {'l': ('#8A0E22', '#E8203C'), 'L': ('#D02A40', '#FF8A84')}     # dim .. bright
TAIL_LEFT, TAIL_RIGHT = (CAR_X + 4.5, 50), (CAR_X + 24.5, 50)
assert all(len(r) == 30 for r in CAR)


def car(v):
    """Paint the car; returns the pixels it covers, which the road and palms pass behind."""
    cover = set()
    for j, row in enumerate(CAR):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            p = (CAR_X + i, CAR_Y + j)
            cover.add(p)
            if ch in CAR_LEGEND:
                v.base.put(*p, CAR_LEGEND[ch])
    # its shadow on the road, under the bumper
    for x in range(CAR_X + 1, CAR_X + 29):
        cover.add((x, CAR_Y + len(CAR)))
        v.base.put(x, CAR_Y + len(CAR), C('#07030C'))
    return cover


def tail_lights(v, levels):
    """The tail lights' own pixels each frame, breathing with levels (a `light` layer)."""
    out = []
    for k in range(FRAMES):
        f = {}
        for j, row in enumerate(CAR):
            for i, ch in enumerate(row):
                if ch in TAIL:
                    lo, hi = TAIL[ch]
                    f[(CAR_X + i, CAR_Y + j)] = mix(lo, hi, levels[k])
        out.append(f)
    return out


# ---- her scarf, streaming in the wind

SCARF_AT = (CAR_X + 25, 40)     # where it leaves her neck, at the right
SCARF = ('#FFD45C', '#D8902E')  # its top in the sunset, its underside


def scarf(n):
    """The passenger's scarf streaming out to the right: a ribbon eight pixels long that rises
    a little as it goes, with one slow ripple running down it each loop, wider at her neck and
    lifting most at its tip."""
    out = []
    x0, y0 = SCARF_AT
    for k in range(n):
        f = {}
        for i in range(8):
            amp = 0.2 + 0.55 * i / 8
            y = y0 - 0.3 * i + amp * math.sin(2 * math.pi * (i / 8.0 - k / n))
            p = (x0 + i, int(round(y)))
            f[p] = SCARF[0]
            if i < 3:
                f.setdefault((p[0], p[1] + 1), SCARF[1])
        out.append(f)
    return out


# ---- the sky over the sun: the first stars, and in the art version long clouds and a shooting star

FACE_STARS = [(3, 4), (8, 11), (2, 15), (57, 3), (61, 9), (56, 14)]      # the corners beside the clock
ART_STARS = [(16, 3), (27, 7), (40, 2), (48, 9), (21, 13), (35, 12), (45, 17), (13, 20), (52, 21),
             (31, 1), (24, 19)]
# long thin clouds lit from below by the sun: (x0, x1, row)
CLOUDS = [(2, 28, 8), (31, 63, 14), (9, 42, 21)]
METEOR = dict(start=5, head=(56, 3), velocity=(-4, 1.25), length=7, life=5)


def stars(v, pts):
    """Dim still stars in the sky (the art version's also twinkle, as a light layer in paint)."""
    for (x, y) in pts:
        v.back.put(x, y, C(mix(mk.stops_colour(mk.SKY_DUSK, y), '#D8CCFF', 0.55)))


def clouds(v):
    """Long thin clouds across the upper sky, violet on top and lit pink underneath, thinning
    to nothing at their ends."""
    for (x0, x1, y) in CLOUDS:
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            body = smoothstep(min(t, 1 - t) / 0.3)
            for dy, col, k in ((-1, '#3A1E62', 0.55), (0, '#6A2A78', 0.8), (1, '#C2457E', 0.75)):
                if dy == -1 and body < 0.7:
                    continue
                p = v.back.get(x, y + dy)
                if p:
                    v.back.put(x, y + dy, C(mix(p[1], col, k * body)))


# ---- the picture

def paint(v):
    mk.backdrop(v, mk.SKY_DUSK, y1=int(VY))
    if v.art:
        clouds(v)
    stars(v, FACE_STARS + (ART_STARS if v.art else []))
    sun(v)
    mountains(v)
    hidden = car(v)
    breath = mk.hum(FRAMES, depth=0.3, cycles=1, seed=2, speed_ms=SPEED)
    for (x, y) in (TAIL_LEFT, TAIL_RIGHT):
        mk.light(v, x, y, 9, 2.5, tint='red', tint_share=0.35, levels=breath, squash=1.6)
    frames = [ground(k) for k in range(FRAMES)]
    v.anim('ground', [{p: c for p, c in f.items() if p not in hidden} for f in frames], role='bg', lit=True)
    v.anim('palms', palms(v, hidden, frames), role='bg', lit=False)
    v.anim('tail', tail_lights(v, breath), role='light', lit=False)
    v.anim('scarf', scarf(FRAMES), lit=False)
    if v.art:
        twinkling = [p for p in ART_STARS if v.back.get(*p)]
        v.anim('stars', mk.twinkle(FRAMES, twinkling, seed=5, colours=('#FFFFFF', '#D8CCFF', '#8A78C0')),
               role='light', lit=False)
        v.anim('meteor', mk.meteor(FRAMES, **METEOR), lit=False)


if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
