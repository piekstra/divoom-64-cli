#!/usr/bin/env python
"""Gallery (art) versions of the 11 seasonal clock faces.

Each face leaves the upper middle as empty sky for the panel's clock and
date. The art version is the same picture with no panel text and a few
small additions in that space, so it reads as a finished piece.

For each slug this loads `<slug>/scene.json` from the output folder
(designs/build, or $PIXOO_DESIGNS), drops `device_text`, inserts art-only
layers at chosen depths, and writes `<slug>/art/scene.json`, `meta.json` and
the previews. It never writes outside `<slug>/art/`. The faces come from the
generators in ../autumn, ../winter and ../spring, so run those first.

    seasonal_art.py            # all eleven
    seasonal_art.py spring     # some of them
"""
import pathlib
import copy
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                'landscape'))
from lib import Grid, sprite, anim_sprite, write, verify, run_check, previews, render_frames  # noqa: E402
from landkit import frames_of, noise, FRAMES, DESIGNS  # noqa: E402

SLUGS = ['spring', 'summer', 'autumn', 'winter', 'easter', 'st-patricks', 'valentines',
         'independence-day', 'halloween', 'thanksgiving', 'new-year']

NATURE = {'spring', 'summer', 'autumn', 'winter'}

# Used only when <slug>/meta.json does not exist.
META = {
    'spring': ("Blossom Moon",
               "A cherry tree at dusk under a crescent moon, with drifting petals and a glowing stone lantern "
               "#spring #cherryblossom #pixelart"),
    'summer': ("Summer Evening",
               "Sunset clouds and the first stars over a quiet beach, with a palm and a striped umbrella "
               "#summer #sunset #pixelart"),
    'autumn': ("Harvest Moon",
               "Geese fly past a harvest moon over red and gold maples and a park bench "
               "#autumn #harvestmoon #pixelart"),
    'winter': ("Winter Wreath",
               "A wreath and warm string lights above a frosted window, with cocoa and a candle "
               "#winter #cozy #pixelart"),
    'easter': ("Easter Morning",
               "A hot-air balloon painted like an egg drifts by soft clouds over a basket of eggs and tulips "
               "#easter #spring #pixelart"),
    'st-patricks': ("Rainbow Evening",
                    "Stars, a slim moon and twilight clouds over a rainbow, shamrocks and a pot of gold "
                    "#stpatricksday #rainbow #pixelart"),
    'valentines': ("Hearts and Roses",
                   "A garland of hearts over roses, a love letter and candlelight, with hearts drifting up "
                   "#valentinesday #love #pixelart"),
    'independence-day': ("Fireworks over the Porch",
                         "Fireworks bloom high over the trees, seen from a porch hung with bunting "
                         "#fourthofjuly #fireworks #pixelart"),
    'halloween': ("Bats and the Full Moon",
                  "Bats flit past a cloud-wrapped full moon over three jack-o'-lanterns and an owl "
                  "#halloween #fullmoon #pixelart"),
    'thanksgiving': ("Harvest Table",
                     "A wreath of autumn leaves over a harvest table with turkey, pie and candles "
                     "#thanksgiving #harvest #pixelart"),
    'new-year': ("Midnight Fireworks",
                 "Fireworks bloom over the city as the ball drops at midnight "
                 "#newyear #fireworks #pixelart"),
}


# ---------------------------------------------------------------- colour

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexc([a[i] + (b[i] - a[i]) * t for i in range(3)])


_sky_cache = {}


def sky(slug, x, y):
    """The face's colour at (x, y) in frame 0 with the panel text left out."""
    if slug not in _sky_cache:
        sc = json.loads(pathlib.Path(os.path.join(DESIGNS, slug, 'scene.json')).read_text())
        sc['device_text'] = []
        _sky_cache[slug] = render_frames(sc)[0]
    return hexc(_sky_cache[slug][int(y)][int(x)])


# ---------------------------------------------------------------- drawing

def ramp_chars(n, first='1'):
    """n legend characters for a colour ramp: '1', '2', ..."""
    return [chr(ord(first) + i) for i in range(n)]


def cloud_mask(puffs, base=None):
    """Union of ellipses (cx, cy, rx, ry), cut flat at y > base."""
    pts = set()
    for cx, cy, rx, ry in puffs:
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and (base is None or y <= base):
                    pts.add((x, y))
    return pts


def shade_mask(g, pts, body, lit, shade, light='top'):
    """Body colour, a lit rim on the side facing the light, shade on the other."""
    for x, y in pts:
        up, down = (x, y - 1) not in pts, (x, y + 1) not in pts
        if light == 'top':
            c = lit if up else (shade if down else body)
        else:
            c = lit if down else (shade if up else body)
        g.set(x, y, c)


def streak(g, x0, x1, y, rows, chars):
    """A thin sunset cloud: stacked bars, each row (dx0, dx1) inset from [x0, x1].
    chars[i] colours row i."""
    for i, (a, b) in enumerate(rows):
        g.hline(x0 + a, x1 - b, y + i, chars[i])


def wisp(g, x0, x1, y, top='T', body='B', lit='L', frag=True):
    """A long tapered dusk cloud, lit from below: a short top row, a full body
    row, a lit underside offset towards one end, and small torn ends."""
    n = x1 - x0
    g.hline(x0 + n // 4, x1 - n // 3, y, top)
    g.hline(x0, x1, y + 1, body)
    g.hline(x0 + n // 6, x1 - n // 8, y + 2, lit)
    g.set(x0 + n // 6 - 1, y + 2, body)
    if frag:
        g.hline(x0 - 4, x0 - 2, y + 1, body)
        g.hline(x1 + 2, x1 + 3, y + 2, lit)


def flap(g, x, y, pose, ch):
    """A distant bird, 3 wide, body at (x, y + 1): pose 0 wings up, 1 down."""
    if pose == 0:
        g.blit([f"{ch}.{ch}", f".{ch}."], x - 1, y)
    else:
        g.blit([f".{ch}.", f"{ch}.{ch}"], x - 1, y + 1)


def wing_pose(k, phase, period=8):
    """Slow wing beat: wings up for half of `period` frames, down for the rest.
    (A level pose reads as a dash at this size.)"""
    return 0 if (k + phase) % period < period // 2 else 1


def burst(cx, cy, start, rmax, pal, rays=8, launch=3, frames=FRAMES):
    """A soft chrysanthemum in the faces' firework style: a rising spark, rings
    that bloom outward with fading trails, then a drooping fade. pal is
    (brightest, bright, dim, dimmest) as legend chars a b c d."""
    out = [Grid() for _ in range(frames)]
    seq = []
    for i in range(launch):
        y = cy + 2 * (launch - i) + 1
        seq.append([('pt', cx, y, 'c' if i == 0 else 'b'), ('pt', cx, y + 1, 'd')])
    seq.append([('pt', cx, cy, 'a')])
    seq.append([('ring', 1, 'a', 0, 4), ('pt', cx, cy, 'b')])
    for r in range(2, rmax + 1):
        n = rays if r >= 3 else 8
        parts = [('ring', r, 'a' if r < rmax else 'b', 0, n)]
        if r - 1 >= 2:
            parts.append(('ring', r - 1, 'b' if r < rmax else 'c', 0, rays if r - 1 >= 3 else 8))
        if r - 2 >= 2:
            parts.append(('ring', r - 2, 'c' if r < rmax else 'd', 0, rays if r - 2 >= 3 else 8))
        if r == rmax:
            parts.append(('mid', r - 1, 'a', 0, rays))
        seq.append(parts)
    seq.append([('ring', rmax, 'c', 1, rays), ('mid', rmax - 1, 'b', 1, rays)])
    seq.append([('ring', rmax, 'd', 2, rays), ('mid', rmax - 1, 'c', 2, rays)])
    seq.append([('mid', rmax - 1, 'd', 3, rays)])
    for k, parts in enumerate(seq):
        g = out[(start + k) % frames]
        for p in parts:
            if p[0] == 'pt':
                g.set(p[1], p[2], p[3])
                continue
            kind, r, c, droop, n = p
            off = 0.5 if kind == 'mid' else 0.0
            for i in range(n):
                th = 2 * math.pi * (i + off) / n
                g.set(cx + round(r * math.cos(th)), cy + round(r * math.sin(th)) + droop, c)
    return out, {'a': pal[0], 'b': pal[1], 'c': pal[2], 'd': pal[3]}


def stars(x, y, w, h, count, seed, colors, intensity=0.6):
    return {"type": "effect", "effect": "stars", "x": x, "y": y, "w": w, "h": h, "count": count,
            "seed": seed, "colors": colors, "intensity": intensity}


# ---------------------------------------------------------------- scenes
# Each returns a list of (before, layer, role): `layer` goes in just before
# the face's layer number `before` (len(layers) means on top).

def spring(face):
    s = 'spring'
    moon = '#FFF0D0'
    adds = []
    # The face keeps its stars to the corners; the art spreads a few more.
    adds.append((0, stars(14, 1, 37, 12, 5, 31, ["#FFF4E0", "#E8D8FF"], 0.55), 'bg'))

    # Dusk wisps lit pink from below by the afterglow at the horizon. They go
    # above the star layers so a star never shows through a cloud.
    g = Grid()
    wisp(g, 18, 34, 7)
    wisp(g, 30, 50, 15)
    leg = {'T': mix(sky(s, 30, 12), '#C27C9C', 0.16), 'B': mix(sky(s, 30, 12), '#C27C9C', 0.34),
           'L': mix(sky(s, 30, 12), '#F09AC0', 0.55)}
    adds.append((10, sprite(g, leg), 'bg'))

    # Petals carried up on the breeze from the tree: each drifts right and
    # down a little over the loop, fading in and out so the loop is seamless.
    petal = ['#FFC2DA', '#F09AC0', '#C25A8B']

    def draw(g, k, u):
        for (x0, y0, ph) in ((29, 21, 0), (37, 19, 6), (45, 22, 11)):
            t = ((k + ph) % FRAMES) / FRAMES
            x = x0 + 9 * t
            y = y0 + 4 * t + math.sin(2 * math.pi * t * 1.5) * 1.2
            fade = min(t / 0.25, (1 - t) / 0.25, 1.0)
            c = '3' if fade < 0.45 else ('2' if fade < 0.9 else '1')
            g.set(x, y, c)
    pet = anim_sprite(frames_of(draw), {'1': petal[0], '2': petal[1], '3': mix(sky(s, 40, 18), petal[1], 0.45)})
    adds.append((10, pet, 'anim'))
    return adds


def summer(face):
    s = 'summer'
    leg = face['layers'][0]['legend']
    adds = []
    adds.append((1, stars(13, 1, 39, 9, 4, 44, ["#FFF0E0"], 0.6), 'bg'))
    # Sunset streaks lit from below by the sun at the horizon centre.
    g = Grid()
    streak(g, 12, 40, 17, [(6, 4), (0, 0), (3, 8)], ['t', 'b', 'u'])
    streak(g, 31, 54, 22, [(4, 3), (0, 0), (5, 6)], ['t', 'b', 'u'])
    streak(g, 20, 33, 11, [(2, 3), (0, 0)], ['t', 'u'])
    # Underside glow is warmer the nearer the sun (x 32).
    out = Grid()
    for (x, y) in g.lit():
        c = g.get(x, y)
        if c == 'u':
            d = abs(x - 32)
            c = 'U' if d < 6 else ('u' if d < 13 else 'v')
        out.set(x, y, c)
    cl = {'t': leg['b'], 'b': leg['e'], 'v': leg['h'], 'u': leg['j'], 'U': leg['l']}
    adds.append((1, sprite(out, cl), 'bg'))

    return adds


def autumn(face):
    s = 'autumn'
    adds = []
    # A harvest moon with a faint warm halo.
    cx, cy, r = 36, 11, 5
    halo = '#8E5A48'
    adds.append((0, {"type": "circle", "x": cx, "y": cy, "r": r + 3, "color": halo, "fill": True,
                     "opacity": 0.10}, 'bg'))
    adds.append((0, {"type": "circle", "x": cx, "y": cy, "r": r + 2, "color": halo, "fill": True,
                     "opacity": 0.12}, 'bg'))
    g = Grid()
    g.ellipse(cx, cy, r + 0.4, r + 0.4, 'm')
    for (x, y) in g.lit():
        if (x - cx) + (y - cy) > 4.5:
            g.set(x, y, 'M')
    for (x, y) in ((cx - 2, cy - 2), (cx - 1, cy - 2), (cx - 2, cy - 1), (cx + 1, cy + 1), (cx + 2, cy + 1),
                   (cx + 2, cy + 2), (cx - 3, cy + 2)):
        g.set(x, y, 'c')
    adds.append((0, sprite(g, {'m': '#F6D8A0', 'M': '#E2B878', 'c': '#EAC48A'}), 'bg'))

    # A V of geese that has just flown past the moon, heading left, in the
    # face's distant-flock colour, wings beating slowly and out of step.
    geese = [(20, 12, 0), (23, 10, 5), (26, 8, 10), (23, 14, 3), (26, 16, 8)]

    def draw(g, k, u):
        for (x, y, ph) in geese:
            flap(g, x, y - 1, wing_pose(k, ph, period=16), 'v')
    adds.append((1, anim_sprite(frames_of(draw), {'v': '#6A5876'}), 'anim'))
    return adds


def winter(face):
    adds = []
    top = len(face['layers'])
    # String lights swagged across the top of the wall from a hook at the
    # centre, where the wreath's ribbon hangs from too.
    warm = ['#FFF6D8', '#FFD772', '#FFA436']
    wire = '#4A2F1A'

    def swag(x0, x1, sag):
        pts = []
        for x in range(x0, x1 + 1):
            t = (x - x0) / (x1 - x0)
            pts.append((x, 1 + round(sag * 4 * t * (1 - t))))
        return pts
    ws = swag(0, 31, 4) + swag(32, 63, 4)
    bulbs = [p for i, p in enumerate(ws) if i % 5 == 2 and abs(p[0] - 32) > 2]

    # A wreath of pine on a red ribbon above the window: darker needles at
    # the rim and lower right, lighter tips upper left, a few berries, a bow.
    cx, cy = 32, 15
    g = Grid()
    for (x, y) in ws:
        g.set(x, y, 'D')
    for y in range(cy - 8, cy + 9):
        for x in range(cx - 8, cx + 9):
            d = math.hypot(x - cx, y - cy)
            n = noise(x, y, 3)
            if 3.2 <= d <= 7.0 or (7.0 < d <= 7.8 and n > 0.55):
                lit = (cx - x) + (cy - y)
                if d > 6.4 or d < 3.9:
                    c = 'p'
                elif lit > 2 and n > 0.3:
                    c = 'G'
                elif n > 0.45 or lit > 0:
                    c = 'g'
                else:
                    c = 'p'
                g.set(x, y, c)
    for (x, y) in ((cx - 5, cy - 3), (cx + 5, cy - 1), (cx - 4, cy + 4), (cx + 3, cy - 5), (cx - 6, cy + 1),
                   (cx + 4, cy + 4)):
        g.set(x, y, 'r')
    g.vline(cx, 1, cy - 7, 'R')
    g.blit(['RR.RR', 'RrRrR', '.R.R.', 'R...R'], cx - 2, cy + 4)
    adds.append((top, sprite(g, {'D': wire, 'p': '#1C4A44', 'g': '#2A6050', 'G': '#3E7A5E',
                                 'r': '#D8344E', 'R': '#B8352E'}), 'deco'))

    # The bulbs twinkle slowly, each on its own phase; they glow, so 'light'.
    def draw(g, k, u):
        for i, (x, y) in enumerate(bulbs):
            lvl = 0.5 + 0.5 * math.cos(2 * math.pi * (k / FRAMES + i * 0.37))
            g.set(x, y + 1, '1' if lvl > 0.75 else ('2' if lvl > 0.3 else '3'))
    adds.append((top, anim_sprite(frames_of(draw), {'1': warm[0], '2': warm[1], '3': warm[2]}), 'light'))
    return adds


def easter(face):
    s = 'easter'
    adds = []
    # Two soft cumulus clouds: white tops, a lavender underside taken from the
    # violet egg, the body a little of the sky showing through.
    g = Grid()
    big = cloud_mask([(19.5, 11.6, 2.8, 2.2), (25, 9.2, 4.0, 4.0), (30.6, 10.4, 3.0, 3.0),
                      (34.2, 12, 2.2, 1.6), (27, 12.3, 9.5, 1.5)], base=13)
    small = cloud_mask([(42, 21.6, 2.4, 1.6), (45, 20.2, 2.6, 2.6), (48, 21.4, 2.0, 1.5)], base=22)
    shade_mask(g, big | small, 'b', 'l', 's', light='top')
    sk = sky(s, 30, 12)
    leg = {'l': '#FFF8EC', 'b': mix(sk, '#FFF8EC', 0.90), 's': mix(sk, '#C3A3F0', 0.70)}
    adds.append((0, sprite(g, leg), 'bg'))

    # A hot-air balloon painted like an Easter egg, bobbing a pixel.
    balloon = ['..VVVVv..',
               '.VwVVVVv.',
               'VVVVVVVVv',
               'YYYYYYYYy',
               'PPPPPPPPp',
               'PwPwPwPwp',
               '.PPPPPPp.',
               '..PPPPp..',
               '...ppp...',
               '...t.t...',
               '...hqh...']

    def draw(g, k, u):
        g.blit(balloon, 38, 4 + (1 if k >= FRAMES // 2 else 0))
    pal = {'V': '#C3A3F0', 'v': '#8C66D0', 'w': '#FFF8EC', 'Y': '#F6DC72', 'y': '#E0A93A', 'P': '#F6A6C4',
           'p': '#D9608F', 't': '#E8DCCB', 'h': '#B07A42', 'q': '#8A5A30'}
    adds.append((len(face['layers']), anim_sprite(frames_of(draw), pal), 'anim'))
    return adds


def st_patricks(face):
    s = 'st-patricks'
    adds = []
    adds.append((0, stars(13, 1, 39, 10, 5, 17, ["#F4FFE8"], 0.6), 'bg'))
    # A slim crescent, drawn like the spring face's moon, in the star colour.
    g = Grid()
    g.blit(['....mm.',
            '..mm...',
            '.mm....',
            '.mm....',
            'mm.....',
            '.mm....',
            '.mmm...',
            '..mmmm.'], 17, 3)
    g.set(20, 4, 'h')
    adds.append((0, sprite(g, {'m': '#F4FFE8', 'h': '#C9D8C0'}), 'bg'))
    # Twilight wisps lit from below by the green glow at the horizon; above
    # the face's star layers so no star shows through them.
    g = Grid()
    wisp(g, 25, 46, 15)
    wisp(g, 36, 49, 6)
    sk = sky(s, 36, 12)
    leg = {'T': mix(sk, '#5E9C86', 0.18), 'B': mix(sk, '#5E9C86', 0.36), 'L': mix(sk, '#9AD2B4', 0.50)}
    adds.append((len(face['layers']), sprite(g, leg), 'bg'))
    return adds


def valentines(face):
    s = 'valentines'
    adds = []
    string = '#6E4048'
    g = Grid()
    x0, x1, sag = 12, 51, 7
    pts = []
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        y = round(sag * 4 * t * (1 - t))
        pts.append((x, y))
        g.set(x, y, 's')
    big = ['hh.hh', 'hHhhh', 'hhhhh', '.hhh.', '..h..']
    small = ['p.p', 'ppp', '.p.']
    for i, x in enumerate((18, 25, 32, 39, 46)):
        y = dict(pts)[x]
        if x == 32:
            g.blit(big, x - 2, y + 1)
        else:
            g.blit(small, x - 1, y + 1)
    adds.append((8, sprite(g, {'s': string, 'h': '#D8344E', 'H': '#FF8A9A', 'p': '#E9A0AC'}), 'deco'))

    # Two small hearts rise from the outer roses, swaying, fading in and out
    # through the scene's own reds (the string, then the tablecloth).
    def draw(g, k, u):
        for (x0, y0, ph) in ((26, 28, 0), (38, 29, 8)):
            t = ((k + ph) % FRAMES) / FRAMES
            y = y0 - 10 * t
            x = x0 + math.sin(2 * math.pi * t) * 1.3
            fade = min(t / 0.3, (1 - t) / 0.3, 1.0)
            c = '1' if fade > 0.9 else ('2' if fade > 0.45 else '3')
            g.blit([f"{c}.{c}", f"{c}{c}{c}", f".{c}."], round(x) - 1, round(y))
    pal = {'1': '#E9A0AC', '2': '#A8485C', '3': '#6E4048'}
    adds.append((len(face['layers']), anim_sprite(frames_of(draw), pal), 'anim'))
    return adds


def independence_day(face):
    adds = []
    adds.append((0, stars(13, 1, 40, 8, 4, 27, ["#FFFFFF", "#E6E8FF"], 0.6), 'bg'))
    fr, leg = burst(24, 11, 2, 6, ("#FFF6E0", "#FF5A5A", "#A8323A", "#4A1C2A"), rays=12)
    adds.append((3, anim_sprite(fr, leg), 'anim'))
    fr, leg = burst(42, 15, 10, 5, ("#FFFFFF", "#E6E8FF", "#7F88B0", "#343A5C"), rays=10)
    adds.append((3, anim_sprite(fr, leg), 'anim'))
    return adds


def halloween(face):
    adds = []
    adds.append((0, stars(13, 4, 38, 10, 4, 21, ["#FFFFFF"], 0.5), 'bg'))
    # Moonlit wisps: one across the lower half of the moon, one behind the
    # bare tree's branches. Lit along the top, in the moon halo's purple.
    g = Grid()
    wisp(g, 42, 61, 8, top='l', body='b', lit='s')
    wisp(g, 18, 32, 17, top='l', body='b', lit='s')
    adds.append((5, sprite(g, {'b': '#2E2044', 'l': '#6A5A8A', 's': '#221836'}), 'bg'))

    # Three bats flitting in small loops, wings up, spread, down, spread.
    up = ['b.......b', 'bb.b.b.bb', '.bbbbbbb.', '...bbb...']
    spread = ['...b.b...', 'bbbbbbbbb', '.b.bbb.b.', '....b....']
    down = ['...b.b...', '..bbbbb..', '.bb.b.bb.', 'b.......b']

    def draw(g, k, u):
        for (x, y, ph, sx) in ((24, 8, 0, 1), (37, 13, 5, -1), (46, 20, 11, 1)):
            t = (k + ph) % FRAMES
            shape = (up, spread, down, spread)[(t // 2) % 4]
            a = 2 * math.pi * t / FRAMES
            g.blit(shape, x - 4 + round(math.sin(a) * 2 * sx), y + round(math.cos(a)))
    adds.append((len(face['layers']), anim_sprite(frames_of(draw), {'b': '#46355E'}), 'anim'))
    return adds


def thanksgiving(face):
    adds = []
    # A harvest wreath of autumn leaves on the wall, in the colours of the
    # leaf garland along the table: twelve leaves, each with a tip breaking
    # the outline, a dark seam between leaves, lighter towards the candles'
    # light above, darker below; hung on a ribbon of the runner's cream.
    cx, cy = 32, 13
    n = 12
    hue = ['K', 'o', 'y', 'k', 'O', 'o', 'K', 'y', 'k', 'O', 'o', 'Y']
    lighter = {'k': 'K', 'K': 'O', 'o': 'O', 'O': 'Y', 'y': 'Y', 'Y': 'Y'}
    darker = {'k': 'r', 'K': 'k', 'o': 'k', 'O': 'o', 'y': 'o', 'Y': 'y'}
    g = Grid()
    for y in range(cy - 9, cy + 10):
        for x in range(cx - 9, cx + 10):
            d = math.hypot(x - cx, y - cy)
            a = math.atan2(y - cy, x - cx) % (2 * math.pi)
            seg = a / (2 * math.pi) * n
            i_, f = int(seg) % n, seg - int(seg)
            tip = abs(f - 0.5) < 0.18 and 7.0 < d <= 8.2
            if not (3.6 <= d <= 7.0 or tip):
                continue
            c = hue[i_]
            if y - cy < -2:
                c = lighter[c]
            elif y - cy > 2:
                c = darker[c]
            if (f < 0.12 or f > 0.88) and d > 4.6:
                c = 'd'
            elif d < 4.3:
                c = 'r'
            g.set(x, y, c)
    g.vline(cx, 0, cy - 9, 'n')
    bow = ['cc...cc', 'cCc.cCc', '.ccCcc.', '.c...c.']
    for ry, row in enumerate(bow):
        for rx, ch in enumerate(row):
            x, y = cx - 3 + rx, cy - 8 + ry
            if ch != '.':
                g.set(x, y, ch)
            elif g.get(x, y) != '.':
                g.set(x, y, 'd')  # the bow's shadow on the leaves
    leg = {'d': '#4A1A14', 'r': '#6E2A18', 'o': '#C8561E', 'O': '#E07A2A', 'y': '#D99A34', 'Y': '#F0BE50',
           'k': '#9A2A1A', 'K': '#B83A24', 'n': '#B89A74', 'c': '#CDB08A', 'C': '#B89A74'}
    adds.append((1, sprite(g, leg), 'deco'))
    return adds


def new_year(face):
    adds = []
    fr, leg = burst(22, 12, 3, 6, ("#FFFFFF", "#FFE08A", "#E0A93C", "#5E3E12"), rays=12)
    adds.append((15, anim_sprite(fr, leg), 'anim'))
    fr, leg = burst(43, 9, 11, 5, ("#FFFFFF", "#EEF1FA", "#AEB6D2", "#383E62"), rays=10)
    adds.append((15, anim_sprite(fr, leg), 'anim'))
    return adds


BUILDERS = {
    'spring': spring, 'summer': summer, 'autumn': autumn, 'winter': winter, 'easter': easter,
    'st-patricks': st_patricks, 'valentines': valentines, 'independence-day': independence_day,
    'halloween': halloween, 'thanksgiving': thanksgiving, 'new-year': new_year,
}

# Roles for verify. The faces' own roles are not recorded with them; this
# reads animated sprites as anim, static sprites as deco, shapes and effects
# as bg, except where a static sprite is plainly backdrop (sky, wallpaper).
BACKDROP = {'summer': {0}}


def face_roles(slug, face):
    roles = []
    for i, l in enumerate(face['layers']):
        if l['type'] == 'sprite' and i not in BACKDROP.get(slug, ()):
            roles.append('anim' if l.get('poses') else 'deco')
        else:
            roles.append('bg')
    return roles


# ---------------------------------------------------------------- build

def build(slug):
    src = os.path.join(DESIGNS, slug)
    face = json.loads(pathlib.Path(os.path.join(src, 'scene.json')).read_text())
    adds = BUILDERS[slug](copy.deepcopy(face))
    roles0 = face_roles(slug, face)

    layers, roles, new = [], [], set()
    n = len(face['layers'])
    for i in range(n + 1):
        for before, layer, role in adds:
            if before == i:
                new.add(len(layers))
                layers.append(layer)
                roles.append(role)
        if i < n:
            layers.append(face['layers'][i])
            roles.append(roles0[i])

    art = copy.deepcopy(face)
    art['name'] = slug + '-art'
    art['layers'] = layers
    art['device_text'] = []
    out = os.path.join(src, 'art')
    path = os.path.join(out, 'scene.json')
    write(path, art)

    meta_src = os.path.join(src, 'meta.json')
    if os.path.exists(meta_src):
        m = json.loads(pathlib.Path(meta_src).read_text())
        meta = {'title': m['title'], 'category': m.get('category', 'nature' if slug in NATURE else 'holiday'),
                'description': m.get('description', META[slug][1])}
    else:
        meta = {'title': META[slug][0], 'category': 'nature' if slug in NATURE else 'holiday',
                'description': META[slug][1]}
    with open(os.path.join(out, 'meta.json'), 'w') as f:
        json.dump(meta, f, indent=1)
        f.write('\n')

    previews(path, out)
    code, report = run_check(path)
    problems = verify(art, roles, calm=(0, 0, -1, -1))
    mine = [p for p in problems if new & {int(m) for m in re.findall(r'layer (\d+)', p)}]
    print(f'{slug}: {len(layers)} layers ({len(new)} new at {sorted(new)}); check exit {code}: '
          f'{report.splitlines()[-1] if report else ""}')
    for p in mine:
        print('  NEW:', p)
    print(f'  face-only spacing findings: {len(problems) - len(mine)}')
    return code, mine


def main(argv):
    slugs = argv or SLUGS
    bad = [s for s in slugs if s not in BUILDERS]
    assert not bad, f'unknown: {bad}'
    worst = 0
    for s in slugs:
        code, mine = build(s)
        worst = max(worst, code, 1 if mine else 0)
    return worst


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
