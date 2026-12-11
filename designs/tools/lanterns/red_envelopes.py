"""red-envelopes: a table laid for the Lunar New Year by a window at night. A lamp off to the
left lights a warm elm table: a blue-and-white bowl heaped with glossy mandarins, two leaves
still on the top one; three red envelopes fanned in front like a hand of cards, each with its
flap folded down to a gold seal and a gold line along its foot (abstract marks, no
character); and a white plate of plump pleated dumplings, steaming. Behind them a red
paper-cut goat stands on the window's dark glass (2027 is the Year of the Goat), and a red
silk lantern hangs in the top left corner of the room. Outside, a sprig of plum in flower
reaches into the top right corner.

The story: two strands of steam curl up off the dumplings past the goat's tail, and the
lantern's light breathes, once a loop, on the glass round it and on the table. On the face
the dark glass holds the clock and the steam fades out below the date; in the art version a
whole bough of plum blossom reaches across the top of the window, stars show between its
twigs, and the steam rises up to it."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix  # noqa: E402

SLUG = 'red-envelopes'
FRAMES = 16
SPEED = 180
START = 1            # the story's frame the loop opens on: its seam is then a step no bigger than the rest
META = {"title": "Red Envelopes", "category": "holiday",
        "description": "Red envelopes, glossy mandarins and a steaming plate of dumplings on a table by the "
                       "window on the eve of the Lunar New Year. #lunarnewyear #redenvelope #pixelart"}

lk.paint_kit.register_ramps({
    # a mandarin's peel: deep shadow .. the hot orange it turns where the light is full
    'mandarin': ['#240A04', '#401204', '#601C06', '#862A08', '#AC3C0A', '#CE520C', '#EA6C12', '#FA8A1C',
                 '#FFA834', '#FFC65C', '#FFE296'],
    # its glossy leaves
    'mandarin_leaf': ['#050E08', '#0A180C', '#0F2412', '#153318', '#1C421E', '#245324', '#2E662A', '#3A7A30',
                      '#4A9038', '#60A844'],
    # steamed dumpling dough, pale and a little translucent
    'dumpling': ['#2A221C', '#40362C', '#5A4C3E', '#766652', '#948268', '#B09E80', '#C8B898', '#DCCEB0',
                 '#ECE2C8', '#F8F2DE', '#FFFCF0'],
    # white porcelain: a bowl, a plate, a dish
    'chinaware': ['#16161E', '#24242E', '#363642', '#4C4C58', '#64646E', '#7E7C86', '#9A98A0', '#B6B2B6',
                  '#CECACA', '#E2DEDA', '#F2EEE8', '#FFFCF6'],
    # a warm elm table, honey-brown where the lamp falls on it
    'elmwood': ['#120A06', '#1C100A', '#28170D', '#361F11', '#462816', '#58331B', '#6C3F21', '#824C28',
                '#9A5C30', '#B46E3A', '#CE8446'],
    # cobalt painted under the glaze
    'blueware': ['#060A20', '#0C1232', '#121C48', '#1A2860', '#22357A', '#2C4494', '#3856AC', '#4A6CC2',
                 '#6286D4'],
})

# ---- where things are

SILL = 42            # the window's bottom rail, top row
TABLE_Y = 45         # the table's far edge; it runs off the bottom of the panel
LAMP_AT = (-10, 24)  # the room's lamp, off the panel at the left
LANTERN_AT = (5, 0)  # the red lantern's cord, top left
BOWL = (12, 51)      # the bowl's rim centre
PLATE = (49, 53)     # the plate's centre
FAN = (30, 62)       # the envelopes' foot
GOAT_AT = (28, 26)   # the paper-cut's top left


def room_light(x, y, k=None):
    """The lamp's light, in ramp steps: warm and broad, from the left."""
    return lk.glow(LAMP_AT[0], LAMP_AT[1], 104, 3.0)(x, y, k)


# ---- the window

def window(v):
    """Night through one big pane: the shared sky behind the clock, a little lighter low down,
    and the window's dark wooden frame at the edges and along the bottom."""
    stops = lk.night_sky(horizon=SILL)
    lk.sky(v, stops, stars=8 if v.art else 0, seed=21, star_y=22)
    for y in range(0, SILL + 3):
        for x in (0, 1, 2, 61, 62, 63):
            st = {0: 2.0, 1: 2.6, 2: 3.4, 61: 1.4, 62: 2.0, 63: 1.6}[x]
            v.base.put(x, y, M('teak', st, 0.8))
    for y in range(SILL, TABLE_Y):
        for x in range(N):
            st = 3.6 if y == SILL else 2.4 if y == SILL + 1 else 1.4
            v.base.put(x, y, M('teak', st, 0.9))


# ---- a plum branch outside

# Twigs as (x0, y0, x1, y1, thickness): on the face a sprig in the top right corner beside the
# clock; in the art version the bough reaches across the top of the window.
SPRIG = [(63, -1, 57, 9, 1.2), (57, 9, 55, 15, 0.6), (59, 6, 62, 11, 0.6)]
SPRIG_BLOSSOMS = [(56, 13, 0), (57, 8, 1), (61, 10, 2), (59, 3, 1), (55, 16, 2)]
BOUGH = [(66, 1, 48, 9, 1.5), (48, 9, 34, 11, 1.0), (34, 11, 26, 9, 0.6), (48, 9, 43, 17, 0.7),
         (57, 5, 55, 0, 0.6), (40, 10, 38, 5, 0.5), (59, 6, 62, 12, 0.6), (30, 10, 27, 14, 0.5)]
BOUGH_BLOSSOMS = [(26, 8, 0), (29, 13, 1), (33, 10, 2), (38, 4, 0), (41, 9, 1), (43, 17, 2), (46, 13, 0),
                  (50, 7, 2), (55, 0, 1), (54, 5, 0), (61, 11, 1), (36, 12, 1)]


def plum(v):
    """A branch of plum in flower outside the window, dark against the night, its blossoms
    pale pink in the room's light."""
    twigs, blossoms = (BOUGH, BOUGH_BLOSSOMS) if v.art else (SPRIG, SPRIG_BLOSSOMS)
    for (x0, y0, x1, y1, w) in twigs:
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 3) + 1
        for i in range(steps + 1):
            t = i / steps
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if math.hypot(dx, dy) <= w - 0.2 or (dx, dy) == (0, 0):
                        bark = M('ink', 2.6 + (1.2 if dy < 0 else 0), 0.4)     # lit along its top
                        lk.put(v, int(round(x)) + dx, int(round(y)) + dy, bark)
    for (x, y, kind) in blossoms:
        shape = [((0, 0), 'c'), ((-1, 0), 'p'), ((1, 0), 'P'), ((0, -1), 'P'), ((-1, 1), 'p'), ((1, 1), 'p')] \
            if kind == 0 else \
            [((0, 0), 'c'), ((1, 0), 'p'), ((0, 1), 'p'), ((1, 1), 'P')] if kind == 1 else \
            [((0, 0), 'P'), ((1, 0), 'p'), ((0, 1), 'c'), ((-1, 1), 'p'), ((1, 1), 'P'), ((0, 2), 'p')]
        for ((dx, dy), ch) in shape:
            p = M('rose', 7.4, 0.5) if ch == 'P' else M('rose', 6.2, 0.5) if ch == 'p' else C('#FFE6C8')
            lk.put(v, x + dx, y + dy, p)


# ---- the paper-cut goat on the glass

GOAT = [
    '.......xxxx............',
    '.....xx....x...........',
    '....xxx.....x..........',
    '...xxxxx...............',
    '..xxx.xxx..............',
    '.xxxxxxxxxx............',
    'xxxxxxxxx..............',
    'xx..xxxxxxxxxxxxxxxx.xx',
    '.x...xxxx.xxxxx.xxxxxx.',
    '..x..xxx.x.xxx.x.xxxxx.',
    '.....xxxx.xxxxx.xxxxx..',
    '......xxxxxxxxxxxxxx...',
    '......xx.xx....xx.xx...',
    '......xx.xx....xx.xx...',
    '......x..x.....x..x....',
    '......x..x.....x..x....',
]


def goat(v, x0, y0, rows):
    """A paper-cut on the glass: a goat standing, its horns swept back, a beard, diamonds cut
    out of its shoulder and haunch; red paper lit from the room."""
    w = len(rows[0])
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == 'x':
                lk.put(v, x0 + i, y0 + j, M('silk', 5.0 + 0.5 * (1 - i / w) - 0.02 * j, 0.7))


# ---- the table

def table(v):
    """The elm table: boards running across, their joints, a little grain, its far edge in the
    shadow of the window's rail."""
    for y in range(TABLE_Y, N):
        for x in range(N):
            joint = y in (48, 53, 59)
            grain = lk.noise(int(x / 5), y, 5) - 0.5
            st = 4.3 + 0.7 * grain - (1.3 if joint else 0) - (0.6 if y == TABLE_Y else 0)
            v.base.put(x, y, M('elmwood', st, 0.9))


def contact_shadow(v, x0, x1, y, depth=1.6, rows=2):
    """Darken the table under something standing on it: `rows` rows from y down, fading."""
    for j in range(rows):
        for x in range(x0, x1 + 1):
            p = v.base.get(x, y + j)
            if p is not None and p[0] == 'm' and p[1] == 'elmwood':
                v.base.put(x, y + j, M('elmwood', p[2] - depth * (1 - j / rows), p[3]))


# ---- round things

LIGHT_DIR = (-0.62, -0.5, 0.6)


def shade(nx, ny, nz):
    lx, ly, lz = LIGHT_DIR
    n = math.sqrt(lx * lx + ly * ly + lz * lz)
    return max(0.0, (nx * lx + ny * ly + nz * lz) / n)


def occlude(v, pts, ramps, depth=1.4, plane=None):
    """Darken what is already painted in `ramps` just round the pixels `pts` (a new thing set
    in front of it), so things in a pile stay apart."""
    pl = plane or v.base
    ring = {(x + dx, y + dy) for (x, y) in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(pts)
    for (x, y) in ring:
        p = pl.get(x, y)
        if p is not None and p[0] == 'm' and p[1] in ramps:
            pl.put(x, y, M(p[1], p[2] - depth, p[3]))


def mandarin(v, cx, cy, r=4.0, spec=True, plane=None):
    """A mandarin: a glossy orange ball lit from the upper left, a hard highlight, warm light
    thrown back up into its underside."""
    pl = plane or v.base
    px = {}
    for y in range(int(math.floor(cy - r)) - 1, int(math.ceil(cy + r)) + 1):
        for x in range(int(math.floor(cx - r)) - 1, int(math.ceil(cx + r)) + 1):
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / (r * 0.92)
            d2 = dx * dx + dy * dy
            if d2 > 1.0:
                continue
            nz = math.sqrt(max(0.0, 1 - d2))
            s = shade(dx, dy, nz)
            st = 1.6 + 4.4 * s
            if d2 > 0.55 and dy > 0.35:
                st += 0.8        # warm light thrown back up from the table
            if d2 > 0.72 and dx + dy > 0.4:
                st -= 0.6        # its shadowed edge
            px[(x, y)] = st
    occlude(v, list(px), ('mandarin',), plane=pl)
    for (x, y), st in px.items():
        pl.put(x, y, M('mandarin', st, 0.8))
    if spec:
        hx, hy = int(math.floor(cx - r * 0.42)), int(math.floor(cy - r * 0.45))
        pl.put(hx, hy, C('#FFF4D6'))
        pl.put(hx + 1, hy, M('mandarin', 9.0, 0.8))
    return px


def leaf(v, x0, y0, rows, plane=None):
    """A leaf from a grid: L lit, l mid, d shadow, v the vein."""
    pl = plane or v.base
    steps = {'L': 6.6, 'l': 5.0, 'd': 3.2, 'v': 3.8, 's': 2.2}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in steps:
                pl.put(x0 + i, y0 + j, M('mandarin_leaf', steps[ch], 0.8))


def bowl(v):
    """A blue-and-white porcelain bowl, a pile of mandarins in it with two leaves."""
    cx, cy = BOWL
    rx, ry = 10.5, 2.2
    for (mx, my, r) in ((6.6, 46.6, 4.6), (18.0, 46.8, 4.6), (12.4, 41.0, 4.8), (9.2, 49.4, 4.6),
                        (15.6, 49.6, 4.6)):
        mandarin(v, mx, my, r)
    leaf(v, 13, 31, ['.....lL',
                     '...lLLl',
                     '.lLLvl.',
                     'dlvl...',
                     'd......'])
    leaf(v, 5, 33, ['Ll.....',
                    'lLLl...',
                    '.dlLvLd',
                    '...ddls'])
    for y in range(cy - 2, cy + 8):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            u = (x + 0.5 - cx) / rx
            if y <= cy:
                e = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
                if e <= 1.0 and y >= cy:
                    v.base.put(x, y, M('chinaware', 9.0 - 2.2 * u, 0.9))      # the rim's near edge
                continue
            t = (y - cy) / 6
            hw = rx * (1 - 0.42 * t ** 1.5) + 0.3
            if abs(x + 0.5 - cx) > hw:
                continue
            if y == cy + 7:
                if abs(x + 0.5 - cx) > 4.5:
                    continue
                v.base.put(x, y, M('chinaware', 4.5 - 1.5 * u, 0.9))        # its foot
                continue
            uu = (x + 0.5 - cx) / hw
            st = 7.6 - 3.0 * uu - 1.4 * t
            p = M('chinaware', st, 0.9)
            if y == cy + 2 or (y == cy + 3 and int(x) % 2 == 0):
                p = M('blueware', 5.6 - 2.0 * uu, 0.8)
            v.base.put(x, y, p)


# ---- the red envelopes

# A red envelope seen from the front: its flap folded down in a V, a gold seal where the V
# meets, gold lines along its foot (abstract marks, never a character). E its lit left edge,
# R red, r its shaded right edge, F the flap's fold, G gold lit, g gold in shade, T its top.
ENVELOPE = ['TTTTTTTTt',
            'EFfffffFr',
            'ERFfffFRr',
            'ERRFfFRRr',
            'ERRGGgRRr',
            'ERHGGGgRr',
            'ERGGGggRr',
            'ERRgggRRr',
            'ERRRRRRRr',
            'ERRRRRRRr',
            'ERRRRRRRr',
            'ERRRRRRRr',
            'EGgGgGgGr',
            'ERRRRRRRr',
            'ERRRRRRRr',
            'bbbbbbbbb']
ENV_STEPS = {'T': ('silk', 6.4), 't': ('silk', 5.0), 'E': ('silk', 6.0), 'R': ('silk', 5.0),
             'r': ('silk', 3.6), 'F': ('silk', 2.6), 'f': ('silk', 4.3), 'G': ('gilt', 7.4), 'g': ('gilt', 5.6),
             'b': ('silk', 2.4), 'H': ('gilt', 9.4)}


def envelope(v, x0, y_foot, slope=0.0, dim=0.0):
    """One envelope standing with its foot's left corner at (x0, y_foot), leaning by `slope` px a
    row (rows sheared, so its edges stay clean); dim: steps darker (one behind another)."""
    h = len(ENVELOPE)
    px = {}
    for j, row in enumerate(ENVELOPE):
        off = int(round((h - 1 - j) * slope))
        for i, ch in enumerate(row):
            px[(x0 + i + off, y_foot - h + 1 + j)] = ch
    occlude(v, list(px), ('silk', 'gilt'), depth=1.2)
    for (x, y), ch in px.items():
        ramp, st = ENV_STEPS[ch]
        v.base.put(x, y, M(ramp, st - dim, 0.9))


def envelopes(v):
    """Three red envelopes fanned on the table like a hand of cards, the right one in front."""
    fx, fy = FAN
    envelope(v, fx - 9, fy - 2, slope=-0.42, dim=1.0)
    envelope(v, fx - 5, fy - 1, slope=-0.04, dim=0.5)
    envelope(v, fx - 1, fy, slope=0.34, dim=0.0)


# ---- the dumplings

def plate(v):
    """A white plate with a blue line round its rim, and dumplings on it."""
    cx, cy = PLATE
    rx, ry = 13.5, 4.0
    for y in range(cy - 5, cy + 6):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            e = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
            if e > 1.0:
                if y > cy and ((x + 0.5 - cx) / rx) ** 2 + ((y - 0.5 - cy) / ry) ** 2 <= 1.0:
                    v.base.put(x, y, M('chinaware', 4.0, 0.8))      # its edge, in shadow
                continue
            st = 8.4 - 1.6 * (x + 0.5 - cx) / rx
            if e > 0.6:
                st += 0.6
                if 0.7 < e < 0.84:
                    v.base.put(x, y, M('blueware', 5.4 - (x + 0.5 - cx) / rx, 0.8))
                    continue
            v.base.put(x, y, M('chinaware', st, 0.9))
    for (dx, dy) in ((-6, -3), (5, -3), (-2, 1), (8, 1)):
        dumpling(v, cx + dx, cy + dy)


DUMPLING = [
    '....pPpPpP...',
    '..pPfBfBfBp..',
    '.hBBBBBBBBBb.',
    'hHBBBBBBBBBbb',
    'hBBBBBBBBBbbd',
    '.hBBBBBBBbbd.',
    '...sssssss...',
]


def dumpling(v, cx, cy):
    """A plump pleated dumpling: its crest of pleats along the top, folds running down from
    them, glossy where the light from the left falls on it."""
    x0, y0 = cx - 6, cy - 4
    occlude(v, [(x0 + i, y0 + j) for j, row in enumerate(DUMPLING) for i, ch in enumerate(row) if ch not in '.s'],
            ('dumpling',), depth=2.4)
    for j, row in enumerate(DUMPLING):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            u = i / 12
            st = {'p': 4.6, 'P': 9.2, 'h': 8.2, 'H': 9.8, 'f': 5.6, 'B': 8.4 - 2.6 * u, 'b': 5.2,
                  'd': 3.6, 's': 2.6}[ch]
            if ch == 's':
                p = v.base.get(x0 + i, y0 + j)
                if p is not None and p[0] == 'm':
                    v.base.put(x0 + i, y0 + j, M(p[1], p[2] - 2.0, p[3]))
                continue
            v.base.put(x0 + i, y0 + j, M('dumpling', st, 0.9))


# ---- the lantern, breathing

def lantern_frames(v, n):
    """The red lantern in the top left: still, its light breathing once a loop, and a soft
    halo of its light on the dark glass round it (kept two columns clear of the clock's)."""
    out = []
    br = lk.breath(n, depth=1.0, cycles=1, phase=START / n, speed_ms=SPEED)
    a = lk.lantern(LANTERN_AT[0], LANTERN_AT[1], 'L', cord=2, lit=0)
    b = lk.lantern(LANTERN_AT[0], LANTERN_AT[1], 'L', cord=2, lit=2)
    cx, cy = LANTERN_AT[0], LANTERN_AT[1] + 7
    for k in range(n):
        t = round(br(k) / 2.0 * 4) / 4
        f = {p: mix(a[p], b[p], t) for p in a}
        for y in range(0, 18):
            for x in range(3, 10):
                if (x, y) in f:
                    continue
                d = math.hypot(x - cx, (y - cy) * 0.9)
                g = max(0.0, 1 - d / 7.0) ** 1.5 * (0.2 + 0.34 * t)
                g = round(g * 10) / 10
                p = v.back.get(x, y)
                if g > 0 and p is not None and v.base.get(x, y) is None:
                    f[(x, y)] = mix(v.colour(p, x, y, k), '#FF7A3C', g)
        out.append(f)
    return out


# ---- steam

def steam(v, n):
    """Strands of steam curling up off the dumplings past the goat's tail: faint where they
    leave the dough, palest a little above, thinning out as they rise, the bends drifting up a
    row a frame and one break in each strand rising with them. On the face they fade out
    below the date; in the art version they rise to the plum branch."""
    out = [dict() for _ in range(n)]
    period, curl = 16, 8
    strands = ((52.5, 0.0, 34 if v.art else 18, -0.2), (57.0, 0.45, 28 if v.art else 15, 0.02))
    for (x0, ph, height, lean) in strands:
        for k in range(n):
            for hh in range(height):
                u = hh - (k + START)
                gap = (u + ph * period) % period
                if gap < 3:
                    continue
                edge = min(gap - 3, period - gap) / 2.0       # dimmer toward each end of a puff
                # a tight curl off the dough that opens into a slow sway as it rises
                w = min(1.0, hh / 16.0)
                fx = x0 + lean * hh + (0.9 + 0.5 * w) * (1 - w) * math.sin(2 * math.pi * (u / curl + ph)) + \
                    (0.6 + 1.8 * w) * w * math.sin(2 * math.pi * (u / period + ph + 0.15))
                x = int(round(fx))
                y = PLATE[1] - 8 - hh
                if not v.art and y < 28:
                    continue
                t = hh / max(1, height - 1)
                alpha = 0.4 if t < 0.1 else 0.78 if t < 0.5 else 0.6 if t < 0.8 else 0.38
                alpha *= min(1.0, 0.45 + 0.55 * edge)
                for (xx, al) in ((x, alpha), (x + (1 if fx > x else -1), alpha * 0.35 * min(1.0, 2 * t + 0.3))):
                    if al < 0.12 or ((xx, y) in out[k] and al < 0.3):
                        continue
                    p = v.base.get(xx, y) or v.back.get(xx, y)
                    under = v.colour(p, xx, y, k) if p else '#101830'
                    out[k][(xx, y)] = mix(under, '#FFF6EA', round(al * 8) / 8)
    return out


def paint(v):
    n = v.n
    window(v)
    plum(v)
    goat(v, GOAT_AT[0], GOAT_AT[1], GOAT)
    table(v)
    bowl(v)
    contact_shadow(v, BOWL[0] - 7, BOWL[0] + 7, BOWL[1] + 7)
    plate(v)
    contact_shadow(v, PLATE[0] - 13, PLATE[0] + 13, PLATE[1] + 5)
    envelopes(v)
    contact_shadow(v, FAN[0] - 10, FAN[0] + 9, FAN[1] + 1, rows=1)
    v.lights.append(room_light)
    v.tints.append((lambda x, y, k: min(0.5, 0.16 * room_light(x, y, k)), lk.CANDLE_TINT))
    lan = lk.Light(LANTERN_AT[0], 9, 44, 1.8, lk.breath(n, 0.35, phase=START / n, speed_ms=SPEED), tint=0.7, box=(0, 0, 10, 16))
    lan.apply(v)
    v.anim('lantern', lantern_frames(v, n), lit=False)
    v.anim('steam', steam(v, n), lit=False)


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
