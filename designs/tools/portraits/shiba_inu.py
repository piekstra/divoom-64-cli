"""@shiba-inu: a red Shiba Inu, head and shoulders in a three-quarter view,
against a soft dusty-teal backdrop. A fox's face turned to the viewer's
left: a red-orange coat, the cream urajiro on the cheeks, muzzle, throat and
chest and in two small spots over the eyes, small thick upright ears, dark
almond eyes rimmed black, and the curled tail over its back, showing behind
the near shoulder, red outside and cream within. It sits low and a little
small, so its cream chest shows.

The joke: the head stays turned away, and the eyes slide toward the viewer
and hold there, the lids lowered, a long unimpressed side-eye; then they
slide back. Its near ear flicks, its tail tip twitches once during the
stare, and it blinks once.

The head is a height field turned about the vertical (`project`): each row
of the panel is swept through the head's surface and the nearest point
wins, so the far cheek and eye fall behind the muzzle and the back of the
skull shows on the near side. The coat's markings are drawn in the head's
own, unturned coordinates, so they turn with it. The ear's flick and the
tail's twitch turn a part as a whole drawing (`turned`, from corgi.py), so
its fur moves with it rather than swimming."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portrait_kit as pk  # noqa: E402
from lib import layer_masks  # noqa: E402  (the landscape kit's, on the path portrait_kit sets)
from portrait_kit import (N, Fur, View, dome, smax, bump, ellipse_r, tri_sdf, lambert, gloss,  # noqa: E402
                          strands, rim_light, keyed)

SLUG = 'shiba-inu'
TEXT = ('#FFF4E6', '#FFD6A6')
META = {"title": "Shiba Inu", "category": "nature",
        "description": "A red shiba inu sits for its portrait, tail curled over its back, and gives you "
                       "a long, unimpressed side-eye. #dog #shiba #pixelart"}

FRAMES = 36
SPEED_MS = 200

# ---------------------------------------------------------------- colours

# Red-orange: a deep russet in the shadows through a warm orange to a pale
# apricot where the key light catches the crown and cheeks.
RED = Fur(['#2A0D06', '#441507', '#621F09', '#822C0C', '#A13B10', '#BC4D16', '#D2621E', '#E27A2A',
           '#EC9542', '#F4B266'], rim='#FFD49A')
# The urajiro: cream in warm light, a soft fawn-grey in shadow.
CREAM = Fur(['#4E3A2E', '#6E5444', '#90715A', '#AE8E72', '#C6A98A', '#D9C2A4', '#E8D7BE', '#F2E7D4',
             '#FAF4E8'], rim='#FFFFFF')
# the cream fur inside the ears, warmer, over the shadowed cup
EARIN = Fur(['#5E3222', '#82503A', '#A87458', '#C99A7A', '#E2C0A0', '#F2DEC4'], rim='#FFF0DC')
FURS = {'red': RED, 'cream': CREAM, 'earin': EARIN}

# Both versions sit the dog low and a little small, its head turned to the
# viewer's left: on the face its ears stay at row 26 or below (TOP_ROW).
FACE = View(31, 42.8, 0.66)
ART = View(30, 29.5, 0.80, art=True)

YAW = 0.34  # radians the head is turned toward the viewer's left
COS, SIN = math.cos(YAW), math.sin(YAW)

# ---------------------------------------------------------------- the head (model units, eyes at y 0)

EYE_X = 5.6     # each eye's distance from the middle, before the turn
NOSE_Y = 11.6   # a short fox's muzzle


def taper(X, Y, y0, k):
    """X widened below y0 by k per unit, so a dome drawn in it narrows downward."""
    return X / np.clip(1 - k * np.clip(Y - y0, 0, None), 0.2, 1)


def skull_h(U, Y):
    """The broad skull and the full round cheeks of a shiba."""
    skull = dome(U, Y, 0, -4.0, 15.4, 10.6, 12)
    cheeks = dome(taper(U, Y, 2.0, 0.030), Y, 0, 3.6, 15.8, 9.6, 10)
    h = smax(skull, cheeks, 4)
    # the cheeks' ruff breaks into a few tufts that point out and down
    side = np.clip((np.abs(U) - 9.0) / 4.0, 0, 1) * np.clip((Y + 1.0) / 3.0, 0, 1) * np.clip((13.0 - Y) / 3, 0, 1)
    phase = (Y - 0.45 * np.abs(U)) / 3.0
    saw = 1 - 2 * np.abs(phase - np.floor(phase) - 0.5)
    return h + side * 1.6 * saw ** 2


def head_h(U, Y):
    """The face, toward the viewer: the skull and cheeks, a short wedge of a
    muzzle standing well out from them, the chin under it, and soft brows."""
    muzzle = dome(taper(U, Y, 7.0, 0.030), Y, 0, 9.2, 6.6, 6.8, 17)
    jaw = dome(U, Y, 0, 14.2, 5.0, 2.8, 9)
    h = smax(smax(skull_h(U, Y), muzzle, 3), jaw, 2)
    brows = np.maximum(dome(U, Y, -5.4, -3.2, 3.6, 2.0, 0.8), dome(U, Y, 5.4, -3.2, 3.6, 2.0, 0.8))
    h = bump(h, brows)
    stop = dome(U, Y, 0, -0.4, 1.6, 3.0, 1.2)
    return np.where(h > 0, h - np.clip(stop, 0, None), h)


def back_h(U, Y):
    """How far the head goes back from the face plane: the back of the skull
    and cheeks, which shows past the near cheek once the head turns."""
    return 0.95 * skull_h(U, Y)


def grads(f, U, Y, eps=0.3):
    return ((f(U + eps, Y) - f(U - eps, Y)) / (2 * eps), (f(U, Y + eps) - f(U, Y - eps)) / (2 * eps))


def turn(u, z):
    """A point of the head (across u, out of the face z) once turned: its
    panel x in model units and its nearness to the viewer."""
    return u * COS - z * SIN, u * SIN + z * COS


class Head:
    """The turned head as the panel sees it: per pixel, whether the head is
    there, the head's own (unturned) coordinates U, Y of the point seen, and
    the turned surface normal."""

    def __init__(self, view):
        s = view.s
        rows = (np.arange(N) + 0.5 - view.cy) / s
        us = np.arange(-36.0, 36.0, 0.03)
        U2, Y2 = np.meshgrid(us, rows)
        R2 = np.broadcast_to(np.arange(N)[:, None], U2.shape)
        self.on = np.zeros((N, N), bool)
        self.U = np.zeros((N, N))
        self.Y = np.zeros((N, N))
        self.n = np.zeros((3, N, N))
        self.front = np.zeros((N, N), bool)
        cols, deps, rr, vals = [], [], [], []
        for f, side in ((head_h, 1.0), (back_h, -1.0)):
            z = f(U2, Y2)
            ok = z > 0
            hx, hy = grads(f, U2, Y2)
            ln = np.sqrt(hx * hx + hy * hy + 1)
            nx, ny, nz = -hx / ln, -hy / ln, side / ln
            x, d = turn(U2, side * z)
            col = np.floor(view.cx + x * s).astype(int)
            ok &= (col >= 0) & (col < N)
            cols.append(col[ok])
            deps.append(d[ok])
            rr.append(R2[ok])
            vals.append(np.stack([U2[ok], Y2[ok], nx[ok] * COS - nz[ok] * SIN, ny[ok],
                                  nx[ok] * SIN + nz[ok] * COS, np.full(ok.sum(), side)]))
        col, dep, r = np.concatenate(cols), np.concatenate(deps), np.concatenate(rr)
        val = np.concatenate(vals, axis=1)
        o = np.argsort(dep, kind='stable')
        col, r, val = col[o], r[o], val[:, o]
        # the nearest point wins: written last, in order of nearness
        self.on[r, col] = True
        self.U[r, col] = val[0]
        self.Y[r, col] = val[1]
        self.n[0][r, col] = val[2]
        self.n[1][r, col] = val[3]
        self.n[2][r, col] = val[4]
        self.front[r, col] = val[5] > 0

    @staticmethod
    def px(view, u, y, z=None):
        """The panel pixel of a point on the face (u, y), on its surface."""
        if z is None:
            z = float(head_h(np.array([u]), np.array([y]))[0])
        x, _ = turn(u, z)
        return view.px(x, y)


# ---------------------------------------------------------------- ears

# The near ear (the viewer's right) as a triangle in the head's own
# coordinates: inner base corner, outer base corner, tip, with how far out of
# the face plane each sits. The far ear is its mirror. Small, thick and
# upright, leaning a little forward.
EAR = ((3.6, -10.8, 6.0), (13.8, -5.6, 1.0), (11.6, -22.4, 2.5))
EAR_IN = ((5.6, -10.2, 6.0), (12.4, -7.0, 1.5), (11.0, -19.4, 2.5))
EAR_R = 1.3


def ear_tri(tri, side):
    """The ear's corners on the panel (model units) once the head turns."""
    out = []
    for (u, y, z) in tri:
        x, _ = turn(side * u, z)
        out.append((x, y))
    return out


def draw_ear(view, X, Y, side):
    """One ear on its own canvas: red outside, darker at the rim and the
    tip; within, cream hairs over the shadowed cup."""
    ec = pk.Canvas()
    tri = ear_tri(EAR, side)
    d = tri_sdf(X, Y, *tri) - EAR_R
    outer = d < 0
    inner = tri_sdf(X, Y, *ear_tri(EAR_IN, side)) - 0.4 < 0
    if side < 0:
        # the far ear is seen nearly edge on: only a sliver of its cup shows
        inner &= tri_sdf(X, Y, *ear_tri(EAR_IN, side)) + 0.9 * (1 if not view.art else 1.2) < 0
    ty = tri[2][1]
    by = 0.5 * (tri[0][1] + tri[1][1])
    up = np.clip((by - Y) / (by - ty), 0, 1)
    v = 0.66 - 0.12 * (side < 0) - 0.16 * up ** 2
    v -= 0.20 * np.clip(1 + d / 1.2, 0, 1) * (0.4 + 0.6 * up)
    ec.fill(outer & ~inner, RED, v, 'red', strands(math.pi / 2 + side * 0.3, 2, 7 + side) * 0.14)
    iv = 0.95 - 0.12 * (side < 0) - 0.66 * up ** 1.3
    ec.fill(inner & outer, EARIN, iv, 'earin', strands(math.pi / 2 + side * 0.4, 3, 9 + side) * 0.32)
    return ec


# ---------------------------------------------------------------- markings (the head's own coordinates)

def urajiro_head(U, Y):
    """The cream of the face: the lower cheeks and the muzzle's sides, the
    lips and chin, two small spots over the eyes; the bridge of the muzzle
    stays red down to the nose."""
    j = strands(np.arctan2(Y - NOSE_Y, U), 2.0, 11) * 0.9
    Uj, Yj = U + j, Y + j * 0.4
    au = np.abs(Uj)
    cheek = Yj > 2.6 + 0.30 * np.clip(au - 3.5, 0, None) - 0.05 * np.clip(au - 12, 0, None) * 6
    bridge = (au < 1.4 + 0.16 * np.clip(NOSE_Y - Yj, 0, None)) & (Yj < NOSE_Y - 1.0)
    spots = (ellipse_r(U, Y, -4.4, -3.9, 1.3, 0.8) < 1) | (ellipse_r(U, Y, 4.4, -3.9, 1.3, 0.8) < 1)
    return (cheek & ~bridge) | spots


def urajiro_body(X, Y):
    """The cream bib down the throat and chest, under the turned muzzle."""
    j = strands(math.pi / 2, 2.5, 13) * 1.4
    mid = -3.0 + 0.10 * np.clip(Y - 14, 0, None)
    return np.abs(X + j - mid) < 8.4 + 0.30 * np.clip(Y - 16, 0, None)


# ---------------------------------------------------------------- body and tail (panel model units)

def body_h(X, Y):
    """The thick neck under the head, the chest coming forward, the near
    shoulder and the back going away to the right."""
    neck = dome(X, Y, 3.0, 14.0, 13.5, 11.0, 12)
    chest = dome(X, Y, -1.0, 36.0, 19.0, 16.0, 12)
    back = dome(X, Y, 12.0, 29.0, 15.0, 9.0, 8, rot=-0.18)
    return smax(smax(neck, chest, 5), back, 4)


# the tail's curl: a spiral from the root, up over the top and round, the
# tip ending inside the curl like a cinnamon roll (model units)
TAIL_C = (20.5, 12.0)
TAIL_R = (7.2, 2.6)     # the spiral's radius at the root and the tip
TAIL_A = (1.3, -4.4)    # angles (radians, y down) from the root round over the top to the tip
TAIL_W = (4.6, 2.6)     # the tail's half-thickness at the root and the tip
TAIL_SQ = (1.12, 0.92)  # the curl a little wider than tall
TAIL_TIP = 0.70         # the part past this fraction of the curl is the tip that twitches


def tail_samples(n=200):
    out = []
    for t in np.linspace(0, 1, n):
        a = TAIL_A[0] + (TAIL_A[1] - TAIL_A[0]) * t
        r = TAIL_R[0] + (TAIL_R[1] - TAIL_R[0]) * t ** 1.3
        out.append((TAIL_C[0] + TAIL_SQ[0] * r * math.cos(a), TAIL_C[1] + TAIL_SQ[1] * r * math.sin(a), t, a))
    return out


def draw_tail(view, X, Y, part):
    """The curled tail, `part` 'root' or 'tip', on its own canvas: a thick
    plush rope, lit round from the key, red over its top and outside, a band
    of the cream underside along the inside of the curl. Later turns of the
    spiral lie over earlier ones."""
    tc = pk.Canvas()
    for (x, y, t, a) in tail_samples():
        if (part == 'tip') != (t >= TAIL_TIP):
            continue
        r = TAIL_W[0] + (TAIL_W[1] - TAIL_W[0]) * t
        dx, dy = (X - x) / r, (Y - y) / r
        d = np.hypot(dx, dy)
        fluff = strands(a + math.pi / 2, 2.0, 23) * 0.22
        m = d < 1 + fluff
        if not m.any():
            continue
        nz = np.sqrt(np.clip(1 - d * d, 0.05, 1))
        ln = np.sqrt(dx * dx + dy * dy + nz * nz)
        v = coat(dx / ln, dy / ln, nz / ln) * 0.95 - 0.06
        # toward the curl's centre is the underside
        cx, cy = TAIL_C[0] - x, TAIL_C[1] - y
        inward = (dx * cx + dy * cy) / (math.hypot(cx, cy) + 1e-9)
        under = (inward > 0.30 - fluff) | ((t > 0.93) & (inward > -0.3))
        jit = strands(a, 2, 29) * 0.14
        sub = pk.Canvas()
        sub.fill(m & ~under, RED, v, 'red', jit)
        sub.fill(m & under, CREAM, v + 0.12, 'cream', jit)
        tc.paste(sub)
    return tc



# ---------------------------------------------------------------- shading

FILL = np.array([0.62, -0.15, 0.77])


def coat(nx, ny, nz, base=0.0, kd=1.0, ks=0.06, kf=0.10):
    fill = np.clip(nx * FILL[0] + ny * FILL[1] + nz * FILL[2], 0, 1)
    return (base + kd * lambert(nx, ny, nz, ambient=0.06, wrap=0.25) + ks * gloss(nx, ny, nz, 8.0)
            + kf * fill)


def darken(cv, mask, steps):
    """Move the coat under mask `steps` down its ramp (a crease, a shadow)."""
    for name, fur in FURS.items():
        for (y, x) in zip(*np.nonzero(mask & (cv.coat == name))):
            b = cv.band[y, x] if cv.band[y, x] >= 0 else 4
            cv.band[y, x] = max(0, b - steps)
            cv.col[y, x] = fur.colour(cv.band[y, x])


def body_normals(X, Y, eps=0.35):
    hx = (body_h(X + eps, Y) - body_h(X - eps, Y)) / (2 * eps)
    hy = (body_h(X, Y + eps) - body_h(X, Y - eps)) / (2 * eps)
    ln = np.sqrt(hx * hx + hy * hy + 1)
    return -hx / ln, -hy / ln, 1 / ln


def turn_index(ang, px, py):
    """(from corgi.py) For each panel pixel, the pixel it comes from when a
    drawing turns by ang radians (clockwise on the panel) about (px, py)."""
    c, sn = math.cos(ang), math.sin(ang)
    x, y = pk.PIX
    dx, dy = x + 0.5 - px, y + 0.5 - py
    sx = np.floor(px + c * dx + sn * dy).astype(int)
    sy = np.floor(py - sn * dx + c * dy).astype(int)
    ok = (sx >= 0) & (sx < N) & (sy >= 0) & (sy < N)
    return np.clip(sx, 0, N - 1), np.clip(sy, 0, N - 1), ok


def turned(other, ang, px, py):
    """(from corgi.py) Canvas `other` turned as one drawing about (px, py)."""
    out = pk.Canvas(other.under)
    sx, sy, ok = turn_index(ang, px, py)
    on = ok & other.on[sy, sx]
    out.on = on
    out.col[on] = other.col[sy, sx][on]
    out.coat[on] = other.coat[sy, sx][on]
    out.band[on] = other.band[sy, sx][on]
    return out


def dilate1(m):
    pad = np.pad(m, 1)
    out = np.zeros_like(m)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            out |= pad[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
    return out


# ---------------------------------------------------------------- hand-drawn parts

# Eyes: dark almond eyes rimmed black, their outer corners higher. Keys:
#   r rim   i dark brown iris   p pupil   g catchlight   s the eye's white
#   w the lower lid's edge   f the fur of the lid, a shade lighter
# Each eye has its poses: rest (looking where the head points, to the
# viewer's left), half way, the side-eye (the iris slid to the right, toward
# the viewer, a crescent of white behind it), the side-eye with the lids
# lowered, and shut. The near eye is on the viewer's right.
EYES = {
    ('art', 'near'): {
        'rest': ["..rrrr.",
                 ".rgpiir",
                 "ripiiir",
                 ".rwwww."],
        'half': ["..rrrr.",
                 ".rigpir",
                 "riipiir",
                 ".rwwww."],
        'side': ["..rrrr.",
                 ".rsigpr",
                 "rssipir",
                 ".rwwww."],
        'lid':  ["..ffff.",
                 ".rrrrrr",
                 "rssipir",
                 ".rwwww."],
        'shut': ["..ffff.",
                 ".ffffff",
                 "rrrrrrr",
                 ".fffff."]},
    ('art', 'far'): {
        'rest': [".rrr.",
                 "rgpir",
                 "rpiir",
                 ".www."],
        'half': [".rrr.",
                 "rigpr",
                 "ripir",
                 ".www."],
        'side': [".rrr.",
                 "rsigr",
                 "rsipr",
                 ".www."],
        'lid':  [".fff.",
                 "rrrrr",
                 "rsipr",
                 ".www."],
        'shut': [".fff.",
                 "fffff",
                 "rrrrr",
                 ".fff."]},
    ('face', 'near'): {
        'rest': [".rrr.",
                 "rgpir",
                 "rpiir",
                 ".www."],
        'half': [".rrr.",
                 "rigpr",
                 "ripir",
                 ".www."],
        'side': [".rrr.",
                 "rsigr",
                 "rsipr",
                 ".www."],
        'lid':  [".fff.",
                 "rrrrr",
                 "rsipr",
                 ".www."],
        'shut': [".fff.",
                 "fffff",
                 "rrrrr",
                 ".fff."]},
    ('face', 'far'): {
        'rest': [".rr.",
                 "rgpr",
                 "rpir",
                 ".ww."],
        'half': [".rr.",
                 "rgpr",
                 "ripr",
                 ".ww."],
        'side': [".rr.",
                 "rsgr",
                 "rspr",
                 ".ww."],
        'lid':  [".ff.",
                 "rrrr",
                 "rspr",
                 ".ww."],
        'shut': [".ff.",
                 "ffff",
                 "rrrr",
                 ".ff."]},
}
EYE_KEYS = {'r': '#140A07', 'i': '#3E1E10', 'p': '#060303', 'g': '#F4ECE4', 's': '#D8CCBC',
            'w': '#3A2016'}

NOSE_KEYS = {'a': '#4E4648', 'b': '#2A2325', 'h': '#B8B2B4', 'c': '#161112', 'o': '#030202'}
# the nose seen three-quarter: its far side short, the near nostril wider
NOSE_ART = [".aaaa.",
            "ahbbba",
            "occcoc",
            ".cccc."]
NOSE_FACE = [".aaa",
             "ahbb",
             "occo"]

# the mouth: the crease down from the nose and the closed lips running back
# along the near side of the muzzle, flat, unimpressed
MOUTH_ART = ["..d.......",
             "..d.......",
             ".d.dddd...",
             "d......ddd"]
MOUTH_FACE = [".d.....",
              "d.dddd.",
              ".....dd"]
LIP = '#1E1210'


def stamp_eye(cv, x0, y0, rows):
    """An eye from its pattern, the 'f' keys the lid's fur, a shade lighter
    than the fur already there."""
    for yy, row in enumerate(rows):
        for xx, c in enumerate(row):
            x, y = x0 + xx, y0 + yy
            if c == '.':
                continue
            if c == 'f':
                fur = cv.get(x, y)
                if fur is not None:
                    cv.put(x, y, fur + (RED.ramp[7] - fur) * 0.20, 'lid')
            else:
                cv.put(x, y, EYE_KEYS[c], 'eye')


# ---------------------------------------------------------------- timing

# 36 frames at 200 ms (7.2 s). The shiba's head stays turned to the viewer's
# left. Its near ear flicks back and returns (frames 2-6); its eyes slide
# toward the viewer (8-9 half way, 10 there), the lids come down (12) and it
# holds the stare; the tail's tip twitches (16-18); the lids lift (22), the
# eyes slide back (24-25 half way, 26 home); then one blink (31-32 shut).
# Every pose holds at least two frames.
EAR_FLICK = {0: 0.0, 2: 0.10, 4: 0.20, 6: 0.0}
GAZE = {0: 'rest', 8: 'half', 10: 'side', 12: 'lid', 22: 'side', 24: 'half', 26: 'rest',
        31: 'shut', 33: 'rest'}
TAIL_TWITCH = {0: 0.0, 16: 0.38, 18: 0.0}


# ---------------------------------------------------------------- the frame

def draw(cv, view, k):
    """Frame k of the shiba on cv."""
    X, Y = view.model()
    s = view.s

    # the tail, behind everything; its tip twitches about the curl's end
    root = draw_tail(view, X, Y, 'root')
    tip = draw_tail(view, X, Y, 'tip')
    tw = keyed(k, TAIL_TWITCH)
    if tw:
        a = TAIL_A[0] + (TAIL_A[1] - TAIL_A[0]) * TAIL_TIP
        r = TAIL_R[0] + (TAIL_R[1] - TAIL_R[0]) * TAIL_TIP ** 1.3
        px = view.cx + (TAIL_C[0] + TAIL_SQ[0] * r * math.cos(a)) * s
        py = view.cy + (TAIL_C[1] + TAIL_SQ[1] * r * math.sin(a)) * s
        tip = turned(tip, -tw, px, py)
    cv.paste(tip)
    cv.paste(root)

    # neck, chest and the near shoulder: the cream bib down the front, the
    # rest red; the head's shadow under the chin
    bm = body_h(X, Y) > 0
    nx, ny, nz = body_normals(X, Y)
    v = coat(nx, ny, nz) - 0.010 * np.clip(Y - 18, 0, None) - 0.08 * np.clip((X - 8.0) / 8.0, 0, 1)
    wb = urajiro_body(X, Y)
    jit = strands(math.pi / 2 + 0.25 * np.tanh(X / 8), 3, 5) * 0.16
    body = pk.Canvas(cv.under)
    body.fill(bm & ~wb, RED, v * 0.86 - 0.05, 'red', jit)
    body.fill(bm & wb, CREAM, v - 0.08, 'cream', jit * 0.7)
    cv.paste(body)

    # the ears, behind the head; the near one flicks back about its base
    flick = keyed(k, EAR_FLICK)
    for side in (-1, 1):
        ec = draw_ear(view, X, Y, side)
        if side > 0 and flick:
            tri = ear_tri(EAR, side)
            px = view.cx + 0.5 * (tri[0][0] + tri[1][0]) * s
            py = view.cy + 0.5 * (tri[0][1] + tri[1][1]) * s
            ec = turned(ec, flick, px, py)
        cv.paste(ec)

    # the head, turned
    hd = Head(view)
    U, HY = hd.U, hd.Y
    hm = hd.on
    nx, ny, nz = hd.n
    v = coat(nx, ny, nz, base=-0.10, kd=1.04, ks=0.16)
    cap = np.clip((-HY - 4.0 + 0.25 * np.abs(U)) / 5, 0, 1)
    v -= 0.20 * cap
    v = np.where(hd.front, v, v - 0.10)  # the back of the head, away from the key
    wh = urajiro_head(U, HY) & hd.front
    flow = np.arctan2(HY - NOSE_Y, U)
    jit = strands(flow, 3.0, 3) * 0.14
    hc = pk.Canvas(cv.under)
    hc.fill(hm & ~wh, RED, v, 'red', jit)
    # the muzzle's cream is short smooth fur: lit evenly, a soft shade under
    # the jaw and along its far side
    muz = (HY > NOSE_Y - 4.0)
    cv_v = np.where(muz, 0.86 - 0.20 * np.clip((HY - NOSE_Y - 2.5) / 2.0, 0, 1), np.where(HY < 0, v - 0.12, v + 0.12))
    hc.fill(hm & wh, CREAM, cv_v, 'cream', jit * np.where(muz, 0.3, 1.0))
    cv.paste(hc)

    # creases: under the chin and cheeks where they overhang the neck
    below = np.roll(hm, 1, axis=0) | np.roll(hm, 2, axis=0)
    darken(cv, below & ~hm & cv.on & (Y > 4) & (cv.coat == 'red'), 1)
    darken(cv, np.roll(hm, 1, axis=0) & ~hm & cv.on & (Y > 10) & (cv.coat == 'cream'), 1)

    pk.fill_holes(cv, RED.ramp[2], 'red')
    rim_light(cv, FURS, strength=0.55, reach=0.3)

    # nose, mouth and eyes, drawn upright where the turn carries them
    which = 'art' if view.art else 'face'
    rows = NOSE_ART if view.art else NOSE_FACE
    x0, y0 = Head.px(view, 0, NOSE_Y - 0.6)
    pk.stamp(cv, x0 - len(rows[0]) // 2, y0 - len(rows) // 2, rows, NOSE_KEYS, 'nose')
    rows = MOUTH_ART if view.art else MOUTH_FACE
    x0, y0 = Head.px(view, 0, NOSE_Y + 1.8)
    pk.stamp(cv, x0 - 2 if view.art else x0 - 1, y0, rows, {'d': LIP}, 'lip')
    pose = keyed(k, GAZE)
    for side, name in ((-1, 'far'), (1, 'near')):
        pat = EYES[(which, name)][pose]
        ex, ey = Head.px(view, side * EYE_X, 0.0)
        stamp_eye(cv, ex - len(pat[0]) // 2, ey - len(pat) // 2, pat)


# ---------------------------------------------------------------- backdrop

def backdrop(centre, top=None):
    return pk.studio('#13262A', '#3B6461', '#7EA59E', centre, 30, top=top)


BACK_FACE = backdrop((30, 41.0), top='#0E1C1E')
BACK_ART = backdrop((30, 26.0))
BACKGROUND = '#13262A'


# ---------------------------------------------------------------- loop checks

# swings() and loop_checks() come from best_friends.py by way of corgi.py.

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
    """For the built face and art version: pixels changed per step, the
    fastest blink and single on-off of any pixel against MAX_HZ, the panel's
    biggest one-step brightness change, the face's top row, and the colours.
    Returns the problems found."""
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
        if span < float('inf'):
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


# The key moments: rest, the ear flicked back, the side-eye with the lids
# down and the tail's tip twitched, the blink.
KEY = (0, 4, 16, 31)
KEY_NAMES = ('rest', 'ear flicked', 'side-eye, tail twitch', 'blink')


def zooms(slug=SLUG, scale=8):
    """The key moments of the built face and art version at `scale`, as
    `pixoo preview` renders them: <slug>/zoom.png and <slug>/zoom-art.png;
    and the face's dog at 12x, <slug>/zoom-face-12x.png."""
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
        fr = pk.render_frames(dict(json.load(f), device_text=[]))
    crop = (4, 24, 60, 64)
    S, G, L = 12, 8, 16
    w, h = (crop[2] - crop[0]) * S, (crop[3] - crop[1]) * S
    sheet = Image.new('RGB', (2 * w + G, h + L), (22, 22, 24))
    dr = ImageDraw.Draw(sheet)
    for i, k in enumerate((0, 16)):
        dr.text((i * (w + G) + 2, 2), f'face frame {k}, 12x', fill=(220, 220, 220))
        sheet.paste(Image.fromarray(fr[k]).crop(crop).resize((w, h), Image.NEAREST), (i * (w + G), L))
    out = os.path.join(pk.DESIGNS, slug, 'zoom-face-12x.png')
    sheet.save(out)
    outs.append(out)
    print('zooms:', *outs)
    return outs


def smalls(slug=SLUG, frame=16):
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
        for name, view, back, crop in (('face', FACE, BACK_FACE, (4, 24, 60, 64)),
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
