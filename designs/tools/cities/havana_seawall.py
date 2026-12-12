"""havana-seawall: Havana Seawall, Cities after Dark.

The seafront road in Havana as the last of the sunset goes down into the sea. A rounded
1950s saloon of our own design, turquoise under a cream roof, stands on the wet road with
its chrome and whitewall tyres catching the light and its headlamp on. Behind it the long,
low stone wall curves away along the bay to a row of worn pastel fronts (pink, mint,
yellow, sky blue, coral), with arcades, tall shuttered windows, coloured
fanlights and iron balconies, some of them lit. Two people sit on the wall looking out at
the sea. Street lamps have just come on, and the wet road holds their light.

The loop's small story (48 frames at 200 ms): a little coral car comes in from the right
(frames 1-12), passes behind the saloon and goes round the bend, its tail lamps shrinking
down the road (13-27). Out at sea a swell lifts and runs in (8-17); it bursts over the wall as a
fan of spray (18-25), hangs (to 29), and thins from the top down as mist while the water
runs down the wall (gone by 43). Then the road is quiet again. Everything that moves holds each
pose two frames or more, and the spray at any pixel rises once and fades once.

The face keeps the deep blue evening sky behind the clock: the pink front climbs the left
edge, a street lamp stands at the right. The art version has a larger car, taller fronts,
a higher wave, a young moon and the first stars.

Helpers of this design's own: facade() (a hand-drawn front laid in perspective), fan() (the
wave's spray, one rise and one fall per pixel), run_off() (the water down the wall), drive()
(the little car's held poses), car_pixels() and the car sprites.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cities_kit as ck  # noqa: E402
from cities_kit import C, M, mix, put, noise  # noqa: E402

SLUG = 'havana-seawall'
FRAMES = 48
SPEED = 200
META = {"title": "Havana Seawall", "category": "nature",
        "description": "A wave bursts over the seawall at dusk beside a turquoise 1950s car, with Havana's pastel "
                       "fronts curving away along the bay. #havana #nightcity #pixelart"}

ck.register_ramps({
    'havana_pink':   ck.make_ramp(['#1A0C1E', '#54304E', '#B4687E', '#F2A4A0', '#FFDCC4']),
    'havana_mint':   ck.make_ramp(['#0A1622', '#264C54', '#5C9E8E', '#A2E0BC', '#E4FFE0']),
    'havana_yellow': ck.make_ramp(['#1C1218', '#5A4230', '#BC8E4A', '#F4CC74', '#FFF0B8']),
    'havana_blue':   ck.make_ramp(['#0C1228', '#2A426E', '#5A88B8', '#9CCAEC', '#E2F4FF']),
    'havana_stone': ck.make_ramp(['#141020', '#403A54', '#80708A', '#C8B0AC', '#FFE8CC']),
    'havana_coral':  ck.make_ramp(['#1C0C16', '#5A2A34', '#B85E50', '#F4986E', '#FFD4AC']),
})


class Layout:
    """Where things stand, in panel pixels, in the face or the art version."""

    def __init__(self, art):
        self.art = art
        self.horizon = 36 if art else 37
        self.vx = 42 if art else 37                      # where the road goes round the bend
        self.wall_top = (self.horizon + 2, 43)           # at the bend, at the right edge
        self.wall_foot = (self.horizon + 3, 48)
        # fronts, near to far: (x0, x1, top at x0, top at x1, foot at x0, foot at x1, ramp, step, rows)
        if art:
            self.fronts = [(0, 13, -2, 4, 52, 49, 'havana_pink', 5.4, NEAR),
                           (14, 22, 10, 14, 49, 46, 'havana_mint', 5.2, MID),
                           (23, 30, 15, 19, 46, 44, 'havana_yellow', 5.4, MID),
                           (31, 36, 23, 25, 44, 42, 'havana_blue', 5.4, FAR6),
                           (37, 41, 29, 30, 42, 40, 'havana_coral', 5.2, FAR4)]
            self.car, self.car_at = CAR_ART, (1, 40)
            self.burst = 54                              # the fan's foot
            self.jets = [(-13, 12, 1.2), (-10, 21, 1.5), (-5.5, 29, 1.7), (-1, 23, 1.5), (3, 34, 1.9), (7, 25, 1.5),
                         (12, 15, 1.3)]                  # each jet's lean, height and half-width
            self.lamp = (61, 13)
            self.people = 45
        else:
            self.fronts = [(0, 11, 1, 5, 50, 47, 'havana_pink', 5.4, NEAR),
                           (12, 19, 27, 29, 47, 45, 'havana_mint', 5.2, FAR),
                           (20, 26, 29, 31, 45, 43, 'havana_yellow', 5.4, FAR6),
                           (27, 32, 31, 33, 43, 41, 'havana_blue', 5.4, FAR6),
                           (33, 36, 34, 35, 41, 40, 'havana_coral', 5.2, FAR4)]
            self.car, self.car_at = CAR, (1, 43)
            self.burst = 54
            self.jets = [(-13, 7, 1.0), (-9, 11, 1.2), (-4.5, 14, 1.4), (-0.5, 11, 1.2), (3, 20, 1.6), (7, 15, 1.3),
                         (11, 10, 1.2)]
            self.lamp = (61, 18)
            self.people = 41

    def _curve(self, x, a, b):
        t = max(0.0, min(1.0, (x - self.vx) / (63.0 - self.vx)))
        return int(round(a + (b - a) * (1 - (1 - t) ** 1.8)))

    def top(self, x):
        return self._curve(x, *self.wall_top)

    def foot(self, x):
        return self._curve(x, *self.wall_foot)

    def ground(self, x):
        """The road's first row in column x."""
        for (x0, x1, _, _, f0, f1, *_) in self.fronts:
            if x0 <= x <= x1:
                return int(round(f0 + (f1 - f0) * (x - x0) / (x1 - x0))) + 1
        return self.foot(x) + 1


# ---- the fronts, drawn flat and laid in perspective. # wall, + pale moulding, - its shadow,
# s shutter, g lit room, n dark glass, r b y the fanlight's coloured panes, i balcony iron,
# I balcony slab, a arcade in shadow, A arcade lit from within

NEAR = ["++++++++++++",
        "------------",
        "############",
        "#+rry##+bby+",
        "#+sggs#+snns",
        "#+sggs#+snns",
        "#+sggs#+snns",
        "#+sggs#+snns",
        "#+sggs#+snns",
        "#+sggs#+snns",
        "#iiiiiiiiiii",
        "#iIiIiIiIiIi",
        "++++++++++++",
        "------------",
        "############",
        "#+byy##+ryb+",
        "#+snns#+sggs",
        "#+snns#+sggs",
        "#+snns#+sggs",
        "#+snns#+sggs",
        "#+snns#+sggs",
        "#+snns#+sggs",
        "#iiiiiiiiiii",
        "#iIiIiIiIiIi",
        "++++++++++++",
        "------------",
        "############",
        "##+++###+++#",
        "#+AAA+#+aaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+",
        "#+AAAA+aaaa+"]
MID = ["++++++++",
       "--------",
       "#rr##yb#",
       "#sg##ns#",
       "#sg##ns#",
       "#sg##ns#",
       "#sg##ns#",
       "iiiiiiii",
       "++++++++",
       "#yb##rr#",
       "#sn##gs#",
       "#sn##gs#",
       "#sn##gs#",
       "#sn##gs#",
       "iiiiiiii",
       "++++++++",
       "########",
       "########",
       "########",
       "+AAA+aaa",
       "+AAA+aaa",
       "+AAA+aaa"]
FAR = ["++++++++",
       "--------",
       "#sg##ns#",
       "#sg##ns#",
       "#sg##ns#",
       "#sg##ns#",
       "iiiiiiii",
       "++++++++",
       "--------",
       "+AA++aa+",
       "+AA++aa+",
       "+AA++aa+",
       "+AA++aa+",
       "+AA++aa+"]

FAR6 = ["++++++", "------", "#gs#ns", "#gs#ns", "#gs#ns", "#gs#ns", "iiiiii", "++++++", "------", "+aa+AA", "+aa+AA",
        "+aa+AA", "+aa+AA"]
FAR4 = ["++++", "----", "#n#g", "#n#g", "#n#g", "iiii", "++++", "+A+a", "+A+a", "+A+a"]


def facade(v, front, seed):
    """One front: its drawing stretched to its height at each column, worn patches in the
    plaster, warm light in the lit rooms."""
    x0, x1, t0, t1, f0, f1, ramp, step, rows = front
    for x in range(x0, x1 + 1):
        u = (x - x0) / (x1 - x0)
        top, foot = int(round(t0 + (t1 - t0) * u)), int(round(f0 + (f1 - f0) * u))
        col = int(round(u * (len(rows[0]) - 1)))
        for y in range(top, foot + 1):
            r = min(len(rows) - 1, int((y - top + 0.5) / (foot - top + 1) * len(rows)))
            ch = rows[r][col]
            down = (y - top) / max(1, foot - top)
            worn = noise(x // 2, y // 2, seed) if rows is NEAR else 0.4
            s = step + 0.8 * down + (0.6 if worn > 0.6 else -0.9 if worn < 0.14 else 0)
            p = {'#': M(ramp, s), '+': M(ramp, s + 1.9), '-': M(ramp, s - 2.0), 's': M('leaf', 4.4 + down, 0.6),
                 'g': C(ck.WINDOW[2 if rows[max(0, r - 1)][col] in 'sgn' else 1]), 'n': M('glass', 2.6, 0.3),
                 'r': C('#D8484E'), 'b': C('#4C7CD0'), 'y': C('#F0B850'), 
                 'i': M('ink', 2.6, 0.5) if rows is NEAR else C('#3A2C48'),
                 'I': M(ramp, s - 1.2), 'a': C('#2A1C3C'),
                 'A': C(ck.WINDOW[4 if rows[r - 1][col] != 'A' else 3 if down < 0.84 else 2])}[ch]
            put(v, x, y, p)


# ---- the cars, facing right: C c roof in the light and in shade, w window, W its gleam, k K
# chrome, T t d turquoise lit, plain and in shade, e E cream flank, b wheel arch, L l the
# headlamp, R tail lamp, p a door's line

CAR = ["............CCCCCCCCCCC...................",
       ".........CCCcccccccccccCCC................",
       "........CcckWWwwkwWWwwwkccC...............",
       ".......CcckWWwwwkWWwwwwwkccC..............",
       "......CccckWwwwwkWwwwwwwwkcC..............",
       "......cccckwwwwwkwwwwwwwwwkc..............",
       "...TTTKKKKKKKKKKKKKKKKKKKKKKKTTTTTT.......",
       "..TZZTTTTTTTTTTTTTTTTTTTTTTTTTTZZZTTTTT...",
       ".Tttttttttttttttttttpttttttttttttttttttt..",
       ".Rtttttttttttttttttkpkttttttttttttttttttt.",
       "RRttttttttttttttttttptttttttttttttttttttt.",
       "kKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKttttk",
       "kEEEbbbbbbbEEEEEEEEEpEEEEEEbbbbbbbEEEEttKK",
       "KKKbbbbbbbbbeeeeeeeepeeeeebbbbbbbbbeeKKKKK",
       "kkkbbbbbbbbbeeeeeeeepeeeeebbbbbbbbbeekkkk.",
       "...bbbbbbbbbddddddddddddddbbbbbbbbb......."]
WHEEL = ["..ooo..",
         ".oOOOo.",
         "oOkKkOo",
         "oOKKkOo",
         "oOkkhOo",
         ".oOOOo.",
         "..ooo.."]
CAR_WHEELS = [(4, 11), (27, 11)]

CAR_ART = ["...............CCCCCCCCCCCCCC.......................",
           "............CCCCCCCCCCCCCCCCCCCC....................",
           "..........CCCccccccccccccccccccCCC..................",
           ".........CcckkWWWwwwkwwWWWwwwwkkccC.................",
           "........CccckWWWwwwwkwWWWwwwwwwwkccC................",
           ".......CcccckWWwwwwwkwWWwwwwwwwwwkccC...............",
           ".......CccckwWwwwwwwkwWwwwwwwwwwwwkcC...............",
           "......Cccccwwwwwwwwwkwwwwwwwwwwwwwwkcc..............",
           "....TTTKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKTTTTTTT.......",
           "..TTZZZTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTZZZZTTTT.....",
           ".TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTtttt...",
           ".tttttttttttttttttttttttpttttttttttttttttttttttttt..",
           "RRtttttttttttttttttttttkpkktttttttttttttttttttttttt.",
           "RRttttttttttttttttttttttptttttttttttttttttttttttttt.",
           "kKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKttttttk",
           "kEEEEbbbbbbbbbEEEEEEEEEEpEEEEEEEEEEbbbbbbbbbEEttttKK",
           "KKKEbbbbbbbbbbbeeeeeeeeepeeeeeeeeebbbbbbbbbbbeeKKKKK",
           "kkkkbbbbbbbbbbbeeeeeeeeepeeeeeeeeebbbbbbbbbbbeekkkkk",
           "kkkkbbbbbbbbbbbeeeeeeeeepeeeeeeeeebbbbbbbbbbbeekkkk.",
           "....bbbbbbbbbbbdddddddddddddddddddbbbbbbbbbbb......."]
WHEEL_ART = ["..ooooo..",
             ".oOOOOOo.",
             "oOOkkkOOo",
             "oOkKKhkOo",
             "oOkKKhkOo",
             "oOkhhhkOo",
             "oOOkkkOOo",
             ".oOOOOOo.",
             "..ooooo.."]
CAR_ART_WHEELS = [(5, 13), (35, 13)]

# the headlamp: round, in a chrome ring
HEADLAMP = [".nkn.", "nLLLn", "kLLLk", "nLLLn", ".nkn."]
HEADLAMP_ART = [".nkkn.", "nLLLLn", "kLLLLk", "kLLLLk", "nLLLLn", ".nkkn."]

PAINT = {'C': '#FFF2D8', 'c': '#D8C0B0', 'w': '#1C2A48', 'W': '#7E6C9C', 'k': '#8C90AC', 'K': '#F4F0F4',
         'T': '#6CE4D8', 'Z': '#D4FFF2', 't': '#22A8AC', 'd': '#0C3844', 'E': '#F4DCC0', 'e': '#B89C98', 'b': '#0A0C16',
         'L': '#FFF6D4', 'R': '#FF4A3C', 'p': '#12666E', 'o': '#14141E', 'O': '#F0E8E0',
         'h': '#7A7C94', 'n': '#4C6080'}

# the little car that passes, facing left, and as it goes round the bend away from us
SMALL = ["......CCCCCC......",
         "....CwwkwwwwC.....",
         ".TTTTTTTTTTTTTTTT.",
         "Lttttttttttttttttr",
         "kttEEEEEEEEEEEEttr",
         "KktoooEEEEEEoooekk",
         "..oOhOo....oOhOo..",
         "...ooo......ooo..."]
TURNING = ["...CCCCCC..",
           "..CwwwwwwC.",
           "TTTTTTTTTTT",
           "ttttrttttrt",
           "tEEtkkkkkkk",
           "oOo.oo...oo"]
AWAY = [["..CCC..", ".wwwww.", "TTTTTTT", "rtttttr", "kkkkkkk", "oo...oo"],
        [".CCC.", ".www.", "rTTTr", "kkkkk", "o...o"],
        ["CCC", "rtr", "o.o"],
        ["r.r"]]
SMALL_PAINT = dict(PAINT, T='#FF9A7C', t='#D8483E', r='#FF3A30', w='#54507C', W='#54507C', L='#FFF0C0', E='#F4DCC0')


def stamp(rows, x0, y0, paint):
    return {(x0 + i, y0 + j): paint[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}


def car_pixels(L):
    """The saloon as {(x, y): colour}: body, wheels, and the sunset's rose on its sunward side."""
    (x0, y0), art = L.car_at, L.art
    f = stamp(L.car, x0, y0, PAINT)
    f.update(stamp(HEADLAMP_ART if art else HEADLAMP, x0 + (45 if art else 36), y0 + (10 if art else 8), PAINT))
    wide = len(L.car[0])
    for (wx, wy) in (CAR_ART_WHEELS if art else CAR_WHEELS):
        f.update(stamp(WHEEL_ART if art else WHEEL, x0 + wx, y0 + wy, PAINT))
    for j, row in enumerate(L.car):
        for i, ch in enumerate(row):
            a = 0.2 * (1 - i / wide) + (0.22 if ch == 't' and 'K' in L.car[j + 1][4:8] else 0)    # darker at the sill
            if ch in 'tEe' and f[(x0 + i, y0 + j)] == PAINT[ch]:
                f[(x0 + i, y0 + j)] = mix(PAINT[ch], '#0E2C50', a)
    return f


# ---- sky, sea, wall, road

def sky_stops(L):
    h = L.horizon
    return [(0, '#050D25'), (12, '#0A1939'), (24, '#142556'), (h - 9, '#2E2C6C'), (h - 6, '#6A3C80'),
            (h - 4, '#B04C78'), (h - 2, '#EC7058'), (h, '#FFB05C')]


def sky(v, L):
    st = sky_stops(L)
    for y in range(64):
        for x in range(64):
            v.back.put(x, y, C(ck.stops_colour(st, y)))
    if v.art:
        for (x, y, a) in ((25, 5, 0.5), (33, 14, 0.35), (51, 6, 0.4), (19, 2, 0.35), (46, 17, 0.3), (57, 4, 0.3)):
            v.back.put(x, y, C(mix(ck.stops_colour(st, y), '#E4ECFF', a)))
        for j, row in enumerate(["..##..", "...##.", "....##", "....##", "#..###", ".####.", "..##.."]):
            for i, ch in enumerate(row):
                if ch == '#':
                    v.back.put(35 + i, 6 + j, C('#FFF2D4'))
    # long thin clouds lit from below by the sun that has gone
    h = L.horizon
    for (x0, x1, y, c) in ((40, 49, h - 5, '#E87474'), (43, 47, h - 6, '#A0528A'), (53, 63, h - 7, '#9A5090'),
                           (56, 63, h - 6, '#F08878')):
        for x in range(x0, x1 + 1):
            v.back.put(x, y, C(c))


def sea_colour(L, x, y):
    d = (y - L.horizon) / 7.0
    return mix('#6A4470', '#14224A', min(1.0, d))


def sea(v, L):
    for x in range(L.vx - 1, 64):
        for y in range(L.horizon + 1, L.top(x)):
            c = sea_colour(L, x, y)
            near = 1 - abs(x - 50) / 11.0
            if near > 0 and noise(x // 3, y, 15) > 0.45:
                c = mix(c, '#FFA468', 0.75 * near)
            put(v, x, y, C(c))


def wall(v, L):
    for x in range(L.vx, 64):
        t, f = L.top(x), L.foot(x)
        for y in range(t, f + 1):
            s = 7.6 if y == t else 3.6 if y == t + 1 else 4.6 - 0.25 * (y - t)
            if y > t + 1 and (x + (y // 2) * 4) % 8 == 0:
                s -= 1.0
            put(v, x, y, M('havana_stone', s + 0.4, 0.5))


def road(v, L):
    """Wet asphalt: violet from the sky it holds, with the sunset's rose in broken upright
    streaks, and a pale kerb under the fronts and the wall."""
    for x in range(64):
        g = L.ground(x)
        for y in range(g, 64):
            d = (y - g) / 16.0
            c = mix('#54406A', '#242446', min(1.0, d * 1.2))
            n = noise(x // 2, 2, 19)
            if n > 0.55 and y > g + 1:
                c = mix(c, '#D06C80', 0.42 * (n - 0.3) * max(0.0, 1.3 - d))
            if y == g:
                c = '#7A6A80'
            put(v, x, y, C(c))


def lamp(v, L, x, top, foot, small=False):
    """A street lamp: an iron post with a lit edge and a round glass globe. Returns the globe."""
    if small:
        for y in range(top + 1, foot + 1):
            put(v, x, y, C('#2A2840'))
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                put(v, x + i, top + j, C(ck.LAMP[0 if i == j == 0 else 3 if i and j else 1]))
        return x, top
    for y in range(top + 4, foot + 1):
        put(v, x, y, C('#6C6480'))
        put(v, x + 1, y, C('#221F36'))
    for i in (-1, 0, 1, 2):
        put(v, x + i, foot, C('#4A4460'))
    globe = {'k': '#4A4460', 'g': ck.LAMP[2], 'G': ck.LAMP[1], 'W': ck.LAMP[0]}
    for j, row in enumerate([".kk.", "gGGg", "GWWG", "gGGg", ".kk."]):
        for i, ch in enumerate(row):
            if ch != '.':
                put(v, x - 1 + i, top - 1 + j, C(globe[ch]))
    return x, top + 1


def lamp_set(L):
    """The lamp near us at the right, then the ones along the wall, smaller toward the bend."""
    x, top = L.lamp
    out = [(x, top, L.foot(x) + 1, False)]
    out += [(x, t, L.top(x) - 1, True) for x, t in (((43, 33), (51, 27)) if L.art else ((38, 35), (48, 32)))]
    return out


# ---- the wave

BURST = 18          # the first frame of the burst
RISE = [0.34, 0.62, 0.84, 1.0]      # how tall the fan stands in each rising pose, two frames a pose
HANG = 30           # the frame the spray starts to thin
SPRAY = ['#54487C', '#8674A4', '#B8A4C6', '#E4D0DA', '#FFF0DE']


def fan_strength(L, x, y, grown):
    """The wave's fan at (x, y) when it stands `grown` (0..1) of its full height: a lilac body
    with cream jets springing from it, each jet a tapering stroke that leans out from the foot
    and ends in a loose drop. 0 outside it."""
    cx = L.burst
    foot = L.top(cx) + 1
    up = foot - y
    tall = max(h for _, h, _ in L.jets)
    # the body: a ragged dome of spume behind the jets
    half = 12.0 * (0.55 + 0.45 * grown)
    dome = 0.66 * tall * grown * math.sqrt(max(0.0, 1 - ((x - cx - 1) / half) ** 2))
    dome *= 0.8 + 0.32 * noise(x // 2, 5, 71)
    best = 0.0 if up > dome else 0.74 - 0.3 * up / (0.66 * tall * grown)
    for lean, high, wide in L.jets:
        u = up / (high * grown)
        mid = cx + 0.5 * lean + 0.8 * lean * (up / high) ** 1.3
        off = abs(x + 0.2 - mid)
        if 0 <= u <= 1:
            w = wide * (1.25 - 0.8 * u)
            if L.art and u > 0.68 and noise(x, y, 91) > 0.72:    # the tall tips break up
                continue
            if off < w:
                best = max(best, (1.0 if off < 0.6 * w else 0.78) - 0.2 * max(0.0, u - 0.6))
            elif off < w + 1.5 * (1 - 0.6 * u) and u < 0.86:
                best = max(best, 0.56 - 0.2 * u)
        if grown == 1.0 and 0.6 < u < 1.2 and off < 3.5 and noise(x, y, 47) > 0.9:
            best = max(best, 0.62)                      # loose drops round the tips
    return best


def fan(L, k):
    """{(x, y): strength 0..1} of the spray in frame k. At any pixel it rises as the fan grows
    and only falls once it thins, the top of the fan first."""
    out = {}
    if k < BURST or k >= 44:
        return out
    grown = RISE[min(len(RISE) - 1, (k - BURST) // 2)]
    foot = L.top(L.burst) + 1
    tall = max(h for _, h, _ in L.jets)
    for x in range(L.burst - 20, 64):
        for y in range(0, L.top(x)):
            if not L.art and x <= 55 and y <= 28:       # clear of the clock's space and the pixels beside it
                continue
            a = fan_strength(L, x, y, grown)
            if a and k >= HANG:
                step = (k - HANG) // 2 + 1
                a = min(a, 0.95 - 0.1 * step)           # the jets soften into mist
                a -= step * (0.05 + 0.16 * min(1.0, (foot - y) / tall)) + 0.08 * noise(x // 2, y // 2, 33)
            if a > 0.06:
                out[(x, y)] = min(1.0, a)
    return out


def run_off(L, k):
    """{(x, y): strength} of the water that comes over the wall and runs down its face."""
    out = {}
    if k < BURST + 4 or k >= 47:
        return out
    cx, half = L.burst, 11
    for x in range(int(cx - half * 0.75), min(64, int(cx + half * 0.8) + 1)):
        col = noise(x, 1, 52)
        for y in range(L.top(x), L.foot(x) + 2):
            j = y - L.top(x)
            if k < BURST + 4 + 2 * (j // 2 + (col < 0.4)):
                continue
            a = 0.85 - 0.06 * j - 0.3 * (col < 0.45)
            if k >= HANG + 2:
                a -= ((k - HANG - 2) // 2 + 1) * (0.1 + 0.08 * (col < 0.6)) * (1.2 - 0.06 * j)
            if a > 0.06:
                out[(x, y)] = a
    return out


def swell(L, k):
    """{(x, y): colour} of the swell running in to the wall before it bursts."""
    out = {}
    for (k0, k1, dy, half, a) in ((8, 11, 2, 5, 0.35), (12, 14, 3, 7, 0.5), (15, 17, 4, 9, 0.75)):
        if k0 <= k <= k1:
            cx = L.burst
            for x in range(cx - half, min(64, cx + half + 1)):
                y = L.horizon + dy - (1 if abs(x - cx) < half * 0.5 else 0)
                if y < L.top(x):
                    out[(x, y)] = mix(sea_colour(L, x, y), '#F0D8E0', a)
                if y + 1 < L.top(x):
                    out[(x, y + 1)] = mix(sea_colour(L, x, y + 1), '#101A3C', 0.6)
    return out


# ---- the little car's drive, as held poses (first frame, sprite, x, y)

def drive(L):
    if L.art:
        side = [(1, 61), (3, 56), (5, 51), (7, 46), (9, 41), (11, 36)]
        return [(k, SMALL, x, 46) for k, x in side] + [(13, TURNING, 40, 44), (15, AWAY[0], 41, 42),
                                                       (18, AWAY[1], 42, 41), (21, AWAY[2], 43, 40), (24, AWAY[3], 43, 40), (28, None, 0, 0)]
    side = [(1, 61), (3, 56), (5, 51), (7, 46), (9, 41), (11, 36)]
    return [(k, SMALL, x, 46) for k, x in side] + [(13, TURNING, 34, 44), (15, AWAY[0], 35, 43), (18, AWAY[1], 36, 42),
                                                   (21, AWAY[2], 37, 41), (24, AWAY[3], 37, 41), (28, None, 0, 0)]


def little_car(L, k):
    now = None
    for pose in drive(L):
        if pose[0] <= k:
            now = pose
    if not now or now[1] is None:
        return {}
    return stamp(now[1], now[2], now[3], SMALL_PAINT)


# ---- the people on the wall

def people(L, k):
    """Two people sitting on the wall with their backs to us; when the wave goes up, one
    raises an arm and both lean a pixel closer."""
    x, y = L.people, L.top(L.people)
    up = BURST + 2 <= k < 36
    f = {}
    for (dx, hair, skin, coat) in ((0, '#1E1622', '#A86C4C', '#F4E6D0'), (4 - up, '#2A1A1C', '#8C5438', '#E8B83C')):
        for i in (0, 1):
            f[(x + dx + i, y - 5)] = hair
            f[(x + dx + i, y - 4)] = skin if i else hair
        for j in (3, 2, 1):
            for i in (0, 1):
                f[(x + dx + i, y - j)] = coat if i else mix(coat, '#2A2048', 0.35)
        for i in (0, 1):
            f[(x + dx + i, y)] = '#2A2C50'
    if up:
        f[(x - 1, y - 4)] = f[(x - 1, y - 5)] = '#A86C4C'
        f[(x - 1, y - 3)] = '#F4E6D0'
    return f


# ---- what the wet road holds

def reflections(v, L, car, k):
    """The lamps as long warm streaks, the headlamp's pool and the saloon's own colours upside
    down under its wheels. The streaks lean a pixel aside and back once a loop."""
    f = {}

    def under(x, y):
        p = v.base.get(x, y)
        return f.get((x, y)) or (v.colour(p, x, y, 0) if p else '#000000')

    def lay(x, y, c, a):
        if 0 <= x < 64 and L.ground(x) < y < 64 and (x, y) not in car and a > 0.04:
            f[(x, y)] = mix(under(x, y), c, min(0.9, a))

    foot = max(y for _, y in car)
    for (x, y), c in car.items():                       # mirrored, squeezed to half
        d = foot - y
        if d % 2 == 0:
            lay(x, foot + 1 + d // 2, c, 0.42 - 0.05 * (d // 2))
    for (lx, top, g, small) in lamp_set(L):
        reach = 5 if small else 15
        g = max(g, L.foot(lx) + 1)
        for y in range(g + 1, min(64, g + 1 + reach)):
            d = (y - g) / reach
            held = (k - 1) // 4 * 4 + 1                 # each lean held four frames
            w = 0 if small else int(round(0.7 * math.sin(2 * math.pi * held / FRAMES + 0.5 * (y - g))))
            for dx, a in ((-2, 0.12), (-1, 0.4), (0, 0.8), (1, 0.62), (2, 0.25)):
                if small and abs(dx) > 1:
                    continue
                lay(lx + dx + w, y, ck.LAMP[2], a * (1 - 0.6 * d) * (0.6 if small else 1.0 if (y - g) % 4 else 0.45))
    hx = L.car_at[0] + len(L.car[0]) - 1                # the headlamp's light lying on the road
    for x in range(hx - 6, 64):
        for y in range(foot - 4, 64):
            q = math.hypot((x - hx - 7) / 13.0, (y - foot) / 4.0)
            if q < 1:
                lay(x, y, '#FFB45C', 0.75 * (1 - q))
    return f


# ---- the picture

def paint(v):
    L = Layout(v.art)
    sky(v, L)
    sea(v, L)
    road(v, L)
    for i in reversed(range(len(L.fronts))):
        facade(v, L.fronts[i], 60 + i)
    wall(v, L)
    posts = set()
    for (x, top, g, small) in lamp_set(L):
        before = dict(v.base.px)
        gx, gy = lamp(v, L, x, top, g, small)
        if not small:
            posts = {p for p, c in v.base.px.items() if before.get(p) != c}
        ck.lamp_light(gx, gy, 8 if small else 20, 1.6 if small else 2.0, tint=0.7).apply(v)
    glow = [(x, top) for (x, top, _, small) in lamp_set(L) if not small][0]
    for x in range(glow[0] - 6, 64):                    # the globe's halo on the evening sky
        for y in range(glow[1] - 5, glow[1] + 8):
            d = math.hypot(x - glow[0] - 0.5, y - glow[1] - 1)
            if d < 5 and (v.art or x > 54) and (x, y) not in posts and y < L.horizon:
                v.back.put(x, y, C(mix(v.back.get(x, y)[1], '#C88048', 0.4 * (1 - d / 5))))
    car = car_pixels(L)
    for (x, y), c in car.items():
        put(v, x, y, C(c))

    wet = [reflections(v, L, car, k) for k in range(FRAMES)]
    v.anim('wet road', wet, role='light', lit=False)

    def behind(k, x, y):
        p = v.base.get(x, y) or v.back.get(x, y)
        return wet[k].get((x, y)) or v.colour(p, x, y, 0)

    frames = []
    for k in range(FRAMES):
        f = dict(swell(L, k))
        for field in (run_off(L, k), fan(L, k)):
            for (x, y), a in field.items():
                if (x, y) in posts or not 0 <= y < 64:
                    continue
                c = SPRAY[min(4, int(a * 5))]
                f[(x, y)] = mix(f.get((x, y)) or behind(k, x, y), c, min(1.0, 0.25 + a))
        f.update(people(L, k))
        f.update(little_car(L, k))
        frames.append({p: c for p, c in f.items() if p not in car and 0 <= p[0] < 64 and 0 <= p[1] < 64})
    v.anim('story', frames, lit=False)


if __name__ == '__main__':
    _, problems, code = ck.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    ck.finish(problems, code)
