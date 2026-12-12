"""salmon-falls: Salmon Run, the first of Alaska. A broad river drops over a low ledge of white water in the gold of
early morning, between dark spruce banks, with a pale range far behind. Brown bears stand along the lip, whole and side
on, the water round their legs: three in the art version, the farthest the smallest, and two on the face, where the
whole river lies below the date. Red and silver salmon leap at the falls, and gulls wait on the rocks below.

The story, once a loop: a salmon leaps and falls back. The middle bear shifts its weight and watches, lunges at the next
one, misses, and shakes its head. The near bear waits with its mouth open, and a salmon jumps right into it. It holds
still with its catch, turns, and wades to the bank, where it lowers its head behind a boulder and a gull hops after it.
Then it turns and wades back without the fish, the gull hops back too, and all is as it began.

The lip runs from far on the left to near on the right, so the bears' sizes and the height of the fall follow it. The
face is the same river six rows lower. The falls are kit falling(): steady lanes with slow light in close tones. Bears,
fish and gulls change on even frames only, and a leaping fish never comes back to a pixel it has left."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alaska_kit as ak  # noqa: E402
from alaska_kit import N, mix, noise, tone, vnoise  # noqa: E402

SLUG = 'salmon-falls'
META = {"title": "Salmon Run", "category": "nature",
        "description": "Brown bears fish along the lip of a waterfall in the gold of morning, and a salmon leaps "
                       "right into a waiting mouth. #alaska #bear #pixelart"}


# ---- the river: rows as the art version has them; the face lies LOWER rows further down

LOWER = 6
SHORE = 24                                              # the far bank's waterline


def low(art):
    return 0 if art else LOWER


def lip(x):
    """The ledge's edge at column x: far on the left, near on the right."""
    return round(27 + 10 * ak.ease(x / 44) ** 0.85)


def foot(x):
    """Where the fall meets the pool."""
    return lip(x) + round(6 + 7 * min(1, x / 40) + 1.4 * (vnoise(x, 0, 4, 31) - 0.5))


# ---- the bears. Fur: R the sun's rim, l light, m middle, d dark, k darkest; t muzzle, e eye, n nose, o mouth, w tooth

def fur(s):
    return tone('ak_fur', s)


BEAR = {'R': fur(9.3), 'l': fur(6.5), 'L': fur(5.9), 'm': fur(4.7), 'd': fur(3.0), 'k': fur(1.5), 't': fur(7.9),
        'e': '#120810', 'n': '#1A0E14', 'w': '#FFF4E0', 'o': '#8C2C34'}
SHUT = BEAR | {'o': fur(2.4)}        # the mouth closed on a fish: no red shows beside it
_TRUNK = ["...RRRR..........",
          "..RllllRR..RRRR..",
          ".RlllllllRRllllR.",
          ".llllllllllllllmR",
          "lllmllllllllllmmd",
          "llmmmlllllllmmmmd",
          "mmmmmmlllmmmmmmmd",
          "mmmmmmmmmmmmmmmdd",
          ".mmmmmmddddmmmmdd"]
STAND = _TRUNK + ["..dmmmd.kk.dmmmdd",
                  "..dmmd..kk.dmmd.k",
                  "..dmmd..kk.dmmd.k"]
STEP = _TRUNK + ["..dmmmmdkk.dmmmdd",
                 "...dmmd.kkkdmmmd.",
                 "...dmmd..kkkdmmd."]
HEAD = ["..RR..RR.",
        "..ldRRldR",
        ".RlllllLl",
        "RtlelllLL",
        "nttllLLmm",
        "kttlLmmm.",
        ".kkmmmm.."]
OPEN = ["..RR..RR.",
        "..ldRRldR",
        "nRllllllL",
        "tttelllLL",
        "wooottmmm",
        "..oottmm.",
        ".tttmmm.."]
SHORT = ak.shrunk(STAND, drop_cols=(3, 6, 7, 10, 12))      # seen aslant, turning round
MIDDLE = ["..RRR.....",
          ".RlllRRRR.",
          "RlllllllmR",
          "lmlllllmmd",
          "mmmllmmmmd",
          "mmmmmmmmdd",
          ".mmmddmmdd",
          ".dmd.kdmdk",
          ".dmd.kdmdk"]
M_HEAD = [".RR.RR.",
          ".RlllLd",
          "RllellL",
          "nttlLmm",
          ".kkmmm."]
M_LUNGE = ["..RR.RR.",
           "nRRlllLd",
           "ttllellL",
           "wootLmm.",
           ".tttmm.."]
M_FRONT = ["RR.RR",
           "RlllR",
           "lelel",
           "ltntl",
           ".ttt."]
FAR = ["....RRR..",
       ".RRRlllRR",
       "RlellllmR",
       "nmmmmmmmd",
       ".kmmmmmmd",
       "..dmk.dmk",
       "..dmk.dmk"]

# ---- the salmon, heads to the right, flat and rising: b back, s belly, g head, e eye, T tail

RED = {'b': tone('ak_red', 4.4), 's': tone('ak_red', 7.0), 'g': '#86A45C', 'e': '#14241E', 'T': tone('ak_red', 3.2)}
SILVER = {'b': '#3C6488', 's': '#B4D4DC', 'g': '#6C94AC', 'e': '#101C30', 'T': '#345878'}
CAUGHT = {'b': '#3C6488', 's': '#F4FAF2', 'g': '#7CA2B8', 'e': '#101C30', 'T': '#345878'}     # out of the water, in the sun
OVER = ["T..bbb..",
        "TTbbbbge",
        ".Tssssgg",
        "T..sss.."]
RISE = [".....bgg",
        "...bbbeg",
        "..bbbssg",
        "..bbsss.",
        "T.bss...",
        "TTbs....",
        ".TT.....",
        "..T....."]
S_OVER = ["T.bbb..",
          "TTbbbge",
          "T.sssg."]
S_RISE = ["...bgg",
          "..bbeg",
          ".bbss.",
          "Tbss..",
          "TT...."]


def left(rows):
    return [r[::-1] for r in rows]


def falls(rows):
    """A rising fish turned a quarter round: it falls head first, its back still uppermost."""
    return [''.join(c) for c in zip(*rows[::-1])]


# a leap: (first frame, colours, [(grid, x, row), ...]), each place held for two frames
LEAPS = [
    (2, SILVER, [(left(S_RISE), 13, 34), (left(S_RISE), 9, 31), (left(S_OVER), 3, 29), (left(falls(S_RISE)), 0, 31)]),
    (10, RED, [(left(S_RISE), 14, 36), (left(S_RISE), 9, 32), (left(S_OVER), 2, 31), (left(falls(S_RISE)), 0, 33)]),
    (14, RED, [(left(RISE), 31, 43), (left(RISE), 26, 38), (left(OVER), 20, 36), (left(falls(RISE)), 18, 39),
               (left(falls(RISE)), 17, 43)]),
    (20, SILVER, [(RISE, 23, 43), (RISE, 26, 37)]),
    (36, RED, [(S_RISE, 17, 41), (S_RISE, 20, 37), (S_OVER, 24, 35), (falls(S_RISE), 29, 37), (falls(S_RISE), 32, 41)]),
]

# ---- the story, in even frames

NEAR_X, NEAR_Y = 37, 25         # the near bear's trunk, its place on the lip
CATCH, TURN, BANK, BACK = 24, 28, 36, 40
# (first frame, pose, how far towards the bank): 'turn' is a bear turning round
NEAR = [(0, 'wait', 0), (12, 'open', 0), (CATCH, 'catch', 0), (TURN, 'turn fish', 0), (30, 'out', 1), (32, 'out', 3),
        (34, 'out', 5), (BANK, 'down', 6), (BACK, 'turn', 6), (42, 'home', 5), (44, 'home', 3), (46, 'home', 1)]
MIDDLE_X, MIDDLE_Y = 17, 24
# (first frame, pose, body's and head's shift)
MID = [(0, 'look', 0, (0, 0)), (4, 'look', 0, (0, 1)), (8, 'look', 1, (0, 2)), (12, 'look', 1, (0, 1)),
       (14, 'lunge', -1, (0, 1)), (18, 'look', 0, (0, 1)), (20, 'shake', 0, (0, 1)), (22, 'look', 0, (0, 1)),
       (24, 'shake', 0, (0, 1)), (26, 'look', 0, (0, 1)), (30, 'look', 0, (0, 0))]


def bears(f, worth, k, art):
    """Every bear in its pose. They stand just behind the lip, so it hides their feet; a lunging
    head reaches out over it."""
    dy = low(art)

    def lay(rows, x, y, flip=False, over=False, coat=BEAR):
        ak.place(f, worth, rows, coat, x, y + dy, eyes='e', head='notw', flip=flip,
                 where=lambda i, j: over or j < lip(i) + dy)
    if art:
        lay(FAR, 1, lip(5) - 7, flip=True)
    _, pose, dx, (hx, hy) = [m for m in MID if m[0] <= k][-1]
    x, y = MIDDLE_X + dx, MIDDLE_Y
    lay(MIDDLE, x, y)
    if pose == 'lunge':
        lay(M_LUNGE, x - 6 + hx, y + 1 + hy, over=True)
    elif pose == 'shake':
        lay(M_FRONT, x - 3 + hx, y + 1 + hy)
    else:
        lay(M_HEAD, x - 4 + hx, y + 1 + hy)

    _, pose, dx = [m for m in NEAR if m[0] <= k][-1]
    x, y = NEAR_X + dx, NEAR_Y
    right = pose in ('turn fish', 'out', 'down')
    turning = pose.startswith('turn')
    x += 3 * turning
    walk = pose in ('out', 'home') and dx in (1, 5)
    lay(SHORT if turning else STEP if walk else STAND, x, y, flip=right)
    hy = {'wait': 3, 'open': 2, 'catch': 2, 'turn fish': 2, 'out': 2, 'down': 5, 'turn': 3, 'home': 3}[pose]
    head = OPEN if pose in ('open', 'catch', 'turn fish', 'out') else HEAD
    reach = x + (8 if turning else 13)
    lay(head, reach if right else x - 5, y + hy, flip=right, coat=BEAR if pose == 'open' else SHUT)
    if pose in ('catch', 'turn fish', 'out'):
        fish(f, worth, OVER if right else left(OVER), CAUGHT, reach + 5 if right else x - 9, y + hy + 4, dy)


def wakes(f, k, art):
    """Foam where the river parts round the bears' legs."""
    shift = [m for m in NEAR if m[0] <= k][-1][2]
    for x0, x1 in ((2, 8), (MIDDLE_X, MIDDLE_X + 10), (NEAR_X + shift + 1, NEAR_X + shift + 16))[not art:]:
        for x in range(x0, x1 + 1):
            p = (x, lip(x) - 1 + low(art))
            if noise(x - x0, 4, 5) < 0.5:
                f[p] = tone('ak_foam', 8.5)


def fish(f, worth, rows, legend, x, y, dy):
    ak.place(f, worth, rows, legend, x, y + dy, eyes='e', head='sbgT')


def salmon(f, worth, k, art):
    for start, legend, places in LEAPS:
        i = (k - start) // 2
        if 0 <= i < len(places):
            rows, x, y = places[i]
            fish(f, worth, rows, legend, x, y, low(art))


GULLS_AT = {True: 57, False: 54}         # the left rock's top; on the face it stands a little higher out of the water

# ---- gulls on the rocks: w white, s shade, a grey wing, b beak, k wing tip and eye, l leg

GULL = {'w': '#FFFCF0', 's': '#D8DCDC', 'a': '#8C9CB0', 'b': '#F0A030', 'k': '#2A2C40', 'l': '#D88838'}
SIT = ["..ww....",
       "bwkw....",
       "..wwaaa.",
       "..swwaak",
       "...sww..",
       "....l..."]
HOP = ["..ww.aak",
       "bwkwaaa.",
       "..wwaa..",
       "..swwwk.",
       "...ss...",
       "........"]


def gulls(f, worth, k, art):
    # the hopping one: (first frame, pose, x, row)
    way = [(0, SIT, 44, 49, True), (34, HOP, 47, 46, True), (36, SIT, 50, 47, True), (38, HOP, 53, 43, True),
           (40, SIT, 55, 44, True), (44, HOP, 51, 44, False), (46, SIT, 47, 48, False)]
    _, rows, x, y, right = [w for w in way if w[0] <= k][-1]
    for rows, x, y, right in ((rows, x, y, right), (SIT, 1, GULLS_AT[art] - 6, True), (SIT, 10, GULLS_AT[art] - 5, False)):
        ak.place(f, worth, rows, GULL, x, y + low(art), eyes='k', head='wb', flip=right)


# ---- what stands still

def boulder(f, x0, x1, top, bottom, seed, steps=(1.5, 8.5)):
    """A rounded boulder between columns x0 and x1, in planes: the sun is on its top and left."""
    half, mid = (x1 - x0) / 2, (x0 + x1) / 2
    for x in range(max(0, x0), min(N - 1, x1) + 1):
        u = (x - mid) / half
        crown = round(top + (bottom - top) * 0.55 * abs(u) ** 2.4 + 1.4 * (noise(x // 2, seed) - 0.5))
        for y in range(crown, min(N - 1, bottom) + 1):
            down = (y - crown) / max(4.0, half)
            light = 0.95 - 0.5 * (u + 1) / 2 - 0.75 * down + 0.5 * (vnoise(x + 0.5 * y, y, (3.5, 3.0), seed) - 0.5)
            f[(x, y)] = tone('ak_rock', steps[0] + (steps[1] - steps[0]) * round(5 * max(0.0, min(1.0, light))) / 5)


def behind(art):
    """Sky, range, forest and banks."""
    dy, f = low(art), ak.ground(ak.SKIES['gold morning'])
    shore = SHORE + dy
    if art:
        for (x, y), c in list(f.items()):           # the sun is just off the left edge
            f[(x, y)] = mix(c, '#FFF6D0', 0.75 * max(0, 1 - math.hypot(x + 2, (y - 13) * 1.2) / 34) ** 1.3)
        ak.lay(f, ak.far_range([(9, 15), (23, 9), (39, 5), (54, 12)], shore, snowline=17, air=(0.12, 0.72), slope=0.8))
    else:
        ak.lay(f, ak.far_range([(4, 17), (20, 25), (35, 24), (47, 25), (58, 15)], shore, snowline=30,
                              air=(0.2, 0.5), slope=0.42))
    ak.lay(f, ak.rect(0, shore - 2, 63, shore, ak.hazed(tone('ak_spruce', 2.2), 0.3, '#C8CCB4')))
    ak.lay(f, ak.spruces(0, 63, shore, *((4, 7) if art else (2, 5)), gap=2, seed=5, far=0.3, haze='#C8CCB4', tones=(1.8, 5)))
    ak.lay(f, ak.spruces(-1, 8, shore + 1, 10, 16, gap=4, seed=9, far=0.08, tones=(0.8, 5)))
    ak.lay(f, ak.spruces(52, 64, shore + 2, 9, 14, gap=4, seed=12, far=0.15))
    ak.lay(f, ak.spruces(58, 64, shore + 8, 17, 22, gap=5, seed=3, tones=(0.8, 4.6)))
    return f


def bank(f, art):
    """The right bank's boulder and grass, in front of the near bear, and the rocks the gulls sit on."""
    dy = low(art)
    for x0, x1, top, bottom, seed in ((55, 68, 33, 54, 7), (42, 58, 54, 72, 13), (51, 69, 49, 72, 17),
                                      (-5, 18, GULLS_AT[art], 74, 19)):
        boulder(f, x0, x1, top + dy, bottom + dy, seed)
    for x, h in ((56, 1), (57, 2), (59, 1), (60, 2), (61, 3), (63, 4)):
        for i in range(h):
            p = (x + (i > 2), 34 + dy - i)
            if p in f:
                f[p] = tone('ak_grass', 4.5 + i)


# ---- what moves slowly

def upper_river(f, k, art, still):
    dy = low(art)

    def water(x, y):
        return tone('ak_water', 8.6 - 0.2 * (y - SHORE - dy) + 2.6 * (vnoise(x, y, (7, 1.1), 3) - 0.5))
    ak.still_water(f, k, SHORE + 1 + dy, 38 + dy, water,
                   strength=0.35, sway=0.8, where=lambda x, y: y <= lip(x) + dy, src=still)


def pool(f, k, art):
    dy = low(art)
    for x in range(N):
        for y in range(foot(x) + dy, N):
            d = y - foot(x) - dy
            swirl = vnoise(x + 1.5 * math.sin(2 * math.pi * (k / ak.FRAMES + y / 17)), y, (6.0, 1.7), 12)
            water = tone('ak_water', 4.2 - 0.09 * d + 1.6 * swirl)
            foam = ak.ease((1.25 - d / 6.5) + (swirl - 0.62) * 1.5)
            f[(x, y)] = mix(water, tone('ak_foam', 8.6 - 0.25 * d), 0.92 * foam)
    for i, (x, y) in enumerate(((20, 50), (27, 56), (34, 53), (31, 60), (21, 57))):     # salmon waiting their turn
        x += ak.even(k) in range(8 * i + 4, 8 * i + 22)
        for j, strength in enumerate((0.25, 0.5, 0.6, 0.6, 0.5, 0.25)):
            p = (x + j, y + dy)
            if p in f:
                f[p] = mix(f[p], (tone('ak_red', 5.5), '#4C7C50')[j > 4], strength)


# where each salmon drops back into the pool, where the caught one left it, and the lunge at the lip
SPLASH = ak.spray([(start + 2 * len(places) - 1, places[-1][1] + 1, foot(places[-1][1] + 1) + 1, 6, 5, 5)
                   for start, _, places in LEAPS if start != CATCH - 4]
                  + [(CATCH - 4, 26, foot(26), 6, 5, 5), (14, 13, 32, 6, 5, 4)])
_STILL = {}


def frame(k, art):
    dy, pose = low(art), ak.even(k)
    if art not in _STILL:
        _STILL[art] = behind(art)
    still = _STILL[art]
    f, worth = dict(still), {}
    upper_river(f, k, art, still)
    ak.lay(f, ak.falling(k, {x: (lip(x) + dy, foot(x) + dy) for x in range(N)}, bright=7.0, lanes=3.6))
    ak.lay(f, {(x, lip(x) + dy): tone('ak_water', 7.6 + 1.5 * vnoise(x, 1, 3, 5)) for x in range(N)})
    wakes(f, pose, art)
    bears(f, worth, pose, art)
    pool(f, k, art)
    thick = {(x, y + dy): 0.55 * max(0, 1 - abs(y - foot(x)) / 5) for x in range(N) for y in range(foot(x) - 5, foot(x) + 4)}
    ak.lay_light(f, ak.mist(k, thick), '#FFF8E4', where=lambda x, y: y < N)
    salmon(f, worth, pose, art)
    ak.lay_light(f, {(x, y + dy): a for (x, y), a in SPLASH[k].items()}, '#FFFFF4', share=0.9)
    bank(f, art)
    gulls(f, worth, pose, art)
    return f, worth


KEYS = [0, 6, 12, 14, 22, 25, 32, 38]

if __name__ == '__main__':
    problems, code = ak.build(SLUG, frame, META, text='dark')
    ak.review(SLUG, KEYS)
    ak.finish(problems, code)
