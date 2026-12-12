"""puffins: Puffins, the fifth of Alaska. A craggy sea stack stands out of a blue summer swell on a wide, clear morning,
its ledges green with grass and spotted with flowers, white surf round its foot. Two more stacks and a low snowy coast
fade into the haze behind it. Puffins crowd every ledge: horned ones with white fronts, and tufted ones with dark fronts
and pale yellow tufts.

The story, once a loop: the swell comes and goes, and heads turn. A puffin flutters in from the sea with three silver
fish across its bill, wobbles as it lands, and shuffles its neighbours along the ledge; the last of them hops up on a
rock, and is indignant. The new one waddles to its burrow, ducks in with the fish, and comes out without them. It waddles
to the edge and drops away to the sea, and the others shuffle back as the loop joins.

The birds are put together from a head, a body and feet, each a small grid, so that every bird has its own pose
and a head turns on its own. All of them are drawn facing left, as `bird` places them, and mirrored to face right. The
flier is always side on, its wings swept back or down, and never spread on both sides.

How it is kept calm. Everything changes on even frames only, so each pose lasts two frames. The swell is a slow band in
close tones. The surf grows in three steps and drains in five."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'puffins'
META = {"title": "Puffins", "category": "nature",
        "description": "A sea stack crowded with puffins stands over a blue summer swell, and one comes home with three "
                       "silver fish. #alaska #puffin #pixelart"}

ak.register_ramps({name: ak.make_ramp(keys) for name, keys in {
    'ak_puffins_sea': ['#0F2E60', '#1B5490', '#3484BA', '#74B8D6', '#D4EEF0'],
    'ak_puffins_rock': ['#2A2A44', '#504E66', '#82767E', '#B8A294', '#F2DCB4'],
    'ak_puffins_turf': ['#1C4038', '#34683C', '#649840', '#A8C450', '#ECEC90']}.items()})

# rows, for the art version and the face: the ledge the story happens on (where feet stand), the horizon, the rock's foot
LEDGE = {True: 37, False: 42}
HORIZON = {True: 42, False: 45}
FOOT = {True: 56, False: 58}


# ---- the puffins. K black, k its sheen, W white, w its shade, e eye, Y O R the bill from root to tip, F feet,
#      T t a tuft, D a tufted puffin's dark front, S silver fish, B its blue back

PUFFIN = {'K': '#1C1C32', 'k': '#4C5070', 'D': '#45425E', 'W': '#FFFBEE', 'w': '#C6CAD8', 'e': '#14142A', 'Y': '#FFD040', 'O': '#FF8A1C',
          'R': '#E03A1A', 'F': '#FF7A1C', 'T': '#FFF2A0', 't': '#E6C860', 'S': '#F0F6FA', 'B': '#4C7CA8'}
HEADS = {
    'level': ["..KKKK..",
              ".OWWWKK.",
              "ROYWeWK.",
              "ROYWWKK.",
              ".OKKKKk."],
    'up':    [".O.KKK..",
              "ROWWWKK.",
              "OOYWeWK.",
              ".YWWWKK.",
              "..KKKKk."],
    'cross': [".OKKKK..",            # its bill open: indignant
              "ROWWeKK.",
              ".RYWWWK.",
              "ROYWWKK.",
              ".OKKKKk."],
    'tuft':  ["..KKKK...",
              ".OWWKTT..",
              "ROYWeKTT.",
              "ROYWWKKT.",
              ".OKKKKk.t"],
    'tuft up': [".O.KKK...",
                "ROWWKTTT.",
                "OOYWeKKTT",
                ".YWWKKK.t",
                "..KKKKk.."],
    'fish':  ["........KKKK..",        # six columns wider, at the bill's side: three fish fanned out, heads outward
              ".......OWWWKK.",
              "......ROYWeWK.",
              "....BBROYWWKK.",
              "..BSSSOKKKKk..",
              ".eSSBBBBw.....",
              "..BBSSSBw.....",
              "..eSSBBBB.....",
              "....eSSSB....."]}
BODIES = {
    'plain': [".KWWWKKk",
              ".WWWWWKk",
              ".WWWWWKK",
              "..WWwKK."],
    'round': ["KWWWWKKk",
              "WWWWWWKk",
              "WWWWWWKK",
              ".WWWwKK."],
    'wing':  [".KWWWKKKKK",            # one wing lifted behind, in a stretch
              ".WWWWWKKKKK",
              ".WWWWWKK..K",
              "..WWwKK."],
    'dark':  [".DDDDKKk",
              "DDDDDDKk",
              "DDDDDDKK",
              ".DDDDKK."],
    'dark wing': [".DDDDKKKKK",
                  "DDDDDDKKKKK",
                  "DDDDDDKK..K",
                  ".DDDDKK."]}
FEET = {'stand': "..F..F..", 'left': ".F..F...", 'right': "...F..F.", 'close': "...FF...", 'air': "...F.F.."}
SMALL = {        # the birds further off
    'level': ["..KKKK.",
              ".OWWWK.",
              "ROWeWKK",
              ".OWWWKK",
              "..KKKKk",
              ".WWWWKk",
              ".WWWKK.",
              "..F.F.."],
    'up': [".OKKKK.",
           "ROWWWK.",
           ".OWeWKK",
           "..WWWKK",
           "..KKKKk",
           ".WWWWKk",
           ".WWWKK.",
           "..F.F.."],
    'back': [".KKKK..",
             ".KWWWO.",
             ".KWeWOR",
             ".KWWWO.",
             "..KKKKk",
             ".WWWWKk",
             ".WWWKK.",
             "..F.F.."],
    'dark': ["..KKKT.",
             ".OWWTTT",
             "ROWeWTt",
             ".OWWWKt",
             "..KKKKk",
             ".DDDDKk",
             ".DDDKK.",
             "..F.F.."],
    'dark back': [".TKKK..",
                  "TTTWWO.",
                  "tTWeWOR",
                  "tKWWWO.",
                  "..KKKKk",
                  ".DDDDKk",
                  ".DDDKK.",
                  "..F.F.."]}
# the flier, facing right: wings swept up and back, then down; FISH goes under its bill on the way in
FLIGHT = {
    'up':   ["....KKK......",
             "....kKKK.....",
             ".....kKKK....",
             "......KKKKKK.",
             ".....KKKWWWKO.",
             ".KKKKKKKWeWYOR",
             "KKKKKKKKWWWYOR",
             "..KWWWWKKKKKO.",
             "....WWWWw.....",
             "...FF........."],
    'down': [".........KKKK.",
             "........KWWWKO.",
             "KKKKKKKKKWeWYOR",
             ".KKKKKKKKWWWYOR",
             "..WKkKKKKKKKKO.",
             "...WkKKKWWw....",
             "..FFkKKK.......",
             "....KKK........",
             "....KK........."]}
FISH = ["...BB....",
        "..OSSSB..",
        ".BBBBSSe.",
        ".BSSSBB..",
        "BBBBSSe..",
        "BSSSe...."]
LANDING = [".KK.........",       # feet first, its wings held up behind it
           ".kKK..KKKK..",
           "..kKKKKWWWO.",
           "...KKKWeWYOR",
           "...KKKWWWYOR",
           "...kKKKKKO..",
           "...KKWWWW...",
           "...KWWWWW...",
           "....wWWW....",
           ".....F.F...."]
BACK = ["..KKKK..",              # seen from behind as it ducks into the burrow
        ".KKKKKK.",
        ".KKkkKK.",
        "KKKkkKKK",
        "KKKKKKKK",
        ".KKKKKK.",
        "..wWWw..",
        "..F..F.."]
GOING = [".kkkk.",               # and all but gone
         "kKKKKk",
         "KKKKKK",
         ".F..F."]


def over(*parts):
    """Grids laid over one another, each (rows, dx, dy): one {(column, row): character}."""
    out = {}
    for rows, dx, dy in parts:
        for (i, j), ch in ak.sprite(rows, {c: c for c in PUFFIN}, dx, dy).items():
            out[(i, j)] = ch
    return out


def standing(head, body, feet='stand', turned=False, dx=0, dy=0):
    """A puffin facing left on its feet, its feet at row 0. turned: its head looks back over its shoulder;
    (dx, dy): how far its head leans."""
    rows = HEADS[head]
    if turned:
        rows = [row.ljust(8, '.')[7::-1] if len(row) <= 8 else row.ljust(9, '.')[::-1] for row in rows]
    off = -1 if turned and len(HEADS[head][0]) > 8 else -6 if head == 'fish' else 0
    return over((BODIES[body], 0, -4), ([FEET[feet]], 0, 0), (rows, dx + off, -9 + dy))


def put(f, worth, px, x, y, flip=False, where=None, wide=8):
    """Lay a bird with its left column at x and its feet at row y."""
    if flip:
        px = ak.mirror(px, wide)
    for (i, j), ch in px.items():
        p = (x + i, y + j)
        if p in f and (where is None or where(*p)):
            f[p] = PUFFIN[ch]
            worth[p] = ak.EYES if ch == 'e' else ak.HEAD


def grid(rows):
    return over((rows, 0, 1 - len(rows)))


# ---- the stack

def jag(y, side, seed):
    """How far a crag's edge stands out at row y: it goes in steps, as broken rock does."""
    n = int((y + 5 * noise(side, 1, seed)) / 3.6)
    return 3.4 * (noise(side, n, seed + 1) - 0.45)


def block(f, x0, x1, top, bottom, seed, light=0.0, flare=0.12, wide=(3, 6)):
    """A crag from its top, top(x), down to row `bottom`: upright slabs of unlike width, each with a sunlit left side
    and a shaded right one, broken off at a slant, and a ridge that parts the crag's sunny side from its far one."""
    edges, x, i = [], x0 - 8, 0
    while x < x1 + 9:
        edges.append(x)
        x += wide[0] + int((wide[1] - wide[0] + 1) * noise(i, 3, seed))
        i += 1
    for y in range(0, bottom + 1):
        for x in range(max(0, x0 - 8), min(N, x1 + 9)):
            down = y - top(x)
            if down < 0:
                continue
            rough = min(1.0, down / 3)
            l = x0 - flare * down - jag(y, 0, seed) * rough
            r = x1 + flare * down + jag(y, 1, seed) * rough
            if not l <= x <= r:
                continue
            lean = x + 2.4 * (vnoise(x * 0.15, y, 5.0, seed + 4) - 0.5) + 0.14 * down
            n = max(j for j, e in enumerate(edges) if e <= max(lean, edges[0]))
            e0 = edges[n]
            e1 = edges[n + 1] if n + 1 < len(edges) else e0 + 5
            u = (lean - e0) / (e1 - e0)
            part = (y - 0.8 * (x - e0) + 9 * noise(n, 5, seed)) / (7.0 + 6 * noise(n, 6, seed))    # where it breaks
            s = 7.4 if u < 0.45 else 6.1 if u < 0.8 else 4.6
            s += 2.2 * (noise(n, int(part), seed + 7) - 0.5)
            s += 1.0 * (part % 1 < 0.12)
            across = (x - l) / max(1, r - l) + 0.25 * (vnoise(3, y, 4.0, seed + 9) - 0.5)
            s -= 2.4 * (across > 0.62) + 0.8 * (across > 0.85)                                         # away from the sun
            s += light - 1.0 * ak.ease((y - bottom + 7) / 7)
            f[(x, y)] = tone('ak_puffins_rock', max(1.2, s))


def turf(f, x0, x1, top, seed, deep=2.0):
    """Grass on a ledge, hanging over it in unlike tongues, and thin or worn away in places."""
    for x in range(max(0, x0), min(N, x1 + 1)):
        t = top(x)
        hang = max(1, round(deep + 4.6 * (vnoise(x, 2, 1.7, seed) - 0.5)))
        sun = 1.4 * (0.5 - (x - x0) / max(1, x1 - x0))
        for j in range(hang):
            p = (x, t + j)
            if p in f:
                f[p] = tone('ak_puffins_turf', 7.6 - 4.4 * j / (hang + 0.6) + sun + 1.6 * (vnoise(x, j, 1.6, seed + 1) - 0.5))


def blades(f, x0, x1, top, seed):
    """Single blades of grass that stand up from a ledge here and there."""
    for x in range(x0, x1 + 1):
        if noise(x, 8, seed) > 0.72 and (x, top(x) - 1) in f:
            f[(x, top(x) - 1)] = tone('ak_puffins_turf', 6.2 + 2.0 * noise(x, 9, seed))


def flowers(f, spots):
    """Small flowers, two pixels each, the right one in shade, on (column, row, colour)."""
    for x, y, c in spots:
        for i, shade in ((0, 0.0), (1, 0.22)):
            if (x + i, y) in f:
                f[(x + i, y)] = mix(c, '#7C5C90', shade)


def burrow(f, x, y):
    """A hole under a hump of turf, its floor at row y: x is its left side."""
    for i in range(-5, 13):
        u = (i - 3.5) / 8.5
        crown = round(y - 9.6 + 9.2 * abs(u) ** 2.2 + 0.9 * (vnoise(x + i, 3, 2.0, 15) - 0.5))
        for j in range(crown, y + 1):
            f[(x + i, j)] = tone('ak_puffins_turf', 7.7 - 0.55 * (j - crown) - 1.8 * max(0, u)
                                 + 1.6 * (vnoise(x + i, j, 1.8, 14) - 0.5))
    for (i, j) in HOLE:
        f[(x + i, y + j)] = DARK[0] if i < 6 and j > -6 else DARK[1]


HOLE = [(i, j) for j in range(-6, 1) for i in range(8)
        if not (j == -6 and i in (0, 1, 6, 7)) and not (j == -5 and i in (0, 7))]
DARK = ('#33233A', '#57424C')
HOLE_X = 30
NICHE = (44, 24)            # a small hole high in the rock, on the art version: its left side and its floor


def line_of(points):
    """A top through (column, row) corners."""
    def at(x):
        for (xa, ya), (xb, yb) in zip(points, points[1:]):
            if x <= xb:
                return round(ya + (yb - ya) * max(0, x - xa) / max(1, xb - xa))
        return points[-1][1]
    return at


WHITE, PINK, GOLD = '#FFF8EC', '#F884B4', '#FFE05C'


def stack(f, art):
    y, foot = LEDGE[art] + 1, FOOT[art]
    if art:
        block(f, 52, 57, line_of([(48, 15), (51, 10), (53, 5), (54, 3), (56, 6), (57, 11), (60, 17)]), 40, 21, 0.2, 0.10)
        top = line_of([(31, 16), (34, 13), (52, 13)])
        block(f, 34, 53, top, 40, 5, 0.1, 0.10)
        turf(f, 33, 52, top, 3, 2.2)
        blades(f, 34, 52, top, 2)
        top = line_of([(51, 23), (54, 24), (60, 24), (63, 26)])
        block(f, 52, 61, top, 44, 8, 0.1, 0.10)
        turf(f, 52, 62, top, 9, 1.8)
        top = line_of([(28, 29), (31, 25), (40, 25), (43, 28)])
        block(f, 31, 41, top, 40, 11, 0.4, 0.10)
        turf(f, 29, 42, top, 12, 1.8)
        blades(f, 36, 43, top, 5)
        x0, y0 = NICHE
        for i in range(7):
            for j in range(-5 + (i in (0, 6)) + (i in (0, 1, 5, 6)), 1):
                f[(x0 + i, y0 + j)] = DARK[0]
        turf(f, x0 - 1, x0 + 8, lambda x: y0 + 1, 41, 1.8)
        flowers(f, [(35, 13, PINK), (51, 14, WHITE), (32, 26, GOLD), (39, 25, WHITE), (60, 25, PINK), (45, 25, GOLD)])
    else:
        top = line_of([(50, 24), (54, 20), (56, 15), (63, 15)])
        block(f, 56, 66, top, 50, 8, 0.6, 0.22)
        turf(f, 56, 63, top, 9, 2.0)
        top = line_of([(38, 37), (42, 33), (46, 32), (49, 28), (53, 26), (57, 26), (63, 31)])
        block(f, 42, 62, top, 50, 11, 0.4, 0.2)
        turf(f, 39, 58, top, 4, 2.0)
        flowers(f, [(57, 16, PINK), (62, 15, WHITE), (44, 33, GOLD), (48, 30, WHITE), (54, 26, PINK)])
    edge = line_of([(13, y + 3), (16, y), (63, y)])
    block(f, 17, 61, edge, foot + 1, 16, 0.3, 0.12)
    block(f, 52, 62, lambda x: y - 3, y + 2, 19, 0.6, 0.0)
    burrow(f, HOLE_X, y - 1)
    turf(f, 15, 52, edge, 17, 2.3)
    turf(f, 52, 63, lambda x: y - 3, 18, 1.8)
    blades(f, 16, 51, edge, 7)
    flowers(f, [(17, y + 1, WHITE), (24, y, PINK), (28, y + 1, GOLD), (41, y + 1, WHITE), (47, y, PINK), (50, y + 1, GOLD),
                (27, y - 4, WHITE), (35, y - 9, PINK), (31, y - 9, GOLD), (54, y - 2, WHITE), (60, y - 3, PINK)])


def shelves(f, art):
    """The low rocks in front, where the surf runs."""
    y = LEDGE[art] + 12
    top = line_of([(41, y + 4), (45, y), (63, y)])
    block(f, 45, 64, top, FOOT[art] + 2, 31, 0.5, 0.1)
    turf(f, 44, 63, top, 33, 1.5)
    flowers(f, [(46, y, WHITE), (54, y + 1, PINK), (61, y, GOLD)])
    if art:
        top = line_of([(15, y + 3), (19, y), (27, y), (31, y + 5)])
        block(f, 19, 27, top, FOOT[art] + 1, 37, 0.9, 0.25)
        turf(f, 18, 28, top, 34, 1.4)
        flowers(f, [(20, y, GOLD), (27, y + 1, WHITE)])


FAR_STACKS = [      # (corners as column and rows above the horizon, how far, seed): a tall one, and one beyond it
    ([(-4, -0.5), (-3, 6), (-1, 8.6), (0.6, 8.2), (1.6, 5.6), (2.6, 4.8), (3.8, -0.5)], 0.58, 4),
    ([(2.5, -1.5), (4, 5), (4.4, 10), (5.6, 14.5), (6.4, 16.8), (9, 15.6), (10.4, 13.6), (10.6, 9.6), (12.6, 8.6), (13.2, 4), (15, -1.5)], 0.40, 2)]


def far_stack(f, corners, far, seed, h):
    """A stack miles off in the haze: a sunny side, a shaded side, and a little green on top."""
    inside = set(ak.polygon([(x, h - up) for x, up in corners]))
    for x, y in inside:
        row = [i for i, j in inside if j == y]
        u = (x - min(row) + 0.5) / len(row) + 0.45 * (vnoise(x, y, (2.0, 3.5), seed) - 0.5)
        c = tone('ak_puffins_rock', 8.4 if u < 0.45 else 5.0 if u < 0.8 else 3.8)
        if (x, y - 1) not in inside and y < h - 4:
            c = tone('ak_puffins_turf', 6.6)
        f[(x, y)] = ak.hazed(c, far + 0.14 * (1 - (h - y) / 17), '#C6DFE8')


def cloud(f, x0, x1, y, seed):
    """A long thin cloud with a level foot, melting at its ends."""
    for x in range(x0, x1 + 1):
        u = (x - x0) / (x1 - x0)
        high = 3.4 * math.sin(math.pi * u) ** 0.7 * (0.45 + 0.8 * vnoise(x, 5, 3.2, seed))
        for j in range(4):
            if j < high and (x, y - j) in f:
                f[(x, y - j)] = mix(f[(x, y - j)], '#FFF9EA', min(1, high - j) * (0.5 + 0.12 * j) * min(1, 3 * u, 3 - 3 * u))


def behind(art):
    """All that stands still: sky, coast, far stacks, and the great stack with nothing in front of it."""
    f, h = ak.ground(ak.SKIES['open sea']), HORIZON[art]
    if art:
        cloud(f, -6, 21, 11, 3)
        cloud(f, 8, 33, 20, 8)
    ak.lay(f, ak.far_range([(-2, h - 8), (9, h - 6), (19, h - 10), (33, h - 5), (46, h - 7)], h - 1, snowline=h - 3, slope=0.45,
                           haze='#CFE2E6', air=(0.30, 0.62), seed=6))
    return f


# ---- the sea

def sea(f, k, art):
    """The swell: broad bands, close together at the horizon and wide near us, sliding slowly to the shore."""
    h = HORIZON[art]
    for y in range(h, N):
        d = (y - h + 0.5) / (N - h)
        band = 2.1 * math.log(1 + 7 * d)
        for x in range(N):
            turn = band + 0.35 * math.sin(x / 9 + 3 * d) + x / 70 - 3 * k / ak.FRAMES
            s = math.sin(2 * math.pi * turn)
            fine = vnoise(x + 4 * s, y, (6 - 2 * (1 - d), 1.3), 41) - 0.5
            f[(x, y)] = tone('ak_puffins_sea', 6.3 - 2.4 * d ** 0.7 + (0.6 + 0.8 * d) * s + 1.3 * fine)


SURGE = (0.30, 0.68, 1.0, 0.84, 0.64, 0.44, 0.26, 0.10)        # up in three steps, down in five; three times a loop


def waterline(x, art):
    """The last row of rock at column x."""
    return FOOT[art] + round(1.3 * math.sin(x / 4.6) + 0.7 * (x > 42))


def surge(x, k):
    """How high the surf stands at column x, 0..1; it runs along the rock from the left."""
    return SURGE[(k // 2 - round(x / 22)) % len(SURGE)]


def surf(f, k, art):
    """White water at the foot of the stack: it slides up the rock, leaves it wet, and drains in threads."""
    for x in range(7, N):
        ends = ak.ease((x - 7) / 9)
        foot, up = waterline(x, art), surge(x, k)
        reach = 1.4 + 5.6 * vnoise(x, 1, 2.3, 51) ** 1.5
        high = 0.6 + reach * up
        for j in range(round(reach) + 3):                       # wet rock, up to where the highest wave comes
            p = (x, foot - j)
            if x >= 15 and p in f:
                f[p] = mix(f[p], '#2A3658', 0.40 * min(1, (reach + 3 - j) / 3))
        for j in range(-5, round(high) + 1):
            p = (x, foot - j)
            if p not in f or (j > 0 and x < 14):
                continue
            if j <= 0:                                          # foam lying on the water in front
                lace = vnoise(x, foot - j, (3.0, 1.3), 57)
                a = ends * max(0.0, min(1.0, 1.35 + 0.25 * j + 0.35 * up - 1.15 * lace))
                f[p] = mix(f[p], tone('ak_foam', 8.6 - 1.2 * lace), 0.92 * a)
            else:
                thread = vnoise(x, (foot - j) * 0.3, 1.3, 53)
                s = 9.8 - (0 if j > high - 1 else 1.2 + 6.0 * thread * (0.6 + 0.4 * (1 - up)))
                f[p] = mix(f[p], tone('ak_foam', s), ends * (1 if j > high - 1 else 0.96 - 0.5 * max(0, thread - 0.45)))


SPRAY = {art: ak.spray([(at + late, x, FOOT[art] - 3, drops, reach, high) for at in (4, 20, 36)
                        for late, x, drops, reach, high in ((0, 15, 5, 9, 11), (2, 17, 4, 12, 7))], seed=21) for art in (True, False)}


# ---- the birds' parts in the story: [(first frame, what), ...]

HOME = 15                   # where the flier lands
# frame: (pose, left column, rows above the ledge)
COMES = [(6, 'down', -9, -3), (8, 'up', -4, 1), (10, 'down', 0, 5), (12, 'up', 4, 5), (14, 'land', HOME, 0), (16, 'back', HOME, 0),
         (18, 'fore', HOME + 1, 0), (20, 'stand', HOME + 2, 0), (22, 'left', HOME + 6, 0), (24, 'right', HOME + 9, 0),
         (26, 'duck', HOLE_X, 0), (28, 'in', HOLE_X, 0), (30, None, 0, 0), (34, 'peep', HOLE_X, 0),
         (36, 'out', HOLE_X - 4, 0), (38, 'walk', HOLE_X - 10, 0), (40, 'edge', HOME, 0),
         (42, 'up off', 4, -3), (44, 'down off', -2, -8), (46, 'up off', -9, -11), (48, None, 0, 0)]


def flier(f, worth, k, art):
    if k < COMES[0][0]:
        return
    pose, x, up = [c[1:] for c in COMES if c[0] <= k][-1]
    y = LEDGE[art] - up
    mouth = [(HOLE_X + i, LEDGE[art] + j) for i, j in HOLE]
    if pose in ('up', 'down'):
        wing = grid(FLIGHT[pose])
        fish = over((FISH, 11 if pose == 'up' else 12, -3 if pose == 'up' else -5))
        put(f, worth, {**fish, **wing}, x, y)
    elif pose in ('up off', 'down off'):
        put(f, worth, grid(FLIGHT[pose.split()[0]]), x, y, flip=True, wide=14 if pose == 'up off' else 15)
    elif pose == 'land':
        put(f, worth, {**over((FISH, 9, -5)), **grid(LANDING)}, x, y)
    elif pose == 'back':
        put(f, worth, standing('fish', 'wing', 'close', dx=1, dy=0), x, y, flip=True)
    elif pose == 'fore':
        put(f, worth, standing('fish', 'wing', 'stand', dx=-1, dy=1), x, y, flip=True)
    elif pose in ('stand', 'left', 'right'):
        put(f, worth, standing('fish', 'plain', pose), x, y, flip=True)
    elif pose == 'duck':
        put(f, worth, grid(BACK), x, y)
    elif pose == 'in':
        put(f, worth, grid(GOING), x + 1, y - 1, where=lambda i, j: (i, j) in mouth)
    elif pose == 'peep':
        put(f, worth, standing('level', 'plain'), x, y + 3, where=lambda i, j: (i, j) in mouth)
    elif pose == 'out':
        put(f, worth, standing('level', 'plain', 'left'), x, y)
    elif pose == 'walk':
        put(f, worth, standing('level', 'plain', 'right'), x, y)
    elif pose == 'edge':
        put(f, worth, standing('level', 'wing', 'close', dx=-1, dy=1), x, y)


def S(head='level', feet='stand', **how):
    return dict(head=head, feet=feet, **how)


# the three on the ledge: from frame, column, rows up, facing right?, pose
NEIGHBOURS = [
    ('plain', [(0, 22, 0, 0, S()), (4, 22, 0, 0, S('up')), (6, 22, 0, 0, S()), (12, 25, 0, 0, S('cross', 'left')),
               (14, 32, 0, 1, S(feet='left', body='wing')), (16, 34, 0, 1, S(feet='right')), (18, 37, 0, 1, S(feet='left')),
               (20, 38, 0, 1, S()), (22, 38, 0, 0, S()), (32, 38, 0, 0, S('up')), (34, 38, 0, 0, S()),
               (42, 34, 0, 0, S(feet='left')), (44, 30, 0, 0, S(feet='right')), (46, 26, 0, 0, S(feet='left'))]),
    ('dark', [(0, 37, 0, 0, S('tuft')), (8, 37, 0, 0, S('tuft up')), (10, 37, 0, 0, S('tuft')),
              (14, 39, 0, 0, S('tuft up', 'left')), (16, 42, 0, 0, S('tuft', 'right')), (18, 44, 0, 0, S('tuft', 'left')), (20, 45, 0, 0, S('tuft')),
              (28, 45, 0, 0, S('tuft', body='dark wing')), (30, 45, 0, 0, S('tuft')),
              (42, 43, 0, 0, S('tuft', 'left')), (44, 41, 0, 0, S('tuft', 'right')), (46, 39, 0, 0, S('tuft', 'left'))]),
    ('round', [(0, 45, 0, 1, S()), (2, 45, 0, 1, S(turned=True)), (6, 45, 0, 1, S()), (12, 45, 0, 1, S(turned=True)),
               (16, 50, 5, 1, S('up', 'air', body='wing')), (18, 54, 3, 0, S('cross')), (22, 54, 3, 0, S()),
               (24, 54, 3, 0, S('cross', body='wing')), (26, 54, 3, 0, S()), (28, 54, 3, 1, S()), (36, 54, 3, 1, S(turned=True)),
               (40, 54, 3, 0, S()), (44, 50, 5, 0, S('level', 'air')), (46, 46, 0, 0, S())])]


def neighbours(f, worth, k, art):
    for body, part in reversed(NEIGHBOURS):
        _, x, up, right, how = [p for p in part if p[0] <= k][-1]
        how = {'body': body, **how}
        put(f, worth, standing(**how), x, LEDGE[art] - up, flip=bool(right))


def others(f, worth, k, art):
    """The rest of the crowd, each with its own small doings."""
    def now(*doings):
        return [v for at, v in doings if at <= k][-1]

    def small(pose, x, y, flip=False):
        rows = SMALL[pose]
        put(f, worth, grid(rows), x, y, flip=flip, wide=len(rows[0]))
    y = LEDGE[art] + 11
    if art:
        put(f, worth, standing(**now((0, S(body='plain')), (6, S('up', body='plain', dx=1)), (8, S(body='plain')),
                                     (30, S('up', body='plain', dx=1)), (32, S(body='plain')))), 35, 12, flip=True)     # two bump bills
        put(f, worth, standing(**now((0, S(body='round')), (2, S('up', body='round', dx=1)), (4, S(body='round')),
                                     (14, S(body='round', turned=True)), (22, S(body='round')),
                                     (34, S('up', body='round', dx=1)), (36, S(body='round')))), 43, 12)
        small(now((0, 'dark'), (14, 'dark back'), (20, 'dark'), (38, 'dark back'), (44, 'dark')), 31, 24)
        small(now((0, 'level'), (10, 'up'), (12, 'level'), (24, 'back'), (32, 'level')), 55, 23, flip=True)
        x0, y0 = NICHE
        shy = now((0, 0), (14, 2), (16, 4), (24, 2), (26, 0))      # it ducks out of sight at the noise
        if shy < 4:
            put(f, worth, grid(SMALL['level'][:5]), x0 + 1, y0 + shy, where=lambda i, j: j <= y0)
        small(now((0, 'level'), (18, 'up'), (22, 'level'), (40, 'back'), (46, 'level')), 20, y)
        small(now((0, 'dark back'), (6, 'dark'), (28, 'dark back')), 46, y)
        small(now((0, 'level'), (34, 'back'), (42, 'level')), 55, y)
    else:
        put(f, worth, standing(**now((0, S(body='plain')), (8, S('up', body='plain')), (10, S(body='plain')),
                                     (24, S(body='plain', turned=True)), (32, S(body='plain')))), 56, 14)
        small(now((0, 'level'), (14, 'up'), (18, 'level'), (30, 'back'), (40, 'level')), 49, y)


_STILL = {}


def scenery(art):
    """What stands in front of the sea: two far stacks and ours."""
    if art not in _STILL:
        bare, h = {(x, y): None for y in range(N) for x in range(N)}, HORIZON[art]
        for corners, far, seed in FAR_STACKS:
            far_stack(bare, corners, far, seed, h)
        stack(bare, art)
        shelves(bare, art)
        _STILL[art] = behind(art), {(x, y): c for (x, y), c in bare.items() if c and (x < 15 or y <= waterline(x, art))}
    return _STILL[art]


def frame(k, art):
    sky, rocks = scenery(art)
    f, worth, k = dict(sky), {}, ak.even(k)
    sea(f, k, art)
    ak.lay(f, rocks)
    surf(f, k, art)
    others(f, worth, k, art)
    neighbours(f, worth, k, art)
    flier(f, worth, k, art)
    ak.lay_light(f, SPRAY[art][k], '#FFFFF8', share=0.95, where=lambda x, y: x < 18)
    return f, worth


KEYS = [0, 10, 14, 18, 24, 34, 40, 42]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
