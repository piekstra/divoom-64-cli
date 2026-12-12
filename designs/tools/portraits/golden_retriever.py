"""@golden-retriever: a golden retriever, head and shoulders, in a warm studio
portrait against a soft teal backdrop. A broad skull with a gentle stop, a
long cream-gold muzzle, ears set high and hanging to the jaw line in a deeper
red-gold with wavy feathered fringes, a full ruff of wavy cream feathering,
deep gold at the back of the neck and the shoulders, warm brown almond eyes
with catchlights, a broad black nose, and the mouth open in the retriever's
smile, the lips curving up at the corners, a pink tongue lolling. Its head
is turned a little to the viewer's left and tipped, toward a fluorescent
yellow-green tennis ball at its paws. It pants (the jaw and tongue bob, the
chest rises), its eyes flick down to the ball and back, its near ear lifts,
and it blinks."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portrait_kit as pk  # noqa: E402
from portrait_kit import (N, Fur, Iris, View, dome, smax, bump, ellipse_r, normals, lambert, gloss,  # noqa: E402
                          locks, strands, eye, rim_light, keyed)

SLUG = 'golden-retriever'
TEXT = ('#FFF6E4', '#FFD88E')
META = {"title": "Golden Retriever", "category": "nature",
        "description": "A golden retriever sits for its portrait with a big grin and its tongue out, "
                       "a tennis ball at its paws. #dog #goldenretriever #pixelart"}

FRAMES = 16
SPEED_MS = 170

# The coat from shadow to cream: deep red-brown in the shadows, a rich gold
# in the light, cream where the key light catches the muzzle and the
# feathering. The back of the neck and the shoulders sit lower on it, the
# muzzle, brows and ruff higher. The ears have their own deeper red-gold.
GOLD = Fur(['#2A140A', '#48230C', '#6A3410', '#8E4815', '#B0601A', '#C87A24', '#DC9533',
            '#E9AE4A', '#F2C66C', '#F8DA94', '#FDECC2'], rim='#FFE6AE')
RED = Fur(['#28120A', '#46200C', '#682E10', '#8C4014', '#AC5418', '#C46A20', '#D6842C',
           '#E39E40', '#ECB458'], rim='#FFDCA4')
NOSE = Fur(['#0C0908', '#191312', '#2A2220', '#463B38', '#776A66'])
BROWN = Iris(top='#2E1609', mid='#6A3818', low='#A2662E', pupil='#080504', rim='#160C07', lower='#4A2C18',
             glint='#FFFFFF')
FURS = {'gold': GOLD, 'ear': RED}
TONGUE = {'d': '#7E2A3E', 's': '#BA4C64', 't': '#DC7286', 'T': '#F2A0AC', 'g': '#C25A70'}
MOUTH = '#36101A'
LIP = '#1C0E0A'
BALL = Fur(['#4E6A0C', '#789A12', '#A2C21C', '#C2DE2A', '#D8F03E', '#ECFA7A'])
SEAM = ('#F6F8EC', '#C9D0B4')
SEAM_ANGLE = -0.7  # which way from the ball's centre the seam's circle lies, radians

FACE = View(34, 39.4, 0.84)
ART = View(34, 18.0, 1.04, art=True)

# The pose: the head turned TURN radians toward the viewer's left, so the
# muzzle and the eyes shift left of the skull by their depth, and tipped TILT
# radians about the muzzle, its crown toward the viewer's right.
# The whole head (skull, ears, jaw, mouth, nose and eyes) is drawn in the
# tipped head's own units, through head_xy and head_px.
TURN = 0.26
CT, ST = math.cos(TURN), math.sin(TURN)
TILT = 0.15
PIVOT = (0.0, 10.0)


def tx(x, z):
    """Where a head point at x, z units toward the viewer, lands across once turned."""
    return x * CT - z * ST


def head_xy(X, Y):
    """Panel model coordinates to the tipped head's own."""
    return pk.rotate(X, Y, PIVOT[0], PIVOT[1], TILT)


def head_px(view, mx, my):
    """The panel pixel of a point on the tipped head (head units)."""
    c, s = math.cos(TILT), math.sin(TILT)
    dx, dy = mx - PIVOT[0], my - PIVOT[1]
    return view.px(PIVOT[0] + c * dx - s * dy, PIVOT[1] + s * dx + c * dy)


# ---------------------------------------------------------------- shapes (head units)

# where the face's features sit down the head (head units below the eyes)
NOSE_Y = 13.0    # the nose's centre: a long muzzle, foreshortened
MOUTH_TOP = 18.2  # the upper lip's lowest point, under the nose
MOUTH_LOW = 22.2  # the lower lip's, with the jaw shut as far as it goes in the pant
EYE_X = 8.0       # each eye's distance from the middle, before the turn


def head_h(X, Y):
    """The head without its lower jaw: a broad skull, full cheeks, a long
    broad muzzle (foreshortened, the nose well below the eyes), the upper
    lips hanging at its sides, and a gentle stop between the brows."""
    # the skull broad and fairly flat on top, wider than it is tall
    skull = dome(X, Y, tx(0, 0), -3.0, 15.4, 11.2, 14)
    cheeks = dome(X, Y, tx(0, 3), 4.8, 14.6, 9.6, 12)
    muzzle = dome(X, Y, tx(0, 11), 11.2, 8.6, 9.0, 16)
    flews = np.maximum(dome(X, Y, tx(-5.2, 9), 16.2, 5.4, 3.0, 7), dome(X, Y, tx(5.2, 9), 16.2, 5.4, 3.0, 7))
    h = smax(smax(smax(skull, cheeks, 4), muzzle, 4), flews, 2)
    stop = dome(X, Y, tx(0, 10), -0.4, 1.8, 3.0, 0.6)
    return np.where(h > 0, h - np.clip(stop, 0, None), h)


def jaw_h(X, Y):
    """The lower jaw and chin under the open mouth."""
    return dome(X, Y, tx(0, 8), 21.2, 6.8, 4.6, 7)


def chest_h(X, Y):
    """The neck's full ruff under the head, widening into the chest and low
    shoulders."""
    neck = dome(X, Y, -1.0, 26, 17.5, 15, 14)
    chest = dome(X, Y, 0, 46, 30, 17, 13)
    h = smax(neck, chest, 6)
    # long feathering: wavy locks fanning out from the breastbone, deep grooves between them
    return h + locks(X - 0.12 * X * np.clip(Y - 18, 0, None) / 10 + 2.0, Y, 3.8, 0.6, 8.0, 31, groove=0.45)


EAR_X = {-1: -16.6, 1: 15.0}  # each ear's centre across, before the turn
EAR_Z = {-1: -5.0, 1: -2.0}
EAR_HEM = 21.0  # where the ear's fringe ends, about the jaw line


def ear_h(X, Y, side):
    """One folded ear's height (side -1 the far, left one; 1 the near, right
    one): a long rounded triangle of leather set high on the side of the
    skull and folded over there, hanging beside the cheek to the jaw line,
    its hair in wavy locks."""
    ox = tx(EAR_X[side], EAR_Z[side])
    k = 1.0 if side > 0 else 0.8  # the far ear foreshortened
    xs = side * (X - ox) / k  # across the ear, outward positive
    wob = 0.5 * np.sin(Y * 1.1 + side) + 0.3 * np.sin(Y * 2.3 + 0.7)
    xw = xs - wob * np.clip((Y + 2) / 8, 0, 1) * np.clip(xs, 0, 1)
    d = pk.tri_sdf(xw, Y, (-3.4, -11.4), (2.8, -9.0), (1.8, 18.6)) - 2.8
    h = np.where(d < 0, 7.0 * np.sqrt(np.clip(-d / 3.5, 0, 1)), d * -1.0)
    fold = dome(xw, Y, -0.4, -10.8, 4.6, 2.2, 1.0)  # the roll where the leather folds over
    # soft locks down the flap, waving more toward the fringe
    hair = locks(xw - 0.10 * Y, Y, 3.0, 0.45, 6.5, 60 + side, groove=0.35) * np.clip((Y + 2) / 12, 0.25, 1)
    return bump(h, fold) + np.where(h > 0, hair, 0), xs


def ear_mask(X, Y, side):
    """An ear's shape, its hem a wavy fringe of feathered strands."""
    h, xs = ear_h(X, Y, side)
    fringe = 1.1 * np.sin(xs * 1.5 + side) + strands(math.pi / 2, 3, 41 + side) * 2.4
    return (h > 0) & (Y < EAR_HEM + fringe), xs


# ---------------------------------------------------------------- shading

FILL = np.array([0.62, -0.15, 0.77])  # a soft fill from the right, so the shadow side stays gold


def coat(nx, ny, nz, base=0.0, kd=0.92, ks=0.12, kf=0.16):
    """A soft gold coat: mostly diffuse, a little sheen where the key light
    falls, and the fill lifting the shadow side to a deep red-gold."""
    fill = np.clip(nx * FILL[0] + ny * FILL[1] + nz * FILL[2], 0, 1)
    return base + kd * lambert(nx, ny, nz, ambient=0.06, wrap=0.25) + ks * gloss(nx, ny, nz, 8.0) + kf * fill


def darken(cv, mask, steps):
    """Move the coat under mask `steps` down its ramp (a crease, a shadow),
    so a shadow stays a coat colour rather than a muddier mix."""
    for name, fur in FURS.items():
        for (y, x) in zip(*np.nonzero(mask & (cv.coat == name))):
            b = cv.band[y, x] if cv.band[y, x] >= 0 else 4
            cv.band[y, x] = max(0, b - steps)
            cv.col[y, x] = fur.colour(cv.band[y, x])


def lid(x, y, fur):
    """An eyelid: the fur round the eye, a little lighter for its curve."""
    return None if fur is None else fur + (GOLD.ramp[7] - fur) * 0.25


def dilate1(m):
    pad = np.pad(m, 1)
    out = np.zeros_like(m)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            out |= pad[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
    return out


def shift_paste(cv, other, dx=0, dy=0, rows=None):
    """Draw `other` on cv moved dx right and dy down by whole pixels, each row
    moved a further rows[y] right: the drawing moves rigidly, so its fur does
    not swim from frame to frame."""
    for y in range(N):
        sy = y + dy
        if not 0 <= sy < N:
            continue
        ddx = dx + (0 if rows is None else int(rows[y]))
        for x in range(N):
            sx = x + ddx
            if other.on[y, x] and 0 <= sx < N:
                cv.col[sy, sx] = other.col[y, x]
                cv.on[sy, sx] = True
                cv.coat[sy, sx] = other.coat[y, x]
                cv.band[sy, sx] = other.band[y, x]


def lift_paste(cv, other, dy):
    """(from best_friends.py) Draw `other` on cv, and again moved up dy whole
    pixels, so a shape grows upward rigidly without its texture swimming."""
    cv.paste(other)
    if dy <= 0:
        return
    up = pk.Canvas()
    up.col[:-dy] = other.col[dy:]
    up.on[:-dy] = other.on[dy:]
    up.coat[:-dy] = other.coat[dy:]
    up.band[:-dy] = other.band[dy:]
    cv.paste(up)


# ---------------------------------------------------------------- hand-drawn parts

# eyes: dark brown almonds, pointed at the corners and rimmed dark, a
# catchlight from the key at the pupil's upper left; `look` versions have
# the pupil toward the ball, at the viewer's lower left, the catchlight where
# it was. The far eye is a column narrower (the turn).
EYE_ART = ["..rrrr.",
           ".rtgppr",
           "rmpppmr",
           ".rllllr",
           "..rrr.."]
EYE_ART_LOOK = ["..rrrr.",
                ".rtgtmr",
                "rpppmmr",
                ".rppllr",
                "..rrr.."]
EYE_ART_FAR = ["..rrr.",
               ".rgppr",
               "rmppmr",
               ".rlllr",
               "..rr.."]
EYE_ART_FAR_LOOK = ["..rrr.",
                    ".rgtmr",
                    "rppmmr",
                    ".rpllr",
                    "..rr.."]
EYE_FACE = ["..rrr.",
            ".rgppr",
            "rmpplr",
            ".rrrr."]
EYE_FACE_LOOK = ["..rrr.",
                 ".rgtmr",
                 "rpplmr",
                 ".rrrr."]
EYE_FACE_FAR = [".rrr.",
                "rgppr",
                "rmplr",
                ".rrr."]
EYE_FACE_FAR_LOOK = [".rrr.",
                     "rgtmr",
                     "rplmr",
                     ".rrr."]

# the tongue: wide and pink, lit from the upper left, a groove down its
# middle; drawn from the upper lip down, a row longer on each pant
TONGUE_ART = ["sTTttgts",
              "sTTttgts",
              "sTtttgts",
              "sTtttgss",
              "stttttss",
              "dsttttsd",
              ".dssssd.",
              "..dddd.."]
TONGUE_FACE = ["sTttgs",
               "sTttgs",
               "stttts",
               "dsttsd",
               ".dssd.",
               "..dd.."]


def ball(cv, cx, cy, r):
    """The tennis ball: a fluorescent sphere lit by the key, its fuzz breaking
    the bands, a white seam curving across it."""
    X, Y = np.meshgrid(np.arange(N) + 0.5, np.arange(N) + 0.5)
    u, v = (X - cx) / r, (Y - cy) / r
    d2 = u * u + v * v
    m = d2 < 1
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    lit = lambert(u, v, nz, ambient=0.12, wrap=0.2)
    fuzz = (pk.hash2(np.floor(X), np.floor(Y), 77) - 0.5) * 0.12
    cv.fill(m, BALL, np.clip(lit - 0.02, 0, 1), 'ball', fuzz)
    # the seam: one white curve across the ball, ball colour either side of it
    sx, sy = 1.45 * math.cos(SEAM_ANGLE), 1.45 * math.sin(SEAM_ANGLE)
    dist = np.abs(np.sqrt((u - sx) ** 2 + (v - sy) ** 2) - 1.0)
    seam = m & (dist < 0.05 + 0.40 / r) & (d2 < 0.9)
    cv.fill(seam & (lit > 0.45), Fur([SEAM[0]]), np.zeros(X.shape), 'seam')
    cv.fill(seam & (lit <= 0.45), Fur([SEAM[1]]), np.zeros(X.shape), 'seam')
    return m


# ---------------------------------------------------------------- timing

# 16 frames at 170 ms (2.7 s). The dog pants four times a loop; with each
# pant its jaw drops a pixel and its tongue lolls a pixel further, and on
# every other breath in its chest rises a pixel (twice a loop, so the coat
# heaves calmly rather than jiggling). Its eyes flick down to the
# ball (frames 2-5) and back, its near ear lifts (6-9: the hem swings out a
# pixel, then two, then settles), and it blinks once: the lids half down at
# 11, shut for 12-13, open at 14, so no pixel flickers on, off and on again.
GAZE = {0: 0, 2: 1, 6: 0}
EAR = {0: 0, 6: 1, 7: 2, 9: 1, 10: 0}
BLINK = {0: 1.0, 11: 0.45, 12: 0.0, 14: 1.0}
BREATH = {0: 0, 2: 1, 4: 0, 10: 1, 12: 0}  # pixels the chest is lifted


def pant(k):
    return 1 if k % 4 < 2 else 0


# ---------------------------------------------------------------- the frame

def head_fn(f):
    """A height field in head units as one in panel model units."""
    return lambda a, b: f(*head_xy(a, b))


def draw_chest(cv, X, Y, Xh, Yh, rise):
    """Chest and shoulders: deep gold at the back of the neck and the
    shoulders, the full ruff cream down the front, its wavy locks catching
    the light, in the jaw's shadow at its top; it rises with a breath."""
    cc = pk.Canvas()
    nx, ny, nz = normals(chest_h, X, Y)
    ruff = np.exp(-((X + 2.0) / 9.0) ** 2) * np.clip((Y - 18) / 8, 0, 1)
    v = coat(nx, ny, nz, ks=0.34) * 0.85 - 0.14 + 0.26 * ruff - 0.004 * np.clip(Y - 26, 0, None)
    v -= 0.14 * np.clip((np.abs(X + 1.0) - 11) / 7, 0, 1) * np.clip((40 - Y) / 10, 0, 1)  # the back of the neck
    # the head's shadow on the chest under the chin, cast down and to the right
    under = (jaw_h(Xh - 1.5, Yh - 4.5) > 0) | (head_h(Xh - 1.5, Yh - 4.5) > 0)
    v = np.where(under, v - 0.22, v)
    ang = math.pi / 2 + 0.25 * np.tanh(X / 8)
    cc.fill(chest_h(X, Y) > 0, GOLD, v, 'gold', strands(ang, 4, 5) * 0.14)
    lift_paste(cv, cc, rise)


def draw_ear(view, X, Y, Xh, Yh, side):
    """One ear on its own canvas, at rest."""
    ec = pk.Canvas()
    m, xs = ear_mask(Xh, Yh, side)
    nx, ny, nz = normals(head_fn(lambda a, b: ear_h(a, b, side)[0]), X, Y)
    v = coat(nx, ny, nz, ks=0.3) - 0.14 - 0.005 * (Yh + 6)
    # the fringe: the hem's strands a little lighter where they catch the key
    v += 0.08 * np.clip((Yh - EAR_HEM + 5) / 4, 0, 1)
    ec.fill(m, RED, v, 'ear', strands(math.pi / 2 - side * 0.3, 3, 7 + side) * 0.14)
    return ec


def draw(cv, view, k):
    """Frame k of the dog, the ball beside it, on cv."""
    X, Y = view.model()
    Xh, Yh = head_xy(X, Y)
    drop = pant(k)

    draw_chest(cv, X, Y, Xh, Yh, keyed(k, BREATH))
    if view.art:
        paws(cv, view, X, Y)

    # the far ear, behind the head
    cv.paste(draw_ear(view, X, Y, Xh, Yh, -1))

    # the lower jaw and chin, which drop with the pant
    jc = pk.Canvas()
    jm = jaw_h(Xh, Yh) > 0
    nx, ny, nz = normals(head_fn(jaw_h), X, Y)
    jc.fill(jm, GOLD, coat(nx, ny, nz) + 0.02, 'gold', strands(math.pi / 2, 2, 9) * 0.10)
    shift_paste(cv, jc, 0, drop)

    # head: the muzzle and brows lighter, the crown darker gold
    hm = head_h(Xh, Yh) > 0
    nx, ny, nz = normals(head_fn(head_h), X, Y)
    v = coat(nx, ny, nz, kd=1.04, kf=0.2) - 0.23
    mzx = tx(0, 11)
    # the muzzle cream-gold from between the eyes down to the lips
    v += 0.24 * np.clip(1 - ellipse_r(Xh, Yh, mzx, 11.4, 7.6, 8.4), 0, 1) ** 0.7
    v += 0.16 * np.clip(1 - ellipse_r(Xh, Yh, mzx + 1.0, 16.4, 9.4, 3.6), 0, 1)  # the lips' fur
    for side in (-1, 1):  # lighter tufts over the eyes
        v += 0.08 * np.clip(1 - ellipse_r(Xh, Yh, tx(side * 6.8, 9), -3.6, 4.0, 2.2), 0, 1)
    v -= 0.10 * np.clip((-Yh - 9) / 6, 0, 1)
    nose_x, nose_y = tx(0, 15), NOSE_Y
    cv.fill(hm, GOLD, v, 'gold', strands(np.arctan2(Yh - nose_y, Xh - nose_x), 3.5, 3) * 0.08)
    # the far ear in the head's shadow where it meets it
    darken(cv, dilate1(hm) & ~hm & cv.on & (Yh > -12) & (Yh < 18), 2)

    # the near ear, over the side of the head; when it lifts it rises a
    # pixel and its hem swings out, in whole-pixel row shifts
    ec = draw_ear(view, X, Y, Xh, Yh, 1)
    lift = keyed(k, EAR)
    rows = np.round(np.clip((Y[:, 0] + 6.0) / 20.0, 0, 1) * lift) if lift else None
    tmp = pk.Canvas()
    shift_paste(tmp, ec, 0, -1 if lift else 0, rows)
    cv.paste(tmp)
    # its shadow on the cheek along its front edge
    em = tmp.on
    darken(cv, dilate1(em) & ~em & hm & (Xh < tx(EAR_X[1], EAR_Z[1])), 2)

    pk.fill_holes(cv, GOLD.ramp[2], 'gold')
    # the rim light on the crown and shoulders; softer on the ear's hair
    rim_light(cv, FURS, strength=0.55, reach=0.3, also=~em)
    rim_light(cv, FURS, strength=0.3, reach=0.3, also=em)

    draw_mouth(cv, view, X, Y, Xh, Yh, drop)
    draw_nose(cv, view, X, Y, Xh, Yh, nose_x, nose_y)

    # eyes
    look = keyed(k, GAZE)
    for side in (-1, 1):
        if view.art:
            pat = (EYE_ART_LOOK if look else EYE_ART) if side > 0 else (EYE_ART_FAR_LOOK if look else EYE_ART_FAR)
        else:
            pat = (EYE_FACE_LOOK if look else EYE_FACE) if side > 0 else (EYE_FACE_FAR_LOOK if look else EYE_FACE_FAR)
        w, h = len(pat[0]), len(pat)
        ex, ey = head_px(view, tx(side * EYE_X, 8), 0.4)
        eye(cv, ex - w // 2, ey - h // 2, BROWN, pat, open_=keyed(k, BLINK), lid=lid)

    # the tennis ball, in front at the dog's paws
    if view.art:
        ball(cv, 29.0, 58.6, 5.0)
    else:
        ball(cv, 11.5, 59.5, 4.4)


def lip_curves(t, drop):
    """The upper and lower lips' heights (head units) at t, 0 under the nose
    to 1 at the corner of the mouth, where they meet: the upper lip runs back
    and up into the cheek and hooks up at its end, the retriever's smile."""
    hook = 1.6 * np.clip((t - 0.65) / 0.35, 0, 1) ** 2
    up = MOUTH_TOP - 3.0 * t ** 1.6 - hook
    corner = MOUTH_TOP - 4.6
    low = MOUTH_LOW + drop - (MOUTH_LOW + drop - corner) * t ** 1.8
    return up, low


def draw_mouth(cv, view, X, Y, Xh, Yh, drop):
    """The open grin: a dark crescent between the upper lip, which curves up
    and back into the cheeks, and the lower lip; the tongue lolls out of it
    over the chin, a pixel further on each pant."""
    s = view.s
    mcx = tx(0, 10)
    W = 9.4
    up, low = lip_curves(np.clip(np.abs(Xh - mcx) / W, 0, 1), drop / s)
    mo = (np.abs(Xh - mcx) < W) & (Yh > up) & (Yh < low)
    cv.fill(mo, Fur([MOUTH]), np.zeros(X.shape), 'mouth')
    # the lips' black edges
    for side in (-1, 1):
        for i in range(56):
            t = i / 55
            u, lo = lip_curves(t, drop / s)
            x, y = head_px(view, mcx + side * W * t, u)
            cv.put(x, y, LIP, 'lip')
            if t > 0.3:
                x, y = head_px(view, mcx + side * W * t, lo)
                cv.put(x, y, LIP, 'lip')
    # philtrum: a dark crease from the nose down to the lip
    for yy in (NOSE_Y + 2.6, NOSE_Y + 3.8):
        x, y = head_px(view, tx(0, 14), yy)
        cv.put(x, y, GOLD.ramp[3], 'gold')
    full = TONGUE_ART if view.art else TONGUE_FACE
    rows = full if drop else full[:-3] + full[-2:]
    tx0, ty0 = head_px(view, mcx - 0.8, MOUTH_TOP + 0.2)
    pk.stamp(cv, tx0 - len(rows[0]) // 2, ty0 + 1, rows, TONGUE, 'tongue')


def draw_nose(cv, view, X, Y, Xh, Yh, nose_x, nose_y):
    """Broad and black, its nostrils darker, a wet shine on top toward the key."""
    s = view.s
    nose = (ellipse_r(Xh, Yh, nose_x, nose_y, 4.0, 2.6) < 1) & (Yh < nose_y + 2.3 - 0.5 * np.abs(Xh - nose_x))
    cv.fill(nose, NOSE, np.clip(0.55 - 0.18 * (Yh - nose_y + 1.5), 0, 1), 'nose')
    for side in (-1, 1):
        nos = ellipse_r(Xh, Yh, nose_x + side * 1.8, nose_y + 0.9, 1.0 + 0.3 / s, 0.6 + 0.3 / s) < 1
        cv.fill(nos & nose, NOSE, np.zeros(X.shape), 'nose')
    gx, gy = head_px(view, nose_x - 1.4, nose_y - 1.4)
    cv.put(gx, gy, '#D6D2CE', 'nose')
    if view.art:
        cv.put(gx + 1, gy, '#8E8682', 'nose')


PAWS = ((-12.6, 39.4), (9.6, 39.8))  # model centres of the two front paws (art)


def paws_h(X, Y):
    """Each paw a broad foot with three toes along its front edge."""
    out = None
    for px_, py_ in PAWS:
        foot = dome(X, Y, px_, py_ - 0.8, 5.8, 4.0, 6)
        for dx in (-3.2, 0.0, 3.2):
            foot = smax(foot, dome(X, Y, px_ + dx, py_ + 2.0, 2.3, 2.4, 5), 0.8)
        out = foot if out is None else np.maximum(out, foot)
    return out


def paws(cv, view, X, Y):
    """The front paws at the bottom of the art version, the dog lying with
    the ball between them: lit on top, a shadow where they meet the chest,
    a crease between each pair of toes."""
    pm = paws_h(X, Y) > 0
    above = np.roll(pm, -1, axis=0) | np.roll(pm, -2, axis=0)
    darken(cv, above & ~pm & cv.on, 3)
    nx, ny, nz = normals(paws_h, X, Y)
    cv.fill(pm, GOLD, coat(nx, ny, nz) - 0.04, 'gold', strands(math.pi / 2, 2, 19) * 0.10)
    for px_, py_ in PAWS:
        for dx in (-1.6, 1.6):
            for dy in (1.6, 2.8):
                x, y = view.px(px_ + dx, py_ + dy)
                if 0 <= y < N and cv.on[y, x]:
                    cv.band[y, x] = max(0, cv.band[y, x] - 3)
                    cv.col[y, x] = GOLD.colour(cv.band[y, x])


# ---------------------------------------------------------------- backdrop

def backdrop(centre, top=None):
    return pk.studio('#0C2224', '#24524F', '#4E8A82', centre, 30, top=top)


BACK_FACE = backdrop((28, 44), top='#0E2628')
BACK_ART = backdrop((28, 26))


# ---------------------------------------------------------------- loop checks (from best_friends.py)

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
        per_layer = [len(layer.get('legend', {})) for layer in sc['layers']]
        shown = len({tuple(c) for f in fr for c in f.reshape(-1, 3)})
        print(f'{name} colours: layers {per_layer}, on the panel {shown}')
    print('loop checks:', problems or 'clean')
    return problems


# The key moments: rest, the pant, the glance at the ball, the ear, the blink.
KEY = (0, 2, 4, 7, 13)
KEY_NAMES = ('rest, tongue out', 'pant in, glance', 'glance at the ball', 'ear lifted', 'blink')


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
    moments' zooms beside the previews; `quick` draws frames at 8x and `zoom`
    the dog at 12x, to the scratch folder, without building."""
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
                 background='#0C2224')
        loop_checks()
        zooms()
    else:
        sys.exit(f'usage: {os.path.basename(sys.argv[0])} [build | quick [frame...] | zoom [frame...]]  '
                 '(build is the default)')


if __name__ == '__main__':
    main()
