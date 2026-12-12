"""@dachshund: a smooth black-and-tan dachshund peers out from under a cream
knitted blanket with rust stripes, against a soft sage backdrop. The blanket
is draped over its head and back like a hood, its edge resting on the brow;
only the face, the long ears hanging out under the hood's edge and the two
tan front paws show, the paws over the blanket's rolled front edge and the
long muzzle resting between them. Glossy black coat, tan brow spots and
muzzle sides, bright brown eyes and a shiny black nose.

It glances to one side and back, one ear shifts under the blanket, its nose
twitches twice, and it blinks slowly.

The ear's shift turns the ear as a whole drawing (`turned`), so its shine
moves with it; the eyes and nose are drawn by hand on top."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portrait_kit as pk  # noqa: E402
from lib import layer_masks  # noqa: E402  (the landscape kit's, on the path portrait_kit sets)
from portrait_kit import (N, Fur, Iris, View, dome, smax, bump, ellipse_r, normals, lambert,  # noqa: E402
                          gloss, strands, eye, rim_light, keyed)

SLUG = 'dachshund'
TEXT = ('#FFF6E6', '#F6D9A2')
META = {"title": "Dachshund", "category": "nature",
        "description": "A black and tan dachshund peeks out from under a cosy knitted blanket, "
                       "long ears and front paws poking out. #dog #dachshund #pixelart"}

FRAMES = 20
SPEED_MS = 200

# ---------------------------------------------------------------- colours

# Glossy black: the dark steps carry the mass, the cool grey ones the shine
# the key light puts on the smooth coat.
BLACK = Fur(['#0C0A0E', '#16131A', '#211D27', '#2E2936', '#3F3A4A', '#5A5668', '#827F94'],
            rim='#B88A62', cuts=[0.18, 0.28, 0.40, 0.54, 0.68, 0.82])
# Tan points: brow spots, the muzzle's sides, the front paws.
TAN = Fur(['#3E1E0E', '#5E3016', '#80441C', '#A45A26', '#C27434', '#D89048', '#E8AC68'],
          rim='#F6CC94')
# The blanket: cream knit, and its rust stripes, in the same light.
CREAM = Fur(['#5C4232', '#7C5E48', '#9E7E62', '#BC9C7C', '#D4B796', '#E6CFB0', '#F3E4CA', '#FBF2E2'],
            rim='#FFF8EC')
RUST = Fur(['#3A150C', '#561E10', '#742A16', '#94381C', '#AE4824', '#C45C30', '#D6743E'], rim='#E89458')
INSIDE = '#1E120C'  # the shadow under the hood
BROWN = Iris(top='#2A140A', mid='#6A3A1C', low='#A0602C', pupil='#050404', rim='#060508', lower='#3A241A',
             glint='#FFFFFF')
FURS = {'black': BLACK, 'tan': TAN, 'cream': CREAM, 'rust': RUST}

FACE = View(32, 40.6, 1.0)
ART = View(32, 24.0, 1.50, art=True)

# ---------------------------------------------------------------- shapes (model units, eyes at y 0)

EYE_X = 5.4
NOSE_Y = 15.0
HOOD_TOP = -13.5


def taper(X, Y, y0, k):
    """X widened below y0 by k per unit, so a dome drawn in it narrows downward."""
    return X / np.clip(1 - k * np.clip(Y - y0, 0, None), 0.25, 1)


def head_h(X, Y):
    """A domed skull under the hood, the cheeks, and the long muzzle running
    down to the nose, the head lowered so its length shows."""
    skull = dome(X, Y, 0, -3.0, 11.0, 9.0, 10)
    cheeks = dome(X, Y, 0, 2.0, 10.0, 6.5, 8)
    muzzle = dome(taper(X, Y, 3.0, 0.026), Y, 0, 9.4, 6.4, 8.4, 12)
    h = smax(smax(skull, cheeks, 3), muzzle, 3)
    brows = np.maximum(dome(X, Y, -4.8, -2.6, 2.6, 1.6, 0.8), dome(X, Y, 4.8, -2.6, 2.6, 1.6, 0.8))
    h = bump(h, brows)
    stop = dome(X, Y, 0, -0.5, 1.4, 3.0, 1.0)
    return np.where(h > 0, h - np.clip(stop, 0, None), h)


def tan_head(X, Y):
    """The tan points on the head: a spot over each eye, and the muzzle's
    sides below the eyes, the black bridge narrowing down to the nose."""
    j = strands(math.pi / 2, 2.0, 21) * 0.7
    spots = (ellipse_r(X + j * 0.4, Y, -4.9, -2.9, 1.7, 1.15) < 1) | (ellipse_r(X + j * 0.4, Y, 4.9, -2.9, 1.7, 1.15) < 1)
    bridge = 2.5 - 0.11 * (Y - 4.0)
    bridge = np.where(Y > NOSE_Y - 2.6, -1.0, bridge)  # tan wraps round the nose
    sides = (Y + j > 4.0) & (np.abs(X) + j > bridge) & (np.abs(X) < 7.6 - 0.1 * np.clip(Y - 4, 0, None))
    chin = (Y + j * 0.5 > NOSE_Y + 1.6) & (np.abs(X) < 5)
    return spots | sides | chin


# the blanket: an arch over the head flaring out down the sides, with the
# face's opening cut in it, and a rolled front edge across the bottom

OPEN_TOP = -6.4   # where the hood's edge rests on the brow
OPEN_CY, OPEN_RX = 6.0, 14.6
FOLD_Y = 18.6


HOOD_TILT = 0.07  # the hood sits a little askew, lower over the viewer's right brow


def hood_outer(X, Y):
    # a rumpled outline: soft lumps where the knit folds over the crown
    a = np.arctan2(Y - 4.0, X)
    lumps = 0.025 * np.sin(5.0 * a + 0.8) + 0.015 * np.sin(9.0 * a)
    return (ellipse_r(X, Y, 0.8, 4.0, 27.0, 4.0 - HOOD_TOP, -0.04) < 1 + lumps) | ((Y > 4.0) & (np.abs(X) < 27.0 + 0.4 * (Y - 4.0)))


def open_dist(X, Y):
    """Roughly how far a point is outside the face's opening (negative inside)."""
    X, Y = pk.rotate(X, Y, 0.0, OPEN_CY, -HOOD_TILT)
    arch = (ellipse_r(X, Y, 0, OPEN_CY, OPEN_RX, OPEN_CY - OPEN_TOP) - 1) * 13.5
    side = np.abs(X) - (OPEN_RX + 0.2 * (Y - OPEN_CY))
    return np.where(Y > OPEN_CY, side, arch)


def fold_top(X):
    return FOLD_Y + 0.6 * np.cos(X / 4.2)


def blanket_h(X, Y):
    """The blanket's surface: a broad dome over the head, soft folds falling
    down the sides, and the rolled cuff along the opening."""
    base = dome(X, Y, 0, 2.0, 30.0, 22.0, 10)
    side = np.clip((np.abs(X) - 15) / 6, 0, 1) * np.clip((Y + 6) / 10, 0, 1)
    folds = 1.6 * side * np.cos((np.abs(X) - 0.25 * Y) / 2.6)
    d = open_dist(X, Y)
    cuff = 1.8 * np.exp(-((d - 1.6) / 1.4) ** 2)
    return base + folds + cuff


# ---------------------------------------------------------------- shading

def coat(nx, ny, nz):
    """Smooth glossy black: some diffuse for the mass, a strong shine."""
    return 0.08 + 0.34 * lambert(nx, ny, nz) + 0.62 * gloss(nx, ny, nz, 9.0)


def darken(cv, mask, steps):
    """Move the coat under mask `steps` down its ramp (a crease, a shadow)."""
    for name, fur in FURS.items():
        for (y, x) in zip(*np.nonzero(mask & (cv.coat == name))):
            b = cv.band[y, x] if cv.band[y, x] >= 0 else 3
            cv.band[y, x] = max(0, b - steps)
            cv.col[y, x] = fur.colour(cv.band[y, x])


def turn_index(ang, px, py):
    c, sn = math.cos(ang), math.sin(ang)
    x, y = pk.PIX
    dx, dy = x + 0.5 - px, y + 0.5 - py
    sx = np.floor(px + c * dx + sn * dy).astype(int)
    sy = np.floor(py - sn * dx + c * dy).astype(int)
    ok = (sx >= 0) & (sx < N) & (sy >= 0) & (sy < N)
    return np.clip(sx, 0, N - 1), np.clip(sy, 0, N - 1), ok


def turned(other, ang, px, py):
    """(from corgi.py) A copy of canvas `other` turned by ang radians
    (clockwise on the panel) about pixel point (px, py)."""
    out = pk.Canvas(other.under)
    sx, sy, ok = turn_index(ang, px, py)
    on = ok & other.on[sy, sx]
    out.on = on
    out.col[on] = other.col[sy, sx][on]
    out.coat[on] = other.coat[sy, sx][on]
    out.band[on] = other.band[sy, sx][on]
    return out


def lid(x, y, fur):
    """An eyelid: one even step of the black coat, lit a little for its
    curve, so the shut eye reads as a smooth lid and not as stripes."""
    return None if fur is None else BLACK.ramp[3]


# ---------------------------------------------------------------- hand-drawn parts

# eyes: bright brown almonds, a catchlight at the pupil's upper left. The
# `L` versions glance toward the viewer's left.
EYE_ART = [".rrrr.",
           "rtgptr",
           "rmpphr",
           "rlpplr",
           ".wwww."]
EYE_ART_L = [".rrrr.",
             "rgpttr",
             "rpphmr",
             "rppllr",
             ".wwww."]
EYE_FACE = [".rrr.",
            "rgppr",
            "rlplr",
            ".www."]
EYE_FACE_L = [".rrr.",
              "rgpmr",
              "rpplr",
              ".www."]

# the nose: a the top edge in the key light, b its upper face, h the shine,
# c its lower face, o the nostrils
NOSE_KEYS = {'a': '#3A3640', 'b': '#1E1B22', 'h': '#E2DEE8', 'c': '#0C0B0E', 'o': '#000000'}
NOSE_ART = [".aaaaa.",
            "ahbbbba",
            "cocccoc",
            ".ccccc."]
NOSE_FACE = [".aaa.",
             "ahbba",
             ".oco."]
# a twitch: the nose lifts a pixel and its top wrinkles back
NOSE_ART_UP = [".aaaaa.",
               "ahhbbba",
               "cocccoc",
               ".ccccc."]

# the toes: dark lines between three toes at the paw's front
TOE = '#4A2412'


# ---------------------------------------------------------------- timing

# 20 frames at 200 ms (4 s). It glances to the viewer's left (frames 2-5),
# its right ear (the viewer's) shifts out under the blanket (7-9), its nose
# twitches twice (11-12, 15-16), and it blinks (17-18). Each pose is held at
# least two frames, so no pixel goes on, off and on again in under half a
# second (loop_checks and flicker.py measure it).
GAZE = {0: 0, 2: 1, 6: 0}
EAR = {0: 0.0, 7: 1.0, 10: 0.0}
NOSE = {0: 0, 11: 1, 13: 0, 15: 1, 17: 0}
BLINK = {0: 1.0, 17: 0.0, 19: 1.0}
EAR_ANG = 0.16  # radians the ear swings out
EAR_ROOT = (9.6, -5.0)


# ---------------------------------------------------------------- the frame

def draw_ear(view, X, Y, side):
    """One long ear on its own canvas: a soft flap hanging from under the
    hood beside the cheek, rounded at its tip, its inner edge in shadow."""
    ec = pk.Canvas()
    xs = side * X
    # the flap: widest a little below its root, rounding off at the tip
    cx = 11.0 + 0.12 * (Y + 5)
    half = 3.5 * np.sqrt(np.clip(1 - ((Y - 6.0) / 9.6) ** 2, 0, None)) * (0.8 + 0.2 * np.clip((Y + 5) / 10, 0, 1))
    m = (np.abs(xs - cx) < half) & (Y > -6) & (Y < 15.5)
    u = (xs - cx) / np.maximum(half, 0.5)  # -1 inner edge .. 1 outer edge
    nx = side * u * 0.8
    nz = np.sqrt(np.clip(1 - 0.64 * u * u, 0.05, None))
    ny = np.full(X.shape, -0.15)
    v = coat(nx, ny, nz) - 0.14 - 0.10 * (u < -0.5) - 0.06 * (side > 0)
    ec.fill(m, BLACK, v, 'black', strands(math.pi / 2, 3, 30 + side) * 0.08)
    return ec


def draw(cv, view, k):
    """Frame k of the dachshund on cv."""
    X, Y = view.model()
    s = view.s
    outer = hood_outer(X, Y)
    d = open_dist(X, Y)
    opening = d < 0

    # the shadow inside the hood, behind the dog
    sh = outer & opening & (Y < FOLD_Y + 2)
    cv.col[sh] = pk.rgb(INSIDE)
    cv.on |= sh
    cv.coat[sh] = 'inside'

    # chest, low behind the muzzle
    chest = (ellipse_r(X, Y, 0, 19.0, 9.0, 4.0) < 1) & opening
    nx, ny, nz = normals(lambda x, y: dome(x, y, 0, 17.0, 10.0, 7.0, 6), X, Y)
    cv.fill(chest, BLACK, coat(nx, ny, nz) - 0.12, 'black')

    # head
    hm = head_h(X, Y) > 0
    nx, ny, nz = normals(head_h, X, Y)
    v = coat(nx, ny, nz)
    th = tan_head(X, Y)
    jit = strands(np.arctan2(Y - NOSE_Y, X), 3.0, 3) * 0.06
    cv.fill(hm & ~th, BLACK, v, 'black', jit)
    tv = 0.22 + 0.80 * lambert(nx, ny, nz, ambient=0.1, wrap=0.3)
    cv.fill(hm & th, TAN, tv - 0.12 * np.clip((Y - 9) / 5, 0, 1), 'tan', jit)

    # ears, over the cheeks; the right one swings out under the hood
    swing = keyed(k, EAR)
    for side in (-1, 1):
        ec = draw_ear(view, X, Y, side)
        if side > 0 and swing:
            px, py = view.cx + EAR_ROOT[0] * s, view.cy + EAR_ROOT[1] * s
            ec = turned(ec, -EAR_ANG * swing, px, py)
        cv.paste(ec)

    # the blanket over all of it, and its rolled front edge
    bm = outer & ~opening
    nx, ny, nz = normals(blanket_h, X, Y)
    bv = 0.06 + 0.98 * lambert(nx, ny, nz, ambient=0.12, wrap=0.3)
    bv -= 0.22 * np.clip((-d + 0.0) / 1.2 + 1, 0, 1) * (d < 1.0)  # the edge turning under
    xpix, ypix = pk.PIX
    rib = np.where(xpix % 2 == 0, 0.05, -0.05) + np.where((ypix + xpix // 2) % 2 == 0, 0.015, -0.015)
    # the cuff along the opening in rust, and the blanket's own stripes
    # running across it, curving down over the head as it drapes
    q = (Y + 0.020 * X * X - HOOD_TOP) % 9.0
    stripe = ((d > 0.6) & (d < 2.4)) | ((d > 3.4) & (((q > 2.0) & (q < 3.8)) | ((q > 5.0) & (q < 5.9))))
    cv.fill(bm & ~stripe, CREAM, bv, 'cream', rib)
    cv.fill(bm & stripe, RUST, bv, 'rust', rib * 0.8)

    # the front roll: a cylinder of blanket across the bottom
    ft = fold_top(X)
    roll = Y > ft
    rv = 0.95 - 0.09 * (Y - ft) - 0.05 * np.clip((X + 10) / 20, 0, 1)
    band = ((Y - ft) > 2.4) & ((Y - ft) < 3.6)
    cv.fill(roll & ~band, CREAM, rv, 'cream', rib)
    cv.fill(roll & band, RUST, rv, 'rust', rib * 0.8)

    # the hood's shadow on the face just under its edge, and on the dog
    # under the cuff's sides
    under = np.roll(bm, 1, axis=0) & ~bm & cv.on & (cv.coat != 'inside')
    darken(cv, under, 1)

    # front paws over the roll, the muzzle between them
    for side in (-1, 1):
        pcx, pcy = side * 6.8, FOLD_Y + 0.8
        f = lambda x, y, c=pcx, cy=pcy: dome(x, y, c, cy, 3.8, 2.7, 3.5)  # noqa: E731
        pm = (f(X, Y) > 0)
        nx, ny, nz = normals(f, X, Y)
        cv.fill(pm, TAN, 0.15 + 0.85 * lambert(nx, ny, nz, ambient=0.1, wrap=0.3), 'tan')
        # the paw's shadow on the roll below it
        sh = (ellipse_r(X, Y, pcx + 0.6, pcy + 2.4, 3.8, 1.2) < 1) & ~pm
        darken(cv, sh, 2)
        # two toe lines at the front of the paw
        for t in (-1, 1):
            x0, y0 = view.px(pcx + t * 1.25, pcy + 1.0)
            cv.put(x0, y0, TOE)
            if view.art:
                cv.put(x0, y0 + 1, TOE)

    # the muzzle's tip lies over the paws: redraw the head's lower part
    tip = hm & (Y > 10.5)
    nx, ny, nz = normals(head_h, X, Y)
    v = coat(nx, ny, nz)
    cv.fill(tip & ~th, BLACK, v, 'black')
    cv.fill(tip & th, TAN, tv - 0.12 * np.clip((Y - 9) / 5, 0, 1), 'tan')
    # a soft shadow where the chin meets the paws
    chin = np.roll(tip, 1, axis=0) & ~tip & cv.on
    darken(cv, chin, 2)

    pk.fill_holes(cv, INSIDE, 'inside')
    rim_light(cv, {'black': BLACK, 'cream': CREAM, 'rust': RUST, 'tan': TAN}, strength=0.5, reach=0.3,
              also=(cv.coat != 'inside'))

    draw_nose(cv, view, keyed(k, NOSE))

    pat = (EYE_ART_L if view.art else EYE_FACE_L) if keyed(k, GAZE) else (EYE_ART if view.art else EYE_FACE)
    w, h = len(pat[0]), len(pat)
    for side in (-1, 1):
        ex, ey = view.px(side * EYE_X, 0.0)
        eye(cv, ex - w // 2, ey - h // 2, BROWN, pat, open_=keyed(k, BLINK), lid=lid, closed_curve=0)


def draw_nose(cv, view, up):
    """The shiny black nose at the muzzle's tip; a twitch lifts it a pixel
    and leaves the black bridge where it was."""
    rows = NOSE_ART if view.art else NOSE_FACE
    x0, y0 = view.px(0, NOSE_Y)
    x0, y0 = x0 - len(rows[0]) // 2, y0 - len(rows) // 2
    if up:
        # the skin under the nose shows where it lifted from
        for xx, c in enumerate(rows[-1]):
            if c != '.':
                cv.put(x0 + xx, y0 + len(rows) - 1, BLACK.ramp[1])
        y0 -= 1
    pk.stamp(cv, x0, y0, rows, NOSE_KEYS, 'nose')


# ---------------------------------------------------------------- backdrop

def backdrop(centre, top=None):
    return pk.studio('#1A2018', '#4E5C46', '#8E9C7C', centre, 30, top=top)


BACK_FACE = backdrop((30, 46), top='#1C2219')
BACK_ART = backdrop((30, 26))
BACKGROUND = '#1A2018'


# ---------------------------------------------------------------- loop checks

# swings(), shortest_cycle() and loop_checks() come from corgi.py.

MAX_HZ = 2.0
TOP_ROW = 26  # the highest row the face's dog and blanket may reach


def swings(series, delta):
    """How many times a looping series rises and falls by at least delta."""
    i0 = min(range(len(series)), key=lambda i: series[i])
    seq = series[i0:] + series[:i0] + [series[i0]]
    count, rising, ref = 0, True, seq[0]
    for v in seq[1:]:
        if rising:
            if v > ref:
                ref = v
            elif ref - v >= delta:
                count, rising, ref = count + 1, False, v
        else:
            if v < ref:
                ref = v
            elif v - ref >= delta:
                rising, ref = True, v
    return count


def shortest_cycle(lum, dt, delta):
    """The shortest time, at any pixel, from one change in its brightness
    (by delta or more) to the next change the same way with one the other
    way between. Returns it in seconds and the pixel."""
    n = len(lum)
    best, at = float('inf'), None
    steps = np.array([lum[(k + 1) % n] - lum[k] for k in range(n)])
    for y in range(N):
        for x in range(N):
            turns = []
            for k in range(n):
                d = steps[k, y, x]
                if abs(d) >= delta and (not turns or turns[-1][1] != np.sign(d)):
                    turns.append((k, np.sign(d)))
            if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
                turns = turns[1:]
            if len(turns) < 3:
                continue
            ks = [k for k, _ in turns] + [k + n for k, _ in turns]
            for i in range(len(turns)):
                if (ks[i + 2] - ks[i]) * dt < best:
                    best, at = (ks[i + 2] - ks[i]) * dt, (x, y)
    return best, at


def loop_checks(slug=SLUG, delta=12):
    """For the built face and art version: pixels changed per step (the last
    is the seam), the fastest any pixel brightens and dims against MAX_HZ,
    the biggest one-step change of the panel's mean brightness, the face's
    top row, and the colours used. Returns the problems found."""
    problems = []
    for name, path in (('face', os.path.join(pk.DESIGNS, slug, 'scene.json')),
                       ('art', os.path.join(pk.DESIGNS, slug, 'art', 'scene.json'))):
        with open(path) as f:
            sc = json.load(f)
        fr = pk.render_frames(dict(sc, device_text=[]))
        n = len(fr)
        diffs = [int(np.any(fr[(i + 1) % n] != fr[i], axis=2).sum()) for i in range(n)]
        print(f'{name} step diffs: ' + ' '.join(str(d) for d in diffs[:-1]) + f' | seam {diffs[-1]}')
        if diffs[-1] > max(diffs[:-1]):
            problems.append(f'{name}: the seam jumps ({diffs[-1]} pixels)')
        lum = [0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in fr]
        means = [float(lv.mean()) for lv in lum]
        jump = max(abs(means[(i + 1) % n] - means[i]) for i in range(n))
        print(f'{name} biggest one-step change of the mean brightness: {jump:.2f} of 255')
        if jump > 8:
            problems.append(f'{name}: the panel flashes ({jump:.1f})')
        secs = n * sc['speed_ms'] / 1000.0
        best, at = 0, None
        for y in range(N):
            for x in range(N):
                ser = [float(lv[y, x]) for lv in lum]
                if max(ser) - min(ser) < delta:
                    continue
                c = swings(ser, delta)
                if c > best:
                    best, at = c, (x, y)
        hz = best / secs
        print(f'{name} fastest blink: {hz:.2f} Hz at {at}' + ('' if hz <= MAX_HZ else f'  OVER {MAX_HZ} Hz'))
        if hz > MAX_HZ:
            problems.append(f'{name}: a pixel blinks at {hz:.2f} Hz')
        span, at = shortest_cycle(lum, sc['speed_ms'] / 1000.0, delta)
        if span == float('inf'):
            print(f'{name} fastest single on-off: none')
        else:
            print(f'{name} fastest single on-off: {1 / span:.2f} Hz ({span:.2f} s) at {at}'
                  + ('' if 1 / span <= MAX_HZ else f'  OVER {MAX_HZ} Hz'))
            if 1 / span > MAX_HZ:
                problems.append(f'{name}: a pixel goes on, off and on again in {span:.2f} s')
        if name == 'face':
            top = min(int(np.nonzero(m.any(axis=1))[0].min()) for m in layer_masks(sc, 1))
            print(f'face top of the dog: row {top} (at most {TOP_ROW} allowed above)')
            if top < TOP_ROW:
                problems.append(f'face: the dog reaches row {top}, above row {TOP_ROW}')
        per_layer = [len(layer.get('legend', {})) for layer in sc['layers']]
        shown = len({tuple(c) for f in fr for c in f.reshape(-1, 3)})
        print(f'{name} colours: layers {per_layer}, on the panel {shown}')
    print('loop checks:', problems or 'clean')
    return problems


# The key moments: rest, the glance, the ear out, the nose up, the blink.
KEY = (0, 3, 8, 12, 17)
KEY_NAMES = ('rest', 'glance', 'ear shifts', 'nose twitch', 'blink')


def zooms(slug=SLUG, scale=8):
    """The key moments of the built face and art version at `scale`, and the
    face's dog at 12x, as `pixoo preview` renders them: <slug>/zoom.png,
    <slug>/zoom-art.png and <slug>/zoom-face-12x.png."""
    from PIL import Image, ImageDraw
    outs = []
    for path, out in ((os.path.join(pk.DESIGNS, slug, 'scene.json'), os.path.join(pk.DESIGNS, slug, 'zoom.png')),
                      (os.path.join(pk.DESIGNS, slug, 'art', 'scene.json'),
                       os.path.join(pk.DESIGNS, slug, 'zoom-art.png'))):
        with open(path) as f:
            fr = pk.render_frames(json.load(f))
        S, G, L = N * scale, 8, 16
        sheet = Image.new('RGB', (len(KEY) * (S + G) - G, S + L), (22, 22, 24))
        dr = ImageDraw.Draw(sheet)
        for i, (k, label) in enumerate(zip(KEY, KEY_NAMES)):
            x = i * (S + G)
            dr.text((x + 2, 2), f'frame {k}: {label}', fill=(220, 220, 220))
            sheet.paste(Image.fromarray(fr[k]).resize((S, S), Image.NEAREST), (x, L))
        sheet.save(out)
        outs.append(out)
    with open(os.path.join(pk.DESIGNS, slug, 'scene.json')) as f:
        fr = pk.render_frames(json.load(f))
    im = Image.fromarray(fr[0]).crop((8, 24, 56, 64))
    out = os.path.join(pk.DESIGNS, slug, 'zoom-face-12x.png')
    im.resize((im.width * 12, im.height * 12), Image.NEAREST).save(out)
    outs.append(out)
    print('zooms:', *outs)
    return outs


def smalls(slug=SLUG, frame=0):
    """The face and the art version at 1x and 2x: <slug>/small.png."""
    from PIL import Image
    tiles = []
    for path in (os.path.join(pk.DESIGNS, slug, 'scene.json'), os.path.join(pk.DESIGNS, slug, 'art', 'scene.json')):
        with open(path) as f:
            tiles.append(Image.fromarray(pk.render_frames(json.load(f))[frame]))
    G = 8
    sheet = Image.new('RGB', (5 * N + 2 * G, 2 * N), (22, 22, 24))
    for i, im in enumerate(tiles):
        sheet.paste(im, (0, i * N))
        sheet.paste(im.resize((2 * N, 2 * N), Image.NEAREST), (N + G + i * (2 * N + G), 0))
    out = os.path.join(pk.DESIGNS, slug, 'small.png')
    sheet.save(out)
    print('1x and 2x:', out)
    return out


# ---------------------------------------------------------------- command line

def main():
    """With no argument, build the design, run every check and write the key
    moments' zooms beside the previews; `quick [frame...]` draws frames at
    8x and `zoom [frame...]` the dog at 12x, to the scratch folder, without
    building."""
    what = sys.argv[1] if len(sys.argv) > 1 else 'build'
    d = pk.scratch_dir('portraits')
    if what in ('quick', 'zoom'):
        frames = [int(a) for a in sys.argv[2:]] or list(KEY)
        for name, view, back, crop in (('face', FACE, BACK_FACE, (0, 24, 64, 64)),
                                       ('art', ART, BACK_ART, (0, 0, 64, 64))):
            print(pk.quick(draw, view, back, n=FRAMES, frames=frames, scale=8 if what == 'quick' else 12,
                           crop=crop if what == 'zoom' else None,
                           path=os.path.join(d, f'{SLUG}-{name}{"-zoom" if what == "zoom" else ""}.png')))
    elif what == 'build':
        pk.build(SLUG, draw, FACE, ART, BACK_FACE, BACK_ART, TEXT, META, frames=FRAMES, speed_ms=SPEED_MS,
                 background=BACKGROUND)
        loop_checks()
        zooms()
        smalls()
    else:
        sys.exit(f'usage: {os.path.basename(sys.argv[0])} [build | quick [frame...] | zoom [frame...]]  '
                 '(build is the default)')


if __name__ == '__main__':
    main()
