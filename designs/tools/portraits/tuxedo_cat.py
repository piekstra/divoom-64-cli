"""@tuxedo-cat: a grey and white tuxedo American Shorthair, head and
shoulders, gold eyes. Grey cap, ears and mask round the eyes; white blaze,
muzzle, chin and bib. It gives a slow blink, flicks an ear and twitches its
whiskers, and the hooked tip of its tail sways beside it."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portrait_kit as pk  # noqa: E402
from portrait_kit import (Fur, Iris, View, dome, smax, bump, ellipse_r, tri_sdf, rotate, normals, lambert,  # noqa: E402
                          strands, eye, rim_light, keyed, loop, FRAMES)

SLUG = 'tuxedo-cat'
TEXT = ('#FFF4EA', '#F2C9B0')
META = {"title": "Tuxedo Cat", "category": "nature",
        "description": "A grey and white tuxedo American Shorthair sits for its portrait, gold eyes "
                       "wide, then gives a slow blink. #cat #tuxedocat #americanshorthair #pixelart"}

GREY = Fur(['#22252D', '#333842', '#474D5A', '#5E6573', '#78808E', '#959CA9'], rim='#E8CDBA')
WHITE = Fur(['#6C6E78', '#8C8E97', '#A9ABB3', '#C4C6CC', '#DCDDE0', '#F0F0F0'], rim='#FFFFFF')
PINK = Fur(['#8A4E58', '#B06E78', '#D08E96', '#E8B0B0'])
GOLD = Iris(top='#8A5A12', mid='#D29A22', low='#F4CC52', pupil='#0B0909', rim='#17161A', lower='#2E2F36')
FURS = {'grey': GREY, 'white': WHITE}

FACE = View(32, 47.0, 0.80)
ART = View(32, 28.5, 0.95, art=True)


# ---- the shapes, in model units (eye midpoint at 0, 0)

def head_h(X, Y):
    cran = dome(X, Y, 0, -5, 15.8, 12.8, 13)
    cheek = dome(X, Y, 0, 5, 20.5, 10.5, 11)
    chin = dome(X, Y, 0, 13, 6.5, 4.6, 8)
    h = smax(smax(cran, cheek, 6), chin, 3)
    pads = np.maximum(dome(X, Y, -3.4, 9, 4.2, 3.3, 1.5), dome(X, Y, 3.4, 9, 4.2, 3.3, 1.5))
    h = bump(h, pads)
    h = bump(h, dome(X, Y, 0, 2.5, 2.6, 6.5, 1.2))  # bridge of the nose
    sockets = np.maximum(dome(X, Y, -8.2, 0.6, 5.0, 4.0, 1.0), dome(X, Y, 8.2, 0.6, 5.0, 4.0, 1.0))
    return np.where(h > 0, h - np.clip(sockets, 0, None), h)


def body_h(X, Y):
    chest = dome(X, Y, 0, 31, 20, 20, 16)
    haunch = np.maximum(dome(X, Y, -13, 42, 13, 17, 12), dome(X, Y, 13, 42, 13, 17, 12))
    return smax(chest, haunch, 5)


def legs(X, Y):
    """The two front legs, white, from the chest down out of frame."""
    return [(np.abs(X - side * 5.2) < 4.4 - 0.04 * np.clip(Y - 28, 0, None)) & (Y > 27) for side in (-1, 1)]


def ear(X, Y, side, twitch):
    """Outer ear and inner ear masks for one side (-1 left, 1 right), turned by twitch radians."""
    bx, by = side * 11.0, -11.5
    Xr, Yr = rotate(X, Y, bx, by, -side * twitch)
    outer = tri_sdf(Xr, Yr, (side * 16.6, -6.5), (side * 18.0, -24.6), (side * 4.8, -15.2)) - 1.2
    inner = tri_sdf(Xr, Yr, (side * 14.6, -9.5), (side * 16.6, -21.2), (side * 8.4, -14.6)) - 0.3
    return outer < 0, inner < 0, Xr, Yr


def white_head(X, Y):
    j = strands(np.arctan2(Y - 7, X), 2.0, 11) * 0.9
    Xj, Yj = X + j, Y + j * 0.5
    apex = -3.2
    blaze = (Yj > apex) & (np.abs(Xj - 0.4) < 0.40 * (Yj - apex) + 0.5)
    muzzle = ellipse_r(Xj, Yj, 0.2, 10.8, 10.6, 6.2) < 1
    jaw = Yj > 13.0
    return blaze | muzzle | jaw


def white_body(X, Y):
    j = strands(math.pi / 2, 2.5, 13) * 1.2
    return np.abs(X + j) < 6.5 + 0.40 * np.clip(Y - 14, 0, None)


EYE_FACE = ["..rrr..",
            ".rtptr.",
            "rmgppmr",
            "rmpppmr",
            "rllplhr",
            ".rlllr.",
            "..www.."]
EYE_ART = ["..rrrr..",
           ".rttttr.",
           "rtgpptmr",
           "rmmppmmr",
           "rmmpphmr",
           ".rllllr.",
           "..wwww.."]

# ---- the timeline (16 frames)

BLINK = {0: 1.0, 9: 0.6, 10: 0.2, 11: 0.0, 13: 0.45, 14: 1.0}
EAR = {0: 0.0, 3: 0.20, 4: 0.09, 5: 0.0}
WHISK = {0: 0, 6: 1, 8: 0}


def tail(cv, view, X, Y, k):
    """The tail rises behind the cat on the right, its tip hooked over toward
    it like a question mark; the hook sways a little each loop."""
    sw = loop(k, FRAMES, 0.15)
    if view.art:  # up beside the shoulder from below the frame
        pts = [(27.5, 40), (28.6, 31), (28.4, 24), (27.2 + 0.5 * sw, 19.8), (24.8 + 1.0 * sw, 18.6 - 0.3 * sw),
               (23.0 + 1.3 * sw, 20.0)]
        r0, r1 = 3.1, 2.1
    else:  # face: only the hooked tip, in the corner below the light
        pts = [(33.0, 24), (33.6, 15), (33.0, 9.5), (31.6 + 0.5 * sw, 6.6), (29.6 + 0.9 * sw, 6.2 - 0.3 * sw),
               (28.5 + 1.1 * sw, 7.8)]
        r0, r1 = 3.1, 2.1
    m, lit = pk.stroke(X, Y, pts, r0, r1)
    m &= ~cv.on
    cv.fill(m, GREY, lit, 'grey', strands(-math.pi / 2, 2, 17) * 0.12)


def lid(x, y, fur):
    """An eyelid: the fur round the eye, a step lighter for its curve."""
    return None if fur is None else fur + (GREY.ramp[4] - fur) * 0.35


def draw(cv, view, k):
    X, Y = view.model()
    s = view.s

    # body: grey sides, white bib and front legs, shaded under the chin and toward the bottom
    bh = body_h(X, Y)
    bm = bh > 0
    nx, ny, nz = normals(body_h, X, Y)
    v = lambert(nx, ny, nz) - 0.010 * np.clip(Y - 18, 0, None)
    under_chin = head_h(X, Y - 3.0) > 0
    v = np.where(under_chin, v - 0.25, v)
    wb = white_body(X, Y)
    jit = strands(math.pi / 2, 3, 5) * 0.16
    cv.fill(bm & ~wb, GREY, v * 0.95, 'grey', jit)
    cv.fill(bm & wb, WHITE, v - 0.10, 'white', jit * 0.6)
    # the front legs: a soft crease between them, the far side of each a step darker
    for side, leg in zip((-1, 1), legs(X, Y)):
        lv = v - 0.05 - 0.10 * (side * (X - side * 5.2) > 2.2)
        cv.fill(leg & bm & wb, WHITE, lv, 'white', jit)
    gap = bm & (np.abs(X) < 0.8) & (Y > 31)
    cv.fill(gap, WHITE, v - 0.22, 'white')

    # the tail's tip curls up beside the body on the right and sways
    tail(cv, view, X, Y, k)

    # ears, behind the head
    tw = keyed(k, EAR)
    for side in (-1, 1):
        outer, inner, Xr, Yr = ear(X, Y, side, tw if side == 1 else 0.0)
        ev = np.clip(0.58 - side * 0.16 - (Yr + 14) * 0.010, 0, 1)
        cv.fill(outer & ~inner, GREY, ev, 'grey', strands(-math.pi / 2, 2, 7) * 0.12)
        iv = np.clip(0.62 - 0.025 * (Yr + 10) - (side == 1) * 0.14, 0, 1)
        cv.fill(inner, PINK, iv, 'pink', strands(-math.pi / 2.4 * side, 2, 9) * 0.25)
        tuft = inner & (np.abs(Xr - side * 9.4) < 1.3) & (Yr > -17.5) & (Yr < -11.5)
        cv.fill(tuft, WHITE, np.full(X.shape, 0.5), 'white')

    # head
    hh = head_h(X, Y)
    hm = hh > 0
    nx, ny, nz = normals(head_h, X, Y)
    v = lambert(nx, ny, nz)
    jit = strands(np.arctan2(Y - 7, X), 2.5, 3) * 0.14  # fur runs out from the nose
    wh = white_head(X, Y)
    cv.fill(hm & ~wh, GREY, v, 'grey', jit)
    cv.fill(hm & wh, WHITE, v - 0.02, 'white', jit)

    pk.fill_holes(cv, GREY.ramp[1], 'grey')
    rim_light(cv, FURS, strength=0.6, reach=0.3)

    # nose: pink leather, lighter on top, darker at its tip
    nose = tri_sdf(X, Y, (-2.5, 5.7), (2.5, 5.7), (0, 8.5)) - 0.3 < 0
    cv.fill(nose, PINK, np.clip(0.95 - (Y - 5.4) * 0.28, 0, 1), 'nose')

    # mouth: under the nose, the upper lips curving out like a w; the face's
    # centre line falls between columns 31 and 32
    _, my = view.px(0, 8.9)
    curve = [(0, 0), (1, 1), (2, 1), (3, 0)] if view.art else [(0, 0), (1, 1), (2, 0)]
    for side, cx in ((-1, 31), (1, 32)):
        for dx, dy in curve:
            cv.put(cx + side * dx, my + dy, '#8A7E88')

    # eyes, drawn by hand for each view; the same catchlight in both (one light)
    pattern = EYE_ART if view.art else EYE_FACE
    w, h = len(pattern[0]), len(pattern)
    lx0 = int(round(view.cx - 8.2 * s - w / 2))
    y0 = int(round(view.cy + 0.3 * s - h / 2))
    for x0 in (lx0, int(2 * view.cx - lx0 - w)):
        eye(cv, x0, y0, GOLD, pattern, open_=keyed(k, BLINK), lid=lid)

    # whiskers: two a side from the muzzle pads, out past the cheeks; they twitch up together
    wig = keyed(k, WHISK)
    for side in (-1, 1):
        for i, (dy0, dy1) in enumerate(((9.0, 7.6), (10.4, 11.8))):
            x0, y0w = view.px(side * 7.0, dy0)
            x1, y1 = view.px(side * (26.0 if view.art else 24.5), dy1 - wig * 1.2 / s)
            pts = pk.line_points(x0, y0w, x1, y1)[1:]
            for j, (x, y) in enumerate(pts):
                if 0 <= x < 64 and 0 <= y < 64:
                    if cv.on[y, x] and cv.coat[y, x] == 'white':
                        continue
                    fade = 1 - j / len(pts)
                    cv.blend(x, y, '#F2EEE8', (0.45 if cv.on[y, x] else 0.75) * (0.4 + 0.6 * fade), 'whisker')


def backdrop(centre, top=None):
    return pk.studio('#2A161C', '#6A3A3C', '#B0685A', centre, 26, top=top)


BACK_FACE = backdrop((40, 46), top='#2A161C')
BACK_ART = backdrop((40, 30))

if __name__ == '__main__':
    pk.main(SLUG, draw, FACE, ART, BACK_FACE, BACK_ART, TEXT, META, 200, '#2A161C', frames=(0, 3, 6, 11))
