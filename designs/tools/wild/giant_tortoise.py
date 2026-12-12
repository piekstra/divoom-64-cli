"""giant-tortoise: Giant Tortoise, a design of Wild Places (2027-05-08).

The picture. A wide volcanic island in clear, warm morning light, as in the Galápagos, drawn
from its shapes. Across a turquoise bay stands a broad, worn volcano with a soft crater rim:
green highlands above, rust and ochre slopes below, cut by shallow gullies, running down to
black lava rocks and a pale curve of beach. Beyond it lie the deep blue sea and one small
cone of an islet. On the near shore, in dry gold grass and red earth, stand tree cactus: tall
prickly pears with a reddish trunk and a crown of flat, round green pads, a few with yellow
flowers. One is large and near at the left and one stands by a boulder at the right. The sun is low on the right, so every right side is lit and the long shadows
fall to the left.

The loop, 48 frames at 200 ms (9.6 s). A giant tortoise, 12 px long and 8 high, small in the
landscape, plods once along the worn path from behind the left boulder to behind the right
one: 2 px a step, each place held 2 or 3 frames, its legs in two poses, so the feet on the
ground stay where they were put. Halfway it stops and raises its head toward the cactus, then
goes on. Around that, a line of surf runs once along the beach and a soft cloud shadow crosses
the volcano once: each pixel brightens or darkens once a loop. Nothing else moves.

The face. The clock and date sit on the pale morning sky, x 12-52, y 4-24, which stays still.
The volcano's rim is at row 28 and the near cactus rises only in the left side column. In the
art version the volcano climbs to row 17, under small trade-wind clouds, and the near cactus
spreads its crown over the sky.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, shade, smooth, vnoise  # noqa: E402

SLUG = 'giant-tortoise'
FRAMES = 48
SPEED = 200
META = {"title": "Giant Tortoise", "category": "nature",
        "description": "A giant tortoise plods past tree cactus on a volcanic island, with a turquoise "
                       "bay behind. #galapagos #tortoise #pixelart"}

wk.register_ramps({
    # prickly-pear pads: blue-green in shade, a fresh yellow-green where the sun is
    'wp_pad': wk.make_ramp(['#12302C', '#245240', '#44804A', '#7CAE56', '#CFE084']),
    # the tree cactus's bark: red-brown, flaking to orange
    'wp_redbark': wk.make_ramp(['#34161A', '#6A2E26', '#A2503A', '#D08452', '#F2BC84']),
    # the volcano's lower slopes and the path: rust to ochre
    'wp_rust': wk.make_ramp(['#4A2C3A', '#84483E', '#B8703F', '#DCA258', '#F6D492']),
    # its highlands
    'wp_highland': wk.make_ramp(['#26484E', '#3C6A52', '#62904E', '#98B45C', '#D2D88A']),
    # dry gold grass
    'wp_goldgrass': wk.make_ramp(['#5C4030', '#94693A', '#C89A48', '#E8C468', '#FBE7A4']),
    # black lava
    'wp_lava': wk.make_ramp(['#15131E', '#282532', '#443E48', '#6C6262', '#A49484']),
    # the bay
    'wp_lagoon': wk.make_ramp(['#0E5A78', '#1C8C9C', '#3CBAB4', '#84DCC8', '#D2F6E4']),
    # the tortoise's shell
    'wp_shell': wk.make_ramp(['#1C1818', '#40362F', '#6E6150', '#A6967A', '#E6DABC']),
    # low saltbush, olive
    'wp_scrub_green': wk.make_ramp(['#262E2A', '#46502F', '#6E7A3E', '#A2A654', '#D6D084']),
    # weathered boulders, violet-grey in shade
    'wp_boulder': wk.make_ramp(['#332C3C', '#5A5060', '#8C8286', '#BEB4A8', '#EEE2CA']),
})

# Clear morning: pale blue, warming to a cream haze low down.
STOPS = [(0, '#8EBCE6'), (12, '#A4CBEC'), (26, '#C8E0F0'), (36, '#E6ECE6'), (42, '#F6ECD4')]
SUN_GLOW = (74, 28, 50, '#FFF0CC')
HAZE = '#CFE0E8'
HORIZON = 40                       # the sea's far edge


def sky_at(x, y):
    return wk.sky_at(STOPS, x, y, SUN_GLOW)


# ---- the two layouts. A pad: (centre x, centre y, half-width, half-height, lean in degrees,
# tone, flower); a limb: the points it runs through and its half-width at each end.

FACE = dict(
    rim=dict(cx=29.0, half=6.5, top=28), foot=(-20.0, 57.0),
    near=dict(
        limbs=[([(4.6, 53), (4.4, 45), (5.0, 38), (4.6, 33)], 2.3, 1.4),
               ([(4.8, 40), (8.6, 37), (11.5, 35)], 1.2, 0.9), ([(4.6, 39), (1.0, 36)], 1.1, 0.8)],
        pads=[(0.0, 25.4, 3.2, 3.7, -12, -0.9, 0), (6.4, 21.0, 2.9, 3.5, 12, -0.8, 0),
              (0.2, 32.8, 3.2, 3.7, -14, -0.2, 0), (12.6, 32.4, 3.2, 3.6, 20, 0.1, 1),
              (5.4, 29.2, 3.3, 3.9, 2, 0.2, 0), (2.6, 21.6, 3.2, 3.8, -8, 0.5, 0),
              (0.6, 14.8, 2.9, 3.5, -10, 0.1, 1), (6.0, 14.4, 2.8, 3.5, 14, 0.6, 1)]),
    clouds=[],
)
ART = dict(
    rim=dict(cx=33.0, half=8.5, top=17), foot=(-30.0, 57.5),
    near=dict(
        limbs=[([(5.2, 53), (4.8, 45), (6.0, 38), (6.4, 32)], 2.5, 1.5),
               ([(5.6, 41), (10.4, 37.5), (14.0, 35)], 1.4, 1.0), ([(5.2, 39), (1.6, 35)], 1.2, 0.9)],
        pads=[(-1.0, 23.4, 3.5, 4.0, -14, -0.9, 0), (12.6, 21.6, 3.4, 3.9, 22, -0.8, 0),
              (0.8, 31.0, 3.6, 4.0, -14, -0.3, 0), (14.6, 31.4, 3.6, 4.0, 16, 0.0, 0),
              (19.0, 25.2, 3.3, 3.7, 28, 0.5, 1), (7.2, 28.0, 3.8, 4.3, 2, 0.2, 0),
              (0.2, 15.4, 3.3, 3.9, -16, -0.2, 0), (5.4, 20.2, 3.6, 4.2, -8, 0.4, 0),
              (1.8, 8.4, 3.0, 3.5, 8, 0.2, 1), (8.4, 13.0, 3.4, 3.9, 14, 0.6, 0),
              (11.8, 6.6, 2.9, 3.3, 20, 0.7, 1), (15.6, 16.4, 2.8, 3.2, 24, 0.1, 0)]),
    clouds=[(46, 8, 7.0, 2.6), (51, 8.6, 7.0, 1.8), (27, 5.5, 4.5, 1.6)],
)
MID = dict(                        # the cactus by the right boulder, the same in both
    limbs=[([(53.6, 59), (53.2, 52), (53.8, 47), (53.0, 42)], 1.7, 1.0), ([(53.4, 46), (55.2, 43), (55.8, 41)], 0.9, 0.7),
           ([(53.4, 45), (50.0, 42)], 0.8, 0.7)],
    pads=[(48.4, 39.0, 2.2, 2.7, -16, -0.7, 0), (56.2, 37.6, 2.2, 2.8, 14, 0.2, 0),
          (52.6, 38.8, 2.4, 3.0, 0, 0.0, 0), (50.8, 33.2, 2.2, 2.8, -12, 0.2, 1),
          (55.4, 32.2, 2.2, 2.8, 14, 0.6, 1)])

# ---- far: the volcano and the islet

def rim_row(L, x):
    """The volcano's skyline at column x: long concave flanks up to a soft, worn crater rim."""
    R = L['rim']
    lo, hi = L['foot']
    d = x + 0.5 - R['cx']
    if abs(d) <= R['half']:
        u = d / R['half']
        return R['top'] + (1.0 if abs(u) < 0.5 else 0.0)                      # a shallow dip between its lips
    side = hi if d > 0 else lo
    t = (abs(d) - R['half']) / (abs(side - R['cx']) - R['half'])
    if t >= 1:
        return HORIZON + 3.0
    drop = HORIZON + 0.7 - R['top']
    return R['top'] + drop * (0.55 * t + 0.45 * math.sin(math.pi / 2 * t) ** 1.4) + 0.7 * (smooth(x * 1.0, 5, 6.0) - 0.5)


def volcano(L, x, y):
    """The volcano's colour at (x, y), or None beside it: its right flank in the sun, shallow
    gullies running down from the rim, green above, rust and ochre below, through the air."""
    top = rim_row(L, x)
    if y < math.floor(top + 0.5) or y > HORIZON + 1:
        return None
    R = L['rim']
    lo, hi = L['foot']
    s = (y - R['top']) / (HORIZON + 1.0 - R['top'])                         # 0 rim .. 1 foot
    half = R['half'] + s * ((hi if x + 0.5 > R['cx'] else -lo) - R['cx'] * (1 if x + 0.5 > R['cx'] else -1)
                            - R['half'])
    u = (x + 0.5 - R['cx']) / max(1.0, half)                               # -1 .. 1 round the cone
    # inside the crater: the far wall seen over the near lip
    inside = abs(x + 0.5 - R['cx']) < R['half'] - 1 and y - top < 1.2
    gully = math.sin(u * 11.0 + 1.4 * math.sin(s * 3.0) + 0.6)
    step = 5.6 + 2.3 * u + (0.35 + 0.9 * s) * gully
    if inside:
        step -= 2.4
    green = 0.50 + 0.10 * math.sin(u * 9.0 + 2.0) + 0.10 * (vnoise(x, y, 4.0, 8) - 0.5)
    if s < green - 0.07:
        c = shade('wp_highland', round(step * 2) / 2)
    elif s < green + 0.05:
        c = mix(shade('wp_highland', step + 0.4), shade('wp_rust', step + 0.6), 0.5)
    else:
        c = shade('wp_rust', round((step + 0.5) * 2) / 2)
    return wk.aerial(c, 0.17, HAZE)


def islet(x, y):
    """A small cone on the horizon."""
    top = 35 + abs(x - 60.9) * 1.25
    if abs(x - 60.9) < 1.0:
        top = 35.6
    if y < top or y >= HORIZON:
        return None
    return wk.aerial(shade('wp_highland', 4.6 if x >= 61 else 2.4), 0.3, HAZE)


# ---- the sea, the bay, the beach

def beach_row(x):
    """The near shore's edge (the last row of water) at column x: a long curve, its arm
    swinging up at the left to the volcano's foot."""
    return 47.3 - 4.6 * max(0.0, 1 - x / 27.0) ** 1.3 + 0.9 * max(0.0, (x - 34) / 29.0)


def sand_depth(x):
    return 2.2 - 1.0 * wk.smoothstep((x - 14) / 12.0)


# black lava rocks at the volcano's foot: (centre, half-width, height), low heaps with gaps of beach
LAVA = [(18.0, 2.2, 1.6), (22.5, 1.6, 1.0), (27.5, 2.8, 2.2), (34.0, 1.8, 1.2), (39.5, 3.2, 2.6),
        (45.0, 2.2, 1.6), (50.5, 2.6, 1.4), (55.5, 1.6, 0.9)]


def water(x, y):
    """Deep blue at the horizon, turquoise in the bay, palest over the sand."""
    d = beach_row(x) - y                                    # rows out from the shore
    if y <= HORIZON + 1:
        c = shade('wp_deepwater', 5.0 + 0.9 * (y - HORIZON))
        return wk.aerial(c, 0.12, '#A6CCE0')
    c = shade('wp_lagoon', 7.4 - 0.95 * min(6.0, max(0.0, d)) + (0.5 if noise(x // 5, y, 3) > 0.6 else 0))
    return c


# ---- the near ground

PATH_ROW = 57                      # where the tortoise's feet stand


def path_mid(x):
    return PATH_ROW + 0.4 + 0.9 * math.sin((x - 18) / 15.0) * wk.smoothstep(abs(x - 30) / 30.0)


def ground(x, y):
    """Dry gold grass in soft bands, red earth showing through, and the plain worn path."""
    d = y + 0.5 - path_mid(x)
    if abs(d) < 2.1:
        c = shade('wp_rust', 7.9 if d < 1.0 else 7.2)       # the path: plain, where it walks
        return c
    far = y < PATH_ROW
    tex = vnoise(x * 0.5, y * 1.0, 2.2, 14)
    if far:
        step = 6.2 - 0.10 * (y - 50) + (0.6 if tex > 0.62 else 0)
        if abs(d) < 3.1:
            step -= 1.0                                     # the grass's foot at the path's edge
        return shade('wp_goldgrass', step)
    earth = vnoise(x * 0.6, y * 1.2, 3.4, 23)
    if earth > 0.60:
        return shade('wp_rust', 5.4 + (0.6 if tex > 0.5 else 0))
    step = 6.4 - 0.28 * (y - 59) + (0.8 if tex > 0.58 else 0)
    return shade('wp_goldgrass', step)


def tuft(px, x, y, h, step=7.5):
    """A tuft of dry grass: blades fanned from its foot, lit on the right."""
    for (dx, up, ds) in ((-2, h - 2, -2.0), (-1, h - 1, -1.2), (0, h, 0.0), (1, h - 1, 0.8), (2, h - 2, 0.4)):
        for j in range(max(1, up)):
            lean = dx if j >= up - 1 and abs(dx) == 2 else int(round(dx * (0.5 + 0.5 * j / max(1, up))))
            q = (x + lean, y - j)
            if 0 <= q[0] < N and 0 <= q[1] < N:
                px[q] = shade('wp_goldgrass', step + ds - 1.6 * (1 - j / max(1, up)))


def facet(px, poly, step):
    """Fill a polygon with one plane of a boulder, its lower part a little deeper."""
    lo = max(y for _, y in poly)
    for y in range(N):
        for x in range(N):
            cx, cy, inside = x + 0.5, y + 0.5, False
            for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
                if (ay > cy) != (by > cy) and cx < (bx - ax) * (cy - ay) / (by - ay) + ax:
                    inside = not inside
            if inside:
                px[(x, y)] = shade('wp_boulder', step - (0.9 if cy > lo - 2 else 0))


# The two boulders, each in four planes as (ramp step, outline): the left side in shade, the
# front, the right side in the sun and the top. Broad and sloping, the peak off to one side.
LEFT_ROCK = [(2.9, [(7.5, 60), (8.6, 54), (11, 50), (13, 52.8), (12.4, 60)]),
             (4.6, [(13, 52.8), (16.4, 53.4), (17.6, 60), (12.4, 60)]),
             (6.2, [(16.4, 53.4), (18.8, 51.4), (21.2, 54.6), (22.4, 58), (22.4, 60), (17.6, 60)]),
             (7.8, [(11, 50), (13.2, 48.4), (16.4, 49), (18.8, 51.4), (16.4, 53.4), (13, 52.8)])]
RIGHT_ROCK = [(2.9, [(37.8, 60), (37.8, 56.6), (39.2, 52.8), (42, 49.8), (43, 54.6), (41.6, 60)]),
              (4.6, [(43, 54.6), (48, 52), (49.6, 60), (41.6, 60)]),
              (6.2, [(49, 49.6), (52, 53), (52.8, 57), (52.8, 60), (49.6, 60), (48, 52)]),
              (7.8, [(42, 49.8), (45, 48.4), (49, 49.6), (48, 52), (43, 54.6)])]


def boulder(px, planes):
    for step, outline in planes:
        facet(px, outline, step)


def bush(px, cx, foot, hw, h, seed):
    """A low, round saltbush: leafy clumps, lit at the upper right."""
    for y in range(int(foot - h), foot + 1):
        for x in range(int(cx - hw - 1), int(cx + hw + 2)):
            u, w = (x + 0.5 - cx) / hw, (foot + 1 - (y + 0.5)) / h
            if not (0 <= x < N) or abs(u) ** 2.4 + max(0.0, w) ** 2.4 > 1.0 + 0.25 * (noise(x, y, seed) - 0.5):
                continue
            s = 3.4 + 1.5 * u + 2.6 * (w - 0.4) + (1.2 if (x + 2 * (y // 2)) % 4 == 0 else 0)
            px[(x, y)] = shade('wp_scrub_green', round(s))


# ---- the tree cactus

def limb(px, pts, w0, w1, air=0.0):
    """A trunk or limb through pts, red-brown, lit on the right, with flaking bark."""
    total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    run = 0.0
    cover = {}
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        for i in range(int(L * 4) + 1):
            t = i / (L * 4)
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            w = w0 + (w1 - w0) * (run + L * t) / total
            for px_ in range(int(math.floor(x - w)), int(math.ceil(x + w)) + 1):
                u = (px_ + 0.5 - x) / max(0.5, w)
                if abs(u) <= 1.0:
                    cover[(px_, int(math.floor(y)))] = u
        run += L
    for (x, y), u in cover.items():
        if 0 <= x < N and 0 <= y < N:
            s = 5.0 + 2.4 * u
            if w0 > 1.2 and (y + x // 2) % 4 == 0:
                s -= 1.3                                    # a plate of bark
            px[(x, y)] = wk.aerial(shade('wp_redbark', s), air, HAZE)


def pad(px, P, air=0.0):
    """One flat pad: an oval a little narrower at its foot, one plain tone inside, a bright rim
    where the sun catches its edge and a dark one on the far side, so it reads as a disc on
    edge and not a ball. Big pads carry a few rows of spine tufts, only just darker."""
    cx, cy, rx, ry, lean, tone, flower = P
    a = math.radians(lean)
    ca, sa = math.cos(a), math.sin(a)

    def inside(x, y):
        dx, dy = x - cx, y - cy
        u, w = dx * ca + dy * sa, -dx * sa + dy * ca       # along its width, along its length
        r = rx * (1.0 - 0.16 * max(0.0, w / ry))
        return (u / r) ** 2 + (w / ry) ** 2 <= 1.0, u, w
    for y in range(int(cy - ry - 2), int(cy + ry + 3)):
        for x in range(int(cx - rx - 2), int(cx + rx + 3)):
            ok, u, w = inside(x + 0.5, y + 0.5)
            if not ok or not (0 <= x < N and 0 <= y < N):
                continue
            s = 5.0 + tone
            lit = not inside(x + 1.5, y + 0.5)[0] or not inside(x + 0.5, y - 0.5)[0]
            dark = not inside(x - 0.5, y + 0.5)[0] or not inside(x + 0.5, y + 1.5)[0]
            if dark:
                s -= 2.4
            elif lit:
                s += 2.6
            elif rx > 2.0:
                i, j = int(math.floor(u + 20.5)), int(math.floor(w + 20.5))
                if j % 2 == 0 and (i + j // 2) % 2 == 0:
                    s += 0.9                                # spine tufts, in rows
            px[(x, y)] = wk.aerial(shade('wp_pad', s), air, HAZE)
    if flower:
        fx, fy = cx + ry * sa, cy - ry * ca
        x, y = int(math.floor(fx)), int(math.floor(fy))
        for q, c in (((x, y), '#FFD23C'), ((x + 1, y), '#FFE878'), ((x, y - 1), '#FFE878')):
            if 0 <= q[0] < N and 0 <= q[1] < N:
                px[q] = c


def cactus(K, air=0.0):
    px = {}
    for pts, w0, w1 in K['limbs']:
        limb(px, pts, w0, w1, air)
    for P in K['pads']:
        pad(px, P, air)
    return px


# ---- the tortoise, facing right: 12 px long, 8 high

# w the sun on the dome, 1 lit top .. 5 deep shade of the shell, o the seams between its plates; n neck, h head lit,
# l its near legs, f its far ones.
WALK = ["...11ww.....",
        "..122112....",
        ".12o22o12.hh",
        ".22o22o22.nh",
        "233o33o33nn.",
        "..5555555..."]
LOOK = ["...11ww...hh",
        "..122112..nh",
        ".12o22o12nn.",
        ".22o22o22n..",
        "233o33o33n..",
        "..5555555..."]
LEGS = [[".llf..f.ll..",
         ".ll.....ll.."],
        [".f.ll.ll.f..",
         "...ll.ll...."]]
TONE = {'w': ('wp_shell', 9.0), '1': ('wp_shell', 6.8), '2': ('wp_shell', 5.2), '3': ('wp_shell', 4.2), 
        '5': ('wp_shell', 2.2), 'o': ('wp_shell', 3.1), 'n': ('wp_shell', 3.6), 'h': ('wp_shell', 4.8),
        'l': ('wp_shell', 3.8), 'f': ('wp_shell', 1.8)}
COLOUR = {k: shade(*t) for k, t in TONE.items()}
START, END = 8, 40                 # its left edge: hidden behind each boulder
PAUSE_AT, PAUSE = 24, 8            # where it stops, and for how many frames
TOP = PATH_ROW - 7


def gait(n):
    """Each frame's (left edge, leg pose, head up) of the one walk: 2 px a step, each place
    held 2 or 3 frames, with a stop halfway; None while it is out of sight."""
    out = [None] * 3
    i, x = 0, START
    while x < END:
        hold = 3 if i % 4 == 1 else 2
        if x == PAUSE_AT:
            out += [(x, i % 2, False)] * 2 + [(x, i % 2, True)] * (PAUSE - 3) + [(x, i % 2, False)] * 2
        else:
            out += [(x, i % 2, False)] * hold
        x += 2
        i += 1
    if len(out) > n:
        raise ValueError(f'the walk takes {len(out)} frames of {n}')
    return out + [None] * (n - len(out))


def tortoise(f, x, pose, up):
    for i in range(0, 11):                                  # its shadow, to the left of it
        q = (x - 2 + i, PATH_ROW + 1)
        f[q] = mix(f[q], '#5A3040', 0.55)
    wk.sprite(f, x, TOP, (LOOK if up else WALK) + LEGS[pose], COLOUR)


# ---- the picture

def shadow(px, cells, strength=0.42):
    for q in cells:
        if q in px:
            px[q] = mix(px[q], '#5A3C5C', strength)


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    still = {(x, y): sky_at(x, y) for y in range(N) for x in range(N)}
    for (cx, cy, rx, ry) in L['clouds']:                    # small flat-bottomed clouds
        for y in range(N):
            for x in range(N):
                d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / (ry if y < cy else ry * 0.5)) ** 2
                if d < 1:
                    still[(x, y)] = mix(still[(x, y)], '#FFFBF0' if y < cy else '#DCE6F0', 0.85 if d < 0.6 else 0.5)
    land = set()
    for y in range(N):
        for x in range(N):
            c = islet(x, y)
            if c:
                still[(x, y)] = c
            if y >= HORIZON:
                still[(x, y)] = water(x, y)
            c = volcano(L, x, y)
            if c:
                still[(x, y)] = c
                land.add((x, y))
    # the volcano's foot: a thread of pale beach, with black lava rocks heaped along it
    for x in range(N):
        if rim_row(L, x) < HORIZON + 1:
            still[(x, HORIZON + 1)] = '#F2E2BC'
    for (cx, hw, h) in LAVA:
        for x in range(int(cx - hw), int(cx + hw) + 1):
            u = (x + 0.5 - cx) / hw
            if abs(u) >= 1:
                continue
            top = HORIZON + 1.6 - h * (1 - u * u)
            for y in range(int(math.floor(top + 0.5)), HORIZON + 2):
                still[(x, y)] = shade('wp_lava', 4.6 if y < top + 0.6 and u > 0 else 2.6)
            if abs(u) < 0.6:
                still[(x, HORIZON + 2)] = mix(still[(x, HORIZON + 2)], '#123C50', 0.45)
    # the near shore: wet sand, dry sand, then the grass
    surf = []
    for x in range(N):
        e = int(math.floor(beach_row(x)))
        dep = sand_depth(x)
        for y in range(e + 1, N):
            d = y - e
            if d == 1:
                still[(x, y)] = '#E6CE9E'
            elif d <= 1 + dep:
                still[(x, y)] = '#FBEBC6'
            else:
                still[(x, y)] = ground(x, y)
        surf.append((x, e))

    # long shadows to the left: the middle cactus's trunk draws a streak down the foreground
    # grass and off the panel; the boulders' fall on the path's edge
    streak = {(x, 60 + int((52 - x) / 7.0) + d) for x in range(24, 53) for d in (0, 1 if x < 46 else 0)}
    shadow(still, streak, 0.36)
    shadow(still, {(x, y) for y in (58, 59) for x in range(36 + (y - 58), 42)}, 0.4)

    back = dict(still)                                      # what the tortoise walks over

    front = {}                                              # what it walks behind
    bush(front, 51.4, 59, 4.4, 8.6, 3)
    boulder(front, RIGHT_ROCK)
    front.update(cactus(MID))
    tuft(front, 56, 60, 5)
    boulder(front, LEFT_ROCK)
    front.update(cactus(L['near']))
    bush(front, 6.4, 61, 4.6, 8.4, 5)
    tuft(front, 22, 61, 4)
    tuft(front, 1, 62, 5, 7.0)
    tuft(front, 15, 63, 4, 7.4)
    tuft(front, 60, 63, 4, 7.6)

    # what is out of sight must be all out of sight at the loop's ends
    bare = []
    for x0 in (START, END):
        for i in range(12):
            for y in range(TOP, PATH_ROW + 1):
                ch = (WALK + LEGS[0])[y - TOP][i]
                if ch != '.' and (x0 + i, y) not in front:
                    bare.append((x0 + i, y))

    if bare:
        raise ValueError(f'the tortoise shows where it should be hidden: {bare}')

    walk = gait(n)
    frames = []
    for k in range(n):
        f = dict(back)
        # the cloud's shadow, left to right across the volcano, once
        for (x, y) in land:
            if y < HORIZON + 1 and (v.art or not wk.near_calm(x, y)):
                ph = 0.02 + 0.50 * (x + 0.5 * (y - 30) + 10) / 80.0
                a = 0.34 * round(8 * wk.bump((k / n - ph) % 1.0, 0.42)) / 8
                if a and (x, y) not in front:
                    f[(x, y)] = mix(f[(x, y)], '#34506C', a)
        # the surf, left to right along the beach, once
        for (x, e) in surf:
            ph = 0.10 + 0.50 * x / 63.0
            w = round(6 * wk.bump((k / n - ph) % 1.0, 0.34)) / 6
            f[(x, e)] = mix(back[(x, e)], '#FFFFFF', 0.35 + 0.63 * w)
            if w > 0:
                f[(x, e - 1)] = mix(back[(x, e - 1)], '#FFFFFF', 0.45 * w)
        if walk[k]:
            tortoise(f, *walk[k])
        f.update(front)
        frames.append(f)
    if not v.art:
        frames = [{q: c for q, c in f.items() if v.free(*q)} for f in frames]
        wk.sky(v, STOPS, glow_at=SUN_GLOW)
    wk.press(v, frames, 'walk', role='anim')


if __name__ == '__main__':
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
                                  background={"gradient": [STOPS[0][1], STOPS[2][1]]})
    keys = (0, 12, 24, 36)
    wk.review(SLUG, face_keys=keys, art_keys=keys)
    wk.crop_view(SLUG, (14, 44, 45, 61), range(6, 46, 5), 'art', scale=8, name='crop-walk.png')
    wk.panel_view(SLUG, frame=24, name='panel-mid.png')
    wk.finish(problems, code)
