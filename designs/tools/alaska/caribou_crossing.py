"""caribou-crossing: Caribou Crossing, the tenth of Alaska. Open tundra in pale gold light, with no trees. A braided
river winds down from a long snowy range, parting and joining round bars of gravel in many silver strands, through
moss green, ochre and russet ground. A herd of caribou comes down from the far hills and crosses it.

The story, once a loop: the herd walks, the water glints, and a cloud's shadow passes over the far hills. A mother
steps into the near channel. Her calf stops at the edge, sniffs the water and will not go in. She stands and looks back
over her shoulder. The calf draws back a step, leaps, comes down in a splash and trots after her.

How the loop joins. The herd walks in three files that meet beyond the panel's left edge. The far one, dots growing to
small shapes, moves up by exactly SHIFT places a loop, and its animals differ only in a pattern of SHIFT. The two near
ones go round every ROUND columns: who leaves on the right is followed by one just like it on the left. So the mother
walks quicker than the rest, to make up for her wait.

How it is kept calm. Everything changes on even frames only, so a pixel that a leg or an antler crosses keeps each tone
for at least two frames. Each glint lights once. On the face the far file is smaller and flatter, below row 28."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, ease, even, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'caribou-crossing'
META = {"title": "Caribou Crossing", "category": "nature",
        "description": "A long line of caribou comes down from the snowy hills and wades a silver braided river; "
                       "one calf takes its time. #alaska #caribou #pixelart"}
ak.register_ramps({
    'ak_caribou_moss': ak.make_ramp(['#3A4A34', '#66743C', '#98984C', '#C6BC68', '#EADC98']),
    'ak_caribou_russet': ak.make_ramp(['#4E2A28', '#8A4A30', '#BC7440', '#DCA460', '#F2D094']),
    'ak_caribou_ochre': ak.make_ramp(['#5A4430', '#927038', '#C49C48', '#E2C472', '#F6E4AC']),
    'ak_caribou_gravel': ak.make_ramp(['#6E6660', '#988A7C', '#BEAE96', '#DCCEAE', '#F4E8CA']),
    'ak_caribou_silver': ak.make_ramp(['#4C84A4', '#7EB2CC', '#B0D6E2', '#E2F0EC', '#FFFCEE'])})
SKY = [(0, '#C2D6DA'), (8, '#DCE0CC'), (18, '#F4E6BC'), (28, '#FCE2A6'), (63, '#FCE2A6')]
HORIZON = {True: 20, False: 29}


# ---- the land

def peaks(summits, base, air, seed, slope=0.6):
    """A long range from its summits down to row `base`, as in floatplane.py: each has a lit face and a shaded one,
    parted by a ridge that wanders down, and bare rock shows along the gullies."""
    out = {}

    def crest(s, x):
        return s[1] + abs(x - s[0]) * slope + 2.2 * (vnoise(x, s[0], 2.6, seed) - 0.4) * min(1, abs(x - s[0]) / 4)
    for x in range(N):
        own = min(summits, key=lambda s: crest(s, x))
        top = max(0, round(crest(own, x)))
        for y in range(top, base + 1):
            down = y - own[1]
            ridge = own[0] + (vnoise(down, own[0], 3.0, seed + 3) - 0.4) * min(6.0, 0.9 * down)
            lit = x <= ridge
            slant = x + 0.9 * down * (1 if lit else -1)
            rib = vnoise(slant, y * 0.25, 2.1, seed + 5)
            bare = vnoise(slant, y * 0.4, (1.7, 2.5), seed + 9)
            rib = round(rib * 4) / 4
            if bare > 1.1 - 0.045 * down and y > top + 1:
                c = tone('ak_far', 4.2 if lit else 2.0)
            elif lit:
                c = tone('ak_snow_sun', 5.6 + 4.4 * rib)
            else:
                c = tone('ak_snow_shade', 3.6 + 4.4 * rib)
            out[(x, y)] = ak.hazed(c, air[0] + (air[1] - air[0]) * max(0, down) / max(1, base - own[1]), '#E8E0CC')
    return out


# The river's strands, far to near, as (x, row, half its width). Below row 38 both versions share them.
NEAR = [
    [(40, 38, 2.6), (30, 42, 3.4), (25, 47, 4.6), (33, 53, 8.5), (37, 58, 13), (36, 66, 15)],      # the main channel
    [(42, 38, 1.8), (50, 40, 2.0), (61, 42.5, 2.4), (58, 46, 2.6), (47, 49, 2.8), (39, 53, 4.0)],                    # right, and back again
    [(60, 44, 1.8), (67, 48, 2.6)],
    [(33, 40, 1.5), (18, 42, 1.8), (6, 45, 2.4), (9, 50, 2.6), (3, 56, 3.4), (-4, 62, 4)],         # left
    [(22, 49, 1.2), (14, 51, 1.3), (8, 51, 1.6)],
    [(50, 48.5, 1.6), (59, 52, 2.0), (67, 56, 3.0)],
]
FAR = {
    True: [[(47, 20, 0.8), (40, 21.2, 1.2), (50, 23, 1.5), (39, 25.5, 1.8), (24, 28, 2.0), (33, 31.5, 2.4), (45, 34.5, 2.8), (40, 38, 2.6)],
           [(50, 23, 0.9), (58, 25.5, 1.2), (50, 28.5, 1.4), (40, 30.5, 1.5), (34, 31.5, 1.6)],
           [(24, 28, 1.2), (15, 30.5, 1.4), (19, 34, 1.6), (29, 36, 1.7), (40, 38, 1.8)],
           [(47, 34, 1.4), (57, 35.5, 1.6), (55, 38.5, 1.7), (47, 39.5, 1.6)]],
    False: [[(45, 29, 0.8), (39, 30, 1.1), (47, 31.3, 1.4), (33, 33, 1.6), (29, 34.6, 1.8), (43, 36.5, 2.2), (40, 38, 2.6)],
            [(47, 31.3, 1.0), (57, 33, 1.2), (52, 35, 1.4), (44, 36.2, 1.5)],
            [(29, 34.6, 1.0), (20, 36, 1.2), (26, 38.5, 1.4), (33, 40, 1.5)]]}


def wet(art):
    """The pixels of the river."""
    out = set()
    for strand in FAR[art] + NEAR:
        way = ak.curve([p[:2] for p in strand], 24)
        for i, (x, y) in enumerate(way):
            j = min(i // 24, len(strand) - 2)
            w = strand[j][2] + (strand[j + 1][2] - strand[j][2]) * min(1, i / 24 - j)
            h = max(0.5, w * 0.34)
            for py in range(math.floor(y - h), math.ceil(y + h) + 1):
                for px in range(math.floor(x - w), math.ceil(x + w) + 1):
                    if ((px - x) / w) ** 2 + ((py - y) / h) ** 2 <= 1.0 or (abs(py - y) <= 0.5 and abs(px - x) <= w):
                        if 0 <= px < N and HORIZON[art] < py < N:
                            out.add((px, py))
    return out


def bars(art, water):
    """Gravel: what lies near the water, more of it the nearer it is to us."""
    out = set()
    for y in range(HORIZON[art] + 1, N):
        d = (y - HORIZON[art]) / (N - HORIZON[art])
        reach = 1.0 + 9.0 * d
        for x in range(N):
            if (x, y) in water:
                continue
            r = reach * (0.55 + 0.9 * vnoise(x, y * 2, (7.0, 6.0), 12))
            if any((x + i, y + j) in water for j in range(-2, 3) for i in range(-int(r), int(r) + 1)
                   if (i / r) ** 2 + (j / max(1, r * 0.36)) ** 2 <= 1):
                out.add((x, y))
    return out | {(x, y) for x in range(55, N) for y in range(52, N)} - water


def land(x, y, d):
    """Moss, russet and ochre in wide low drifts, crisp at their edges. d: 0 at the horizon, 1 at the panel's foot."""
    size = (7 + 9 * d, 2.0 + 4.0 * d)
    v = vnoise(x + 5 + 2.5 * y, y, size, 31) + 0.25 * (vnoise(x, y, (3, 1.6), 32) - 0.5)
    kind = 'ak_caribou_moss' if v < 0.42 else 'ak_caribou_ochre' if v < 0.6 else 'ak_caribou_russet'
    lift = round(3 * vnoise(x + 2 * y, y, (size[0] * 0.6, size[1] * 0.6), 33)) - 1
    return ak.hazed(tone(kind, 6.4 - 1.8 * d + 0.9 * lift), 0.5 * (1 - d) ** 1.6, '#F2E0B4')


def behind(art):
    f, h = ak.ground(SKY), HORIZON[art]
    if art:
        for (x, y), c in list(f.items()):           # the sun is low, off the left edge
            f[(x, y)] = mix(c, '#FFF8DC', 0.7 * max(0, 1 - math.hypot(x + 2, (y - 12) * 1.2) / 36) ** 1.3)
        bare = dict(f)
        far = peaks([(3, 11), (17, 8), (41, 6), (56, 10), (70, 9)], h, (0.0, 0.45), 4)
        # below the summits each row slips a little, or two mountains would meet along an upright line
        ak.lay(f, {(x, y): far.get((min(N - 1, max(0, x + round((y > 12) * (4 * vnoise(y, 0, 2.4, 9) - 2)))), y), c)
                   for (x, y), c in far.items()})
    else:
        bare = dict(f)
        ak.lay(f, peaks([(3, 17), (14, 25), (21, 26), (27, 25), (35, 26), (42, 25), (49, 26), (60, 15)], h, (0.0, 0.4), 4, slope=0.5))
    for x in range(N):                              # the far hills, low and bare, at the range's foot
        top = h - 1.2 - 1.6 * math.sin(x / 9 + 1) * (x < 40) - 1.0 * math.sin(x / 5.0)
        for y in range(max(round(top), 0 if art else 28), h + 1):
            f[(x, y)] = ak.hazed(tone('ak_caribou_moss', 5 + 1.5 * vnoise(x, y, (6, 2), 8)), 0.42, '#DCD8C0')
    for y in range(h + 1, N):
        for x in range(N):
            d, near = (y - h) / (N - 1 - h), (y - HORIZON[False]) / (N - 1 - HORIZON[False])
            f[(x, y)] = land(x, y, d + (near - d) * ease((y - 30) / 8))
    sky = {p for p in f if f[p] == bare[p]}
    water = wet(art)
    gravel = bars(art, water)
    for x, y in gravel:
        d = (y - h) / (N - 1 - h)
        s = 7.2 - 2.0 * d + 1.6 * (round(2 * vnoise(x, y, (6, 2), 14)) / 2 - 0.5) + 0.9 * (noise(x, y, 15) > 0.9) - 1.2 * (noise(x, y, 16) > 0.93) * d
        if (x, y + 1) in water:
            s -= 1.2
        f[(x, y)] = ak.hazed(tone('ak_caribou_gravel', s), 0.25 * (1 - d))
    for x, y in water:
        d = (y - h) / (N - 1 - h)
        streak = vnoise(x, y, (9, 1.3), 18)
        s = 8.0 - 1.6 * d + 3.2 * (streak - 0.5) + 0.6 * (1 - x / 32)
        if (x, y - 1) not in water and d > 0.2:
            s -= 2.6
        f[(x, y)] = tone('ak_caribou_silver', s)
    return f, water, sky


# ---- the caribou, facing right. R the sun's rim, l light, m middle, d dark, k darkest, w white rump, n N pale mane,
# h face, e eye, t muzzle, a A antlers, f F pale hoofs; the calf: c C q

CARIBOU = {'R': '#B8824C', 'l': '#7E4E34', 'm': '#5E3A2C', 'd': '#432A28', 'k': '#33202A', 'w': '#FFF6E2', 'n': '#F0D8AC',
           'N': '#C8A47C', 'h': '#6A4234', 'H': '#8A583C', 'e': '#1A1018', 'a': '#4A2A24', 'A': '#7C4C34', 't': '#D0AC88', 'f': '#B89474',
           'c': '#C08A58', 'C': '#9A6844', 'q': '#744A38'}
BULL = [".....A..A.A..",
        "....Aa.Aaa...",
        "....a....a...",
        "....aa...a.a.",
        ".....aa..aaa.",
        "......aaaa...",
        ".RRRRRRnhhh..",
        "wllllllnnhehh",
        "wlllllmnn.htt",
        "wmmmmmmnN....",
        ".mddddmmN...."]
COW = ["....A..A...",
       "...Aa.a....",
       "...a.......",
       "...aa..aa..",
       "....aaaa...",
       ".RRRRnhhh..",
       "wllllnnhehh",
       "wllllmnn.tt",
       "wmmmmmnN...",
       ".mddmm....."]
# the mother looks back over her shoulder for the calf
COW_BACK = ["....aaa.a..",
            "......aaa..",
            "........a..",
            ".......aa..",
            "....HHHa...",
            "..HHeHHn...",
            "..ttHHHnN..",
            ".....nnnN..",
            "wRRRRRnnN..",
            "wlllllmnn..",
            "wmmmmmmnN..",
            ".mddmmm...."]
# half way round: the head up and foreshortened
COW_TURN = ["....aaa....",
            "...a.......",
            "...aa..a...",
            "....aaaa...",
            ".....HHH...",
            "....nHeHH..",
            "....nnHtt..",
            ".....nnnN..",
            "wRRRRRnnN..",
            "wlllllmnn..",
            "wmmmmmmnN..",
            ".mddmmm...."]
# the ones on the farther crossing, smaller
BULL_FAR = ["....AAA....",
            "...a.......",
            "...aa...a..",
            "....aa.aa..",
            "......aa...",
            ".RRRRRnhh..",
            "wlllllnheht",
            "wmmmmmnn.t.",
            ".mddmmN...."]
COW_FAR = ["...A.A...",
           "...aa....",
           "...a..a..",
           "....aaa..",
           ".RRRRnh..",
           "wllllnhet",
           "wmmmmnn..",
           ".mddmN..."]
# two held poses each: the legs spread, and the legs gathered under the body
LEGS = {13: ([".dd....ddd...", "dd.k...d.k...", "d..k..d..k...", "f..f..f..f..."],
             [".ddk...ddk...", "..dk...dk....", "..dk...dk....", "..ff...ff...."]),
        11: ([".dd..ddd...", "d..k.d.k...", "d..kd...k..", "f..ff...f.."],
             [".ddk.ddk...", "..dk..dk...", "..dk..dk...", "..ff..ff..."])}
LEGS_FAR = ([".dd.dd.....", "d..kd.k....", "f..ff..f..."], [".dk.dk.....", ".dk.dk.....", ".ff.ff....."])
CALF = [".....q..",
        "....cec.",
        "....cctq",
        ".ccccc..",
        "wcccCc..",
        ".CCCC..."]
CALF_SNIFF = [".cccc...",
              "wccccc..",
              ".CCCCcc."]
CALF_LEGS = (["q.q.q.q.", "q..qq..q", "q..qq..q"], [".qq.qq..", ".qq.qq..", ".qq.qq.."])
CALF_STAND = [".q.qq.q.", ".q.q..q.", ".q.q..q."]
CALF_SNIFFS = ["q..qq.ce", "q..qq..q", "q..qq..."]
CALF_LEAP = [".....q...",
             ".....ccc.",
             ".....cect",
             ".cccccctt",
             "wcccCCq..",
             "qqCCC.qq.",
             "q........"]

# the herd behind, going the other way, by length in pixels
FAR_HERD = {2: (["dd"],) * 2,
            3: (["a..", "hll", ".dd"], ["a..", "hll", ".d."]),
            4: (["aa..", "hmll", ".d.d"], ["aa..", "hmll", ".dd."]),
            5: (["aa...", "..a..", "hnllw", ".mmm.", ".d.d."], ["aa...", "..a..", "hnllw", ".mmm.", "..dd."]),
            6: ([".aa...", "...a..", "hnaRR.", "t.nllw", "..mmm.", ".d..d."], [".aa...", "...a..", "hnaRR.", "t.nllw", "..mmm.", "..dd.."]),
            7: ([".aa....", "...a...", ".aaa...", "hhnRRR.", "t.nlllw", "..mmmm.", "..d..d.", ".d...d."],
                [".aa....", "...a...", ".aaa...", "hhnRRR.", "t.nlllw", "..mmmm.", "..d.d..", "..d.d.."])}
PATH = {True: [(61, 18.5), (52, 20), (44, 22.5), (31, 24.5), (18, 27.5), (4, 31), (-9, 33.5)],
        False: [(62, 28.6), (51, 30.8), (40, 32), (28, 31.2), (16, 32.8), (5, 32.4), (-9, 33)]}
SHIFT = 3                       # so many places each of them moves up in a loop


def places(art):
    """The far herd's places, far to near, as a function from a number (0, 1, 2 ...) to (x, row, length)."""
    way = ak.curve(PATH[art], 40)
    run = [0.0]
    for (a, b), (c, d) in zip(way, way[1:]):
        run.append(run[-1] + math.hypot(c - a, d - b))
    grow = (5.9 if art else 3.5) / run[-1]         # on the face they stay small, clear of the near herd's antlers

    def at(u):                      # each place is 1.75 lengths on from the one before it
        s = (1.7 / grow) * (math.exp(1.75 * grow * u) - 1)
        if s >= run[-1]:
            return None
        i = next(i for i, r in enumerate(run) if r >= s)
        return way[i][0], way[i][1], 1.7 + grow * s
    return at


AT = {art: places(art) for art in (True, False)}


def far_herd(f, worth, k, art):
    for i in range(-SHIFT, 24):
        u = i + SHIFT * even(k) / ak.FRAMES
        got = AT[art](u + 0.16 * math.sin(2.1 * (i % SHIFT))) if u >= 0.25 else None
        if not got:
            continue
        x, y, size = got
        long = max(2, min(7, round(size)))
        x, foot = round(x), round(y + (0.4 if size < 3 or not art else 0.9) * math.cos(2.1 * (i % SHIFT)))
        rows = FAR_HERD[long][x // 2 % 2]
        legend = {c: ak.hazed(v, 0.34 * (7 - long) / 5, '#E8D4B0') for c, v in CARIBOU.items()}
        ak.place(f, worth, rows, legend, x, foot - len(rows) + 1)


# ---- the near herd: everything steps on even frames, so s counts pairs of frames, 0 to 23

ROUND = 72                      # columns the near herd walks in a loop: each takes the place of one just like it
BACK, FRONT = 44, 61            # the rows their feet are on
MOTHER = [-4 + 4 * s for s in range(9)] + [28] * 6 + [32 + 4 * s for s in range(9)]
CALF_X = [-18, -14, -9, -5, 0, 4, 9, 14, 14, 14, 14, 13, 13, 15, 18, 21, 24, 25, 30, 35, 40, 44, 48, 51]
CALF_UP = {13: 2, 14: 4, 15: 3}


def wade(f, worth, body, legs, x, foot, water, pose):
    """An animal with its feet on row `foot`; where its legs stand in water their last two rows are under it, with
    a ring of light round each."""
    top = foot - len(legs) - len(body) + 1
    in_water = {}
    for c in range(len(legs[0])):
        in_water[c] = all((x + c + i, foot) in water for i in (-1, 1)) or not 0 < x + c < N - 1
    line = foot - 1
    feet = [c for c, ch in enumerate(legs[-1]) if ch != '.' and in_water[c]]
    for c in feet:
        outer = c in (feet[0], feet[-1])
        for i, light in ((-1, 0.75), (0, 0.9), (1, 0.75)):
            p = (x + c + i, line)
            if p in water:
                f[p] = mix(f[p], '#FFFEF4', light if outer else 0.3)
        for i in (-1, 0, 1):
            p = (x + c + i - pose, line + 1)
            if outer and p in water:
                f[p] = mix(f[p], '#4C7C98', 0.4)
    ak.place(f, worth, legs, CARIBOU, x, foot - len(legs) + 1, where=lambda a, b: b < line or not in_water.get(a - x, False))
    return ak.place(f, worth, body, CARIBOU, x, top, eyes='e', head='hHntaA')


def near_herd(f, worth, k, art, water):
    s = even(k) // 2
    for i, off in enumerate((20, 44, 68)):
        for lap in (-ROUND, 0):
            x = (off + 3 * s) % ROUND + lap
            if -13 < x < N:
                wade(f, worth, (COW_FAR, BULL_FAR, COW_FAR)[i], LEGS_FAR[(s + i) % 2], x, BACK + (i == 1), water, s % 2)
    for lap in (-ROUND, 0):
        x = (29 + 3 * s) % ROUND + lap
        if -13 < x < N:
            wade(f, worth, BULL, LEGS[13][s % 2], x, FRONT, water, s % 2)
    for lap in (0, ROUND):
        x = MOTHER[s] + lap
        waits = 8 <= s <= 14
        if -11 < x < N:
            wade(f, worth, COW_TURN if s == 9 else COW_BACK if 10 <= s <= 14 else COW, LEGS[11][1 if waits else s % 2], x, FRONT, water, 0 if waits else s % 2)
        x = CALF_X[s] + lap
        if -8 < x < N:
            if s in CALF_UP:
                ak.place(f, worth, CALF_LEAP, CARIBOU, x, FRONT - CALF_UP[s] - len(CALF_LEAP) + 1, eyes='e', head='cq')
            elif 7 <= s <= 12:
                wade(f, worth, CALF_SNIFF if s in (9, 10) else CALF, CALF_SNIFFS if s in (9, 10) else CALF_STAND, x, FRONT, water, 0)
            else:
                wade(f, worth, CALF, CALF_LEGS[s % 2], x, FRONT, water, s % 2)


# ---- light on the water, splashes, the cloud's shadow

def glints(f, k, water, art):
    spots = sorted(p for p in water if (p[0] + 1, p[1]) in water and (p[0] - 1, p[1]) in water and noise(*p, 61) > 0.955)
    for i, (x, y) in enumerate(spots):
        age = (even(k) - 2 * int(24 * noise(i, 3, 62))) % ak.FRAMES
        a = {0: 0.5, 2: 1.0, 4: 1.0, 6: 0.5}.get(age, 0)
        for dx, share in ((-1, 0.6), (0, 1), (1, 0.6)):
            if a:
                f[(x + dx, y)] = mix(f[(x + dx, y)], '#FFFFF8', a * share)


def shadow(f, k, art, sky):
    """One cloud's shadow over the far hills, from left to right."""
    at = -24 + 112 * (even(k) - 2) / 44
    top, foot = HORIZON[art] - (9 if art else 1), HORIZON[art] + 7
    for y in range(top, foot + 1):
        for x in range(N):
            u = (x + 1.2 * (y - foot) - at) / (15 + 5 * vnoise(x, y, (9, 3), 71))
            if abs(u) < 1 and (x, y) not in sky:
                a = math.cos(math.pi * u / 2) ** 2 * min(1, (foot + 1 - y) / 4)
                f[(x, y)] = mix(f[(x, y)], '#5C6484', 0.36 * a)


# (frame, x, row, drops, reach, height): the mother steps in, the calf comes down and splashes on, the bull follows
SPLASH = ak.spray([(14, 30, 60, 5, 5, 4), (32, 29, 60, 11, 10, 9), (34, 32, 60, 6, 8, 5), (42, 27, 60, 5, 5, 4)])
RINGS = {16: (28, 5, 0.9), 17: (28, 7, 0.8), 18: (28, 9, 0.6), 19: (28, 11, 0.4)}
_STILL = {}


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = behind(art)
    still, water, sky = _STILL[art]
    f, worth = dict(still), {}
    shadow(f, k, art, sky)
    glints(f, k, water, art)
    far_herd(f, worth, k, art)
    near_herd(f, worth, k, art, water)
    for (x, y), a in SPLASH[even(k)].items():          # each drop white over a blue one, to show on silver water
        for c, j in (('#4C8CB0', 1), ('#FFFFF8', 0)):
            if (x, y + j) in f and not (j and (x, y + j) in SPLASH[even(k)]) and (x, y + j) not in worth:
                f[(x, y + j)] = mix(f[(x, y + j)], c, a if not j else 0.4 * a)
    s = even(k) // 2
    if s in RINGS:                                      # and the ring that runs out from where the calf came down
        cx, half, light = RINGS[s]
        for i in range(-half, half + 1):
            p = (cx + i, 62 if abs(i) < half - 1 else 61)
            if p in water and p not in worth:
                f[p] = mix(f[p], '#FFFFF8', light)
    return f, worth


KEYS = [0, 12, 18, 24, 28, 32, 36, 44]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
