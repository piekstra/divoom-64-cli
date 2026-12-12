"""valentine-window: a table for two by a café window on a rainy night in Valentine's week.

A small round marble café table stands against a deep window ledge, seen from the chair.
On it a single red rose stands in a slim glass bud vase between two cream china cups on
their saucers, a heart drawn in the foam of each, and a votive candle burns in a
rose-tinted glass in front of the vase. A string of small warm bulbs hangs inside the
window from its head. Beyond the big plate glass the street is wet and
dark: the warm windows of a bakery across the way, a dark doorway, and in the next shop's
window a neon heart, just the shape, glowing pink. Its light and the bakery's gold run
down the wet road in streaks and catch in the raindrops on the glass. The scalloped edge
of the café's own awning hangs across the top of the window.

The story: rain falls past the street and drops run down the glass, one and then
another, gone into the ledge; the candle flickers gently, steam curls up from both
cups, the neon heart hums slowly, a breath of brightness each loop, never a stutter,
and each bulb breathes once a loop, never with its neighbours. On the face the upper
glass behind the clock is the plain night sky over the rooftops, the rain and the drops
kept to the side panes and the glass under the date, and only the strand's two end
loops show, in the top corners. The art version fills the upper glass: the strand in
four loops across the top, the town's further roofs in the wet haze, the neon's glow
hanging in the air, rain falling and drops running down the window."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N, mix, near_calm, noise  # noqa: E402

SLUG = 'valentine-window'
FRAMES = 20
SPEED = 160
META = {"title": "Café for Two", "category": "holiday",
        "description": "A red rose and two cups by candlelight at a café window, rain running down the glass "
                       "in the pink glow of a neon heart. #valentinesday #rain #pixelart"}

# ---- this design's materials (names no other kit uses)
lk.register_ramps({
    # white marble with a warm cast, a bistro table's top
    'vw_marble': ['#120E10', '#1E181A', '#2C2426', '#3C3234', '#504446', '#66585A', '#7E7070', '#988A88',
                  '#B2A49E', '#CABDB4', '#E0D4CA', '#F2E8DE'],
    # cream china: cups and saucers
    'vw_china':  ['#18141A', '#262026', '#362E34', '#4A4046', '#605458', '#786A6C', '#928282', '#AC9C98',
                  '#C6B6AE', '#DCCEC4', '#EEE2D8', '#FCF4EC'],
    # a red rose's petals, deep crimson .. lit
    'vw_petal':  ['#14030A', '#22050E', '#340814', '#4A0B1C', '#620F24', '#7C122C', '#981834', '#B41E3C',
                  '#CE2A46', '#E43E54', '#F65C6C', '#FF8288'],
    # a rose's leaves and stem
    'vw_leaf':   ['#050C08', '#08140C', '#0C1E12', '#122A18', '#18361E', '#204426', '#2A542E', '#366638',
                  '#447844', '#548A50'],
    # coffee with milk: the crema in the cups
    'vw_crema':  ['#1A0C08', '#28140C', '#3A1E10', '#4E2A16', '#64381C', '#7C4824', '#94582C', '#AC6A36',
                  '#C27E42', '#D69452', '#E8AC68'],
    # milk foam on the coffee, warm cream
    'vw_foam':   ['#1C140E', '#2C2018', '#3E3024', '#544232', '#6C5642', '#866C54', '#A08468', '#B89C7E',
                  '#CCB294', '#DCC6AA', '#E8D6BE', '#F2E4D0'],
    # the awning's wine-red canvas
    'vw_awning': ['#100408', '#1A060C', '#260A12', '#340E18', '#44121E', '#561826', '#6A1E2E', '#7E2636',
                  '#942E40', '#AA384A'],
})

# The neon heart's tube, white-hot .. dim, and the pink it throws.
NEON = ['#FFE6F2', '#FFB2D6', '#FF7CBA', '#F2509E', '#C83480', '#8E2462', '#561A44']
NEON_TINT = '#7C1C54'
GLASS_HI = '#F4E8F0'

WIN_TOP, LEDGE = 4, 44          # the glass runs from under the awning to the ledge
STREET = 38                     # the far kerb; the road runs from here to the ledge
HEART_AT = (53, 28)             # the neon heart's top left
CANDLE = (32, 52)               # the candle's flame (its white core)
LEFT_CUP = (14, 41)             # each cup's middle column and the row of its rim
RIGHT_CUP = (50, 41)
VASE = (32, 48)                 # the vase's middle column and its foot's row
BAKERY = (11, 32)               # the middle of the bakery's window across the street

HEART = ['.TTT...TTT.',
         'T...T.T...T',
         'T....T....T',
         'T.........T',
         '.T.......T.',
         '..T.....T..',
         '...T...T...',
         '....T.T....',
         '.....T.....']


def heart_tubes():
    x0, y0 = HEART_AT
    return [(x0 + i, y0 + j) for j, r in enumerate(HEART) for i, ch in enumerate(r) if ch == 'T']


def heart_centre():
    x0, y0 = HEART_AT
    return x0 + len(HEART[0]) / 2 - 0.5, y0 + len(HEART) / 2 - 1


def hum(n):
    """The neon's strength per frame: a slow breath, once a loop, never a flicker; at its
    brightest, and so changing least, as the loop comes round."""
    return lk.breath(n, depth=0.1, cycles=1, phase=0.25, speed_ms=SPEED)


def candle_flicker(n):
    """The candle's strength per frame: lk.flicker (a breath with a waver three times a
    loop), started a quarter of the way in so that it changes least as the loop comes round."""
    if 3 / (n * SPEED / 1000.0) > lk.MAX_HZ:
        raise ValueError('candle: three wavers a loop is faster than the series allows')
    f = lk.flicker(n, seed=3, depth=0.55)
    return lambda k: f((k + n // 4) % n)


class Painter:
    """Puts into a version's base and remembers which pixels are things in the room, so
    the street's light stays outside and the room's inside."""

    def __init__(self, v):
        self.v = v
        self.room = set()

    def put(self, x, y, p):
        x, y = int(round(x)), int(round(y))
        if self.v.free(x, y) and 0 <= x < N and 0 <= y < N:
            self.v.base.put(x, y, p)
            self.room.add((x, y))


def under(v, x, y, k=0):
    """The colour painted at (x, y) in frame k, scene over backdrop."""
    p = v.base.get(x, y) or v.back.get(x, y)
    return v.colour(p, x, y, k) if p else '#000000'


def seen(v, x, y, k, over=None):
    """The colour showing at (x, y) in frame k: a light layer's (the neon's) where `over`,
    its frames, has the pixel, else the painted scene's."""
    if over is not None and (x, y) in over[k]:
        return over[k][(x, y)]
    return under(v, x, y, k)


def calm_runs(frames, avoid, gap=4):
    """Rain kept clear of `avoid` (frame dicts, the steam) without stutter: wherever a pixel
    is lit for a run of frames and any frame of that run touches (8-neighbour) an avoided
    pixel, or the avoided layer lights that same pixel within `gap` frames of the run, the
    whole run goes, so no pixel lights, goes out and lights again in under `gap` frames."""
    n = len(frames)
    near = [{(x + dx, y + dy) for (x, y) in set().union(*(a[k] for a in avoid))
             for dx in (-1, 0, 1) for dy in (-1, 0, 1)} for k in range(n)]
    lit_by = [set().union(*(a[k] for a in avoid)) for k in range(n)]
    out = [dict(f) for f in frames]
    for p in set().union(*frames):
        lit = [p in f for f in frames]
        if all(lit):
            if any(p in near[k] for k in range(n)):
                for f in out:
                    f.pop(p, None)
            continue
        start = lit.index(False)
        k = 0
        while k < n:
            i = (start + k) % n
            if not lit[i]:
                k += 1
                continue
            run = []
            while k < n and lit[(start + k) % n]:
                run.append((start + k) % n)
                k += 1
            around_run = {(run[0] - d) % n for d in range(1, gap)} | {(run[-1] + d) % n for d in range(1, gap)}
            if any(p in near[j] for j in run) or any(p in lit_by[j] for j in around_run):
                for j in run:
                    out[j].pop(p, None)
    return out


def runs(lit):
    """The cyclic runs of a pixel's lit (True) and clear (False) frames: [(state, [frames])],
    in order round the loop; [] when the pixel never changes."""
    n = len(lit)
    if all(lit) or not any(lit):
        return []
    start = next(k for k in range(n) if lit[k] != lit[k - 1])
    out = []
    for i in range(n):
        k = (start + i) % n
        if out and out[-1][0] == lit[k]:
            out[-1][1].append(k)
        else:
            out.append((lit[k], [k]))
    return out


def debounce(frames, gap=4):
    """A layer's frames with no pixel lit, cleared and lit again (or cleared, lit and cleared)
    in under `gap` frames: wherever a run and the next together last less than `gap`, the
    shorter goes, a clear run filled with the colour lit before it, a lit run cleared."""
    out = [dict(f) for f in frames]
    n = len(out)
    for p in set().union(*frames):
        for _ in range(n):
            rs = runs([p in f for f in out])
            bad = [i for i in range(len(rs)) if len(rs[i][1]) + len(rs[(i + 1) % len(rs)][1]) < gap]
            if not bad:
                break
            i = min(bad, key=lambda i: min(len(rs[i][1]), len(rs[(i + 1) % len(rs)][1])))
            a, b = rs[i], rs[(i + 1) % len(rs)]
            state, ks = a if len(a[1]) <= len(b[1]) else b
            if state:
                for k in ks:
                    out[k].pop(p, None)
            else:
                before = out[(ks[0] - 1) % n][p]
                for k in ks:
                    out[k][p] = before
    return out


def contact_shadow(v, xs, y, depth=1.2):
    """Darken a row of what is painted there: where a thing stands on it."""
    for x in xs:
        p = v.base.get(x, y)
        if p and p[0] == 'm':
            v.base.put(x, y, M(p[1], p[2] - depth, p[3]))


# ---- the night outside the glass

def skyline_y(x):
    """The rooftops across the street: a gable rising to the left corner, a taller house
    at the right, low flat roofs in between, all below the date in the middle."""
    if x <= 13:
        return int(round(14 + (x / 13.0) * 12))           # the gable's slope down to the middle
    if x >= 55:
        return 19                                         # the taller house's cornice
    if x >= 53:
        return 26 - 3 * (x - 52)
    return 26 if 20 <= x <= 40 else 27


def far_town(v):
    """The art version only: the town's further roofs dark against the wet haze its lights
    make above the street, a gable, a chimney here and there, a few windows still lit.
    Returns the silhouette's pixels."""
    rnd = random.Random(21)
    for y in range(6, 27):
        t = ((y - 6) / 20.0) ** 0.8
        for x in range(N):
            v.back.put(x, y, C(mix(v.back.get(x, y)[1], '#4A3672', 0.8 * t)))
    x = -2
    lit = []
    roofs = set()
    while x < N:
        w = rnd.randint(6, 10)
        h = rnd.randint(12, 19)
        kind = rnd.choice(('gable', 'flat', 'flat', 'gable'))
        for xx in range(x, x + w):
            if not 0 <= xx < N:
                continue
            ridge = h
            if kind == 'gable':
                ridge = h + int(abs(xx - (x + (w - 1) / 2.0)) * 0.9)
            for y in range(ridge, skyline_y(xx)):
                c = '#1E1838' if y > ridge else '#2C2448'
                v.base.put(xx, y, C(mix(c, '#5A1E56', haze(xx, y))))
                roofs.add((xx, y))
        if kind == 'flat' and rnd.random() < 0.7:
            cxm = x + rnd.randint(1, w - 2)
            for y in (h - 2, h - 1):
                if 0 <= cxm < N:
                    v.base.put(cxm, y, C(mix('#1E1838', '#5A1E56', haze(cxm, y))))
                    roofs.add((cxm, y))
        for _ in range(rnd.randint(1, 2)):
            wx, wy = rnd.randint(x + 2, x + w - 3), rnd.randint(h + 3, h + 7)
            if 0 <= wx < N and wy + 2 < skyline_y(wx):
                lit.append((wx, wy))
        x += w
    for (wx, wy) in lit:
        v.base.put(wx, wy, C(mix('#1E1838', lk.WINDOW[3], 0.7)))
        v.base.put(wx, wy + 1, C(mix('#1E1838', lk.WINDOW[4], 0.55)))
    return roofs


def around(pixels, r):
    """The pixels within r (in x and in y) of any of `pixels`."""
    return {(x + dx, y + dy) for (x, y) in pixels for dx in range(-r, r + 1) for dy in range(-r, r + 1)}


def haze(x, y):
    """How much of the neon's pink hangs in the wet air at (x, y), seen in the art version."""
    hx, hy = heart_centre()
    return 0.6 * max(0.0, 1 - math.hypot(x - hx, (y - hy) * 1.3) / 26.0) ** 1.5


def outside(v):
    """Sky, rooftops, shopfronts and the wet street, into the backdrop and the base: dim
    and soft, seen through wet glass at night. Returns the far roofs' pixels (art only)."""
    lk.sky(v, lk.night_sky(horizon=40), glow_at=(58, 31, 15, '#4A1A48') if not v.art else (56, 28, 28, '#6A2462'),
           stars=0)
    roofs = far_town(v) if v.art else set()
    out = set()
    for x in range(N):
        top = skyline_y(x)
        for y in range(max(WIN_TOP, top), LEDGE):
            if v.free(x, y):
                v.base.put(x, y, street_px(x, y, top))
                out.add((x, y))
    reflections(v, out)
    return roofs


def loaves():
    """Round loaves on the bakery window's shelf, dark against its light: {(x, y): colour}."""
    out = {}
    for x0 in (3, 9, 15):
        for (dx, dy) in ((0, 1), (1, 0), (2, 0), (3, 1), (1, 1), (2, 1)):
            out[(x0 + dx, 34 + dy)] = lk.WINDOW[5] if dy == 1 else lk.WINDOW[4]
        out[(x0 + 1, 34)] = lk.WINDOW[3]
    for x in range(2, 21):
        if x not in (8, 14):
            out.setdefault((x, 35), lk.WINDOW[6])          # the shelf's edge
    return out


LOAVES = loaves()


def street_px(x, y, top):
    """What is across the street at (x, y): a roof, a facade, a shop's window, the pavement,
    the road."""
    if y >= STREET + 1:
        return M('paving', 1.2 + 0.25 * (y - STREET), 0.8)                     # the wet road
    if y >= STREET - 1:
        return M('paving', 2.6 if y == STREET - 1 else 2.0, 0.8)               # the pavement and kerb
    if y == top:
        return M('tile', 3.0, 0.8)                                             # the roof's edge, wet
    if y == top + 1 and (x <= 13 or 53 <= x <= 54):
        return M('tile', 1.6, 0.6)
    if y == top + 1 and x >= 55:
        return M('stucco', 3.0, 0.7)                                           # the cornice's lit edge
    # the left building: a bakery, its window lit gold under a little awning
    if x <= 22:
        if y in (27, 28) and 1 <= x <= 21:
            return M('vw_awning', 2.4 if y == 27 else 1.6, 0.7)
        if 29 <= y <= 35 and 2 <= x <= 20:
            if x in (8, 14) or y == 31:
                return M('teak', 1.4, 0.5)                                     # the window's bars
            loaf = LOAVES.get((x, y))
            if loaf:
                return C(loaf)
            d = abs(x - BAKERY[0]) / 9.0 + (0.4 if y > 33 else 0.0)
            return C(lk.WINDOW[2 if d < 0.35 else 3 if d < 0.7 else 4])
        if 21 <= y <= 25 and 1 <= x <= 5:
            if x in (1, 5) or y in (21, 25):
                return M('teak', 1.6, 0.5)                                     # an upstairs window
            return C(lk.WINDOW[3] if y == 22 and x < 4 else lk.WINDOW[4])
        return M('stucco', 1.6 + 0.4 * (noise(x // 3, y // 2, 5) - 0.5), 0.7)
    # a dark doorway between them, in brick
    if x <= 42:
        if 30 <= y <= 37 and 29 <= x <= 34:
            return M('teak', 0.8 if x in (29, 34) else 1.2, 0.5)
        brick = (y % 3 == 0) or ((x + (2 if (y // 3) % 2 else 0)) % 5 == 0)
        return M('greybrick', 1.0 if brick else 1.8, 0.7)
    # the shop with the neon heart in its window
    if 45 <= x <= 63 and 27 <= y <= 37:
        if x == 45 or y in (27, 37):
            return M('teak', 1.6, 0.6)
        return M('vw_awning', 0.6 + 0.6 * (y - 27) / 10.0, 0.4)               # the dim room behind the sign
    if 21 <= y <= 25 and 57 <= x <= 61:
        if x in (57, 61) or y in (21, 25):
            return M('teak', 1.6, 0.5)                                         # an upstairs window
        return C(lk.WINDOW[4] if y == 22 and x < 60 else lk.WINDOW[5])
    return M('greybrick', 1.6, 0.7)


def reflections(v, out):
    """The bakery's gold run down the wet road in broken streaks, and the wet streaks under
    the neon that its pink catches (its light, which hums, colours them)."""
    hx, _ = heart_centre()
    for x in range(int(hx) - 5, int(hx) + 6):
        if noise(x, 1, 31) < 0.3:
            continue
        for y in range(STREET + 1, LEDGE):
            d = y - STREET
            if noise(x, d // 2, 37) < 0.3 or (x, y) not in out:
                continue
            v.base.put(x, y, M('paving', 4.2 - 0.35 * d - 0.25 * abs(x - hx), 0.8))
    for x in range(2, 21):
        if noise(x, 0, 23) < 0.35:
            continue
        for y in range(STREET + 1, LEDGE):
            d = y - STREET
            if noise(x, d // 2, 29) < 0.25 or (x, y) not in out:
                continue
            a = 0.55 * (1 - d / 7.0) * (1 - abs(x - BAKERY[0]) / 11.0)
            if a > 0.05:
                v.base.put(x, y, C(mix(under(v, x, y), lk.WINDOW[3], a)))


# ---- the awning, the ledge and the table

def awning(v):
    """The scalloped edge of the café's awning across the top of the glass, wine and cream
    stripes, its scallops hanging to row 3, a darker hem along their curve."""
    for x in range(N):
        s = x % 8
        cream = (x // 4) % 2 == 1
        depth = 3 if 2 <= s <= 5 else 2 if 1 <= s <= 6 else 1
        for y in range(0, depth + 1):
            if cream:
                p = M('paper', 3.2 - 0.3 * y - (1.2 if y == depth else 0), 0.7)
            else:
                p = M('vw_awning', 4.2 - 0.3 * y - (1.4 if y == depth else 0), 0.7)
            v.base.put(x, y, p)


def ledge(v, pt):
    """The window's deep wooden ledge, its lit nosing on top."""
    for x in range(N):
        pt.put(x, LEDGE, M('teak', 4.8, 0.9))
        pt.put(x, LEDGE + 1, M('teak', 3.0, 0.8))
        pt.put(x, LEDGE + 2, M('teak', 1.8, 0.6))


TABLE_C = (32, 48.5)
TABLE_R = (38.0, 11.0)
# the marble's veins: a few long soft lines across the top, as (x, y) points
VEINS = [[(-2, 50), (8, 48.5), (17, 50.5), (27, 49.5), (35, 52), (46, 50.5), (56, 52.5), (66, 51)],
         [(3, 55), (12, 53.5), (21, 56)],
         [(40, 57.5), (49, 55.5), (58, 55)]]


def vein_pixels():
    """The pixels of VEINS, each line eased from point to point."""
    out = set()
    for line in VEINS:
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            for x in range(int(x0), int(x1) + 1):
                t = (x - x0) / max(1e-6, x1 - x0)
                out.add((x, int(round(y0 + (y1 - y0) * (3 * t * t - 2 * t ** 3)))))
    return out


def table(v, pt):
    """A round marble bistro table seen from the chair, pushed up against the ledge: its
    veined top, the polished front edge and a brass band, the dark under it and the iron
    column."""
    cx, cy = TABLE_C
    rx, ry = TABLE_R
    veins = vein_pixels()
    for x in range(N):
        e = (x + 0.5 - cx) / rx
        if abs(e) >= 1:
            continue
        fy = int(math.floor(cy + ry * math.sqrt(1 - e * e)))
        for y in range(LEDGE + 3, N):
            if y <= fy:
                d = (y - (LEDGE + 3)) / max(1.0, fy - (LEDGE + 3))
                st = 4.2 + 0.9 * d
                if (x, y) in veins:
                    st -= 0.8
                if y == LEDGE + 3:
                    st -= 1.4                                   # the shadow under the ledge
                if y == fy:
                    st += 1.6                                   # the polished front edge
                pt.put(x, y, M('vw_marble', st, 0.9))
            elif y == fy + 1:
                pt.put(x, y, M('brass', 3.4 + 1.4 * (1 - abs(e)), 0.8))
            elif y == fy + 2:
                pt.put(x, y, M('vw_marble', 2.0, 0.5))
    for y in range(LEDGE + 3, N):
        for x in range(N):
            if (x, y) not in pt.room:
                pt.put(x, y, M('ink', 0.8 if y > 60 else 1.2, 0.3))   # the dark room under the table
    for y in range(58, N):
        for x in range(29, 36):
            p = v.base.get(x, y)
            if p and p[1] == 'ink':
                pt.put(x, y, M('ink', 3.0 if x == 30 else 2.0 if x < 34 else 1.4, 0.5))   # the iron column


# ---- the cups

# the handle off a cup's right side, from the bowl's edge outward (mirrored for the left):
# H lit, h in shadow
HANDLE = ['HH.',
          '..H',
          '..h',
          '.h.',
          'h..']
# the heart drawn in each cup's foam, dark on the pale foam, centred on the cup's middle column
HEART_FOAM = ['HH.HH',
              'HHHHH',
              '.HHH.',
              '..H..']
MOUTH = (7.0, 4.0)      # the rim's half width and half height, round the cup's middle
FOAM = (5.8, 3.0)       # the coffee's surface inside it: six rows, the heart and a ring of foam


def cup(v, pt, cx, rim_y, handle):
    """A cream china cup on its saucer, seen from a little above: the rim's ellipse round
    the coffee, its far side lit, the bowl curving in below, a loop handle on the `handle`
    side (-1 left, 1 right), the saucer under it with its lit rim. In the coffee, a heart
    in dark crema with pale foam all round it, the foam a tone darker at its edge and the
    china rim a tone lighter again, so heart, foam and cup read as three things. Lit on the
    side toward the candle."""
    toward = -handle
    ccx = cx + 0.5
    rx, ry = MOUTH
    fx, fy = FOAM
    body_h = 8
    sy = rim_y + body_h + 0.5
    # the saucer
    for y in range(int(sy - 3), int(sy + 3)):
        for x in range(cx - 11, cx + 12):
            e = ((x + 0.5 - ccx) / 10.0) ** 2 + ((y + 0.5 - sy) / 2.3) ** 2
            if e > 1.0:
                continue
            u = (x + 0.5 - ccx) / 10.0
            if y + 0.5 > sy + 0.6:
                st = 4.8 + 1.0 * u * toward                     # its edge toward us, in shadow
            elif e > 0.45:
                st = 8.8 + 1.0 * u * toward                     # its rim, catching the light
            else:
                st = 7.0 + 1.0 * u * toward
            pt.put(x, y, M('vw_china', st, 0.9))
    contact_shadow(v, range(cx - 9, cx + 11), int(sy + 3), 1.4)
    # the bowl
    for y in range(rim_y, rim_y + body_h):
        t = (y - rim_y) / (body_h - 1.0)
        hw = 6.4 - 2.1 * t ** 2.2
        for x in range(cx - 7, cx + 8):
            u = (x + 0.5 - ccx) / hw
            if abs(u) > 1.0:
                continue
            st = 7.6 + 1.5 * u * toward - 1.8 * t ** 1.5
            if abs(u) > 0.8:
                st -= 1.2 if u * toward < 0 else 0.3            # the bowl turning away
            pt.put(x, y, M('vw_china', st, 0.9))
    contact_shadow(v, range(cx - 3, cx + 5), rim_y + body_h, 1.6)
    # the handle
    rows = HANDLE if handle > 0 else [r[::-1] for r in HANDLE]
    hx = cx + 7 if handle > 0 else cx - 9
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in 'Hh':
                pt.put(hx + i, rim_y + 1 + j, M('vw_china', 7.6 if ch == 'H' else 6.0, 0.9))
    # the rim, and the foam inside it
    heart = {(cx - 2 + i, rim_y - 2 + j) for j, row in enumerate(HEART_FOAM) for i, ch in enumerate(row)
             if ch == 'H'}
    for y in range(int(rim_y - ry - 1), int(rim_y + ry + 1)):
        for x in range(cx - 8, cx + 9):
            dx, dy = x + 0.5 - ccx, y + 0.5 - rim_y
            if (dx / rx) ** 2 + (dy / ry) ** 2 > 1.0:
                continue
            u = dx / rx
            inner = (dx / fx) ** 2 + (dy / fy) ** 2
            if inner > 1.0:
                st = 9.6 + 0.8 * u * toward + (0.4 if dy < 0 else 0.0)        # the china rim
                pt.put(x, y, M('vw_china', st, 0.9))
            elif (x, y) in heart:
                pt.put(x, y, M('vw_crema', 3.0 + 0.4 * u * toward, 0.6))       # the heart
            else:
                edge = any((x + ex + 0.5 - ccx) ** 2 / fx ** 2 + (y + ey + 0.5 - rim_y) ** 2 / fy ** 2 > 1.0
                           for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                st = (7.4 if edge else 8.8) + 0.6 * u * toward                 # the foam, its edge darker
                pt.put(x, y, M('vw_foam', st, 0.8))


# ---- the café's string of lights

# hung inside the window from its head, just under the awning: (left end, right end) of each
# loop. The face shows only the two end loops, in the side panes; the art version hangs two
# more across the top of the glass.
LOOPS_FACE = [(-1, 11), (53, 65)]
LOOPS_ART = LOOPS_FACE + [(11, 32), (32, 53)]
HANG_Y, SAG = 4, 5
BULB = ('#FFF0C8', '#EEB868')       # a bulb's warm white core, brightest .. resting
BULB_GLASS = '#E09A48'              # the amber glass under the core
BULB_SPILL = '#FFB860'              # the light it throws on the wet glass round it


def strand(loops):
    """The wire's pixels and the bulbs' places (each hangs from the wire, its core one row
    below it) for the given loops."""
    wire, bulbs = set(), []
    for (x0, x1) in loops:
        mid, half = (x0 + x1) / 2.0, (x1 - x0) / 2.0
        def wy(x):
            return HANG_Y + SAG * (1 - ((x - mid) / half) ** 2)
        prev = None
        for x in range(x0, x1 + 1):
            y = int(round(wy(x)))
            ys = [y] if prev is None else range(min(y, prev), max(y, prev) + 1) if abs(y - prev) > 1 else [y]
            for yy in ys:
                wire.add((x, yy))
            prev = y
        count = int(round((x1 - x0) / 4.2))
        for i in range(count):
            bx = int(round(x0 + (i + 0.5) * (x1 - x0) / count))
            bulbs.append((bx, int(round(wy(bx))) + 1))
    return {p for p in wire if 0 <= p[0] < N}, [b for b in bulbs if 0 <= b[0] < N]


def string_lights(v, pt):
    """The wire (dark, catching a little warm light near each bulb) and each bulb's amber
    glass under its core, into the base. Returns the bulbs' cores."""
    wire, bulbs = strand(LOOPS_ART if v.art else LOOPS_FACE)
    for (x, y) in wire:
        near = min(abs(x - bx) + abs(y - by) for (bx, by) in bulbs)
        pt.put(x, y, C('#5C4232' if near <= 1 else '#3C2C2A'))
    for (bx, by) in bulbs:
        pt.put(bx, by, C(BULB[1]))
        pt.put(bx, by + 1, C(BULB_GLASS))
    return bulbs


def bulb_spill(v, bulbs, glass):
    """Each bulb's faint warm light on the wet glass round it. Into the base."""
    for (bx, by) in bulbs:
        for y in range(by - 2, by + 4):
            for x in range(bx - 2, bx + 3):
                d = math.hypot(x - bx, (y - by - 0.5) * 0.9)
                if (x, y) in glass and v.free(x, y) and d < 2.8:
                    v.base.put(x, y, C(mix(under(v, x, y), BULB_SPILL, 0.26 * (1 - d / 2.8))))


def bulb_frames(v, n, bulbs):
    """The bulbs' cores frame by frame: each breathes once a loop between its resting warm
    gold and warm white, each at its own point in the breath, so they never brighten
    together. On the face a bulb near the clock's space keeps still."""
    out = [dict() for _ in range(n)]
    for i, (bx, by) in enumerate(bulbs):
        ph = (i * 0.618) % 1.0
        for k in range(n):
            t = 0.5 + 0.5 * math.sin(2 * math.pi * (k / n + ph)) if may_move(v, bx, by) else 0.5
            out[k][(bx, by)] = mix(BULB[1], BULB[0], t)
    return out


# ---- the rose in its vase

# the bloom, seen from the side a little above: the bud's curl at the top, the petals round
# it, each lit along its upper edge (d, e) with shadow under it (a, b); g, G the sepals
ROSE = ['....bddb....',
        '..bdecaedb..',
        '.bdcabbacdb.',
        'bdcbdeedbcdb',
        'cdbdcaacdbdc',
        'cbdcbbbbcdbc',
        'bcdeddddedcb',
        '.bcccddcccb.',
        '..abbccbba..',
        '....abba....',
        '.....gG.....']
ROSE_STEPS = {'a': 3.4, 'b': 5.0, 'c': 6.6, 'd': 8.0, 'e': 9.6}
ROSE_TOP = 26           # the bloom's top row: just under the date

# the vase, top to bottom, its middle column the stem: L its lit left side, R its right side
# (the neon's pink), w the glass and the water, s the stem seen through them
VASE_ROWS = ['..LLR..',
             '..LsR..',
             '..LsR..',
             '.LwswR.',
             '.LwswR.',
             '.LwswR.',
             '.LwswR.',
             '.LLLRR.']


def rose_and_vase(v, pt, cx, base_y):
    """A slim glass bud vase with a red rose: the bloom cupped, its petals each lit along
    the upper edge, two leaves on the stem, the stem showing green through the water, the
    glass catching the candle on its left and the neon's pink on its right."""
    top = base_y - len(VASE_ROWS) + 1
    for j, row in enumerate(VASE_ROWS):
        y = top + j
        for i, ch in enumerate(row):
            x = cx - 3 + i
            if ch == '.':
                continue
            behind = under(v, x, y)
            if ch == 'L':
                c = mix(behind, GLASS_HI, 0.6)
            elif ch == 'R':
                c = mix(behind, NEON[2], 0.45)
            elif ch == 's':
                c = mix(lk.ramp_colour('vw_leaf', 6), '#9AA8B8', 0.3)
            elif ch == 'w':
                c = mix(behind, '#7A8C9C', 0.35)
            else:
                c = mix(behind, '#B8B0C8', 0.25)
            pt.put(x, y, C(c))
    contact_shadow(v, range(cx - 3, cx + 3), base_y + 1, 1.0)
    # the stem above the vase and its two leaves
    bloom_top = ROSE_TOP
    for y in range(bloom_top + len(ROSE), top):
        pt.put(cx, y, M('vw_leaf', 5.4, 0.8))
    ly = bloom_top + len(ROSE) + 1
    for (dx, dy, st) in ((-1, 0, 6.6), (-2, 0, 5.6), (-3, -1, 4.6), (-2, -1, 6.8),
                         (1, -1, 6.4), (2, -1, 5.4), (2, -2, 6.6), (3, -2, 4.4)):
        pt.put(cx + dx, ly + dy, M('vw_leaf', st, 0.8))
    # the bloom
    for j, row in enumerate(ROSE):
        for i, ch in enumerate(row):
            x, y = cx - 6 + i, bloom_top + j
            if ch in ROSE_STEPS:
                pt.put(x, y, M('vw_petal', ROSE_STEPS[ch], 0.9))
            elif ch in 'gG':
                pt.put(x, y, M('vw_leaf', 6.4 if ch == 'G' else 4.6, 0.8))
    return bloom_top


# ---- the candle

def candle(v, pt):
    """A tea light in a small rose-tinted glass, glowing from inside, on the table's front."""
    fx, fy = CANDLE
    x0, x1, y0, y1 = fx - 2, fx + 2, fy + 2, fy + 6
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y == y1 and x in (x0, x1):
                continue
            edge = x in (x0, x1)
            t = (y - y0) / (y1 - y0)
            if y == y0:
                c = '#FFD2B0' if not edge else '#E8909A'
            elif edge:
                c = '#C04A62' if x == x0 else '#902E4E'
            else:
                c = mix('#FFB878', '#D8566A', t)
            pt.put(x, y, C(c))
    contact_shadow(v, range(x0, x1 + 1), y1 + 1, 1.6)


def flame_frames(n):
    """The candle's flame: an orange root at the wick, a white core, gold above it, and a
    tip that leans a little and burns brighter when the flicker is up."""
    fx, fy = CANDLE
    fl = candle_flicker(n)
    out = []
    for k in range(n):
        lean = int(round(0.7 * math.sin(2 * math.pi * (k / n + 0.2))))
        d = {(fx, fy + 1): lk.FLAME[3], (fx, fy): lk.FLAME[0], (fx, fy - 1): lk.FLAME[1]}
        d[(fx + lean, fy - 2)] = lk.FLAME[2] if fl(k) > 0.84 else lk.FLAME[4]
        out.append(d)
    return out


# ---- the neon heart

def neon_frames(v, n):
    """The heart's tube and its halo, frame by frame, breathing once a loop: a `light` layer."""
    tubes = heart_tubes()
    ts = set(tubes)
    halo = {(x + dx, y + dy) for (x, y) in tubes for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - ts
    fl = hum(n)
    out = []
    for k in range(n):
        t = max(0.0, min(1.0, (fl(k) - 0.9) / 0.2))
        tube = mix(NEON[3], NEON[1], t)
        f = {p: tube for p in tubes}
        for (x, y) in halo:
            if 0 <= x < N and 0 <= y < N:
                f[(x, y)] = mix(under(v, x, y, k), NEON[4], 0.35 + 0.15 * t)
        out.append(f)
    return out


# ---- rain

def may_move(v, x, y):
    """May something move here? Not within a pixel of the clock's space on the face."""
    return v.art or not near_calm(x, y)


def light_at(v, x, y):
    """The colour rain on or beyond the glass catches at (x, y), and how strongly: the neon's
    pink near the sign, the bakery's gold near its window, a cool grey elsewhere, blended
    between them. In the art version the two reach further into the wet air above."""
    hx, hy = heart_centre()
    rn, rg = (26.0, 18.0) if v.art else (16.0, 13.0)
    wn = max(0.0, 1 - math.hypot(x - hx, (y - hy) * 1.1) / rn) ** 0.8
    wg = max(0.0, 1 - math.hypot(x - BAKERY[0], (y - BAKERY[1]) * 1.2) / rg) ** 0.8
    tone = mix(mix('#C8C4E8', lk.WINDOW[1], min(1.0, 1.6 * wg)), NEON[1], min(1.0, 1.6 * wn))
    return tone, 0.55 + 0.3 * max(wn, wg)


def falling_rain(v, n, glass, count, seed=5, over=None, taken=None, gap=4):
    """Rain falling past the street: faint straight streaks, lit pink near the sign and gold
    near the bakery's window, over what is seen there (`over`: the neon's frames). A streak
    skips a pixel that a layer in `taken` (each n frame dicts: the running drops, the steam)
    or an earlier streak lights within `gap` frames, so no pixel flickers on, off and on.
    Returns n frames of {(x, y): colour}."""
    rnd = random.Random(seed)
    busy = {}
    for layer in (taken or []):
        for k, f in enumerate(layer):
            for p in f:
                busy.setdefault(p, set()).add(k)
    speed, length = 3, 3
    y0, y1 = WIN_TOP, LEDGE - 1
    lap = n * speed
    out = [dict() for _ in range(n)]
    for i in range(count):
        fx = (i + rnd.random()) * N / count
        ph = rnd.randrange(lap)
        for k in range(n):
            s = (ph + k * speed) % lap
            for t in range(length):
                yy = y0 + s - t
                xx = int(fx) % N
                if not (y0 <= yy <= y1) or (xx, yy) not in glass or not may_move(v, xx, yy):
                    continue
                ks = busy.get((xx, yy), ())
                if any(min((k - j) % n, (j - k) % n) < gap for j in ks):
                    continue
                busy.setdefault((xx, yy), set()).add(k)
                tone, strength = light_at(v, xx, yy)
                a = (0.25 + 0.25 * strength) * (1 - 0.4 * t / max(1, length - 1))
                out[k][(xx, int(yy))] = mix(seen(v, xx, yy, k, over), tone, a)
    return out


def running_drops(v, n, glass, tracks, over=None):
    """Drops running down the glass: each forms as a bead at its track's top, waits, then
    slides down faster and faster with a wet trail behind it and is gone into the ledge;
    the next forms as the loop comes round. A pixel brightens as the head reaches it and
    only fades after, never dipping first. tracks: (x, top, bottom, start frame, wait
    frames). Returns n frames of {(x, y): colour}."""
    out = [dict() for _ in range(n)]
    for (x0, top, bot, start, wait) in tracks:
        slide = n - wait - 2
        L = bot - top
        for k in range(n):
            t = (k - start) % n
            if t < wait:
                head, grow = top, min(1.0, (t + 1) / 3.0)
            elif t < wait + slide:
                head, grow = top + L * ((t - wait + 1) / slide) ** 1.7, 1.0
            else:
                continue
            hy = int(head)
            trail = min(hy - top, 7)
            for j in range(trail + 1):
                y = hy - j
                x = x0 + (1 if math.sin(y * 0.5 + x0) > 0.8 else 0)
                if (x, y) not in glass or not may_move(v, x, y):
                    continue
                tone, strength = light_at(v, x, y)
                bright = mix(tone, '#FFFFFF', 0.45)
                behind = seen(v, x, y, k, over)
                if j == 0:
                    c = mix(behind, bright, 0.9 * grow)                       # its bright head
                elif j == 1:
                    c = mix(behind, bright, 0.6 * grow)
                else:
                    c = mix(behind, tone, 0.42 * (1 - j / 8.0))               # the wet trail, fading
                out[k][(x, y)] = c
    return out


def beads(v, glass, count, seed=4):
    """Still drops clinging to the glass, catching the light behind them: a bright pixel,
    a darker one under it on the bigger ones. Into the base."""
    rnd = random.Random(seed)
    pts = sorted(p for p in glass if v.free(*p) and may_move(v, *p))
    placed = []
    tries = 0
    while len(placed) < count and tries < count * 50 and pts:
        tries += 1
        x, y = rnd.choice(pts)
        if any(abs(x - a) < 4 and abs(y - b) < 4 for a, b in placed):
            continue
        placed.append((x, y))
        tone, strength = light_at(v, x, y)
        v.base.put(x, y, C(mix(under(v, x, y), tone, 0.5 * strength + 0.1)))
        if rnd.random() < 0.5 and (x, y + 1) in glass:
            v.base.put(x, y + 1, C(mix(under(v, x, y + 1), '#05040A', 0.3)))
    return placed


def wet_streaks(v, glass, count, seed=8):
    """The paths earlier drops left down the glass: faint, slightly wavering lines a little
    lighter than what is behind them, catching its light. Into the base."""
    rnd = random.Random(seed)
    pts = sorted(p for p in glass if v.free(*p) and may_move(v, *p))
    made = []
    tries = 0
    while len(made) < count and tries < count * 40 and pts:
        tries += 1
        x0, y0 = rnd.choice(pts)
        length = rnd.randint(5, 11)
        if any(abs(x0 - a) < 4 and not (y0 > b + l + 2 or y0 + length < b - 2) for a, b, l in made):
            continue
        made.append((x0, y0, length))
        wob = rnd.random() * 6.3
        for j in range(length):
            y = y0 + j
            x = x0 + (1 if math.sin(y * 0.45 + wob) > 0.7 else 0)
            if (x, y) not in glass or not v.free(x, y) or not may_move(v, x, y):
                break
            tone, strength = light_at(v, x, y)
            a = (0.1 + 0.16 * strength) * (0.6 + 0.4 * math.sin(math.pi * (j + 0.5) / length))
            v.base.put(x, y, C(mix(under(v, x, y), tone, a)))
    return made


# ---- steam

def steam_frames(v, n, cups, over=None):
    """Thin strands of steam curling up from each cup and fading as they rise, in wisps six
    rows long with four clear rows between, so a pixel the steam passes stays lit or clear
    for at least four frames; the window shows through them. cups: (middle x, first row,
    height, phase)."""
    out = [dict() for _ in range(n)]
    for (x0, y0, height, ph0) in cups:
        for (dx, ph) in ((-2.0, 0.0), (2.0, 0.5)):
            for k in range(n):
                for h in range(height):
                    u = h - k
                    if math.floor(u + ph * 10) % 10 < 4:
                        continue
                    a = 1.3 * (0.3 + 0.7 * h / height)
                    x = int(round(x0 + dx + 0.06 * h + a * math.sin(2 * math.pi * (u / n + ph + ph0))))
                    y = y0 - h
                    if not may_move(v, x, y):
                        continue
                    t = h / max(1, height - 1)
                    alpha = 0.3 if t < 0.1 else 0.62 if t < 0.5 else 0.45 if t < 0.8 else 0.22
                    out[k][(x, y)] = mix(seen(v, x, y, k, over), '#FFF4EC', alpha)
    return out


# ---- the picture

def paint(v):
    n = v.n
    pt = Painter(v)
    roofs = outside(v)
    awning(v)
    ledge(v, pt)
    table(v, pt)
    rose_and_vase(v, pt, *VASE)
    cup(v, pt, LEFT_CUP[0], LEFT_CUP[1], -1)
    cup(v, pt, RIGHT_CUP[0], RIGHT_CUP[1], 1)
    candle(v, pt)
    bulbs = string_lights(v, pt)
    glass = {(x, y) for y in range(WIN_TOP, LEDGE) for x in range(N)} - pt.room
    room = pt.room
    # in the art version, clear wet sky round the far roofs so their silhouettes read: no
    # falling rain, beads or old streaks there, only the few drops running past
    clear = around(roofs, 2) & {(x, y) for y in range(WIN_TOP, STREET - 10) for x in range(N)}
    wet = glass - clear

    # the light: the candle on the room's things, the neon on the street and a little in
    fx, fy = CANDLE
    near = lk.Light(fx, fy, 15, 2.4, candle_flicker(n), tint=0.8, colour=lk.CANDLE_TINT)
    wide = lk.Light(fx, fy, 34, 1.2, candle_flicker(n), tint=0.45, colour=lk.CANDLE_TINT)
    hx, hy = heart_centre()
    neon_out = lk.Light(hx, hy, 13, 1.6, hum(n), tint=1.0, colour=NEON_TINT)
    neon_road = lk.Light(hx, LEDGE - 1, 9, 1.0, hum(n), tint=0.9, colour=NEON_TINT, squash=0.45)
    neon_in = lk.Light(64, 36, 28, 0.7, hum(n), tint=0.5, colour=NEON_TINT)
    bakery = lk.Light(BAKERY[0], BAKERY[1] + 2, 12, 0.8, None, tint=0.4, colour=lk.WINDOW_TINT)

    def only(pixels, f):
        return lambda x, y, k: f(x, y, k) if (x, y) in pixels else 0.0

    for li, where in ((near, room), (wide, room), (neon_in, room), (neon_out, glass), (neon_road, glass),
                      (bakery, glass)):
        v.lights.append(only(where, li.add()))
        v.tints.append((only(where, li.spill()), li.colour))

    wet_streaks(v, wet, 8, seed=8)
    beads(v, wet, 24 if v.art else 16, seed=4)
    bulb_spill(v, bulbs, glass)
    neon = neon_frames(v, n)
    v.anim('neon', neon, role='light', lit=False)
    v.anim('flame', flame_frames(n), role='light', lit=False)
    v.anim('bulbs', bulb_frames(v, n, bulbs), role='light', lit=False)
    rise = 18 if v.art else 12
    steam = steam_frames(v, n, ((LEFT_CUP[0], LEFT_CUP[1] - 5, rise, 0.0),
                                (RIGHT_CUP[0], RIGHT_CUP[1] - 5, rise, 0.35)), over=neon)
    steam = debounce(steam)
    v.anim('steam', steam, lit=False)
    # (x, top, bottom, the frame it forms, frames it waits): staggered, two or three running at once
    tracks = [(3, 6, LEDGE - 1, 0, 6), (8, 15, LEDGE - 1, 10, 5), (57, 6, LEDGE - 1, 6, 4),
              (62, 13, LEDGE - 1, 15, 7), (23, 29, LEDGE - 1, 13, 5), (41, 28, LEDGE - 1, 3, 8)]
    if v.art:
        # as many as the face, two of them down the middle of the glass, none in the steam
        tracks = [(3, 6, LEDGE - 1, 0, 6), (61, 10, LEDGE - 1, 15, 7), (21, 6, LEDGE - 1, 9, 5),
                  (43, 7, LEDGE - 1, 2, 5), (28, 5, LEDGE - 1, 16, 6), (36, 9, LEDGE - 1, 11, 7)]
    sign = set(neon[0])
    drops = running_drops(v, n, glass - sign, tracks, over=neon)
    rain = falling_rain(v, n, wet - sign, 22 if v.art else 24, over=neon, taken=[drops, steam])
    for k in range(n):
        rain[k].update(drops[k])
    v.anim('rain', calm_runs(rain, [steam]), lit=False)


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
