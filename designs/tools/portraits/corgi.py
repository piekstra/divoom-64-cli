"""@corgi: a red-sable Pembroke Welsh Corgi, head and shoulders, in a warm
studio portrait against a dusty slate-blue backdrop. A fox-like wedge of a
head, big upright triangular ears with pale inner fur, rich red-gold cheeks
and crown with darker sable tipping, a narrow white blaze up between the
eyes widening into a white muzzle, chin and chest ruff, warm brown eyes
with catchlights, a black nose and a closed, gentle smile. It sits low in
the frame, a little back from the viewer, so its white ruff and chest show
below the chin. Its chin is raised a touch and it looks up toward the
viewer. Its left ear flicks out
and back; it cocks its head a touch and glances up; then it blinks.

The ear's flick and the head's tilt turn the drawn part as a whole
(`turned`), so the fur turns with it rather than being redrawn and
swimming; the eyes, nose and mouth are drawn upright after it, where the
tilt has carried them (`head_px`)."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portrait_kit as pk  # noqa: E402
from lib import layer_masks  # noqa: E402  (the landscape kit's, on the path portrait_kit sets)
from portrait_kit import (N, Fur, Iris, View, dome, smax, bump, ellipse_r, tri_sdf, normals, lambert,  # noqa: E402
                          gloss, locks, strands, eye, rim_light, keyed)

SLUG = 'corgi'
TEXT = ('#FFF6EC', '#FFD3A4')
META = {"title": "Corgi", "category": "nature",
        "description": "A red and white Pembroke Welsh Corgi sits for its portrait, big ears up, "
                       "and looks up with a smile. #dog #corgi #pixelart"}

FRAMES = 20
SPEED_MS = 200

# ---------------------------------------------------------------- colours

# Red-sable: deep red-brown in the shadows through a rich red-gold to a
# pale gold where the key light catches the crown and the cheeks.
RED = Fur(['#2C1007', '#46190A', '#64250C', '#843410', '#A44616', '#BE5A1C', '#D27026',
           '#E28A34', '#EDA44C', '#F5BE6E'], rim='#FFD99C')
# White fur in warm light: a soft fawn-grey in shadow, warm cream where the
# key falls.
WHITE = Fur(['#4A3B33', '#67564B', '#857366', '#A08F80', '#B8A99A', '#CDC1B3', '#E0D7CB', '#EEE8DE',
             '#FAF6EE'], rim='#FFFFFF')
# the pale fur inside the ears, over pinkish skin deep in the ear
CREAM = Fur(['#6A3A2A', '#8E5A44', '#B27E64', '#D0A486', '#E6C6A8', '#F4E2CC'], rim='#FFF0DC')
BROWN = Iris(top='#3A1C0C', mid='#7C4420', low='#B2722E', pupil='#070404', rim='#120A06', lower='#8A4A26',
             glint='#FFFFFF')
FURS = {'red': RED, 'white': WHITE, 'cream': CREAM}
LIP = '#1E1210'
MUZZLE_LIT = 0.92  # the muzzle's lit fur, before the white head's lift

# Both versions sit the dog low and a little back, so more of its white
# chest shows below the chin: on the face its ears stay at row 28 (TOP_ROW
# below), on the art version its ears' tips are 6 rows clear of the top.
FACE = View(32, 46.5, 0.62)
ART = View(32, 31.5, 0.84, art=True)

# ---------------------------------------------------------------- shapes (model units, eyes at y 0)

EYE_X = 6.6     # each eye's distance from the middle
NOSE_Y = 13.4   # the nose's centre: a long muzzle, a little foreshortened by the raised chin


def taper(X, Y, y0, k):
    """X widened below y0 by k per unit, so a dome drawn in it narrows
    downward (an egg, wide at the top): the wedge from cheeks to muzzle."""
    return X / np.clip(1 - k * np.clip(Y - y0, 0, None), 0.2, 1)


def head_h(X, Y):
    """A fox's wedge: a broad skull, round fluffy cheeks under the eyes
    tapering to a long muzzle, the chin under it, a gentle stop and brows
    over the eyes."""
    skull = dome(X, Y, 0, -4.0, 16.0, 10.8, 12)
    cheeks = dome(taper(X, Y, 1.0, 0.034), Y, 0, 3.0, 16.4, 10.2, 10)
    muzzle = dome(taper(X, Y, 9.0, 0.020), Y, 0, 11.0, 7.4, 8.2, 14)
    jaw = dome(X, Y, 0, 16.9, 5.6, 2.8, 8)
    h = smax(smax(smax(skull, cheeks, 4), muzzle, 3), jaw, 2)
    brows = np.maximum(dome(X, Y, -5.6, -3.6, 4.0, 2.2, 0.6), dome(X, Y, 5.6, -3.6, 4.0, 2.2, 0.6))
    h = bump(h, brows)
    stop = dome(X, Y, 0, -0.6, 1.6, 3.4, 1.0)
    return np.where(h > 0, h - np.clip(stop, 0, None), h)


def head_mask(X, Y):
    """The head's outline, the lower cheeks' fur breaking into a few tufts
    that point out and down."""
    h = head_h(X, Y)
    side = np.clip((np.abs(X) - 8.0) / 4.0, 0, 1) * np.clip((Y - 2.0) / 3.0, 0, 1) * np.clip((14.0 - Y) / 3, 0, 1)
    phase = (Y - 0.45 * np.abs(X)) / 3.2
    saw = 1 - 2 * np.abs(phase - np.floor(phase) - 0.5)  # 0..1, peaking once a tuft
    return h + side * 1.8 * saw ** 2 > 0


def body_h(X, Y):
    """The neck's thick ruff under the chin widening into the chest and low
    shoulders."""
    neck = dome(X, Y, 0, 20.0, 14.5, 14.0, 12)
    chest = dome(X, Y, 0, 40.0, 30.0, 17.0, 12)
    h = smax(neck, chest, 5)
    # the ruff's fur in soft layered tufts, fanning out from the breastbone
    return h + locks(X - 0.15 * X * np.clip(Y - 16, 0, None) / 10, Y, 4.2, 0.55, 7.0, 31, groove=0.35)


# each ear's triangle (inner base corner, outer base corner, tip) for the
# right ear; the left one is its mirror. Big and broad, leaning out, its
# corners rounded by EAR_R.
EAR = ((5.4, -13.4), (15.0, -5.4), (19.6, -27.0))
EAR_R = 1.6
EAR_IN = ((7.4, -12.2), (14.2, -6.6), (18.0, -24.0))


def ear_masks(X, Y, side):
    """One ear's outline and the pale fur inside it (side -1 the viewer's
    left, 1 the right), its signed distance, and how far up the ear each
    pixel is, 0 at its base to 1 at its tip."""
    xs = side * X
    (ax, ay), (bx, by), (tx, ty) = EAR
    mx, my = (ax + bx) / 2, (ay + by) / 2
    up = np.clip((my - Y) / (my - ty), 0, 1)
    # across the ear from its middle line, positive toward its outer edge,
    # which bows out a little as a real ear's does
    ux, uy = tx - mx, ty - my
    ln = math.hypot(ux, uy)
    across = ((xs - mx) * -uy + (Y - my) * ux) / ln
    bow = 1.0 * np.sin(math.pi * up) * (across > 0)
    d = tri_sdf(xs, Y, *EAR) - EAR_R - bow
    inner = tri_sdf(xs, Y, *EAR_IN) - 0.6 < 0
    return d < 0, inner, d, up


# ---------------------------------------------------------------- markings

def white_head(X, Y):
    """The white blaze, narrow between the eyes, widening down the muzzle
    into the white muzzle, lips and chin; the cheeks stay red."""
    j = strands(np.arctan2(Y - NOSE_Y, X), 2.0, 11) * 0.9
    Xj, Yj = X + j, Y + j * 0.4
    top = -10.0
    w = 0.8 + 0.04 * (Yj - top) + 0.72 * np.clip(Yj - 2.5, 0, None)
    blaze = (Yj > top) & (np.abs(Xj) < w)
    chin = Yj > 15.2
    return blaze | chin


def white_body(X, Y):
    """The white ruff and chest down the front, the shoulders red."""
    j = strands(math.pi / 2, 2.5, 13) * 1.4
    return np.abs(X + j) < 9.0 + 0.30 * np.clip(Y - 18, 0, None)


# ---------------------------------------------------------------- shading

FILL = np.array([0.62, -0.15, 0.77])  # a soft fill from the right, so the shadow side stays red


def coat(nx, ny, nz, base=0.0, kd=1.0, ks=0.06, kf=0.10):
    """A soft double coat: mostly diffuse, a little sheen where the key
    falls, the fill lifting the shadow side."""
    fill = np.clip(nx * FILL[0] + ny * FILL[1] + nz * FILL[2], 0, 1)
    return (base + kd * lambert(nx, ny, nz, ambient=0.06, wrap=0.25) + ks * gloss(nx, ny, nz, 8.0)
            + kf * fill)


def darken(cv, mask, steps):
    """(from golden_retriever.py) Move the coat under mask `steps` down its
    ramp (a crease, a shadow), so a shadow stays a coat colour."""
    for name, fur in FURS.items():
        for (y, x) in zip(*np.nonzero(mask & (cv.coat == name))):
            b = cv.band[y, x] if cv.band[y, x] >= 0 else 4
            cv.band[y, x] = max(0, b - steps)
            cv.col[y, x] = fur.colour(cv.band[y, x])


def dilate1(m):
    pad = np.pad(m, 1)
    out = np.zeros_like(m)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            out |= pad[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
    return out


def turn_index(ang, px, py):
    """For each panel pixel, the pixel it comes from when a drawing turns
    by ang radians (clockwise on the panel) about pixel point (px, py), and
    whether that pixel is on the panel."""
    c, sn = math.cos(ang), math.sin(ang)
    x, y = pk.PIX
    dx, dy = x + 0.5 - px, y + 0.5 - py
    sx = np.floor(px + c * dx + sn * dy).astype(int)
    sy = np.floor(py - sn * dx + c * dy).astype(int)
    ok = (sx >= 0) & (sx < N) & (sy >= 0) & (sy < N)
    return np.clip(sx, 0, N - 1), np.clip(sy, 0, N - 1), ok


def turned(other, ang, px, py):
    """A copy of canvas `other` turned by ang radians (clockwise on the
    panel) about pixel point (px, py), each pixel taken whole from where it
    turned from: a part moves as one drawing, its texture with it."""
    out = pk.Canvas(other.under)
    sx, sy, ok = turn_index(ang, px, py)
    on = ok & other.on[sy, sx]
    out.on = on
    out.col[on] = other.col[sy, sx][on]
    out.coat[on] = other.coat[sy, sx][on]
    out.band[on] = other.band[sy, sx][on]
    return out


def turned_mask(mask, ang, px, py):
    sx, sy, ok = turn_index(ang, px, py)
    return ok & mask[sy, sx]


def head_px(view, mx, my, ang):
    """The panel pixel of a point on the head (model units) once the head
    is tilted by ang about PIVOT."""
    c, sn = math.cos(ang), math.sin(ang)
    dx, dy = mx - PIVOT[0], my - PIVOT[1]
    return view.px(PIVOT[0] + c * dx - sn * dy, PIVOT[1] + sn * dx + c * dy)


def lid(x, y, fur):
    """An eyelid: the fur round the eye, a little lighter for its curve."""
    return None if fur is None else fur + (RED.ramp[7] - fur) * 0.25


# ---------------------------------------------------------------- hand-drawn parts

# eyes: warm brown ovals rimmed dark, the lower lid a softer brown; a
# catchlight from the key at the pupil's upper left, the iris glowing warmer
# below it. At rest the art's pupils sit up under the top lid (it looks up
# at the viewer); the face's, at its smaller size, sit in the middle. The
# `UP` versions glance up: the pupil a pixel higher, and in the art the
# upper lid lifts a pixel with the gaze.
EYE_ART = [".rrrr.",
           "rmgpmr",
           "rlpplr",
           "rllllr",
           ".wwww."]
EYE_ART_UP = [".rrrr.",
              "rmgpmr",
              "rmpplr",
              "rmlllr",
              "rllllr",
              ".wwww."]
EYE_FACE = [".rrr.",
            "rmmmr",
            "rmgpr",
            "rlppr",
            ".www."]
EYE_FACE_UP = [".rrr.",
               "rmgpr",
               "rlppr",
               "rlllr",
               ".www."]

# the nose: a the top edge in the key light, b its upper face, h the
# shine, c its lower face, o the nostrils
NOSE_KEYS = {'a': '#4E4648', 'b': '#2C2527', 'h': '#C2BCBE', 'c': '#181314', 'o': '#030202'}
NOSE_ART = [".aaaaa.",
            "ahbbbba",
            "cocccoc",
            ".ccccc."]
NOSE_FACE = [".aaa.",
             "ahbba",
             ".oco."]

# the mouth's closed smile, hand-drawn per version under the nose: the
# crease down from it, the upper lips dipping out from it like a w and
# turning up at the corners
MOUTH_ART = ["......d......",
             "......d......",
             "d....d.d....d",
             ".dddd...dddd."]
MOUTH_FACE = ["....d....",
              "d...d...d",
              ".ddd.ddd."]


# ---------------------------------------------------------------- timing

# 20 frames at 200 ms (4 s). The corgi looks up at the viewer; its left ear
# (the viewer's) flicks out and back (frames 2-5); it cocks its head (8-12)
# and glances up (9-12); and it blinks (15-18). Rests between keep the loop
# calm, and each pose a part passes through on its way out and back is held
# long enough that no pixel goes on, off and on again in under half a
# second (loop_checks measures it).
EAR_FLICK = {0: 0.0, 2: 0.12, 3: 0.24, 5: 0.12, 6: 0.0}  # radians the left ear turns out
GAZE = {0: 0, 9: 1, 13: 0}
BLINK = {0: 1.0, 15: 0.45, 16: 0.0, 18: 0.5, 19: 1.0}
TILT = {0: 0.0, 8: 0.5, 9: 1.0, 12: 0.5, 13: 0.0}  # how far the head is tipped, of TILT_ANG
TILT_ANG = -0.06  # radians, clockwise on the panel: the crown toward the viewer's left
PIVOT = (0.0, 18.0)  # the head tips about the throat (model units)


# ---------------------------------------------------------------- the frame

def draw_ear(view, X, Y, side):
    """One ear on its own canvas: red outside, sable toward the tip and
    along the edges, and within, long pale hairs fanning up from the base
    over the shadowed cup of the ear."""
    ec = pk.Canvas()
    outer, inner, d, up = ear_masks(X, Y, side)
    xs = side * X
    # the left ear faces the key; the right one is a step darker
    v = 0.66 - 0.16 * (side > 0) - 0.18 * up ** 2
    rimband = np.clip(1 + d / 1.2, 0, 1)  # the outermost pixel or so
    v -= 0.22 * rimband * (0.4 + 0.6 * up)  # sable edging, darkest toward the tip
    ec.fill(outer & ~inner, RED, v, 'red', strands(math.pi / 2 - side * 0.45, 2, 7 + side) * 0.14)
    # inside: the cup in shadow toward the tip and under the outer rim, the
    # hairs catching the light low down and along the inner edge
    (ax, ay), (bx, by), (tx, ty) = EAR_IN
    along = math.atan2(ty - 0.5 * (ay + by), side * (tx - 0.5 * (ax + bx)))
    iv = 0.92 - 0.10 * (side > 0) - 0.70 * up ** 1.3
    iv -= 0.16 * np.clip((xs - 12.0) / 3.0, 0, 1)  # under the outer rim
    ec.fill(inner, CREAM, iv, 'cream', strands(along, 3, 9 + side) * 0.36)
    return ec


def draw(cv, view, k):
    """Frame k of the corgi on cv."""
    X, Y = view.model()
    s = view.s

    # chest and shoulders: the white ruff down the front, the shoulders red
    # and further back, darker; the head's shadow under the chin
    bm = body_h(X, Y) > 0
    nx, ny, nz = normals(body_h, X, Y)
    v = coat(nx, ny, nz) - 0.011 * np.clip(Y - 20, 0, None)
    under_chin = head_h(X - 1.0, Y - 3.4) > 0
    v = np.where(under_chin, v - np.where(white_body(X, Y), 0.18, 0.30), v)
    wb = white_body(X, Y)
    jit = strands(math.pi / 2 + 0.25 * np.tanh(X / 8), 3, 5) * 0.16
    cv.fill(bm & ~wb, RED, v * 0.75 - 0.12, 'red', jit)
    cv.fill(bm & wb, WHITE, v - 0.06, 'white', jit * 0.7)

    # the head and ears on their own canvas, so the head can tilt as one
    # drawing
    hc = pk.Canvas(cv.under)

    # ears, behind the head; the left one flicks out, turned about its base
    # as a drawing, so its fur turns with it rather than swimming
    flick = keyed(k, EAR_FLICK)
    for side in (-1, 1):
        ec = draw_ear(view, X, Y, side)
        if side < 0 and flick:
            (ax, ay), (bx, by), _ = EAR
            px, py = view.cx + side * 0.5 * (ax + bx) * s, view.cy + 0.5 * (ay + by) * s
            ec = turned(ec, side * flick, px, py)
        hc.paste(ec)

    # head
    hm = head_mask(X, Y)
    nx, ny, nz = normals(head_h, X, Y)
    v = coat(nx, ny, nz, base=-0.10, kd=1.12, ks=0.22)
    # sable tipping: a darker cap over the crown, coming down in a soft
    # widow's peak toward the blaze
    cap = np.clip((-Y - 6.0 + 0.25 * np.abs(X)) / 5, 0, 1)
    v -= 0.18 * cap
    v += 0.10 * np.clip((Y - 6.0) / 6, 0, 1) * np.clip((np.abs(X) - 7) / 4, 0, 1)  # paler cheek fluff
    wh = white_head(X, Y)
    flow = np.arctan2(Y - NOSE_Y, X)  # the fur runs out from the nose
    jit = strands(flow, 3.0, 3) * 0.15
    # sable ticking: here and there a run of darker-tipped hairs, most over
    # the crown and the back of the cheeks
    tick = (strands(flow, 3.0, 41) > 0.36) * 0.14 * np.clip(cap + 0.6 * np.clip((np.abs(X) - 10) / 4, 0, 1), 0, 1)
    hc.fill(hm & ~wh, RED, v - tick, 'red', jit)
    # the raised chin turns the muzzle's front up toward the light
    v += 0.30 * np.clip((Y - NOSE_Y + 2.0) / 4.0, 0, 1)
    # the muzzle is smooth short fur: no strands, and its shading in two
    # clean soft shapes, under the mouth and along the jaw away from the key
    muzzle = np.clip((Y - NOSE_Y + 4.0) / 2.0, 0, 1)
    v = np.where(muzzle > 0, MUZZLE_LIT, v)
    chin = ellipse_r(X, Y, 0.0, NOSE_Y + 5.0, 5.2, 1.9) < 1
    jaw = (X > 3.2 + 0.25 * (Y - NOSE_Y)) & (Y > NOSE_Y - 1.5)
    v = np.where((muzzle > 0) & chin, MUZZLE_LIT - 0.16, v)
    v = np.where((muzzle > 0) & jaw & ~chin, MUZZLE_LIT - 0.19, v)
    v = np.where((muzzle > 0) & jaw & chin, MUZZLE_LIT - 0.30, v)
    hc.fill(hm & wh, WHITE, v + 0.10, 'white', jit * (1 - muzzle))
    # the ears' bases in the head's shadow
    darken(hc, dilate1(hm) & ~hm & hc.on & (Y < -4), 1)

    ang = TILT_ANG * keyed(k, TILT)
    if ang:
        px, py = view.cx + PIVOT[0] * s, view.cy + PIVOT[1] * s
        hc = turned(hc, ang, px, py)
        hm = turned_mask(hm, ang, px, py)
    cv.paste(hc)

    # a crease under the chin and the cheeks where they overhang the ruff
    below = np.roll(hm, 1, axis=0) | np.roll(hm, 2, axis=0)
    darken(cv, below & ~hm & cv.on & (Y > 4) & (cv.coat != 'white'), 2)
    darken(cv, np.roll(hm, 1, axis=0) & ~hm & cv.on & (Y > 12) & (cv.coat == 'white'), 1)

    pk.fill_holes(cv, RED.ramp[2], 'red')
    rim_light(cv, FURS, strength=0.55, reach=0.3)

    # the face's features, drawn upright where the tilt has carried them
    draw_nose(cv, view, ang)
    draw_mouth(cv, view, ang)

    # eyes, anchored at their bottom row, so the art's taller glance-up eye
    # lifts the upper lid
    rest = EYE_ART if view.art else EYE_FACE
    pat = (EYE_ART_UP if view.art else EYE_FACE_UP) if keyed(k, GAZE) else rest
    w, h = len(pat[0]), len(pat)
    for side in (-1, 1):
        ex, ey = head_px(view, side * EYE_X, 0.2, ang)
        bottom = ey - len(rest) // 2 + len(rest)
        eye(cv, ex - w // 2, bottom - h, BROWN, pat, open_=keyed(k, BLINK), lid=lid)


def draw_nose(cv, view, ang=0.0):
    """The nose, drawn by hand for each version: black leather, its top
    catching the key light, a wet shine at its upper left, the nostrils
    darker at its lower corners."""
    rows = NOSE_ART if view.art else NOSE_FACE
    x0, y0 = head_px(view, 0, NOSE_Y, ang)
    pk.stamp(cv, x0 - len(rows[0]) // 2, y0 - len(rows) // 2, rows, NOSE_KEYS, 'nose')


def draw_mouth(cv, view, ang=0.0):
    """The closed, gentle smile, drawn by hand under the nose."""
    rows = MOUTH_ART if view.art else MOUTH_FACE
    x0, y0 = head_px(view, 0, NOSE_Y + 2.0, ang)
    pk.stamp(cv, x0 - len(rows[0]) // 2, y0, rows, {'d': LIP}, 'lip')


# ---------------------------------------------------------------- backdrop

def backdrop(centre, top=None):
    return pk.studio('#161B2A', '#45526E', '#8594B4', centre, 30, top=top)


BACK_FACE = backdrop((30, 43.7), top='#1A2030')
BACK_ART = backdrop((30, 28.5))
BACKGROUND = '#161B2A'


# ---------------------------------------------------------------- loop checks

# swings() and loop_checks() come from best_friends.py; shortest_cycle() and
# the face's top-row check are this design's.

MAX_HZ = 2.0
TOP_ROW = 26  # the highest row the face's dog may reach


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
    way between: a single flicker's period, however rare. Returns it in
    seconds and the pixel."""
    n = len(lum)
    best, at = float('inf'), None
    steps = np.array([lum[(k + 1) % n] - lum[k] for k in range(n)])
    for y in range(N):
        for x in range(N):
            turns = []  # (frame, direction) of each change, runs of one direction merged
            for k in range(n):
                d = steps[k, y, x]
                if abs(d) >= delta and (not turns or turns[-1][1] != np.sign(d)):
                    turns.append((k, np.sign(d)))
            if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
                turns = turns[1:]  # the loop's seam joins the last run to the first
            if len(turns) < 3:
                continue
            ks = [k for k, _ in turns] + [k + n for k, _ in turns]
            for i in range(len(turns)):
                if (ks[i + 2] - ks[i]) * dt < best:
                    best, at = (ks[i + 2] - ks[i]) * dt, (x, y)
    return best, at


def loop_checks(slug=SLUG, delta=12):
    """For the built face and art version: how many pixels change at each
    step of the loop (the last is the seam), the fastest any pixel brightens
    and dims against MAX_HZ, the biggest one-step brightness change of the
    whole panel, and the colours each layer and the picture use. Returns the
    problems found."""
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
        print(f'{name} fastest single on-off: {1 / span:.2f} Hz ({span:.2f} s) at {at}'
              + ('' if 1 / span <= MAX_HZ else f'  OVER {MAX_HZ} Hz'))
        if 1 / span > MAX_HZ:
            problems.append(f'{name}: a pixel goes on, off and on again in {span:.2f} s')
        if name == 'face':
            # the ears' tips stay at TOP_ROW or below in every frame, clear of the date
            top = min(int(np.nonzero(m.any(axis=1))[0].min()) for m in layer_masks(sc, 1))
            print(f'face top of the dog: row {top} (at most {TOP_ROW} allowed above)')
            if top < TOP_ROW:
                problems.append(f'face: the dog reaches row {top}, above row {TOP_ROW}')
        per_layer = [len(layer.get('legend', {})) for layer in sc['layers']]
        shown = len({tuple(c) for f in fr for c in f.reshape(-1, 3)})
        print(f'{name} colours: layers {per_layer}, on the panel {shown}')
    print('loop checks:', problems or 'clean')
    return problems


# The key moments: rest, the ear flicked out, the glance up, the blink.
KEY = (0, 3, 10, 16)
KEY_NAMES = ('rest', 'ear flicked out', 'head tilt, glance up', 'blink')


def zooms(slug=SLUG, scale=8):
    """The key moments of the built face and art version at `scale`, as
    `pixoo preview` renders them: <slug>/zoom.png and <slug>/zoom-art.png."""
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
    print('zooms:', *outs)
    return outs


def smalls(slug=SLUG, frame=10):
    """The face and the art version at 1x and 2x, as they read on the panel
    from across a room: <slug>/small.png."""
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
