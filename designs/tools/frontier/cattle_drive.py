"""cattle-drive: Cattle Drive, the second design of Film II: Frontier and Adventure (2027-03-30).

The picture. Open plains at sunset, seen from low down at the herd's flank. The sun sits on
the horizon between distant mesas, a white-gold disc in a wide gold glow, under a big sky
running from deep violet overhead through plum and crimson to fire orange at the skyline.
The mesas stand far off at either side, flat-topped and violet with distance, their rims
catching the light. Across the middle ground a herd of longhorn cattle walks left to right
in a long line, backlit against a band of glowing dust, each animal separate with a gap of
dust before the next: by turns a big steer with its head a little low and a smaller cow
with its head well down, each in clear side view with a deep body, four legs, a hanging
tail and a span of horn wider than its head turned up at the tips, the tips and the backs
rimmed in sun-gold, the hooves lost in the low dust they raise. Beyond them a far rank of
small humped shapes with tiny horns walks along the skyline, pale in the dust, over the
foot of the sun. Golden puffs lift from the hooves and fade. The near rank's
shadows run long across the plain toward us, fanning out from the sun. Between the ranks a
drover rides the far flank, a clean silhouette against the orange sky beside the sun: his
horse in side view, head and ears forward, and he upright in the saddle under a wide hat. In the foreground at the left the chuckwagon trails behind:
a pale canvas bonnet on its hoops, glowing where the sun comes through it, its back
puckered dark, the bed on two spoked wheels with iron tyres, the cook hunched on the seat,
two long-eared mules in tandem ahead of it, the traces between them catching the light. At
the right a second rider, about 14 px tall, walks his horse along the near flank. Clumps of sagebrush stand in the
foreground, silver-green, rimmed gold, each with its own long shadow toward us. Nothing is
from a film: the drive, the drovers and the wagon are the genre's, drawn our own way.

The loop, 48 frames at 200 ms (9.6 s), calm and seamless. Each rank of the herd is a band
that repeats every P_FRONT (32) or P_FAR (24) px and slides right that far a loop, 2/3 and
1/2 px a frame, so the far rank goes slower as it is further off. It is drawn at the two
whole-pixel places either side of where it is and mixed by the fraction (sliding()), so it
glides sub-pixel and wraps with no seam. The near beasts walk in held poses of three frames,
each out of step with the next; the far rank's legs are lost in the dust. The near rank's
shadows slide with it, faster nearer us as perspective spreads them. The leg ends swap from
stride to stride inside a still skirt of dust at the hooves (hoof_skirt()), which keeps
those pixels from blinking. Dust puffs rise from the hooves and fade once per pixel
(checked by fk.veil_problems). The riders bob a row in holds of six frames and their
horses' legs step in holds of six; the mules walk in holds of three; the wagon's six
spokes turn 20 degrees every four frames. The riders and the wagon keep their places in
the frame while the herd streams past them.

The face. The clock and date sit on the plum sky over x 12-52, y 4-24. The mesas top out
at row 30 in the middle; only the tall butte at the left (x 0-9) and the bluff at the
right (x 55-63) rise into the side columns. The sun sits on the horizon below row 31, its
glow kept under row 26; the far rider's hat moves no higher than row 29.

The art version has the same scene under a fuller sky: long soft bands of cloud, plum
above and lit rose to gold beneath the nearer the horizon, and a high pink streak.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frontier_kit as fk  # noqa: E402
from frontier_kit import N, mix, noise, hexof  # noqa: E402

SLUG = 'cattle-drive'
FRAMES = 48
SPEED = 200
META = {"title": "Cattle Drive", "category": "creative",
        "description": "Riders drive a herd of longhorn cattle across the plains at sunset, dust glowing "
                       "in the low sun, the chuckwagon trailing behind. #western #film #pixelart"}

STOPS = fk.SKY_SUNSET
H = 39                  # the horizon
SUN_X, SUN_Y, SUN_R = 32.0, 35.5, 4.0
ELEV = 10.0             # the sun's height for the shadows, degrees (the genre's long shadows)
VIEW = fk.GroundView(H, SUN_X, 64.0, 1.9)
SUN_DIR = fk.sun_dir(180, ELEV)

# ---- colours

HIDE = '#2A1822'          # a backlit beast
SPOT = '#4A302A'          # pale patches, dim in the backlight
HORN = '#3A2428'
HORN_TIP = '#FFE4B0'
RIM_LO, RIM_HI = '#E8743A', '#FFD27E'
DUST = '#FFC27A'
CANVAS = ['#6E5A5A', '#A88E7E', '#D8BC98', '#F6DEB0']   # shade .. sun through it
RIDER = '#1E1418'
SAGE = ['#2E3030', '#4A5046', '#6E7660', '#C8B888']    # shadow, body, lit, rim


def sky_at(x, y):
    """The sky as fk.sky paints it with the sun's glow, so composed pixels match the backdrop."""
    c = fk.sky_colour(STOPS, y)
    d = math.hypot(x - SUN_X, (y - SUN_Y) * 1.3)
    if d < GLOW_R:
        c = mix(c, GLOW_C, 0.75 * (1 - d / GLOW_R) ** 1.6)
    return c


GLOW_R, GLOW_C = 13.0, '#FFD890'


# ---- the land

def ground_colour(x, y):
    """The plain: glare under the sun at the skyline, ochre-rose far off, deepening to a warm
    dusk brown near us, with faint streaks of grass."""
    t = (y - H) / (N - 1 - H)
    far = mix('#D88850', '#B4604A', min(1, abs(x - SUN_X) / 30))
    near = '#8E5A44'
    c = mix(far, near, fk.smoothstep(t * 1.5))
    g = math.exp(-((x - SUN_X) / 13.0) ** 2) * max(0.0, 1 - t * 2.2) ** 2
    c = mix(c, '#FFD890', 0.85 * g)
    s = noise(x // 3, y, 7) - 0.5
    c = mix(c, '#000000' if s < 0 else '#FFE0A0', abs(s) * 0.18 * (0.3 + t))
    return c


def mesas(f):
    """Far mesas at either side, violet with distance, rims lit; a tall butte at the far left
    and a bluff at the right reach into the side columns."""
    def top_at(x):
        tops = []
        if x <= 9:
            tops.append(21 if x <= 6 else 21 + (x - 6) * 2.2)
        if x <= 17:
            tops.append(30 if x <= 12 else 30 + (x - 12) * 1.6)
        if x >= 49:
            tops.append(31 if x >= 52 else 31 + (52 - x) * 1.5)
        if x >= 55:
            tops.append(23 if x >= 57 else 23 + (57 - x) * 2.5)
        if 18 <= x <= 23:
            tops.append(36 if 19 <= x <= 22 else 37)
        return min(tops) if tops else None
    for x in range(N):
        top = top_at(x)
        if top is None:
            continue
        for y in range(int(round(top)), H + 1):
            band = 0.6 if (y - int(round(top))) % 4 == 2 else 0.0
            c = fk.aerial(hexof('fr_adobe', 3.2 - band), STOPS, y, 0.5 + 0.25 * (y - top) / max(1, H - top))
            if y == int(round(top)):
                near_sun = max(0.0, 1 - abs(x - SUN_X) / 30)
                c = mix(c, '#F49446', 0.35 + 0.3 * near_sun)
            f[(x, y)] = c


def sun(f):
    for y in range(int(SUN_Y - SUN_R - 1), H + 1):
        for x in range(int(SUN_X - SUN_R - 1), int(SUN_X + SUN_R + 2)):
            d = math.hypot(x + 0.5 - SUN_X, y + 0.5 - SUN_Y)
            if d < SUN_R - 0.6:
                f[(x, y)] = fk.SUN[0] if d < SUN_R - 1.6 else fk.SUN[1]
            elif d < SUN_R + 0.3:
                f[(x, y)] = mix(f.get((x, y), sky_at(x, y)), fk.SUN[2], 0.75)


def clouds(f):
    """Art only: long soft bands of altostratus lit from below by the sun under the horizon:
    plum bodies, their undersides rose and then gold the nearer the horizon they are; and a
    thin high streak catching the last light."""
    bands = ((-6, 8, 34, 2.2, 0.7), (30, 5, 40, 2.0, 0.65), (6, 14, 30, 1.8, 0.7),
             (40, 12, 30, 2.0, 0.7), (-4, 20, 26, 1.6, 0.65), (46, 19, 24, 1.6, 0.65), (18, 24, 22, 1.2, 0.55))
    for (x0, y0, ln, th, a) in bands:
        lit = min(1.0, max(0.0, (y0 - 4) / 22))
        body = mix('#3E2048', '#8A3450', lit)
        under = mix('#C0506A', '#FFB070', lit)
        for i in range(ln):
            x = x0 + i
            u = (i + 0.5) / ln
            w = math.sin(math.pi * u) ** 0.5
            sag = 0.6 * math.sin(math.pi * u)      # the band's belly hangs a little in the middle
            for y in range(int(y0 - th), int(y0 + 2)):
                if not (0 <= x < N and 0 <= y < N):
                    continue
                d = (y + 0.5 - (y0 + sag)) / (th * w + 0.01)
                if d < -1.0 or d > 0.6:
                    continue
                c = under if d > 0.0 else body
                ww = a * (1 - abs(d) ** 2) * (0.6 + 0.4 * w)
                if ww > 0.05:
                    f[(x, y)] = mix(f.get((x, y), sky_at(x, y)), c, round(ww * 8) / 8)
    for i in range(18):                            # the high streak
        x, y = 22 + i, 2
        f[(x, y)] = mix(f.get((x, y), sky_at(x, y)), '#E0708A', 0.35 * math.sin(math.pi * (i + 0.5) / 18))


def dust_glow(f):
    """The still glow of the herd's dust in the low sun: a band of gold haze over the plain
    behind the herd, strongest under the sun, so the beasts stand dark against it."""
    for y in range(32, 50):
        for x in range(N):
            if (x, y) not in f:
                continue
            a = 0.5 * math.exp(-((y - 42.5) / 3.6) ** 2) * (0.45 + 0.55 * math.exp(-((x - SUN_X) / 18) ** 2))
            if y < H:
                a *= 0.6
            f[(x, y)] = mix(f[(x, y)], '#F8B868', a)


def ground(f):
    for y in range(H + 1, N):
        for x in range(N):
            f[(x, y)] = ground_colour(x, y)


# ---- sprites

def parse(rows):
    return {(i, j): ch for j, row in enumerate(rows) for i, ch in enumerate(row) if ch not in '. '}


# Longhorns in side view facing right, without legs: B hide, S a paler patch, T the tail,
# H horn, h a horn tip. A deep body, the head carried a little low on a short neck, and the
# horns rising from the poll in a span wider than the head, turned up at the tips. Each
# design has its own legs: (top column, hoof column) for the four legs, in two poses (a
# stride and the legs passing) held LEG_HOLD frames.
COW_A = parse([          # a big steer, head a little low
    ".......h.....h",
    ".BBBBB..HHBHH.",
    "TBBBBBBBBBBB..",
    "TBBBBBBBB.BBB.",
    "TBBSSBBB...BB.",
    "T.BBBBBB......",
    "T.............",
])
COW_A_LEGS = [[(2, 1), (3, 4), (6, 5), (7, 8)], [(2, 2), (3, 3), (6, 6), (7, 7)]]
COW_B = parse([          # a smaller cow, head well down
    ".BB.........",
    "TBBBBB.h...h",
    "TBBBBBB.HBH.",
    "TBBBBBBBBB..",
    "T.BBBBBBBBBB",
    "..BBBSB..BBB",
])
COW_B_LEGS = [[(2, 1), (3, 4), (6, 5), (7, 8)], [(2, 2), (3, 3), (6, 6), (7, 7)]]
LEG_HOLD = 3

# The far rank: small humped shapes with tiny horns, pale in the dust, their legs lost in it.
FAR_COW = parse([
    "..BB.....",
    ".BBBB..hh",
    "BBBBBBBB.",
    "BBBBBBBBB",
    ".BBBBBB..",
])
FAR_COW_LOW = parse([
    ".BB......",
    "BBBBBB...",
    "BBBBBBBhh",
    "BBBBBBBBB",
    ".BBBBB.BB",
])

P_FRONT = 32            # the near rank repeats every P_FRONT px and slides that far a loop
P_FAR = 24              # the far rank: slower, as it is further off
# sprite, its legs, leg rows, x in the band, leg phase in frames: a dust gap of 3-4 px between
FRONT = [(COW_A, COW_A_LEGS, 4, 0, 0), (COW_B, COW_B_LEGS, 3, 16, 4)]
FAR = [(FAR_COW, [[]], 1, 1, 0), (FAR_COW_LOW, [[]], 1, 13, 0)]
FRONT_FOOT = 51
FAR_FOOT = 40


def beast_pixels(spr, x0, foot, pose, legs, leg_rows):
    """A beast's pixels {(x, y): kind}, its hooves on row foot."""
    body_bottom = max(j for (i, j), ch in spr.items() if ch == 'B')
    top = foot - leg_rows - body_bottom
    out = {(x0 + i, top + j): ch for (i, j), ch in spr.items()}
    for (a, b) in legs[pose]:
        for (x, y) in fk.line(a, body_bottom + 1, b, body_bottom + leg_rows):
            out[(x0 + x, top + y)] = 'L'
    return out


def rim_colour(x):
    return mix(RIM_LO, RIM_HI, max(0.0, 1 - abs(x - SUN_X) / 24))


def draw_beast(f, px, haze=0.0, wade=None):
    """Lay one beast: hide in silhouette, its back and horns rimmed in the low sun; `haze`
    mixes it toward the glowing dust (the far rank)."""
    for (x, y), ch in px.items():
        if not (0 <= x < N and 0 <= y < N):
            continue
        if ch == 'h':
            c = HORN_TIP if not haze else HORN
        elif ch == 'H':
            c = HORN
        elif ch == 'S':
            c = SPOT
        elif ch in 'BT':
            c = HIDE
            if (x, y - 1) not in px and ch == 'B':
                c = mix(HIDE, rim_colour(x), 0.8)
        else:
            c = HIDE
        if haze:
            h = haze if wade is None else min(0.85, haze + 0.17 * max(0, y - (wade - 4)))
            c = mix(c, FAR_HAZE, h)
        f[(x, y)] = c


FAR_HAZE = '#C8785A'


def rank(f, which, shift, k):
    """One rank of the herd at integer shift, tiled across the panel."""
    if which == 'far':
        members, period, foot, haze = FAR, P_FAR, FAR_FOOT, 0.4
    else:
        members, period, foot, haze = FRONT, P_FRONT, FRONT_FOOT, 0.0
    for (spr, legs, rows, bx, ph) in members:
        pose = ((k + ph) // LEG_HOLD) % len(legs)
        for rep in range(-2, N // period + 2):
            x0 = bx + shift + rep * period
            if -20 < x0 < N:
                draw_beast(f, beast_pixels(spr, x0, foot, pose, legs, rows), haze, foot if which == 'far' else None)


def sliding(f, which, period, k):
    """A rank slid period px a loop, sub-pixel: drawn at the two whole-pixel places either side
    and mixed by the fraction, so it glides smoothly and wraps with no seam."""
    xoff = period * k / FRAMES
    base = int(math.floor(xoff + 1e-9))
    frac = xoff - base
    a = dict(f)
    rank(a, which, base, k)
    if frac < 1e-6:
        return a
    b = dict(f)
    rank(b, which, base + 1, k)
    return {q: (a[q] if a[q] == b.get(q) else mix(a[q], b[q], frac)) for q in a}


def herd_shadow(f, k):
    """The near rank's long shadows on the plain toward us: each beast's span at its hooves,
    spread from the sun's point on the horizon row by row, out to where its back's shadow
    ends; edges by coverage, in quarter steps."""
    xoff = P_FRONT * k / FRAMES
    depth = 0.5
    zf = VIEW.f * VIEW.eye / (FRONT_FOOT + 0.5 - H)
    hm = 8.0 / VIEW.scale(FRONT_FOOT + 0.5)
    z_tip = zf - hm / math.tan(math.radians(ELEV))
    y_tip = H + VIEW.f * VIEW.eye / z_tip if z_tip > 0.2 else N + 5
    spans = []
    for (spr, legs, rows, bx, ph) in FRONT:
        w = max(i for (i, j), ch in spr.items() if ch == 'B') + 1
        for rep in range(-8, N // P_FRONT + 8):
            a = bx + xoff + rep * P_FRONT + 0.5
            spans.append((a, a + w - 1.5))
    for y in range(FRONT_FOOT + 1, N):
        if y > y_tip + 1:
            break
        s = (y + 0.5 - H) / (FRONT_FOOT + 0.5 - H)
        fade = min(1.0, max(0.0, (y_tip + 1 - y) / 3.0))
        for x in range(N):
            cov = 0.0
            for (a, b) in spans:
                L, R = SUN_X + (a - SUN_X) * s, SUN_X + (b - SUN_X) * s
                cov += max(0.0, min(R, x + 1) - max(L, x))
            cov = round(min(1.0, cov) * 4) / 4
            if cov > 0:
                f[(x, y)] = fk.shade(f[(x, y)], round(depth * cov * fade * 10) / 10, SHADOW)


SHADOW = '#2A1838'


# ---- riders, wagon, mules, sage

# Riders on horses in side view, facing right: K the wide-brimmed hat, R the rider sitting
# upright, M the horse, N its neck and head carried forward, E its ears, T its tail. Legs are
# drawn separately: (top column, hoof column) for the four, in two poses. The rider bobs a
# row with the horse's stride.
NEAR_RIDER = parse([     # 14 px tall with its legs
    "....KKK.......",
    "..KKKKKKK.....",
    "....RR....E.E.",
    "...RRRR...NNN.",
    "...RRRR..NNNNN",
    "...RRR..NNN...",
    ".MMMRMMMNN....",
    "TMMMMMMMMN....",
    "TMMMMMMMMM....",
    "T.MMMMMMM.....",
])
NEAR_LEGS = [[(2, 1), (3, 4), (7, 6), (8, 9)], [(2, 2), (3, 3), (7, 8), (8, 7)]]
FAR_RIDER = parse([      # 11 px tall, on the skyline by the sun
    "...KK.......",
    ".KKKKKK.....",
    "...RR...E.E.",
    "..RRR...NNN.",
    "..RRR..NNNNN",
    ".MMRMMNN....",
    "TMMMMMMN....",
    "T.MMMMM.....",
])
FAR_LEGS_HORSE = [[(2, 1), (3, 4), (5, 4), (6, 7)], [(2, 2), (3, 3), (5, 5), (6, 6)]]


def horse_pixels(spr, legs, leg_rows, at, bob, pose):
    """A horse and rider at `at` (top-left), the rider and hat `bob` rows lower, the legs in
    pose `pose` under the body."""
    x0, y0 = at
    px = {(x0 + i, y0 + j + (bob if ch in 'KR' else 0)): ch for (i, j), ch in spr.items()}
    body_bottom = max(j for (i, j), ch in spr.items() if ch == 'M')
    for (a, b) in legs[pose]:
        for (x, y) in fk.line(a, body_bottom + 1, b, body_bottom + leg_rows):
            px[(x0 + x, y0 + y)] = 'M'
    return px


def rider_pixels(at, bob, pose=0):
    return horse_pixels(NEAR_RIDER, NEAR_LEGS, 4, at, bob, pose)


def far_rider_pixels(at, bob, pose=0):
    return horse_pixels(FAR_RIDER, FAR_LEGS_HORSE, 3, at, bob, pose)


def toward_sun(x, y):
    """The neighbour of (x, y) on the side the sun is: its edge there catches the light."""
    return (x - 1, y) if x > SUN_X else (x + 1, y)


def draw_silhouette(f, px, base, rim, rim_to=0.7, rim_on='KRMNE', side=0.0):
    """A backlit silhouette: `base`, its top edges `rim_to` toward the rim light and, given
    `side`, its edges facing the sun that much toward it too."""
    for (x, y), ch in px.items():
        if not (0 <= x < N and 0 <= y < N):
            continue
        c = base
        if ch in rim_on:
            if (x, y - 1) not in px:
                c = mix(base, rim, rim_to)
            elif side and toward_sun(x, y) not in px:
                c = mix(base, rim, side)
        f[(x, y)] = c


WAGON_AT = (1, 47)          # top-left of the bonnet
WHEELS = ((5.0, 59.0, 4.4), (15.0, 60.0, 3.4))


def wagon_still(f):
    """The chuckwagon: a canvas bonnet on hoops, arched, with the sun glowing through it and
    its open back puckered dark; the wagon bed; the cook on the seat; the tongue."""
    x0, y0 = WAGON_AT
    for i in range(16):
        x = x0 + i
        top = y0 + (3 if i == 0 else 1 if i in (1, 2) else 1 if i in (14, 15) else 0)
        for y in range(top, y0 + 8):
            t = (y - y0) / 8
            lit = 3.2 - 2.2 * t - (1.2 if i <= 1 else 0.0) + 0.4 * (i > 6)
            c = CANVAS[max(0, min(3, int(round(lit))))]
            if i in (4, 8, 12):
                c = mix(c, '#5A3E3C', 0.35)      # a hoop
            if y == top:
                c = mix(c, RIM_HI, 0.6)
            f[(x, y)] = c
    for y in range(y0 + 3, y0 + 7):            # the puckered opening at the back
        f[(x0, y)] = '#3A2428'
    for y in range(y0 + 8, y0 + 11):           # the bed
        for x in range(x0, x0 + 17):
            f[(x, y)] = hexof('fr_wood', 3.0 if y == y0 + 8 else 1.4)
    # the cook on the seat, hunched forward, hat
    cook = [(15, 2), (16, 2), (17, 2), (16, 1), (16, 3), (16, 4), (17, 4), (16, 5), (17, 5), (17, 6), (18, 6),
            (18, 7), (19, 7)]
    for (i, j) in cook:
        f[(x0 + i, y0 + j)] = RIDER
    for i in (15, 16, 17):
        f[(x0 + i, y0 + 2)] = mix(RIDER, RIM_HI, 0.55)
    for x in range(x0 + 15, x0 + 19):          # the seat's box
        f[(x, y0 + 8)] = hexof('fr_wood', 2.2)
    for x in range(x0 + 17, x0 + 24):          # the tongue to the team
        f[(x, y0 + 10)] = hexof('fr_wood', 2.0)


def wheel(f, cx, cy, r, pose):
    """A spoked wheel with an iron tyre in one of three poses: its spokes turned 0, 20 or 40
    degrees (six spokes, so the three poses run round smoothly)."""
    tyre, rim_c, spoke_c, hub_c = '#1A1216', hexof('fr_wood', 2.2), mix(hexof('fr_wood', 7.0), RIM_HI, 0.25), '#140E10'
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if r - 0.9 <= d < r + 0.2:
                f[(x, y)] = tyre if y + 0.5 > cy - r * 0.6 else mix(tyre, RIM_LO, 0.35)
            elif r - 1.7 <= d < r - 0.9 and r > 4:
                f[(x, y)] = rim_c
    for s in range(3):
        a = math.radians(pose * 20 + s * 60)
        rr = r - 1.4
        for (x, y) in fk.line(cx - 0.5 - rr * math.cos(a), cy - 0.5 - rr * math.sin(a),
                              cx - 0.5 + rr * math.cos(a), cy - 0.5 + rr * math.sin(a)):
            f[(x, y)] = spoke_c
    f[(int(math.floor(cx)), int(math.floor(cy)))] = hub_c


# A mule in side view facing right: E its long ears, N its head, M body, T tail; legs as
# the horses'. Two in tandem pull the wagon.
MULE = parse([
    "........E.E.",
    "........E.E.",
    "........NNN.",
    ".MMMMMMNNNNN",
    "TMMMMMMMN...",
    "TMMMMMMM....",
    "T.MMMMM.....",
])
MULE_LEGS = [[(2, 1), (3, 4), (6, 5), (7, 8)], [(2, 2), (3, 3), (6, 7), (7, 6)]]


def mule_pixels(x0, foot, pose):
    top = foot - 3 - 6
    return horse_pixels(MULE, MULE_LEGS, 3, (x0, top), 0, pose)


def traces(f):
    """The leather traces from the leader's collar back to the wheeler's, in the sun."""
    (lx, lf), (wx, wf) = MULES
    y = lf - 5
    for x in range(wx + 9, lx + 3):
        f[(x, y)] = mix(hexof('fr_hide', 3.0), RIM_LO, 0.3)


def draw_mule(f, px, base, rim, rim_to):
    draw_silhouette(f, px, base, rim, rim_to, side=rim_to * 0.6)


SAGEBRUSH = [(19, 63, 5, 1), (31, 63, 6, 3), (43, 62, 3, 2), (58, 63, 6, 5)]


def sage_pixels(x0, foot, w, seed):
    rnd = random.Random(seed)
    px = set()
    for i in range(w):
        h = int(round((w / 2.4) * math.sin(math.pi * (i + 0.5) / w) + 0.4 + rnd.random() * 0.9))
        for j in range(max(1, h)):
            px.add((x0 + i, foot - j))
    return px


def sage(f, px):
    """A clump of sagebrush: a rounded twiggy mound, silver-green, its top rimmed in the sun."""
    for (x, y) in px:
        if not (0 <= x < N and 0 <= y < N):
            continue
        c = SAGE[1] if (x * 7 + y * 3) % 5 else SAGE[0]
        if (x, y - 1) not in px:
            c = mix(SAGE[2], RIM_HI, 0.3) if (x + y) % 2 else SAGE[2]
        f[(x, y)] = c
    for (x, y) in px:                          # a few twigs poking up from the top
        if (x, y - 1) not in px and (x * 5 + y) % 3 == 0 and 0 <= y - 1 < N:
            f[(x, y - 1)] = mix(f.get((x, y - 1), SAGE[1]), SAGE[2], 0.6)


def static_shadow(f, pixels, foot_y, depth=0.45):
    """The long shadow of something that stands still (the wagon, a mule, the near rider, a
    clump of sage), cast toward us from the sun on the horizon (fk.cast_shadow)."""
    sh = fk.cast_shadow(VIEW, pixels, foot_y, SUN_DIR, sub=3, clip=lambda x, y: y > foot_y - 1)
    fk.lay_shadow(f, sh, depth=depth, tint=SHADOW)


# ---- the composition

NEAR_RIDER_AT = (47, 49)
FAR_RIDER_AT = (37, 30)
MULES = ((33, 61), (20, 61))      # the leader, then the wheeler: (x, hooves row)


def compose_still(art):
    f = {}
    for y in range(0, H + 1):
        for x in range(N):
            f[(x, y)] = sky_at(x, y)
    if art:
        clouds(f)
    sun(f)
    mesas(f)
    ground(f)
    dust_glow(f)
    x0, y0 = WAGON_AT
    wpx = {(x0 + i, y0 + j) for i in range(0, 17) for j in range(0, 12)}
    static_shadow(f, wpx, 62, 0.4)
    for (mx, mf) in MULES:
        static_shadow(f, set(mule_pixels(mx, mf, 0)), mf, 0.4)
    rp = set(rider_pixels(NEAR_RIDER_AT, 0, 0))
    static_shadow(f, rp, NEAR_RIDER_AT[1] + 13, 0.45)
    for (x, ft, w, seed) in SAGEBRUSH:
        static_shadow(f, sage_pixels(x, ft, w, seed), ft, 0.35)
    return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N}


SKIRT = ((FRONT_FOOT - 2, 0.6), (FRONT_FOOT - 1, 0.95), (FRONT_FOOT, 0.95))


def hoof_skirt(f, k):
    """The dust the near rank wades in: still, low and thick over its hooves, so the leg ends
    are lost in it as they swap from stride to stride. It takes the plain's colour there, lit
    gold near the sun, over the herd's shadows as they leave the hooves."""
    for (y, a) in SKIRT:
        for x in range(N):
            if (x, y) in f:
                g = mix(ground_colour(x, y), DUST, 0.3 * math.exp(-((x - SUN_X) / 16) ** 2) + 0.12)
                f[(x, y)] = mix(f[(x, y)], g, a)


def hoof_dust(n, count=8, life=18):
    """Dust kicked up at the hooves: `count` puffs spread along the herd's feet, born at times
    shuffled so neighbours are far apart in time (fk.dust spreads its starts in order along
    x, so its neighbours overlap), each rising slowly and thinning."""
    out = []
    for j in range(count):
        x = 3.5 + j * N / count + (1.5 if j % 2 else 0.0)
        y = (FAR_FOOT + 1 if j % 2 else FRONT_FOOT) - 0.5
        start = (j * 3 % count) * n // count
        out.append(fk.puff(start, x, y, life, 2.4, 1.3, vx=-0.05, vy=-0.1, grow=0.05, peak=0.3, colour=DUST))
    return out


def cycle(n, poses, hold, offset=0):
    """Poses in turn, each held `hold` frames, round a loop of n (fk.held, repeated)."""
    reps = n // (len(poses) * hold)
    return fk.held(n, list(poses) * reps, hold, offset=offset, speed_ms=SPEED)


def paint(v):
    n = v.n
    still = compose_still(v.art)
    fk.sky(v, STOPS, glow_at=(SUN_X, SUN_Y, GLOW_R, GLOW_C))
    bob = cycle(n, [0, 1], 6, 4)
    bob_far = cycle(n, [0, 1], 6, 3)
    horse = cycle(n, [0, 1], 6, 1)
    horse_far = cycle(n, [0, 1], 6, 5)
    mule_pose = cycle(n, [0, 1], 3, 2)
    wheel_pose = cycle(n, [0, 1, 2], 4, 3)

    dust_v = fk.veil_frames(hoof_dust(n), n, levels=5, keep=lambda x, y: y > 30)
    bad = fk.veil_problems(dust_v, n)
    if bad:
        raise ValueError(f"{'art' if v.art else 'face'}: dust breaks the veil rule: {bad[:4]}")

    frames = []
    for k in range(n):
        f = dict(still)
        f = sliding(f, 'far', P_FAR, k)
        draw_silhouette(f, far_rider_pixels(FAR_RIDER_AT, bob_far[k], horse_far[k]), '#2E1A20', RIM_HI, 0.7)
        herd_shadow(f, k)
        f = sliding(f, 'front', P_FRONT, k)
        hoof_skirt(f, k)
        f = fk.lay_veil(f, dust_v[k])
        for (x, ft, w, seed) in SAGEBRUSH:
            sage(f, sage_pixels(x, ft, w, seed))
        wagon_still(f)
        for (cx, cy, r) in WHEELS:
            wheel(f, cx, cy, r, wheel_pose[k])
        traces(f)
        draw_mule(f, mule_pixels(MULES[0][0], MULES[0][1], 1 - mule_pose[k]), '#26171C', RIM_HI, 0.6)
        draw_mule(f, mule_pixels(MULES[1][0], MULES[1][1], mule_pose[k]), '#22151A', RIM_HI, 0.6)
        draw_silhouette(f, rider_pixels(NEAR_RIDER_AT, bob[k], horse[k]), RIDER, RIM_HI, 0.75, side=0.45)
        frames.append({p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    fk.press(v, frames, 'drive', role='anim')


if __name__ == '__main__':
    _, problems, code = fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    fk.review(SLUG, face_keys=(0, 12, 24, 36), art_keys=(0, 12, 24, 36))
    fk.crop_view(SLUG, (0, 28, 63, 53), (0, 3, 6, 9), 'face', scale=8, name='crop-herd.png')
    fk.crop_view(SLUG, (0, 46, 36, 63), (3, 7, 11), 'face', scale=10, name='crop-wagon.png')
    fk.crop_view(SLUG, (44, 44, 63, 63), (0, 6, 12, 18), 'face', scale=10, name='crop-rider.png')
    fk.finish(problems, code)
