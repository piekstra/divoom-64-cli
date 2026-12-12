"""blues-porch: Blues Porch, Music I: Late Night Radio's slow blues.

The porch of an old house at dusk in the warm South, seen from inside its roof, looking out
over the rail at a slow river. At the left, the house's faded white clapboards and a screen
door with the hall's warm light behind it; a lantern hangs on the corner board beside it.
A man sits on a plain wooden chair in the lantern's light, playing a flat-top guitar of our
own (honey top, a plain headstock, no maker's mark) across his lap: an ordinary man on his
own porch in a chambray shirt and dark trousers, drawn small and plain as a lit silhouette,
warm along his left side where the lantern falls and the dusk's blue along his right. Beside
him an empty rocking chair, its white paint gone grey, and on the rail a glass jar of iced
tea with ice and a lemon wedge. Beyond the rail the river carries the sky's last light:
streaks of orange and rose on dark violet water under a far bank of low trees and two bald
cypresses hung with moss, black against a deep orange dusk that rises into the series' calm
dark sky. On the face the sky runs off the top edge over the clock, a few dim stars beside
it, and the roof's edge and a sawn bracket sit in the top-right corner on the post.

The loop is one bar of the tune's slow 12/8, four beats in 20 frames: his strumming hand
sweeps down across the strings on each beat and rises again between them, his foot's toe
lifts and taps down with it, the rocking chair rocks once, slowly, back and forward,
fireflies glow on and off over the water and the boards (each once a loop, drifting a
pixel or two as it glows), the lantern breathes, and the river's streaks lap a little and
breathe. No pixel changes faster than twice a second. The art version puts the porch's
eave across the top, a crescent moon, stars that twinkle slowly and two long clouds lit
from below in the sky, the cypresses a little taller, and three fireflies higher up.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'blues-porch'
FRAMES = 20
SPEED = 180          # 20 frames of 180 ms: 3.6 s, one bar of the tune's slow 12/8 (four beats)
BEAT = 5             # frames a beat
META = {"title": "Blues Porch", "category": "creative",
        "description": "A guitarist plays on his porch at dusk beside an empty rocking chair, fireflies "
                       "drifting over the river beyond the rail. #blues #porch #pixelart"}

mk.register_ramps({
    # weathered porch boards and posts: grey-brown, silvered by the weather
    'porch_boards': ['#0A0908', '#13100E', '#1D1915', '#28221C', '#342C24', '#42372C', '#524435', '#655340',
                     '#7A644D', '#93785C', '#AE8E6E'],
    # the house's clapboards and the rocker, white paint long faded
    'porch_siding': ['#0D0C0F', '#18161A', '#242126', '#312D33', '#403B42', '#514B53', '#655E66', '#7C747A',
                     '#968C90', '#B2A7A8', '#CEC2BE'],
    # his shirt: a faded chambray blue
    'porch_shirt':  ['#07080C', '#0C0E15', '#12151F', '#191D2A', '#212637', '#2B3145', '#373E56', '#454D68',
                     '#56607C', '#6A7592', '#828EAA'],
    # the guitar's spruce top: honey
    'porch_spruce': ['#120A04', '#20120A', '#30200E', '#443014', '#5A421C', '#725826', '#8E7032', '#AA8A40',
                     '#C6A452', '#DEBE6A', '#F2D88A'],
})

# ---- the sky: the series' calm dark at the top, going indigo, plum and a deep orange at the river

HORIZON = 33                   # the far bank's waterline
SKY_PORCH = mk.SKY_TOP + [(27, '#2A1648'), (28, '#46205A'), (29, '#6E2C58'), (30, '#98404E'), (31, '#C45A40'),
                          (32, '#E2763A'), (33, '#F49444')]
DUSK_RIM = '#4C5A92'           # the blue dusk on the edges facing the river
DUSK_TINT = '#18285A'
SUNSET = (47, 33)              # where the sun went down, behind the far bank


FACE_STARS = [(55, 6), (54, 15), (62, 20)]
ART_STARS = [(19, 5), (31, 8), (44, 4), (24, 14), (49, 11), (15, 19), (38, 3), (27, 21), (51, 19), (34, 15)]
MOON = (22, 9)       # a thin crescent, its lit side toward the sun gone down at the right
# the art version's long thin clouds, lit from below by the sunset: (x0, x1, row)
CLOUDS = [(26, 58, 22), (12, 40, 18)]


def sky(v):
    """The sky, its sunset glow over the far bank, and still stars (the art version's twinkle
    and have a crescent moon)."""
    mk.backdrop(v, SKY_PORCH, y1=HORIZON)
    mk.halo(v, SUNSET[0], SUNSET[1], 16, '#FF9A48', strength=0.55, squash=2.2)
    for (x, y) in FACE_STARS + (ART_STARS if v.art else []):
        v.back.put(x, y, C(mix(mk.stops_colour(SKY_PORCH, y), '#E8DEFF', 0.45)))
    if v.art:
        for (x0, x1, y) in CLOUDS:
            for x in range(x0, x1 + 1):
                t = (x - x0) / max(1, x1 - x0)
                body = smoothstep(min(t, 1 - t) / 0.3)
                warm = 0.5 + 0.5 * smoothstep((x - 20) / 30.0)
                for dy, col, a in ((-1, '#2E1A48', 0.5), (0, '#4A2654', 0.65), (1, '#A04E5A', 0.55 * warm)):
                    p = v.back.get(x, y + dy)
                    if p and not (dy == -1 and body < 0.7):
                        v.back.put(x, y + dy, C(mix(p[1], col, a * body)))
        mx, my = MOON
        mk.halo(v, mx + 1, my, 6, '#5A4A7A', strength=0.35)
        for (dx, dy, c) in ((2, -2, '#E8E0C8'), (3, -1, '#FFF6DC'), (3, 0, '#FFF6DC'), (3, 1, '#FFF6DC'),
                            (2, 2, '#E8E0C8'), (2, -1, '#9A90A0'), (2, 1, '#9A90A0'), (1, -2, '#5A5070'),
                            (1, 2, '#5A5070')):
            v.back.put(mx + dx, my + dy, C(c))


# ---- the far bank: a low line of trees, two bald cypresses rising from the water

BANK = '#1A0E20'
BANK_FAR = '#2E1830'
# the tree line's crowns: (x, radius); low behind his head so it stays against the glow
CROWNS = [(1, 2.2), (5, 1.8), (9, 2.4), (15, 1.6), (19, 1.2), (24, 1.0), (28, 1.3), (31, 1.8), (41, 2.0),
          (44, 1.4), (50, 2.2), (55, 1.6), (59, 2.4), (63, 1.8)]
# bald cypresses: (trunk x, crown top y, crown half width, seed)
CYPRESS = [(36, 26, 2.0, 2), (47, 27, 1.7, 5), (13, 28, 1.3, 7)]
ART_RISE = {36: 3, 47: 2}      # the art version's cypresses stand taller into the sky the clock leaves


def cypress(cx, top, hw, seed):
    """A bald cypress far off, hung with moss: a full ragged crown of overlapping clumps over
    a short trunk that flares where it stands in the water. {(x, y)}."""
    rnd = random.Random(seed)
    pts = set()
    base = HORIZON
    height = base - top
    crown_foot = top + height * 0.68
    y = top + hw * 0.7
    while y < crown_foot:
        r = hw * rnd.uniform(0.75, 1.1)
        bx = cx + 0.5 + rnd.uniform(-0.6, 0.6) * hw
        for yy in range(int(y - r) - 1, int(y + r) + 2):
            for xx in range(int(bx - r) - 1, int(bx + r) + 2):
                if math.hypot(xx + 0.5 - bx, (yy + 0.5 - y) * 1.25) <= r:
                    pts.add((xx, yy))
        y += rnd.uniform(1.2, 1.8)
    # moss hanging from the crown's underside
    for x in range(int(cx - hw), int(cx + hw) + 2):
        if rnd.random() < 0.45:
            low = max((yy for (xx, yy) in pts if xx == x), default=None)
            if low is not None:
                pts.add((x, low + 1))
    for yy in range(int(crown_foot) - 1, base + 1):
        pts.add((cx, yy))
    pts |= {(cx - 1, base), (cx + 1, base), (cx + 1, base - 1)}
    return {(x, y) for (x, y) in pts if y >= top}


def far_bank(v):
    """The far bank along the horizon: a low line of rounded crowns, and bald cypresses."""
    pts = set()
    for x in range(N):
        pts.add((x, HORIZON))
    for (cx, r) in CROWNS:
        cy = HORIZON - r * 0.35
        for y in range(int(cy - r) - 1, HORIZON + 1):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.2) <= r:
                    pts.add((x, y))
    trees = set()
    for (cx, top, hw, seed) in CYPRESS:
        trees |= cypress(cx, top - (ART_RISE.get(cx, 0) if v.art else 0), hw, seed)
    for (x, y) in pts | trees:
        if not (0 <= x < N and 0 <= y <= HORIZON):
            continue
        if not v.art and mk.in_calm(x, y):
            continue
        v.back.put(x, y, C(BANK if (x, y) in trees or y >= HORIZON - 1 else BANK_FAR))
    return trees


# ---- the river: the sky's last light on slow water

WATER_TOP = HORIZON + 1
WATER = [(WATER_TOP, '#8A3C46'), (WATER_TOP + 2, '#6A3048'), (WATER_TOP + 6, '#3E2048'), (WATER_TOP + 12, '#261A44'),
         (N - 1, '#1A1438')]
# streaks of reflected light: (x0, x1, y, colour, strength, phase)
STREAKS = [(15, 21, 35, '#F09048', 0.7, 0.0), (27, 33, 36, '#E07C3A', 0.6, 0.35), (41, 52, 35, '#FFA050', 0.8, 0.6),
           (44, 50, 37, '#E8843E', 0.6, 0.1), (19, 24, 38, '#B4523E', 0.55, 0.2), (31, 37, 39, '#B4523E', 0.5, 0.8),
           (46, 53, 40, '#C05C40', 0.5, 0.45), (13, 17, 42, '#7E3652', 0.45, 0.5), (39, 44, 44, '#7E3652', 0.4, 0.15),
           (24, 29, 47, '#6A3050', 0.4, 0.7), (48, 54, 48, '#6A3050', 0.35, 0.4), (58, 63, 36, '#E07C3A', 0.55, 0.9)]


def river(v):
    """The river's still colour into the backdrop, with the far bank's dark reflection under
    it; returns its moving light: streaks of the sunset that lap a little and breathe."""
    for y in range(WATER_TOP, N):
        c = mk.stops_colour(WATER, y)
        for x in range(N):
            v.back.put(x, y, C(c))
    # the far bank's dark reflection along the waterline, and the cypresses' under them
    for x in range(N):
        v.back.put(x, WATER_TOP, C(mix(v.back.get(x, WATER_TOP)[1], BANK, 0.55)))
    for (cx, top, hw, seed) in CYPRESS:
        for i, y in enumerate(range(WATER_TOP + 1, WATER_TOP + 5)):
            for x in (cx - 1, cx, cx + 1) if i < 2 else (cx,):
                v.back.put(x, y, C(mix(v.back.get(x, y)[1], BANK, 0.5 - 0.1 * i)))
    out = [dict() for _ in range(FRAMES)]
    for (x0, x1, y, col, s, ph) in STREAKS:
        for k in range(FRAMES):
            u = k / FRAMES
            sh = 0.8 * math.sin(2 * math.pi * (u + ph))
            br = 0.78 + 0.22 * math.cos(2 * math.pi * (u + ph * 1.7))
            for x in range(x0 - 2, x1 + 3):
                a, b = x0 + sh, x1 + sh
                cov = max(0.0, min(x + 1, b + 1) - max(x, a))
                if cov <= 0 or not (0 <= x < N):
                    continue
                t = (x - a) / max(1, b - a)
                edge = smoothstep(min(t, 1 - t) / 0.35 + 0.2)
                base = v.back.get(x, y)[1]
                out[k][(x, y)] = mix(base, col, s * br * min(1.0, cov) * edge)
    return out


# ---- the house: faded clapboards, a screen door with the hall's light behind it, a lantern

WALL_X = 11          # the wall's far edge, a corner board
VP = (34, HORIZON)   # the vanishing point (eye level)


def toward_vp(x0, y0, x):
    """The row at column x of the line from (x0, y0) to the vanishing point."""
    return y0 + (VP[1] - y0) * (x - x0) / (VP[0] - x0)


DOOR = (1, 9)        # its near and far jambs
DOOR_TOP, DOOR_FOOT = 16, 64    # at the near jamb
LANTERN = (13, 30)   # the middle of its glass


def floor_line(x):
    """The row where the wall meets the floor at column x."""
    return toward_vp(0, 64, x)


def house(v):
    """The wall, the door and the lantern's body; returns the lantern's glass pixels."""
    for x in range(0, WALL_X + 1):
        for y in range(0, int(floor_line(x)) + 1):
            # clapboards: each board three rows, sloping toward the vanishing point
            yy = y - 0.5 * toward_vp(0, 0, x)
            step = 2.8 if int(math.floor(yy)) % 3 != 2 else 1.7
            v.base.put(x, y, M('porch_siding', step, 0.8))
    for y in range(0, int(floor_line(WALL_X)) + 1):
        v.base.put(WALL_X, y, M('porch_siding', 3.6, 1.0))
        v.base.put(WALL_X - 1, y, M('porch_siding', 2.0, 0.6))
    # the screen door: a painted frame, the screen above the middle rail, a kick panel below
    x0, x1 = DOOR
    for x in range(x0, x1 + 1):
        top = int(round(toward_vp(x0, DOOR_TOP, x)))
        foot = int(round(toward_vp(x0, DOOR_FOOT, x)))
        mid = int(round(toward_vp(x0, 41, x)))
        for y in range(top, foot + 1):
            if x in (x0, x1) or y in (top, foot, mid, mid + 1):
                v.base.put(x, y, M('porch_siding', 4.4, 1.0))
            elif y > mid + 1 and (y > foot - 7 or x in (x0 + 1, x1 - 1)):
                v.base.put(x, y, M('porch_siding', 2.6, 0.7))
            else:
                # the hall's light through the screen: brightest high, where the hall lamp hangs
                d = math.hypot((x - 5) * 1.5, y - (top + 8))
                glow = max(0.0, 1 - d / 26.0)
                c = mix('#4A2410', '#F4B060', glow ** 1.2)
                if y > mid:
                    c = mix(c, '#3A1E0E', 0.35)
                v.base.put(x, y, C(c))
    # the lantern on a bracket from the corner board: a cap, glass, a base
    lx, ly = LANTERN
    v.base.put(lx - 1, ly - 3, M('brass', 2.0, 0.6))
    v.base.put(lx - 2, ly - 3, M('brass', 2.0, 0.6))
    for dx in (-1, 0, 1):
        v.base.put(lx + dx, ly - 2, M('brass', 3.2, 0.8))
        v.base.put(lx + dx, ly + 2, M('brass', 2.6, 0.8))
    v.base.put(lx, ly + 3, M('brass', 2.0, 0.8))
    return {(lx + dx, ly + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}


def lantern_frames(glass, levels):
    """The lantern's glass each frame, breathing with levels: a light layer."""
    out = []
    for k in range(FRAMES):
        f = {}
        for (x, y) in glass:
            core = x == LANTERN[0]
            f[(x, y)] = mix(mk.LAMP[3], mk.LAMP[0] if core else mk.LAMP[1], levels[k])
        out.append(f)
    return out


# ---- the porch: the eave over the opening, the post, the rail and the floor

EAVE_FULL = False    # True: the face also has the eave across the top, over the clock
SHADOW = (38.0, 59.6, 7.5, 1.7)     # his shadow on the boards: centre x, y and half width, height
BRACKET_X = 53       # where the face's eave stub begins
# the bracket's pixels from the post's left face, below the eave: a quarter curve
BRACKET = [(-1, 0), (-2, 0), (-3, 0), (-4, 0), (-1, 1), (-2, 1), (-1, 2), (-1, 3)]
RAIL_TOP = 47
RAIL_FOOT = 54
POST_X = 57


def porch(v):
    """The eave and its bracket, the post, the rail and the floor's boards."""
    # the eave: across the top in the art version; on the face only beside the post, so the
    # sky runs off the top over the clock
    for x in range(WALL_X, N):
        if not v.art and not EAVE_FULL and x < BRACKET_X:
            continue
        v.base.put(x, 0, M('porch_boards', 2.4, 0.4))
        v.base.put(x, 1, M('porch_boards', 4.0, 0.8))
        v.base.put(x, 2, M('porch_boards', 1.8, 0.6))
    # a sawn bracket between the post and the eave
    for (dx, dy) in BRACKET:
        v.base.put(POST_X + dx, 3 + dy, M('porch_boards', 3.2, 0.8))
    # the post at the right
    for y in range(0, RAIL_FOOT + 3):
        v.base.put(POST_X, y, M('porch_boards', 3.8, 1.0))
        v.base.put(POST_X + 1, y, M('porch_boards', 2.6, 0.7))
        v.base.put(POST_X + 2, y, M('porch_boards', 1.5, 0.4))
    # the rail: a cap, a few balusters, a bottom rail
    for x in range(WALL_X + 1, N):
        if POST_X <= x <= POST_X + 2:
            continue
        v.base.put(x, RAIL_TOP, M('porch_boards', 4.6, 1.0))
        v.base.put(x, RAIL_TOP + 1, M('porch_boards', 2.2, 0.7))
        v.base.put(x, RAIL_FOOT - 1, M('porch_boards', 3.0, 0.8))
        v.base.put(x, RAIL_FOOT, M('porch_boards', 1.6, 0.6))
        if (x - WALL_X) % 6 == 3:
            for y in range(RAIL_TOP + 2, RAIL_FOOT - 1):
                v.base.put(x, y, M('porch_boards', 3.0, 0.8))
    # the floor: boards running out toward the rail
    for y in range(RAIL_FOOT + 1, N):
        for x in range(0, N):
            if x <= WALL_X and y <= floor_line(x):
                continue
            d = (x - VP[0]) / max(0.5, y - VP[1])
            u = d * 2.2
            seam = abs(u - round(u)) < 0.06 * (1 + 0.12 * (y - RAIL_FOOT))
            board = int(math.floor(u))
            step = 2.7 + 0.45 * ((board * 37) % 3) / 2
            # his shadow, thrown by the lantern across the boards to the right of his feet
            sx, sy, rx, ry = SHADOW
            shade = ((x + 0.5 - sx) / rx) ** 2 + ((y + 0.5 - sy) / ry) ** 2 <= 1
            if shade:
                v.base.put(x, y, M('porch_boards', (1.0 if seam else step - 1.0), 0.25))
            else:
                v.base.put(x, y, M('porch_boards', 1.3 if seam else step, 0.9))


# ---- the guitarist: a man on a plain chair, a flat-top guitar across his lap

GX, GY = 12, 28
# him and his chair, behind the guitar: short hair, an open-collared chambray shirt, dark
# trousers, plain shoes. Lit warm from the lantern at the left, the dusk's blue along the
# right edges of his head and shoulder.
FIGURE = [
    # 0    5    10   15   20
    ".........jhh.............",   # 0
    "........jhhhhd...........",   # 1
    "........LLhhhhd..........",   # 2
    "........LffFeFd..........",   # 3
    "........LffFFd...........",   # 4
    ".........LfFd............",   # 5
    "..........fF.............",   # 6
    "......wTTTfFtsd..........",   # 7
    ".....wTTTTtttssd.........",   # 8
    "....wTTTTTttttssd........",   # 9
    "....wTTTTtttttssd........",   # 10
    "...wTwTTTtttttsss........",   # 11
    "...wTwTTTttttttsss.......",   # 12
    "...wTTTTTttttttsss.......",   # 13
    "....TTTTttttttttss.......",   # 14
    "....TTTTttttttttss.......",   # 15
    "....TTTTtttttttsss.......",   # 16
    "....PPPPpppppppppq.......",   # 17
    "...PPPPPPpppppppppq......",   # 18
    "...PPPPPPPppppppppq......",   # 19
    "...PPPPPPPPPppppppq......",   # 20
    "...PPPPPPPPPPPPPPpq......",   # 21
    ".cPPPPpq.....PPPPpq..c...",   # 22
    ".c.PPpq......PPPPpq..c...",   # 23
    ".c.PPpq.......PPpq...c...",   # 24
    ".c.PPpq.......PPpq...c...",   # 25
    ".c.PPpq.......PPpq...c...",   # 26
    ".c.PPpq.......PPpq...c...",   # 27
    ".kKKkkq......kKKKk...c...",   # 28
    ".kkkkk.......kkkkk.......",   # 29
]
# the guitar's body, a figure of eight lying across his lap, lower bout at the left: each
# column's top and bottom rows
BODY_TOP = [16, 14, 13, 13, 13, 13, 14, 15, 15, 14, 14, 14, 14, 15, 16]
BODY_BOT = [20, 21, 22, 22, 22, 22, 21, 20, 20, 20, 20, 20, 20, 19, 18]
SOUNDHOLE = [(10, 16), (11, 16), (10, 17), (11, 17)]
BRIDGE = [(3, 17), (3, 18)]
# the neck rising to the right, and the plain headstock
NECK = {15: 16, 16: 16, 17: 16, 18: 15, 19: 15, 20: 15, 21: 14, 22: 14}
HEAD = [(23, 13), (24, 13), (23, 14), (24, 14), (23, 15)]
# his left arm down his side to the elbow, the forearm up to the hand round the neck
LEFT_ARM = {(15, 14): 't', (16, 14): 's', (17, 14): 's', (15, 15): 't', (16, 15): 's', (17, 15): 's',
            (16, 16): 's', (17, 16): 's', (16, 17): 's', (17, 17): 's', (17, 18): 's', (18, 18): 's',
            (18, 17): 't', (19, 17): 'a', (20, 17): 'A', (19, 14): 'a', (20, 14): 'a', (20, 15): 'a',
            (20, 16): 'A'}
G_LEGEND = {
    'h': M('skin_deep', 0.9, 0.5), 'j': M('skin_deep', 1.8, 1.0),
    'L': M('skin_deep', 4.0, 1.0), 'f': M('skin_deep', 3.0, 0.6), 'F': M('skin_deep', 2.0, 0.2),
    'e': M('skin_deep', 3.2, 0.4),
    'a': M('skin_deep', 3.4, 0.9), 'A': M('skin_deep', 2.0, 0.4),
    'w': M('porch_shirt', 5.2, 1.0), 'T': M('porch_shirt', 4.2, 0.9), 't': M('porch_shirt', 3.2, 0.5),
    's': M('porch_shirt', 2.2, 0.2),
    'P': M('cloth', 3.0, 0.9), 'p': M('cloth', 2.0, 0.4), 'q': M('cloth', 1.3, 0.2),
    'k': M('leather', 2.2, 0.6), 'K': M('leather', 4.2, 1.0),
    'G': M('porch_spruce', 5.2, 1.0), 'g': M('porch_spruce', 3.6, 0.5), 'Z': M('porch_spruce', 7.6, 1.0),
    'E': M('wood', 2.6, 0.6), 'o': C('#0A0604'), 'b': M('wood', 3.6, 0.6), 'x': M('skin_deep', 4.6, 1.0),
    'n': M('wood', 2.2, 0.5), 'N': M('wood', 4.6, 1.0), 'y': M('wood', 3.4, 0.8),
    'c': M('porch_boards', 3.0, 0.7),
    'd': C(DUSK_RIM),
}
assert len({len(r) for r in FIGURE}) == 1


def figure_cells():
    """{(x, y): letter} of him, his chair and the guitar, without his strumming forearm."""
    cells = {}
    for j, row in enumerate(FIGURE):
        for i, ch in enumerate(row):
            if ch != '.':
                cells[(i, j)] = ch
    body = {(x, y) for x in range(len(BODY_TOP)) for y in range(BODY_TOP[x], BODY_BOT[x] + 1)}
    for (x, y) in body:
        edge = any((x + dx, y + dy) not in body for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        cells[(x, y)] = 'E' if edge else ('g' if (x + 1, y + 1) not in body or x >= 12 else 'G')
    for p in SOUNDHOLE:
        cells[p] = 'o'
    for p in BRIDGE:
        cells[p] = 'b'
    cells[(2, 14)] = 'Z'         # the top's varnish catches the lantern
    for x, y in NECK.items():
        cells[(x, y)] = 'N'
        cells[(x, y + 1)] = 'n'
    for p in HEAD:
        cells[p] = 'y'
    cells.update(LEFT_ARM)
    return cells


def guitarist(v):
    """Paint him, his chair and his guitar; returns the pixels they cover."""
    cells = figure_cells()
    for (i, j), ch in cells.items():
        v.base.put(GX + i, GY + j, G_LEGEND[ch])
    return {(GX + i, GY + j) for (i, j) in cells}


# the strumming forearm, from the elbow resting on the guitar's top edge to the hand over the
# soundhole: the wrist's place in each of its three poses (up, mid, down)
ELBOW = (1.9, 12.4)
WRISTS = {'up': (8.2, 15.3), 'mid': (8.4, 16.6), 'down': (8.6, 17.9)}


def forearm_cells(pose):
    """His strumming forearm in a pose: the chambray sleeve from the elbow, then his wrist and
    hand, the knuckles lit. {(x, y): letter}."""
    wx, wy = WRISTS[pose]
    ex, ey = ELBOW
    dx, dy = wx - ex, wy - ey
    pts = {}
    for y in range(8, 22):
        for x in range(0, 13):
            px, py = x + 0.5, y + 0.5
            t = max(0.0, min(1.0, ((px - ex) * dx + (py - ey) * dy) / (dx * dx + dy * dy)))
            if math.hypot(ex + t * dx - px, ey + t * dy - py) <= 0.8:
                pts[(x, y)] = t
    hx, hy = int(wx), int(wy)
    for p in ((hx, hy), (hx + 1, hy), (hx, hy + 1), (hx + 1, hy + 1)):
        pts[p] = 1.0
    out = {}
    for (x, y), t in pts.items():
        top = (x, y - 1) not in pts
        if t < 0.62:
            out[(x, y)] = 'w' if top else 't'
        else:
            out[(x, y)] = 'a' if top else 'A'
    out[(hx, hy)] = 'x'          # his knuckles catch the lantern
    return out


# his tapping foot (his left, at the right): its toe lifts a pixel between beats
def foot_cells(up):
    if not up:
        return {(18, 28): 'k', (18, 29): 'k', (19, 29): 'k'}
    return {(18, 27): 'K', (19, 27): 'k', (18, 28): 'k', (19, 28): 'k'}


def strum_pose(k):
    """Where his hand and foot are in frame k: the strum and the tap land on each beat."""
    b = k % BEAT
    hand = 'down' if b in (0, 1) else ('mid' if b == 2 else 'up')
    return hand, b in (3, 4)


def playing(v):
    """His strumming forearm and tapping foot each frame, an anim; the base under them (the
    guitar's top, the floor) shows where they are not."""
    out = []
    for k in range(FRAMES):
        hand, up = strum_pose(k)
        f = {}
        for (i, j), ch in list(forearm_cells(hand).items()) + list(foot_cells(up).items()):
            x, y = GX + i, GY + j
            f[(x, y)] = v.colour(G_LEGEND[ch], x, y, k)
        out.append(f)
    return out


# ---- the rocking chair: empty, rocking a little in the evening air

RX, RY = 39, 40      # its top-left corner
ROCKER = [
    "..........cc.",
    ".........cCCc",
    ".........cC..",
    "........cC...",
    "........cC...",
    "........cC...",
    ".......cC....",
    ".......cC....",
    ".cccccccC....",
    ".cC....cC....",
    ".cC....cC....",
    "ccccccccCC...",
    ".CC.....CC...",
    ".cC.....cC...",
    ".cC.....cC...",
    ".cC.....cC...",
    "cC.......cCc.",
    ".ccccccccC...",
]
R_LEGEND = {'c': M('porch_siding', 5.0, 1.0), 'C': M('porch_siding', 3.2, 0.5)}


def rocker_pose(v, k, lean):
    """The rocker drawn leaning `lean` (-1 forward, 0, 1 back): its upper half shifts a pixel
    and the runner's end lifts."""
    f = {}
    h = len(ROCKER)
    for j, row in enumerate(ROCKER):
        for i, ch in enumerate(row):
            if ch not in R_LEGEND:
                continue
            dx = lean if j < 8 else 0
            dy = 0
            if j >= h - 2:
                if lean > 0 and i <= 2:
                    dy = -1
                if lean < 0 and i >= 8:
                    dy = -1
            x, y = RX + i + dx, RY + j + dy
            f[(x, y)] = v.colour(R_LEGEND[ch], x, y, k)
    return f


def rocker(v):
    """The rocker each frame: upright, leaning back, upright, leaning forward, once a loop."""
    frames = []
    for k in range(FRAMES):
        s = math.sin(2 * math.pi * k / FRAMES)
        lean = 1 if s > 0.5 else (-1 if s < -0.5 else 0)
        frames.append(rocker_pose(v, k, lean))
    return frames


# ---- the glass jar of iced tea on the rail, a lemon wedge on its rim

JAR = ["...yy",
       "e..ye",
       "eIIie",
       "eTTte",
       "eTTte",
       ".ttt."]
JAR_AT = (52, RAIL_TOP - 6)


def jar(v):
    """The jar on the rail's cap: glass, ice at the top, the tea glowing amber."""
    legend = {'e': C('#7C8794'), 'y': C('#F2D24A'), 'I': C('#D8E8F0'), 'i': C('#A8BCC8'),
              't': C('#7A3A12'), 'T': C('#C06A22')}
    mk.rows(v, JAR_AT[0], JAR_AT[1], JAR, legend)


# ---- the fireflies: each glows once a loop, slowly, drifting a pixel or two while it glows

# (x, y, when it starts glowing (share of the loop), drift dx, dy over its glow)
FLIES = [(19, 37, 0.0, 2, -1), (40, 31, 0.3, -2, 1), (49, 36, 0.55, 2, 0), (61, 28, 0.15, -1, -2),
         (30, 51, 0.8, 2, -1), (56, 43, 0.45, -1, 1), (60, 12, 0.9, 1, 2), (43, 39, 0.05, 2, 1),
         (33, 36, 0.65, 2, 0), (25, 46, 0.35, -2, 1), (54, 51, 0.7, 1, -1), (15, 35, 0.5, 1, 1),
         (62, 39, 0.85, -1, 1)]
ART_FLIES = [(20, 24, 0.2, 2, -1), (44, 20, 0.6, -2, 1), (30, 27, 0.9, 1, -1)]
FLY = ('#F6FF9A', '#C8E05A')
GLOW = 0.6          # the share of the loop a firefly glows


HALO = 0.85         # the glow's spread (px): half strength a pixel from the firefly


def fireflies(v, lit_under):
    """Each firefly fading in and out once a loop as it drifts, a bright core and a soft glow
    round it, mixed over what is under it in that frame (lit_under: the river's moving light).
    It moves smoothly between pixels: its strength at a pixel is a smooth bump in time times a
    round falloff with distance, so every pixel it passes brightens and fades once, never
    flickering on, off and on again. On the face none beside the clock."""
    out = [dict() for _ in range(FRAMES)]
    for (x0, y0, ph, dx, dy) in FLIES + (ART_FLIES if v.art else []):
        for k in range(FRAMES):
            u = (k / FRAMES - ph) % 1.0
            if u >= GLOW:
                continue
            t = u / GLOW
            b = math.sin(math.pi * t) ** 1.5
            fx, fy = x0 + 0.5 + dx * t, y0 + 0.5 + dy * t
            for y in range(int(fy) - 2, int(fy) + 3):
                for x in range(int(fx) - 2, int(fx) + 3):
                    if not (0 <= x < N and 0 <= y < N) or (not v.art and near_calm(x, y)):
                        continue
                    d2 = (x + 0.5 - fx) ** 2 + (y + 0.5 - fy) ** 2
                    s = b * math.exp(-d2 / (2 * HALO * HALO))
                    if s < 0.05:
                        continue
                    under = lit_under[k].get((x, y)) or mk.under(v, x, y, k)
                    tone = mix(FLY[1], FLY[0], smoothstep((s - 0.4) / 0.5))
                    prev = out[k].get((x, y))
                    if prev is None or s > prev[1]:
                        out[k][(x, y)] = (mix(under, tone, min(1.0, s)), s)
    return [{p: c for p, (c, _) in f.items()} for f in out]


# ---- the picture

def paint(v):
    """The porch at dusk, its light and its moving things, into v (the face or the art version)."""
    sky(v)
    far_bank(v)
    shimmer = river(v)
    glass = house(v)
    porch(v)
    cover = guitarist(v)
    jar(v)
    breath = mk.hum(FRAMES, depth=0.15, cycles=1, seed=1, speed_ms=SPEED)
    mk.light(v, LANTERN[0], LANTERN[1], 28, 4.4, tint='lamp', tint_share=0.07, levels=breath)
    mk.light(v, 5, 40, 16, 2.0, tint='lamp', tint_share=0.2)
    mk.light(v, 6, 62, 14, 2.0, tint='lamp', tint_share=0.2)
    mk.light(v, 22, 61, 15, 2.2, tint='lamp', tint_share=0.15, squash=1.8)      # the lamplight on the boards
    v.tints.append((lambda x, y, k: 0.4 * smoothstep((x - 26) / 30.0), DUSK_TINT))
    shimmer = [{p: c for p, c in f.items() if v.base.get(*p) is None} for f in shimmer]
    v.anim('shimmer', shimmer, role='light', lit=False)
    v.anim('lantern', lantern_frames(glass, breath), role='light', lit=False)
    play = playing(v)
    v.anim('playing', play, lit=False)
    rk = rocker(v)
    v.anim('rocker', rk, lit=False)
    # kept a pixel clear of him, his hand and foot in every pose and the rocker at every lean:
    # the same pixels in every frame, so the clearance never switches a glow off and on
    keep_clear = set(cover).union(*rk, *play)
    flies = mk.spaced(fireflies(v, shimmer), keep_clear)
    v.anim('flies', flies, lit=False)
    if v.art:
        v.anim('stars', mk.twinkle(FRAMES, ART_STARS, seed=5, colours=('#FFFFFF', '#D8CCFF', '#8A78C0')),
               role='light', lit=False)


if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
