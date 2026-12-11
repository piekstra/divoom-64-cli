"""drive-in: Drive-In Double Feature, a picture of Film I: After Dark.

A 1950s drive-in on a warm summer night, from behind the cars. The big screen glows
under the clock and shows a black-and-white double feature: a cowboy gallops past a
cactus in front of the sun, the countdown leader counts 3, 2, 1, and a flying saucer
drifts over a sleeping town with its cone of light on; then a scratched frame while the
reels change. Three finned cars stand in a row facing it, dark against the grass, their
roofs and fins and chrome edged by the screen's light, tail lights red; a couple sits
close in the middle one's back window, and her head goes to his shoulder when the saucer
comes. Speaker posts stand between the cars. On the right the projector's beam crosses the dark to the screen with
dust sparkling in it; on the left the snack bar's window is warm and its red EAT sign
blinks over a teal tube. The screen's light on the cars, the grass and the beam follows
what the film shows, frame by frame. The face keeps the sky plain behind the clock; the
art version stands the screen taller under the Milky Way, with a crescent moon and a
shooting star.

Helpers here that another design could use: film_grey() and leader() (a black-and-white
film's greys and its countdown), beam_shape(), lit_beam() and motes() (a projector's
beam and the dust in it), milky_way(), shooting_star() and sprite().
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix, noise  # noqa: E402

SLUG = 'drive-in'
FRAMES = 20
SPEED = 200
META = {"title": "Drive-In Double Feature", "category": "creative",
        "description": "A cowboy, then a flying saucer: finned cars watch a double feature under the stars at "
                       "a 1950s drive-in. #drivein #retro #pixelart"}

fk.paint_kit.register_ramps({
    # the field the cars stand on: summer grass, dark until the screen lights it
    'drive_grass': ['#07080C', '#0B0D12', '#101418', '#161C1D', '#1E2623', '#2B342B',
                    '#3D4636', '#555B44', '#757558', '#9B9674', '#C4BB98'],
    # car paint at night, lit toward the screen's ivory
    'drive_teal':  ['#05090E', '#081219', '#0C1C24', '#102830', '#16383F', '#1F4D52',
                    '#2F6868', '#4C8A84', '#7DB0A4', '#B4D2C2', '#E8F0DE'],
    'drive_cherry': ['#0B0508', '#16080D', '#230C14', '#33111B', '#461823', '#5E222D',
                     '#7E343A', '#A0504E', '#C37F72', '#E0B49E', '#F8E8D2'],
    # a car's window, the screen's light coming through it
    'drive_pane':  ['#0A0910', '#16131D', '#231E2A', '#332C38', '#463D46', '#5E5356',
                    '#7A6C68', '#988878', '#B8A68C', '#D6C6A6', '#F2E6C8'],
    'drive_butter': ['#0A0806', '#14100B', '#201910', '#2E2416', '#3F321E', '#564528',
                     '#746038', '#978050', '#BCA672', '#DDCB9C', '#F8EED0'],
})

# ---- the night

SKY = [(0, '#05060E'), (14, '#090A1A'), (26, '#14132C'), (34, '#221A3C'), (41, '#3A2546'), (47, '#643A4E')]
TREES = '#0E0A17'
GROUND_Y = 47

# ---- the screen

PX0, PX1 = 14, 45                 # the picture's columns
PY1 = 45                          # its last row
FACE_TOP, ART_TOP = 27, 19        # its first row: on the face, in the art version
W = PX1 - PX0 + 1

GREYS = [(0.0, '#15111A'), (0.3, '#4A424A'), (0.6, '#A0968C'), (0.85, '#EADFC8'), (1.0, '#FFF9E8')]


def film_grey(l):
    """A warm black-and-white film's grey for lightness l (0..1), in steps of 1/16."""
    l = round(max(0.0, min(1.0, l)) * 16) / 16
    for (a, c0), (b, c1) in zip(GREYS, GREYS[1:]):
        if a <= l <= b:
            return mix(c0, c1, (l - a) / (b - a))
    return GREYS[-1][1]


DIGITS = {
    '3': [".#####.", "##...##", ".....##", ".....##", "..####.", "..####.", ".....##", ".....##", ".....##", "##...##", ".#####."],
    '2': [".#####.", "##...##", ".....##", ".....##", "....##.", "...##..", "..##...", ".##....", "##.....", "##.....", "#######"],
    '1': ["...##..", "..###..", ".####..", "...##..", "...##..", "...##..", "...##..", "...##..", "...##..", "...##..", ".######"],
}


def leader(digit, part, h, field=0.95):
    """One frame of a countdown leader, W x h: the digit in a ring on a field of lightness
    `field` with cross hairs, darker behind the hand, which has swept `part` (0..1) of the
    way round. Returns {(x, y): lightness}."""
    out = {}
    cx, cy = (W - 1) / 2, (h - 1) / 2
    r = min(cy - 0.5, 10.5)
    for y in range(h):
        for x in range(W):
            dx, dy = x - cx, y - cy
            swept = (math.atan2(dx, -dy) / (2 * math.pi)) % 1.0 < part
            d = math.hypot(dx, dy)
            l = field * (0.7 if swept else 1.0)
            if d > r + 0.6 and (abs(dy) <= 0.5 or abs(dx) <= 0.5):
                l *= 0.64                                        # the cross hairs, outside the ring
            if abs(d - r) <= 0.62:
                l = 0.28 * field / 0.95                          # the ring
            out[(x, y)] = l
    rows = DIGITS[digit]
    x0, y0 = int(cx + 0.5) - 3, int(math.floor(cy - len(rows) / 2 + 0.5))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '#':
                out[(x0 + i, y0 + j)] = 0.05
    return out


RIDER = [".......hhh...........",
         ".....hhhhhhh.........",
         ".......hhh...........",
         ".......ss.......m....",
         "......ssss.....mm....",
         "......sssss...mmmm...",
         "......ssssssmmmmmmm..",
         ".tt...sss...mmm..mm..",
         "tttt.bbsbb.mmm.......",
         "tt.bbbbssbbmmm.......",
         "t.bbbbbbssbbbb.......",
         "..bbbbbbbbbbbb......."]
LEGS = [["..bbb......bbb.......",
         ".bbb.........bbbb....",
         "bbb.............bb...",
         "b...................."],
        ["..bbb......bbb.......",
         "..bb.........bbb.....",
         "...bb..........b.....",
         "...bb.........bb....."],
        ["..bbbb....bbbb.......",
         "....bbb..bbb.........",
         "......bb..bb.........",
         ".....bb..bb.........."],
        ["..bbb.....bbbb.......",
         ".bbb........bb.......",
         "bb..........bb.......",
         "bb.........bb........"]]
CACTUS = ["..##..",
          "..##..",
          "..##.#",
          "#.##.#",
          "#.####",
          "####..",
          "..##..",
          "..##..",
          "..##.."]
RIDER_X = 6
# a smaller rider, where the picture is low (the face)
PONY = ["......hhh..........",
        "....hhhhhhh........",
        "......hh...........",
        ".....sss......m....",
        ".....ssss....mm....",
        ".....sssss..mmmm...",
        ".....ss....mmmmmm..",
        ".t...ss...mmm..mm..",
        "tttbbsssbbmmm......",
        "t.bbbbssbbbb.......",
        "..bbbbbsbbbb......."]
PONY_LEGS = [["..bb.....bbb.......",
              ".bb........bb......",
              "bb..........bb....."],
             ["..bb.....bbb.......",
              "..bb......bbb......",
              "...b........b......"],
             ["..bbb...bbb........",
              "....bb.bb..........",
              ".....b.b..........."],
             ["..bb.....bb........",
              ".bb......bb........",
              ".b........b........"]]
PONY_X = 6


def western(j, h):
    """Frame j of the western, W x h: a cowboy galloping right across a low white sun, mesas
    behind sliding by slowly and a cactus quickly. Returns {(x, y): lightness}."""
    out = {}
    floor = h - (2 if h < 22 else 3)                             # the first row of the ground
    low = h < 22
    rider, legs, at = (PONY, PONY_LEGS, PONY_X) if low else (RIDER, LEGS, RIDER_X)
    r = 8.8 if low else 10.4
    sun = (15.5, floor - 0.5 - r * 0.95)
    for y in range(h):
        for x in range(W):
            l = 0.71 + 0.17 * y / floor
            if math.hypot(x - sun[0], y - sun[1]) <= r:
                l = 1.0
            out[(x, y)] = l
    for x in range(W):
        u = (x + 0.5 * j + 2) % 34
        top = (4 if low else 6) if 22 <= u < 29 else 3 if 19 <= u < 32 else 4 if 3 <= u < 6 else 1
        for y in range(floor - top, floor):                      # the mesas
            out[(x, y)] = 0.54
        for y in range(floor, h):                                # the ground
            out[(x, y)] = 0.34 if y == floor else 0.24
    for x in range(W):                                           # tufts going by
        if (x + 3 * j) % 11 in (0, 1):
            out[(x, floor + 1)] = 0.45
    cx = W - 1 - 4 * j
    for i, row in enumerate(CACTUS):
        for k, ch in enumerate(row):
            p = (cx + k, floor + 1 - len(CACTUS) + i)
            if ch == '#' and p in out:
                out[p] = 0.3
    pose = (j + 3) % 4
    y0 = floor + 1 - len(rider) - len(legs[0]) + (-1 if pose == 2 else 0)
    for i, row in enumerate(rider + legs[pose]):
        for k, ch in enumerate(row):
            p = (at + k, y0 + i)
            if ch != '.' and p in out:
                out[p] = 0.0
    for p in ((at - 2 - j % 2, floor - 1), (at - 4 - j % 2, floor)):      # dust behind the hooves
        out[p] = 0.7
    return out


SAUCER = [".....hdddd.....",
          "....hhddddd....",
          "..wwwwwwwwwww..",
          "mmmmmmmmmmmmmmm",
          "..ulululululu.."]
SAUCER_GREY = {'h': 1.0, 'd': 0.86, 'w': 0.8, 'm': 0.56, 'u': 0.16, 'l': 1.0}
# the little town it comes to: houses, a water tower, a lit window or two
TOWN = ["......................####......",
        "......................####......",
        "....#.................####...#..",
        "...###......#..........##...###.",
        "..#####....###...#.....##..#####",
        ".#######..#####.###....##..#####",
        "..#*#*#...#*##..###...####.#*#*#",
        "################################"]
TOWN_STARS = [(3, 2), (28, 1), (25, 6), (13, 1), (19, 0), (1, 10), (30, 9), (17, 9)]


def saucer_x(j):
    """The column the saucer's middle is over in frame j of its picture."""
    return 9 + 2 * j


def saucers(j, h):
    """Frame j of the saucer picture, W x h: a flying saucer drifting right over a dark
    little town at night, its cone of light whitening what it crosses. Returns
    {(x, y): lightness}."""
    out = {}
    for y in range(h):
        for x in range(W):
            out[(x, y)] = 0.2 + 0.12 * y / h                     # the night, paler low down
    for (x, y) in TOWN_STARS:
        out[(x, y)] = 0.55
    cx = saucer_x(j)
    top = (1 if h < 22 else 4) + (1 if j % 4 in (1, 2) else 0)
    foot = top + len(SAUCER)
    for y in range(foot, h):
        half = 2.5 + 4.5 * (y - foot) / (h - 1 - foot)
        for x in range(W):
            if abs(x - cx) <= half:
                out[(x, y)] = 0.9 - 0.22 * (y - foot) / (h - 1 - foot)
    for i, row in enumerate(TOWN):
        y = h - len(TOWN) + i
        half = 2.5 + 4.5 * (y - foot) / (h - 1 - foot)
        for x, ch in enumerate(row):
            if ch != '.':
                inside = abs(x - cx) <= half
                out[(x, y)] = (0.4 if inside else 0.09) if ch == '#' else 0.75
    for i, row in enumerate(SAUCER):
        for k, ch in enumerate(row):
            p = (cx - 7 + k, top + i)
            if ch == '.' or p not in out:
                continue
            l = SAUCER_GREY[ch]
            if ch in 'ul':
                l = SAUCER_GREY['l' if (k + j) % 4 == 1 else 'u']          # the lights run round its rim
            out[p] = l
    return out


def reel_change(h):
    """The frame between the two reels: grey film, a scratch down it, the changeover dot
    burning in its corner. Returns {(x, y): lightness}."""
    out = {}
    for y in range(h):
        for x in range(W):
            edge = min(x, W - 1 - x, y, h - 1 - y)
            out[(x, y)] = 0.54 - 0.07 * max(0, 3 - edge)
        out[(9 + (y > h // 3), y)] = 0.85
        if h // 4 < y < h - 4:
            out[(21, y)] = 0.28
    for y in range(h):
        for x in range(W):
            d = math.hypot(x - (W - 6), y - 5)
            if d <= 2.3:
                out[(x, y)] = 1.0 if d <= 1.5 else 0.7
    return out


WESTERN, COUNT, SCARE = 8, 3, 8                                  # frames of each; then one of reel change
FIRST = 1                                                        # the loop starts this far into the western


def reel(k):
    """What is on the screen at frame k, and the frame of it: ('western', 3). The western
    runs over the loop's seam, so the cuts fall inside the loop."""
    j = (k + FIRST) % FRAMES
    for name, length in (('western', WESTERN), ('leader', COUNT), ('saucers', SCARE), ('change', 1)):
        if j < length:
            return name, j
        j -= length


def film(k, h):
    """The screen's picture at frame k: {(x, y): lightness}, W x h. The leader darkens as
    it counts, so the cut to the night picture after it is a small one."""
    name, j = reel(k)
    if name == 'western':
        return western(j, h)
    if name == 'leader':
        return leader('321'[j], (0.3, 0.6, 0.88)[j], h, (0.90, 0.80, 0.72)[j])
    if name == 'saucers':
        return saucers(j, h)
    return reel_change(h)


def screen_light(h):
    """How bright the screen is at each frame, 0..1, from the film's own mean lightness."""
    means = []
    for k in range(FRAMES):
        f = film(k, h)
        means.append(sum(f.values()) / len(f))
    lo, hi = min(means), max(means)
    return [0.36 + 0.56 * (m - lo) / max(1e-6, hi - lo) for m in means]


def cone_light(x, k):
    """The saucer's light on the cars at column x, 0..1, under wherever its cone is."""
    name, j = reel(k)
    if name != 'saucers':
        return 0.0
    return max(0.0, 1 - abs(x - PX0 - saucer_x(j)) / 13) ** 1.5


LIGHT = screen_light(PY1 - FACE_TOP + 1)
LEVELS = fk.blink(FRAMES, '########.+.##...####')       # the EAT sign


# ---- painting

def smooth2(x, y, scale, k=0):
    """Smooth 2-D noise, 0..1."""
    gx, gy = x / scale, y / scale
    ix, iy = math.floor(gx), math.floor(gy)
    tx, ty = gx - ix, gy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = noise(ix, iy, k) * (1 - tx) + noise(ix + 1, iy, k) * tx
    b = noise(ix, iy + 1, k) * (1 - tx) + noise(ix + 1, iy + 1, k) * tx
    return a * (1 - ty) + b * ty


def milky_way(x, y):
    """How bright the Milky Way is at (x, y), 0..1: a soft band climbing from the left to
    the top right, with a dark rift along it."""
    d = y - (17.5 - 0.25 * x) + 1.5 * (smooth2(x, 0, 12, 5) - 0.5)
    g = math.exp(-(d / 5.5) ** 2) * (0.62 + 0.38 * smooth2(x, y, 6, 3))
    g -= 0.42 * math.exp(-((d + 0.6) / 1.1) ** 2) * smooth2(x, y * 0.5, 7, 11)
    return round(max(0.0, min(1.0, g)) * 6) / 6


STARS = [(2, 3, 2), (9, 2, 1), (2, 20, 1), (58, 5, 2), (61, 14, 1), (56, 20, 1), (62, 24, 1), (10, 23, 1)]
ART_STARS = [(16, 3, 1), (22, 6, 1), (29, 2, 2), (35, 4, 1), (18, 10, 2), (21, 13, 1), (25, 11, 1), (28, 13, 1),
             (30, 9, 1), (33, 12, 2), (37, 8, 1), (39, 11, 1), (42, 6, 1), (44, 9, 2), (47, 5, 1), (48, 12, 1),
             (51, 3, 1), (53, 8, 1), (55, 1, 1), (57, 10, 1), (14, 16, 1), (24, 16, 1), (40, 15, 1), (52, 15, 1),
             (45, 1, 1)]
STAR = {1: '#77749A', 2: '#E4E0F0'}


def sky(v):
    top = ART_TOP if v.art else FACE_TOP
    beam = beam_shape(top)
    for y in range(0, GROUND_Y + 1):
        for x in range(64):
            c = fk.stops_colour(SKY, y)
            if v.art:
                c = mix(c, '#7C78B8', 0.5 * milky_way(x, y))
            # the screen's glow on the air round it
            dx = max(PX0 - 1 - x, 0, x - PX1 - 1)
            dy = max(top - 1 - y, 0, y - PY1 - 1)
            d = math.hypot(dx, dy)
            if 0 < d < 8 and (v.art or y > 26) and (x, y) not in beam:
                c = mix(c, '#C8A0A8', 0.3 * (1 - d / 8) ** 1.6)
            v.back.put(x, y, C(c))
    for (x, y, s) in STARS + (ART_STARS if v.art else []):
        v.back.put(x, y, C(STAR[s]))


MOON = ["..##..",
        ".##...",
        "##....",
        "##....",
        "##....",
        "###..#",
        ".####."]


def moon(v):
    """A crescent in the top left corner."""
    for j, row in enumerate(MOON):
        for i, ch in enumerate(row):
            if ch == '#':
                v.back.put(3 + i, 8 + j, C('#E6CC9C' if (i, j) in ((3, 0), (2, 1), (1, 4), (5, 5)) else '#FFEFC8'))


def trees(v):
    """The dark line of trees along the horizon."""
    tops = {}
    for (cx, r) in ((50, 4), (55, 3.5), (59.5, 4.5), (64, 4), (13, 5), (9, 6)):
        for x in range(64):
            if abs(x - cx) < r:
                y = 47 - math.sqrt(r * r - (x - cx) ** 2) * 1.05
                tops[x] = min(tops.get(x, 99), y)
    for x in range(64):
        for y in range(min(46, int(round(tops.get(x, 46)))), GROUND_Y + 1):
            v.base.put(x, y, C(TREES))


def field(v):
    """The grass, lit nearest the screen."""
    for y in range(GROUND_Y, 64):
        for x in range(64):
            near = max(0.0, 1 - (y - GROUND_Y) / 10)
            v.base.put(x, y, M('drive_grass', 1.2, 0.3 + 0.7 * near))


def screen(v):
    """The screen's frame; the film is drawn over it."""
    top = ART_TOP if v.art else FACE_TOP
    for y in range(top - 1, PY1 + 2):
        for x in range(PX0 - 1, PX1 + 2):
            v.base.put(x, y, C('#1D1724'))


def sprite(v, x0, y0, rows, legend):
    """Rows of letters into the base; each letter's material from legend. Returns {(x, y): letter}."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            p = (x0 + i, y0 + j)
            if ch in legend and 0 <= p[0] < 64 and 0 <= p[1] < 64:
                v.base.put(*p, legend[ch])
                out[p] = ch
    return out


CAR = [".......rrrrrrrrrr.......",
       ".....rrbbbbbbbbbbrr.....",
       "....rbbwwwwwwwwwwbbr....",
       "....bbwwwwwwwwwwwwbb....",
       "...rbwwwwwwwwwwwwwwbr...",
       "...bbwwwwwwwwwwwwwwbb...",
       "r..bbwwwwwwwwwwwwwwbb..r",
       "rr.bxxxxxxxxxxxxxxxxb.rr",
       "erdddddddddddddddddddrre",
       "eellllllllllllllllllllee",
       "eTTemmmmmmmmmmmmmmmmeTTe",
       "eTtemmmmmmmmmmmmmmmmetTe",
       "eeeeeeeeeeppppeeeeeeeeee",
       "CCCccccCccppppccCccccCCC",
       "gggggggggggggggggggggggg",
       ".kkkkk.kkkkkkkkkk.kkkkk.",
       ".kkkkk............kkkkk."]
CAR[8] = "errddddddddddddddddddrre"
HEADS = ["...hhh...HHH....",
         "..hhhhh.HHHHH...",
         "..hhhhh.HHHHHq..",
         ".sssssssSSSSSS.."]
LEAN = ["...hhh..........",
        "..hhhhhHHH......",
        "..hhhhhHHHHq....",
        ".ssssssSSSSS...."]


def car_legend(paint):
    return {'r': M(paint, 4.0, 1.0), 'b': M(paint, 2.6, 0.2), 'd': M(paint, 1.0, 0.1),
            'l': M(paint, 4.2, 0.6), 'm': M(paint, 3.8, 0.2), 'e': M(paint, 3.0, 0.15),
            'w': M('drive_pane', 3.4, 1.0), 'x': M('drive_pane', 0.6, 0.1),
            'T': C('#FF4038'), 't': C('#FF9A80'), 'p': M('paper', 4.6, 0.3),
            'c': M('chrome', 4.0, 0.5), 'C': M('chrome', 5.4, 0.6), 'g': M('chrome', 2.2, 0.2),
            'k': C('#050509')}


CARS = [(-6, 'drive_cherry'), (20, 'drive_teal'), (46, 'drive_butter')]
CAR_Y = 47


def cars(v):
    """The three cars. Returns the tail lights' places."""
    lamps = []
    for (x0, paint) in CARS:
        sprite(v, x0, CAR_Y, CAR, car_legend(paint))
        lamps += [(x0 + 1.5, CAR_Y + 11), (x0 + 21.5, CAR_Y + 11)]
    return lamps


HAIR = {'h': ('#221519', '#4A363A'), 'H': ('#7A3C22', '#B8683C')}     # his and hers, and the screen's edge on them
CLOTHES = {'s': '#22304E', 'S': '#7E2238', 'q': '#FF6A88'}


def couple():
    """The couple in the middle car's back window, frame by frame: her head goes down on
    his shoulder when the saucer comes."""
    x0, y0 = CARS[1][0] + 4, CAR_Y + 3
    out = []
    for k in range(FRAMES):
        rows = LEAN if reel(k)[0] in ('saucers', 'change') and reel(k) != ('saucers', 0) else HEADS
        f = {}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in HAIR:
                    f[(x0 + i, y0 + j)] = HAIR[ch][1 if j == 0 or rows[j - 1][i] == '.' else 0]
                elif ch in CLOTHES:
                    f[(x0 + i, y0 + j)] = CLOTHES[ch]
        out.append(f)
    return out


def others(v):
    """Whoever is in the cars either side, dark in their windows."""
    for (cx, cy) in ((2, 51), (9, 50), (56, 50), (62, 51)):
        for y in range(cy, CAR_Y + 7):
            for x in range(cx - 2, cx + 3):
                if abs(x - cx) < 2 or y > cy:
                    v.base.put(x, y, C('#3A2E34' if y == cy else '#1C161E'))


def speakers(v):
    """The speaker posts in the gaps between the cars: a box hung either side of a post."""
    for x in (18, 44):
        for y in range(48, 64):
            v.base.put(x, y, M('iron', 3.2, 0.5))
            v.base.put(x + 1, y, M('iron', 2.0, 0.4))
        for x0 in (x - 3, x + 2):
            for j, row in enumerate(("CCC", "cgc", "ccc")):
                for i, ch in enumerate(row):
                    v.base.put(x0 + i, 49 + j, {'C': M('chrome', 4.4, 0.8), 'c': M('chrome', 3.0, 0.4),
                                                'g': M('iron', 0.8, 0.2)}[ch])


# ---- the snack bar

def snack_bar(v):
    """The hut, its lit window, its roof. Returns the sign's tubes and the eave's tube."""
    for y in range(36, 49):
        for x in range(0, 12):
            v.base.put(x, y, M('drive_teal', 2.6 if x % 3 else 1.8, 0.2))
    for x in range(0, 12):
        v.base.put(x, 34, M('stone', 3.6, 0.6))
    for x in range(0, 12):                                       # the awning
        stripe = (x // 2) % 2
        v.base.put(x, 36, C('#F2DFC0' if stripe else '#C8343C'))
        v.base.put(x, 37, C('#C4A988' if stripe else '#8E1E2C'))
    for y in range(38, 43):                                      # the window
        for x in range(0, 11):
            v.base.put(x, y, C('#FFE2A0' if y < 40 else '#FFC870' if y < 42 else '#F0A048'))
    for (x, y, c) in ((3, 38, '#FFF9E8'), (4, 38, '#FFF9E8'), (5, 38, '#FFF9E8'),     # who serves: a paper hat
                      (3, 39, '#6A3C28'), (4, 39, '#6A3C28'), (5, 39, '#6A3C28'),
                      (3, 40, '#7E4A30'), (4, 40, '#7E4A30'), (5, 40, '#6A3C28'),
                      (2, 41, '#5A2430'), (3, 41, '#5A2430'), (4, 41, '#5A2430'), (5, 41, '#5A2430'), (6, 41, '#5A2430'),
                      (2, 42, '#5A2430'), (3, 42, '#5A2430'), (4, 42, '#5A2430'), (5, 42, '#5A2430'), (6, 42, '#5A2430'),
                      (8, 40, '#FFF9E8'), (9, 40, '#FFF1C0'), (8, 41, '#D83A40'), (9, 41, '#F2DFC0'),   # popcorn
                      (8, 42, '#D83A40'), (9, 42, '#F2DFC0')):
        v.base.put(x, y, C(c))
    for x in range(0, 12):
        v.base.put(x, 43, M('chrome', 6.5, 0.4))
    for x in (2, 9):
        v.base.put(x, 33, M('iron', 3.0, 0.5))
    return fk.lettering('EAT', 1, 28), {(x, 35) for x in range(0, 12)}


# the projector's beam, dim .. bright
BEAM = ['#2B2640', '#40374A', '#5C4F56', '#82715F', '#AE9A7C', '#DAC598', '#FFF0C8']
LENS = (68.0, 36.5)                                              # where it comes from, off the panel


def beam_shape(top):
    """The projector's beam, from off the right of the panel to the screen's right side:
    {(x, y): step in BEAM}, brightest where it comes in and along its middle, so its rays
    run to the lens."""
    ax, ay = LENS
    x0, ya, yb = PX1 + 1.5, top - 0.5, PY1 + 1.5
    out = {}
    for x in range(PX1 + 2, 64):
        t = (x + 0.5 - x0) / (ax - x0)
        y0, y1 = ya + (ay - ya) * t, yb + (ay - yb) * t
        for y in range(64):
            if y0 <= y + 0.5 <= y1:
                w = abs((y + 0.5 - y0) / (y1 - y0) - 0.5) * 2         # 0 down its middle, 1 at its edges
                core = 2.0 if w < 0.3 else 1.0 if w < 0.68 else 0.0
                out[(x, y)] = 0.5 + core + 3.4 * t ** 1.3
    return out


def lit_beam(beam, levels):
    """The beam frame by frame, as bright as the film (levels[k])."""
    return [{p: BEAM[max(0, min(len(BEAM) - 1, int(s + 1.5 * (levels[k] - 0.6) + 0.5)))] for p, s in beam.items()}
            for k in range(len(levels))]


def motes(n, region, count, seed=3):
    """Dust in a beam: specks that brighten and fade once a loop, drifting a pixel."""
    rnd = random.Random(seed)
    pts = sorted(region)
    out = [dict() for _ in range(n)]
    chosen = []
    for _ in range(600):
        if len(chosen) >= count:
            break
        p = rnd.choice(pts)
        if all(abs(p[0] - q[0]) > 2 or abs(p[1] - q[1]) > 2 for q in chosen):
            chosen.append(p)
    for i, (x, y) in enumerate(chosen):
        k0 = (i * n) // len(chosen)
        for j, a in enumerate((0.4, 0.8, 1.0, 1.0, 0.7, 0.35)):
            p = (x - j // 3, y - j // 3)
            if p in region:
                out[(k0 + j) % n][p] = a
    return out


def shooting_star(n, x0, y0, at=1, frames=6, step=5):
    """A shooting star falling left and down from (x0, y0), once a loop from frame `at`."""
    out = [dict() for _ in range(n)]
    for j in range(frames):
        for t in range(9):
            d = j * step - t
            if d >= 0:
                a = (1 - t / 9) ** 1.2 * (0.5 if j == frames - 1 else 1.0)
                out[(at + j) % n][(x0 - d, y0 + d // 2)] = a
    return out


def paint(v):
    """The drive-in, its light and its moving things, into v (the face or the art version)."""
    top = ART_TOP if v.art else FACE_TOP
    h = PY1 - top + 1
    sky(v)
    moon(v)
    trees(v)
    field(v)
    tubes, eave = snack_bar(v)
    screen(v)
    speakers(v)
    lamps = cars(v)
    others(v)
    L = LIGHT
    v.lights.append(lambda x, y, k: (5.4 * L[k] + 2.2 * cone_light(x, k) if k is not None else 4.0) if y >= GROUND_Y else 0.0)
    for (x, y) in lamps:
        red = fk.glow(x, y, 4.5, 1.0)
        v.tints.append((lambda x, y, k, red=red: 0.55 * red(x, y, k), '#B01828'))
    warm = fk.glow(6, 43, 12, 1.0)
    v.tints.append((lambda x, y, k: 0.5 * warm(x, y, k) if y >= 43 else 0.0, fk.GLOW['lamp']))
    sign = fk.glow(5, 30, 12, 1.0)
    v.tints.append((lambda x, y, k: 0.7 * sign(x, y, k) * (LEVELS[k] if k is not None else 1) if x < 12 and y >= 33
                    else 0.0, fk.GLOW['red']))
    beam = beam_shape(top)
    lit = lit_beam(beam, L)
    v.anim('beam', lit, role='light', lit=False)
    v.anim('film', [{(PX0 + x, top + y): film_grey(l) for (x, y), l in film(k, h).items()} for k in range(FRAMES)],
           role='light', lit=False)
    v.anim('couple', couple(), role='light', lit=False)
    v.anim('neon', fk.neon(v, FRAMES, tubes, 'red', LEVELS), role='light', lit=False)
    v.anim('eave', fk.neon(v, FRAMES, eave, 'teal', [1.0] * FRAMES, halo=0), role='light', lit=False)
    dust = [{p: mix(lit[k][p], '#FFFFFF', a) for p, a in f.items()} for k, f in enumerate(motes(FRAMES, beam, 16))]
    v.anim('motes', dust, lit=False)
    if v.art:
        v.anim('meteor', fk.over(v, shooting_star(FRAMES, 57, 1), '#FFF6E0'), lit=False)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
