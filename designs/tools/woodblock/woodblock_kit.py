"""Artists I: The Floating World: what the series' designs share, so ten prints read as one set.

Ten Japanese woodblock prints reinterpreted at 64x64, one a weekday: The Great Wave, Red
Fuji, Plum Garden, Sudden Shower, Evening Snow, Fireworks at Ryogoku, Moon Pine, Kirifuri
Falls, A Gust at Ejiri and Sailing Boats, after Katsushika Hokusai, Utagawa Hiroshige and
Yoshida Hiroshi. Each is drawn by us from the print's composition: never copied, traced or
downsampled from a scan or a photograph. Its big shapes sit where the print has them and
its famous gesture (the wave's claw, the red mountain, the looped pine) reads in a second.
Then one small, calm loop in the print's spirit: few things move, and by little.

The look: the print itself, at 64 px.
- Flat colour areas, each as if cut on its own block, from a small palette: the `wb_*`
  ramps (Prussian blue, indigo, paper, the grey-pink and grey-yellow skies, sumi, vermilion,
  persimmon, pine, ochre). No light model: a print does not shade. Paint fixed colours,
  wb(ramp, step) or C(...); M() and paint_kit's lights still work for a print that needs
  them (lanterns at Ryogoku).
- Keylines: keyline() puts a one-pixel outline in a dark tone of the area's own colour
  round a shape, only on the sides that need it (against the sky, against a paler area).
  Outlining everything turns a 64 px picture into mush.
- Bokashi: ink() thins a pigment on paper (a geometric mix per channel, as ink is, so
  Prussian blue fades through pale blue to the paper and never through grey);
  bokashi_rows() and bokashi() paint smooth graded bands, a colour a row, or stepped into
  flat bands; dither only on still areas (it never shimmers there), never on a moving one.
- No paper noise. A still grain is allowed (paper_grain()); nothing shimmers between frames.
- No text, seals, signatures or cartouche writing; a plain cartouche shape at most.

Layout every face keeps (the panel draws the time and date): the clock at y 6, the date at
y 18, centred, so x 12-52, y 4-24 holds only the sky's calm Prussian-blue band (SKY_TOP),
running off the panel's edges with no box. face_sky() thins that band into the print's own
sky from row 26. Where the print's main shape rises into the clock's space (the wave's
crest, a branch, a peak), lower or rescale it on the face so it stays below row 26 or in
the side columns (x 0-10, 54-63). Nothing changes in x 10-54 above row 28, beside the
clock: put() keeps still paint out of the clock's space and press() refuses a changing
pixel there. The art version has the print's whole composition, the shape in its true
place, and its own sky (art_sky(): the print's top band).

Every design in the series:
- clock in paper cream and date in soft persimmon (TEXT), the same on every design; they
  read on SKY_TOP and on SKY_NIGHT (text_contrast() prints the numbers);
- 16 frames (at most 20) at 120-200 ms, every loop seamless (the seam's step diff no
  bigger than the others);
- nothing blinks or changes brightness faster than twice a second at any pixel, and no
  flash of the panel: build() measures both versions (blink_report()) and fails a design
  that does;
- the moving things in a layer of their own, kept a pixel clear of each other; water,
  foam and colour that shifts may be one `bg` layer (press()), as a print's sea is one block.

How a picture is made with the kit:

    import woodblock_kit as wk
    from woodblock_kit import wb, C

    def paint(v):
        wk.sky(v, wk.face_sky(wk.SKY_YELLOW) if not v.art else wk.art_sky(wk.SKY_YELLOW))
        frames = [compose(v, k) for k in range(v.n)]   # your print, frame by frame:
                                                       # [{(x, y): '#rrggbb'}], painter's order
        wk.press(v, frames, 'sea')                     # still pixels into the scene,
                                                       # changing ones into one layer
        v.anim('boat', boat_frames)                    # a moving thing of its own

    wk.build(SLUG, paint, META, n=16, speed_ms=180)
    wk.review(SLUG, face_keys=(0, 4, 8, 12), art_keys=(0, 8))

What is here:
- TEXT; the wb_* ramps (11 steps, darkest first: 0-2 keyline darks, about 5 the flat
  block colour, 8-10 the pigment thinned toward the paper; a step rounds to the nearest
  of the eleven); PAPER; wb(ramp, step) and hexof(ramp, step); make_ramp() for a
  design's own pigment (register it with register_ramps(), named wb_<design>_<what>);
- skies, (row, colour) stops: SKY_TOP (the face's calm band), SKY_YELLOW, SKY_PINK,
  SKY_DAWN, SKY_DUSK, SKY_NIGHT; face_sky() and art_sky() lay a band over one; sky()
  paints a sky into the backdrop;
- colour: ink(), dark_tone(), mix(), contrast(), smoothstep(); bokashi_rows(), bokashi(),
  paper_grain();
- shapes: put(), rect(), sprite() (letters for steps), bezier(), path(), polygon(), line(),
  edge(), ring(), keyline(), dist_to();
- motion: phase(), bob() (whole-pixel rise and dip, checked against 2 Hz), fall() (drops,
  snow, petals, spray: each falls, fades and is gone, seamless), still_and_moving(),
  press(), over();
- checking: text_contrast(), blink_report() (each pixel's fastest blink, the biggest share
  of the panel that changes in one step and that jumps in brightness), build();
- review: review() writes 8x zooms of chosen frames of each version (keys-face.png,
  keys-art.png), the seams (seam-face.png, seam-art.png: the last two frames and the first
  two) and panel.png, the picture at 1x and 2x as the panel shows it; key_frames(),
  seam_view() and panel_view() do one each.

Running a design, from the repository root, with pixoo built from the same checkout first
on PATH:

    PIXOO_DESIGNS=$HOME/.cache/pixoo-designs python designs/tools/woodblock/great_wave.py

It writes ~/.cache/pixoo-designs/<slug>/ (scene.json, art/scene.json, previews, zoom.png,
zoom-art.png, strip.png and the review images) and prints every check: verify and art
verify, pixoo check of both, the night checks, the text's contrast, the colour counts,
each version's step diffs with the seam, and the blink check. great_wave.py is the first
design and shows the kit in use: the print composed block by block for each frame, its
small parts as letter sprites, the wave's claw placed pixel by pixel, press() and a layer
for each boat.
"""
import colorsys
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import rgb, hexc, mix, contrast, lum  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
from lib import render_frames  # noqa: E402
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, Version,  # noqa: E402,F401
                       in_calm, near_calm, spaced, register_ramps)

# Clock in paper cream, date in soft persimmon: the same on every design in the series.
# Against SKY_TOP's rows 4-25 they read at 10.6 and 6.0 to 1 at the least, against
# SKY_NIGHT's at 14.5 and 8.2 (text_contrast() prints them).
TEXT = ('#F7EEDA', '#F4A27C')

# Nothing may blink faster than this at any pixel (Hz), and no step may make this share of
# the panel jump in brightness at once (a flash).
BLINK_LIMIT_HZ = 2.0
FLASH_SHARE = 0.25


# ---- the palette: one ramp a pigment, darkest first

def make_ramp(keys, steps=11):
    """A ramp of `steps` colours through key colours spread evenly, darkest first."""
    out = []
    for i in range(steps):
        t = i / (steps - 1) * (len(keys) - 1)
        j = min(len(keys) - 2, int(t))
        out.append(mix(keys[j], keys[j + 1], t - j))
    return out


# The paper the prints are on: a warm cream (wb_paper's step 8).
PAPER = '#EFE7D2'

# Seven keys a pigment, so the fourth lands on step 5: the block's flat colour. Steps 0-2
# are its own darks for keylines; 8-10 the pigment thinned on the paper, for bokashi.
paint_kit.register_ramps({
    # bero-ai, Prussian blue: the sea, the skies' top bands, Hiroshige's blues
    'wb_prussian':   make_ramp(['#060F20', '#0D1F3C', '#163258', '#1F4776', '#4C7A9E', '#9DBACA', '#E4EADF']),
    # ai, indigo: duller and greyer: clothes, far hills, shadowed water, night
    'wb_indigo':     make_ramp(['#0A0C18', '#151A2C', '#222A44', '#33405E', '#5A6884', '#9AA2B6', '#DCDDE2']),
    # the paper itself at step 8 (PAPER), white at 10; below it its own greys, for a keyline
    # round snow, foam or a cream sky
    'wb_paper':      make_ramp(['#3A352C', '#6A6252', '#9A907A', '#C2B89E', '#DDD4BA', '#EFE7D2', '#FBF7EC']),
    # the skies' flat colours, at about step 7: a soft grey-pink and a grey-yellow
    'wb_sky_pink':   make_ramp(['#3E2E34', '#6A525A', '#9C8084', '#C9A9A6', '#E2C8BE', '#EEDCD2', '#F7EEE6']),
    'wb_sky_yellow': make_ramp(['#3C3828', '#68604A', '#978C6E', '#C4B994', '#DED3AE', '#ECE4C8', '#F7F2E2']),
    # sumi: black keylines and silhouettes at 1-3, grey washes above
    'wb_sumi':       make_ramp(['#08080A', '#121214', '#1C1C20', '#28282E', '#3C3C44', '#6E6C70', '#B8B4AE']),
    # shu, vermilion: a bridge, a torii, a sun, Red Fuji's flank (with persimmon)
    'wb_vermilion':  make_ramp(['#240806', '#4C120C', '#841F14', '#C23A22', '#DE6446', '#EEA48A', '#F8DCCE']),
    # kaki, persimmon: a softer red-orange: dawn, robes, roofs
    'wb_persimmon':  make_ramp(['#2A1006', '#552210', '#8C3E1A', '#CC6630', '#E48E56', '#F0BC94', '#F8E4CE']),
    # pine green: pines, banks, hills
    'wb_pine':       make_ramp(['#06120C', '#0E2416', '#1A3A24', '#2A5636', '#4E7A54', '#8EA884', '#D2DCC4']),
    # ochre: boats, thatch, straw hats, sand, a yellow ground
    'wb_ochre':      make_ramp(['#241A08', '#4A3812', '#7A5E1C', '#AE8A32', '#CCAC5C', '#E2CE98', '#F4ECD0']),
})
RAMPS = paint_kit.RAMPS
WB_RAMPS = tuple(r for r in RAMPS if r.startswith('wb_'))


def wb(ramp, step):
    """A fixed colour from a wb ramp, by name with or without its 'wb_' (wb('prussian', 5)),
    at a step 0-10 (fractions round)."""
    name = ramp if ramp.startswith('wb_') else 'wb_' + ramp
    return C(ramp_colour(name, step))


def hexof(ramp, step):
    """The '#rrggbb' of wb(ramp, step)."""
    return wb(ramp, step)[1]


# ---- colour: ink on paper

def ink(paper, pigment, density):
    """A pigment printed on a paper colour at `density` (0: the paper, 1: the pigment as
    cut; above 1 darker, as printed twice): a geometric mix per channel, the way ink
    thins on paper, so blue fades through pale blue to cream and never through grey."""
    a, b = rgb(paper), rgb(pigment)
    out = []
    for i in range(3):
        pa, pb = max(1.0, a[i]), max(1.0, b[i])
        out.append(max(0.0, min(255.0, pa * (pb / pa) ** density)))
    return hexc(out)


def dark_tone(colour, lightness=0.28):
    """A dark tone of an area's own colour, for its keyline: its channels scaled down
    together, so the hue stays, to about `lightness` (HLS, 0..1), and to at most half of
    the area's own (a cream's keyline is a warm grey-brown, a blue's a deep blue, not
    black)."""
    r, g, b = (c / 255.0 for c in rgb(colour))
    _, l, _ = colorsys.rgb_to_hls(r, g, b)
    f = min(0.5, lightness / max(l, 1e-6))
    return hexc([255.0 * c * f for c in (r, g, b)])


def smoothstep(t):
    """0 at t <= 0, 1 at t >= 1, easing in and out between."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def bokashi_rows(paper, pigment, y0, y1, top=1.0, bottom=0.0, levels=None, ease=smoothstep):
    """A graded band, as a printer wipes the block: {row: colour} from y0 (the pigment at
    density `top`) to y1 (density `bottom`), eased; paper may be a colour or stops. levels:
    step it into that many flat bands instead of a colour a row (a stepped bokashi)."""
    out = {}
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        d = top + (bottom - top) * ease(t)
        if levels:
            q = round((d - min(top, bottom)) / max(1e-9, abs(top - bottom)) * (levels - 1)) / (levels - 1)
            d = min(top, bottom) + q * abs(top - bottom)
        p = stops_colour(paper, y) if isinstance(paper, (list, tuple)) else paper
        out[y] = ink(p, pigment, d)
    return out


# A 4x4 ordered-dither threshold, for still areas only.
_BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def bokashi(v, pixels, paper, pigment, density, levels=None, dither=False, plane=None):
    """Paint `pixels` with a pigment graded on paper: density(x, y) -> 0..1 (or more).
    levels: quantise the density into that many flat bands (a woodblock look); dither:
    between two bands use a still 4x4 ordered dither, which never shimmers because it
    never moves: never use it on a moving thing. paper may be a colour or a function
    (x, y) -> colour. On the face it keeps out of the clock's space (put())."""
    for (x, y) in pixels:
        d = density(x, y)
        if levels:
            f = d * (levels - 1)
            lo = math.floor(f)
            frac = f - lo
            if dither:
                lo += 1 if frac * 16 > _BAYER[y % 4][x % 4] + 0.5 else 0
            else:
                lo = round(f)
            d = lo / (levels - 1)
        p = paper(x, y) if callable(paper) else paper
        put(v, x, y, C(ink(p, pigment, d)), plane)


def paper_grain(v, pixels, strength=0.02, seed=5, plane=None):
    """A very faint, still grain on painted fixed colours (a share of a step lighter or
    darker a pixel). It is still, so it never shimmers; keep it under 0.03 or it reads as
    noise. Skips the clock's space on the face."""
    pl = plane or v.base
    for (x, y) in pixels:
        p = pl.get(x, y)
        if not p or p[0] != 'c' or (not v.art and near_calm(x, y)):
            continue
        g = (noise(x, y, seed) - 0.5) * 2 * strength
        pl.put(x, y, C(mix(p[1], '#FFFFFF' if g > 0 else '#000000', abs(g))))


# ---- skies, top to bottom as (row, colour) stops

# The face's calm band behind the clock: Prussian blue, deepest at the top, the same in
# every design of the series, running off the panel's edges.
SKY_TOP = [(0, '#0D2343'), (12, '#122B50'), (25, '#18355F')]
# The prints' own skies below it (paper under a thin wash), top to horizon.
SKY_YELLOW = [(0, '#CEC4A2'), (30, '#D6CDAC'), (63, '#E0D8BC')]      # Hokusai's grey-yellow
SKY_PINK = [(0, '#D6BDB6'), (30, '#E4CEC4'), (63, '#EFE0D6')]        # a soft grey-pink
SKY_DAWN = [(0, '#C9B6BC'), (30, '#E6C8B8'), (50, '#F2D6B4'), (63, '#F6E4C6')]   # rose to apricot
SKY_DUSK = [(0, '#5A6A8C'), (24, '#9C8EA0'), (44, '#D4A890'), (63, '#E8C8A4')]   # Hiroshige's evening
SKY_NIGHT = [(0, '#0A0F22'), (12, '#0E1530'), (25, '#131C3C'), (44, '#1C2A4C'), (63, '#2A3858')]
# The band the art version prints at its top: Prussian blue, or the grey of a cloudy print.
BAND_PRUSSIAN = '#18355F'
BAND_GREY = '#6E6A66'


def face_sky(sky, start=26, fade=9, band=SKY_TOP):
    """The face's sky, a stop a row: the calm band (SKY_TOP) to row start-1, then thinning
    over `fade` rows into `sky` (stops, or one colour) as ink thins on paper."""
    out = []
    edge = band[-1][1]
    for y in range(N):
        if y < start:
            out.append((y, stops_colour(band, y)))
            continue
        paper = stops_colour(sky, y) if isinstance(sky, (list, tuple)) else sky
        d = 1.0 - smoothstep((y - start + 1) / float(fade + 1))
        out.append((y, ink(paper, edge, d)))
    return out


def art_sky(sky, band=BAND_GREY, rows=12, top=0.85):
    """The art version's sky, a stop a row: the print's own band at its top (grey, or
    Prussian blue), `top` dense at row 0 and thinning to nothing by row `rows`."""
    out = []
    for y in range(N):
        paper = stops_colour(sky, y) if isinstance(sky, (list, tuple)) else sky
        d = top * (1.0 - smoothstep(y / float(rows)))
        out.append((y, ink(paper, band, d)))
    return out


def sky(v, stops, x0=0, x1=N - 1, y0=0, y1=N - 1):
    """Paint a sky of (row, colour) stops into the backdrop, full width so it runs off
    the panel's edges."""
    for y in range(y0, y1 + 1):
        c = C(stops_colour(stops, y))
        for x in range(x0, x1 + 1):
            v.back.put(x, y, c)


# ---- painting and shapes

def put(v, x, y, p, plane=None):
    """Set pixel (x, y) of a version's scene (or of `plane`) to p, where the version leaves it
    free (not the clock's space on the face) and it is on the panel."""
    x, y = int(round(x)), int(round(y))
    if 0 <= x < N and 0 <= y < N and v.free(x, y):
        (plane or v.base).put(x, y, p)


def rect(v, x0, y0, x1, y1, p, plane=None):
    """Fill x0..x1, y0..y1 (inclusive) with p, or with p(x, y)."""
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            put(v, x, y, p(x, y) if callable(p) else p, plane)


def sprite(v, x0, y0, rows, legend, plane=None):
    """Paint a character grid at (x0, y0): each character in `legend` is that pixel; any
    other ('.', ' ') leaves it. Use letters for steps: never a row of nine or more digits
    (the repository's personal-data scan refuses them)."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                put(v, x0 + i, y0 + j, legend[ch], plane)


def bezier(p0, p1, p2, p3, steps=None):
    """Points along a cubic Bezier from p0 to p3 (controls p1, p2), about four a pixel."""
    if steps is None:
        steps = max(4, int(4 * (math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3))))
    out = []
    for i in range(steps + 1):
        t = i / steps
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def path(start, *segments):
    """A smooth outline from `start` through cubic segments ((c1, c2, end), ...), as one
    list of points; a segment of one point is a straight line to it."""
    pts = [start]
    for seg in segments:
        if len(seg) == 1 or not isinstance(seg[0], (tuple, list)):
            end = seg[0] if len(seg) == 1 else seg
            p = pts[-1]
            n = max(2, int(4 * math.dist(p, end)))
            pts += [(p[0] + (end[0] - p[0]) * i / n, p[1] + (end[1] - p[1]) * i / n) for i in range(1, n + 1)]
        else:
            c1, c2, end = seg
            pts += bezier(pts[-1], c1, c2, end)[1:]
    return pts


def polygon(pts, x0=0, y0=0, x1=N - 1, y1=N - 1):
    """The pixels whose centres lie inside a closed outline (even-odd), within the box."""
    P = np.array(pts, float)
    xs, ys = P[:, 0], P[:, 1]
    xs2, ys2 = np.roll(xs, -1), np.roll(ys, -1)
    out = set()
    for y in range(y0, y1 + 1):
        cy = y + 0.5
        cross = ((ys <= cy) & (ys2 > cy)) | ((ys2 <= cy) & (ys > cy))
        if not cross.any():
            continue
        xi = xs[cross] + (cy - ys[cross]) * (xs2[cross] - xs[cross]) / (ys2[cross] - ys[cross])
        xi.sort()
        for a, b in zip(xi[0::2], xi[1::2]):
            for x in range(max(x0, int(math.ceil(a - 0.5))), min(x1, int(math.floor(b - 0.5))) + 1):
                out.add((x, y))
    return out


def line(x0, y0, x1, y1):
    """The pixels of a straight line from (x0, y0) to (x1, y1), one a column or a row, no
    doubled corners."""
    x0, y0, x1, y1 = (int(round(c)) for c in (x0, y0, x1, y1))
    out = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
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


def dist_to(pts):
    """A function (x, y) -> distance from the pixel's centre to the polyline pts."""
    P = np.array(pts, float)
    A, B = P[:-1], P[1:]
    D = B - A
    L2 = np.maximum((D ** 2).sum(axis=1), 1e-9)

    def f(x, y):
        q = np.array([x + 0.5, y + 0.5])
        t = np.clip(((q - A) * D).sum(axis=1) / L2, 0, 1)
        proj = A + t[:, None] * D
        return float(np.sqrt(((proj - q) ** 2).sum(axis=1)).min())
    return f


_N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
_N8 = _N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def edge(area, sides=None, against=None, eight=False):
    """The pixels of `area` on its own border: those with a neighbour outside it. sides: the
    directions to look ('top', 'bottom', 'left', 'right'; None: all four); against: only
    where the neighbour outside is in this set (the sky, a paler area); eight: count the
    diagonals too (a thicker-looking line on a slope)."""
    area = set(area)
    dirs = {'right': (1, 0), 'left': (-1, 0), 'bottom': (0, 1), 'top': (0, -1)}
    look = [dirs[s] for s in sides] if sides else list(_N4)
    if eight and not sides:
        look = list(_N8)
    out = set()
    for (x, y) in area:
        for dx, dy in look:
            q = (x + dx, y + dy)
            if q not in area and (against is None or q in against):
                out.add((x, y))
                break
    return out


def ring(area, against=None):
    """The pixels just outside `area` (4-neighbour), optionally only those in `against`."""
    area = set(area)
    out = {(x + dx, y + dy) for (x, y) in area for dx, dy in _N4} - area
    return {p for p in out if against is None or p in against}


def keyline(area, colour, sides=None, against=None, outside=False):
    """A one-pixel keyline round an area, as {(x, y): colour}: on its own border pixels (or
    just outside it with outside=True), only on `sides` and only `against` the pixels given
    (see edge()). colour: a colour, or a function (x, y) -> colour, e.g. the dark_tone() of
    what is there. Leave a side open where the area meets a darker one: a print keys only
    what needs it."""
    px = ring(area, against) if outside else edge(area, sides, against)
    return {p: (colour(*p) if callable(colour) else colour) for p in px}


# ---- motion

def phase(k, n, cycles=1, offset=0.0):
    """Where frame k is in a motion that repeats `cycles` times a loop of n frames: 0..1."""
    return (cycles * k / n + offset) % 1.0


def _check_hz(cycles, n, speed_ms, what):
    if speed_ms is None:
        return
    hz = cycles / (n * speed_ms / 1000.0)
    if hz > BLINK_LIMIT_HZ + 1e-9:
        raise ValueError(f'{what}: {cycles:g} cycles in {n} frames at {speed_ms} ms is {hz:.2f} Hz, '
                         f'over the series limit of {BLINK_LIMIT_HZ:g} Hz')


def bob(n, amp=1, cycles=1, offset=0.0, speed_ms=None):
    """A slow rise and dip in whole pixels, a frame each: 0 at rest, down to +amp (rows
    down) and back, `cycles` times a loop, starting at `offset` (0..1). Whole pixels only, so
    a boat or a blossom moves as one piece. Given speed_ms it refuses more than 2 Hz."""
    _check_hz(cycles, n, speed_ms, 'bob')
    return [int(math.floor(amp * 0.5 * (1 - math.cos(2 * math.pi * (cycles * k / n + offset))) + 0.5))
            for k in range(n)]


def fall(n, drops, colours, keep=None):
    """Things that fall or drift and are gone: spray, snow, petals, rain. drops: (frame it
    starts, (x, y), (dx, dy) a frame, frames it lasts); each is drawn in colours[0] at first
    and in the later colours through its last frames (a fade), and wraps round the loop so
    it is seamless. keep(x, y): where a drop may show (behind a wave it is hidden). Two
    drops over the same pixel within a few frames blink; spread their starts and paths."""
    out = [dict() for _ in range(n)]
    for (start, (x0, y0), (dx, dy), life) in drops:
        for i in range(life):
            x, y = int(round(x0 + dx * i)), int(round(y0 + dy * i))
            if not (0 <= x < N and 0 <= y < N) or (keep and not keep(x, y)):
                continue
            j = max(0, i - (life - len(colours)))
            out[(start + i) % n].setdefault((x, y), colours[min(len(colours) - 1, j)])
    return out


def still_and_moving(frames):
    """Split frames ({(x, y): colour} each) into what never changes and what does: a dict
    to paint as the still picture and n frames of only the changing pixels."""
    keys = set().union(*frames)
    still = {p: frames[0][p] for p in keys if all(p in f and f[p] == frames[0][p] for f in frames)}
    moving = [{p: c for p, c in f.items() if p not in still} for f in frames]
    return still, moving


def over(*layers):
    """Stack lists of frames (the first at the back): n frames of the topmost colour a pixel."""
    n = len(layers[0])
    out = []
    for k in range(n):
        f = {}
        for L in layers:
            f.update(L[k])
        out.append(f)
    return out


def press(v, frames, name='print', role='bg', plane=None):
    """Print a composed picture into a version: frames, n of {(x, y): '#rrggbb'} in painter's
    order already flattened. Pixels the same in every frame go into the still scene (or
    `plane`); the ones that change go into one layer `name` with `role` ('bg' for water,
    foam and shifting colour, which are the print's own surface; 'anim' for a thing that
    must keep a pixel clear of other moving things). On the face nothing is printed in the
    clock's space, and it refuses a changing pixel beside it (paint_kit.near_calm: x 10-54,
    rows 0-27), which would move next to the clock."""
    still, moving = still_and_moving(frames)
    for (x, y), c in still.items():
        put(v, x, y, C(c), plane)
    if not v.art:
        near = sorted({p for f in moving for p in f if near_calm(*p)})
        if near:
            raise ValueError(f'{name}: {len(near)} pixels change beside the clock on the face, e.g. {near[:6]}')
    if any(moving):
        v.anim(name, moving, role=role, lit=False)
    return still, moving


# ---- checking

def text_contrast(skies=None, rows=(4, 25)):
    """The clock's and the date's contrast with each sky's rows behind them: {name:
    (clock min, date min)}. Prints them too."""
    skies = skies or {'SKY_TOP': SKY_TOP, 'SKY_NIGHT': SKY_NIGHT}
    out = {}
    for name, stops in skies.items():
        cs = [stops_colour(stops, y) for y in range(rows[0], rows[1] + 1)]
        cl = min(contrast(rgb(TEXT[0]), rgb(c)) for c in cs)
        dt = min(contrast(rgb(TEXT[1]), rgb(c)) for c in cs)
        out[name] = (cl, dt)
        print(f'text on {name}: clock {TEXT[0]} {cl:.1f}:1, date {TEXT[1]} {dt:.1f}:1')
    return out


def lightness(frames):
    """Each frame's CIE L* (0 black .. 100 white), as an array n x 64 x 64."""
    a = np.stack(frames).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > 216 / 24389, np.cbrt(y), (24389 / 27 * y + 16) / 116)
    return 116 * f - 16


def pixel_blinks(seq, swing=8.0):
    """The frames at which a pixel's lightness peaks, round its loop: a peak counts when it
    rises and falls at least `swing` L* (a change the eye sees as a blink)."""
    n = len(seq)
    if seq.max() - seq.min() < swing:
        return []
    i0 = int(np.argmin(seq))
    peaks = []
    rising, ext, ext_s = True, seq[i0], 0
    for s in range(1, n + 1):
        val = seq[(i0 + s) % n]
        if rising:
            if val > ext:
                ext, ext_s = val, s
            elif val < ext - swing:
                peaks.append(ext_s)
                rising, ext, ext_s = False, val, s
        else:
            if val < ext:
                ext, ext_s = val, s
            elif val > ext + swing:
                rising, ext, ext_s = True, val, s
    return peaks


def blink_report(scene, swing=8.0):
    """How fast the scene's pixels blink, its panel text left out: {'fastest_hz', 'where',
    'over' (pixels over BLINK_LIMIT_HZ), 'flash' (the biggest share of the panel whose
    lightness jumps 20 L* or more in one step), 'step' and 'step_at' (the biggest share
    of the panel that changes at all in one step, and the step: k means k -> k+1), 'diffs'
    (each step's summed colour difference, the last the seam), 'rates' (64 x 64 Hz)}. A pixel's rate is one over the shortest time between two of its peaks,
    or its peaks a loop when it has fewer than two."""
    fr = render_frames(dict(scene, device_text=[]))
    n = len(fr)
    step = scene.get('speed_ms', 150) / 1000.0
    L = lightness(fr)
    rates = np.zeros((N, N))
    for y in range(N):
        for x in range(N):
            pk = pixel_blinks(L[:, y, x], swing)
            if len(pk) >= 2:
                gaps = [b - a for a, b in zip(pk, pk[1:])] + [n - pk[-1] + pk[0]]
                rates[y, x] = 1.0 / (min(gaps) * step)
            elif pk:
                rates[y, x] = 1.0 / (n * step)
    jumps = [float((np.abs(L[(k + 1) % n] - L[k]) >= 20).mean()) for k in range(n)]
    changes = [float(np.any(fr[(k + 1) % n] != fr[k], axis=2).mean()) for k in range(n)]
    diffs = [int(np.abs(fr[(k + 1) % n].astype(int) - fr[k].astype(int)).sum()) for k in range(n)]
    y, x = np.unravel_index(int(np.argmax(rates)), rates.shape)
    big = int(np.argmax(changes))
    return {'fastest_hz': float(rates[y, x]), 'where': (int(x), int(y)) if rates[y, x] else None,
            'over': int((rates > BLINK_LIMIT_HZ + 1e-9).sum()), 'flash': max(jumps),
            'step': changes[big], 'step_at': big, 'diffs': diffs, 'rates': rates}


def build(slug, paint, meta, n=16, speed_ms=180, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), write and check both (verify,
    pixoo check, the night checks), then measure how fast every pixel blinks. Returns (path,
    problems, code): problems lists every finding, blinks included. background: under
    everything (default: SKY_TOP). keep: colours to keep exact in the 240-colour fit."""
    bg = background or {"gradient": [SKY_TOP[0][1], SKY_TOP[-1][1]]}
    path, problems, code = paint_kit.build(slug, paint, meta, text, bg, n=n, speed_ms=speed_ms, keep=keep)
    blinks = []
    for name, rel in (('face', 'scene.json'), ('art', os.path.join('art', 'scene.json'))):
        f = os.path.join(DESIGNS, slug, rel)
        if not os.path.exists(f):
            continue
        with open(f) as fh:
            sc = json.load(fh)
        r = blink_report(sc)
        where = f" at {r['where']}" if r['where'] else ''
        print(f"{name} blinks: fastest {r['fastest_hz']:.2f} Hz{where}, {r['over']} px over "
              f"{BLINK_LIMIT_HZ:g} Hz; biggest step {100 * r['step']:.1f}% of the panel changes "
              f"({r['step_at']}->{(r['step_at'] + 1) % n}), {100 * r['flash']:.1f}% jumps 20 L*")
        print(f"{name} step diffs: {r['diffs']} (the last is the seam, {n - 1}->0)")
        if r['over']:
            blinks.append(f"{name}: {r['over']} px blink faster than {BLINK_LIMIT_HZ:g} Hz, "
                          f"fastest {r['fastest_hz']:.2f} Hz{where}")
        if r['flash'] > FLASH_SHARE:
            blinks.append(f"{name}: {100 * r['flash']:.0f}% of the panel jumps in one step (a flash)")
    print('blink check:', blinks or 'clean')
    return path, problems + blinks, code


# ---- review: what the panel shows, larger and at its own size

def _frames(slug, version):
    rel = 'scene.json' if version == 'face' else os.path.join('art', 'scene.json')
    with open(os.path.join(DESIGNS, slug, rel)) as fh:
        return render_frames(json.load(fh))


def _label(im, text, x, y):
    d = ImageDraw.Draw(im)
    d.text((x, y), text, fill=(200, 200, 200))


def key_frames(slug, keys, version='face', scale=8, name=None, frames=None):
    """The listed frames of a version side by side at `scale` (8: a panel pixel is 8 px),
    each numbered, as keys-<version>.png (or `name`) in the design's folder."""
    fr = frames or _frames(slug, version)
    side = N * scale
    sheet = Image.new('RGB', (len(keys) * (side + 8) - 8, side + 16), (36, 36, 36))
    for i, k in enumerate(keys):
        im = Image.fromarray(fr[k % len(fr)].astype('uint8')).resize((side, side), Image.NEAREST)
        sheet.paste(im, (i * (side + 8), 16))
        _label(sheet, f'{version} frame {k % len(fr)}', i * (side + 8) + 2, 2)
    out = os.path.join(DESIGNS, slug, name or f'keys-{version}.png')
    sheet.save(out)
    return out


def seam_view(slug, version='face', scale=8, name=None):
    """The loop's seam at `scale`: its last two frames and its first two, as seam-<version>.png."""
    fr = _frames(slug, version)
    n = len(fr)
    return key_frames(slug, [n - 2, n - 1, 0, 1], version, scale, name or f'seam-{version}.png', fr)


def panel_view(slug, frame=0, name='panel.png'):
    """The face and the art version at the panel's own size and at 2x, side by side on a dark
    ground, as panel.png: how the picture reads from across a room."""
    face, art = _frames(slug, 'face'), _frames(slug, 'art')
    ims = [face[frame % len(face)], art[frame % len(art)]]
    w = 2 * (N + 16) + 2 * (2 * N + 16) + 16
    sheet = Image.new('RGB', (w, 2 * N + 40), (24, 24, 24))
    x = 16
    for scale in (1, 2):
        for im in ims:
            sheet.paste(Image.fromarray(im.astype('uint8')).resize((N * scale, N * scale), Image.NEAREST), (x, 24))
            x += N * scale + 16
    _label(sheet, '1x face, art   2x face, art', 16, 4)
    out = os.path.join(DESIGNS, slug, name)
    sheet.save(out)
    return out


def review(slug, face_keys=(0, 4, 8, 12), art_keys=(0, 4, 8, 12), scale=8):
    """Write the review images: 8x zooms of the key frames of each version, the seams, and
    the 1x/2x panel view. Returns their paths."""
    out = [key_frames(slug, face_keys, 'face', scale), key_frames(slug, art_keys, 'art', scale),
           seam_view(slug, 'face', scale), seam_view(slug, 'art', scale), panel_view(slug)]
    print('review:', ', '.join(out))
    return out
