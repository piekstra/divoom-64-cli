"""@best-friends: the library's black cocker spaniel and grey and white tuxedo
cat curled up together on a rust velvet sofa in warm lamplight, a throw
cushion printed with small hearts behind them. They are the two portraits'
animals: their coats, eyes, noses and head shapes come from
`cocker_spaniel.py` and `tuxedo_cat.py`. The spaniel lies with its chin on its
paws, its long ears falling to the cushion and its body running away to the
right; the cat lies curled in the crook of it, its head leaning on the dog's
cheek. The dog sighs: its back rises, its brows lift, and on the slow
out-breath its eyes droop shut and open again. The cat's tail flicks once
across the cushion, then it gives a slow blink."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portrait_kit as pk  # noqa: E402
from portrait_kit import (N, Fur, View, dome, smax, ellipse_r, normals, lambert, locks, strands,  # noqa: E402
                          eye, rim_light, keyed)
import cocker_spaniel as dog  # noqa: E402  the same dog: its coat, nose, eyes and head
import tuxedo_cat as cat  # noqa: E402  the same cat: its coat, markings, eyes and head

SLUG = 'best-friends'
TEXT = dog.TEXT  # the spaniel's clock and date: this backdrop is warm like its amber one
META = {"title": "Best Friends", "category": "nature",
        "description": "A black cocker spaniel and a grey and white tuxedo cat curl up together on the sofa "
                       "in warm lamplight; the dog sighs and the cat flicks its tail. "
                       "#loveyourpetday #dogandcat #pixelart"}

FRAMES = 20
SPEED_MS = 200

BLACK, GREY, WHITE, PINK = dog.BLACK, cat.GREY, cat.WHITE, cat.PINK
FURS = {'black': BLACK, 'grey': GREY, 'white': WHITE}

# The group is drawn in the dog's model space (its eye midpoint at 0, 0). The
# cat's model space sits at CAT_AT in dog units, CAT_K of a dog unit to its
# own, its head tilted TILT radians toward the dog.
CAT_AT = (25.5, 10.0)
CAT_K = 0.68
TILT = -0.16

ART = View(21, 26, 0.90, art=True)
FACE = View(23, 39.5, 0.67)


def cat_view(view):
    return View(view.cx + CAT_AT[0] * view.s, view.cy + CAT_AT[1] * view.s, view.s * CAT_K, view.art)


# ---------------------------------------------------------------- the dog

def hump_h(X, Y):
    """The dog's back behind the cat: from behind its head its body runs away
    to the right, and the cat lies curled in the crook of it."""
    h = smax(smax(dome(X, Y, 9, -1, 10, 9, 9), dome(X, Y, 25, 1, 14, 10, 10), 5),
             dome(X, Y, 47, 6, 23, 11, 10), 5)
    return h + locks(X + 0.5 * Y, Y, 6.5, 0.45, 9.0, 61, groove=0.35)


def paws_h(X, Y):
    return np.maximum(dome(X, Y, -6.2, 20.2, 5.4, 3.7, 5), dome(X, Y, 6.2, 20.4, 5.4, 3.7, 5))


def chest_h(X, Y):
    """The chest between the forelegs, under the chin, in shadow."""
    return dome(X, Y, 0, 16.5, 11, 5.5, 6)


OUT = 1.0


def ear_h(side, s):
    lw, wl = 5.0 / s, 9.0 / s

    def f(x, y):
        xs = side * x - splay(y)
        pad = dome(xs, y, 15.8 + OUT, 13.0, 8.5, 20.0, 8)
        return pad + locks(xs - 10.0 - 0.18 * y, y, lw, 0.8, wl, 40 + side, groove=0.7)
    return f


def splay(y):
    """How far an ear's hair spreads out on the cushion as it falls."""
    return 2.5 * np.clip((y - 16) / 12, 0, None) ** 1.6


def ear(X, Y, side, s):
    Xs = side * X - OUT - splay(Y)
    wob = 0.55 * np.sin(Y * 0.85 + side * 0.6) + 0.35 * np.sin(Y * 1.7 + 1.3)
    Xw = Xs - wob * np.clip((Y + 2) / 10, 0, 1)
    h = smax(smax(dome(Xw, Y, 13.6, 1.5, 4.4, 9.0, 6),
                  dome(Xw, Y, 15.6, 12.5, 6.8, 11.5, 8), 3),
             dome(Xw, Y, 16.2, 22.5, 7.4, 8.0, 7), 3)
    hem = strands(math.pi / 2, 3, 21 + (side > 0)) * 3.0
    m = (h > 0) & (Y < 29.0 + hem)
    nx, ny, nz = normals(ear_h(side, s), X, Y)
    return m, dog.coat(nx, ny, nz)


# the art version uses the portrait's own face-version eye (drawn for scale
# 0.80, close to this one); the face version a smaller one in its likeness
DOG_EYE_FACE = [".rrrr.",
                "rtgppr",
                "rmpppr",
                "rllplr",
                ".rwwr."]


def draw_dog(view, k, under):
    """The dog on its own canvas: back, chest, paws, ears and head."""
    cv = pk.Canvas(under)
    X, Y = view.model()
    s = view.s
    rise = breath(k)

    # back and shoulder; the breath lifts them a whole pixel, rigidly
    hc = pk.Canvas()
    hm = hump_h(X, Y) > 0
    nx, ny, nz = normals(hump_h, X, Y)
    hc.fill(hm, BLACK, dog.coat(nx, ny, nz, kd=0.22, ks=0.5) - 0.06, 'black', strands(0.5, 3, 5) * 0.05)
    lift_paste(cv, hc, int(round(rise)))

    # the chest between the forelegs, and the paws under the chin
    cm = chest_h(X, Y) > 0
    nx, ny, nz = normals(chest_h, X, Y)
    cv.fill(cm, BLACK, dog.coat(nx, ny, nz, kd=0.2, ks=0.3) - 0.04, 'black', strands(math.pi / 2, 3, 4) * 0.05)
    pm = paws_h(X, Y) > 0
    nx, ny, nz = normals(paws_h, X, Y)
    cv.fill(pm, BLACK, dog.coat(nx, ny, nz, kd=0.42, ks=0.7, base=0.14), 'black', strands(math.pi / 2, 2, 9) * 0.05)

    # ears
    for side in (-1, 1):
        m, ev = ear(X, Y, side, s)
        cv.fill(m, BLACK, ev, 'black', strands(math.pi / 2 + side * 0.3, 3, 7 + side) * 0.05)

    # head
    hh = dog.head_h(X, Y)
    head = hh > 0
    nx, ny, nz = normals(dog.head_h, X, Y)
    # the muzzle a little shinier than in the portrait, so the face still
    # reads at this size without the tongue to anchor it
    sheen = np.clip(1 - ellipse_r(X, Y, -1.5, 5.0, 6.5, 4.5), 0, 1)
    cv.fill(head, BLACK, dog.coat(nx, ny, nz, kd=0.36, ks=0.62 + 0.5 * sheen, power=14.0) + 0.05 * sheen, 'black',
            strands(np.arctan2(Y - 8, X), 2.5, 3) * 0.09)
    # the head's shadow on the ears and paws round it
    pad = np.pad(head, 1)
    beside = np.zeros_like(head)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            beside |= pad[1 + dy:65 + dy, 1 + dx:65 + dx]
    cv.col[beside & ~head & cv.on & (Y > -8)] = BLACK.ramp[0]
    # toes: two grooves on each paw
    for px_ in (-7.9, -4.5, 4.5, 7.9):
        x, y = view.px(px_, 22.2)
        cv.put(x, y, BLACK.ramp[0], 'black')
    pk.fill_holes(cv, BLACK.ramp[1], 'black')
    return cv


def dog_features(cv, view, k):
    X, Y = view.model()
    s = view.s
    # closed mouth: the line of the lips along the flews
    for side in (-1, 1):
        for i in range(16):
            t = i / 15
            x, y = view.px(side * (0.4 + 6.4 * t), 13.4 - 1.8 * t ** 1.6)
            cv.put(x, y, BLACK.ramp[0], 'black')
    for yy in (10.2, 11.4, 12.6):
        x, y = view.px(-0.3, yy)
        cv.put(x, y, BLACK.ramp[0], 'black')
    # nose
    nose = (ellipse_r(X, Y, 0, 7.4, 4.3, 2.8) < 1) & (Y < 7.4 + 2.5 - 0.5 * np.abs(X))
    ring = (ellipse_r(X, Y, 0, 7.4, 4.3 + 1.0 / s, 2.8 + 1.0 / s) < 1) & ~nose & (Y < 8.2)
    cv.fill(ring, BLACK, np.zeros(X.shape), 'black')
    cv.fill(nose, dog.NOSE, np.clip(0.48 - 0.16 * (Y - 6.0), 0, 1), 'nose')
    gx, gy = view.px(-1.6, 5.9)
    cv.put(gx, gy, '#D8DEE8', 'nose')
    if view.art:
        cv.put(gx + 1, gy, '#9AA6BA', 'nose')
    # eyes
    pattern = dog.EYE_FACE if view.art else DOG_EYE_FACE
    w, h = len(pattern[0]), len(pattern)
    lx0 = int(round(view.cx - 7.4 * s - w / 2))
    y0 = int(round(view.cy + 0.4 * s - h / 2)) - brows(k)
    for x0 in (lx0, int(2 * view.cx - lx0 - w)):
        eye(cv, x0, y0, dog.BROWN, pattern, open_=keyed(k, DOG_EYES), lid=dog.lid)


# ---------------------------------------------------------------- the cat

def cat_body_h(X, Y):
    """The cat curled on the seat: its chest under its chin, its flank and
    haunch running back to the right against the dog."""
    chest = dome(X, Y, 0, 22, 12, 9, 11)
    flank = dome(X, Y, 14, 23, 22, 12.5, 11)
    return smax(chest, flank, 4)


def cat_paws(X, Y):
    return [ellipse_r(X, Y, px_, py_, 3.4, 2.4) < 1 for px_, py_ in ((-4.4, 30.4), (4.2, 30.8))]


# the tail's tip, from where it starts to curl (cat units), at rest and
# through the flick: out along the cushion toward the dog's paw, up at the
# far end, swung back past the cat's own paws, and down again
TIP = {
    'rest': [(-9.0, 35.0), (-13.0, 34.2), (-16.0, 32.0)],
    'out': [(-9.0, 35.2), (-15.0, 35.4), (-21.0, 34.6)],
    'up': [(-9.0, 35.2), (-15.0, 34.6), (-19.5, 30.0)],
    'back': [(-9.0, 35.0), (-12.0, 33.2), (-12.5, 29.0)],
}


def cat_tail_pts(k):
    """The tail comes round from behind the haunch and lies along the front
    of the cushion below the paws, its tip curled up by the dog's paw."""
    return [(33, 27), (31, 33), (21, 36.5), (6, 37.0)] + TIP[keyed(k, FLICK)]


def dilate1(m):
    """A mask grown by one pixel each way."""
    pad = np.pad(m, 1)
    out = np.zeros_like(m)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            out |= pad[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
    return out


def draw_cat(view, k, under):
    """The cat on its own canvas: body, paws, tail, ears and head. Its head
    is drawn in coordinates turned by TILT, so it leans toward the dog."""
    cv = pk.Canvas(under)
    Xb, Yb = view.model()
    # body: grey flank, the white bib down the chest, white paws tucked in front
    bm = cat_body_h(Xb, Yb) > 0
    nx, ny, nz = normals(cat_body_h, Xb, Yb)
    v = lambert(nx, ny, nz) - 0.010 * np.clip(Yb - 20, 0, None)
    j = strands(math.pi / 2, 2.5, 13) * 1.0
    bib = np.abs(Xb + j - 0.3) < 5.0 + 0.32 * np.clip(Yb - 15, 0, None)
    jit = strands(math.pi / 2, 3, 5) * 0.16
    cv.fill(bm & ~bib, GREY, v * 0.95, 'grey', jit)
    cv.fill(bm & bib, WHITE, v - 0.12, 'white', jit * 0.6)
    paws = cat_paws(Xb, Yb)
    for pm in paws:
        top = np.roll(pm, -1, axis=0) & ~pm & bm
        cv.fill(top, WHITE, np.full(Xb.shape, 0.2), 'white')
    for i, pm in enumerate(paws):
        pv = np.full(Xb.shape, 0.84 - 0.10 * i) - 0.06 * np.clip(Yb - 30, 0, None)
        cv.fill(pm, WHITE, pv, 'white')
    # tail, round the front along the cushion
    m, lit = pk.stroke(Xb, Yb, cat_tail_pts(k), 3.4, 2.7)
    crevice = dilate1(m) & ~m & cv.on
    cv.fill(crevice, GREY, np.zeros(Xb.shape), 'grey')
    cv.fill(m, GREY, lit + 0.06, 'grey', strands(-math.pi / 2, 2, 17) * 0.12)

    # head, tilted toward the dog
    X, Y = pk.rotate(Xb, Yb, 0, 2, TILT)
    for side in (-1, 1):
        outer, inner, Xr, Yr = cat.ear(X, Y, side, 0.0)
        ev = np.clip(0.58 - side * 0.16 - (Yr + 14) * 0.010, 0, 1)
        cv.fill(outer & ~inner, GREY, ev, 'grey', strands(-math.pi / 2, 2, 7) * 0.12)
        iv = np.clip(0.62 - 0.025 * (Yr + 10) - (side == 1) * 0.14, 0, 1)
        cv.fill(inner, PINK, iv, 'pink', strands(-math.pi / 2.4 * side, 2, 9) * 0.25)
    hm = cat.head_h(X, Y) > 0
    nx, ny, nz = normals(lambda a, b: cat.head_h(*pk.rotate(a, b, 0, 2, TILT)), Xb, Yb)
    v = lambert(nx, ny, nz)
    jit = strands(np.arctan2(Y - 7, X), 2.5, 3) * 0.14
    wh = cat.white_head(X, Y)
    cv.fill(hm & ~wh, GREY, v, 'grey', jit)
    cv.fill(hm & wh, WHITE, v - 0.02, 'white', jit)
    pk.fill_holes(cv, GREY.ramp[1], 'grey')
    return cv


CAT_EYE_ART = [".rrr.",
               "rtptr",
               "rgpmr",
               "rlplr",
               ".rlr."]
CAT_EYE_FACE = [".rrr.",
                "rgpmr",
                "rlplr",
                ".rrr."]


def head_px(view, mx, my):
    """The panel pixel of a point on the cat's tilted head (cat model units)."""
    c, sn = math.cos(TILT), math.sin(TILT)
    dx, dy = mx, my - 2
    return view.px(c * dx - sn * dy, sn * dx + c * dy + 2)


def cat_features(cv, view, k):
    Xb, Yb = view.model()
    X, Y = pk.rotate(Xb, Yb, 0, 2, TILT)
    nose = pk.tri_sdf(X, Y, (-2.5, 5.7), (2.5, 5.7), (0, 8.5)) - 0.3 < 0
    cv.fill(nose, PINK, np.clip(0.95 - (Y - 5.4) * 0.28, 0, 1), 'nose')
    mx, my = head_px(view, 0, 9.4)
    cv.put(mx, my, '#8A7E88')
    if view.art:
        cv.put(mx - 1, my + 1, '#8A7E88')
        cv.put(mx + 1, my + 1, '#8A7E88')
    pattern = CAT_EYE_ART if view.art else CAT_EYE_FACE
    w, h = len(pattern[0]), len(pattern)
    for side in (-1, 1):
        ex, ey = head_px(view, side * 8.2, 0.3)
        eye(cv, ex - w // 2, ey - h // 2, cat.GOLD, pattern, open_=keyed(k, CAT_BLINK), lid=cat.lid)
    # whiskers: one a side, out past the cheeks
    for side in (-1, 1):
        x0, y0 = head_px(view, side * 7.0, 10.0)
        x1, y1 = head_px(view, side * 22.0, 9.0 + 1.5 * side)
        pts = pk.line_points(x0, y0, x1, y1)[1:]
        for j, (x, y) in enumerate(pts):
            if 0 <= x < 64 and 0 <= y < 64:
                if cv.on[y, x] and cv.coat[y, x] == 'white':
                    continue
                fade = 1 - j / len(pts)
                cv.blend(x, y, '#F2EEE8', (0.55 if cv.on[y, x] else 0.75) * (0.4 + 0.6 * fade), 'whisker')


# ---------------------------------------------------------------- timing (20 frames)

# The story, 20 frames at 200 ms (4 s): the dog breathes in deep, its back
# rising two pixels and its brows lifting; it holds, then lets the breath out
# slowly, the back settling a pixel at a time while its eyes droop shut and
# open again. The sigh stirs the cat: the tip of its tail flicks once across
# the cushion, and then it gives a slow blink. Four frames of stillness close
# the loop.
BREATH = {0: 0, 1: 1, 2: 2, 5: 1, 8: 0}  # pixels the dog's back is lifted
BROWS = {0: 0, 2: 1, 5: 0}  # pixels the dog's eyes are lifted
DOG_EYES = {0: 1.0, 5: 0.6, 6: 0.0, 9: 0.5, 10: 1.0}
# the tail tip's pose (TIP); the tip holds 'up' two frames so that no pixel
# along it goes on, off and on again in under 0.5 s
FLICK = {0: 'rest', 8: 'out', 9: 'up', 11: 'back', 12: 'rest'}
CAT_BLINK = {0: 1.0, 12: 0.6, 13: 0.2, 14: 0.0, 16: 0.45, 17: 1.0}


def breath(k):
    return keyed(k, BREATH)


def brows(k):
    return keyed(k, BROWS)


def lift_paste(cv, other, dy):
    """Draw `other` on cv, and again moved up dy whole pixels, so a shape grows
    upward rigidly (a back rising with a breath) without its texture swimming."""
    cv.paste(other)
    if dy <= 0:
        return
    up = pk.Canvas()
    up.col[:-dy] = other.col[dy:]
    up.on[:-dy] = other.on[dy:]
    up.coat[:-dy] = other.coat[dy:]
    up.band[:-dy] = other.band[dy:]
    cv.paste(up)


# ---------------------------------------------------------------- the frame

def draw(cv, view, k):
    cview = cat_view(view)
    d = draw_dog(view, k, cv.under)
    c = draw_cat(cview, k, cv.under)
    cv.paste(d)
    cv.paste(c)
    # where the cat lies against the dog: the dog's fur in its shadow right
    # round it, and the cat's edge lit from behind, so its outline stays clear
    dog_only = d.on & ~c.on
    cv.col[dilate1(c.on) & dog_only] = BLACK.ramp[0]
    edge, ox, oy = pk.outward(c.on)
    hit = edge & (ox * pk.RIM[0] + oy * pk.RIM[1] > 0.3) & dilate1(dog_only)
    for name, fur in (('grey', GREY), ('white', WHITE)):
        m = hit & (cv.coat == name)
        cv.col[m] = cv.col[m] + (fur.rim - cv.col[m]) * 0.35
    rim_light(cv, FURS, strength=0.55, reach=0.3)
    dog_features(cv, view, k)
    cat_features(cv, cview, k)


# ---------------------------------------------------------------- the sofa

# Rust velvet in lamplight: the back cushions and the seat, banded on a ramp
# like the fur; the wall above the sofa dim; a cream throw cushion in the
# corner behind the dog with a small print of rose hearts.
VELVET = Fur(['#2A140E', '#3C1D14', '#52281A', '#6A3522', '#85452B', '#A35936', '#C27444'])
CREAM = Fur(['#4A382C', '#66503F', '#846A53', '#A2866A', '#BC9F7F', '#CDB28F'])
ROSE = ['#6E3C3E', '#844648', '#9C5254', '#B46262', '#C47070', '#D07E7C']
WALL = ('#24120C', '#4A2616', '#8A5230')  # edge, mid, the lamp's glow
SEAT = 15.0   # where the seat meets the back, dog units
FRONT = 38.5  # the seat cushion's front edge

# per version: the top of the sofa's back, the seam between its two back
# cushions, the lamp's light on the sofa (x, y, radius) and on the wall (x, y,
# radius, strength), the throw cushion (centre, half sizes, turn)
LAYOUT = {
    'art': {'back': 7, 'seam': 46, 'lamp': (4, 0, 30), 'wall': (2, 2, 34, 0.75),
            'throw': (6.0, 15.5, 10.5, 9.5, -0.22)},
    'face': {'back': 27, 'seam': 46, 'lamp': (-6, 30, 34), 'wall': (2, 30, 50, 0.6),
             'throw': (5.0, 37.0, 8.0, 7.5, -0.22)},
}

HEART_ROWS = ["x.x", "xxx", ".x."]


def sofa(view, lay):
    """The backdrop as a 64x64x3 array."""
    out = np.zeros((N, N, 3))
    crease = view.cy + SEAT * view.s
    front = view.cy + FRONT * view.s
    lx, ly, lr = lay['lamp']
    for y in range(N):
        for x in range(N):
            if y < lay['back']:
                # the wall above the sofa: dim, warmer toward the sofa and the lamp
                wx, wy, wr, ws = lay['wall']
                t = 0.3 * (y / lay['back']) ** 1.5 + ws * pk.ease(1 - math.hypot(x + 0.5 - wx, y + 0.5 - wy) / wr)
                c = pk.mix(WALL[0], WALL[1], min(1.0, t / 0.6)) if t < 0.6 else \
                    pk.mix(WALL[1], WALL[2], min(1.0, (t - 0.6) / 0.6))
                out[y, x] = c
                continue
            light = 0.25 + 0.55 * math.exp(-((x - lx) ** 2 + ((y - ly) * 0.8) ** 2) / (2 * (lr * 1.25) ** 2))
            if y + 0.5 < crease:
                # a back cushion: its rounded top edge catches the lamp, its ends
                # and its foot fall into shadow
                left = x < lay['seam']
                x0, x1 = (-6, lay['seam']) if left else (lay['seam'], 70)
                u = (x + 0.5 - x0) / (x1 - x0)
                t = (y - lay['back']) / max(1.0, crease - lay['back'])
                v = light + 0.10 * (1 - t) - 0.16 * t * t - 0.22 * max(0.0, abs(2 * u - 1) - 0.7) / 0.3
                if y == lay['back']:
                    v += 0.18
                if abs(x + 0.5 - lay['seam']) < 1:
                    v -= 0.12
            else:
                # the seat, facing up to the lamp; a shadow along the crease
                t = (y + 0.5 - crease)
                v = light + 0.12 - 0.22 * math.exp(-t / 1.6)
                if y + 0.5 > front:
                    v = (light + 0.25) if y + 0.5 - front < 1 else light - 0.22
            v += (pk.hash2(x, y, 5) - 0.5) * 0.03
            out[y, x] = VELVET.colour(int(VELVET.index(np.clip(v, 0, 1))))
    throw(out, view, lay)
    return np.round(out / 3) * 3


def throw(out, view, lay):
    """The throw cushion: a puffy square leaning in the corner, lit from the
    lamp, with a few small hearts printed on it."""
    cx, cy, rx, ry, ang = lay['throw']
    X, Y = np.meshgrid(np.arange(N) + 0.5, np.arange(N) + 0.5)
    U, V = pk.rotate(X, Y, cx, cy, ang)
    du, dv = (U - cx) / rx, (V - cy) / ry
    r = (np.abs(du) ** 3.5 + np.abs(dv) ** 3.5) ** (1 / 3.5)
    m = r < 1
    h = np.sqrt(np.clip(1 - r ** 4, 0, 1))
    hx = np.gradient(h, axis=1)
    hy = np.gradient(h, axis=0)
    ln = np.sqrt(hx * hx + hy * hy + 0.02)
    nx, ny, nz = -hx / ln, -hy / ln, 0.14 / ln
    v = lambert(nx, ny, nz) * 0.9 + 0.04
    band = np.zeros((N, N), int)
    for y, x in zip(*np.nonzero(m)):
        band[y, x] = int(CREAM.index(v[y, x]))
        out[y, x] = CREAM.colour(band[y, x])
    # hearts on a staggered grid in the cushion's own coordinates
    for i in range(-3, 4):
        for j in range(-3, 4):
            hu = cx + i * 7.0 + (3.5 if j % 2 else 0)
            hv = cy + j * 6.5 - 1
            ca, sa = math.cos(ang), math.sin(ang)
            px_ = cx + ca * (hu - cx) - sa * (hv - cy)
            py_ = cy + sa * (hu - cx) + ca * (hv - cy)
            x0, y0 = int(round(px_ - 1.5)), int(round(py_ - 1.5))
            cells = [(x0 + xx, y0 + yy) for yy, row in enumerate(HEART_ROWS) for xx, c in enumerate(row) if c == 'x']
            if all(0 <= x < N and 0 <= y < N and m[y, x] and r[y, x] < 0.82 for x, y in cells):
                for x, y in cells:
                    out[y, x] = pk.rgb(ROSE[band[y, x]])


def backdrop(view, lay):
    arr = sofa(view, lay)

    def fn(x, y):
        return tuple(int(v) for v in arr[y, x])
    return fn


BACK_FACE = backdrop(FACE, LAYOUT['face'])
BACK_ART = backdrop(ART, LAYOUT['art'])


# ---------------------------------------------------------------- loop checks

MAX_HZ = 2.0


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


def loop_checks(slug=SLUG, delta=12):
    """For the built face and art version: how many pixels change at each
    step of the loop (the last is the seam, the last frame into the first), the
    fastest any pixel brightens and dims (movement included) against MAX_HZ,
    and the colours each layer and the whole picture use. Returns the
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
        per_layer = [len(layer.get('legend', {})) for layer in sc['layers']]
        shown = len({tuple(c) for f in fr for c in f.reshape(-1, 3)})
        print(f'{name} colours: layers {per_layer}, on the panel {shown}')
    print('loop checks:', problems or 'clean')
    return problems


# The key moments: rest, the breath in, the dog's eyes shut, the tail's tip
# up, the cat's eyes shut.
KEY = (0, 2, 6, 9, 14)
KEY_NAMES = ('rest', 'breath in', 'dog eyes shut', 'tail up', 'cat eyes shut')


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


# ---------------------------------------------------------------- command line

def main():
    """With no argument, build the design, run every check and write the key
    moments' zooms beside the previews; `quick` draws
    frames at 8x in Python and `zoom` the animals at 12x, to the scratch
    folder, without building."""
    what = sys.argv[1] if len(sys.argv) > 1 else 'build'
    d = pk.scratch_dir('portraits')
    if what in ('quick', 'zoom'):
        frames = [int(a) for a in sys.argv[2:]] or list(KEY)
        for name, view, back, crop in (('face', FACE, BACK_FACE, (2, 24, 64, 64)),
                                       ('art', ART, BACK_ART, (0, 6, 64, 62))):
            print(pk.quick(draw, view, back, n=FRAMES, frames=frames, scale=8 if what == 'quick' else 12,
                           crop=crop if what == 'zoom' else None,
                           path=os.path.join(d, f'{SLUG}-{name}{"-zoom" if what == "zoom" else ""}.png')))
    elif what == 'build':
        pk.build(SLUG, draw, FACE, ART, BACK_FACE, BACK_ART, TEXT, META, frames=FRAMES, speed_ms=SPEED_MS,
                 background=WALL[0])
        loop_checks()
        zooms()
    else:
        sys.exit(f'usage: {os.path.basename(sys.argv[0])} [build | quick [frame...] | zoom [frame...]]  '
                 '(build is the default)')


if __name__ == '__main__':
    main()
