"""jungle-ruins: Jungle Ruins, a design of Film II: Frontier and Adventure (2027-04-02).

The picture. A deep green gorge in the jungle, seen across from its near rim on a humid
morning. A rope-and-plank bridge leaves the near cliff at the left, from a slim post, and hangs
in a deep curve across the gorge to a stone landing at the far side. There an ancient
stepped temple rises in three tiers of mossy grey blocks to a small shrine with a flat
roof slab; a stair climbs its middle, and dark square doorways open in its tiers and in
the shrine. Vines hang from every ledge, and a strangler tree at its right has sent pale
roots down over the upper tiers. Across the gorge's far wall a waterfall pours over a
bright crest in the notch of a dark rock buttress, between faces of wet black rock, falls
behind the bridge and vanishes into the mist that fills the
gorge's floor. Behind, ridge after ridge of jungle fades into a humid haze under a dusty
blue sky. Big trees stand at both sides: at the left a buttressed trunk under a dark
canopy, where a blue-and-gold parrot sits on a branch; at the right the strangler tree,
where a yellow parrot perches. Golden shafts of sunlight slant down from the upper left
through the haze, across the gorge and onto the temple. Broad fronds frame the lower left
corner. No people, no idol, no carved faces: the temple carries only plain blocks,
ledges and doorways.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless:
- a red macaw glides once across the gorge from behind the shrine to off the left edge,
  its place sub-pixel every frame, its wings held in poses (raised, level, lowered);
- the waterfall's streaks run down its own columns, each pixel brightening once and
  dimming once every 1.2 s; the mist at its foot rises and fades once per pixel;
- the bridge sways by at most a pixel at its middle, each pose held 12 frames;
- the light shafts swell and ebb once a loop, each a little out of step;
- a few vine tips and a frond's tip stir by a pixel, each pose held.

The face. The clock and date sit on the dusty blue sky over x 12-52, y 4-24, which
nothing touches. The ridges, the temple (its roof slab at row 27), the bridge and the
gorge sit below row 26, and all their motion below row 27; the trees rise only in the
side columns (x 0-11, 53-63).

The art version is the same gorge with the whole sky open: a far karst peak rises into
it out of the haze, the shrine wears its stepped roof comb, the canopies meet in a
fringe of leaves along the top, and the light shafts run all the way up into the
leaves they come through.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'jungle-ruins'
FRAMES = 48
SPEED = 200
META = {"title": "Jungle Ruins", "category": "creative",
        "description": "A sagging rope bridge crosses a misty jungle gorge to a vine-covered stepped "
                       "temple, as a waterfall pours down the far wall and a red parrot glides "
                       "through golden shafts of light. #jungle #film #pixelart"}

STOPS = fk.SKY_DAY

# ---- this picture's own colours

HAZE = '#C6D2AE'          # the humid haze: a pale, warm green-grey
MIST = '#E6EEE6'          # the mist on the gorge's floor
GOLD = '#FFE2A0'          # the light in the shafts
DOOR = '#141614'          # a doorway's dark inside
WATER = '#8EB8BA'         # the waterfall between streaks
WATER_DK = '#5E8C92'      # its shadowed edges
SPRAY = '#F2FAF4'         # a streak of white water
STONE_WARM = '#E8D2A4'    # sunlit stone's warmth
ROOT = '#B8A88E'          # the strangler's pale roots
ROOT_DK = '#7A6A58'
ROPE = '#C8A46A'          # the bridge's ropes in the sun
ROPE_DK = '#7A5A3A'
RAIL = '#A0804E'           # a handrail rope: thinner in the light than the planks

# The parrots.
MACAW_R = '#D62E26'       # scarlet
MACAW_D = '#9A1E22'       # its shade and tail
MACAW_B = '#2E64C8'       # blue flight feathers
BEAK = '#2A2224'
BLUE = '#46A6EE'          # the blue-and-gold parrot's back
BLUE_DK = '#2A72C4'
GOLDEN = '#F4C632'        # its breast, and the yellow parrot
GOLDEN_DK = '#C8901E'
FACE = '#F0EADC'

# ---- the layout

RIM = 31                  # the gorge's far rim, behind the bridge
FALL = (19, 21)           # the waterfall's columns at its lip
FALL_TOP, FALL_FOOT = 30, 58
LEFT_TOP = 41             # the near cliff's top (the bridge's left landing)
# The temple's tiers, bottom up: x0, x1, top row (the lit ledge), bottom row.
TIERS = [(33, 63, 44, 48), (36, 61, 40, 43), (39, 58, 36, 39), (41, 55, 32, 35)]
SHRINE = (43, 53, 27, 31)
STAIR = (47, 49)


def sc(y):
    return fk.sky_colour(STOPS, y)


def aer(c, y, t, haze=HAZE):
    """A far thing's colour faded `t` toward the humid haze (mixed with the sky at row y)."""
    return mix(c, mix(sc(y), haze, 0.55), t)


def crowns(x, base, seed, size=3.0, height=2.0):
    """The top of a ridge of tree crowns at column x: rounded bumps on a base row."""
    best = 0.0
    for i in range(int(x / size) - 2, int(x / size) + 3):
        cx = i * size + size * noise(i, 0, seed)
        r = size * (0.7 + 0.6 * noise(i, 1, seed))
        h = height * (0.6 + 0.6 * noise(i, 2, seed))
        d = (x + 0.5 - cx) / r
        if abs(d) < 1:
            best = max(best, h * math.sqrt(1 - d * d))
    return base - best


def smooth(x, y, seed, scale=3.0):
    """Value noise in 0..1, smooth over `scale` px: for rock and foliage that reads as
    masses, not speckle."""
    gx, gy = x / scale, y / scale
    x0, y0 = int(math.floor(gx)), int(math.floor(gy))
    tx, ty = fk.smoothstep(gx - x0), fk.smoothstep(gy - y0)
    a, b = noise(x0, y0, seed), noise(x0 + 1, y0, seed)
    c, d = noise(x0, y0 + 1, seed), noise(x0 + 1, y0 + 1, seed)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


# ---- the far land

def far_peak(f):
    """Art only: two far karst peaks, steep and rounded, rising out of the haze, pale
    blue-green, the nearer a little darker."""
    for (cx, w, top0, t0, seed) in ((22.0, 10.0, 13, 0.78, 61), (35.0, 8.0, 18, 0.7, 62)):
        for x in range(int(cx - w - 4), int(cx + w + 5)):
            u = (x + 0.5 - cx) / w
            top = top0 + 9 * u * u + 0.8 * math.sin(x * 0.9 + seed)
            for y in range(int(round(top)), 30):
                lit = 5.6 - 2.0 * max(0.0, u) + 0.8 * (smooth(x, y, seed, 2.5) - 0.5)
                f[(x, y)] = aer(hexof('fr_jungle', lit), y, t0 + 0.006 * (y - top))


def ridges(f):
    """Two ridges of jungle beyond the gorge, fading into the haze, then the gorge's far wall
    under its rim: deep greens hung with foliage, darker as it goes down, paling into the
    mist at the bottom."""
    for x in range(N):
        top = crowns(x, 29.5, 71, 3.4, 2.0)
        for y in range(int(round(top)), 40):
            s = 5.0 + (0.8 if y == int(round(top)) else 0) - 0.12 * (y - top)
            f[(x, y)] = aer(hexof('fr_jungle', s), y, 0.62)
    for x in range(N):
        top = crowns(x, RIM + 0.5, 72, 2.6, 1.8)
        if FALL[0] - 1 <= x <= FALL[1] + 1:
            top = max(top, RIM + 0.5)                          # the notch the water pours from
        for y in range(int(round(top)), N):
            t = (y - RIM) / (N - RIM)
            s = 4.0 - 2.6 * t + 1.6 * (smooth(x, y * 0.5, 73, 2.0) - 0.5)
            if y == int(round(top)):
                s += 1.4
            # hanging curtains of green down the wall, lit on their left
            if (x + int(3 * smooth(0, y, 74, 4.0))) % 5 == 0:
                s += 0.8
            f[(x, y)] = aer(hexof('fr_jungle', s), y, 0.24 - 0.14 * t)


def temple_jungle(f):
    """The jungle round the temple on the far cliff: a dark mass of tree crowns behind it, lit
    on their tops, so the sunlit stone stands out against it."""
    for x in range(30, N):
        top = crowns(x, 33.0 - 3.0 * min(1.0, (x - 30) / 10.0), 75, 3.0, 2.6)
        for y in range(int(round(top)), 50):
            d = y - top
            s = 2.6 - 0.06 * d + 1.6 * (smooth(x, y, 76, 2.2) - 0.5) + (1.6 if d < 1 else 0.6 if d < 2 else 0)
            f[(x, y)] = aer(hexof('fr_jungle', s), y, 0.12)


WET = '#24302E'            # wet rock beside the falling water
WET_LT = '#3C4E4A'         # its sheen


def falls_rock(f):
    """The rock the waterfall pours from: a dark buttress standing out of the far wall, its
    rounded top tufted with jungle and lit from the upper left, a notch at FALL_TOP where the
    water goes over, and dark wet rock either side of the falling water."""
    cx = (FALL[0] + FALL[1]) / 2 + 0.5
    for x in range(12, 30):
        u = (x + 0.5 - cx) / 8.5
        if abs(u) >= 1:
            continue
        top = 27.6 + 3.2 * u * u
        if FALL[0] - 1 <= x <= FALL[1] + 1:
            top = FALL_TOP                                      # the notch
        bot = 40 - 4 * abs(u)
        for y in range(int(round(top)), int(round(bot)) + 1):
            d = y - top
            s_ = 3.4 - 1.4 * max(0.0, u) - 0.12 * d + 0.8 * (smooth(x, y, 161, 1.8) - 0.5)
            c = hexof('fr_stone', s_ + (1.6 if d < 1 else 0))
            if d < 1.5 and not FALL[0] - 1 <= x <= FALL[1] + 1 and smooth(x, y, 162, 2.0) > 0.35:
                c = hexof('fr_jungle', 3.0 + 2.0 * (u < 0) + (1.0 if d < 0.5 else 0))   # jungle tufts on top
            t = (y - top) / max(1.0, bot - top)
            f[(x, y)] = mix(c, f.get((x, y), c), round(max(0.0, t - 0.6) * 2.5 * 4) / 4)
    for y in range(FALL_TOP + 1, 48):
        t = (y - FALL_TOP) / (FALL_FOOT - FALL_TOP)
        x0 = FALL[0] - int(round(1.0 * t))
        x1 = FALL[1] + int(round(1.4 * t))
        for x in (x0 - 1, x1 + 1):
            fade = max(0.0, (y - 40) / 8.0)
            c = WET_LT if (y + x) % 5 == 0 else WET
            f[(x, y)] = mix(c, f[(x, y)], round(fade * 4) / 4)
    for x in range(FALL[0] - 2, FALL[1] + 3):
        f[(x, FALL_TOP + 1)] = WET if x in (FALL[0] - 2, FALL[1] + 2) else f[(x, FALL_TOP + 1)]


def gorge_mist(f):
    """The mist lying on the gorge's floor: thickening downward, still."""
    for y in range(50, N):
        for x in range(N):
            if (x, y) not in f:
                continue
            t = (y - 50) / (N - 50)
            a = 0.12 + 0.42 * t
            f[(x, y)] = mix(f[(x, y)], MIST, round(a * 8) / 8)


def waterfall_px():
    """The waterfall's pixels: {(x, y): edge}, widening a little as it falls; edge -1/1 at
    its sides, 0 inside."""
    out = {}
    for y in range(FALL_TOP, FALL_FOOT + 1):
        t = (y - FALL_TOP) / (FALL_FOOT - FALL_TOP)
        x0 = FALL[0] - int(round(1.0 * t))
        x1 = FALL[1] + int(round(1.4 * t))
        for x in range(x0, x1 + 1):
            out[(x, y)] = -1 if x == x0 else 1 if x == x1 else 0
    return out


WF = waterfall_px()
WF_SPEED = 2              # px a frame
SMOOTH_TO = 35            # rows of glassy, unbroken water under the lip (where the macaw passes)
WF_PERIOD = 12            # px between streaks in a column: a pixel brightens every 6 frames


def waterfall(f, k):
    """The waterfall at frame k: pale water with white streaks running down each column, each
    column's streaks out of step with its neighbours'; darker at its sides, white where it
    pours over the lip and glassy just under it; it thins into the mist at its foot."""
    for x in range(FALL[0] - 1, FALL[1] + 2):
        f[(x, FALL_TOP)] = SPRAY if FALL[0] <= x <= FALL[1] else mix(SPRAY, WATER, 0.4)   # the crest
    for (x, y), edge in WF.items():
        off = int(noise(x, 0, 81) * WF_PERIOD)
        u = (y - WF_SPEED * k + off) % WF_PERIOD
        s = 1.0 if u in (1, 2) else 0.5 if u in (0, 3) else 0.0
        base = WATER_DK if edge else WATER
        if y == FALL_TOP:
            continue
        elif y <= SMOOTH_TO:
            s = 0.35                                           # glassy water just over the lip
        c = mix(base, SPRAY, s * (0.55 if edge else 0.9))
        if y >= 50:
            c = mix(c, MIST, round((0.12 + 0.42 * (y - 50) / (N - 50)) * 8) / 8)
        f[(x, y)] = c


# ---- the near cliff and the left tree

def left_edge(y):
    """The near cliff's edge into the gorge at row y: it leans in as it drops."""
    return 11 + int(round(0.8 * math.sin(y / 3.0) + (y - LEFT_TOP) * 0.16))


def left_cliff(f):
    """The near cliff at the left: a grassy top at LEFT_TOP, then a face of rock and moss in
    shade dropping into the mist, its edge catching a little light."""
    for y in range(LEFT_TOP, N):
        xr = left_edge(y)
        for x in range(0, xr + 1):
            if y == LEFT_TOP:
                c = hexof('fr_jungle', 6.8 - 0.1 * x)
            elif y == LEFT_TOP + 1:
                c = hexof('fr_jungle', 4.2)
            else:
                m = smooth(x, y, 91, 2.5)
                c = hexof('fr_stone', 2.8 + 1.2 * m - (0.8 if x == xr else 0))
                if smooth(x, y, 92, 3.0) > 0.55:
                    c = hexof('fr_jungle', 2.2 + 1.4 * m)
            f[(x, y)] = c


def left_tree(f, art):
    """The big tree at the left: a trunk with buttress roots, dark, its left edge lit by the
    sun behind the leaves; its canopy of leaf clumps lit from the upper left; a branch
    reaching right with a window of sky round it for the parrot on it."""
    for y in range(0, LEFT_TOP + 1):
        flare = max(0.0, (y - 33) / 8.0) ** 1.6 * 3.5
        x0 = 1 - flare * 0.5 + 0.5 * math.sin(y / 6.0)
        x1 = 4 + flare + 0.5 * math.sin(y / 6.0)
        for x in range(int(round(x0)), int(round(x1)) + 1):
            if x < 0:
                continue
            s = 3.4 if x == int(round(x0)) else 1.8 + 0.6 * smooth(x, y, 101, 2.0)
            if flare > 0.8 and (x - int(round(x0))) % 3 == 2:
                s -= 0.8                                       # the buttresses' folds
            f[(x, y)] = hexof('fr_hide', s)
    for (x, y) in fk.line(4, 27, 11, 25):                      # the branch
        f[(x, y)] = hexof('fr_hide', 2.4)
        f[(x, y - 1)] = hexof('fr_hide', 3.8)
    clumps = [(-1, 2, 6), (6, 0, 6), (3, 8, 5), (9, 6, 4), (0, 14, 5), (6, 13, 3.5), (-1, 21, 4)]
    if art:
        clumps += [(14, 1, 5), (19, -1, 4), (24, -2, 3)]
    leaves(f, clumps, 111)


def leaves(f, clumps, seed, light=(-0.7, -0.7)):
    """Clumps of leaves: each a round mass, its upper-left lit, its lower-right in shade, the
    edge broken into leaf tips."""
    for (cx, cy, r) in clumps:
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if not (0 <= x < N and 0 <= y < N):
                    continue
                dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
                d = math.hypot(dx, dy) + 0.25 * (noise(x, y, seed) - 0.5)
                if d > 1:
                    continue
                lit = -(dx * light[0] + dy * light[1])
                s = 3.0 + 2.4 * lit + 1.0 * (smooth(x, y, seed + 1, 1.6) - 0.5)
                if d > 0.82:
                    s += 0.6 * lit
                f[(x, y)] = hexof('fr_jungle', s)


# ---- the right tree and the temple

def right_tree(f, art):
    """The strangler tree at the right edge: a trunk of braided pale roots behind the
    temple's right side, under a dark canopy, with a branch out to the left for the yellow
    parrot."""
    for y in range(0, 50):
        wob = 0.6 * math.sin(y / 5.0)
        for x in range(int(round(60 + wob)), N):
            s = 2.4 + 1.2 * ((x + y // 3) % 3 == 0) + 0.6 * smooth(x, y, 121, 2.0)
            f[(x, y)] = mix(hexof('fr_hide', s), ROOT_DK, 0.35)
        f[(int(round(60 + wob)), y)] = ROOT
    for (x, y) in fk.line(60, 25, 53, 26):
        f[(x, y)] = hexof('fr_hide', 2.6)
        f[(x, y - 1)] = mix(hexof('fr_hide', 4.0), ROOT, 0.3)
    clumps = [(61, 1, 6), (56, 3, 4), (64, 9, 5), (58, 9, 3.5), (63, 16, 4)]
    if art:
        clumps += [(51, -1, 5), (45, -2, 3)]
    leaves(f, clumps, 131)


def block(x, y, x0, y0, step):
    """Grey stone blocks: a mortar joint under every two rows and staggered every four
    columns, moss in patches, worn darker toward the right."""
    s = step + 0.6 * (smooth(x, y, 141, 2.0) - 0.5)
    if (y - y0) % 2 == 0:
        s -= 0.9
    elif (x + 2 * ((y - y0) // 2)) % 4 == 0:
        s -= 0.7
    c = mix(hexof('fr_stone', s), STONE_WARM, 0.18)
    if smooth(x, y, 143, 2.5) > 0.7:
        c = mix(c, hexof('fr_jungle', s - 0.6), 0.6)
    return c


def tier(f, x0, x1, top, bot, lit=8.6):
    """One tier: a lit ledge on top (moss in patches on it), the shadow under its lip, then
    courses of blocks in the face, the whole darker toward the right, away from the sun;
    its right end in shade."""
    for y in range(top, bot + 1):
        for x in range(x0, x1 + 1):
            right = (x - x0) / max(1, x1 - x0)
            if y == top:
                c = mix(hexof('fr_stone', lit - 1.4 * right), STONE_WARM, 0.3)
                if smooth(x, y, 145, 2.0) > 0.66:
                    c = hexof('fr_jungle', 6.6 - 1.2 * right)  # moss on the ledge
            elif y == top + 1:
                c = hexof('fr_stone', 1.8)
            else:
                c = block(x, y, x0, top, 5.4 - 1.6 * right)
            f[(x, y)] = c
    f[(x0, top)] = mix(hexof('fr_stone', 10.0), STONE_WARM, 0.3)
    for y in range(top + 1, bot + 1):
        f[(x0, y)] = mix(hexof('fr_stone', 6.6), STONE_WARM, 0.2)   # its lit left corner
        if x1 < N - 1:
            f[(x1, y)] = hexof('fr_stone', 2.0)


def doorway(f, x0, x1, y0, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            f[(x, y)] = DOOR
    for x in range(x0 - 1, x1 + 2):
        f[(x, y0 - 1)] = mix(hexof('fr_stone', 7.6), STONE_WARM, 0.25)   # the lintel


def temple(f, art):
    """The stepped temple: four tiers of blocks narrowing upward, a stair up the middle, dark
    doorways either side of it, and the shrine on top with its doorway and roof slab (and,
    in the art version, its stepped roof comb)."""
    for (x0, x1, top, bot) in TIERS:
        tier(f, x0, x1, top, bot)
    for (x0, x1, y0, y1) in ((38, 39, 46, 48), (57, 58, 46, 48), (41, 42, 42, 43), (54, 55, 42, 43)):
        doorway(f, x0, x1, y0, y1)
    # the stair up the middle: lit treads, shaded risers, a shaded right cheek
    a, b = STAIR
    for y in range(32, 49):
        for x in range(a, b + 1):
            if x == b:
                f[(x, y)] = hexof('fr_stone', 2.6)
            else:
                f[(x, y)] = mix(hexof('fr_stone', 7.8 - 0.3 * (x - a) if y % 2 == 0 else 4.6), STONE_WARM, 0.25)
        f[(a - 1, y)] = hexof('fr_stone', 3.4)
    # the shrine
    x0, x1, top, bot = SHRINE
    tier(f, x0, x1, top + 1, bot, lit=7.0)
    for x in range(x0 - 1, x1 + 2):
        f[(x, top)] = mix(hexof('fr_stone', 9.0 - 2.4 * (x - x0 + 1) / (x1 - x0 + 2)), STONE_WARM, 0.3)
    doorway(f, 47, 49, 29, 31)
    if art:
        for i, (a, b) in enumerate(((44, 52), (45, 51), (46, 50), (47, 49))):
            y = top - 1 - i
            for x in range(a, b + 1):
                f[(x, y)] = mix(hexof('fr_stone', (8.4 if x == a else 5.6) - 1.8 * (x - a) / max(1, b - a)),
                                STONE_WARM, 0.25)


def right_edge(y):
    """The far cliff's edge into the gorge under the temple at row y: it leans in as it drops."""
    return 33 - int(round(0.8 * math.sin(y / 2.7) + (y - 49) * 0.15))


def right_cliff(f):
    """The cliff the temple stands on: its top a stone landing where the bridge arrives, then
    rock in shade, hung with moss, dropping into the mist."""
    for y in range(44, N):
        xl = right_edge(max(y, 49))
        for x in range(xl, N):
            if (x, y) in f and y < 50:
                continue
            if y < 50:
                if x <= 34:
                    f[(x, y)] = hexof('fr_stone', 7.6 if y == 44 else 4.0 - 0.4 * (y - 45))
                continue
            m = smooth(x, y, 151, 2.0)
            s = 2.6 + 1.0 * m - (0.9 if x == xl else 0) - 0.05 * (y - 50)
            c = hexof('fr_stone', s)
            if smooth(x, y, 152, 2.0) > 0.6:
                c = hexof('fr_jungle', 1.8 + 1.0 * m)
            f[(x, y)] = c
    for x in range(right_edge(49), 34):
        f[(x, 50)] = hexof('fr_stone', 6.2)


def roots(f):
    """The strangler's pale roots, spilling from its trunk over the temple's right tiers."""
    for path in (((60, 31), (58, 34), (57, 37), (58, 40), (57, 44), (58, 49)),
                 ((60, 38), (59, 42), (60, 46), (59, 50)),
                 ((60, 33), (56, 36), (55, 39))):
        for (a, b) in zip(path, path[1:]):
            for (x, y) in fk.line(*a, *b):
                f[(x, y)] = ROOT
                if (x + 1, y) in f and x + 1 < 60:
                    f[(x + 1, y)] = ROOT_DK


# Vines: (x, y of the top, length, tip offsets per pose, seed). Leaves alternate sides down
# each; a vine with two offsets stirs, its last two pixels taking the pose's offset.
VINES = [(6, 17, 16, (0, 1), 2), (0, 25, 10, (0,), 3),
         (37, 40, 4, (0, 1), 5), (52, 28, 4, (0, -1), 7), (43, 32, 3, (0,), 6),
         (34, 44, 6, (0, 1), 9), (58, 26, 7, (0, -1), 11), (55, 26, 4, (0,), 12)]


def vines(f, poses, k):
    for j, (x0, y0, ln, offs, seed) in enumerate(VINES):
        off = offs[poses[j][k]] if len(offs) > 1 else 0
        for i in range(ln):
            x = x0 + (off if i >= ln - 2 else 0)
            y = y0 + i
            f[(x, y)] = hexof('fr_jungle', 3.6 + (0.8 if i % 3 == 0 else 0))
            if i % 3 == 1 and i < ln - 1:
                side = 1 if (i // 3 + seed) % 2 else -1
                f[(x + side, y)] = hexof('fr_jungle', 6.0 if side < 0 else 4.4)


def vine_moving(j):
    return len(VINES[j][3]) > 1


# ---- the bridge

BR_L, BR_R = (12, LEFT_TOP), (32, 44)     # the deck's ends
SAG = 6.0                                 # how far the deck hangs below the straight line, at its middle
RAIL_UP = 4                               # the near handrail's height over the deck at the posts
FAR_UP = 2                                # the far handrail's, lower: seen from above, beyond the deck


def deck_y(x, sway):
    t = (x - BR_L[0]) / (BR_R[0] - BR_L[0])
    return BR_L[1] + (BR_R[1] - BR_L[1]) * t + (SAG + sway) * 4 * t * (1 - t)


def rail_y(x, sway, up=RAIL_UP):
    """A handrail: it hangs from the post tops and sags a little less than the deck."""
    t = (x - BR_L[0]) / (BR_R[0] - BR_L[0])
    return BR_L[1] - up + (BR_R[1] - BR_L[1]) * t + (SAG - 1.0 + sway) * 4 * t * (1 - t)


def bridge(f, sway):
    """The rope bridge, hanging in a deep curve: a walkway of lit planks with a gap every
    fourth where the rope shows, two thin handrail ropes above (the far one lower and faint),
    sparse vertical ropes from the near rail to the deck, and a slim post at each
    end."""
    for x in range(BR_L[0], BR_R[0]):
        y = int(round(deck_y(x, sway)))
        fy = int(round(rail_y(x, sway, FAR_UP)))
        if fy < y - 1:
            f[(x, fy)] = mix(f.get((x, fy), RAIL), ROPE_DK, 0.45)          # the far rail, faint
        if x % 4 == 2:
            f[(x, y)] = ROPE_DK                                # a gap between planks: the rope shows
        else:
            f[(x, y)] = hexof('fr_wood', 9.2)
            f[(x, y + 1)] = ROPE_DK                            # the plank's shaded edge
        ry = int(round(rail_y(x, sway)))
        f[(x, ry)] = RAIL
        if (x - BR_L[0]) % 5 == 0 and x > BR_L[0]:
            for yy in range(ry + 1, y):
                if (x, yy) in f and f[(x, yy)] != RAIL:
                    f[(x, yy)] = mix(ROPE_DK, f[(x, yy)], 0.35)
    for (px, top, bot) in ((11, BR_L[1] - RAIL_UP, BR_L[1] + 1), (BR_R[0], BR_R[1] - RAIL_UP, BR_R[1] + 1)):
        for y in range(top, bot + 1):
            f[(px, y)] = hexof('fr_wood', 8.4 if y == top else 6.0)


# ---- the parrots

# The red macaw, flying left (beak at the left), in three wing poses. R scarlet, d its shade
# and tail, B blue flight feathers, k beak. Rows from the top of its box.
MACAW = [["......BB.....",          # wings raised
          ".....BRB.....",
          "....RRRB.....",
          ".kRRRRRRRdd..",
          "..RRRRRR..ddd",
          ".............",
          ".............",
          "............."],
         [".............",          # level: the near wing spread flat, its blue edge trailing
          ".............",
          "...RRRRBB....",
          ".kRRRRRRRdd..",
          "..RRRRRR..ddd",
          ".............",
          ".............",
          "............."],
         [".............",          # lowered
          ".............",
          ".............",
          ".kRRRRRRRdd..",
          "..RRRRRRR.ddd",
          "....RRBB.....",
          ".....BB......",
          "............."]]
MACAW_LEG = {'R': MACAW_R, 'd': MACAW_D, 'B': MACAW_B, 'k': BEAK}
MACAW_TOP = 28
MACAW_X = (43.0, -14.0)     # its box's left edge at frame 0 (behind the shrine) and at the loop's end


def macaw(f, k, n, pose):
    """The macaw at frame k: its box's left edge slides from MACAW_X[0] to MACAW_X[1] over
    the loop, placed to the half pixel: a sprite pixel at a half place covers two panel
    pixels half each, and a panel pixel covered half takes half the bird's colour."""
    x = MACAW_X[0] + (MACAW_X[1] - MACAW_X[0]) * k / n
    x = round(x * 2) / 2
    ix, half = int(math.floor(x)), (x - math.floor(x)) >= 0.5
    cover = {}
    for j, row in enumerate(MACAW[pose]):
        for i, ch in enumerate(row):
            if ch not in MACAW_LEG:
                continue
            col = MACAW_LEG[ch]
            spots = [(ix + i, 1.0)] if not half else [(ix + i, 0.5), (ix + i + 1, 0.5)]
            for (px, w) in spots:
                q = (px, MACAW_TOP + j)
                cover.setdefault(q, []).append((col, w))
    for q, parts in cover.items():
        if not (0 <= q[0] < N and 0 <= q[1] < N) or q not in f:
            continue
        w = sum(p[1] for p in parts)
        col = parts[0][0] if len(parts) == 1 else mix(parts[0][0], parts[1][0], 0.5)
        f[q] = col if w >= 0.99 else mix(f[q], col, 0.5)


# The blue-and-gold parrot, perched facing right on the left tree's branch: B blue back and
# tail, b its shade, G golden breast, W pale face, k beak.
BLUEGOLD = [".BB.",
            "BWWk",
            "BGG.",
            "bGG.",
            "bBG.",
            ".bb.",
            ".b..",
            ".b.."]
# The yellow parrot on the strangler's branch, facing left.
YELLOW = [".GG.",
          "kWG.",
          ".GGg",
          ".GGg",
          ".Ggg",
          "..g.",
          "..g.",
          "..g."]


def perched(f):
    fk.sprite(f, 8, 19, BLUEGOLD, {'B': BLUE, 'b': BLUE_DK, 'G': GOLDEN, 'W': FACE, 'k': BEAK})
    fk.sprite(f, 54, 18, YELLOW, {'G': GOLDEN, 'g': GOLDEN_DK, 'W': FACE, 'k': BEAK})


# ---- foreground fronds

# Broad leaves: (base x, y, tip x, y, bend, half-width, the tip's stir in its second pose).
FRONDS = [(-2, 64, 14, 52, -2.5, 3.0, 0), (-1, 57, 9, 46, -1.5, 2.2, 1), (2, 66, 21, 60, -1.0, 2.0, 0)]


def fronds(f, pose):
    """Broad leaves framing the lower left corner, dark against the mist: each curves up from
    its stem, its upper half catching the light, its lower half in shade, a lit midrib down
    its middle and a few splits between its ribs. One tip stirs a pixel."""
    for (bx, by, tx, ty, bend, W, stir) in FRONDS:
        tx2, ty2 = tx, ty - (stir if pose else 0)
        pts = []
        for i in range(41):
            t = i / 40
            mx, my = bx + (tx2 - bx) * t, by + (ty2 - by) * t + bend * 4 * t * (1 - t)
            pts.append((t, mx, my))
        for y in range(min(by, ty2) - 5, max(by, ty2) + 5):
            for x in range(min(bx, tx2) - 5, max(bx, tx2) + 5):
                if not (0 <= x < N and 0 <= y < N):
                    continue
                px, py = x + 0.5, y + 0.5
                t, mx, my = min(pts, key=lambda p: (p[1] - px) ** 2 + (p[2] - py) ** 2)
                if t <= 0.0 or t >= 1.0:
                    continue
                d = math.hypot(px - mx, py - my)
                w = W * math.sin(math.pi * t) ** 0.7
                if d > w:
                    continue
                above = py < my
                if d < 0.6:
                    c = hexof('fr_jungle', 6.4)
                else:
                    c = hexof('fr_jungle', (4.6 if above else 2.2) + 0.6 * t - 0.4 * d / max(0.5, w))
                    if not above and int(t * 9) % 3 == 1 and d > w * 0.5:
                        continue                                # a split in the leaf
                f[(x, y)] = c


# ---- light shafts

SHAFTS = [(4.0, 2.2, 0.26, 0.0), (11.5, 3.0, 0.34, 0.33), (18.5, 1.8, 0.22, 0.66)]   # c, half-width, peak, phase
SLOPE = 0.62               # columns right for each row down


def shaft_alpha(x, y, k, n, art):
    """How strongly the shafts light (x, y) at frame k: each a slanting band, soft at its
    sides, fading in from the leaves above (on the face, from row 28) and out into the mist;
    each swells and ebbs once a loop."""
    top = 2 if art else 28
    if y < top:
        return 0.0
    a = 0.0
    for (c, hw, peak, ph) in SHAFTS:
        d = abs(x + 0.5 - (c + SLOPE * (y + 0.5)))
        if d >= hw:
            continue
        side = 1 - (d / hw) ** 2
        fade = min(1.0, (y - top + 1) / 5.0, max(0.0, (60 - y) / 12.0))
        swell = 0.55 + 0.45 * (0.5 - 0.5 * math.cos(2 * math.pi * (k / n + ph)))
        a = max(a, peak * side * fade * swell)
    return round(a * 20) / 20


# ---- the versions

def compose_back(art):
    """Everything behind the bird: the sky's lower rows (and, in the art version, the far
    peak), the ridges, the gorge's far wall, its mist."""
    f = {}
    for y in range(N):
        for x in range(N):
            f[(x, y)] = sc(y)
    if art:
        far_peak(f)
    ridges(f)
    temple_jungle(f)
    falls_rock(f)
    gorge_mist(f)
    return f


def compose_front(art):
    """Everything in front of the bird that never moves."""
    f = {}
    right_tree(f, art)
    temple(f, art)
    roots(f)
    right_cliff(f)
    left_cliff(f)
    left_tree(f, art)
    perched(f)
    return f


def mist_puffs(n):
    """The mist at the waterfall's foot: puffs leaving the foot at evenly spread times and
    places, rising and swelling as they thin."""
    out = []
    for j, (x, s) in enumerate(((18.5, 0), (22.5, 12), (20.0, 24), (24.0, 36))):
        out.append(fk.puff(s, x, FALL_FOOT - 1.0, 20, 2.2, 1.5, vx=0.06 * (1 if j % 2 else -1), vy=-0.28,
                           grow=0.1, peak=0.5, colour=MIST))
    return out


def paint(v):
    n = v.n
    art = v.art
    back = compose_back(art)
    front = compose_front(art)
    fk.sky(v, STOPS)

    sway = fk.held(n, [0.0, 0.5, 1.0, 0.5], [12, 12, 12, 12], offset=3, speed_ms=SPEED)
    wings = fk.held(n, [0, 1, 2, 1], [12, 12, 12, 12], offset=0, speed_ms=SPEED)
    vine_pose = [fk.held(n, [0, 1], [24, 24], offset=(7 * j) % n, speed_ms=SPEED) if vine_moving(j) else [0] * n
                 for j in range(len(VINES))]
    frond_pose = fk.held(n, [0, 1], [20, 28], offset=17, speed_ms=SPEED)

    mist_v = fk.veil_frames(mist_puffs(n), n, levels=5, keep=lambda x, y: 46 <= y and 12 <= x <= 32)
    bad = fk.veil_problems(mist_v, n)
    if bad:
        raise ValueError(f"{'art' if art else 'face'}: the mist breaks the veil rule: {bad[:4]}")

    frames = []
    for k in range(n):
        f = dict(back)
        waterfall(f, k)
        f = fk.lay_veil(f, mist_v[k])
        macaw(f, k, n, wings[k])
        f.update(front)
        bridge(f, sway[k])
        vines(f, vine_pose, k)
        fronds(f, frond_pose[k])
        for q in list(f):
            a = shaft_alpha(q[0], q[1], k, n, art)
            if a > 0:
                f[q] = mix(f[q], GOLD, a)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    fk.press(v, frames, 'gorge', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    fk.review(SLUG, face_keys=(0, 12, 24, 36), art_keys=(0, 12, 24, 36))
    fk.crop_view(SLUG, (0, 24, 63, 40), range(0, 48, 4), 'face', scale=6, name='crop-macaw.png')
    fk.crop_view(SLUG, (8, 32, 40, 63), range(0, 12, 1), 'face', scale=8, name='crop-falls.png')
    fk.finish(problems, code)
