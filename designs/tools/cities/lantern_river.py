"""lantern-river: Lantern River, Cities after Dark.

The old town of Hoi An in the evening, seen from low over the water. Silk lanterns hang on
lines across the river, large and near: round, teardrop and diamond, in coral, gold, jade,
violet and rose, each bowed over its bamboo ribs, lit from inside, with a lacquered cap and a
tassel. Behind them two rows of low ochre merchant houses run back along their quays under
mossy tiled roofs, dark timber shutters open on warm rooms, to a bend with trees under the
last violet of the dusk. The river lies dark and still between, holding the lanterns as long
broken strokes of their colours. A slim wooden rowing boat waits at the right hand quay, two
people stand talking on the left, and paper flowers with a candle each float by the banks.

The loop's small story (48 frames at 200 ms): the water is quiet; a folded paper boat with a
lit candle comes in at the bottom of the picture and drifts away up the river, a pixel at a
time and each place held, smaller as it goes, its warm light under it, until it is a point
of light at the bend and is gone round it. The gold lantern over the middle of the river,
dim till then, warms to its full glow as the boat passes below, and eases back after. The
lanterns lean a pixel aside and back once a loop, each at its own time, and the strokes on
the water shift a pixel, a few rows at a time. Candles burn steadily.

The face keeps the deep blue behind the clock and the date, a large lantern in each side
column, the line and its smaller lanterns below. The art version hangs three more large
lanterns on a second line across that sky.

No sign, character or shop name, no temple and no landmark: the houses are of the town's
kind, none of them a real one.

Helpers of this design's own: silk() (a silk lantern of any shape and size from its
profile), bank() (a row of houses running back along a quay), strokes() (a lantern's long
broken reflection), paper_boat() and candle_flower().
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import M, C, mix, put, noise  # noqa: E402

SLUG = 'lantern-river'
FRAMES = 48
SPEED = 200
META = {"title": "Lantern River", "category": "nature",
        "description": "Silk lanterns hang over the river in Hoi An's old town as a paper boat carries its candle "
                       "away between the yellow houses. #hoian #lanterns #pixelart"}

ck.register_ramps({
    'lr_ochre': ck.make_ramp(['#120B12', '#3A2420', '#8A5A28', '#D09A40', '#FFDC8A']),
    'lr_tile':  ck.make_ramp(['#08090C', '#1A1C22', '#3E3A38', '#74645A', '#B09A86']),
    'lr_moss':  ck.make_ramp(['#060A0A', '#141E1A', '#33442E', '#64743E', '#A0A860']),
})

# ---- the sky: the series' blue behind the clock, then violet to a last rose at the bend

SKY = ck.SKY_TOP + [(31, '#23306C'), (36, '#443C7E'), (40, '#70488A'), (44, '#A8627E'), (63, '#A8627E')]

# ---- silk lanterns

# Lit silk, hot middle .. darkest edge.
SILK = {
    'coral':  ['#FFEDBE', '#FFC482', '#FF8E58', '#F25C40', '#CC3A34', '#8E2430', '#541626'],
    'gold':   ['#FFF9D4', '#FFE48C', '#FFC44A', '#F29C2C', '#C66E20', '#86461C', '#4C2618'],
    'jade':   ['#F4FFD2', '#C0F2A2', '#72D68C', '#36AE7C', '#1E8068', '#145450', '#0C3038'],
    'violet': ['#FFE8F2', '#E4B8FA', '#B886F0', '#8C5AD6', '#643AAA', '#402474', '#241646'],
    'rose':   ['#FFECDE', '#FFBCC4', '#FF80A8', '#EA4E88', '#B6306A', '#78204E', '#421434'],
}
SILK_TINT = {'coral': '#6A2614', 'gold': '#664412', 'jade': '#12503A', 'violet': '#3C2070', 'rose': '#641C3C'}

# Each shape's half width down its body, 0 at the top .. 1 at the bottom, as a share of its widest.
SHAPES = {
    'round':   lambda t: math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2 * 0.86)),
    'drop':    lambda t: 0.3 + 0.7 * math.sin(math.pi / 2 * min(1.0, t / 0.66)) ** 1.5 if t < 0.66
               else math.sqrt(max(0.0, 1 - ((t - 0.66) / 0.4) ** 2 * 0.95)),
    'diamond': lambda t: 0.12 + 0.98 * (1 - abs(2 * t - 1)),
}


def silk(cx, top, shape, r, h, colour, cord=0, tassel=4, level=1.0):
    """A silk lantern as {(x, y): colour}: its cap at row `top`, `cord` px of cord above it, a
    body h rows tall and r px either side of column cx at its widest, ribs bowing with the
    shape, a foot and a tassel. level: how brightly it burns, 0 (its silk only just lit) .. 1."""
    pal = SILK[colour]
    out = {}

    def lit(c):
        if level >= 1:
            return c
        g = mix(pal[min(6, pal.index(c) + 3)] if c in pal else mix(c, pal[5], 0.6), '#2A1008', 0.16)
        return mix(g, c, level)

    for i in range(cord):
        out[(cx, top - 1 - i)] = ck.ramp_colour('wood', 4.0)
    cap = max(1, r // 3)
    for x in range(-cap, cap + 1):
        out[(cx + x, top)] = ck.ramp_colour('wood', 7.4 if x <= 0 else 5.2)
    ribs = (0.34, 0.7) if r >= 5 else (0.5,)
    f = SHAPES[shape]
    for j in range(h):
        t = (j + 0.5) / h
        w = max(cap, min(r, int(round(r * f(t)))))
        at = {int(round(s * u * w)) for u in ribs for s in (-1, 1)} if w > 1 else set()
        for x in range(-w, w + 1):
            d = math.hypot(x / (r + 0.6), (t - 0.56) * 1.6)         # from the candle's place
            st = 4.7 * d ** 1.3
            if x in at:
                st += 1.5 if r >= 5 else 0.95
            if abs(x) == w:
                st = max(st + 0.5, 3.6)
            if x == -w and t < 0.6:
                st -= 0.5
            out[(cx + x, top + 1 + j)] = lit(pal[max(0, min(6, int(st + 0.35)))])
    y = top + 1 + h
    for x in range(-cap, cap + 1):
        out[(cx + x, y)] = ck.ramp_colour('wood', 6.4 if x <= 0 else 4.4)
    if tassel:
        out[(cx, y + 1)] = lit(SILK['gold'][2])                      # its knot
        for i in range(1, tassel):
            wide = r >= 5 and i > 1
            for x in ((-1, 0, 1) if wide else (0,)):
                if wide and x == 0 and i == tassel - 1:
                    continue                                             # the fringe parts at its foot
                out[(cx + x, y + 1 + i)] = lit(pal[(3, 2, 4)[x + 1] if i < tassel - 1 else 4])
    return out


# (cx, cap row, shape, r, body rows, colour, cord, tassel, (frame it leans, frame it comes
# back, which way)); the story's lantern is the one named STORY
BIG = [
    (3, 3, 'round', 6, 11, 'coral', 3, 6, (6, 30, -1)),
    (60, 5, 'drop', 5, 13, 'gold', 5, 6, (18, 42, 1)),
]
ART = [
    (16, 7, 'drop', 5, 12, 'jade', 4, 5, (12, 37, -1)),
    (31, 4, 'round', 7, 12, 'rose', 0, 6, (21, 45, -1)),
    (47, 8, 'diamond', 5, 11, 'violet', 5, 5, (3, 27, 1)),
]
LINE = [
    (12, 29, 'drop', 3, 7, 'rose', 0, 4, (9, 34, 1)),
    (22, 31, 'diamond', 3, 7, 'violet', 0, 3, (15, 40, -1)),
    (33, 31, 'round', 4, 7, 'gold', 1, 4, (23, 46, 1)),
    (44, 31, 'round', 3, 6, 'jade', 0, 3, (2, 28, -1)),
    (53, 29, 'diamond', 3, 7, 'coral', 0, 4, (19, 43, 1)),
]
STORY = 33


def story_level(k):
    """How brightly the story's lantern burns in frame k."""
    if k < 24:
        return ck.smoothstep((k - 11) / 11.0)
    return 1 - ck.smoothstep((k - 33) / 11.0)


def lean(when, k):
    a, b, way = when
    return way if a <= k < b else 0


# ---- the houses, two rows running back along their quays

BEND = 45       # the water's first row, at the bend
# A bank: x at the near edge and at the far end; its ridge, eave, foot and quay rows at both.
LEFT = dict(x0=0, x1=25, ridge=(26, 37), eave=(32, 39), foot=(52, 45), quay=(55, 46), party=(11, 19), seed=3)
RIGHT = dict(x0=63, x1=41, ridge=(27, 37), eave=(33, 39), foot=(51, 45), quay=(54, 46), party=(51, 45), seed=8)


# What opens in each house's wall, upstairs and down, by pixels from its near edge: s a
# shutter, l a lit room, d a room with its lamp low, . the wall.
OPEN = [('..slls..sds', '.sllls..sls'),
        ('..sls.s.', '.slls...'),
        ('.sls.s.', '..lls..')]


def along(b, x, key):
    t = (x - b['x0']) / (b['x1'] - b['x0'])
    a, z = b[key]
    return a + (z - a) * t


def bank(v, b):
    """A row of low merchant houses along a quay, running back from the panel's edge: tiled
    roofs with moss on them, ochre walls, shuttered windows upstairs and open doors below."""
    s = 1 if b['x1'] > b['x0'] else -1
    for i in range(abs(b['x1'] - b['x0']) + 1):
        x = b['x0'] + s * i
        house = sum(1 for p in b['party'] if (x - p) * s >= 0)
        first = ([b['x0'] - s] + list(b['party']))[house]
        step = (0, 1, 0)[house]                                         # the roofs do not quite line up
        ridge, eave = (int(round(along(b, x, q))) + step for q in ('ridge', 'eave'))
        foot, quay = (int(round(along(b, x, q))) for q in ('foot', 'quay'))
        u = (x - first) * s
        for y in range(ridge, eave + 1):
            moss = noise(x // 2, y // 2 + 9 * house, b['seed']) > 0.56
            st = 3.0 + (1.0 if u % 2 else 0) - 0.2 * house
            if y == ridge:
                st = 5.2
            elif y == eave:
                st = 1.2
            put(v, x, y, M('lr_moss' if moss and y != eave else 'lr_tile', st, 0.8))
        tall = foot - eave
        mid = eave + int(round(tall * 0.48))
        up, down = OPEN[house]
        for y in range(eave + 1, foot + 1):
            st = 6.0 - 0.5 * house + 0.5 * (noise(x, y, b['seed'] + 1) - 0.5) - 0.05 * (y - eave)
            p = M('lr_ochre', st - (1.6 if y == eave + 1 else 0), 0.9)
            ch = (up if y < mid else down)[min(u, len(up) - 1)]
            inside = eave + 2 < y < mid - 1 if tall > 12 else eave + 1 < y < mid
            if u == 0:
                p = M('lr_ochre', 2.6, 0.6)
            elif y == mid:
                p = M('lr_tile', 5.0, 0.8)                              # a narrow tiled eave over the doors
            elif y == mid + 1:
                p = M('lr_ochre', 2.4, 0.6)                             # its shadow
            elif ch != '.' and (inside or y > mid + 1):
                p = {'s': M('wood', 2.0, 0.6), 'd': C(ck.WINDOW[5]),
                     'l': C(ck.WINDOW[2 if y > mid else 3])}[ch]
            put(v, x, y, p)
        for y in range(foot + 1, quay + 1):
            put(v, x, y, M('stone', 4.6 if y == foot + 1 else 2.2 - 0.3 * (y - foot), 0.9))


def bend(v):
    """The far end of the river: dark trees and a low roof or two, with a few small lights."""
    for x in range(24, 43):
        top = 40 + int(round(1.4 * math.sin(x * 0.9) + 1.0 * noise(x, 2, 5)))
        for y in range(top, BEND):
            put(v, x, y, C(mix(ck.ramp_colour('leaf', 2.6 if y == top else 1.4), '#3A2C58', 0.45)))
    for x, y in ((28, 43), (31, 44), (36, 43), (39, 44)):
        put(v, x, y, C(ck.WINDOW[3]))


def shore(x):
    """The water's first row in column x."""
    for b in (LEFT, RIGHT):
        if min(b['x0'], b['x1']) <= x <= max(b['x0'], b['x1']):
            return int(round(along(b, x, 'quay'))) + 1
    return BEND


# Two people talking on the left hand quay, in front of a plain wall.
PEOPLE = {(6, 46): '#2A1C20', (6, 47): '#C89070', (6, 48): '#E8E4DC', (6, 49): '#E8E4DC', (6, 50): '#28304C',
          (6, 51): '#28304C',
          (8, 47): '#2A1C20', (8, 48): '#B88060', (8, 49): '#4C88A0', (8, 50): '#4C88A0', (8, 51): '#3C6C84'}


# ---- the river

def water_base(x, y):
    d = (y - BEND) / (63.0 - BEND)
    c = mix('#2C2650', '#0A0F24', min(1.0, d * 1.5))
    return mix(c, '#050816', max(0.0, d - 0.6))


def strokes(cx, half, colour, strength, seed, end=64):
    """A lantern's reflection: short level strokes of its colour one above another down the
    water below it, a little longer and further apart toward us, dark water between them.
    Returns {(x, y): (colour, share)}."""
    out = {}
    pal = SILK[colour]
    for y in range(shore(max(0, min(63, cx))) + 1, end):
        t = (y - BEND) / (64.0 - BEND)
        if noise(y, 5, seed) < 0.26:
            continue                                                     # dark water between the strokes
        w = half * (0.45 + 0.75 * noise(y, 1, seed)) * (0.75 + 0.45 * t)
        off = int(round((noise(y, 2, seed) - 0.5) * 2.4))
        w = max(1, int(round(w)))
        for x in range(cx + off - w, cx + off + w + 1):
            e = abs(x - cx - off) / (w + 1.0)
            out[(x, y)] = (pal[2] if e < 0.4 else pal[3], strength * (1 - 0.45 * e) * (1 - 0.3 * t))
    return out


ROW_BOAT = ["Hh..............hH",
            ".hRR..........RRh.",
            "..hhRRRRRRRRRRhh..",
            "...dhhhwhhwhhhd...",
            ".....dddddddd....."]
ROW_AT = (45, 54)


def row_boat(v):
    leg = {'H': M('wood', 7.0), 'R': M('wood', 7.2), 'h': M('wood', 4.6), 'w': M('wood', 3.4), 'd': M('wood', 2.2)}
    ck.sprite(v, *ROW_AT, ROW_BOAT, leg)
    x0, y0 = ROW_AT
    for x in range(x0 + 4, x0 + 14):
        put(v, x, y0 + 5, C(mix(water_base(x, y0 + 5), '#000004', 0.6)))


# ---- paper boats and flowers

FLAME = ['#FFFBE2', '#FFD878']
PAPER = {'f': FLAME[0], 'F': FLAME[1], 'c': '#F6CE80', 'P': '#FFF0D0', 'p': '#F8C078', 's': '#C87C48'}
BOATS = {
    'L': ["....f....", "....F....", "....c....", "P...c...P", "PPpPcPppp", ".PPPpppp.", "..ppsss.."],
    'M': ["...f...", "...F...", "P..c..P", "PPPpppp", ".ppsss."],
    'S': ["..f..", "P.F.p", ".Pps."],
    'XS': [".f.", "Pps"],
    'dot': ["F"],
    'gone': ["s"],
}


def boat_places():
    """The paper boat's place in each frame: (column, waterline row, size), or None while the
    river is quiet. Near us it moves a pixel a frame, then holds each place for two."""
    out = [None] * 4
    for i, wl in enumerate(range(69, 45, -1)):
        x = 18 + int(round(10 * max(0, i - 7) / 16.0))
        size = 'L' if wl > 57 else 'M' if wl > 53 else 'S' if wl > 49 else 'XS' if wl > 46 else 'dot'
        out += [(x, wl, size)] * (1 if wl > 62 else 2)
    out.append((28, 46, 'gone'))                                       # its light, going round the bend
    return (out + [None] * FRAMES)[:FRAMES]


def paper_boat(x, wl, size):
    rows = BOATS[size]
    w = len(rows[0])
    f = {}
    for (r, half, a) in {'L': ((1, 3, .5), (2, 2, .42), (4, 1, .34), (6, 1, .2)), 'M': ((1, 2, .5), (2, 1, .4), (4, 1, .25)),
                         'S': ((1, 1, .5), (3, 0, .3)), 'XS': ((1, 1, .4),), 'dot': (), 'gone': ()}[size]:
        for i in range(-half, half + 1):
            f[(x + i, wl + r)] = mix(water_base(x + i, min(63, wl + r)), '#FFA850', a * (1 if i == 0 else 0.75))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                f[(x - w // 2 + i, wl - len(rows) + 1 + j)] = PAPER[ch]
    return {p: c for p, c in f.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64}


FLOWERS = [(7, 60, 'rose'), (39, 61, 'coral')]


def candle_flower(v, x, y, colour):
    """A folded paper flower with its candle, still on the water, its light under it."""
    pal = SILK[colour]
    for dx, dy, c in ((0, -2, FLAME[0]), (0, -1, FLAME[1]), (-2, -1, pal[3]), (2, -1, pal[3]), (-1, 0, pal[1]),
                      (0, 0, pal[1]), (1, 0, pal[1]), (-2, 0, pal[3]), (2, 0, pal[3])):
        put(v, x + dx, y + dy, C(c))
    for dx, dy, a in ((-1, 1, .35), (0, 1, .5), (1, 1, .35), (0, 3, .25)):
        put(v, x + dx, y + dy, C(mix(water_base(x, y + dy), '#FFA850', a)))


# ---- the picture

def paint(v):
    ck.sky(v, SKY, stars=0, seed=12, star_y=20)
    bend(v)
    bank(v, LEFT)
    bank(v, RIGHT)
    for p, c in PEOPLE.items():
        put(v, *p, C(c))
    river = {(x, y) for x in range(64) for y in range(shore(x), 64)}
    for (x, y) in river:
        put(v, x, y, C(water_base(x, y)))

    hung = BIG + (ART if v.art else []) + LINE
    # their light on the roofs and the walls
    for (cx, top, _, r, h, colour, *_rest) in hung:
        fl = (lambda k: 0.15 + 0.85 * story_level(k)) if cx == STORY else None
        ck.Light(cx, top + h // 2 + 1, 9 + 2 * r, 1.4, fl, tint=0.34, colour=SILK_TINT[colour]).apply(v)

    # the lanterns on the water, shifting a pixel aside and back, a few rows at a time
    marks = []
    for i, (cx, top, _, r, h, colour, *_rest) in enumerate(BIG + LINE):
        marks.append((cx, strokes(cx, r * 0.8, colour, 0.74, 30 + i)))
    frames = []
    for k in range(FRAMES):
        f = {}
        for cx, m in marks:
            for (x, y), (c, a) in m.items():
                start = int(noise(y // 3, 4, 17) * 22)
                x += 1 if start <= k < start + 24 else 0
                if (x, y) in river:
                    s = a * (0.3 + 0.7 * story_level(k) if cx == STORY else 1.0)
                    f[(x, y)] = mix(f.get((x, y), water_base(x, y)), c, s)
        frames.append(f)
    still = {(x, y) for (x, y) in river}
    row_boat(v)
    for fl in FLOWERS:
        candle_flower(v, *fl)
    kept = {p for p in still if v.base.get(*p) != C(water_base(*p))}
    frames = [{p: c for p, c in f.items() if p not in kept} for f in frames]

    # the lines they hang on
    lines = [ck.catenary(0, 25, 63, 25, 5)]
    if v.art:
        lines.append(ck.catenary(0, 1, 63, 1, 3))
    for pts in lines:
        for (x, y) in pts:
            put(v, x, y, C(mix(ck.ramp_colour('wood', 4.4), '#2A2850', 0.3)))

    v.anim('reflections', frames, role='light', lit=False)
    lf = []
    for k in range(FRAMES):
        f = {}
        for (cx, top, shape, r, h, colour, cord, tassel, when) in hung:
            lv = round(story_level(k) * 12) / 12.0 if cx == STORY else 1.0
            f.update(silk(cx + lean(when, k), top, shape, r, h, colour, cord, tassel, lv))
        lf.append({p: c for p, c in f.items() if 0 <= p[0] < 64 and 0 <= p[1] < 64})
    v.anim('lanterns', lf, lit=False)
    v.anim('paper-boat', [paper_boat(*p) if p else {} for p in boat_places()], lit=False)


if __name__ == '__main__':
    _, problems, code = ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    ck.finish(problems, code)
