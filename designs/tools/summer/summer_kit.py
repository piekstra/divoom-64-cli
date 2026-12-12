"""Summer Begins: what the series' five designs share.

A weekday series from 2027-06-21, the first week of summer: one small happy moment in each
picture, bright, warm and playful, with big rounded shapes and few things. Each differs from its
neighbours in place, colour, time of day and tune.

The series' rules
- Loop: 48 frames at 200 ms. One story a loop, quiet before and after it, and an honest join:
  what was dropped, eaten or wound up is back for a reason the viewer sees.
- Face: the clock at y 6 and the date at y 18, on a still, even ground that runs off the panel's
  edges with no box. Nothing changes at x 10-54 above row 28 (paint_kit.near_calm).
- Clock and date: TEXT['dark'] on a light sky, TEXT['light'] on a dark one, chosen with
  build(text=); 4.5:1 or better on every pixel behind them.
- People are 18-30 px high in the art version, with two eyes inside the outline and a small smile.
- No crosses, in any frame: look at poles, masts, fences, window bars and outstretched arms.
- The surest way past the flicker checks: let things change on even frames only (k // 2 * 2).

How a picture is made
A frame is a dict with a colour for every pixel, {(x, y): '#rrggbb'}. Write frame(k, art), which
paints frame k of the face or the art version back to front, and hand it to build():

    import summer_kit as sk

    def frame(k, art):
        f = sk.ground(sk.SKIES['late sun'])
        px, worth = my_dancer(k)
        sk.lay(f, sk.outlined(px))
        return f, worth         # worth: {pixel: how dear it is to calm()}, or return f alone

    if __name__ == '__main__':
        problems, code = sk.build(SLUG, frame, META, text='dark', keep=KEEP)
        sk.review(SLUG, KEYS)
        sk.finish(problems, code)

build() paints every frame twice, fits both versions to one palette, runs calm(), presses them
into scenes, writes them and runs every check on the scenes as written.

What is here
- colour: TEXT; SKIES and SKY_TEXT (late sun, noon, morning, night, hot afternoon, and the text
  pair that reads on each); the su_* ramps, 11 steps from dark to light, and tone(ramp, step)
  with fractional steps; make_ramp() and register_ramps() for a design's own ramps (name them
  su_<design>_<what>); mix(), stops_colour(), noise(x, y, k), the same every time;
- painting: ground, lay, rect, sprite, mirror, moved, line, polygon, curve, thick (a limb),
  disc, ring, outlined, rim (a low light's edge);
- motion: ease, swell, at_frame (a timeline of held poses);
- finishing: calm (EYES, HEAD and BODY say what it must spare), settle, press, build, finish;
- checks: text, blink, flicker, flash, seam (all of them: faults()), eyes_lost, same_twice;
- review pictures in the design's folder: review(), or key_frames, every_frame, panel_view.

midsummer.py is the model for people: jointed figures at any size, with their heads as sprites.
Run this file on its own to see every check refuse a bad picture: python summer_kit.py
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, hexc, mix, contrast, fit_palette  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import N, C, stops_colour, near_calm, register_ramps, finish  # noqa: E402,F401

MAX_HZ = 2.0                # no pixel brightens and dims faster than this
FLICKER_DELTA = 12          # flicker.py's rule: a change of this much luma, back, and again,
FLICKER_SECONDS = 0.5       # in under this long, is a flicker
FLASH_SHARE = 0.10          # no more of the panel may jump 20 L* the same way in one step
SEAM_RATIO = 1.25           # the last frame runs into the first in a step no bigger than the others
MIN_TEXT_CONTRAST = 4.5
TEXT_BOX = (14, 5, 49, 24)  # where a time or a date can be
INK = '#2E1634'             # the dark edge round a figure: plum, not black


# ---- colour

# (clock, date): navy and plum on a light sky, cream and straw on a dark one.
TEXT = {'dark': ('#0A1840', '#5C0A38'), 'light': ('#FFF8E0', '#FFDC7C')}

# Skies, top to bottom as (row, colour) stops, even behind the clock.
SKIES = {
    'late sun': [(0, '#F8CDB4'), (14, '#FBD6AE'), (27, '#FDDFA4'), (40, '#FFE9A6'), (63, '#FFE9A6')],
    'noon': [(0, '#8EDCEC'), (14, '#A2E4EC'), (27, '#B8ECEA'), (42, '#D6F4E8'), (63, '#D6F4E8')],
    'morning': [(0, '#A8DCF4'), (14, '#BCE4F0'), (27, '#D2EEE6'), (42, '#F2F6CE'), (63, '#F2F6CE')],
    'night': [(0, '#0A1030'), (14, '#101A44'), (27, '#1A2656'), (40, '#2C3A70'), (63, '#3A4A80')],
    'hot afternoon': [(0, '#6CCFF0'), (14, '#84D8F0'), (27, '#A0E2F0'), (42, '#CCF0EC'), (63, '#CCF0EC')],
}
SKY_TEXT = {name: 'light' if name == 'night' else 'dark' for name in SKIES}


def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly from dark to light."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


register_ramps({name: make_ramp(keys) for name, keys in {
    'su_grass':  ['#123A34', '#2C6A3C', '#5E9C3E', '#A4CC50', '#E8F08C'],
    'su_leaf':   ['#0E2E30', '#1C5238', '#3A8444', '#74B850', '#C8E47C'],
    'su_wood':   ['#2E1624', '#6A3830', '#A8683E', '#DCA25C', '#FCE0A0'],
    'su_water':  ['#0C2C5C', '#1868A0', '#28ACC8', '#78DEDC', '#EAFFF4'],
    'su_fire':   ['#5A1428', '#B8301E', '#F4701C', '#FFBC38', '#FFF6B8'],
    'su_stone':  ['#2A2440', '#5C5470', '#98909C', '#D0C6BC', '#FFF8E8'],
    'su_skin_a': ['#5C2430', '#B06454', '#E8A484', '#FFD2AE', '#FFECD2'],     # fair
    'su_skin_b': ['#4E1E2A', '#9C5444', '#D48C62', '#F2B88A', '#FFDDB4'],
    'su_skin_c': ['#421A26', '#84442E', '#B8744A', '#DC9C68', '#F8CC98'],
    'su_skin_d': ['#321420', '#643224', '#935838', '#BC7E50', '#E4B080'],
    'su_skin_e': ['#260F1C', '#4C241E', '#74422E', '#9C6242', '#CC946C'],     # deep
    'su_hair_black':  ['#140A1C', '#241428', '#3C2638', '#60444E', '#947468'],
    'su_hair_brown':  ['#28101C', '#4A2420', '#7A4228', '#A86C38', '#DCA860'],
    'su_hair_copper': ['#3C0E18', '#7C2818', '#C0541E', '#EC8C38', '#FFC878'],
    'su_hair_blond':  ['#4C2818', '#946028', '#D0A03C', '#F4D068', '#FFF2B0'],
    'su_hair_grey':   ['#3A3450', '#746E8C', '#ACA6BC', '#DAD6DC', '#FCF8F0'],
    'su_coral':  ['#4C1030', '#A82C40', '#F0604C', '#FF9478', '#FFD0B4'],
    'su_yellow': ['#5A2818', '#B06818', '#F0B020', '#FFDC50', '#FFF6B0'],
    'su_blue':   ['#141E54', '#2850A0', '#489CDC', '#88CCF4', '#D4F2FC'],
    'su_white':  ['#443C64', '#8C84A8', '#CCC4D4', '#F6EEE4', '#FFFFFA'],
    'su_pink':   ['#501440', '#AC3470', '#EC6C9C', '#FFA4BC', '#FFDCE0'],
    'su_mint':   ['#0C3848', '#1C7C78', '#40BCA0', '#8CE4C0', '#DCFCE4'],
    'su_violet': ['#22124C', '#4C3088', '#805CC0', '#B494E0', '#E4D4F8'],
}.items()})


def tone(ramp, step):
    """The colour of `ramp` at a step from 0 (dark) to 10 (light), mixed between its two nearest."""
    r = paint_kit.RAMPS[ramp]
    s = max(0.0, min(len(r) - 1.0, step))
    i = min(len(r) - 2, int(s))
    return mix(r[i], r[i + 1], s - i)


# ---- painting: a frame is {(x, y): '#rrggbb'}

def ground(stops):
    """A whole frame from (row, colour) stops."""
    return {(x, y): stops_colour(stops, y) for y in range(N) for x in range(N)}


def lay(f, *layers):
    """Paint dicts of pixels into a frame, the last on top; what falls off the panel is dropped."""
    for px in layers:
        for (x, y), c in px.items():
            if 0 <= x < N and 0 <= y < N:
                f[(x, y)] = c


def rect(x0, y0, x1, y1, c):
    """The pixels of x0..x1, y0..y1 (inclusive) in one colour, or in c(x, y)."""
    return {(x, y): c(x, y) if callable(c) else c for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def sprite(rows, legend, x0=0, y0=0):
    """A character grid as pixels, its top left at (x0, y0); characters not in legend are clear."""
    return {(x0 + i, y0 + j): legend[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch in legend}


def mirror(px, width):
    """Pixels turned to face the other way, within `width` columns."""
    return {(width - 1 - x, y): c for (x, y), c in px.items()}


def moved(px, dx, dy):
    return {(x + dx, y + dy): c for (x, y), c in px.items()}


def line(x0, y0, x1, y1):
    """The pixels of a straight line, ends included."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(math.floor(x0 + (x1 - x0) * i / n + 0.5), math.floor(y0 + (y1 - y0) * i / n + 0.5)) for i in range(n + 1)]


def polygon(pts):
    """The pixels whose centres lie in a polygon of (x, y) corners, in reading order."""
    out = []
    for y in range(N):
        for x in range(N):
            inside = False
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                    inside = not inside
            if inside:
                out.append((x, y))
    return out


def curve(pts, per=12):
    """A smooth curve through points (Catmull-Rom), `per` samples between each two."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(per):
            t = i / per
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out + [tuple(map(float, pts[-1]))]


def thick(points, c, w=2.0):
    """A limb: every pixel within w / 2 of the line through the points."""
    out = {}
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        dx, dy = xb - xa, yb - ya
        far = dx * dx + dy * dy or 1
        for y in range(math.floor(min(ya, yb) - w), math.ceil(max(ya, yb) + w) + 1):
            for x in range(math.floor(min(xa, xb) - w), math.ceil(max(xa, xb) + w) + 1):
                u = max(0, min(1, ((x - xa) * dx + (y - ya) * dy) / far))
                if math.hypot(x - xa - u * dx, y - ya - u * dy) <= w / 2:
                    out[(x, y)] = c
    return out


def disc(cx, cy, d):
    """The pixels of a disc d px across that stays round. 3 px across is a full square: without
    its corners it would be a cross. For an even d, (cx, cy) is the upper left of its middle four."""
    half, mid, r2 = (d - 1) // 2, (d - 1) / 2.0, d * d / 4.0
    return [(cx - half + i, cy - half + j) for j in range(d) for i in range(d)
            if d <= 3 or (i - mid) ** 2 + (j - mid) ** 2 <= r2]


def ring(cx, cy, d, thick=1):
    """The edge of a disc, `thick` px wide."""
    inner = set(disc(cx, cy, d - 2 * thick))
    return [q for q in disc(cx, cy, d) if q not in inner]


def outlined(px, edge=INK, corners=False):
    """Pixels with a one-pixel edge round them, so a figure stands out from what is behind it."""
    near = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (corners or not (i and j))]
    out = {(x + i, y + j): edge for (x, y) in px for i, j in near}
    out.update(px)
    return out


def rim(px, light='#FFF0B8', side=(-1, 0), amount=0.35, spare=()):
    """A low light's edge on a figure: pixels with nothing beside them on `side` turn towards
    `light`, but for the colours in `spare`. Use it before outlined()."""
    return {(x, y): mix(c, light, amount) if (x + side[0], y + side[1]) not in px and c not in spare else c
            for (x, y), c in px.items()}


# ---- motion

def ease(u):
    """0 at u <= 0, 1 at u >= 1, easing in and out between."""
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def swell(k, up, full, down, rest):
    """A light that answers the story once: 0 until frame `up`, 1 from `full` to `down`, 0 from `rest`."""
    return ease((k - up) / max(1, full - up)) - ease((k - down) / max(1, rest - down))


def at_frame(timeline, k):
    """The last entry of [(first frame, value), ...] that has begun."""
    return [v for f, v in timeline if f <= k][-1]


# ---- finishing: one palette, then calm, then into the scene

EYES, HEAD, BODY, BEHIND = 12, 5, 2, 1      # how dear a pixel is to calm()


def luma(c):
    r, g, b = rgb(c)
    return 0.299 * r + 0.587 * g + 0.114 * b


def _unlike(a, b):
    return sum(abs(i - j) for i, j in zip(rgb(a), rgb(b)))


def calm(frames, worth=None, step=11.9):
    """Where a pixel would turn lighter, darker and lighter again (or the other way) in three steps
    running, by `step` luma or more each, one frame takes the colour it has a frame before or after,
    or a neighbour's: the choice nearest its own colour that leaves no speck, and cheapest in
    `worth`, for each frame {pixel: EYES, HEAD or BODY} (BEHIND where not named), so that faces give
    way last. Returns how many it changed: many means it is breaking up a figure. Run it after the
    palette fit, which can make a small step of light big enough to show. (From skate_park.py.)"""
    n, held = len(frames), 0
    worth = worth or [{}] * n
    around = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]

    def bad(seq):
        lum = [luma(c) for c in seq]
        turn = [lum[(k + 1) % n] - lum[k] for k in range(n)]
        return [k for k in range(n) if min(abs(turn[(k + i) % n]) for i in range(3)) >= step
                and turn[k] * turn[(k + 1) % n] < 0 and turn[(k + 1) % n] * turn[(k + 2) % n] < 0]
    for p in frames[0]:
        if len({f[p] for f in frames}) == 1:
            continue
        for _ in range(16):
            seq = [f[p] for f in frames]
            now, best = bad(seq), None
            for a in {(k + to) % n for k in now for to in range(4)}:
                beside = [frames[a][q] for q in ((p[0] + i, p[1] + j) for i, j in around) if q in frames[a]]
                lost = sum(_unlike(seq[a], q) < 60 for q in beside)
                for c in {seq[(a - 1) % n], seq[(a + 1) % n], *beside} - {seq[a]}:
                    left = len(bad(seq[:a] + [c] + seq[a + 1:]))
                    kin = sum(_unlike(c, q) < 60 for q in beside)
                    score = ((_unlike(seq[a], c) + 60) * worth[a].get(p, BEHIND) + 250 * left + 12 * lost
                             + 350 * (max(0, 3 - kin) + 7 * (kin < 2))), a, c
                    if left < len(now) and (best is None or score < best):
                        best = score
            if best is None:
                break
            frames[best[1]][p] = best[2]
            held += 1
    return held


def eyes_lost(before, after, worth):
    """Frames in which calm() or the palette changed an eye or a mouth, worth EYES, by a lot."""
    hurt = {k: sum(_unlike(before[k][p], after[k][p]) > 90 for p, w in worth[k].items() if w >= EYES and p in after[k])
            for k in range(len(after))}
    hurt = {k: v for k, v in hurt.items() if v}
    return [f'eyes or mouths are lost in frames {sorted(hurt)}'] if hurt else []


def settle(versions, worths, keep=(), colours=236):
    """Fit both versions ({art: frames}, changed in place) to one palette, then calm each, in that
    order. Returns what is wrong with the faces."""
    drawn = {art: [dict(f) for f in frames] for art, frames in versions.items()}
    fit_palette([f for frames in versions.values() for f in frames], colours, keep=set(keep))
    found = []
    for art, frames in versions.items():
        name = 'art' if art else 'face'
        print(name, 'pixels held back:', calm(frames, worths[art]))
        found += [f'{name}: {p}' for p in eyes_lost(drawn[art], frames, worths[art])]
    return found


def press(v, frames, name='summer'):
    """Print full frames into a version: every pixel's first colour into the backdrop, the pixels
    that change into one moving layer. Refuses any change beside the clock on the face."""
    moving = [dict() for _ in frames]
    for p in frames[0]:
        cs = [f[p] for f in frames]
        v.back.put(*p, C(cs[0]))
        if len(set(cs)) > 1:
            if not v.art and near_calm(*p):
                raise ValueError(f'{name}: {p} changes beside the clock on the face')
            for k, c in enumerate(cs):
                moving[k][p] = c
    if any(moving):
        v.anim(name, moving, role='light', lit=False)


def same_twice(frame, n, art):
    """Paint every frame, then every frame again in the other order, and refuse a picture that
    differs or leaves a pixel bare. Returns (frames, worths)."""
    def paint(k):
        got = frame(k, art)
        return got if isinstance(got, tuple) else (got, {})
    first = [paint(k) for k in range(n)]
    again = {k: paint(k) for k in reversed(range(n))}
    for k, (f, _) in enumerate(first):
        if len(f) != N * N:
            raise ValueError(f'frame {k} paints {len(f)} pixels, not {N * N}')
        if f != again[k][0]:
            raise ValueError(f'frame {k} is not the same when painted again')
    order = [(x, y) for y in range(N) for x in range(N)]
    return [{p: f[p].upper() for p in order} for f, _ in first], [w for _, w in first]


# ---- checks: each takes rendered frames (n, 64, 64, 3) and returns what is wrong, [] when nothing

def lightness(frames):
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    return 116 * np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116) - 16


def text_faults(frames, text, box=TEXT_BOX):
    """The clock's and the date's lowest contrast with any pixel they can cover, in any frame."""
    x0, y0, x1, y1 = box
    under = np.unique(np.stack(frames)[:, y0:y1 + 1, x0:x1 + 1].reshape(-1, 3), axis=0)
    out = []
    for kind, colour in zip(('clock', 'date'), text):
        low = min(contrast(rgb(colour), tuple(int(v) for v in c)) for c in under)
        print(f'  {kind} {colour}: {low:.1f}:1 at its lowest')
        if low < MIN_TEXT_CONTRAST:
            out.append(f'{kind}: {low:.1f}:1, under {MIN_TEXT_CONTRAST:g}:1')
    return out


def _peaks(seq, swing):
    """The frames at which a looping sequence peaks, ignoring waves under `swing`."""
    n, i0, peaks = len(seq), int(np.argmin(seq)), []
    if seq.max() - seq.min() < swing:
        return peaks
    rising, ext, at = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if (val > ext) if rising else (val < ext):
            ext, at = val, s
        elif abs(val - ext) > swing:
            if rising:
                peaks.append(at)
            rising, ext, at = not rising, val, s
    return peaks


def blink_faults(frames, speed_ms, swing=8.0):
    """Pixels that brighten and dim by `swing` L* faster than MAX_HZ."""
    n, dt, L = len(frames), speed_ms / 1000.0, lightness(frames)
    fastest, where, over = 0.0, None, 0
    for y in range(N):
        for x in range(N):
            pk = _peaks(L[:, y, x], swing)
            if pk:
                hz = 1.0 / (min([b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]) * dt)
                over += hz > MAX_HZ + 1e-9
                if hz > fastest:
                    fastest, where = hz, (x, y)
    print(f'  fastest blink: {fastest:.2f} Hz at {where}')
    return [f'{over} px blink faster than {MAX_HZ:g} Hz, e.g. {where}'] if over else []


def flicker_faults(frames, speed_ms):
    """Pixels that go on, off and on again (FLICKER_DELTA luma each) in under FLICKER_SECONDS, as
    the library's flicker.py measures it."""
    n, dt = len(frames), speed_ms / 1000.0
    lu = np.stack([0.299 * f[..., 0].astype(float) + 0.587 * f[..., 1] + 0.114 * f[..., 2] for f in frames])
    steps, found = np.roll(lu, -1, axis=0) - lu, {}
    for y, x in zip(*np.nonzero(np.abs(steps).max(axis=0) >= FLICKER_DELTA)):
        turns = []
        for k in range(n):
            d = steps[k, y, x]
            if abs(d) >= FLICKER_DELTA and (not turns or turns[-1][1] != np.sign(d)):
                turns.append((k, np.sign(d)))
        if len(turns) >= 2 and turns[0][1] == turns[-1][1]:
            turns = turns[1:]
        if len(turns) < 3:
            continue
        ks = [k for k, _ in turns] + [k + n for k, _ in turns]
        best = min((ks[i + 2] - ks[i]) * dt for i in range(len(turns)))
        if best < FLICKER_SECONDS:
            found[(int(x), int(y))] = best
    print(f"  flicker: {f'{len(found)} px' if found else 'none'}")
    return [f'{len(found)} px flicker in under {FLICKER_SECONDS:g} s, e.g. {min(found, key=found.get)}'] if found else []


def flash_faults(frames):
    """A step in which too much of the panel brightens, or darkens, by 20 L*. A large person moving
    lights some pixels and darkens others; a flash is all one way."""
    L, n = lightness(frames), len(frames)
    most = max(float((way * (L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n) for way in (1, -1))
    print(f'  jumps 20 L* one way in one step: {100 * most:.2f}% of the panel at most')
    return [f'{100 * most:.1f}% of the panel jumps in one step (a flash)'] if most > FLASH_SHARE else []


def seam_faults(frames):
    """A last step, back into frame 0, that changes more than any other step does."""
    n = len(frames)
    d = [int(np.abs(frames[(k + 1) % n].astype(int) - frames[k].astype(int)).sum()) for k in range(n)]
    print(f'  step changes: {min(d[:-1])} to {max(d[:-1])}, the seam {d[-1]}')
    return [f'the loop jumps: its seam changes {d[-1]}, the biggest other step {max(d[:-1])}'] \
        if d[-1] > SEAM_RATIO * max(d[:-1]) else []


def faults(frames, speed_ms, text=None):
    """Every check on a version's rendered frames; text: the (clock, date) colours on a face."""
    return ((text_faults(frames, text) if text else []) + blink_faults(frames, speed_ms)
            + flicker_faults(frames, speed_ms) + flash_faults(frames) + seam_faults(frames))


def build(slug, frame, meta, text='dark', n=48, speed_ms=200, keep=()):
    """Paint both versions with frame(k, art), settle them, then write and check them: the shared
    checks (verify, pixoo check, the night checks), then the series' own on the scenes as written.
    text: 'dark' or 'light', the TEXT pair that reads on the sky. keep: colours the palette fit may
    not touch. Returns (problems, code) for finish()."""
    pair, frames, worths = TEXT[text], {}, {}
    for art in (False, True):
        frames[art], worths[art] = same_twice(frame, n, art)
    found = settle(frames, worths, {c.upper() for c in keep})
    under = {'gradient': [frames[False][0][(0, 0)], frames[False][0][(0, N - 1)]]}
    _, problems, code = paint_kit.build(slug, lambda v: press(v, frames[v.art]), meta, pair, under,
                                        n=n, speed_ms=speed_ms, keep={c.upper() for c in keep})
    for name in ('face', 'art'):
        print(f'{name}:')
        found += [f'{name}: {p}' for p in faults(_frames(slug, name), speed_ms, pair if name == 'face' else None)]
    print('summer checks:', found or 'clean')
    return problems + found, code


# ---- review pictures

def _frames(slug, version):
    with open(os.path.join(DESIGNS, slug, 'scene.json' if version == 'face' else 'art/scene.json')) as fh:
        return render_frames(dict(json.load(fh), device_text=[]))


def _preview(slug, version):
    """The frames as the panel shows them: the face with its clock and date, from its preview."""
    with Image.open(os.path.join(DESIGNS, slug, 'preview.gif' if version == 'face' else 'art/preview.gif')) as gif:
        out = []
        for i in range(gif.n_frames):
            gif.seek(i)
            out.append(np.array(gif.convert('RGB').resize((N, N), Image.NEAREST)))
        return out


def _sheet(ims, cols, scale, gap, out):
    side, rows = N * scale, -(-len(ims) // cols)
    sheet = Image.new('RGB', (cols * (side + gap) - gap, rows * (side + gap) - gap), (36, 36, 36))
    for i, im in enumerate(ims):
        im = Image.fromarray(im.astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i % cols * (side + gap), i // cols * (side + gap)))
    sheet.save(out)
    return out


def key_frames(slug, keys, version='face', scale=8, cols=4):
    """The listed frames at `scale`, as zoom-moments-<version>.png in the design's folder."""
    fr = _preview(slug, version)
    return _sheet([fr[k] for k in keys], cols, scale, 4, os.path.join(DESIGNS, slug, f'zoom-moments-{version}.png'))


def every_frame(slug, version='face', scale=3, cols=8):
    """Every frame in order, as frames-<version>.png."""
    return _sheet(_preview(slug, version), cols, scale, 3, os.path.join(DESIGNS, slug, f'frames-{version}.png'))


def panel_view(slug, keys):
    """The listed frames of the face, then of the art, at the panel's own size and at 2x: panel.png."""
    ims = [_preview(slug, v)[k] for v in ('face', 'art') for k in keys]
    w = len(ims) * (2 * N + 12) + 12
    sheet = Image.new('RGB', (w, 3 * N + 36), (12, 12, 12))
    for i, im in enumerate(ims):
        im = Image.fromarray(im.astype('uint8'))
        sheet.paste(im, (12 + i * (2 * N + 12), 12))
        sheet.paste(im.resize((2 * N, 2 * N), Image.NEAREST), (12 + i * (2 * N + 12), N + 24))
    out = os.path.join(DESIGNS, slug, 'panel.png')
    sheet.save(out)
    return out


def review(slug, keys):
    """All the review pictures: eight key moments at 8x, every frame, and the panel's own size."""
    for version in ('face', 'art'):
        key_frames(slug, keys, version)
        every_frame(slug, version)
    panel_view(slug, [keys[0], keys[len(keys) // 2]])


# ---- every check refuses a bad picture

def self_test():
    """Feed each check a good picture, which it must pass, and a bad one, which it must refuse."""
    n, ms = 48, 200
    still = np.zeros((n, N, N, 3), int) + np.array(rgb('#182858'))
    sheet = {(x, y): '#182858' for y in range(N) for x in range(N)}
    ticks = []

    def changed(box, values):
        a = still.copy()
        x0, y0, x1, y1 = box
        for k in range(n):
            a[k, y0:y1 + 1, x0:x1 + 1] += values(k)
        return list(a)

    def refused(call):
        try:
            call()
        except ValueError as e:
            return [str(e)]
        return []

    def drifts(k, art):     # a picture that depends on how often it was painted
        ticks.append(k)
        return dict(sheet) | {(5, 5): hexc((len(ticks) % 255, 0, 0))}

    def pressed(p):
        frames = [dict(sheet) | {p: '#FFFFFF' if 10 <= k < 30 else '#182858'} for k in range(n)]
        return refused(lambda: press(paint_kit.Version(False, n), frames))

    def restless(calmed):   # one pixel on, off, on and off again in four frames running
        f = [dict(sheet) | {(30, 40): '#50609C' if k in (20, 22) else '#182858'} for k in range(n)]
        if calmed:
            calm(f)
        a = still.copy()
        a[:, 40, 30] = [rgb(g[(30, 40)]) for g in f]
        return flicker_faults(list(a), ms)

    def winks(dear):        # an eye that comes for one frame among restless ones: calm() must spare it
        f = [dict(sheet) | {(30, 40): '#F0F0F0' if k in (20, 22) else '#182858'} for k in range(n)]
        w = [{(30, 40): EYES} if k == 22 else {} for k in range(n)]
        before = [dict(g) for g in f]
        calm(f, w if dear else None)
        return eyes_lost(before, f, w if dear else [{(30, 40): EYES}] * n)

    spot = (5, 40, 5, 40)
    cases = [
        ('text, light pair', text_faults(list(still), TEXT['light']),
         text_faults(changed((20, 10, 20, 10), lambda k: 110), TEXT['light'])),
        ('text, dark pair', text_faults(changed((0, 0, 63, 63), lambda k: 160), TEXT['dark']),
         text_faults(list(still), TEXT['dark'])),
        ('blink', blink_faults(changed(spot, lambda k: 60 * (k % 24 < 12)), ms),
         blink_faults(changed(spot, lambda k: 60 * (k % 2)), ms)),
        ('flicker', flicker_faults(changed(spot, lambda k: 60 * (k % 24 < 12)), ms),
         flicker_faults(changed(spot, lambda k: 60 * (k in (20, 22))), ms)),
        ('flash', flash_faults(changed((0, 40, 63, 63), lambda k: 5 * min(k, n - k))),
         flash_faults(changed((0, 40, 63, 63), lambda k: 100 * (k >= 20)))),
        ('seam', seam_faults(changed((0, 40, 9, 49), lambda k: 2 * min(k, n - k))),
         seam_faults(changed((0, 40, 9, 49), lambda k: 2 * k))),
        ('press beside the clock', pressed((5, 10)), pressed((30, 20))),
        ('painted twice', refused(lambda: same_twice(lambda k, art: dict(sheet), n, False)),
         refused(lambda: same_twice(drifts, n, False))),
        ('bare pixel', [], refused(lambda: same_twice(lambda k, art: {(0, 0): '#000000'}, n, False))),
        ('calm', restless(True), restless(False)),
        ('eyes', winks(True), winks(False)),
    ]
    print()
    wrong = []
    for name, good, bad in cases:
        ok = not good and bool(bad)
        print(f"{'ok  ' if ok else 'FAIL'} {name}: good picture {good or 'passes'}; bad picture {bad or 'PASSES'}")
        wrong += [] if ok else [name]
    for name, stops in SKIES.items():
        low = [min(contrast(rgb(t), rgb(stops_colour(stops, y))) for y in range(4, 26)) for t in TEXT[SKY_TEXT[name]]]
        print(f"{'ok  ' if min(low) >= MIN_TEXT_CONTRAST else 'FAIL'} sky '{name}': {SKY_TEXT[name]} pair, "
              f'clock {low[0]:.1f}:1, date {low[1]:.1f}:1')
        wrong += [] if min(low) >= MIN_TEXT_CONTRAST else [name]
    for d in range(2, 25):  # a round thing has no one-pixel arms
        rows = [sum(1 for q in disc(30, 30, d) if q[1] == y) for y in sorted({q[1] for q in disc(30, 30, d)})]
        if rows != rows[::-1] or min(rows) < max(2, d // 4) or max(rows) != d:
            wrong.append(f'disc {d}')
    print('self test:', wrong or 'clean')
    return wrong


if __name__ == '__main__':
    sys.exit(1 if self_test() else 0)
