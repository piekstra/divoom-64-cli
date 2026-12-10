"""@cocker-spaniel: a black American Cocker Spaniel, head and shoulders, dark
brown eyes. Domed head, short broad muzzle, long feathered ears falling well
below the jaw, a glossy black coat with blue-grey highlights. It pants
gently with its tongue out, its ears sway, and it blinks."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portrait_kit as pk  # noqa: E402
from portrait_kit import (Fur, Iris, View, dome, smax, bump, ellipse_r, normals, lambert, gloss,  # noqa: E402
                          locks, strands, eye, rim_light, keyed, loop, FRAMES)

SLUG = 'cocker-spaniel'
TEXT = ('#FFF4E4', '#FFD49A')
META = {"title": "Cocker Spaniel", "category": "nature",
        "description": "A black American Cocker Spaniel sits for its portrait, long ears swaying, "
                       "tongue out in a happy pant. #dog #cockerspaniel #spaniel #pixelart"}

# Glossy black: the darkest steps carry the mass, the blue-grey ones the
# shine the key light puts on the dome, the brows and the waves of the ears.
BLACK = Fur(['#0E1015', '#161920', '#20242E', '#2C323F', '#3D4656', '#58667D', '#8594AC'],
            rim='#C49A6C', cuts=[0.20, 0.28, 0.36, 0.46, 0.58, 0.74])
NOSE = Fur(['#060608', '#121318', '#23262E', '#4A5263', '#8290A8'])
BROWN = Iris(top='#2A140A', mid='#5A3016', low='#8A5228', pupil='#050404', rim='#050506', lower='#3A2A26',
             glint='#FFFFFF')
FURS = {'black': BLACK}

FACE = View(32, 42.0, 0.80)
ART = View(32, 25.0, 0.95, art=True)


# ---- the shapes, in model units (eye midpoint at 0, 0)

def head_h(X, Y):
    skull = dome(X, Y, 0, -5.6, 15.0, 12.8, 13)
    cheeks = dome(X, Y, 0, 3.0, 14.0, 8.5, 10)
    muzzle = dome(X, Y, 0, 9.0, 10.2, 7.0, 12)
    flews = np.maximum(dome(X, Y, -5.6, 12.4, 5.6, 4.4, 9), dome(X, Y, 5.6, 12.4, 5.6, 4.4, 9))
    h = smax(smax(smax(skull, cheeks, 4), muzzle, 3), flews, 2)
    brows = np.maximum(dome(X, Y, -6.6, -4.2, 5.4, 3.0, 2.4), dome(X, Y, 6.6, -4.2, 5.4, 3.0, 2.4))
    h = bump(h, brows)
    stop = dome(X, Y, 0, -2.5, 2.0, 5.0, 1.8)
    sockets = np.maximum(dome(X, Y, -7.4, 0.6, 4.8, 4.4, 1.6), dome(X, Y, 7.4, 0.6, 4.8, 4.4, 1.6))
    # the topknot: longer wavy hair on the crown, in locks like the ears'
    crown = np.clip((-Y - 7) / 6, 0, 1) * locks(X + 0.3 * Y, Y, 4.2, 0.5, 6.5, 50, groove=0.35)
    return np.where(h > 0, h - np.clip(stop, 0, None) - np.clip(sockets, 0, None) + crown, h)


def chest_h(X, Y):
    h = smax(dome(X, Y, 0, 30, 21, 20, 14), dome(X, Y, 0, 44, 30, 18, 12), 5)
    # locks centred on the breastbone (no groove down the middle), fanning out lower down
    return h + locks(X - 0.12 * X * np.clip(Y - 18, 0, None) / 10 + 3.0, Y, 6.0, 0.45, 11.0, 31, groove=0.4)


def coat(nx, ny, nz, kd=0.26, ks=0.75, base=0.09, power=11.0):
    """Glossy black: a little diffuse light for the mass, the shine for the form."""
    return base + kd * lambert(nx, ny, nz) + ks * gloss(nx, ny, nz, power)


OUT = 1.0  # how far the ears sit out from the face


def ear_h(side, s):
    """The height of one ear (side -1 left, 1 right): a long pad of hair
    with wavy locks running down it. Locks and waves keep their size in
    pixels at any scale, so the smaller face version does not turn to fuzz."""
    lw, wl = 5.4 / s, 9.6 / s

    def f(x, y):
        xs = side * x
        pad = dome(xs, y, 15.8 + OUT, 14.0, 8.5, 22.0, 8)
        # the locks fan a little outward as they fall
        return pad + locks(xs - 10.0 - 0.18 * y, y, lw, 0.8, wl, 40 + side, groove=0.7)
    return f


def ear(X, Y, side, s):
    """One ear's mask and shade, at rest."""
    Xr, Yr = X, Y
    Xs = side * Xr - OUT
    # long hair: the outline ripples, and the hem is ragged
    wob = 0.55 * np.sin(Yr * 0.85 + side * 0.6) + 0.35 * np.sin(Yr * 1.7 + 1.3)
    Xw = Xs - wob * np.clip((Yr + 2) / 10, 0, 1)
    h = smax(smax(dome(Xw, Yr, 13.6, 1.5, 4.4, 9.0, 6),
                  dome(Xw, Yr, 15.8, 13.5, 6.8, 12.5, 8), 3),
             dome(Xw, Yr, 16.0, 25.5, 6.6, 9.5, 7), 3)
    hem = strands(math.pi / 2, 3, 21 + (side > 0)) * 3.5
    m = (h > 0) & (Yr < 33.0 + hem)
    nx, ny, nz = normals(ear_h(side, s), Xr, Yr)
    return m, coat(nx, ny, nz)


# ---- eyes: dark brown, round, set to look forward; a big catchlight

EYE_ART = ["..rrrr..",
           ".rttttr.",
           "rtgpppmr",
           "rmgpppmr",
           "rmpppplr",
           "rllpplhr",
           ".rllllr.",
           "..wwww.."]
EYE_FACE = ["..rrr..",
            ".rtttr.",
            "rtgppmr",
            "rmpppmr",
            "rllpplr",
            ".rlllr.",
            "..www.."]

TONGUE_KEYS = {'t': '#E27A88', 'T': '#F4A6B0', 's': '#C05868'}
TONGUE_ART = ["sTTtts",
              "sTttts",
              "sTttts",
              "stttts",
              "stttts",
              ".ssss."]
TONGUE_FACE = ["sTts",
               "sTts",
               "stts",
               "stts",
               ".ss."]

# ---- the timeline (16 frames)

BLINK = {0: 1.0, 11: 0.45, 12: 0.0, 13: 0.5, 14: 1.0}


SWAY = 1.6  # pixels the ears' hems swing at most (at scale 1)


def pant(k):
    """1 with the tongue out a pixel further, 0 drawn back: four relaxed
    pants a loop, two frames each way."""
    return 1.0 if k % 4 < 2 else 0.0


def lid(x, y, fur):
    return None if fur is None else fur + (BLACK.ramp[4] - fur) * 0.3


def draw(cv, view, k):
    X, Y = view.model()
    s = view.s

    # chest, in the shadow of the jaw at its top and darker toward the bottom
    nx, ny, nz = normals(chest_h, X, Y)
    v = coat(nx, ny, nz, kd=0.22, ks=0.45) - 0.008 * np.clip(Y - 18, 0, None)
    v = np.where(head_h(X, Y - 3.0) > 0, v - 0.12, v)
    cv.fill(chest_h(X, Y) > 0, BLACK, v, 'black', strands(math.pi / 2, 3, 5) * 0.05)

    # ears, then the head over their tops
    # each ear is drawn once at rest and swung as whole-pixel row shifts that
    # grow toward its hem, the two ears a little out of step
    hm = head_h(X, Y) > 0
    for side in (-1, 1):
        ec = pk.Canvas()
        m, ev = ear(X, Y, side, s)
        ec.fill(m, BLACK, ev, 'black', strands(math.pi / 2 + side * 0.25, 3, 7 + side) * 0.05)
        reach = np.clip((Y[:, 0] - 6.0) / 26.0, 0, 1)
        swing = SWAY * s * loop(k, FRAMES, 0.0 if side < 0 else 0.12)
        cv.paste(ec, np.round(swing * reach))

    nx, ny, nz = normals(head_h, X, Y)
    cv.fill(hm, BLACK, coat(nx, ny, nz, kd=0.36, ks=0.62, power=14.0), 'black',
            strands(np.arctan2(Y - 8, X), 2.5, 3) * 0.09)

    # where the face meets the ears: the ear in the face's shadow, the cheek's
    # edge catching the key light on the lit side
    edge, ox, oy = pk.outward(hm)
    pad = np.pad(hm, 1)
    beside = np.zeros_like(hm)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            beside |= pad[1 + dy:65 + dy, 1 + dx:65 + dx]
    ear_shadow = beside & ~hm & cv.on & (Y > -8)
    cv.col[ear_shadow] = BLACK.ramp[0]
    lit_edge = edge & (ox < -0.3) & (Y > -6) & (Y < 12)
    for (y, x) in zip(*np.nonzero(lit_edge)):
        cv.col[y, x] = BLACK.ramp[min(len(BLACK.ramp) - 1, max(3, cv.band[y, x] + 2))]

    pk.fill_holes(cv, BLACK.ramp[1], 'black')
    rim_light(cv, FURS, strength=0.55, reach=0.3)

    # mouth: open in a pant; the upper lips' edges curve up and back in a
    # smile, a sheen along each, dark below
    out = pant(k)
    for side in (-1, 1):
        for i in range(24):
            t = i / 23
            mx, my = side * (1.6 + 6.0 * t), 14.2 + 0.4 * out - 2.8 * t ** 1.6
            x, y = view.px(mx, my)
            cv.put(x, y, BLACK.ramp[0], 'black')
            if t < 0.85:
                cv.put(x, y - 1, BLACK.ramp[4 if side < 0 else 3], 'black')
    mouth = (ellipse_r(X, Y, 0, 14.6 + 0.4 * out, 4.2, 1.9 + 0.5 * out) < 1)
    cv.fill(mouth & hm, Fur(['#1A0C10']), np.zeros(X.shape), 'mouth')
    # the tongue hangs from the mouth, drawn by hand for each view; it goes
    # a pixel further out on each pant
    full = TONGUE_ART if view.art else TONGUE_FACE
    rows = full if out > 0.5 else full[:-2] + full[-1:]
    tx, ty = view.px(0, 14.4)
    pk.stamp(cv, tx - len(rows[0]) // 2, ty, rows, TONGUE_KEYS, 'tongue')

    # nose: broad and black, ringed darker against the muzzle, a wet shine on top
    nose = (ellipse_r(X, Y, 0, 7.4, 4.3, 2.8) < 1) & (Y < 7.4 + 2.5 - 0.5 * np.abs(X))
    ring = (ellipse_r(X, Y, 0, 7.4, 4.3 + 1.0 / s, 2.8 + 1.0 / s) < 1) & ~nose & (Y < 8.2)
    cv.fill(ring, BLACK, np.zeros(X.shape), 'black')
    cv.fill(nose, NOSE, np.clip(0.48 - 0.16 * (Y - 6.0), 0, 1), 'nose')
    for side in (-1, 1):
        nos = ellipse_r(X, Y, side * 2.1, 8.4, 1.2, 0.8) < 1
        cv.fill(nos & nose, NOSE, np.zeros(X.shape), 'nose')
    gx, gy = view.px(-1.6, 5.9)
    cv.put(gx, gy, '#D8DEE8', 'nose')
    if view.art:
        cv.put(gx + 1, gy, '#9AA6BA', 'nose')

    # eyes
    pattern = EYE_ART if view.art else EYE_FACE
    w, h = len(pattern[0]), len(pattern)
    lx0 = int(round(view.cx - 7.4 * s - w / 2))
    y0 = int(round(view.cy + 0.4 * s - h / 2))
    for x0 in (lx0, int(2 * view.cx - lx0 - w)):
        eye(cv, x0, y0, BROWN, pattern, open_=keyed(k, BLINK), lid=lid)


def backdrop(centre, top=None):
    return pk.studio('#2C1A0E', '#7A4C22', '#D09048', centre, 30, top=top)


BACK_FACE = backdrop((30, 44), top='#3A2412')
BACK_ART = backdrop((30, 28))

if __name__ == '__main__':
    pk.main(SLUG, draw, FACE, ART, BACK_FACE, BACK_ART, TEXT, META, 190, '#2C1A0E', frames=(0, 2, 8, 12))
