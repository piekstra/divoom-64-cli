"""glacier-calving: Calving Glacier, the eighth of Alaska. The blue face of a tidewater glacier towers over a milky turquoise
bay: leaning columns, deep glowing cracks between them, and a jagged white top that runs back to snowy peaks. Bergs drift
below it, and three small harbour seals lie on a flat floe in front. The light is ice blue, with a little pale sun along
the top edge.

The story, once a loop: the bay is still. Crumbs of ice trickle down the face, a crack opens beside one column, and the
slab leans out, slides down whole and plunges in. A broad splash rises and sinks. One smooth wave rolls out from it,
rocks the bergs, and lifts and tips the floe. The seals ride it with their heads up; one slips off, flops back on and
shakes itself. The water settles, and the dark gap in the wall turns slowly back to pale ice before the loop joins.

The wall is a row of columns from a table, each broken by slanting fractures into blocks, each block with a lit facet and
a shaded one: blocks and slants keep it from reading as falling water. The slab is cut out of the finished wall along
its own cracks, so it falls as the very piece that stood there. Figures change on even frames only; the splash
grows over three frames and sinks over six; the wave is one ring, and crosses each pixel once."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'glacier-calving'
META = {"title": "Calving Glacier", "category": "nature",
        "description": "A slab of blue ice breaks from a towering glacier and plunges into the bay, and its wave rocks "
                       "a floe of harbour seals. #alaska #glacier #pixelart"}

ak.register_ramps({
    'ak_calve_ice': ak.make_ramp(['#0A2C78', '#1458AC', '#2E90D2', '#74C8E8', '#BCE8F2', '#F6FEFC']),
    'ak_calve_bay': ak.make_ramp(['#1E6C8C', '#3C98AA', '#68BEC0', '#9CDCD2', '#E2F8EE']),
    'ak_calve_lit': ak.make_ramp(['#A8C4DC', '#D4E2E8', '#F4F0E4', '#FFF8E6', '#FFFCF2']),
})

# ---- when things happen (frames)
CRUMBS, CRACK, LEAN, SLIDE, CRASH, HANG, SINK = 2, 4, 8, 12, 18, 21, 24
WAVE, WAVE_END = 22, 42
CLOSE = 30

# ---- the wall: (left edge at the top, left edge at the water, top row at its left, at its right, how light)
COLUMNS = {
    True: [(-5, -3, 21, 17, 0.3), (4, 7, 21, 24, -0.6), (9, 11, 16, 20, 0.5), (17, 15, 22, 18, -0.5), (22, 25, 14, 19, 0.4),
           (30, 27, 20, 16, -0.7), (35, 36, 9, 14, 0.7), (46, 47, 17, 13, -0.6), (51, 54, 8, 13, 0.4), (59, 58, 10, 4, -0.1), (68, 68, 4, 5, 0)],
    False: [(-5, -3, 14, 10, 0.3), (4, 8, 19, 25, -0.5), (9, 12, 30, 32, 0.5), (17, 15, 34, 30, -0.5), (22, 25, 30, 34, 0.4),
            (30, 27, 34, 32, -0.7), (35, 36, 29, 32, 0.7), (45, 46, 34, 31, -0.6), (51, 53, 30, 29, 0.3), (55, 56, 22, 16, -0.3), (60, 61, 13, 8, 0.3), (68, 68, 8, 9, 0)],
}
CAVE = {0: 3.5, 3: 6.0, 7: 5.0}                # cracks that open into blue hollows at the water
SLAB = 6                                        # the column that falls
FOOT = {True: (38, 43), False: (45, 48)}        # the waterline at the panel's left and right edge


def foot(x, art):
    a, b = FOOT[art]
    return round(a + (b - a) * x / 63)


def peaks(summits, base, air, seed, slope=0.95):
    """Snowy peaks far behind, each with a lit face and a shaded one, parted by a ridge that wanders down, and gullies that
    run away from it. (From floatplane.py; here in pale sun, with the haze of cold air.)"""
    out = {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 2.2 * (vnoise(x, s[0], 2.2, seed) - 0.4) * (x != s[0])
    for x in range(N):
        own = min(summits, key=lambda s: crest(s, x))
        for y in range(max(0, round(crest(own, x))), base + 1):
            down = y - own[1]
            ridge = own[0] + (vnoise(down, own[0], 3.0, seed + 3) - 0.4) * min(6.0, 0.7 * down)
            lit = x <= ridge
            rib = vnoise(x + 0.75 * down * (1 if lit else -1), y * 0.25, 2.1, seed + 5)
            bare = vnoise(x + 0.75 * down * (1 if lit else -1), y * 0.4, (1.7, 2.5), seed + 9)
            if bare > 0.98 - 0.036 * down and y > own[1] + 2:
                c = tone('ak_far', 3.6 if lit else 1.6)
            else:
                c = tone('ak_calve_lit', 2.4 + 7 * rib) if lit else tone('ak_snow_shade', 2.8 + 4.4 * rib)
            out[(x, y)] = ak.hazed(c, air[0] + (air[1] - air[0]) * max(0, down) / max(1, base - own[1]), '#CAE6F2')
    return out


def edge(i, y, art):
    """The left edge of column i at row y: it leans, and steps a little from block to block."""
    xt, xb, top = COLUMNS[art][i][:3]
    base = FOOT[art][1]
    u = (y - top) / max(1, base - top)
    return xt + (xb - xt) * u + 3.4 * (vnoise(y, i * 7, 5.0, 31) - 0.5)


def columns(art):
    """The finished wall, {(x, y): colour}, and for each pixel the column it belongs to."""
    cols, px, own = COLUMNS[art], {}, {}
    high = FOOT[art][1]
    for i in range(len(cols) - 1):
        _, _, t0, t1, light = cols[i]
        breaks, y = [], min(t0, t1) + 3 + 3 * noise(i, 1, 5)
        while y < high + 8:                     # slanting fractures, 4 to 9 rows apart
            breaks.append((y, 0.75 * (noise(i, len(breaks), 6) - 0.5) * 2))
            y += 4 + 5 * noise(i, len(breaks), 7)
        for y in range(0, high + 1):
            a, b = edge(i, y, art), edge(i + 1, y, art)
            for x in range(max(0, math.ceil(a)), min(N - 1, math.ceil(b) - 1) + 1):
                w = max(1.0, b - a)
                u = (x - a) / w
                top = t0 + (t1 - t0) * u + 1.8 * (vnoise(x, i, 1.5, 12) - 0.5)
                if y < round(top) or y > foot(x, art):
                    continue
                low = max(0, y - top) / max(6, foot(x, art) - top)          # 0 at the top, 1 at the water
                across = x - a - w / 2
                n = sum(1 for at, slant in breaks if y >= at + slant * across)
                at, slant = breaks[n - 1] if n else (top, 0)
                into = y - (at + slant * across)                      # rows below the fracture over this block
                turn = 0.35 + 0.4 * noise(i, n, 8) + 0.07 * into * (1 if noise(i, n, 9) > 0.5 else -1)
                s = 8.6 - 3.9 * low ** 0.8 + light + 1.6 * (noise(i, n, 10) - 0.5)
                s += 0.8 if u < turn else -1.5                        # a lit facet and a shaded one
                if n and 0 <= into < 1:
                    s += -1.7 if u > 0.3 + 0.3 * noise(i, n, 11) else 1.0
                wide = 2.9 * vnoise(y, i * 5, 5.5, 14) - 0.25 + CAVE.get(i, 0) * max(0, low - 0.35)
                if b - x <= wide and y > top + 1 + 2 * (i % 2):      # the crack on its right, deep and glowing
                    s = 1.3 + 1.0 * (b - x > 1) + 0.9 * (1 - low)
                if y >= foot(x, art) - 1:                             # the sea has cut in under it
                    s = min(s, 2.4 if y == foot(x, art) else 3.6)
                c = tone('ak_calve_ice', round(2 * max(0.4, s)) / 2)
                if y - round(top) < (2 if u < 0.55 else 1):          # a white top, with pale sun on its left
                    c = '#FFF3D2' if u < 0.6 and y == round(top) else '#F4FBFA'
                px[(x, y)], own[(x, y)] = c, i
    return px, own


def field(art, wall):
    """The glacier's white top, running back from the wall between long curved crevasses."""
    out = {}
    if not art:
        return out
    for x in range(N):
        back = 16.5 - 0.135 * x + 1.2 * vnoise(x, 2, 7, 51)
        for y in range(max(0, round(back)), 32):
            line = (y - back) * 1.05 + 0.10 * x + 1.3 * vnoise(x, y, (6, 3), 52)
            c = tone('ak_calve_ice', 9.4 - 0.9 * ((line % 3) < 1.1) * (1 + vnoise(x, y, (4, 2), 53)))
            out[(x, y)] = mix(c, '#FFF3DC', 0.28 * (1 - x / 80))
    return out


def recess(art, own):
    """What the slab leaves: a hollow in deep glowing blue, lighter at its broken top."""
    out, seat = {}, [q for q, i in own.items() if i == SLAB]
    tops = {x: min(y for a, y in seat if a == x) for x, _ in seat}
    x0, x1, crown = min(tops), max(tops), min(tops.values())
    for x, y in seat:
        rim = crown + (3 if art else 2) + round(2.2 * vnoise(x, 4, 1.7, 61))
        if y < rim:
            continue
        low, u = (y - rim) / (foot(x, art) - rim), (x - x0) / (x1 - x0)
        facet = vnoise(x + 0.5 * y, y * 0.6, (2.6, 3.4), 62)
        s = 4.1 - 2.2 * low + 1.6 * (facet > 0.52) - 1.3 * (u < 0.2) + 0.7 * (u > 0.8)
        if (y + x // 2) % 7 == 3 and facet < 0.5:
            s += 0.9
        out[(x, y)] = '#EAF8FA' if y == rim else tone('ak_calve_ice', round(2 * max(0.5, s)) / 2)
    return out


_STILL = {}


def scene(art):
    """Everything that stands still: the picture with the wall whole, the one with the gap, and the slab."""
    if art not in _STILL:
        f = ak.ground(ak.SKIES['ice blue'])
        for (x, y), c in list(f.items()):       # a little pale sun, low on the left
            f[(x, y)] = mix(c, '#FFF6DC', 0.55 * max(0, 1 - math.hypot(x + 4, (y - (12 if art else 27)) * 1.5) / 34) ** 1.2)
        if art:
            ak.lay(f, peaks([(9, 5), (25, 2), (41, 6), (54, 4)], 24, (0.05, 0.5), 4, 0.8))
        else:
            ak.lay(f, peaks([(15, 27), (27, 26), (40, 27), (51, 27)], 36, (0.35, 0.6), 4, 0.6))
        wall, own = columns(art)
        ak.lay(f, field(art, wall))
        bare = dict(f)
        slab = {q: c for q, c in wall.items() if own[q] == SLAB}
        ak.lay(f, wall)
        ak.lay(bare, {q: c for q, c in wall.items() if own[q] != SLAB}, recess(art, own))
        _STILL[art] = f, bare, slab
    return _STILL[art]


def ice_step(c):
    """The step of the ice ramp nearest a colour's lightness."""
    return min((i / 4 for i in range(41)), key=lambda i: abs(ak.luma(tone('ak_calve_ice', i)) - ak.luma(c)))


# ---- the fall

# (first frame, how far the top leans out, how far it has sunk, for the art version and the face)
POSES = [(LEAN, 1, 0, 0), (LEAN + 2, 2, 1, 1), (SLIDE, 3, 3, 2), (SLIDE + 2, 3, 8, 5), (SLIDE + 4, 3, 14, 9), (CRASH, 3, 21, 13),
         (CRASH + 2, 3, 60, 60)]
PALE = ('#FFF3D2', '#F4FBFA')
SHEARED = '#1458AC'


def fall(f, worth, k, art):
    """The wall at frame k: the crack running down beside the slab, the slab in its pose, and the gap closing."""
    whole, bare, slab = scene(art)
    k = ak.even(k)
    if k < CRACK:
        return
    xs, ys = [x for x, _ in slab], [y for _, y in slab]
    top, low = min(ys), max(ys)
    if k < LEAN:                                # the crack opens from the top down
        reach = top + (low - top) * (k - CRACK + 2) / 4
        for y in range(COLUMNS[art][SLAB - 1][3] + 3, low + 1):    # no higher than the ice on its other side
            row = sorted(x for x, b in slab if b == y)
            if row and y <= reach:
                for x in row[:2 if k > CRACK and y < top + (low - top) * 0.6 else 1]:
                    f[(x, y)] = tone('ak_calve_ice', 1.0)
        return
    gap = max(0, (k - CLOSE) / (ak.FRAMES - CLOSE))
    for q in slab:                              # it closes along the ice's own tones: a plain mix turns grey
        a, b = ice_step(bare[q]), ice_step(whole[q])
        f[q] = bare[q] if not gap else mix(bare[q], '#EAF6F2', gap) if slab[q] in PALE else tone('ak_calve_ice', round(4 * (a + (b - a) * gap)) / 4)
    pose = [p for p in POSES if p[0] <= k][-1]
    down = pose[2 if art else 3]
    if down > 50:
        return
    for (x, y), c in slab.items():
        q = (x + math.floor(pose[1] * (low - y) / (low - top) + 0.5) + (k >= SLIDE), y + down)
        if q in f and q[1] <= foot(q[0], art):
            f[q] = c
            worth[q] = ak.HEAD
    for y in range(top + 3, low + 1):           # a deep edge, so the slab stands out from the wall
        row = [x for x, b in slab if b == y]
        if row and LEAN + 2 <= k < CRASH:
            q = (max(row) + 1 + math.floor(pose[1] * (low - y) / (low - top) + 0.5) + (k >= SLIDE), y + down)
            if q in f and q[1] <= foot(q[0], art):
                f[q] = SHEARED


# crumbs: (first frame, column, how far down the wall it starts, which way it bounces)
CRUMB = [(CRUMBS, 34, .10, 0), (CRUMBS + 2, 36, .02, -1), (CRUMBS + 4, 33, .22, 1), (CRUMBS + 6, 35, .05, 0), (CRUMBS + 8, 47, .1, 1),
         (CRUMBS + 10, 34, .12, -1)]


def crumbs(f, k, art):
    """Crumbs of ice that trickle down the face, each in a new place every second frame, with a ring where it lands."""
    k = ak.even(k)
    top = 13 if art else 31
    for at, x, start, way in CRUMB:
        n = (k - at) // 2
        if not 0 <= n < 5:
            continue
        base = foot(x, art)
        y = round(top + (base - top) * (start + (0.06 + 0.2 * n) * n / 1.9))
        if y < base - 1:
            x1 = x + way * (n // 2)             # a crumb with its shadow, and a splinter or two behind it
            for i, j, c in ((0, 0, '#FFFFFC'), (1, -1, '#FFFFFC'), (1, 0, '#1C62B4'), (-way or 1, -3, '#EAF8FA'), (0, -5, '#EAF8FA'))[:3 + min(n, 2)]:
                f[(x1 + i, y + j)] = c
        elif (k - at) // 2 < 5:
            for i in (-2, -1, 1, 2):
                f[(x + i, base + 1)] = '#E2F8EE'


# ---- the bay

def heave(x, y, k, art):
    """The wave at a pixel: 1 on its crest, below 0 in the trough behind it, 0 where it has not come or has gone by.
    It is one ring that widens once, so it crosses each pixel once."""
    x0, y0 = LAND[art]
    d = math.hypot((x - x0) * 0.8, (y - y0) * 2.3)
    r = 8 + 3.9 * (ak.even(k) - WAVE)
    past = r - d
    if k < WAVE or not 0 < past < 25:
        return 0.0
    fade = min(1.0, max(0.0, (WAVE_END + 2 - ak.even(k)) / 8))
    return fade * (math.sin(math.pi * past / 11) if past < 11 else -0.6 * math.sin(math.pi * (past - 11) / 14))


def bay(f, k, art):
    turn = 2 * math.pi * ak.even(k) / ak.FRAMES
    top = FOOT[art][0] + 1

    def base(x, y):
        deep = (y - top) / (N - top)
        line = 11 * math.log(1 + 3 * deep)
        bend = 2.4 * vnoise(x / (5 + 11 * deep), line / 3, 1.0, 3)
        swell = math.sin(1.7 * line + 2.0 * bend - turn) * 0.6 + math.sin(1.1 * line - 0.13 * x + 1.8 * bend + turn) * 0.4
        return tone('ak_calve_bay', round(3 * (6.6 - 2.8 * deep + 0.75 * swell)) / 3)
    src = dict(f)
    for x in range(N):                          # each column mirrors at its own waterline
        line = foot(x, art)
        for y in range(line + 1, N):
            j = y - line - 1
            up = line - 2 - round(j * 1.25)
            c = src.get((x, max(0, up)))
            for i in (-1, 1):
                c = mix(c, src.get((min(63, max(0, x + i)), max(0, up)), c), 0.3)
            strong = 0.42 * max(0, 1 - j / 15) * (0.75 + 0.25 * math.sin(1.3 * j + 2 * vnoise(x, j, (6, 2), 71)))
            c = mix(base(x, y), c, strong)
            h = heave(x, y, k, art) * min(1, 0.3 + j / 9)     # low along the wall's foot
            if h > 0:
                c = mix(c, '#EEFCF4', round(5 * 0.72 * h) / 5)
            elif h < 0:
                c = mix(c, '#2C7C98', round(5 * -0.7 * h) / 5)
            f[(x, y)] = c


# ---- bergs: w white, s sunlit, a aqua, b blue, d deep

BERG = {'w': '#F6FEFC', 's': '#FFF3D2', 'a': '#A6E0EE', 'b': '#5CB4DC', 'd': '#2A7CBC'}
BERGS = {'tall': ["...sw.......",
                  "..swwa...s..",
                  "..wwab..sww.",
                  ".swwabbwwwab",
                  ".wwaabbwaabb",
                  "wwaabbbaabbd",
                  "ddbbddddbbdd"],
         'low': ["..ssw....",
                 ".swwwaab.",
                 "swwaaabbd",
                 "dbbddddd."],
         'bit': [".sw.", "wwab", "dbbd"],
         'chip': ["swa", "dbd"]}
# (which, left column, the row it floats at, how it drifts: px either way, and its phase)
AFLOAT = {True: [('low', 3, 46, 1, 0.0), ('chip', 17, 44, 1, 0.4), ('tall', 51, 55, 1, 0.5), ('chip', 25, 62, 1, 0.1), ('bit', 1, 58, 1, 0.7)],
          False: [('bit', 4, 51, 1, 0.0), ('chip', 18, 50, 1, 0.4), ('low', 54, 56, 1, 0.5), ('chip', 27, 63, 1, 0.1), ('chip', 2, 60, 1, 0.7)]}


def bergs(f, worth, k, art):
    for name, x, y, far, phase in AFLOAT[art]:
        rows = BERGS[name]
        wide = len(rows[0])
        e = ak.even(k)
        h = heave(x + wide / 2, y, k, art)
        dy = -1 if h > 0.35 else 1 if h < -0.3 else 0
        x1, y1 = x + round(far * math.sin(2 * math.pi * (e / ak.FRAMES + phase))), y + dy
        for i in range(wide):                   # its pale foot, seen through the milky water
            for j in (1, 2):
                q = (x1 + i, y1 + j)
                if q in f and 0 < i + (j == 1) and i < wide - (j == 2):
                    f[q] = mix(f[q], '#4FB4CC', 0.6 if j == 1 else 0.3)
        ak.place(f, worth, rows, BERG, x1, y1 - len(rows) + 1, head='wab')


# ---- the floe and its seals

FLOE = ["....wwwwwwwwwwwwwwwwwwwwwwwwwww...",
        ".swwwwwwwwwwwwwwwwwwwwwwwwwwwwwww.",
        "swwwwwwwwwwwwwwwaaawwwwwwwwwwwwaaa",
        ".aaaabbaaaaaaabbbbbaaaaabbbaaabbb.",
        "...bddbbbbbddddd..bbbbddddbbbdd..."]
FLOE_AT = {True: (8, 53), False: (9, 55)}       # its top left
# (first frame, how far it is lifted, how far its right end stands under its left: both in rows)
RIDE = [(0, 0, 0), (26, -1, -2), (28, -2, -3), (30, -2, 1), (32, -1, 4), (34, 1, 2), (36, 1, -1), (38, 0, 0)]

SEAL = {'b': '#55647C', 'B': '#75869A', 'k': '#34415A', 'e': '#080E1C', 'w': '#BCC7CA'}
# facing left; e the eye, k its spots and hind flippers, B its head and back in the light, w its pale muzzle and belly.
# The back runs in one fat line from head to tail: a dip behind the neck made a duck, a dark nose beside the eye a beak.
REST = [".BBB.....",
        "BBeBBB..k",
        "wwbBBBBkk",
        ".wbbkbbbk",
        "..wwwwwb."]
ALERT = [".BBB.....",
         "BBeBB....",
         "wwBBBB...",
         ".wBbBBBkk",
         ".wbkbbbbk",
         "..wwwwwb."]
PUP = [".BB....",
       "BeBBB.k",
       "wbBBBkk",
       ".wwwbb."]
PUP_UP = [".BB....",
          "BeBB...",
          "wBBBB.k",
          ".wbbBkk",
          ".wwwbb."]
SLIP = [".BBB....",
        "BBeBB...",
        "wwBBBB..",
        ".wbkBBB.",
        "..wbbbBB",
        "...wwbbk"]
SWIM = [".BBB....",
        "BBeBBB..",
        "wwBbBBBB"]
FLOP = ["..BBB...",
        ".BBeBB..",
        ".wwBBBB.",
        "..wbkBBB",
        ".kkwbbbB",
        "....wbbb"]
SHAKE_L = ["BBB......",
           "BeBB.....",
           "wBBBBB...",
           ".wBbBBBkk",
           ".wbkbbbbk",
           "..wwwwwb."]
SHAKE_R = ["..BBB....",
           ".BBeBB...",
           "..BBww...",
           ".bBbBBBkk",
           ".wbkbbbbk",
           "..wwwwwb."]


def floe(f, worth, k, art):
    """The floe, tipping as one piece, its columns sliding by whole rows, and the seals on it."""
    k = ak.even(k)
    x0, y0 = FLOE_AT[art]
    _, lift, tip = [r for r in RIDE if r[0] <= k][-1]
    wide = len(FLOE[0])

    def dy(i):
        return lift + math.floor(tip * (i - wide / 2) / wide + 0.5)
    for i in range(1, wide - 1):                # the rest of it, pale under the water
        for j, strong in ((5, .55), (6, .3)):
            q = (x0 + i, y0 + j + dy(i))
            if q in f and (j == 5 or 3 < i < wide - 5):
                f[q] = mix(f[q], '#46B0CA', strong)
    for j, row in enumerate(FLOE):
        for i, ch in enumerate(row):
            q = (x0 + i, y0 + j + dy(i))
            if ch != '.' and q in f:
                f[q] = BERG[ch]
                worth[q] = ak.BODY

    def seal(rows, at, flip=False, sunk=None):
        """A seal whose belly rests on the floe's second row, `at` columns along it."""
        mid = min(wide - 1, max(0, at + len(rows[0]) // 2))
        y = y0 + 1 + dy(mid) - len(rows) + 1
        ak.place(f, worth, rows, SEAL, x0 + at, y if sunk is None else sunk - len(rows) + 1, eyes='ew', head='kB', flip=flip)
    up = WAVE <= k < 42
    seal(ALERT if up else REST, 2, flip=True)
    seal(PUP_UP if up else PUP, 12, flip=True)
    sea = y0 + 4
    if k < 32:
        seal(ALERT if up else REST, 22)
    elif k == 32:
        seal(SLIP, 27)
    elif k < 38:
        seal(SWIM, 34 if k == 34 else 35, sunk=sea + (k == 34))
        for i in range(0, 10):
            if i not in (3, 7):
                q = (x0 + 33 + i, sea + 1 + (k == 34) + (i in (0, 9)))
                f[q] = '#E8FCF4'
    elif k == 38:
        seal(FLOP, 27)
        for i in (33, 35, 36, 38):
            f[(x0 + i, sea + 1)] = '#E8FCF4'
    elif k < 44:
        seal(SHAKE_L if k == 40 else SHAKE_R, 22 + (k == 40))
        for i, j in {40: ((21, -5), (27, -5), (33, -3)), 42: ((20, -3), (29, -6), (35, -2))}[k]:
            f[(x0 + i, y0 + j)] = '#FFFFFC'
    else:
        seal(REST, 22)


# ---- the splash

FOAMS = ['#FFFFFC', '#DDF3F6', '#B0DCEA', '#7ABEDC', '#4A98C8']
HELD_EDGE = {True: '#3A86C4', False: '#5CA8D8'}
LAND = {True: (41, 43), False: (41, 48)}        # where the slab goes in
SPREAD = {True: 1.0, False: 0.68}
# (how tall, how wide, how many tones paler into the water's own)
STAGES = {CRASH: (.3, .62, 0), CRASH + 1: (.6, .82, 0), CRASH + 2: (.86, .96, 0), **{k: (1, 1, 0) for k in range(HANG, SINK)},
          SINK: (.82, 1.02, 0), SINK + 1: (.63, 1.03, 0), SINK + 2: (.45, 1.02, 0), SINK + 3: (.29, 1, 1),
          SINK + 4: (.16, .96, 1), SINK + 5: (.06, .9, 2)}
# tongues: from where on the body, how far out and how high the tip is, its thickness at the root and at the tip
TONGUES = [(-11, -17, 15, 2.8, .8), (-8, -11, 20, 3.0, .9), (-4, -7, 13, 2.6, .8), (-1, -2, 25, 3.6, .9), (4, 5, 17, 3.0, .8),
           (8, 11, 22, 3.2, .9), (11, 17, 13, 2.8, .8)]
DROPS = [(-18, 17), (-9, 23), (3, 24), (8, 25), (16, 20), (20, 15), (-6, 28)]
MID, RIM, HALF = 10, 13, 15                     # the body's height in its middle and at its rim, and half its width


def curtain(art, stage):
    """The spray in one stage: one broad body with a hollow top, and tongues of unlike height that lean out of it.
    (From humpback_breach.py, with this picture's shape and colours.)"""
    x0, y0 = LAND[art]
    tall, wide, pale = stage
    size = SPREAD[art]
    mid, rim, half = MID * size, RIM * size, HALF * size
    deep = {}

    def dab(x, y, r):
        for b in range(math.floor(y - r), math.ceil(y + r) + 1):
            for a in range(math.floor(x - r), math.ceil(x + r) + 1):
                v = r - math.hypot(a - x, b - y)
                if v >= 0 and b <= y0 + 2:
                    deep[(a, b)] = max(deep.get((a, b), -9), v + .35 * ((x - a) + (y - b)) / r)
    reach = half * wide

    def flare(b):
        return reach * (0.86 + 0.14 * min(1, b / (rim * tall + 0.1)) + 0.07 * max(0, 3 - b))
    for a in range(math.ceil(-reach), math.floor(reach) + 1):
        u = abs(a) / reach
        top = tall * (mid + (rim - mid) * math.sin(math.pi * u / 1.24) if u < .62 else
                      rim * math.sqrt(max(0, 1 - ((u - .62) / .38) ** 2)))
        for b in range(round(top) + 1):
            if abs(a) <= flare(b):
                deep[(x0 + a, y0 - b)] = min(top - b, (flare(b) - abs(a)) * 1.2) * .5
    for bx, tx, ty, r0, r1 in TONGUES:
        ax, ay = x0 + bx * size * .9 * wide, y0 - mid * tall * .5
        ex, ey = x0 + tx * size * wide, y0 - ty * size * tall
        mx, my = ax + (ex - ax) * .4, ay + (ey - ay) * .52
        for i in range(41):
            u = i / 40
            dab((1 - u) ** 2 * ax + 2 * u * (1 - u) * mx + u * u * ex, (1 - u) ** 2 * ay + 2 * u * (1 - u) * my + u * u * ey,
                (r0 + (r1 - r0) * u) * size ** .5)
    d = {q: FOAMS[min(4, (0 if v > 1.1 else 1 if v > .45 else 2) + pale)] for q, v in deep.items()}
    if tall == 1:
        for n, (bx, tx, ty, _, _) in enumerate(TONGUES):            # blue streaks run up between the tongues
            for i in range(4, 15):
                u = i / 14
                q = (round(x0 + (bx * .8 + (tx - bx) * .2 * u + 2.4) * size), round(y0 - (2 + ty * (.35 + .1 * (n % 2)) * u) * size * tall))
                if d.get(q) == FOAMS[0]:
                    d[q] = FOAMS[1 if u < .4 else 2]
        d = ak.outlined(d, HELD_EDGE[art]) if art else d                                # a dark edge only while it hangs still
        for x, y in DROPS:
            q = (x0 + round(x * size), y0 - round(y * size))
            d[q], d[(q[0], q[1] + 1)] = FOAMS[0], HELD_EDGE[art]
    far = 17 * size * min(1, wide)
    for a in range(-math.floor(far), math.floor(far) + 1):          # foam where it stands on the sea
        h = 3.2 * size ** .5 * math.sqrt(1 - (a / (far + .5)) ** 2) * (0.45 + 0.9 * vnoise(a + 40, 3, 2.8, 17))
        for b in range(0, round(h) + 1):
            d[(x0 + a, y0 + b)] = FOAMS[min(4, (0 if b < h - 1.2 else 1) + pale)]
    return {q: c for q, c in d.items() if pale < 2 or vnoise(*q, (4.5, 1.3), 41) > 0.36}


def leavings(f, worth, k, art):
    """What the fall leaves on the water: a patch of foam that thins out, and broken ice that bobs and melts into it."""
    e = ak.even(k)
    if not SINK <= e:
        return
    x0, y0 = LAND[art]
    old = (e - SINK) / (ak.FRAMES - SINK)
    for y in range(y0 - 1, y0 + 8):
        for x in range(x0 - 22, x0 + 23):
            if (x, y) in f and y > foot(x, art):
                d = math.hypot((x - x0) / 1.25, (y - y0 - 1) * 2.6) / SPREAD[art] ** .5
                on = (1 - old) ** 1.2 * ak.ease((15 - d) / 6) * ak.ease(1.9 * vnoise(x, y, (4.0, 1.2), 41) - 0.1 - 0.7 * old)
                f[(x, y)] = mix(f[(x, y)], '#F4FFFC', round(6 * on) / 6)
    for i, (dx, dy, wide) in enumerate([(-9, 3, 2), (-3, 2, 3), (5, 4, 2), (10, 2, 2)]):
        x, y = x0 + round(dx * SPREAD[art] ** .5), y0 + dy
        on = 1 - ak.ease((e - 34) / 12)
        if e >= SINK + 4 and on > 0:
            for a in range(wide):
                f[(x + a, y)] = mix(f[(x + a, y)], '#FFFFFC', on)
                f[(x + a, y + 1)] = mix(f[(x + a, y + 1)], '#3C98C8', 0.8 * on)


def frame(k, art):
    f, worth = dict(scene(art)[0]), {}
    fall(f, worth, k, art)
    crumbs(f, k, art)
    bay(f, k, art)
    leavings(f, worth, k, art)
    bergs(f, worth, k, art)
    if k in STAGES:
        white = curtain(art, STAGES[k])
        ak.lay(f, white)
        worth = {q: w for q, w in worth.items() if q not in white}
    floe(f, worth, k, art)
    return f, worth


KEYS = [0, 6, 12, 16, 22, 28, 32, 40]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
