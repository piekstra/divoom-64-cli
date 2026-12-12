"""bald-eagle: Bald Eagle, the fourth of Alaska. A wild spruce coast at first light: a far wooded shore, a headland
coming in from each side and two small islands stand one behind another, each darker and greener than the one behind
it, with sea fog lying between them in long soft bands and pale gold light coming through the gap. A strip of calm
silver sea shows below. One spruce stands tall off-centre, its top broken off, and a bald eagle sits on the snag,
whole and side on, dark against the fog, with its white head against the far blue shore.

The story, once a loop: the eagle turns its head to look behind it, looks down, ruffles, opens its wings, the near one
high and the far one lower, shakes them out once, folds them and settles. A second eagle, tiny, glides over from the
right; the one on the spruce watches it come, and turns its head to follow it out over the bay. Then all is still.

The face is the same coast, lower: the eagle's wings open just below the clock's space. Every band of fog is one slow
wave along the coast, so each pixel thickens and thins once a loop; every pose lasts three frames or more."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, ease, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'bald-eagle'
META = {"title": "Bald Eagle", "category": "nature",
        "description": "A bald eagle shakes out its wings on a broken spruce top while sea fog slides along a wild "
                       "coast at first light. #alaska #eagle #pixelart"}
SKY = [(0, '#D6DCD0'), (10, '#E8E0C2'), (24, '#F6E2B2'), (40, '#FBE6BC'), (63, '#FBE6BC')]
FOG, FOG_SHADE = '#FFF0CC', '#DDE4DE'       # in the light of the gap, and away from it
GAP = 27                                    # the column the light comes through
FAR_AIR = '#B6C4D0'                         # the far shore's blue


# ---- the eagle, facing left. Body: l lit, m middle, d dark, k darkest; W white, S white in shade; Y beak and feet,
# y their shade; e eye

EAGLE = {'l': '#966842', 'm': '#5E4030', 'd': '#422C28', 'k': '#2A1C22', 'W': '#FFFFFA', 'S': '#D2DAE4',
         'Y': '#F8B828', 'y': '#C88420', 'e': '#181018'}
BODY = [".lmmmd...",
        ".lmmmddd.",
        "lmmmmddd.",
        "lmmmmdddk",
        ".mmmmdddk",
        "..mmmdddk",
        "..dmmd.kk",
        "..Yy.Y.kk",
        ".......SS",
        ".......WS",
        ".......WS"]
PUFFED = [".llmmmdd..",
          "llmlmmddd.",
          "lmmmlmdddd",
          "lmlmmmdmdk",
          "lmmlmmddmk",
          ".lmmmmdddk",
          "...dmmd.kk",
          "...Yy.Y.kk",
          "........SS",
          "........WS",
          "........WS"]
HEAD = [".WWWW.",
        "YWeWWS",
        "yYWWSS",
        "..WWWS"]
HEAD_UP = HEAD + ["..WWS."]
HEAD_DOWN = ["..WWW.",
             ".WWWWS",
             ".WeWWS",
             "YYWWSS",
             "y.WW.."]
NEAR_UP = [".......kk....",
           ".....lddk.k..",
           "....lmmddkdk.",
           "....lmmddddk.",
           "...lmmmdddkdk",
           "...lmmmddddkk",
           "..lmmmmdddddk",
           "..lmmmddddkk.",
           ".lmmmmdddddk.",
           ".mmmmddddk...",
           "mmmmdddkk....",
           "mmmddk.......",
           ".mdk........."]
FAR_UP = ["..kd.....",
          ".kdddl...",
          "kddddmll.",
          ".kddddmmm",
          "kddkddmmm",
          ".k.kddkdd",
          "....k.kdd"]
NEAR_DOWN = ["........lll..",
             ".....llmmmdk.",
             "...llmmmdddkk",
             "..lmmmmdddddk",
             ".lmmmmdddddk.",
             "lmmmmdddddkdk",
             "mmmmddddkdk..",
             "mmmdddkdk....",
             ".mddkk......."]
FAR_DOWN = ["....ll",
            "..lmmm",
            ".lmddd",
            ".mdddk",
            "kmddd.",
            "kdddk.",
            "kdkd..",
            ".k.k.."]
NEAR_HALF = ["....lk...",
             "...lmdk..",
             "..lmmddk.",
             ".lmmmdddk",
             ".lmmddddk",
             "lmmmdddkk",
             "mmmddddk.",
             "mmdddddk.",
             "dddddkk.."]
FAR_HALF = [".ll...",
            "lmdl..",
            "kmddm.",
            ".kddmm",
            "..kddm"]
# pose: (what is behind the body, the body, what is before it, the head, its place, facing right?)
POSES = {
    'rest': ([], BODY, [], HEAD, (0, -4), False),
    'up': ([], BODY, [], HEAD_UP, (0, -5), False),
    'back': ([], BODY, [], HEAD, (2, -4), True),
    'down': ([], BODY, [], HEAD_DOWN, (-1, -3), False),
    'ruffle': ([], PUFFED, [], HEAD, (0, -3), False),
    'half': ([(FAR_HALF, -3, -2)], BODY, [(NEAR_HALF, 4, -5)], HEAD, (0, -4), False),
    'open': ([(FAR_UP, -8, -3)], BODY, [(NEAR_UP, 3, -9)], HEAD, (-1, -4), False),
    'shake': ([(FAR_DOWN, -5, 0)], BODY, [(NEAR_DOWN, 3, -5)], HEAD, (-1, -4), False),
}
STORY = [(0, 'rest'), (4, 'back'), (7, 'down'), (10, 'ruffle'), (13, 'half'), (16, 'open'), (21, 'shake'), (24, 'half'),
         (27, 'ruffle'), (30, 'back'), (35, 'up'), (44, 'rest')]
TREE_X = 42                                             # the snag's middle column
PERCH = {True: 30, False: 47}                           # the row of the snag's top


def eagle(f, worth, k, art):
    behind, body, before, head, (hx, hy), right = POSES[ak.at_frame(STORY, k)]
    x, y = TREE_X - 4, PERCH[art] - 8
    for rows, dx, dy in behind:
        ak.place(f, worth, rows, EAGLE, x + dx, y + dy)
    ak.place(f, worth, body, EAGLE, x - (body is PUFFED), y, head='YyWS')
    for rows, dx, dy in before:
        ak.place(f, worth, rows, EAGLE, x + dx, y + dy)
    ak.place(f, worth, head, EAGLE, x + hx, y + hy, eyes='e', head='WSYy', flip=right)


# its mate, far off: wings held wide, the near one the longer, and a pale tail

MATE = {'k': '#4A4450', 'W': '#FFFFF4'}
GLIDE = ["k........",
         "kkkk..kkk",
         "..kkkkk..",
         "....kW..."]


def mate(f, k, art):
    i = (k - 26) // 2
    if 0 <= i < 11:
        ak.lay(f, ak.sprite(GLIDE, MATE, 61 - 7 * i, (5 if art else 28) + round(0.1 * i * max(0, i - 4))))


# ---- the land

def haze_at(x):
    """The air's colour: gold in the gap the light comes through, cooler to the sides."""
    return mix(FOG, FOG_SHADE, ease(abs(x - GAP) / 50) * 0.7)


def spire(x, base, h, tones, seed=0):
    """A narrow far spruce, its left side lit. Its tip is bare, then its boughs only widen or hold, the first on one
    side: a bough with bare trunk above and below it would be a small cross."""
    out, tip = {}, 1 if h < 5 else 2 if h < 9 else 3
    for j in range(h):
        wide = 0 if j < tip else 1 + int(h > 7 and j > 0.62 * h and (j + seed) % 3 > 0)
        left, right = (wide, wide - (j == tip)) if seed % 2 else (wide - (j == tip), wide)
        for dx in range(-max(0, left), max(0, right) + 1):
            s = 0.75 if dx < 0 else 0.4 if dx == 0 else 0.1
            out[(x + dx, base - h + 1 + j)] = tone('ak_spruce', tones[0] + (tones[1] - tones[0]) * s)
    return out


def wood(f, crest, bottom, tall, gap, air, tones, seed, x0=0, x1=63, ranks=3, step=5, bare=(99, 99)):
    """A wooded slope: ranks of spruces down from crest(x) to row `bottom`, seen through `air`, (how much, its colour),
    and paler
    towards its foot. bare: the columns, behind the eagle, where no tree top stands up."""
    much, colour = air
    for r in range(ranks):
        foot = [round(crest(x)) + r * step for x in range(x0, x1 + 1)]
        px = {(x, foot[x - x0] + j): tone('ak_spruce', tones[0] + 0.5) for x in range(x0, x1 + 1) for j in range(step + 1)}
        x, i = x0 + r % 2, 0
        while x <= x1:
            h = round(tall[0] + (tall[1] - tall[0]) * noise(x, i, seed + r))
            if not (x0 < x < x1 and bare[0] <= x <= bare[1]) and foot[x - x0] < bottom - 5:
                px.update(spire(x, foot[x - x0] + 1, h, tones, i))
            x, i = x + max(2, round(gap * (0.7 + 0.7 * noise(i, x, seed + r + 1)))), i + 1
        if r == ranks - 1:
            for x in range(x0, x1 + 1):
                for y in range(round(crest(x)) + r * step, bottom + 1):
                    px[(x, y)] = tone('ak_spruce', tones[0] + 0.7)
        for (x, y), c in px.items():
            if 0 <= x < N and 0 <= y <= bottom:
                lost = much + (0.92 - much) * ease((y - bottom + 9) / 9) * 0.88
                f[(x, y)] = ak.hazed(c, lost, mix(colour, haze_at(x), 0.45))


LAY = {     # rows: the sea's far edge, then each slope's crest at its high end and its fall
    True: dict(sea=41, far=17, mid=29, right=(17, 22), left=(20, 22), shore=57),
    False: dict(sea=53, far=34, mid=42, right=(27, 25), left=(31, 21), shore=62)}


def far_shore(x, art):
    return LAY[art]['far'] + (2.6 if art else 1.2) * math.sin(x / 9.5 - 2.9) + 0.9 * math.sin(x / 4.1)


def mid_shore(x, art):
    return LAY[art]['mid'] + 3.0 * math.sin(x / 11.0 + 0.4) + 1.0 * math.sin(x / 3.7 + 2)


def right_head(x, art):
    top, fall = LAY[art]['right']
    return top + fall * ease((66 - x) / 23) + 0.8 * math.sin(x / 2.6)


def left_head(x, art):
    top, fall = LAY[art]['left']
    return top + fall * (0.75 * ease((x + 3) / 32) ** 1.1 + 0.25 * max(0, (x + 3) / 27) ** 5) + 0.9 * math.sin(x / 3.1)


def waves(k, x, y, length, way, seed):
    """One slow wave along the coast, 0..1: each pixel brightens and dims once a loop."""
    turn = way * k / ak.FRAMES - x / length - y / 34 + 0.55 * vnoise(x, y * 2.2, (15.0, 9.0), seed)
    return 0.5 + 0.5 * math.cos(2 * math.pi * turn)


def fog(f, k, art, row, high, low, strong, length, way, seed, tilt=0.0):
    """A long bank of fog round `row`: `high` rows of soft top, `low` rows of foot."""
    for x in range(N):
        mid = row + tilt * (x - 32) + 1.5 * math.sin(x / 8.0 + seed)
        for y in range(max(0 if art else 29, math.floor(mid - high)), min(N - 1, math.ceil(mid + low)) + 1):
            body = ease(1 - (mid - y) / high) if y < mid else ease(1 - (y - mid) / low)
            if not art:
                body *= ease((y - 28) / 4)
            a = strong * body * (0.45 + 0.55 * waves(k, x, y, length, way, seed))
            if a > 0.01:
                f[(x, y)] = mix(f[(x, y)], haze_at(x), min(1, a))


def sea(f, k, art, still):
    top = LAY[art]['sea']

    def water(x, y):
        light = max(0, 1 - abs(x - GAP) / (10 + 0.9 * (y - top)))
        c = tone('ak_silver', 5.6 - 0.12 * (y - top) + 3.2 * (vnoise(x, y, (9, 0.9), 3) - 0.5))
        return mix(c, '#FFF2CC', 0.5 * ease(light))
    ak.still_water(f, k, top, N - 1, water, strength=0.5, sway=0.8, squash=1.0, src=still)


ak.register_ramps({'ak_silver': ak.make_ramp(['#5E7E8C', '#86A2AC', '#AABEC2', '#CED8D2', '#F2ECD6'])})


# ---- the eagle's spruce and the near trees

def snag_tree(art):
    """The tall spruce: a bare broken top, then boughs that droop in uneven tiers. {(x, y): colour}"""
    top, x0, out = PERCH[art], TREE_X, {}
    wood_ = {'l': '#A08468', 'm': '#70584C', 'd': '#463A3C'}
    for i, row in enumerate(["lmd", "lmd", ".md", "lmd", "lmd", "lmd", "lmd"]):
        for j, ch in enumerate(row):
            if ch != '.':
                out[(x0 - 1 + j, top + i - 1)] = wood_[ch]
    for p in ((-2, 3), (-3, 2), (2, 5), (3, 5), (4, 4)):                 # two broken stubs, unlike each other
        out[(x0 + p[0], top + p[1])] = wood_['m']
    y, i = top + 5, 0
    while y < N + 4:                                                 # tiers: each starts narrow and droops out
        h = 4 + (i % 3 == 1)
        reach = min(9.5, 2.4 + 0.95 * i) * (0.85 + 0.3 * noise(i, 3, 5))
        lean = (-0.8, 0.9, 0.1, -0.4)[i % 4]
        for j in range(h + 1):
            half = 1.0 + (reach - 1.0) * (j / h) ** 0.8
            for dx in range(-math.floor(half + 0.5 - lean * 0.5), math.floor(half + 0.5 + lean * 0.5) + 1):
                u = dx / (half + 0.6)
                if j == h and (dx + i) % 3 == 1:                       # ragged tips
                    continue
                s = 3.6 - 2.4 * u - 0.55 * j + 1.6 * (vnoise(dx + 9, y + j, (1.6, 1.3), 7) - 0.5)
                out[(x0 + dx, y + j)] = tone('ak_spruce', max(0.4, s + (1.3 if j == 0 and u < 0.2 else 0)))
        y, i = y + h - 1, i + 1
    return {p: c for p, c in out.items() if 0 <= p[0] < N and p[1] < N}


def near_trees(art):
    """The dark shore in front: spruces on the right and in the left corner, lower than the eagle's."""
    shore, out = LAY[art]['shore'], {}
    d = 0 if art else 8
    for x, tip, seed in ((62, 37, 1), (55, 46, 2), (50, 51, 0), (33, 55, 1), (4, 47, 0), (-1, 41, 2), (11, 54, 1), (59, 50, 4)):
        out.update(ak.spruce(x, 71, 71 - tip - d, tones=(0.6, 4.2), far=0.06, haze=FOG_SHADE, seed=seed))
    for x in range(N):
        for y in range(round(shore + 2.5 * math.sin(x / 10 + 1.2)), N):
            out.setdefault((x, y), tone('ak_spruce', 1.2 + 1.2 * vnoise(x, y, (2.5, 1.5), 9)))
    x = 0
    while x < N:                                        # young trees along the shore's edge
        h = 3 + round(5 * noise(x, 3, 14))
        for p, c in spire(x, round(shore + 2.5 * math.sin(x / 10 + 1.2)) + 1, h, (0.8, 3.8), x).items():
            if 0 <= p[0] < N and p[1] < N:
                out.setdefault(p, c)
        x += 3 + round(4 * noise(x, 5, 15))
    for x, y in [(x, y) for x in range(N) for y in range(N) if (x, y) not in out]:       # no pinhole of light in a tree
        if all(p in out or not 0 <= p[0] < N for p in ((x - 1, y), (x + 1, y), (x, y - 1))):
            out[(x, y)] = tone('ak_spruce', 1.0)
    return out


_STILL = {}


def layers(art):
    """What stands still, as functions that each paint one layer, from far to near."""
    L = LAY[art]
    out = []
    g = ak.ground(SKY)
    for (x, y), c in list(g.items()):
        if art or y > 24:
            glow = max(0, 1 - math.hypot((x - GAP) / 1.5, y - L['far'] + 2) / 20) ** 1.2
            g[(x, y)] = mix(c, '#FFF6D6', 0.9 * glow * (1 if art else ease((y - 24) / 8)))
    out.append(g)
    for crest, tall, much, air, ranks, seed in ((far_shore, (2, 5), 0.74, FAR_AIR, 4, 5), (mid_shore, (4, 7), 0.62, '#B4C8C6', 3, 9)):
        f = {}
        wood(f, lambda x: crest(x, art), L['sea'], tall, 3, (much, air), (2.4, 4.6), seed, ranks=ranks, bare=(36, 47))
        out.append(f)
    f = {}
    wood(f, lambda x: right_head(x, art), L['sea'] + 1, (7, 11), 4, (0.44, '#AAC2C0'), (1.6, 4.8), 11, x0=41, x1=66, ranks=5)
    out.append(f)
    f = {}
    wood(f, lambda x: left_head(x, art), L['sea'] + 1, (8, 13), 5, (0.26, '#A0BCB8'), (1.4, 5.0), 21, x0=-2, x1=27, ranks=5)
    out.append(f)
    f = {}
    for mid, half, down, trees in ((27, 5, 1, ((23, 4), (30, 6), (25, 7), (27, 10), (32, 3))),
                                   (36, 3, 3, ((34, 3), (38, 4), (36, 6)))):
        base = L['sea'] + down
        for j in (0, 1):                                # a low rock, rounded, with its trees on top
            f.update({(x, base - j): mix('#8C8E86', '#56666A', ease((x - mid + half) / (2 * half)))
                      for x in range(mid - half + 2 * j, mid + half - 2 * j + 1)})
        for i, (x, tall) in enumerate(trees):
            f.update({p: ak.hazed(c, 0.2, '#A8C0BC') for p, c in spire(x, base - 1, tall, (1.2, 5.0), i).items()})
    out.append(f)
    return out, near_trees(art), snag_tree(art)


def frame(k, art):
    if art not in _STILL:
        _STILL[art] = layers(art)
    (sky, far, mid, right, left, isles), near, snag = _STILL[art]
    top = LAY[art]['sea']
    f, worth = dict(sky), {}
    ak.lay(f, far)
    fog(f, k, art, LAY[art]['mid'] - 1, 7, 7, 0.95, 70, 1, 2)
    ak.lay(f, mid)
    fog(f, k, art, top - 4, 7, 7, 0.95, 62, 1, 4)
    mate(f, k, art)
    ak.lay(f, right)
    ak.lay(f, left)
    fog(f, k, art, top - 5, 6, 5, 0.85, 58, -1, 5, tilt=0.03)
    ak.lay(f, isles)
    sea(f, k, art, dict(f))
    ak.lay(f, {p: c for p, c in isles.items() if p[1] >= top})
    fog(f, k, art, top + 1.5, 3, 3.5, 0.75, 64, 1, 8)
    ak.lay(f, near)
    ak.lay(f, snag)
    fog(f, k, art, LAY[art]['shore'] - 2, 8, 6, 0.5, 60, -1, 12, tilt=-0.04)
    eagle(f, worth, k, art)
    return f, worth


KEYS = [0, 4, 7, 13, 16, 21, 30, 37]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
