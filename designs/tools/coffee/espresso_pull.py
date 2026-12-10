"""espresso-pull: a shot pulling on the café's machine at sunrise. Two thin
streams run from the portafilter's spouts into a small glass, dark at first,
then caramel, blonding at the end, and the glass fills with coffee under a
cap of crema. A cappuccino steams on the counter at the right; the sun comes
in low through the window at the left, across the tiles and the machine, with
dust turning in it, and a pothos trails from a shelf in the corner. The art
version shows the cup warmer on top of the machine with cups and saucers on
it, and a shelf of bean jars above."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M, C  # noqa: E402

SLUG = 'espresso-pull'
N = 16
META = {"title": "Espresso Pull", "category": "everyday",
        "description": "A shot of espresso pulls into a little glass as the morning sun comes through the "
                       "café window. #coffee #espresso #pixelart"}

COUNTER_Y = 59
BODY_X = (14, 49)
PANEL_Y = (26, 33)           # the front panel: top rail .. bottom lip
COL_L, COL_R = (14, 17), (46, 49)
CUP = (25, 37, 44, 55)       # the glass: x0, x1, rim y, base y
INNER = (26, 36, 45, 53)     # inside the glass
SPOUTS = (30, 32)
STREAM_TOP = 42

SUN = ck.sunbeam(origin=(5.5, 12), direction=(0.58, 1.0), width=13, length=54)
SUNLIGHT = '#34240C'
GLOW = ck.window_glow(6, 14, 46, 2.6)


def machine(v):
    pl = v.base
    x0, x1 = BODY_X
    y0, y1 = PANEL_Y
    # the top rail of the cup warmer, then the polished front panel with a gauge and a lamp
    for x in range(x0, x1 + 1):
        pl.put(x, y0, M('chrome', 6.4 if x not in (x0, x1) else 4.6, 0.6))
        for y in range(y0 + 1, y1):
            t = (y - y0 - 1) / (y1 - y0 - 2)
            p = M('steel', (5.0 if y == y0 + 1 else 3.4) - 1.0 * t, 0.6)
            if x == x0:
                p = M('steel', 5.6 - 1.4 * t, 0.9)
            elif x == x1:
                p = M('steel', 2.2, 0.3)
            pl.put(x, y, p)
        pl.put(x, y1, M('chrome', 1.6, 0.3))
    gx, gy = 43.5, 29.5
    for y in range(y0 + 1, y1):
        for x in range(40, 48):
            d = math.hypot(x - gx, y - gy)
            if d <= 1.7:
                pl.put(x, y, M('ceramic', 7.0, 0.4))
            elif d <= 2.8:
                pl.put(x, y, M('chrome', 6.6 if (x < gx and y < gy) else 2.4, 0.6))
    pl.put(43, 29, M('graphite', 0.5, 0.0))
    pl.put(44, 28, C('#B83A22'))
    pl.put(19, 29, C('#FFC060'))
    pl.put(19, 30, C('#D07A28'))
    # walnut side panels either side of the work area
    for (a, b) in (COL_L, COL_R):
        for y in range(y1 + 1, COUNTER_Y):
            for x in range(a, b + 1):
                left = a == COL_L[0]
                if x == a:
                    p = M('walnut', 5.6 if left else 2.4, 0.9 if left else 0.3)
                elif x == b:
                    p = M('walnut', 1.6, 0.2)
                else:
                    grain = ck.noise(x, y // 3, 51) < 0.25
                    p = M('walnut', (4.0 if left else 3.0) - (0.8 if grain else 0.0), 0.6)
                pl.put(x, y, p)
    # the work area's back panel: brushed steel, darker low down
    for y in range(y1 + 1, 57):
        for x in range(COL_L[1] + 1, COL_R[0]):
            seam = x in (24, 39)
            pl.put(x, y, M('steel', (1.0 if seam else 1.9) - (y - y1) * 0.03, 0.5))
    # group head: a chrome collar and its bell
    for x in range(24, 39):
        pl.put(x, 34, M('chrome', 6.8 if x < 29 else 5.0 if x < 34 else 3.0, 0.6))
    for x in range(25, 38):
        pl.put(x, 35, M('chrome', 4.6 if x in (26, 27) else 3.4 if x < 33 else 2.2, 0.5))
        pl.put(x, 36, M('chrome', 0.6, 0.1))
    # the portafilter: a chrome basket, a bowl with a bright lip and ears, on a chrome neck
    for x in range(24, 39):
        pl.put(x, 37, M('chrome', 7.4 if x < 30 else 6.0 if x < 34 else 4.4, 0.6))
    for x in range(25, 38):
        pl.put(x, 38, M('chrome', 6.6 if x in (26, 27) else 4.6 if x < 32 else 3.0, 0.6))
    for x in range(26, 37):
        pl.put(x, 39, M('chrome', 5.0 if x in (27,) else 3.0 if x < 32 else 2.0, 0.5))
    for x in range(20, 25):
        pl.put(x, 38, M('chrome', 6.4, 0.8))
        pl.put(x, 39, M('chrome', 3.0, 0.5))
    grip = {37: (8, 19), 38: (7, 19), 39: (7, 19), 40: (8, 18)}
    for y, (a, b) in grip.items():
        for x in range(a, b + 1):
            if x == 19:
                p = M('chrome', 5.6 if y < 39 else 3.0, 0.7)
            else:
                p = M('walnut', {37: 7.0, 38: 5.4, 39: 4.2, 40: 2.6}[y], 0.8)
            pl.put(x, y, p)
    # the double spout
    for x in range(29, 34):
        pl.put(x, 40, M('chrome', 5.4 if x < 31 else 3.4, 0.6) if x in (30, 31, 32) else M('chrome', 1.8, 0.3))
    for x in SPOUTS:
        pl.put(x, 41, M('chrome', 3.0, 0.5))
    # drip tray: a grille of slots, then the tray's front
    for x in range(COL_L[1] + 1, COL_R[0]):
        pl.put(x, 56, M('chrome', 5.4 if x % 2 else 1.4, 0.6))
    for x in range(COL_L[0], COL_R[1] + 1):
        pl.put(x, 57, M('chrome', 6.0 if x < 30 else 4.6, 0.7))
        pl.put(x, 58, M('chrome', 2.8, 0.4))


def glass_cup(v):
    pl = v.base
    x0, x1, rim, base = CUP
    ix0, ix1, iy0, iy1 = INNER
    # the steel behind shows through the empty glass, a touch dimmer and greener
    for y in range(iy0, iy1 + 1):
        for x in range(ix0, ix1 + 1):
            pl.put(x, y, M('glass', 2.2 - (y - iy0) * 0.05, 0.5))
    for x in range(x0, x1 + 1):
        pl.put(x, rim, M('glass', 7.0 if x < 31 else 5.4, 0.6))
    for y in range(rim + 1, base + 1):
        pl.put(x0, y, M('glass', 6.2, 0.9))
        pl.put(x1, y, M('glass', 4.0, 0.4))
    for x in range(x0 + 1, x1):
        pl.put(x, base - 1, M('glass', 4.6, 0.5))
        pl.put(x, base, M('glass', 6.0 if x < 31 else 3.8, 0.6))
    for y in (rim + 2, rim + 3, rim + 5):
        pl.put(x0 + 1, y, M('glass', 7.4, 0.8))
    # a small loop handle
    for (x, y) in ((x1 + 1, rim + 2), (x1 + 2, rim + 3), (x1 + 2, rim + 4), (x1 + 2, rim + 5), (x1 + 1, rim + 6)):
        pl.put(x, y, M('glass', 5.0, 0.5))


def cappuccino(v):
    """A cappuccino in a cream cup on its saucer, at the right of the counter."""
    pl = v.base
    cx = 57
    y_s = COUNTER_Y - 1
    ck.saucer_side(pl, cx, y_s - 1, 11)
    top = y_s - 7
    for y in range(top, y_s - 1):
        t = y - top
        half = 4 if t < 4 else 3
        for x in range(cx - half, cx + half + 1):
            lit = x < cx - 1
            pl.put(x, y, M('ceramic', (7.4 if lit else 5.8 if x < cx + 2 else 4.2) - t * 0.2, 0.7))
    for x in range(cx - 3, cx + 4):
        pl.put(x, top, M('milk', 7.8 if x < cx + 1 else 6.6, 0.5))
    pl.put(cx - 4, top, M('ceramic', 8.2, 0.8))
    pl.put(cx + 4, top, M('ceramic', 5.0, 0.6))
    for (x, y) in ((cx + 5, top + 1), (cx + 6, top + 2), (cx + 6, top + 3), (cx + 5, top + 4)):
        pl.put(x, y, M('ceramic', 4.8, 0.5))
    return cx, top - 1


def bean_jar(v):
    """A glass jar of beans with a cork lid, on the counter under the window."""
    pl = v.base
    x0, x1, y0, y1 = 2, 9, 48, COUNTER_Y - 1
    for x in range(x0 + 1, x1):
        pl.put(x, y0, M('pastry', 6.0, 0.8))
        pl.put(x, y0 + 1, M('pastry', 4.0, 0.6))
    for y in range(y0 + 2, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y == y1:
                pl.put(x, y, M('glass', 6.0 if x == x0 else 3.6, 0.8))
            elif y >= y0 + 4:
                b = ck.noise(x, y, 23)
                pl.put(x, y, M('coffee', 6.8 if b < 0.3 else 4.6 if b < 0.7 else 2.4, 0.7))
            else:
                pl.put(x, y, M('glass', 2.0, 0.4))
    pl.put(x0 + 1, y0 + 3, M('glass', 7.4, 0.8))
    pl.put(x0 + 1, y0 + 5, M('glass', 6.4, 0.8))


# ---- the art version: what sits where the clock was

def cup_warmer(v):
    """Cups upside down on the cup warmer, a stack of saucers, and a walnut shelf of bean jars above."""
    pl = v.base
    y_top = PANEL_Y[0] - 1
    for cx in (18, 26, 34):
        ck.cup_upturned(pl, cx, y_top)
    for i in range(4):
        y = y_top - i
        for x in range(40, 48):
            edge = x in (40, 47)
            pl.put(x, y, M('ceramic', (7.0 if x < 43 else 5.4) - (1.6 if edge else 0) - (0.8 if i % 2 else 0), 0.7))
    # the shelf
    sy = 9
    for x in range(14, 51):
        pl.put(x, sy, M('walnut', 6.4, 0.8))
        pl.put(x, sy + 1, M('walnut', 3.2, 0.5))
    for x in (17, 47):
        pl.put(x, sy + 2, M('walnut', 2.4, 0.4))
        pl.put(x, sy + 3, M('walnut', 2.0, 0.4))
    # three jars of beans on it
    for (jx, h) in ((20, 6), (27, 5), (34, 6)):
        for y in range(sy - h, sy):
            for x in range(jx, jx + 5):
                if y == sy - h:
                    pl.put(x, y, M('pastry', 5.6, 0.8) if x not in (jx, jx + 4) else None)
                elif x in (jx, jx + 4):
                    pl.put(x, y, M('glass', 5.6 if x == jx else 3.4, 0.7))
                elif y >= sy - h + 2:
                    b = ck.noise(x, y, 29 + jx)
                    pl.put(x, y, M('coffee', 6.6 if b < 0.3 else 4.4 if b < 0.7 else 2.4, 0.7))
                else:
                    pl.put(x, y, M('glass', 2.2, 0.4))
    # and a little plant trailing over the edge
    for (x, y) in ((42, 7), (43, 8), (44, 8), (42, 8)):
        pl.put(x, y, M('pastry', 3.6, 0.6))
    for (x, y, s) in ((41, 5, 5.0), (42, 4, 6.0), (43, 5, 4.6), (44, 4, 5.4), (45, 5, 4.0), (43, 3, 6.4),
                      (41, 6, 4.0), (45, 6, 3.6), (46, 10, 4.0), (46, 11, 5.0), (45, 12, 4.2), (46, 13, 3.6),
                      (41, 10, 4.4), (41, 11, 3.6)):
        pl.put(x, y, M('leaf', s, 0.8))


# ---- the shot

STREAM_DARK = ['#5A2B15', '#7A3E1C']
STREAM_MID = ['#AA6028', '#D8984C']
STREAM_BLONDE = ['#D28E46', '#F2C882']
COFFEE = ck.RAMPS['coffee']
CREMA = ck.RAMPS['crema']


def level_at(k):
    """Rows of coffee in the glass in frame k."""
    if k < 3:
        return 0.0 if k < 2 else 0.6
    if k <= 13:
        return 1.0 + 5.6 * (k - 3) / 10
    return 6.6


def shot_frames():
    ix0, ix1, iy0, iy1 = INNER
    out = []
    for k in range(N):
        d = {}
        lv = level_at(k)
        rows = int(math.floor(lv + 0.0001))
        surface = iy1 - rows + 1
        settled = k >= 14
        for r in range(rows):
            y = iy1 - r
            depth = rows - 1 - r
            for x in range(ix0, ix1 + 1):
                edge = x in (ix0, ix1)
                if depth == 0 and rows >= 2:
                    if settled:
                        c = CREMA[9] if x < 30 else CREMA[8]
                    else:
                        c = CREMA[9] if (x + k) % 3 == 0 else CREMA[7]
                elif depth == 1 and rows >= 3:
                    c = CREMA[6] if not edge else CREMA[5]
                elif depth == 0:
                    c = CREMA[5]
                else:
                    c = COFFEE[7] if edge else COFFEE[3] if x < 30 else COFFEE[2]
                d[(x, y)] = c
        if 0 < lv < 1:
            for x in range(29, 34):
                d[(x, iy1)] = CREMA[3]
        if 1 <= k <= 14:
            pal = STREAM_DARK if k <= 4 else STREAM_MID if k <= 11 else STREAM_BLONDE
            bottom = surface - 1 if rows else iy1
            if k == 1:
                bottom = STREAM_TOP + 3
            for x in SPOUTS:
                for y in range(STREAM_TOP, bottom + 1):
                    if k == 14 and y > STREAM_TOP + 1 and (y + x) % 3:
                        continue
                    if k == 13 and y % 4 == 0:
                        continue
                    stripe = (y - 2 * k + (1 if x == SPOUTS[1] else 0)) % 3 == 0
                    d[(x, y)] = pal[1] if stripe else pal[0]
            if rows and k <= 13:
                for x in SPOUTS:
                    d[(x, surface)] = CREMA[9]
        out.append(d)
    return out


def paint(v):
    ck.window(v, 1, 3, 10, 21, rows=(12,))
    ck.wall_plant(v, 59, 16)
    ck.tiles(v, 0, 26, 63, COUNTER_Y - 1)
    ck.counter(v, COUNTER_Y)
    bean_jar(v)
    machine(v)
    glass_cup(v)
    steam_at = cappuccino(v)
    if v.art:
        cup_warmer(v)
    v.lights.append(GLOW)
    v.tints.append((SUN, SUNLIGHT))
    shot = shot_frames()
    v.anim('shot', shot)
    st = ck.steam(N, steam_at[0], steam_at[1], 24, strands=((-1, 0.0, 1.0), (2, 0.4, 0.55)), lean=0.04)
    v.anim('steam', st)
    busy = {p for f in shot + st for p in f}
    dust = ck.motes(N, (6, 26, 26, 52), lambda x, y: 2 * SUN(x, y, 0), busy, count=8)
    v.anim('motes', dust)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
