"""Shared pieces for the animal portraits: a head and shoulders shaped by a
height field and lit like a studio portrait, fur ramps with strand breakup,
a rim light, eyes with catchlights that blink, and the studio backdrop.

A portrait is drawn in model space: (0, 0) is the midpoint between the eyes,
x grows right, y grows down, and one unit is one panel pixel at scale 1. A
View places the model on the panel, so the face and the art version draw the
same animal through two views:

- face: the panel draws the clock at y 6 and the date at y 18, so x 12..52,
  y 4..24 holds only backdrop. The animal is drawn smaller and low, ear tips
  at y 26 or below, its head rising from the bottom edge as if it peeked up
  into frame; its chest runs off the bottom.
- art: the same animal larger, head and shoulders filling the frame.

Each version is two layers: the backdrop (`bg`, still) and the animal
(`anim`, one drawing per frame). The animal is a single layer so the eyes,
ears and tongue can move on the head without tripping the spacing check
that keeps separate moving things apart.

A generator supplies `draw(cv, view, k)`, which paints frame k of the animal
on a Canvas, and hands it to `main()`, which builds the design or, with
`quick` or `zoom`, previews it in Python:

    def draw(cv, view, k):
        X, Y = view.model()
        ...
    pk.main('tuxedo-cat', draw, FACE, ART, BACK_FACE, BACK_ART, TEXT, META, 200, '#2A161C')

Review a built design with `python portrait_kit.py <slug>` (every frame of
the face and the art version at 4x, from what `pixoo preview` renders) and
`python portrait_kit.py contact <out.png> <slug>...` (a middle frame of each,
face and art side by side).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, 'landscape'))
sys.path.insert(0, TOOLS)
from landkit import Builder  # noqa: E402
from lib import render_frames  # noqa: E402
from paths import DESIGNS, scratch_dir  # noqa: E402
from water_kit import paint_frames, report  # noqa: E402

N = 64
FRAMES = 16

# Studio light: the key from the upper left and a little in front; the rim
# from behind on the right. Every portrait uses the same two, so the series
# reads as one sitting.
KEY = np.array([-0.48, -0.58, 0.66])
KEY = KEY / np.linalg.norm(KEY)
RIM = np.array([0.85, -0.53])


# ---------------------------------------------------------------- colour

def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)
    return np.asarray(c, float)


def hexc(c):
    return '#%02X%02X%02X' % tuple(int(round(min(255, max(0, v)))) for v in c)


def mix(a, b, t):
    return rgb(a) + (rgb(b) - rgb(a)) * t


def hash2(x, y, seed=0):
    """Repeatable noise in 0..1 for integer (or any) x, y; works on arrays."""
    v = np.sin(np.asarray(x) * 12.9898 + np.asarray(y) * 78.233 + seed * 37.719) * 43758.5453
    return v - np.floor(v)


# ---------------------------------------------------------------- placing

class View:
    """Model space to panel pixels: model (0, 0) lands at pixel (cx, cy), one
    model unit is s pixels. `art` says which version it draws, so a generator
    picks per-version details (eye patterns, a tail's path) from it rather
    than from the scale."""

    def __init__(self, cx, cy, s, art=False):
        self.cx, self.cy, self.s, self.art = cx, cy, s, art

    def model(self):
        """Model coordinates of every pixel centre, as two 64x64 arrays."""
        px, py = np.meshgrid(np.arange(N) + 0.5, np.arange(N) + 0.5)
        return (px - self.cx) / self.s, (py - self.cy) / self.s

    def px(self, mx, my):
        """The pixel a model point falls in."""
        return int(math.floor(self.cx + mx * self.s)), int(math.floor(self.cy + my * self.s))


PIX = np.meshgrid(np.arange(N), np.arange(N))  # integer pixel x, y


# ---------------------------------------------------------------- shapes

def ellipse_r(X, Y, cx, cy, rx, ry, rot=0.0):
    """Normalised radius: below 1 inside the ellipse."""
    dx, dy = X - cx, Y - cy
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        dx, dy = c * dx + s * dy, -s * dx + c * dy
    return np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)


def dome(X, Y, cx, cy, rx, ry, h, rot=0.0):
    """Height of a half-ellipsoid: h at the centre, 0 on the rim, falling
    below 0 outside it so smooth unions stay smooth."""
    r = ellipse_r(X, Y, cx, cy, rx, ry, rot)
    return np.where(r < 1, h * np.sqrt(np.clip(1 - r * r, 0, None)), -h * (r - 1))


def smax(a, b, k):
    """Smooth union of two heights: a fillet of width about k where they meet."""
    t = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return b + (a - b) * t + k * t * (1 - t)


def bump(base, add):
    """Add a positive bump (a muzzle pad, a brow) onto a surface where both are positive."""
    return np.where(base > 0, base + np.clip(add, 0, None), base)


def tri_sdf(X, Y, a, b, c):
    """Signed distance to a triangle (negative inside)."""
    pts = [np.array(a, float), np.array(b, float), np.array(c, float)]
    d = None
    sides = []
    for i in range(3):
        p0, p1 = pts[i], pts[(i + 1) % 3]
        e = p1 - p0
        wx, wy = X - p0[0], Y - p0[1]
        t = np.clip((wx * e[0] + wy * e[1]) / (e @ e), 0, 1)
        qx, qy = wx - e[0] * t, wy - e[1] * t
        dd = qx * qx + qy * qy
        d = dd if d is None else np.minimum(d, dd)
        sides.append(e[0] * wy - e[1] * wx)
    # inside when the point is on the same side of all three edges
    inside = ((sides[0] >= 0) & (sides[1] >= 0) & (sides[2] >= 0)) | (
        (sides[0] <= 0) & (sides[1] <= 0) & (sides[2] <= 0))
    return np.where(inside, -np.sqrt(d), np.sqrt(d))


def rotate(X, Y, cx, cy, ang):
    """Coordinates turned by -ang about (cx, cy): draw a shape in them to turn it by ang."""
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = X - cx, Y - cy
    return cx + c * dx + s * dy, cy - s * dx + c * dy


def normals(f, X, Y, eps=0.35):
    """Unit normals of the height field f(X, Y), as three arrays."""
    hx = (f(X + eps, Y) - f(X - eps, Y)) / (2 * eps)
    hy = (f(X, Y + eps) - f(X, Y - eps)) / (2 * eps)
    nz = np.ones_like(hx)
    ln = np.sqrt(hx * hx + hy * hy + 1)
    return -hx / ln, -hy / ln, nz / ln


def lambert(nx, ny, nz, light=KEY, ambient=0.18, wrap=0.15):
    """0..1: how lit a surface is, with a little wrap so the shadow side keeps form."""
    d = nx * light[0] + ny * light[1] + nz * light[2]
    return np.clip(ambient + (1 - ambient) * (d + wrap) / (1 + wrap), 0, 1)


HALF = (KEY + np.array([0, 0, 1.0])) / np.linalg.norm(KEY + np.array([0, 0, 1.0]))


def gloss(nx, ny, nz, power=10.0):
    """0..1: the key light's shine on a glossy coat (Blinn-Phong), strongest
    where the surface faces halfway between the light and the viewer."""
    d = nx * HALF[0] + ny * HALF[1] + nz * HALF[2]
    return np.clip(d, 0, 1) ** power


def locks(across, along, width, amp, wavelength, seed=0, groove=0.9):
    """Height ripples for long wavy hair: bands `width` wide across the coat
    (coordinate `across`), each a rounded lock with a dark groove at its
    edges and its own wave running down it (coordinate `along`). Add it to
    a height field; the shine then picks out a short arc on each wave."""
    u = across / width
    i = np.floor(u)
    f = u - i
    ph = hash2(i, 0, seed) * 2 * math.pi
    shape = 1 - (2 * f - 1) ** 2
    wave = amp * np.sin(along * 2 * math.pi / wavelength + ph) * shape
    return wave - groove * (1 - shape) ** 2


def strands(angle, length=3.0, seed=0):
    """Noise in -0.5..0.5 that runs in short strands along `angle` (radians,
    per pixel or one for all): added to a shade before it is banded, it breaks
    the band edges into fur."""
    x, y = PIX
    c, s = np.cos(angle), np.sin(angle)
    u = x * c + y * s
    v = -x * s + y * c
    return hash2(np.floor(v + 0.5), np.floor(u / length + hash2(np.floor(v + 0.5), 0, seed + 3)), seed) - 0.5


# ---------------------------------------------------------------- fur

class Fur:
    """A coat colour: a ramp dark to light, and the rim light it takes."""

    def __init__(self, ramp, rim=None, cuts=None):
        self.ramp = [rgb(c) for c in ramp]
        self.rim = rgb(rim) if rim is not None else self.ramp[-1]
        n = len(ramp)
        self.cuts = np.array(cuts if cuts is not None else [(i + 1) / n for i in range(n - 1)])

    def index(self, v):
        return np.searchsorted(self.cuts, v, side='right')

    def colour(self, i):
        return self.ramp[max(0, min(len(self.ramp) - 1, i))]


def polyline(pts, n=80):
    """n points evenly spaced along a polyline through pts, with the
    parameter 0..1 at each."""
    pts = np.asarray(pts, float)
    seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
    cum = np.concatenate([[0], np.cumsum(seg)])
    out = []
    for t in np.linspace(0, cum[-1], n):
        i = min(np.searchsorted(cum, t, side='right') - 1, len(seg) - 1)
        f = (t - cum[i]) / max(seg[i], 1e-9)
        out.append((*(pts[i] + (pts[i + 1] - pts[i]) * f), t / cum[-1]))
    return out


def smooth_path(pts, n=6):
    """A Catmull-Rom curve through pts, n samples per span."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = (np.array(q, float) for q in p[i - 1:i + 3])
        for j in range(n):
            t = j / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-1], float))
    return out


def stroke(X, Y, pts, r0, r1):
    """A round-ended stroke along the path pts (model units), r0 thick at the
    start tapering to r1 at the end. Returns its mask and a 0..1 shade, lit
    from the key's side across it like a cylinder."""
    m = np.zeros(X.shape, bool)
    lit = np.zeros(X.shape)
    for (x, y, t) in polyline(smooth_path(pts), 120):
        r = r0 + (r1 - r0) * t ** 1.5
        d2 = (X - x) ** 2 + (Y - y) ** 2
        inside = (d2 < r * r) & ~m
        across = (KEY[0] * (X - x) + KEY[1] * (Y - y)) / r
        lit = np.where(inside, 0.5 + 0.38 * across * -1, lit)
        m |= inside
    return m, np.clip(lit, 0, 1)


# ---------------------------------------------------------------- canvas

class Canvas:
    """One frame of the animal: colours, what is drawn, and which coat (by
    name) each pixel shows, for the rim light and the eyes' lids."""

    def __init__(self, under=None):
        self.under = under  # the backdrop's colours, for blends over it
        self.col = np.zeros((N, N, 3))
        self.on = np.zeros((N, N), bool)
        self.coat = np.full((N, N), '', dtype=object)
        self.band = np.full((N, N), -1, dtype=int)

    def fill(self, mask, fur, value, name, jitter=0.0):
        """Band `value` (0..1 per pixel) on `fur`'s ramp where mask is set."""
        mask = np.asarray(mask, bool)
        idx = fur.index(np.clip(value + jitter, 0, 1))
        ramp = np.array(fur.ramp)
        self.col[mask] = ramp[np.clip(idx, 0, len(fur.ramp) - 1)][mask]
        self.on |= mask
        self.coat[mask] = name
        self.band[mask] = idx[mask]

    def put(self, x, y, c, name=None):
        if 0 <= x < N and 0 <= y < N and c is not None:
            self.col[y, x] = rgb(c)
            self.on[y, x] = True
            if name is not None:
                self.coat[y, x] = name

    def get(self, x, y):
        if 0 <= x < N and 0 <= y < N and self.on[y, x]:
            return self.col[y, x].copy()
        return None

    def blend(self, x, y, c, t, name=None):
        """Mix colour c by t over what is drawn at (x, y), or over the
        backdrop where nothing is (a whisker, a wisp of fur)."""
        if 0 <= x < N and 0 <= y < N:
            if self.on[y, x]:
                self.col[y, x] = self.col[y, x] + (rgb(c) - self.col[y, x]) * t
            elif self.under is not None:
                self.put(x, y, self.under[y, x] + (rgb(c) - self.under[y, x]) * t, name)
            elif t >= 0.5:
                self.put(x, y, c, name)

    def paste(self, other, shift=None):
        """Draw another canvas over this one, each row moved right by
        shift[y] whole pixels (a swaying ear, a tail): the drawing moves
        rigidly, so its texture does not shimmer from frame to frame."""
        for y in range(N):
            dx = 0 if shift is None else int(shift[y])
            for x in range(N):
                if other.on[y, x] and 0 <= x + dx < N:
                    self.col[y, x + dx] = other.col[y, x]
                    self.on[y, x + dx] = True
                    self.coat[y, x + dx] = other.coat[y, x]
                    self.band[y, x + dx] = other.band[y, x]

    def frame(self):
        """64x64 list of hex colours or None, for paint_frames."""
        return [[hexc(self.col[y, x]) if self.on[y, x] else None for x in range(N)] for y in range(N)]


def stamp(cv, x0, y0, rows, legend, name=None):
    """A small hand-drawn feature (a tongue, a nose) with its top left at
    (x0, y0): rows of legend keys, '.' left as it is."""
    for yy, row in enumerate(rows):
        for xx, c in enumerate(row):
            if c != '.':
                cv.put(x0 + xx, y0 + yy, legend[c], name)


def line_points(x0, y0, x1, y1):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def outward(mask):
    """Per pixel of mask: the summed direction to its undrawn 8-neighbours
    (zero inside), so an edge pixel knows which way it faces."""
    ox = np.zeros((N, N))
    oy = np.zeros((N, N))
    pad = np.pad(mask, 1, constant_values=False)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            nb = pad[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
            w = 1.0 if dx == 0 or dy == 0 else 0.7
            ox += np.where(~nb, dx * w, 0)
            oy += np.where(~nb, dy * w, 0)
    edge = mask & ((ox != 0) | (oy != 0))
    ln = np.sqrt(ox * ox + oy * oy) + 1e-9
    return edge, ox / ln, oy / ln


def fill_holes(cv, colour, name=None):
    """Fill any pixel the animal surrounds but nothing drew (a gap where two
    shapes meet), so the backdrop never shows through it."""
    seen = np.zeros((N, N), bool)
    stack = [(x, y) for x in range(N) for y in (0, N - 1)] + [(x, y) for y in range(N) for x in (0, N - 1)]
    while stack:
        x, y = stack.pop()
        if not (0 <= x < N and 0 <= y < N) or seen[y, x] or cv.on[y, x]:
            continue
        seen[y, x] = True
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    holes = ~seen & ~cv.on
    cv.col[holes] = rgb(colour)
    cv.on |= holes
    if name is not None:
        cv.coat[holes] = name
    return holes


def rim_light(cv, furs, strength=0.6, reach=0.25, also=None):
    """Light the edge pixels that face the rim light (behind, upper right)
    with each coat's rim colour, strongest where they face it squarely.
    `also` (a mask) limits it further."""
    edge, ox, oy = outward(cv.on)
    facing = ox * RIM[0] + oy * RIM[1]
    hit = edge & (facing > reach)
    if also is not None:
        hit &= also
    t = (strength * (0.45 + 0.55 * np.clip((facing - reach) / (0.9 - reach), 0, 1)))[..., None]
    for name, fur in furs.items():
        m = hit & (cv.coat == name)
        cv.col[m] = (cv.col + (fur.rim - cv.col) * t)[m]
    return hit


# ---------------------------------------------------------------- eyes

class Iris:
    """An eye's colours: the iris top (in the lid's shadow), middle and lower
    glow, the pupil, the rim round the opening, the lower lid's edge, and the
    catchlight."""

    def __init__(self, top, mid, low, pupil='#0A0808', rim='#16120F', glint='#FFFFFF', lower=None):
        self.top, self.mid, self.low = rgb(top), rgb(mid), rgb(low)
        self.pupil, self.rim, self.glint = rgb(pupil), rgb(rim), rgb(glint)
        self.lower = rgb(lower) if lower is not None else self.rim


def eye(cv, x0, y0, iris, pattern, open_=1.0, lid=None, closed_curve=1, name='eye'):
    """An eye drawn from `pattern`, rows of keys, with its top left at (x0, y0):

        r  the rim round the opening      w  the lower lid's edge
        t  iris top, in the lid's shadow  m  iris middle     l  iris low glow
        p  pupil                          g  catchlight      h  a dimmer catchlight
        .  not the eye

    open_ 1 is wide open, 0 shut. A closing lid comes down from the top: by
    default the fur already painted there, or `lid`, a function (x, y, fur)
    -> colour that may lighten it. Shut, only the line where the lids meet
    shows, dipping in the middle by closed_curve."""
    h, w = len(pattern), len(pattern[0])
    m = np.array([[c != '.' for c in row] for row in pattern])
    fur = {(x0 + xx, y0 + yy): cv.get(x0 + xx, y0 + yy) for yy in range(h) for xx in range(w)}

    def lid_at(x, y):
        return lid(x, y, fur[(x, y)]) if lid is not None else fur[(x, y)]

    if open_ <= 0.01:
        for (x, y) in fur:
            if m[y - y0, x - x0]:
                c = lid_at(x, y)
                if c is not None:
                    cv.put(x, y, c, 'lid')
        base = y0 + int(round(h * 0.5)) - (1 if closed_curve else 0)
        for xx in range(w):
            col = [yy for yy in range(h) if m[yy, xx]]
            if not col or len(col) < h // 2:
                continue
            u = abs(xx + 0.5 - w / 2) / (w / 2)
            cv.put(x0 + xx, base + int(round(closed_curve * (1 - u * u))), iris.rim, name)
        return
    lid_row = y0 + int(round((1 - open_) * (h - 1) * 0.85))
    keys = {'r': iris.rim, 'w': iris.lower, 't': iris.top, 'm': iris.mid, 'l': iris.low, 'p': iris.pupil,
            'g': iris.glint, 'h': mix(iris.glint, iris.low, 0.5)}
    for yy, row in enumerate(pattern):
        for xx, c in enumerate(row):
            if c == '.':
                continue
            x, y = x0 + xx, y0 + yy
            if y < lid_row:
                f = lid_at(x, y)
                if f is not None:
                    cv.put(x, y, f, 'lid')
            elif y == lid_row and lid_row > y0:
                cv.put(x, y, iris.rim, name)
            elif c == 'h' and open_ < 0.5:
                cv.put(x, y, keys['l'], name)
            else:
                cv.put(x, y, keys[c], name)


# ---------------------------------------------------------------- timing

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def keyed(k, keys):
    """A value from keyframes {frame: value}; held between keys, looping."""
    ks = sorted(keys)
    v = keys[ks[-1]]
    for f in ks:
        if k >= f:
            v = keys[f]
    return v


def loop(k, n=FRAMES, phase=0.0, cycles=1):
    """sin over the loop: seamless."""
    return math.sin(2 * math.pi * (cycles * k / n + phase))


# ---------------------------------------------------------------- backdrop

def studio(edge, mid, pool, centre, radius, top=None, floor=None, squash=1.0, step=3):
    """A studio backdrop: a soft pool of light round `centre` (pixels) fading
    through `mid` to `edge` at the corners. `top`, when given, darkens the top
    rows toward it (where the face's clock sits); `floor` is (y, colour, lip)
    for a cushion or sofa seat along the bottom. Returns fn(x, y)."""
    edge, mid, pool = rgb(edge), rgb(mid), rgb(pool)
    topc = rgb(top) if top is not None else None

    def fn(x, y):
        d = math.hypot((x + 0.5 - centre[0]), (y + 0.5 - centre[1]) * squash) / radius
        if d < 1:
            c = pool + (mid - pool) * ease(d)
        else:
            c = mid + (edge - mid) * ease(min(1.0, (d - 1) / 1.1))
        if topc is not None and y < 30:
            c = c + (topc - c) * 0.55 * ease((30 - y) / 30)
        if floor is not None:
            fy, fc, lip = floor
            if y >= fy:
                c = rgb(lip) if y == fy else rgb(fc) + (rgb(fc) * 0.75 - rgb(fc)) * ease((y - fy) / 10)
        q = step
        return tuple(int(round(v / q) * q) for v in c)
    return fn


# ---------------------------------------------------------------- building

def backdrop_array(backdrop):
    return np.array([[backdrop(x, y) for x in range(N)] for y in range(N)], float)


def frames_of(draw, view, backdrop, n=FRAMES):
    under = backdrop_array(backdrop)
    out = []
    for k in range(n):
        cv = Canvas(under)
        draw(cv, view, k)
        out.append(cv.frame())
    return out


def layer_of(frames):
    return paint_frames(lambda x, y, k: frames[k][y][x], len(frames), max_colors=120)


def build(slug, draw, face_view, art_view, backdrop_face, backdrop_art, text, meta, frames=FRAMES, speed_ms=180,
          background='#000000'):
    """Write the face and the art version with landkit.Builder, which checks
    them (spacing, `pixoo check`) and renders their previews."""
    b = Builder(slug)
    b.add(paint_frames(lambda x, y, k: backdrop_face(x, y), 1), 'bg', only='face')
    b.add(layer_of(frames_of(draw, face_view, backdrop_face, frames)), 'anim', only='face')
    b.art(paint_frames(lambda x, y, k: backdrop_art(x, y), 1), 'bg')
    b.art(layer_of(frames_of(draw, art_view, backdrop_art, frames)), 'anim')
    out = b.finish(background, text, meta, speed_ms=speed_ms, frames=frames)
    print('clock and date contrast:')
    report(slug)
    return out


def quick(draw, view, backdrop, n=FRAMES, scale=8, frames=None, path=None, crop=None):
    """Frames composited in Python (no panel text), side by side at `scale`,
    for fast iteration before a build; `crop` (x0, y0, x1, y1) zooms on part
    of each. Returns the path."""
    frames = frames if frames is not None else list(range(n))
    tiles = []
    bg = backdrop_array(backdrop)
    for k in frames:
        cv = Canvas(bg)
        draw(cv, view, k)
        img = np.where(cv.on[..., None], cv.col, bg)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        if crop:
            im = im.crop(crop)
        tiles.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    tw, th = tiles[0].size
    cols = min(len(tiles), 4)
    rows = (len(tiles) + cols - 1) // cols
    g = 4
    sheet = Image.new('RGB', (cols * (tw + g) - g, rows * (th + g) - g), (30, 30, 30))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * (tw + g), (i // cols) * (th + g)))
    path = path or os.path.join(scratch_dir('portraits'), 'quick.png')
    sheet.save(path)
    return path


def main(slug, draw, face, art, back_face, back_art, text, meta, speed_ms, background, frames=(0, 4, 8, 12)):
    """A portrait generator's command line. With no argument it builds the
    design; `quick` writes the face and art frames at 8x, composited in
    Python without the panel text, and `zoom` the middle of each at 12x,
    to the scratch folder, for a fast look while drawing."""
    what = sys.argv[1] if len(sys.argv) > 1 else 'build'
    d = scratch_dir('portraits')
    if what == 'quick':
        for name, view, back in (('face', face, back_face), ('art', art, back_art)):
            print(quick(draw, view, back, frames=list(frames), path=os.path.join(d, f'{slug}-{name}.png')))
    elif what == 'zoom':
        for name, view, back, crop in (('face', face, back_face, (8, 24, 56, 64)),
                                       ('art', art, back_art, (4, 0, 60, 52))):
            print(quick(draw, view, back, frames=list(frames), scale=12, crop=crop,
                        path=os.path.join(d, f'{slug}-{name}-zoom.png')))
    elif what == 'build':
        build(slug, draw, face, art, back_face, back_art, text, meta, speed_ms=speed_ms, background=background)
    else:
        sys.exit(f'usage: {os.path.basename(sys.argv[0])} [build | quick | zoom]  (build is the default)')


# ---------------------------------------------------------------- review

def _render(path):
    with open(path) as f:
        return render_frames(json.load(f))


def review(slug, scale=4, cols=4):
    """Every frame of the face and the art version at `scale`, as rendered by
    `pixoo preview`: <scratch>/portraits/review-<slug>-face.png and -art.png."""
    outs = []
    for which, path in (('face', os.path.join(DESIGNS, slug, 'scene.json')),
                        ('art', os.path.join(DESIGNS, slug, 'art', 'scene.json'))):
        fr = _render(path)
        S, G = N * scale, 4
        rows = (len(fr) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * (S + G) - G, rows * (S + G + 12) - G), (24, 24, 24))
        dr = ImageDraw.Draw(sheet)
        for i, f in enumerate(fr):
            x, y = (i % cols) * (S + G), (i // cols) * (S + G + 12)
            dr.text((x, y), f'frame {i}', fill=(200, 200, 200))
            sheet.paste(Image.fromarray(f).resize((S, S), Image.NEAREST), (x, y + 12))
        out = os.path.join(scratch_dir('portraits'), f'review-{slug}-{which}.png')
        sheet.save(out)
        outs.append(out)
    return outs


def contact(out, slugs, frame=None, scale=4):
    """Each design's face and art version side by side at `scale`, one design
    per row, at `frame` (default the middle frame)."""
    S, G, L = N * scale, 12, 22
    sheet = Image.new('RGB', (2 * S + 3 * G, len(slugs) * (S + L + G) + G), (22, 22, 24))
    dr = ImageDraw.Draw(sheet)
    for r, slug in enumerate(slugs):
        y0 = G + r * (S + L + G)
        with open(os.path.join(DESIGNS, slug, 'meta.json')) as f:
            title = json.load(f)['title']
        for c, (which, path) in enumerate((('face', os.path.join(DESIGNS, slug, 'scene.json')),
                                           ('art', os.path.join(DESIGNS, slug, 'art', 'scene.json')))):
            fr = _render(path)
            k = len(fr) // 2 if frame is None else frame % len(fr)
            x0 = G + c * (S + G)
            dr.text((x0, y0 + 4), f'{title}: {which}, frame {k} of {len(fr)}', fill=(225, 225, 225))
            sheet.paste(Image.fromarray(fr[k]).resize((S, S), Image.NEAREST), (x0, y0 + L))
    sheet.save(out)
    return out


if __name__ == '__main__':
    usage = 'usage: portrait_kit.py <slug> | contact <out.png> <slug>...'
    if len(sys.argv) < 2 or (sys.argv[1] == 'contact' and len(sys.argv) < 4):
        sys.exit(usage)
    slugs = sys.argv[3:] if sys.argv[1] == 'contact' else sys.argv[1:2]
    unbuilt = [s for s in slugs if not os.path.exists(os.path.join(DESIGNS, s, 'scene.json'))]
    if unbuilt:
        sys.exit(f'not built in {DESIGNS}: {", ".join(unbuilt)} (run its generator first)\n{usage}')
    if sys.argv[1] == 'contact':
        print(contact(sys.argv[2], slugs))
    else:
        for p in review(slugs[0]):
            print(p)
