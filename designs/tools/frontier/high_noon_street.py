"""high-noon-street: High Noon, the first design of Film II: Frontier and Adventure (2027-03-29).

The picture. A dusty frontier town's main street in hard noon light, seen from a little
above, as from a balcony across the way. Two figures stand at either end of the street,
small and dark against the bleached sand, feet apart, hands by their hips, facing each
other: on the left a man in a long dark duster and a flat-crowned, flat-brimmed black hat,
on the right one in a short coat and a pale hat with a pinched crown and a turned-down
brim. No weapon is drawn. Their shadows lie flat along the street from their boots toward
each other, long and slim (legs, coat, then the hat's brim at the tip), and stop with a
few pixels of street between them: the drama is in that gap. This is the genre's image,
not geometry: one sun could not throw both shadows toward each other along the ground,
so the sun is implied and never drawn (frontier_kit.flat_shadow). Behind them false-front
wooden buildings line the far side of the street on a raised boardwalk: a saloon in
weathered boards with batwing doors under its porch and a rain barrel by its step, a
narrow dark alley, a general store in faded ochre paint under a striped awning with goods
in its windows, and a low adobe office. Signs carry worn marks, never letters. A water
tower stands at the right on its trestle, and a red-rock butte rises far off at the left,
pale with distance. Overhead the sky is a hard deep cobalt, bleaching to dusty ochre at
the horizon.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless: long enough for the tumbleweed
to cross once at a slow roll. It comes out of a puff of dust behind the left man and rolls
left to right along the street at 0.67 px a frame, through the gap between the shadows'
tips, kicking up a little dust, and goes into another puff before the right man. It is a
round lattice of twigs in three tones with gaps, about 7 px across, with a soft shadow
under it; its outline moves sub-pixel each frame and its rotation shows in held poses of
three frames. The dust rises and fades once per pixel. The saloon's batwing doors swing
slowly open and shut, each pose held. Heat haze shimmers over the street in faint pale
bands that rise and fade once per pixel. The figures stand still: the duster's hem lifts
a pixel in the wind, then the other man's coat-tail; their shadows move with them.

The face. The clock and date sit on the deep cobalt sky over x 12-52, y 4-24. The town
sits below row 26: false fronts top out at row 27; only the butte (x 0-10) and the water
tower (x 54-63) rise in the side columns.

The art version is the same street with the whole sky open, swept by thin high streaks
of cirrus; nothing more moves in it than on the face.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'high-noon-street'
FRAMES = 48
SPEED = 200
META = {"title": "High Noon", "category": "creative",
        "description": "Two figures face each other down a dusty frontier main street at noon, their long "
                       "shadows stretching toward each other, as a tumbleweed rolls past the saloon. "
                       "#western #film #pixelart"}

STOPS = fk.SKY_DAY
LAND = 31               # the top of the far mesas, which stand well above the horizon
BOARD = 42              # the boardwalk's top
STREET = 45             # the street's first row
FOOT = 57               # the figures' feet

# ---- this picture's own colours

DOORWAY = '#22140F'       # the saloon's dim inside
GLASS = '#2A2A36'         # a window in shade
GLASS_LT = '#5A6070'      # the sky caught in it
AWNING_A = '#B4573A'      # the store's faded red stripe
AWNING_B = '#E2CCA4'      # and its canvas


def street_colour(x, y):
    """The sand of the street at (x, y): bleached and a little hazy far off, warmer and more
    textured near; two pairs of wheel ruts run along it, each a soft darker trough with a
    lit crest on its near side."""
    t = (y - STREET) / (N - 1 - STREET)
    step = 7.9 - 0.9 * t + 0.5 * (noise(x // 2, y, 3) - 0.5) * (0.4 + t)
    for (ry, w) in ((49.0, 0.8), (54.0, 1.1), (60.5, 1.4)):
        wob = ry + 0.5 * math.sin(x / 9.0 + ry)
        d = y + 0.5 - wob
        if -w <= d < 0:
            step -= 1.5
        elif 0 <= d < w:
            step += 0.6
    c = hexof('fr_sand', step)
    return fk.aerial(c, STOPS, 40, 0.18 * (1 - t))


# ---- the far land

def far_land(f, art):
    """The horizon behind the town: a long low mesa and, at the left, a red-rock butte with
    a flat top and steep sides, both pale with distance, banded with strata."""
    for x in range(N):
        top = LAND - 3 + 0.8 * math.sin(x / 7.0) if 26 <= x <= 52 else LAND - 1
        for y in range(int(round(top)), BOARD):
            f[(x, y)] = fk.aerial(hexof('fr_adobe', 6.2 - 0.3 * (y - top)), STOPS, LAND, 0.55)
    # the butte: flat top at row 17 over x 0-6, a cliff, then a talus slope to the horizon
    for x in range(0, 17):
        if x <= 6:
            top = 17
        elif x <= 9:
            top = 17 + (x - 6) * 2.4
        else:
            top = 24.5 + (x - 9) * 0.9
        top = max(top, 26.0) if x >= 11 else top
        for y in range(int(round(top)), LAND + 1):
            band = 1.0 if (y - 17) % 4 == 3 else 0.0
            lit = 7.2 - 0.25 * (y - 17) - band - (0.8 if 6 < x <= 9 else 0.0)
            f[(x, y)] = fk.aerial(hexof('fr_adobe', lit), STOPS, 26, 0.42)


# ---- the town

def boards(x, y, step, ramp='fr_wood', seed=1, every=2):
    """Weathered upright boards: a darker seam every `every` columns, a little grain."""
    s = step + 0.6 * (noise(x, y // 3, seed) - 0.5)
    if x % every == 0:
        s -= 0.9
    return hexof(ramp, s)


def saloon(f):
    """The saloon, x 0-21: a flat false front in weathered boards with a dark sign board of
    worn marks, two upper windows, a porch roof on posts, and under it the doorway (its
    batwing doors are drawn each frame), two windows and the porch's shade."""
    for y in range(27, BOARD):
        for x in range(0, 22):
            f[(x, y)] = boards(x, y, 6.6, seed=11)
    for x in range(0, 22):
        f[(x, 27)] = hexof('fr_wood', 9.0)          # the cornice's lit cap
        f[(x, 28)] = hexof('fr_wood', 3.6)          # its shadow
    # the sign board, painted dark, with worn pale marks (no letters)
    for y in range(29, 32):
        for x in range(6, 16):
            f[(x, y)] = hexof('fr_hide', 1.6)
    for x in (7, 8, 10, 11, 12, 14):
        f[(x, 30)] = hexof('fr_cloth', 6.4 if x % 3 else 5.2)
    # upper windows either side of the board
    for (x0, x1) in ((1, 4), (17, 20)):
        for y in range(29, 32):
            for x in range(x0, x1 + 1):
                f[(x, y)] = GLASS_LT if (x == x0 and y == 29) else GLASS
        for x in range(x0, x1 + 1):
            f[(x, 32)] = hexof('fr_wood', 8.6)       # the sill
    # the porch roof: its top in perspective, then the lit fascia, then the shade under it
    for x in range(0, 22):
        f[(x, 33)] = hexof('fr_wood', 4.6 + (0.6 if x % 3 == 0 else 0))
        f[(x, 34)] = hexof('fr_wood', 8.4)
        f[(x, 35)] = boards(x, 35, 2.8, seed=12)
        f[(x, 36)] = boards(x, 36, 3.8, seed=12)
    for y in range(37, BOARD):
        for x in range(0, 22):
            f[(x, y)] = boards(x, y, 5.0, seed=13)
    # the doorway
    for y in range(35, BOARD):
        for x in range(8, 14):
            f[(x, y)] = DOORWAY
    # windows either side of it
    for (x0, x1) in ((2, 5), (16, 19)):
        for y in range(37, 41):
            for x in range(x0, x1 + 1):
                f[(x, y)] = GLASS_LT if (x == x1 and y == 37) else GLASS
    # porch posts, lit
    for x in (0, 7, 14, 21):
        for y in range(35, BOARD):
            f[(x, y)] = hexof('fr_wood', 8.0 if y > 36 else 6.6)


def alley(f):
    """The narrow alley, x 22-24: deep in shade between the two buildings."""
    for y in range(30, BOARD + 3):
        for x in range(22, 25):
            f[(x, y)] = mix(hexof('fr_wood', 1.6 + (0.5 if x == 24 else 0)), fk.SHADOW_TINT, 0.25)
    for x in range(22, 25):
        f[(x, BOARD + 2)] = shade_sand(x, BOARD + 2, 0.55)


def shade_sand(x, y, depth):
    return fk.shade(hexof('fr_sand', 6.8), depth)


def store(f):
    """The general store, x 25-43: a false front in faded ochre paint with a stepped
    parapet, a sign band of marks, a striped canvas awning, and under it two windows of
    goods and a door."""
    for y in range(27, BOARD):
        for x in range(25, 44):
            top = 27 if 31 <= x <= 37 else 29
            if y < top:
                continue
            f[(x, y)] = boards(x, y, 6.4, ramp='fr_sand', seed=21, every=3)
            if y == top:
                f[(x, y)] = hexof('fr_sand', 9.2)
    # the stepped parapet's shadowed edges
    for x in range(25, 44):
        top = 27 if 31 <= x <= 37 else 29
        f[(x, top + 1)] = hexof('fr_sand', 4.6)
    # the sign band: a darker board with marks
    for y in range(31, 34):
        for x in range(27, 42):
            f[(x, y)] = hexof('fr_wood', 3.0)
    for x in (28, 29, 31, 33, 34, 35, 37, 39, 40):
        f[(x, 32)] = hexof('fr_gold', 7.6 if x % 2 else 6.4)
    # the awning: canvas stripes, scalloped hem
    for x in range(25, 44):
        stripe = AWNING_A if (x - 25) % 4 < 2 else AWNING_B
        f[(x, 34)] = mix(stripe, '#000000', 0.15)
        f[(x, 35)] = stripe
        if x % 2 == 0:
            f[(x, 36)] = mix(stripe, '#000000', 0.1)
    # under the awning: the front in its shade
    for y in range(36, BOARD):
        for x in range(25, 44):
            if (x, y) in f and y == 36 and x % 2 == 0:
                continue
            f[(x, y)] = boards(x, y, 3.6, ramp='fr_sand', seed=22, every=3)
    # windows of goods: jars, tins and bolts of cloth on shelves
    goods = ['#C26A3A', '#D8C27A', '#6A8AA4', '#A84A3A', '#E0D6B8', '#5A7A4A']
    rnd = random.Random(23)
    for (x0, x1) in ((26, 30), (38, 42)):
        for y in range(37, 41):
            for x in range(x0, x1 + 1):
                f[(x, y)] = GLASS
        for y in (38, 40):
            for x in range(x0, x1 + 1):
                if rnd.random() < 0.7:
                    f[(x, y)] = rnd.choice(goods)
        f[(x0, 37)] = GLASS_LT
    # the door, with a pale knob
    for y in range(36, BOARD):
        for x in range(33, 36):
            f[(x, y)] = hexof('fr_wood', 2.4 if x < 35 else 3.0)
    f[(35, 39)] = hexof('fr_gold', 8.0)


def office(f):
    """A low adobe office, x 44-53: a flat parapet, a small window and a door."""
    for y in range(32, BOARD):
        for x in range(44, 54):
            s = 6.4 + 0.5 * (noise(x // 2, y // 2, 31) - 0.5)
            f[(x, y)] = hexof('fr_adobe', s)
    for x in range(44, 54):
        f[(x, 32)] = hexof('fr_adobe', 8.6)
        f[(x, 33)] = hexof('fr_adobe', 4.8)
    for (x, y) in ((45, 34), (45, 35), (52, 34)):
        f[(x, y)] = hexof('fr_wood', 3.0)          # roof beams' ends
    for y in range(36, 39):
        for x in range(46, 49):
            f[(x, y)] = GLASS
    for x in range(46, 49):
        f[(x, 39)] = hexof('fr_adobe', 8.0)
    for y in range(35, BOARD):
        for x in range(50, 53):
            f[(x, y)] = hexof('fr_wood', 3.2 if x < 52 else 4.0)


def water_tower(f):
    """The water tower at the right: a stave tank with iron hoops under a conical roof, on a
    braced trestle down to the ground; round, so brightest down its middle."""
    cx = 58.5
    for y in range(6, 11):                        # the roof
        half = (y - 5) * 0.95
        for x in range(N):
            if abs(x + 0.5 - cx) <= half:
                s = 6.8 - 2.0 * abs(x + 0.5 - cx) / 4.5 + (0.6 if (x + y) % 3 == 0 else 0)
                f[(x, y)] = hexof('fr_wood', s)
    f[(58, 5)] = hexof('fr_iron', 4.0)
    for y in range(11, 22):                       # the tank
        for x in range(54, N):
            u = (x + 0.5 - cx) / 4.6
            if abs(u) > 1:
                continue
            s = 7.4 - 3.2 * u * u + (-0.8 if x % 2 == 0 else 0)
            if y in (13, 17, 20):
                f[(x, y)] = hexof('fr_iron', 3.4 + 2.0 * (1 - u * u))
            else:
                f[(x, y)] = hexof('fr_wood', s)
    for x in range(54, N):
        f[(x, 11)] = hexof('fr_wood', 3.0)          # under the roof's eave
    # the trestle: four legs splaying a little, with braces
    for y in range(22, BOARD + 2):
        t = (y - 22) / (BOARD + 1 - 22)
        for lx in (55 - 1.0 * t, 61.5 + 1.0 * t):
            f[(int(round(lx)), y)] = hexof('fr_wood', 5.4)
        for lx in (57 - 0.3 * t, 60 + 0.3 * t):
            f[(int(round(lx)), y)] = hexof('fr_wood', 3.6)
    for (y0, y1) in ((22, 29), (29, 36), (36, BOARD + 1)):
        for (x0, x1) in ((55, 62), (62, 55)):
            for (x, y) in fk.line(x0, y0, x1, y1):
                f[(x, y)] = hexof('fr_wood', 4.4)
    for x in range(55, 63):
        f[(x, 22)] = hexof('fr_wood', 4.0)
    # the spout pipe down the left of the tank
    for y in range(18, 25):
        f[(54, y)] = hexof('fr_iron', 3.0)


def boardwalk(f):
    """The raised boardwalk along the town's front, broken at the alley: plank tops, then a
    lit front edge, then the sand meets it."""
    for x in range(0, 54):
        if 22 <= x <= 24:
            continue
        f[(x, BOARD)] = hexof('fr_wood', 6.6 + (0.6 if x % 4 == 0 else 0))
        f[(x, BOARD + 1)] = hexof('fr_wood', 5.6 if x % 4 else 4.6)
        f[(x, BOARD + 2)] = hexof('fr_wood', 7.8 if x % 6 else 6.6)


def ground(f):
    """The street and the sand under the tower."""
    for y in range(BOARD, N):
        for x in range(N):
            if y < STREET and x < 54 and (x, y) in f:
                continue
            if y >= STREET or x >= 54:
                f[(x, y)] = street_colour(x, max(y, STREET))


# ---- a rain barrel against the boardwalk

BARREL = ["bBBb", "cCCc", "bBBb", "cCCc", "bBBb"]


def barrel(f, x0=18, y0=44):
    legend = {'b': hexof('fr_wood', 5.0), 'B': hexof('fr_wood', 7.0), 'c': hexof('fr_iron', 2.6),
              'C': hexof('fr_iron', 4.6)}
    fk.sprite(f, x0, y0, BARREL, legend)


def barrel_pixels(x0=18, y0=44):
    return {(x0 + i, y0 + j) for j, row in enumerate(BARREL) for i, ch in enumerate(row) if ch != '.'}


# ---- the two figures

# Left: a long dark duster and a flat-crowned, flat-brimmed black hat, facing right, feet
# apart, his hand hanging by his hip. H hat, h its lit brim tip, s/S skin lit/shade, n
# neckerchief, C coat, c its lit front edge, a hand, g the belt at the hip, l legs, B boots.
# Two poses: the duster's hem lifts a pixel at the back.
LEFT = [["..HHHH..",
         "..HHHH..",
         "HHHHHHHh",
         "...SSs..",
         "...CCn..",
         "..CCCCc.",
         "..CCCCc.",
         "..CCCCca",
         "..CCgCc.",
         ".CCCCCc.",
         ".ll..l..",
         "BB...BB."],
        ["..HHHH..",
         "..HHHH..",
         "HHHHHHHh",
         "...SSs..",
         "...CCn..",
         "..CCCCc.",
         "..CCCCc.",
         "..CCCCca",
         ".CCCgCc.",
         "CCCCCCc.",
         ".ll..l..",
         "BB...BB."]]
# Right: a short coat and a pale hat with a pinched, peaked crown and a brim turned down at
# both sides, facing left, feet apart, his hand by his hip. P hat, p its lit edge, W
# shirt cuff, T trousers, J the coat-tail that lifts.
RIGHT = [["...PP...",
          ".pPPPPP.",
          "pPPPPPPp",
          "p.sSS..p",
          "..nCC...",
          ".cCCCC..",
          ".cCCCC..",
          "aWCCCC..",
          ".cCgCC..",
          "..TTTT..",
          "..T..T..",
          ".BB...BB"],
         ["...PP...",
          ".pPPPPP.",
          "pPPPPPPp",
          "p.sSS..p",
          "..nCC...",
          ".cCCCC..",
          ".cCCCC..",
          "aWCCCCJ.",
          ".cCgCCJ.",
          "..TTTT..",
          "..T..T..",
          ".BB...BB"]]
LEFT_AT = (1, FOOT - 11)      # top-left of the left figure's sprite
RIGHT_AT = (55, FOOT - 11)
LEFT_FOOT_X, RIGHT_FOOT_X = 6.5, 56.5     # where each shadow leaves the boots
GAP = (29.5, 34.5)                          # the street between the shadows' tips

LEFT_LEGEND = {'H': '#1C1618', 'h': '#5A4A42', 'S': hexof('fr_skin', 3.4), 's': hexof('fr_skin', 5.6),
               'n': '#8A2A24', 'C': '#2A2224', 'c': '#4A3C36', 'a': hexof('fr_skin', 4.4), 'g': hexof('fr_hide', 3.2),
               'l': '#241E22', 'B': '#16100E'}
RIGHT_LEGEND = {'P': hexof('fr_cloth', 6.4), 'p': hexof('fr_cloth', 8.6), 'S': hexof('fr_skin', 3.4),
                's': hexof('fr_skin', 5.6), 'n': '#3A4A6A', 'C': '#30262A', 'c': '#54443C', 'W': '#8A7E72',
                'a': hexof('fr_skin', 4.4), 'g': hexof('fr_hide', 3.2), 'J': '#30262A', 'T': '#2C2830',
                'B': '#16100E'}


def figure_pixels(rows, at):
    x0, y0 = at
    return {(x0 + i, y0 + j): ch for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != '.'}


def draw_figure(f, rows, at, legend):
    for q, ch in figure_pixels(rows, at).items():
        f[q] = legend[ch]


def shadows(lpx, rpx):
    """The two long shadows, the genre's image rather than the sun's geometry: each figure's
    silhouette laid flat along the street from its boots toward the other man, rising a
    row over its length, its tip (the hat's brim) stopping short of the other's."""
    lx = GAP[0] - LEFT_FOOT_X
    rx = RIGHT_FOOT_X - GAP[1]
    return (fk.flat_shadow(lpx, LEFT_FOOT_X, FOOT, toward=1, length=lx, rise=1.2, squash=0.3, clip=on_ground) |
            fk.flat_shadow(rpx, RIGHT_FOOT_X, FOOT, toward=-1, length=rx, rise=1.2, squash=0.3, clip=on_ground))


# ---- the tumbleweed

TWIG_LT = hexof('fr_gold', 7.4)
TWIG = hexof('fr_sand', 4.8)
TWIG_DK = hexof('fr_hide', 3.0)
TUMBLE_R = 3.3          # px: about 6-7 across
TUMBLE_HOLD = 3         # frames each pose (and the texture's place) is held
TUMBLE_Y = 53.0         # the row it touches the ground on, behind the figures' feet
TUMBLE_X = (15.0, 47.0)  # where it rolls in and where it is gone
FADE = 6                # frames (a multiple of TUMBLE_HOLD) it takes to come out of its dust, and to go into the next


def tumble_texture(cx, cy, r, angle):
    """The tumbleweed's texture for one pose, centred at (cx, cy), r px across: {(x, y):
    colour or None}, None a gap the ground shows through. Its rim is a broken ring of
    twigs; inside, two crossing sets of twigs make a lattice. Both turn with `angle` (it
    rolls clockwise as it goes right); the light stays put: gold on top, brown in the
    middle, dark underneath."""
    out = {}
    for y in range(int(math.floor(cy - r - 3)), int(math.ceil(cy + r + 3)) + 1):
        for x in range(int(math.floor(cx - r - 3)), int(math.ceil(cx + r + 3)) + 1):
            u, v = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
            d = math.hypot(u, v)
            if d > 1 + 2.5 / r:
                continue                        # wide enough for where the ball goes before the next pose
            if d > 1 - 1.1 / r:
                twig = math.sin(3 * (math.atan2(v, u) - angle)) > -0.5
            else:
                a1 = u * math.cos(angle) + v * math.sin(angle)
                a2 = -u * math.sin(angle + 1.1) + v * math.cos(angle + 1.1)
                twig = abs(math.sin(1.25 * r * a1)) < 0.4 or abs(math.sin(1.25 * r * a2 + 1.0)) < 0.4
            if not twig:
                out[(x, y)] = None
            elif v < -0.25:
                out[(x, y)] = TWIG_LT
            elif v > 0.45:
                out[(x, y)] = TWIG_DK
            else:
                out[(x, y)] = TWIG
    return out


def disc_cover(x, y, cx, cy, r, sub=4):
    """How much of pixel (x, y) a disc at (cx, cy), radius r, covers (0..1)."""
    got = 0
    for i in range(sub):
        for j in range(sub):
            if (x + (i + 0.5) / sub - cx) ** 2 + (y + (j + 0.5) / sub - cy) ** 2 <= r * r:
                got += 1
    return got / (sub * sub)


def tumble_path(n):
    """Where the tumbleweed is at each frame: (cx, cy, angle, strength). It rolls left to
    right along the street at a steady 0.67 px a frame, through the gap between the
    shadows' tips, kicking up a little dust past it; its place is sub-pixel every frame. It
    turns as far as it rolls, the turn held in poses of TUMBLE_HOLD frames. It comes out of
    a puff of dust over its first FADE frames and goes into another over its last."""
    x0, x1 = TUMBLE_X
    out = []
    for k in range(n):
        t = k / (n - 1)
        cx = x0 + (x1 - x0) * t
        kp = k - k % TUMBLE_HOLD
        angle = (x0 + (x1 - x0) * kp / (n - 1) - x0) / TUMBLE_R
        strength = min(1.0, (k + 1) / (FADE + 1), (n - k) / (FADE + 1))
        out.append((cx, TUMBLE_Y - TUMBLE_R, angle, strength, kp))
    return out


def tumbleweed(f, path, k, ground):
    """Draw the tumbleweed at frame k (its soft shadow on the ground, then the lattice) into
    f. Its outline moves sub-pixel each frame (a pixel it covers by half or more is drawn,
    a quarter a soft edge); the lattice inside is laid where it was when the pose began and
    held with the pose, so nothing inside it changes between poses. While it comes out of
    the dust and goes into it, it is laid over the street at its strength."""
    cx, cy, angle, strength, kp = path[k]
    if strength <= 0:
        return
    ax, ay = path[kp][0], path[kp][1]
    tex = tumble_texture(round(ax * 2) / 2, round(ay * 2) / 2, TUMBLE_R, angle)
    # its shadow: a soft flat oval on the ground under it
    for y in range(int(TUMBLE_Y) - 1, int(TUMBLE_Y) + 2):
        for x in range(int(cx - TUMBLE_R - 2), int(cx + TUMBLE_R + 3)):
            d = ((x + 0.5 - cx - 0.8) / (TUMBLE_R + 0.6)) ** 2 + ((y + 0.5 - TUMBLE_Y) / 1.1) ** 2
            if d < 1.0 and (x, y) in f:
                a = (0.42 if d < 0.45 else 0.22) * strength
                f[(x, y)] = fk.shade(f[(x, y)], round(a * 10) / 10, SHADOW)
    for y in range(int(math.floor(cy - TUMBLE_R - 1)), int(math.ceil(cy + TUMBLE_R + 1)) + 1):
        for x in range(int(math.floor(cx - TUMBLE_R - 1)), int(math.ceil(cx + TUMBLE_R + 1)) + 1):
            if not (0 <= x < N and 0 <= y < N):
                continue
            c = disc_cover(x, y, cx, cy, TUMBLE_R)
            if c < 0.25:
                continue
            under = f.get((x, y)) or ground(x, y)
            t = tex.get((x, y), TWIG)
            col = mix(under, TWIG_DK, 0.3) if t is None else t
            if strength < 1.0:
                col = TWIG                      # in the dust it is one soft shape, no lattice yet
            a = (1.0 if c >= 0.5 else 0.55) * strength
            f[(x, y)] = mix(under, col, round(a * 4) / 4)


# ---- the art version's sky

def cirrus(f):
    """Thin high streaks of cloud, laid on the sky (art only): mares' tails swept by the
    wind that drives the tumbleweed."""
    for (x0, y0, ln, a) in ((3, 6, 24, 0.34), (14, 9, 16, 0.24), (36, 4, 20, 0.3), (44, 13, 17, 0.22),
                            (20, 17, 13, 0.16), (50, 20, 12, 0.14)):
        for i in range(ln):
            x = x0 + i
            y = y0 - (1 if i > ln * 0.65 else 0)
            w = a * math.sin(math.pi * (i + 0.5) / ln) ** 0.7
            if noise(x, y, 41) < 0.04:
                continue
            f[(x, y)] = mix(fk.sky_colour(STOPS, y), '#F6F4EC', w)
            if i % 5 == 2 and w > 0.18:
                f[(x + 1, y + 1)] = mix(fk.sky_colour(STOPS, y + 1), '#F6F4EC', w * 0.5)


# ---- the versions

def compose_still(art):
    f = {}
    far_land(f, art)
    ground(f)
    water_tower(f)
    saloon(f)
    alley(f)
    store(f)
    office(f)
    boardwalk(f)
    barrel(f)
    if art:
        cirrus(f)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


def on_ground(x, y):
    return y >= STREET or (x >= 54 and y >= BOARD + 2)


def doors(f, pose):
    """The batwing doors in pose 0 (shut) to 2 (open widest): two leaves swinging inward from
    hinges at the doorway's sides, foreshortened as they turn and darker as they turn from
    the light; each has a scalloped top dipping toward the middle."""
    w = (3, 2, 1)[pose]
    lit, dark = hexof('fr_wood', 7.6 - 1.2 * pose), hexof('fr_wood', 5.0 - 0.8 * pose)
    for i in range(w):
        for y in range(37, 41):
            if y == 37 and i == w - 1 and w > 1:
                continue
            f[(8 + i, y)] = lit if y < 40 else dark
            f[(13 - i, y)] = lit if y < 40 else dark
    if pose == 0:
        for x in (8, 9, 10, 11, 12, 13):
            if (x, 39) in f:
                f[(x, 39)] = dark


SHADOW_DEPTH = 0.5
SHADOW = '#4A3044'      # darker sand: a warm plum shadow on the hot street


def paint(v):
    n = v.n
    still = compose_still(v.art)
    fk.sky(v, STOPS)
    door_pose = fk.held(n, [0, 1, 2, 1], [14, 10, 14, 10], offset=5, speed_ms=SPEED)
    left_pose = fk.held(n, [0, 1], [28, 20], offset=8, speed_ms=SPEED)
    right_pose = fk.held(n, [0, 1], [28, 20], offset=32, speed_ms=SPEED)
    path = tumble_path(n)
    ground = lambda x, y: street_colour(x, max(y, STREET))   # noqa: E731

    # dust: the puff it rolls out of, one it kicks up on the way, the one it goes into
    dust = []
    k_land = int(0.71 * (n - 1))
    for (k0, x, life, peak) in ((0, TUMBLE_X[0] - 1.0, 10, 0.5), (k_land, path[k_land][0] - 6.0, 8, 0.35),
                                (n - FADE - 3, TUMBLE_X[1] + 1.0, 10, 0.5)):
        dust.append(fk.puff(k0, x, TUMBLE_Y - (2.0 if life == 10 else 0.8), life, 3.2, 2.2, vx=0.25, vy=-0.3, grow=0.12, peak=peak,
                            colour=hexof('fr_sand', 9.8)))
    dust_v = fk.veil_frames(dust, n, levels=5, keep=lambda x, y: y >= STREET)
    haze_v = fk.veil_frames(fk.haze(n, 0, 63, 53, 44, 5, '#FFF6E2', seed=5, peak=0.2, thick=1.3), n,
                            levels=5, keep=lambda x, y: y >= STREET)
    for name, vf in (('dust', dust_v), ('haze', haze_v)):
        bad = fk.veil_problems(vf, n)
        if bad:
            raise ValueError(f"{'art' if v.art else 'face'}: {name} breaks the veil rule: {bad[:4]}")

    frames = []
    for k in range(n):
        f = dict(still)
        doors(f, door_pose[k])
        lp, rp = LEFT[left_pose[k]], RIGHT[right_pose[k]]
        lpx, rpx = figure_pixels(lp, LEFT_AT), figure_pixels(rp, RIGHT_AT)
        fk.lay_shadow(f, shadows(lpx, rpx), depth=SHADOW_DEPTH, tint=SHADOW)
        f = fk.lay_veil(f, haze_v[k])
        tumbleweed(f, path, k, ground)
        draw_figure(f, lp, LEFT_AT, LEFT_LEGEND)
        draw_figure(f, rp, RIGHT_AT, RIGHT_LEGEND)
        f = fk.lay_veil(f, dust_v[k])
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    fk.press(v, frames, 'street', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    fk.review(SLUG, face_keys=(0, 12, 24, 36), art_keys=(0, 12, 24, 36))
    fk.crop_view(SLUG, (0, 42, 63, 63), range(0, 48, 6), 'face', scale=6, name='crop-street.png')
    fk.crop_view(SLUG, (4, 32, 26, 46), range(0, 48, 6), 'face', scale=10, name='crop-doors.png')
    fk.crop_view(SLUG, (10, 44, 52, 60), range(0, 48, 3), 'face', scale=8, name='crop-tumbleweed.png')
    fk.crop_view(SLUG, (0, 44, 63, 61), (0, 24), 'face', scale=10, name='crop-shadows.png')
    fk.finish(problems, code)
