"""turkish-coffee: a hammered copper cezve in a pan of hot sand, in a corner of
a coffee house at night. It is nudged down into the sand, the sand round it
glows like embers, and the dark foam rises to the rim in a dome; a bubble
swells and pops; the pot is drawn back by its long handle, leaving a hot hollow
that cools, and the foam sinks. Beside it an engraved brass tray holds a little
cup with a turquoise and cobalt border and squares of rose and pistachio lokum.
A glass mosaic lamp sways at the left and its coloured panes of light drift
over the aubergine wall and the sand. In the art version the lamp hangs large
where the clock was."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import C, mix, rgb, hexc, noise  # noqa: E402

SLUG = 'turkish-coffee'
N = 20
META = {"title": "Turkish Coffee", "category": "everyday",
        "description": "A copper cezve foams in glowing hot sand under a glass mosaic lamp, beside a little cup "
                       "and squares of lokum. #coffee #turkishcoffee #pixelart"}

WALL = ('#150A1E', '#341632')     # aubergine, darkest at the ceiling
BG = {"gradient": list(WALL)}

COPPER = ['#260A0A', '#481410', '#722414', '#A23C1C', '#CC5828', '#EE7E40', '#FFAC6E', '#FFD8A6', '#FFF8E6']
TIN = ['#382824', '#523F38', '#745F54', '#988678']      # the tinned lining inside its mouth
BRASS = ck.RAMPS['brass']
TRAYINK = ['#1E0E0C', '#3A1E0E', '#5E3612', '#845018', '#A86E22', '#CC9434', '#EEC25A', '#FFE8A2']
SAND = ['#55230A', '#86420E', '#B46814', '#D88C20', '#F2AE36', '#FDC85C', '#FFE08C', '#FFF2C4']
FOAM = ['#2A130A', '#45200F', '#633217', '#874A22', '#AC6A36', '#D09456', '#F0C48A']

# ---- where things stand

CX = 35                       # the pot's middle when it is pushed in
RIM = 34                      # its mouth's middle row
MOUTH = (10.0, 2.9)           # the mouth, an ellipse
FOOT_Y = 50.6                 # the row of its foot's middle, under the sand
PAN = (42, 52.0, 27.0, 8.7)   # the sand: an ellipse (cx, cy, rx, ry)
PAN_LIP = (28.6, 9.8)         # the pan's outer lip
TABLE_Y = 46
TRAY = (10, 56.6, 14.2, 5.8)  # the brass tray
LAMP = (4, 13, 6.4)           # the mosaic lamp on the face: centre, radius
LAMP_ART = (32, 12, 9.6)      # and in the art version

# the body's half-width, row by row from the rim's middle row down
BODY = {0: 10.4, 1: 10.4, 2: 10.2, 3: 9.7, 4: 9.0, 5: 8.5, 6: 8.3, 7: 8.4, 8: 9.2, 9: 10.3, 10: 11.2, 11: 11.9,
        12: 12.4, 13: 12.8, 14: 13.1, 15: 13.3, 16: 13.4, 17: 13.4, 18: 13.4, 19: 13.2, 20: 12.8}

# ---- the loop

START = 10                    # the story's frame the loop opens on: the foam at its highest


def story(f):
    return (f + START) % N


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def foam_height(s):
    """0: settled in the pot; 1: domed up at the rim."""
    if s <= 2:
        return 0.0
    if s <= 10:
        return ((s - 2) / 8) ** 1.5
    if s <= 11:
        return 1.0
    return max(0.0, 1 - ease((s - 11) / 6))


def pot_shift(s):
    """How far the pot stands from its place in the sand: it is drawn back up and to the right by its handle."""
    return {0: (2, -1), 1: (1, 0), 2: (0, 0), 12: (0, 0), 13: (1, -1), 14: (2, -1)}.get(
        s, (0, 0) if s < 13 else (2, -1))


def heat(s):
    """How hard the sand glows, 0..1: it flares as the pot is pressed in, and cools after."""
    up = ease((s - 0.5) / 4) if s < 12 else 1 - ease((s - 12) / 7.5)
    return 0.25 + 0.75 * up


def hollow(s):
    """The hot hollow the pot leaves when it is drawn back: 1 as it opens, cooling; 0 while the pot covers it."""
    if s >= 13:
        return max(0.25, 1 - (s - 13) / 8)
    return {0: 0.2, 1: 0.1}.get(s, 0.0)


def sway(f):
    return math.sin(2 * math.pi * f / N)


# ---- the wall and the lamp's light

# the lamp's glass, from dark to lit through; the colours it throws on the wall and, paler, on the sand
GLASS = {'turq': ['#0A3A4C', '#0F7F8E', '#27C9C4', '#A6FFF0'],
         'amber': ['#5C2A08', '#C06A14', '#FFB036', '#FFF0B4'],
         'ruby': ['#450618', '#A21436', '#F0405A', '#FFC2B8'],
         'cobalt': ['#0E1A56', '#2342AE', '#4A80F2', '#C6E0FF']}
LEAD = {False: 0.2, True: 0.22}      # how much of a pane's width the lead takes
SPOT_ON_SAND = {'turq': '#8CF0D4', 'amber': '#FFF8CC', 'ruby': '#FF7088', 'cobalt': '#8CF0D4'}
SPOT = {'turq': '#22C0BC', 'amber': '#F2A03A', 'ruby': '#E03858', 'cobalt': '#4468E8'}


def wall_colour(x, y, art):
    """The bare wall: aubergine, warmed by the lamp and by the sand."""
    g = [a + (b - a) * y / 63 for a, b in zip(rgb(WALL[0]), rgb(WALL[1]))]
    # the sand's glow on the wall behind it, and the lamp's round the lamp
    e = round(max(0.0, 1 - math.hypot((x - 40) / 30, (y - 48) / 17)) * 6) / 6
    cx, cy, r = LAMP_ART if art else LAMP
    o = round(max(0.0, 1 - (math.hypot(x - cx, y - cy) - r * 0.6) / (14 if art else 11)) * 6) / 6
    o = min(1.0, o) ** 1.3
    g = [g[0] + 58 * e + 46 * o, g[1] + 20 * e + 16 * o, g[2] + 10 * e + 22 * o]
    return hexc([round(v / 2) * 2 for v in g])


def lit_wall(x, y, art, light):
    """The wall where one of the lamp's panes of colour falls on it."""
    col, a = light
    return mix(wall_colour(x, y, art), SPOT[col], round(a * 0.8, 2))


def spots(art):
    """The panes of coloured light the lamp throws: (x, y, half-length, half-width, angle, colour, strength)."""
    cx, cy, r = LAMP_ART if art else LAMP
    out = []
    order = ['turq', 'ruby', 'amber', 'cobalt']
    ring = 0
    rho = r + (7.5 if art else 9.5)
    while rho < 72:
        n = max(6, int(round(2 * math.pi * rho / (9.5 + rho * 0.06))))
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (ring % 2)) / n + ring * 0.07
            x, y = cx + rho * math.cos(a), cy + rho * math.sin(a)
            if not (-3 < x < 67 and -3 < y < 66) or (CX - 12 < x < CX + 11 and 24 < y < 48):
                continue
            s = max(0.6, 1.05 - rho / 80)
            out.append((x, y, 1.9 + rho * 0.008, 1.5 + rho * 0.004, a, order[(i + 2 * ring) % 4], s))
        ring += 1
        rho += 7.2
    return out


def spot_light(sp, f):
    """{(x, y): (colour, 0..1)} for the spots at frame f."""
    out = {}
    w = sway(f)
    for (sx, sy, hl, hw, a, col, s) in sp:
        x0, y0 = sx + 1.5 * w, sy + 0.25 * w
        for y in range(int(y0 - 4), int(y0 + 5)):
            for x in range(int(x0 - 4), int(x0 + 5)):
                if not (0 <= x < 64 and 0 <= y < 64):
                    continue
                dx, dy = x - x0, (y - y0) * (1.6 if y0 > TABLE_Y else 1)      # flatter where it lies on the sand
                q = abs(dx * math.cos(a) + dy * math.sin(a)) / hl + abs(-dx * math.sin(a) + dy * math.cos(a)) / hw
                v = max(0.0, min(1.0, (1.3 - q) / 0.5))
                v = round(v * 3) / 3 * s
                if v > 0 and (x, y) not in out:
                    out[(x, y)] = (col, v)
    return out


def face_spots(sp):
    """Drop the spots that would come near the clock and date at any point of the sway."""
    return [s for s in sp if not (8 <= s[0] <= 64 and s[1] <= 22) and not (8 <= s[0] <= 56 and s[1] <= 28.2)]


def lamp_frame(f, art):
    """The mosaic lamp at frame f: diamonds of coloured glass, a brass cap on a chain, a finial below."""
    cx, cy, r = LAMP_ART if art else LAMP
    d = {}
    lean = (2.0 if art else 1.0) * sway(f)
    top = cy - r

    def put(x, y, c):
        # it swings from the ceiling, so a row moves further the lower it is
        xx = int(round(x + lean * (y + 6) / (cy + 6)))
        if 0 <= xx < 64 and 0 <= y < 64:
            d[(xx, int(y))] = c
    k = 1.75 if art else 1.35
    for y in range(int(top) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            u, v = (x - cx) / (r + 0.2), (y - cy) / (r + 0.2)
            q = u * u + v * v
            if q > 1:
                continue
            lat = math.asin(max(-1, min(1, v)))
            lon = math.asin(max(-1, min(1, u / max(0.12, math.cos(lat)))))
            # a lattice of diamonds: a cell's row is ia - ib, its place along the row ia + ib
            a, b = (lon + lat) * k + 0.5, (lon - lat) * k + 0.5
            ia, ib = math.floor(a), math.floor(b)
            fa, fb = a - ia, b - ib
            row, at = abs(ia - ib), (ia + ib) // 2
            col = (('amber', 'ruby') if row == 0 else ('turq', 'turq') if row == 1 else ('ruby', 'cobalt') if row == 2
                   else ('amber', 'amber') if row == 3 else ('turq', 'turq'))[at % 2]
            lead = min(fa, fb) < LEAD[art]
            hot = 1 - math.hypot(u + 0.1, v + 0.1)
            lev = 3 if hot > 0.74 else 2 if hot > 0.2 else 1
            c = GLASS[col][lev]
            if lead:
                c = GLASS[col][max(0, lev - 2)]
            put(x, y, c)
    # chain, cap, finial
    for y in range(0, int(top) - 2):
        put(cx, y, BRASS[4] if y % 2 else BRASS[2])
    capw = 4 if art else 3
    ty = int(round(top))
    for j, hw in enumerate((1, capw - 1, capw)):
        for x in range(cx - hw, cx + hw + 1):
            put(x, ty - 2 + j, BRASS[6 if x < cx - hw / 3 else 5 if x <= cx + 1 else 3])
    by = int(round(cy + r))
    for j, hw in enumerate((2 if not art else 3, 1, 0)):
        for x in range(cx - hw, cx + hw + 1):
            put(x, by + j, BRASS[6 if x < cx else 5 if x == cx else 3])
    return d


# ---- table, pan of sand, brass tray

def in_ellipse(x, y, e, grow=0.0):
    """Under 1 inside the ellipse e (cx, cy, rx, ry), grown by `grow`."""
    cx, cy, rx, ry = e
    return ((x - cx) / (rx + grow)) ** 2 + ((y - cy) / (ry + grow)) ** 2


def table(v):
    """The table they stand on, almost lost in the dark."""
    for y in range(TABLE_Y, 64):
        for x in range(64):
            st = 4.0 if y == TABLE_Y else 2.4 - (y - TABLE_Y) * 0.05
            v.base.put(x, y, C(mix(ck.ramp_colour('walnut', st), '#3A1430', 0.35)))


def pan_pixels():
    return [(x, y) for y in range(40, 64) for x in range(64) if in_ellipse(x, y, PAN) <= 1]


def patch(x, y, scale, k):
    """Smooth noise in 0..1, in patches `scale` px across."""
    u, w = x / scale, y / (scale * 0.5)
    iu, iw = math.floor(u), math.floor(w)
    a, b = u - iu, w - iw
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    top = noise(iu, iw, k) * (1 - a) + noise(iu + 1, iw, k) * a
    low = noise(iu, iw + 1, k) * (1 - a) + noise(iu + 1, iw + 1, k) * a
    return top * (1 - b) + low * b


def ripple(x, y):
    """The sand's ripples round the pot: -1 in a groove, 1 on a ridge, 0 where they fade out; and how far out."""
    dx, dy = x - CX, (y - FOOT_Y) / 0.34
    r = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    w = r + 1.1 * math.sin(3 * a + 0.6) + 0.8 * math.sin(8 * a + 1)
    amp = max(0.45, min(1.0, (patch(x, y, 9, 4) - 0.15) * 3.0))
    return math.cos(2 * math.pi * (w - 16.5) / 7.0) * amp, r


def sand_tone(st):
    """A colour along the sand's ramp, to half a step."""
    st = max(0.0, min(7.0, round(st * 2) / 2))
    i = int(st)
    return SAND[i] if st == i else mix(SAND[i], SAND[i + 1], 0.5)


def sand_colour(x, y, s, light):
    """The sand at (x, y) in the story's frame s: its ripples and grains, the embers under it, the lamp's light."""
    rp, r = ripple(x, y)
    st = 4.5 + (1.0 if rp > 0.4 else -1.3 if rp < -0.4 else 0) - 0.025 * max(0, x - CX - 8)
    n = noise(x * 1.7 + y * 7, y, 5)
    if n > 0.88:
        st += 1.0
    elif n < 0.12:
        st -= 0.5
    edge = in_ellipse(x, y, PAN)
    if edge > 0.88 or (y < PAN[1] and in_ellipse(x, y - 1, PAN) > 1):
        st -= 1.5
    c = sand_tone(st)
    # embers: a ring close round the pot's foot, and along the grooves
    h = heat(s) + 0.10 * math.sin(2 * math.pi * (s / N * 2 - r / 8))
    e = max(0.0, 1 - max(0.0, r - 14.5) / 5.0) * 0.8
    if rp < -0.62:
        e = max(e, 0.8 * max(0.0, 1 - (r - 14) / 24))
    e = round(min(0.9, e * h) * 5) / 5
    if e > 0:
        c = mix(c, '#FF4A10', e)
    if light is not None:
        col, a = light
        c = mix(c, SPOT_ON_SAND[col], round(min(0.7, a * 1.2), 1))
    return c


def pan(v):
    """The copper pan the sand is in: its lip, and its fluted side in front."""
    cx, cy = PAN[:2]
    lrx, lry = PAN_LIP
    for y in range(38, 64):
        for x in range(64):
            q = ((x - cx) / lrx) ** 2 + ((y - cy) / lry) ** 2
            if q <= 1 and v.free(x, y):
                if in_ellipse(x, y, PAN) > 1:
                    inner = in_ellipse(x, y, PAN, 0.8) <= 1
                    st = (2 if inner else 5 if x < 46 else 4) if y > cy else (4 if inner else 3)
                    v.base.put(x, y, C(COPPER[st]))
            elif y > cy and ((x - cx) / lrx) ** 2 + ((y - 3 - cy) / lry) ** 2 <= 1:
                v.base.put(x, y, C(COPPER[3] if x % 4 == 0 else COPPER[1]))


def tray(v):
    """The engraved brass tray, at the front left."""
    cy = TRAY[1]
    pl = v.base
    for y in range(48, 64):
        for x in range(0, 30):
            q = in_ellipse(x, y, TRAY)
            if q <= 1:
                rr = math.sqrt(q)
                st = 4.6 if x < 12 else 4
                if rr > 0.86:
                    st = (7 if x < 14 else 6) if y > cy else 5      # its raised edge
                elif rr > 0.74:
                    st = 3
                elif rr > 0.52 and y > cy:
                    st = 6 if x % 4 == 1 or (y % 2 and x % 4 in (0, 2)) else 4.6      # a ring of engraving
                elif y <= 55:
                    st = 2.6      # the saucer's shadow
                pl.put(x, y, C(TRAYINK[max(0, min(7, int(round(st))))]))
            elif y > cy and in_ellipse(x, y - 1, TRAY) <= 1:
                pl.put(x, y, C(TRAYINK[1]))
            elif y > cy - 2 and in_ellipse(x - 1, y - 2, TRAY) <= 1:
                pl.put(x, y, C('#16080E'))


CUP = ['...hhhhh......',
       '.hhkkkkkhh....',
       'hfkkkkkkkfh...',
       'hhfffffffhh...',
       'whhhhhhhhhw...',
       'bbbbbbbbbbbrr.',
       'wTwwwTwwwTw..r',
       'TRTwTRTwTRT..r',
       'wTwwwTwwwTwrr.',
       '.wwwwwwwww....',
       '..wwwwwww.....',
       '...bbbbb......']
CUPINK = {'h': '#FFF8EA', 'w': '#F4E6D2', 'b': '#2A4EC0', 'T': '#14B4B4', 'R': '#E03A52', 'r': '#E6D2BC',
          'k': '#341808', 'f': '#8A5228'}


def cup(v, x0, y0):
    """The little cup, its border of turquoise diamonds under a cobalt line, on a saucer edged in turquoise."""
    pl = v.base
    for (y, a, b) in ((y0 + 11, -1, 11), (y0 + 12, -2, 12), (y0 + 13, 0, 10)):
        for x in range(x0 + a, x0 + b + 1):
            c = '#F4E6D2' if x < x0 + 5 else '#D8C2AE'
            if y == y0 + 12:
                c = ('#14B4B4' if x < x0 + 5 else '#0E8C92') if (x - x0) % 3 else c
            elif y == y0 + 13:
                c = '#5E3A34'
            pl.put(x, y, C(c))
    for j, row in enumerate(CUP):
        xs = [i for i, ch in enumerate(row[:11]) if ch != '.']
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            c = CUPINK[ch]
            if ch == 'r':
                c = mix(c, '#3A1430', 0.25)
            elif j >= 4:
                n = (i - xs[0]) / max(1, xs[-1] - xs[0])
                c = mix(c, '#3A1430', 0.5 if n > 0.82 else 0.25 if n > 0.55 else 0.0)
            pl.put(x0 + i, y0 + j, C(c))


CUBE = ['.wwwww',
        'wwwwwd',
        'rrrrrd',
        'rRrrrd',
        'rrrRr.']
LOKUM = {'rose': {'w': '#FFE4E4', 'r': '#EE6E90', 'R': '#FFB0BE', 'd': '#A63A62'},
         'pist': {'w': '#F4F8DC', 'r': '#92BE4A', 'R': '#D2E898', 'd': '#54802E'}}


def lokum(v, x0, y0, kind):
    """A square of lokum, powdered on top."""
    for j, row in enumerate(CUBE):
        for i, ch in enumerate(row):
            if ch != '.':
                v.base.put(x0 + i, y0 + j, C(LOKUM[kind][ch]))


# ---- the pot

def half(y):
    """The pot's half-width at row y."""
    return BODY.get(y - RIM, 0)


def copper_step(n):
    """The copper's bands from left to right: a lit edge, the highlight, then down into shade."""
    for edge, st in ((-0.9, 3), (-0.72, 4), (-0.54, 5.6), (-0.3, 7.2), (-0.12, 6), (0.2, 5), (0.48, 4), (0.76, 3)):
        if n < edge:
            return st
    return 2


def dimples():
    """The hammer marks: {(x, y): steps}, rows of them round the belly, each a glint over its own shade."""
    out = {}
    for row, y0 in enumerate((44, 47, 50)):
        for j in range(-4, 5):
            th = (j + 0.5 * (row % 2)) * 0.38
            if abs(th) > 1.2:
                continue
            y = int(round(y0 + 2.0 * (math.cos(th) - 0.6)))
            x = int(round(CX + half(min(54, y)) * math.sin(th)))
            out[(x, y)] = 1.4
            out[(x, y + 1)] = -1.0
            if abs(th) < 0.6:
                out[(x - 1, y)] = 0.6
    return out


DIMPLES = dimples()


def foot_edge(x):
    """The row the sand closes over the pot's foot at column x."""
    q = 1 - ((x - CX) / 13.4) ** 2
    return FOOT_Y + 4.0 * math.sqrt(max(0.0, q))


def mouth_edge(x, sign):
    """The row of the mouth's far (sign -1) or near (1) edge at column x; None outside it."""
    q = 1 - ((x - CX) / (MOUTH[0] + 0.4)) ** 2
    return RIM + sign * MOUTH[1] * math.sqrt(q) if q >= 0 else None


def handle_pixels():
    """The long brass handle: a riveted strap at the neck, a bar rising to the right."""
    d = {}
    ax, ay = CX + 9.5, RIM + 2.4
    bx, by = CX + 26.5, RIM - 13.0
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    for y in range(int(by) - 4, int(ay) + 5):
        for x in range(int(ax) - 3, 64 + 4):
            t = (x - ax) * ux + (y - ay) * uy
            p = (x - ax) * -uy + (y - ay) * ux      # below the bar's middle is positive
            if -0.5 <= t <= L:
                w = 1.5 if t < 5 else 1.15 if t < L - 5 else 1.7
                if abs(p) <= w:
                    d[(x, y)] = BRASS[7] if p < -0.35 else BRASS[5] if p < 0.5 else BRASS[3]
    return d


HANDLE = handle_pixels()
HANDLE[(60, 22)] = BRASS[1]          # the eye it hangs by


def foam_pixels(h, bubble):
    """The foam at height h: settled below the rim, or domed over it. bubble: None or its age 0..3."""
    d = {}
    rx = 9.5 if h > 0.2 else 8.7
    sag = 1.5 * (1 - min(1.0, h * 2.0))
    for x in range(CX - 9, CX + 10):
        q = 1 - ((x - CX) / rx) ** 2
        if q < 0:
            continue
        n = (x - CX) / rx
        low = RIM + sag + 2.3 * math.sqrt(q)
        top = RIM + sag - 1.5 * math.sqrt(q) - h * 3.4 * q ** 0.36
        ys = [y for y in range(20, RIM + 5) if top - 0.5 <= y <= low + 0.3 and y < mouth_edge(x, 1) - 0.5]
        for y in ys:
            if h < 0.15:
                # settled: dark coffee, a ring of foam round the edge
                ring = in_ellipse(x, y, (CX - 0.5, RIM + sag + 0.4, 7.2, 1.7))
                st = 1 if ring < 0.5 else 3 if n < 0.35 else 2
            else:
                t = (y - top) / max(1.5, low - top)
                st = 3.7 - 1.5 * t - 1.1 * n
                if len(ys) > 2 and y == ys[-1]:
                    st = (5 if x % 3 == 0 else 4) - (1.4 if n > 0.3 else 0)       # the froth along the rim
                elif y == ys[0]:
                    st = 4.8 - 1.6 * max(0.0, n)
                elif y == ys[0] + 1 and -0.55 < n < -0.12:
                    st = 6           # wet, it shines
                elif abs(t - 0.62 + 0.25 * n) < 0.1 and -0.3 < n < 0.62:
                    st += 1.0        # a lighter swirl
            d[(x, y)] = FOAM[max(0, min(6, int(round(st))))]
    top = int(round(RIM - h * 3.4 - 1.5))
    bx, by = CX + 1, top + 2          # the one that swells and pops
    marks = {0: ((0, 0, 6), (1, 0, 4), (0, 1, 1), (1, 1, 1)),
             1: ((0, -1, 6), (1, -1, 5), (-1, 0, 6), (0, 0, 6), (1, 0, 3), (2, 0, 4), (-1, 1, 4), (0, 1, 3), (1, 1, 3),
                 (2, 1, 1), (0, 2, 1), (1, 2, 1)),
             2: ((0, -2, 6), (1, -2, 6), (-1, -1, 6), (0, -1, 6), (1, -1, 4), (2, -1, 5), (-1, 0, 5), (0, 0, 4),
                 (1, 0, 3), (2, 0, 4), (-1, 1, 4), (0, 1, 3), (1, 1, 3), (2, 1, 2), (0, 2, 1), (1, 2, 1)),
             3: ((-2, -4, 6), (3, -4, 6), (0, -5, 5), (-2, -1, 6), (3, -1, 5), (0, 0, 0), (1, 0, 0), (-1, 0, 5),
                 (2, 0, 4), (0, 1, 1), (1, 1, 1), (0, 2, 4), (1, 2, 4))}.get(bubble, ())
    for (dx, dy, st) in marks:
        d[(bx + dx, by + dy)] = FOAM[st]
    return d


def pot_picture(h, bubble, glow):
    """The pot in its place: {(x, y): colour}."""
    d = dict(HANDLE)
    # inside the mouth: the far wall of the neck, in shade
    for y in range(RIM - 4, RIM + 5):
        for x in range(CX - 11, CX + 12):
            q = ((x - CX) / (MOUTH[0] + 0.4)) ** 2 + ((y - RIM) / MOUTH[1]) ** 2
            if q <= 1:
                n = (x - CX) / MOUTH[0]
                tin = TIN[3 if n > 0.45 else 2 if n > 0.0 else 1 if n > -0.6 else 0]
                d[(x, y)] = tin if abs(n) < 0.9 else COPPER[5]
    d.update(foam_pixels(h, bubble))
    domed = h > 0.35
    # the far lip, behind the foam when it domes
    for x in range(CX - 10, CX + 11):
        y = int(round(mouth_edge(x, -1)))
        if not (domed and abs(x - CX) < 9):
            d[(x, y)] = COPPER[7 if x < CX - 2 else 6 if x < CX + 5 else 5]
    # the body
    for y in range(RIM, 56):
        hw = half(y)
        for x in range(int(math.ceil(CX - hw)), int(CX + hw) + 1):
            e = mouth_edge(x, 1)
            if y > foot_edge(x) or (e is not None and y < e - 0.5):
                continue
            n = (x - CX) / (hw + 0.4)
            st = copper_step(n)
            if y >= 43:
                st += DIMPLES.get((x, y), 0)
            c = COPPER[max(0, min(8, int(round(st))))]
            if y == RIM + 7 or (y == RIM + 8 and (x - CX) % 3 == 0):     # the engraved collar at the neck
                c = COPPER[max(0, min(8, int(round(st - 2.2))))]
            # the hot sand lights its foot
            t = (y - foot_edge(x) + 5) / 5
            if t > 0:
                c = mix(c, '#FF7A1E', round(min(0.6, t * t * (0.25 + 0.4 * glow)) * 5) / 5)
            if n > 0.9 and y > RIM + 8:
                c = mix(c, '#FF8A2C', 0.45)
            d[(x, y)] = c
    # the rolled lip: bright along its near edge
    for x in range(CX - 10, CX + 11):
        y = int(round(mouth_edge(x, 1)))
        n = (x - CX) / 10
        d[(x, y)] = COPPER[8 if -0.62 < n < -0.2 else 7 if n < 0.2 else 6 if n < 0.65 else 5]
        d[(x, y + 1)] = COPPER[max(1, int(copper_step(n)) - 2)]
    # the spout, at the left
    for (dx, dy, st) in ((-11, 0, 7), (-11, -1, 8), (-12, -1, 7), (-11, 1, 4), (-10, -1, 6), (-12, 0, 5)):
        d[(CX + dx, RIM + dy)] = COPPER[st]
    # rivets of the handle's strap
    d[(CX + 10, RIM + 3)] = BRASS[7]
    d[(CX + 9, RIM + 4)] = BRASS[4]
    return d


def pot_frames():
    """The pot in every frame, the hollow it leaves behind it and the sand heaped round its foot."""
    out = []
    for f in range(N):
        s = story(f)
        dx, dy = pot_shift(s)
        bubble = {8: 0, 9: 1, 10: 2, 11: 3}.get(s)
        d = {}
        # the hollow it leaves in the sand
        hl = hollow(s)
        if hl > 0:
            for x in range(CX - 14, CX + 15):
                y0, y1 = foot_edge(x) - 3, foot_edge(x)
                for y in range(int(y0), int(y1) + 1):
                    if abs(x - CX) <= 13:
                        d[(x, y)] = mix('#A84412', '#FF6A1C', hl) if y >= y1 - 1.5 else mix('#7A2A0C', '#FF8A30', hl)
        for (x, y), c in pot_picture(foam_height(s), bubble, heat(s)).items():
            xx, yy = x + dx, y + dy
            if 0 <= xx < 64 and 0 <= yy < 64:
                d[(xx, yy)] = c
        # sand heaped round its foot
        for x in range(CX - 14, CX + 16):
            e = int(round(foot_edge(x - dx))) + dy
            if abs(x - dx - CX) > 13:
                continue
            high = patch(x, 0, 6, 3) > 0.45
            d[(x, e)] = mix(SAND[1], '#FF5A14', round(0.2 + 0.8 * heat(s), 1))     # the hot crease at the metal
            d[(x, e + 1)] = SAND[6] if high else SAND[5]
            if high:
                d[(x, e + 2)] = SAND[5]
        out.append(d)
    return out


def shimmer(v, wall):
    """Heat over the sand: faint warm wavers against the wall on both sides of the pot, kept
    off the lamp's spots there (wall: each frame's)."""
    out = [dict() for _ in range(N)]
    for (x, y, high, ph) in ((20, 43, 8, 0.0), (51, 42, 9, 0.3), (56, 42, 7, 0.75), (61, 43, 8, 0.15)):
        for f in range(N):
            for h in range(high):
                xx = int(round(x + (0.4 + 0.12 * h) * math.sin(2 * math.pi * ((h - f) / 10 + ph))))
                a = 0.36 * (1 - h / high) ** 0.8
                p = (xx, y - h)
                if 0 <= xx < 64 and p not in v.base.px and p not in wall[f]:
                    out[f][p] = mix(wall_colour(xx, y - h, v.art), '#FF8A44', round(a, 1))
    return out


def pot_steam(v):
    """Steam curling off the pot past the lamp in the art version; on the face there is no room under the date."""
    if not v.art:
        return [dict() for _ in range(N)]
    return ck.steam(N, CX + 10, RIM - 3, 22, strands=((0, 0.0, 1.0), (4, 0.45, 0.7)), amp=1.8, period=20, gap=20,
                    gap_len=5, lean=0.1)


# ---- putting it together

def paint(v):
    sp = spots(v.art)
    if not v.art:
        sp = face_spots(sp)
    for y in range(0, TABLE_Y):
        for x in range(64):
            v.back.put(x, y, C(wall_colour(x, y, v.art)))
    table(v)
    pan(v)
    sand = pan_pixels()
    lights = [spot_light(sp, f) for f in range(N)]
    # the sand, its embers and the lamp's colours moving over it
    fr = [{p: sand_colour(p[0], p[1], story(f), lights[f].get(p)) for p in sand} for f in range(N)]
    tray_px = ck.Version(v.art, N)
    tray(tray_px)
    cup(tray_px, 0, 41)
    lokum(tray_px, 11, 56, 'rose')
    lokum(tray_px, 17, 55, 'pist')
    lokum(tray_px, 14, 51, 'rose')
    # the coloured light on the wall
    wall = [{p: lit_wall(*p, v.art, li) for p, li in lights[f].items()
             if p[1] < TABLE_Y and p not in v.base.px and p not in tray_px.base.px} for f in range(N)]
    for f in range(N):
        fr[f] = {p: c for p, c in fr[f].items() if p not in tray_px.base.px}
    for p in list(fr[0]):
        cs = {d[p] for d in fr}
        v.base.put(p[0], p[1], C(fr[0][p]))
        if len(cs) == 1:
            for d in fr:
                del d[p]
    for p, c in tray_px.base.px.items():
        v.base.put(p[0], p[1], c)
    v.anim('lamplight', wall, role='light')
    v.anim('sand', fr, role='light')
    v.anim('shimmer', shimmer(v, wall), role='light')
    v.anim('lamp', [lamp_frame(f, v.art) for f in range(N)])
    pot = pot_frames()
    pot = [{p: c for p, c in d.items() if p not in tray_px.base.px} for d in pot]
    pot = [{**w, **d} for w, d in zip(pot_steam(v), pot)]
    v.anim('pot', pot)
    st = ck.steam(N, 3, 40, 13, strands=((0, 0.0, 1.0), (4, 0.4, 0.6)), amp=1.3, period=20, gap=20, gap_len=4)
    v.anim('steam', st)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=170, background=BG)
