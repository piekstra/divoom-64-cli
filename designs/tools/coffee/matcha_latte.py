"""matcha-latte: an iced matcha latte made on the café counter at sunrise.
A tall glass holds milk and ice; a cream jug tips in from the corner and
pours bright green matcha over it; green plumes sink and marble through the
milk between the ice, then settle into a green layer over white. The jug
lifts away and the glass rests before the loop begins again. A bamboo whisk
stands beside a bowl of matcha powder with its bamboo scoop, in the window's
light. The art version adds a shelf with a matcha tin, a tea bowl and a
trailing plant."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'matcha-latte'
N = 16
META = {"title": "Matcha Latte", "category": "everyday",
        "description": "Bright green matcha is poured over milk and ice and marbles through the glass. "
                       "#matcha #coffee #pixelart"}

COUNTER_Y = 56
GX = 44                      # the glass's centre column
RIM = 31                     # its rim (the back of it; the front is a row lower)
BASE = 55                    # its last row, on the counter
LIQ_BOTTOM = 52
MILK_TOP = 41                # the milk before the pour
FULL_TOP = 37                # the drink once the matcha is in

SUN = ck.sunbeam(origin=(5.5, 12), direction=(0.6, 1.0), width=13, length=52)
SUNLIGHT = '#34240C'

MATCHA = ck.RAMPS['matcha']
MILK = ck.RAMPS['milk']


GLASS = ck.Tumbler(GX, RIM, BASE, 7.4, 6.2)
inside = GLASS.inside


def whisk(v, cx, base_y):
    """A bamboo whisk standing on its handle, tines up: fine pale tines flaring out from a
    bound waist and curling in at the top, the inner tines a darker column, the handle below."""
    pl = v.base
    for y in range(base_y - 6, base_y + 1):
        for x in range(cx - 2, cx + 2):
            st = 6.6 if x == cx - 2 else 5.2 if x < cx + 1 else 3.6
            pl.put(x, y, M('bamboo', st - (1.4 if y == base_y else 0), 0.8))
    for x in range(cx - 2, cx + 2):
        pl.put(x, base_y - 7, M('walnut', 2.0, 0.4))       # the binding thread
    top = base_y - 19
    for y in range(top, base_y - 7):
        t = (y - top) / (base_y - 8 - top)          # 0 at the curled tips, 1 at the waist
        hw = 1.8 + 3.0 * math.sin(math.pi * (0.18 + 0.62 * (1 - t))) if t > 0.06 else 3.4
        if t > 0.8:
            hw = 1.8 + (hw - 1.8) * (1 - t) / 0.2
        xa, xb = int(round(cx - 0.5 - hw)), int(round(cx - 0.5 + hw))
        for x in range(xa, xb + 1):
            tine = (x - xa) % 2 == 0
            inner = abs(x - (cx - 0.5)) <= 1.0 and 0.2 < t < 0.9
            shade = 0.0 if x < cx - 1 else 1.0 if x < cx + 1 else 2.0
            st = (3.2 if inner else 7.2 if tine else 5.4) - shade
            pl.put(x, y, M('bamboo', st, 0.8))
    for x in range(cx - 3, cx + 3, 2):
        pl.put(x, top - 1, M('bamboo', 6.4, 0.8))


def matcha_bowl(v, cx, base_y):
    """A small dark tea bowl heaped with bright green powder, a bamboo scoop across its rim."""
    pl = v.base
    for y in range(base_y - 6, base_y + 1):
        t = (y - (base_y - 6)) / 6
        hw = 7.0 - 2.6 * t ** 1.6
        for x in range(int(round(cx - hw)), int(round(cx + hw)) + 1):
            if y == base_y and abs(x - cx) > 3:
                continue
            lit = x < cx - 2
            st = (4.6 if lit else 3.2 if x < cx + 3 else 2.0) - t * 0.8
            if y == base_y - 6:
                st = 6.0 if x < cx else 4.6
            pl.put(x, y, M('ceramic', st - 1.8, 0.7))
    # speckles in the glaze
    for (x, y) in ((cx - 3, base_y - 3), (cx + 2, base_y - 4), (cx, base_y - 2), (cx + 4, base_y - 2)):
        pl.put(x, y, M('ceramic', 5.4, 0.6))
    # the heap of powder
    for y in range(base_y - 10, base_y - 6):
        t = (y - (base_y - 10)) / 3
        hw = 1.5 + 4.2 * t ** 0.7
        for x in range(int(round(cx - hw)), int(round(cx + hw)) + 1):
            st = 8.6 if x < cx - 1 and y < base_y - 8 else 7.2 if x < cx + 1 else 5.6
            pl.put(x, y, M('matcha', st + (0.6 if y == base_y - 10 else 0), 0.8))
    # the scoop: a slim bamboo slat across the rim, its tip curled down into the powder
    for i in range(12):
        x = cx + 2 + i
        y = base_y - 8 + (i // 4)
        if i < 11:
            pl.put(x, y, M('bamboo', 7.0 if i % 4 else 5.6, 0.8))
            pl.put(x, y + 1, M('bamboo', 3.6, 0.5))
    pl.put(cx + 1, base_y - 8, M('bamboo', 5.6, 0.7))


# ---- the pour

def jug(d, tilt, shift=0):
    """A cream stoneware jug in the corner, tipped `tilt` (0..1) toward its spout at the lower
    left; `shift` moves it right and up, partly off the panel, as it comes and goes."""
    a = math.radians(-12 - 34 * tilt)
    pivot = (59.5 + shift, 26.0 - shift * 0.6)
    # the jug upright, in its own coordinates (x right, y down), spout at the upper left
    def shape(u, w):
        if -5.0 <= u <= 4.5 and -6.0 <= w <= 6.0:
            if w > 5.0 and abs(u + 0.25) > 3.8:
                return None
            if u < -4.0 and w > 4.0:
                return None
            if w == -6.0 or (w < -5.0):
                return 'rim'
            return 'body'
        if -7.5 <= u < -5.0 and -6.5 <= w <= -4.0 and (u + 7.5) * 1.0 >= (w + 6.5) * 1.1 - 0.4:
            return 'spout'
        if 4.5 < u <= 7.5 and -4.0 <= w <= 2.5:
            r = math.hypot(u - 4.5, (w + 0.75) * 0.9)
            if 1.6 <= r <= 3.1:
                return 'handle'
        return None
    ca, sa = math.cos(a), math.sin(a)
    for y in range(8, 34):
        for x in range(44, 64):
            dx, dy = x - pivot[0], y - pivot[1]
            u = dx * ca + dy * sa
            w = -dx * sa + dy * ca
            part = shape(round(u * 2) / 2, round(w * 2) / 2)
            if not part:
                continue
            if part == 'rim':
                c = '#FFF4E0'
            elif part == 'spout':
                c = '#F2E4CC'
            elif part == 'handle':
                c = '#B8A68E'
            else:
                c = '#F2E6D0' if u < -2.0 else '#DCCCB2' if u < 1.5 else '#B4A28A'
            d[(x, y)] = c
    return d


def spout_tip(tilt):
    a = math.radians(-12 - 34 * tilt)
    pivot = (59.5, 26.0)
    u, w = -7.5, -6.5
    return (pivot[0] + u * math.cos(a) - w * math.sin(a), pivot[1] + u * math.sin(a) + w * math.cos(a))


# (tilt, shift) per frame: it comes in at frame 0, pours 1-7, tips back at 8, leaves at 9
TILT = [(0.55, 6), (1.0, 0), (1.0, 0), (1.0, 0), (1.0, 0), (1.0, 0), (1.0, 0), (1.0, 0), (0.85, 0),
        (0.55, 6), None, None, None, None, None, None]


def green_at(x, y, k):
    """How much matcha (0 milk .. 1 matcha) is in the drink at (x, y) in frame k."""
    poured = min(1.0, max(0.0, (k - 1) / 7))
    top = surface(k)
    if k == 0:
        return 0.0
    layer = 1.0 + 4.0 * poured                  # rows of green resting on top
    depth = y - top
    g = 1.0 if depth < layer else 0.0
    if k <= 8:
        # plumes sinking from where the stream goes in, curling as they go
        for (sx, drift, ph, speed) in ((49, -0.55, 0.0, 2.0), (48, -0.15, 1.7, 1.6), (49, -0.9, 3.1, 1.3)):
            head = (k - 1) * speed + 2
            if 0 <= depth <= head:
                px = sx + drift * depth + 1.3 * math.sin(depth * 0.55 + ph)
                if abs(x - px) < 1.0:
                    g = max(g, 0.85 if depth < head - 2 else 0.5)
                elif abs(x - px) < 2.0 and depth < head - 3:
                    g = max(g, 0.4)
        return g
    # settling: the plumes spread into a soft band under the green
    s = (k - 8) / 7
    band = layer + 1 + 3.0 * s
    if depth < layer:
        return 1.0
    if depth < band:
        wav = 0.6 * math.sin(x * 0.9 + depth * 1.3 + k * 0.5) * (1 - s)
        return max(0.0, 0.7 - (depth - layer) / (band - layer) * 0.6 + 0.15 * wav)
    for (sx, drift, ph) in ((49, -0.55, 0.0), (48, -0.15, 1.7), (49, -0.9, 3.1)):
        px = sx + drift * depth + 1.3 * math.sin(depth * 0.55 + ph + s * 2.0) - s * 2.0
        if abs(x - px) < 1.2 * (1 - s) + 0.3 and depth < 14 - 6 * s:
            return 0.3 * (1 - s)
    return 0.0


def surface(k):
    poured = min(1.0, max(0.0, (k - 1) / 7))
    return int(round(MILK_TOP - (MILK_TOP - FULL_TOP) * poured))


ICE = [(39, 38, 5), (44, 43, 5), (40, 47, 4)]   # x, y (top left), size


def liquid_colour(g, x, y):
    if g >= 0.95:
        return MATCHA[8] if x < GX - 2 else MATCHA[7] if x < GX + 3 else MATCHA[6]
    if g >= 0.6:
        return MATCHA[8] if x < GX else MATCHA[7]
    if g >= 0.35:
        return '#B4D47C'
    if g >= 0.15:
        return '#D8E8B4'
    return MILK[8] if x < GX + 3 else MILK[7]


def pour_frames():
    out = []
    for k in range(N):
        d = {}
        top = surface(k)
        for y in range(top, LIQ_BOTTOM + 1):
            for x in inside(y):
                d[(x, y)] = liquid_colour(green_at(x, y, k), x, y)
        # the meniscus: a brighter line where the drink meets the glass
        for x in inside(top):
            d[(x, top)] = MATCHA[10] if green_at(x, top, k) > 0.9 else MILK[9]
        ck.ice(d, ICE, inside)
        if TILT[k] is not None:
            t, shift = TILT[k]
            jug(d, t, shift)
            if shift == 0 and (t >= 0.99 or k == 8):
                tx, ty = spout_tip(t)
                sx = 49
                for y in range(int(round(ty)) + 1, top):
                    if k == 8 and y % 2:
                        continue
                    d[(sx, y)] = MATCHA[8] if y % 3 else MATCHA[9]
        out.append(d)
    return out


# ---- the art version

def tea_shelf(v):
    """A walnut shelf: a matcha tin, two tea bowls stacked, a trailing plant."""
    pl = v.base
    sy = 15
    for x in range(14, 51):
        pl.put(x, sy, M('walnut', 6.4, 0.8))
        pl.put(x, sy + 1, M('walnut', 3.2, 0.5))
    for x in (17, 47):
        pl.put(x, sy + 2, M('walnut', 2.4, 0.4))
        pl.put(x, sy + 3, M('walnut', 2.0, 0.4))
    # the tin: green, a cream band, a lid
    for y in range(sy - 8, sy):
        for x in range(18, 24):
            band = y in (sy - 5, sy - 4)
            lid = y == sy - 8
            st = 6.6 if x == 18 else 5.2 if x < 22 else 3.8
            if lid:
                pl.put(x, y, M('chrome', 6.4 if x < 21 else 4.4, 0.7))
            elif band:
                pl.put(x, y, M('ceramic', st + 1.4, 0.7))
            else:
                pl.put(x, y, M('matcha', st, 0.7))
    # a tea bowl in a warm speckled glaze, a dark foot ring
    rows = [(25, 33), (25, 33), (26, 32), (27, 31)]
    for i, (a, b) in enumerate(rows):
        y = sy - 5 + i
        for x in range(a, b + 1):
            st = (7.0 if x < 28 else 5.6 if x < 31 else 4.2) - i * 0.4
            if i == 0:
                st = 7.6 if x < 30 else 6.4
            pl.put(x, y, M('ceramic', st, 0.7))
    for (x, y) in ((27, sy - 3), (30, sy - 4), (31, sy - 2)):
        pl.put(x, y, M('ceramic', 3.6, 0.6))
    for x in range(28, 31):
        pl.put(x, sy - 1, M('walnut', 3.0, 0.5))
    # the plant
    for (x, y) in ((38, sy - 1), (39, sy - 1), (40, sy - 1), (41, sy - 1), (38, sy - 2), (39, sy - 2), (40, sy - 2),
                   (41, sy - 2), (38, sy - 3), (41, sy - 3), (39, sy - 3), (40, sy - 3)):
        pl.put(x, y, M('pastry', 5.0 if x < 40 else 3.6, 0.7))
    for (x, y, s) in ((37, sy - 5, 5.0), (38, sy - 6, 6.0), (39, sy - 5, 4.6), (40, sy - 7, 6.4), (41, sy - 6, 5.2),
                      (42, sy - 5, 4.4), (36, sy - 4, 4.0), (43, sy - 4, 3.6), (39, sy - 8, 5.6), (42, sy - 7, 4.8)):
        pl.put(x, y, M('leaf', s, 0.8))
    for (vx, n) in ((36, 6), (43, 8), (44, 4)):
        for j in range(n):
            x = vx + (1 if j % 4 == 1 else 0) - (1 if j % 4 == 3 else 0)
            pl.put(x, sy + 1 + j, M('leaf', 5.2 if j % 2 else 3.8, 0.8))


def paint(v):
    ck.window(v, 1, 3, 10, 21, rows=(12,))
    ck.tiles(v, 0, 26, 63, COUNTER_Y - 1)
    ck.counter(v, COUNTER_Y)
    whisk(v, 8, COUNTER_Y - 1)
    matcha_bowl(v, 21, COUNTER_Y - 1)
    GLASS.draw(v, COUNTER_Y)
    if v.art:
        tea_shelf(v)
    v.tints.append((SUN, SUNLIGHT))
    pour = pour_frames()
    v.anim('pour', pour)
    busy = {p for f in pour for p in f}
    dust = ck.motes(N, (8, 26, 34, 48), lambda x, y: 2 * SUN(x, y, 0), busy, count=7, seed=9)
    v.anim('motes', dust)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=160)
