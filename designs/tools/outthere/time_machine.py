"""time-machine: Time Machine, the last of Film III: Out There.

After H. G. Wells, The Time Machine (1895), from the book's words only: a glittering frame of brass,
with ivory and clear crystal in it, a saddle to sit on and small levers.

The picture. A study at dusk, panelled in deep green and walnut, with a bookcase, an oil lamp, a
patterned rug and a tall round-topped window. On the rug stands the machine, a design of our own. A
brass frame with a scroll at each end carries a walnut deck. At the back stands a ring of four
cut crystal rods in two brass hoops, then a red buttoned saddle on a brass post, then a lever with
an ivory knob and three plain dials. A top hat and a cup of tea on a small table show that somebody was
here a moment ago.

Face and art. The art version has a large window behind the machine. On the face the window is a
narrow one at the right, beside the clock, which hangs on the dark panelling.

The loop, 48 frames at 200 ms. Dusk, and quiet. The lever tips forward, the hands of the dials turn
and the crystal rods begin to glow, one after another. Outside, one whole day goes by: night and a
crossing moon, dawn, day and a crossing sun, and dusk again. The tree takes a year over it, from bare
to blossom to leaf to gold. Then the lever comes back, the glow eases and the tea is still steaming.

The lever and the hands are held for two frames or more in each pose; the window changes in
many small steps. On the face nothing above row 28 changes but the window and what is beside it.
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outthere_kit as ok  # noqa: E402
from outthere_kit import N, ease, glaze, held, mix, ot, shine  # noqa: E402

SLUG = 'time-machine'
FRAMES, SPEED = 48, 200
META = {"title": "Time Machine", "category": "creative",
        "description": "After H. G. Wells, The Time Machine (1895): a brass and crystal machine wakes in a quiet study, "
                       "and a whole day and year go by outside the window. #timemachine #scifi #pixelart"}

ok.register_ramps({name: ok.make_ramp(keys) for name, keys in {
    'ot_time_green':   ['#050C0E', '#0C1E1C', '#16342C', '#28523F', '#4A7C58'],
    'ot_time_crystal': ['#1C3450', '#4C7C98', '#8CC0CC', '#C8ECEC', '#FFFFFF'],
    'ot_time_drape':   ['#180A18', '#34142C', '#5C2440', '#8C3C50', '#C46C6C'],
}.items()})
INK = '#120A10'             # the dark line round the machine
FACE_LIT, FACE_LOW, TICK, HAND = '#FFF4D4', '#DCC49C', '#8C6444', '#2A1420'
IVORY, IVORY_LOW = '#FFF2D4', '#C8AC84'
RED, RED_HI, RED_LOW, RED_DEEP = '#B41E30', '#E4544C', '#841428', '#540C20'
LAMP, LAMP_HI, GLOW = '#FFC068', '#FFF4CC', '#8CF4E4'

PANE = {True: (21, 46, 4, 37), False: (55, 62, 5, 36)}      # the glass: left, right, top, foot


# ---- time

LEVER = [(0, 114), (6, 104), (8, 94), (10, 84), (40, 94), (42, 104), (44, 114)]
BIG = [(0, 315)] + [(10 + 2 * i, 315 + 45 * (i + 1)) for i in range(16)]        # two turns, one way
SMALL = [(0, 0)] + [(11 + 4 * i, 45 * (i + 1)) for i in range(8)]       # one turn
SKY = [(0, '#3C2E66', '#F09058'), (9, '#3C2E66', '#F09058'), (16, '#0C1440', '#26407C'), (24, '#0C1440', '#2C4884'),
       (29, '#5C6CB0', '#F8B890'), (33, '#4494DC', '#B4E0F0'), (38, '#4494DC', '#C4E2E4'), (45, '#3C2E66', '#F09058'),
       (48, '#3C2E66', '#F09058')]
# how bright it is outside, and the colour that its light has in the room
OUT = [(0, 0.35), (9, 0.35), (16, 0.08), (24, 0.1), (29, 0.6), (33, 1.0), (38, 1.0), (45, 0.35), (48, 0.35)]


def along(stops, k):
    """The share of the way between the two stops round frame k, and those stops."""
    i = max(j for j, s in enumerate(stops[:-1]) if s[0] <= k)
    a, b = stops[i], stops[i + 1]
    return a, b, (k - a[0]) / (b[0] - a[0])


def outside(k):
    a, b, u = along(OUT, k)
    return a[1] + (b[1] - a[1]) * u


def glow_of(i, k):
    """Rod i's light: each wakes a moment after the one before, and goes out in the same order."""
    return ok.swell(k, 8 + 2 * i, 15 + 2 * i, 31 + 1.5 * i, 39 + 1.5 * i)


# ---- the window

def arch(art, x, y, grow=0.0):
    """True inside the glass, or inside it grown by some px on every side."""
    x0, x1, y0, y1 = PANE[art]
    mid, half = (x0 + x1) / 2, (x1 - x0 + 1) / 2
    if abs(x - mid) > half + grow or y > y1 + grow:
        return False
    return y >= y0 + half or math.hypot(x - mid, y - y0 - half + 0.5) <= half + grow + 0.1


TREE = {  # its foot, its branches, and the lumps of its crown (x, y, r)
    True: ((38, 34), [[(38, 34), (38, 28), (37.5, 22), (38, 13)], [(38, 27), (33, 22), (31, 16)], [(38, 25), (42, 20), (44, 15)], [(38, 21), (35, 15)], [(34, 23), (30, 21)]],
           [(37, 13, 4.6), (32, 18, 4.2), (43, 17, 4.0), (37, 20, 4.4), (41, 12, 3.2)]),
    False: ((60, 34), [[(60, 34), (60, 26), (60, 20)], [(60, 27), (57.5, 23)], [(60, 25), (62, 22)]],
            [(60, 20, 2.8), (58, 24, 2.4), (62, 24, 2.4)])}


def crown(k):
    """The tree's leaves: (how full, light tone, dark tone). Bare, blossom, leaf, gold, bare. Asked
    for a little earlier or later at each place, so that one colour spreads through the last."""
    stages = [(0, 0.0, '#F8B4C8', '#C87898'), (11, 0.0, '#F8B4C8', '#C87898'), (18, 1.0, '#F8B4C8', '#C87898'), (25, 1.0, '#F8B4C8', '#C87898'), (28, 1.0, '#ECDCA0', '#B8A468'),
              (31, 1.0, '#74B848', '#3C7C3C'), (34, 1.0, '#74B848', '#3C7C3C'), (38, 1.0, '#F0A830', '#B86420'), (40, 1.0, '#F0A830', '#B86420'),
              (45, 0.0, '#E09030', '#A85820'), (48, 0.0, '#F8B4C8', '#C87898')]
    a, b, u = along(stages, k)
    return a[1] + (b[1] - a[1]) * u, mix(a[2], b[2], u), mix(a[3], b[3], u)


def across(art, u, top):
    """A place on the arc that the moon and the sun take, u from 0 (rising) to 1 (set)."""
    x0, x1, y0, y1 = PANE[art]
    r = 5 if art else 4
    return x0 - r + (x1 - x0 + 2 * r) * u, top + (24 if art else 22) * (2 * u - 1) ** 2


def view(f, art, k):
    """All that is outside, through the glass only."""
    x0, x1, y0, y1 = PANE[art]
    a, b, u = along(SKY, k)
    high, low, lit = mix(a[1], b[1], u), mix(a[2], b[2], u), outside(k)
    night = ok.swell(k, 10, 17, 22, 28)
    g = {}
    foot = y1 - (5 if art else 5)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if arch(art, x, y):
                g[(x, y)] = mix(high, low, round(ease((y - y0) / (foot - y0)) * 10) / 10)
    for i, (x, y) in enumerate(((24, 15), (29, 8), (34, 5), (43, 9), (32, 27), (45, 24)) if art else ((57, 9), (60, 13), (56, 17))):
        glaze(g, (x, y), '#E8F0FF', night * (0.8 if i % 2 == 0 else 0.5))
    r = 3.3 if art else 2.0
    mx, my = across(art, (k - 10) / 17, 9 if art else 10)
    if 10 <= k <= 27:
        for q in list(g):
            d = math.hypot(q[0] - mx, q[1] - my)
            glaze(g, q, '#A8C4F0', 0.4 * max(0, 1 - d / (r * 2.6)) * night)
        ok.soft_disc(g, mx, my, r, '#F4F4E4', 0.96, 1.2)
        if art:
            ok.soft_disc(g, mx + 1, my + 0.6, 1.0, '#C8D0D8', 0.6, 1.0)
    sx, sy = across(art, (k - 26) / 19, 8 if art else 10)
    if 26 <= k <= 45:
        for q in list(g):
            d = math.hypot(q[0] - sx, q[1] - sy)
            glaze(g, q, '#FFE8A0', 0.55 * max(0, 1 - d / (r * 3.2)))
        ok.soft_disc(g, sx, sy, r + 0.3, mix('#FFF6C0', '#FFB048', abs(2 * (k - 26) / 19 - 1) ** 2), 1.0, 1.2)
    # two hills, then the lawn
    dark = mix('#141C44', '#F0A878' if not 27 < k < 40 else '#B8D8E8', 0.12 + 0.3 * lit)
    for (x, y), c in list(g.items()):
        h = foot - 2 - (3.0 if art else 2.0) * math.sin((x - x0) / (x1 - x0) * 2.6 + 0.3)
        if y >= h:
            g[(x, y)] = mix(dark, '#5C90A0', 0.55 * max(0, lit - 0.3))
        if y >= foot - 0.8 * math.sin((x - x0) / 5.0):
            g[(x, y)] = mix('#101C2C', '#60A04C', 0.12 + 0.8 * lit)
        if y >= foot + 3:
            g[(x, y)] = mix('#0C1624', '#4C883C', 0.12 + 0.8 * lit)
    _, branches, lumps = TREE[art]
    bark = mix('#140E1C', '#6C4430', 0.1 + 0.75 * lit)
    for j, b in enumerate(branches):
        for x, y in ok.curve(b, 12):
            for w in ((0, 1) if art and j == 0 and y > 24 else (0,)):
                q = (math.floor(x + 0.5) + w, math.floor(y + 0.5))
                if q in g:
                    g[q] = bark
    full = crown(k)[0]
    if full > 0:
        dim = 0.6 + 0.4 * ease(lit / 0.8)
        for q in list(g):
            best = max((r0 - math.hypot(q[0] - x, q[1] - y), x, y, r0) for x, y, r0 in lumps)
            part = best[0] + 0.5 + 0.9 * (ok.noise(*q, 3) - 0.5)
            if part > 0:
                _, light, shade = crown(max(0, min(46, k + 4 * ok.noise(*q, 6) - 2)) if 20 < k < 44 else k)
                side = ((best[1] - q[0]) * 0.5 + (best[2] - q[1])) / best[3] + 0.7 * (ok.noise(*q, 8) - 0.5)
                c = mix('#1C2450', light if side > -0.05 else shade, dim)
                glaze(g, q, c, ease(full * 1.5 - 0.5 * ok.noise(*q, 5)) * min(1, part * 1.6))
    f.update(g)


# ---- the study, which stands still

BOOKS = ['#6C2430', '#24485C', '#8C6428', '#3C5834', '#5C3454', '#A07C4C', '#2C3C64', '#74402C']


def bookcase(f, art):
    """A walnut bookcase at the left, plain spines, and a niche for the lamp."""
    right, shelves = (11, (3, 14, 25, 38, 49)) if art else (9, (3, 14, 25, 38, 49))
    for y in range(N):
        for x in range(0, right + 1):
            if y < 50:
                f[(x, y)] = ot('ot_walnut', 1.2)
    for s, (a, b) in enumerate(zip(shelves, shelves[1:])):
        if s != 1:
            x, i = 0, 0
            while x < right - 1:
                w = 2 + int(2 * ok.noise(s, i, 4))
                h = (b - a) - 2 - int(3.4 * ok.noise(s, i, 5))
                c = BOOKS[int(len(BOOKS) * ok.noise(s, i, 6))]
                for m in range(w):
                    for y in range(b - h, b):
                        if x + m < right - 1:
                            g = c if m == 0 else mix(c, '#100810', 0.34 if m < w - 1 else 0.55)
                            if y in (b - h + 2, b - 3) and w > 2:
                                g = mix(g, '#D8A858', 0.45)
                            f[(x + m, y)] = mix(g, '#0C0810', 0.3)
                x, i = x + w, i + 1
        for x in range(0, right):
            f[(x, b)] = ot('ot_walnut', 4.6)
            f[(x, b + 1)] = ot('ot_walnut', 2.2)
    for y in range(0, 51):
        f[(right - 1, y)], f[(right, y)] = ot('ot_walnut', 4.4), ot('ot_walnut', 2.6)
    for x in range(0, right + 2):
        f[(x, 1)], f[(x, 2)], f[(x, 3)] = ot('ot_walnut', 5), ot('ot_walnut', 3.6), ot('ot_walnut', 1.6)
        f[(x, 0)] = ot('ot_time_green', 1.2)


def oil_lamp(f):
    x, y = 4, 18
    ok.lay(f, ok.sprite(['..gg..', '.gwwg.', 'gwwwwg', 'gwwwwg', '.gwwg.', '.bbbb.', 'abbbbc', '.abbc.'],
                        {'g': LAMP, 'w': LAMP_HI, 'a': ot('ot_brass', 7), 'b': ot('ot_brass', 5), 'c': ot('ot_brass', 3)}, x - 2, y - 1))


def wall(f, art):
    """Panels of deep green in thin mouldings, then a walnut rail and wainscot."""
    edges = (12, 50, 64) if art else (10, 31, 52, 64)
    for y in range(0, 50):
        for x in range(N):
            if y < 39:
                i = max((j for j, e in enumerate(edges) if e <= x), default=0)
                a, b = edges[i] + 2, edges[min(i + 1, len(edges) - 1)] - 3
                s = 2.6 + 0.5 * y / 39
                if a <= x <= b and 3 <= y <= 35:
                    e = min(x - a, b - x, y - 3, 35 - y)
                    if e == 0:
                        s += 1.1 if (x == a or y == 3) is False else -0.9
                    else:
                        s += 0.35
                f[(x, y)] = ot('ot_time_green', s)
            elif y < 41:
                f[(x, y)] = ot('ot_walnut', 4.8 if y == 39 else 2)
            else:
                m = x % 11
                f[(x, y)] = ot('ot_walnut', 2.9 if 2 <= m <= 8 and 43 <= y <= 47 else 2.3) if y < 49 else ot('ot_walnut', 4.0)


def floor(f):
    for y in range(50, N):
        for x in range(N):
            t = (x - 31) / (1 + 0.035 * (y - 50))
            f[(x, y)] = ot('ot_walnut', 3.5 + 0.06 * (y - 50) - (1.0 if math.floor(t) % 7 == 0 else 0) - (0.8 if y == 50 else 0))
    for y in range(52, N):          # the rug: a border, then small lozenges
        r = y - 52
        a, b = 9 - 0.75 * r, 51 + 0.75 * r
        for x in range(N):
            if a <= x <= b:
                e = min(x - a, b - x, r * 1.0, N - y - 0.5)
                c = '#5C2030'
                if e < 1:
                    c = mix('#C89448', '#7C4C2C', 0.3)
                elif e < 3:
                    c = '#8C3434' if (x + y) % 4 else '#C89448'
                elif e < 4:
                    c = '#B08048'
                elif (x + 2 * (y - 58)) % 10 in (0, 1) or (x - 2 * (y - 58)) % 10 in (0, 1):
                    c = '#A06038'
                f[(x, y)] = c


def surround(f, art):
    """The window's walnut frame, its sill and, in the art version, its curtains."""
    x0, x1, y0, y1 = PANE[art]
    wide = 2.0 if art else 1.0
    for y in range(N):
        for x in range(N):
            if not arch(art, x, y) and arch(art, x, y, wide) and y <= y1 + 1:
                inner = arch(art, x, y, 1.0)
                f[(x, y)] = ot('ot_walnut', 6.2 if inner and art else 4.8 if art else 5.4)
    for x in range(x0 - 3, min(N, x1 + 4)):
        f[(x, y1 + 1)], f[(x, y1 + 2)] = ot('ot_walnut', 7), ot('ot_walnut', 3)
    if art:
        for side in (-1, 1):
            for y in range(1, 48):
                # gathered at row 27, loose above and below it
                inn = 7.0 - 4.6 * ease((y - 4) / 23) if y < 27 else 2.4 + 1.8 * ease((y - 27) / 14)
                edge = x0 - 2 if side < 0 else x1 + 2
                for i in range(0, 12):
                    x = round(edge + side * (3.6 - i))
                    if -1.0 <= i - 0.0 <= inn + 1.4:
                        s = (4.6, 5.8, 4.0, 2.8)[(i + y // 9) % 4] - (1.6 if y in (27, 28) else 0)
                        f[(x, y)] = ot('ot_time_drape', s) if y != 27 else ot('ot_brass', 6)
            for x in range(x0 - 8, x1 + 9):
                f[(x, 1)], f[(x, 2)] = ot('ot_brass', 6.4), ot('ot_brass', 3)


def picture(f):
    """A pressed fern in a thin frame, on the art version's right wall."""
    for y in range(9, 24):
        for x in range(54, 63):
            e = min(x - 54, 62 - x, y - 9, 23 - y)
            f[(x, y)] = ot('ot_brass', 4.6 if y < 23 and x < 62 else 2.6) if e == 0 else '#B8A480'
    for y in range(12, 21):
        f[(58, y)] = '#3C5834'
    for i, y in enumerate((13, 15, 17, 19)):
        for m in (1, 2) if i else (1,):
            f[(58 - m, y - m)] = f[(58 + m, y - m)] = '#4C6C3C'


def table(f):
    """A round walnut table with the top hat and the tea."""
    for x in range(50, N):
        f[(x, 46)], f[(x, 47)] = ot('ot_walnut', 7.4), ot('ot_walnut', 4.2)
        if x > 51:
            f[(x, 48)] = ot('ot_walnut', 1.4)
    for y in range(48, 58):
        for i in (0, 1):
            f[(57 + i, y)] = ot('ot_walnut', 6 - 2.4 * i)
    ok.lay(f, ok.sprite(['..ab..', '.a..b.', 'aa..bb'], {'a': ot('ot_walnut', 5.6), 'b': ot('ot_walnut', 3.4)}, 55, 58))
    # 'h' catches the light; the hat's band is red
    rows = ['hkkkk', 'hkkkd', 'hkkkd', 'hkkkd', 'rrrrs', 'hkkkd']
    hat = {'h': '#9494AC', 'k': '#3C3A54', 'd': '#1C1A28', 'r': '#B83440', 's': '#6C1C2C', 'b': '#6C6C88'}
    f.update({(x, y): INK for x in range(52, 59) for y in range(38, 45)})       # its dark line
    ok.lay(f, ok.sprite(rows, hat, 53, 39), ok.sprite(['hbbbbbk'], hat, 52, 45))
    ok.lay(f, ok.sprite(['tttc.', 'cccdc', 'cccd.', '.cd..'], {'c': IVORY, 'd': IVORY_LOW, 't': '#A05C2C'}, 59, 42))


# ---- the machine

def tube(path, r, ramp, base=5.0, per=10):
    """A tube along a smooth path, lit from the upper left."""
    pts, out = ok.curve(path, per), {}
    lo = [math.floor(min(p[i] for p in pts) - r - 1) for i in (0, 1)]
    hi = [math.ceil(max(p[i] for p in pts) + r + 1) for i in (0, 1)]
    for y in range(lo[1], hi[1] + 1):
        for x in range(lo[0], hi[0] + 1):
            d, px, py = min((math.hypot(x - a, y - b), a, b) for a, b in pts)
            if d <= r:
                out[(x, y)] = ot(ramp, round(max(1, min(9.6, base + 3.2 * (0.55 * (px - x) + 0.85 * (py - y)) / r)) * 2) / 2)
    return out


def dial(cx, cy, d, angle):
    """A round dial in a brass ring, plain ticks and one hand (0 is up, clockwise)."""
    out = {}
    r = d / 2
    for x, y in ok.disc(cx, cy, d):
        a = math.hypot(x - cx, y - cy)
        lit = (cx - x) * 0.6 + (cy - y) * 0.8
        out[(x, y)] = ot('ot_brass', 6 + 2.6 * lit / r) if a > r - 1.1 else (FACE_LIT if lit > -1.6 else FACE_LOW)
    reach = r - 1.7
    if d > 8:
        for t in range(8):
            q = (cx + round((r - 1.9) * math.sin(math.pi * t / 4)), cy - round((r - 1.9) * math.cos(math.pi * t / 4)))
            out[q] = TICK if t % 2 == 0 else mix(TICK, FACE_LIT, 0.45)
    s, c = math.sin(math.radians(angle)), -math.cos(math.radians(angle))
    for x, y in ok.line(cx, cy, cx + round(reach * s), cy + round(reach * c)):
        out[(x, y)] = HAND
    return out


def lever(angle):
    """The big lever, behind the dials: a brass rod, and an ivory knob with a lit side."""
    x0, y0, long = 38, 48, 17.5
    c, s = math.cos(math.radians(angle)), -math.sin(math.radians(angle))
    x1, y1 = round(x0 + long * c), round(y0 + long * s)
    out = {}
    for x, y in ok.line(x0, y0, x1, y1):
        out[(x, y)] = ot('ot_brass', 8)
        out[(x + 1, y)] = ot('ot_brass', 4.6)
    for x, y in ok.disc(x1, y1, 4):
        out[(x, y)] = IVORY if x + y <= x1 + y1 + 1 else IVORY_LOW
    return out


RODS = [8, 13, 18, 23]                                      # the left side of each rod
TOPS = {True: (26, 19, 22, 30), False: (33, 29, 30, 35)}    # and the row of its point
HOOPS = (0.36, 0.84)                                        # how far down the rods the two hoops go round


def rods(art):
    """The four cut crystals: [{pixel: step of the crystal ramp}], each 4 px wide with a point."""
    out = []
    for x, top in zip(RODS, TOPS[art]):
        px = {}
        for y in range(top + 3, 48):
            px.update({(x + i, y): s for i, s in enumerate((4.0, 7.2, 4.4, 2.4))})
        for j, row in enumerate(((None, 9, None, None), (7.6, 9, 4, None), (7.6, 9, 5.8, 2.6), (5.8, 8.4, 7.2, 3.4))):    # cut facets
            px.update({(x + i, top + j): step for i, step in enumerate(row) if step})
        out.append(px)
    return out


def hoops(art):
    """Two brass hoops round the ring of rods, of which we see the near sides."""
    out = {}
    top = 24 if art else 31
    for share in HOOPS:
        y = top + share * (48 - top)
        out.update(tube([(7.2, y - 1.8), (9, y - 0.6), (13, y + 0.5), (17, y + 0.8), (21, y + 0.5), (25, y - 0.6), (26.2, y - 1.6)], 1.05, 'ot_brass', 5.8))
    return out


@functools.lru_cache(maxsize=None)
def machine(art, angle, big, small):
    """The whole machine in one pose, in its dark line; the rods are without their glow."""
    px = {}
    # it is dark under the deck; short posts with ivory beads stand in front
    for y in range(51, 58):
        for x in range(11, 46):
            px[(x, y)] = '#1C1018' if y < 54 else '#2A1818'
    for x in (12, 43):
        px.update(tube([(x + 0.5, 51), (x + 0.5, 57)], 0.9, 'ot_brass', 4))
    for x in (20, 28, 36):
        for y in range(51, 58):
            px[(x, y)], px[(x + 1, y)] = ot('ot_brass', 6.4), ot('ot_brass', 3.4)
        for i, y, c in ((-1, 53, IVORY), (0, 53, IVORY), (1, 53, IVORY), (2, 53, IVORY_LOW), (-1, 54, IVORY), (0, 54, IVORY), (1, 54, IVORY_LOW), (2, 54, IVORY_LOW),
                        (0, 52, IVORY), (1, 52, IVORY), (0, 55, IVORY_LOW), (1, 55, IVORY_LOW)):
            px[(x + i, y)] = c
    # the rail it stands on, with a scroll at each end
    px.update(tube([(10.6, 53.4), (10, 51.2), (7.6, 51.2), (6.4, 54), (7.6, 57), (11, 58), (15, 58), (28, 58), (41, 58), (45, 58), (48.4, 57), (49.6, 54),
                    (48.4, 51.2), (46, 51.2), (45.4, 53.4)], 1.3, 'ot_brass', 5.4))
    # the deck: brass over walnut
    for x in range(8, 47):
        px[(x, 48)] = ot('ot_brass', 8.2 if x % 7 else 9.6)
        px[(x, 49)] = ot('ot_brass', 5.4)
        px[(x, 50)] = ot('ot_walnut', 4.4)
    # the ring of crystal rods, and its hoops
    for rod in rods(art):
        px.update({q: ot('ot_time_crystal', step) for q, step in rod.items()})
        x = min(q[0] for q in rod)
        for i in range(4):
            px[(x + i, 47)] = ot('ot_brass', 7.4 - i)
    px.update(hoops(art))
    # the saddle on its post
    for y in range(44, 48):
        for i, s in enumerate((4, 8, 6, 3)):
            px[(31 + i, y)] = ot('ot_brass', s)
    for i in range(6):
        px[(30 + i, 45)] = IVORY if i < 4 else IVORY_LOW
    rows = ['.hhr.........',
            'hhrrl........',
            'hrrrl........',
            'rlhrl........',
            'hrrrl........',
            'rrrrlhhhhhhh.',
            'rlhrrrrrrrrrr',
            'rrrrrlhrrlhrl',
            'lrrrrrrrrrrll',
            '.ttttttttttt.']
    ok.lay(px, ok.sprite(rows, {'r': RED, 'h': RED_HI, 'l': RED_LOW, 'd': RED_DEEP, 't': ot('ot_brass', 7)}, 27, 35))
    # the lever, then the dials on their stand
    px.update(lever(angle))
    for y in range(43, 48):
        for i, s in enumerate((7, 5, 3)):
            px[(43 + i, y)] = ot('ot_brass', s)
    px.update(dial(45, 39, 11, big))
    line = {(x + i, y + j): INK for x, y in px for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in px}
    for cx, cy, way in ((40, 46, -1), (47, 46, 2)):
        small_dial = dial(cx, cy, 7, 90 - small if way < 0 else 225 + small)
        for x, y in small_dial:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + i, y + j) not in small_dial:
                    line.pop((x + i, y + j), None)
                    px[(x + i, y + j)] = INK
        px.update(small_dial)
    return {**line, **px}


# ---- the still room, and a frame

@functools.lru_cache(maxsize=None)
def room(art):
    f = ok.ground([(0, '#000000'), (63, '#000000')])
    wall(f, art)
    floor(f)
    if art:
        picture(f)
    surround(f, art)
    bookcase(f, art)
    for y in range(N):                  # lamplight on the case, the wall and the floor
        for x in range(N):
            d = math.hypot(x - 4, y - 19)
            shine(f, (x, y), LAMP, 0.9 * math.ceil(8 * max(0, 1 - d / 30) ** 1.4) / 8, 0.12)
    oil_lamp(f)
    table(f)
    for y in range(57, 62):             # the machine's shadow on the rug
        for x in range(5, 53):
            if ((x - 29) / 23) ** 2 + ((y - 59.5) / 2) ** 2 <= 1:
                f[(x, y)] = mix(f[(x, y)], '#080612', 0.55)
    return f


def may(art, x, y):
    """How much the room's light may change at a pixel: on the face not at all above row 28."""
    return 1.0 if art else ease((y - 28) / 9)


def daylight(f, art, k, px):
    """What comes in at the window: warm at dusk and by day, cool at night, in close steps."""
    x0, x1, y0, y1 = PANE[art]
    lit, a, b, u = outside(k), *along(SKY, k)
    tone = mix(mix(a[2], b[2], u), '#FFFFFF', 0.25)
    mid = (x0 + x1) / 2
    for y in range(0 if art else 29, N):
        for x in range(N):
            if arch(art, x, y) and (x, y) not in px:
                continue
            elif (x, y) in px:
                g = 0.12
            else:
                # on the floor it lies in a broad patch; elsewhere it falls off from the glass
                g = 0.5 * max(0, 1 - math.hypot((x - mid) * (0.8 if art else 0.6), (y - y1) * 0.9) / 30)
                if y > 50 and abs(x - mid + (0 if art else 0.9 * (y - 46))) < (12 if art else 7) + 0.5 * (y - 50):
                    g += 0.22
            shine(f, (x, y), tone, math.ceil(10 * g) / 10 * (0.25 + 0.95 * lit) * may(art, x, y), 0.04)


def lights(f, art, k):
    """The rods' own glow, and what it throws on the brass, the saddle and the rug."""
    every = [glow_of(i, k) for i in range(len(RODS))]
    if max(every) <= 0:
        return
    core, brass = set(), hoops(art)
    for i, rod in enumerate(rods(art)):
        for (x, y), step in rod.items():
            if y < 47 and (x, y) not in brass:
                core.add((x, y))
                glaze(f, (x, y), '#F8FFFA' if step > 6 else GLOW, 0.88 * every[i])
    all_lit = sum(every) / len(every)
    for y in range(N):
        for x in range(N):
            if (x, y) in core or (not art and y < 29):
                continue
            d = math.hypot(max(0, 10 - x, x - 25), max(0, (27 if art else 34) - y, y - 47) * 1.1)
            if d < 15:
                shine(f, (x, y), GLOW, all_lit * 0.6 * math.ceil(8 * (1 - d / 15) ** 1.5) / 8 * may(art, x, y), 0.22)


def steam(f, k):
    """Two slow wisps from the cup."""
    for cx, cy, r, g in ok.puffs(k, FRAMES, 60.6, 41.5, 5, 12, 0.6, (0.7, 1.7), 1.6, 2):
        ok.soft_disc(f, cx, cy, r, '#D8DCD8', 0.5 * g, 1.6)


def frame(k, art):
    f = dict(room(art))
    view(f, art, k)
    px = machine(art, held(k, LEVER), held(k, BIG) % 360, held(k, SMALL) % 360)
    ok.lay(f, px)
    daylight(f, art, k, px)
    lights(f, art, k)
    steam(f, k)
    return f


if __name__ == '__main__':
    problems, code = ok.build(SLUG, frame, META, ground='dark', n=FRAMES, speed_ms=SPEED,
                              keep=(INK, FACE_LIT, HAND, IVORY, RED, RED_HI))
    for version in ('face', 'art'):
        ok.key_frames(SLUG, (0, 10, 16, 21, 28, 34, 40, 45), version)
        ok.every_frame(SLUG, version)
    ok.panel_view(SLUG, (0, 20, 34))
    ok.finish(problems, code)
