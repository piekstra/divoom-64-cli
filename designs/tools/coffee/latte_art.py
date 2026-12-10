"""latte-art: a latte on a walnut table, seen from above. A steel pitcher
comes in from the right and pours: a white blob of milk grows in the crema,
then the pitcher pulls through it and the blob becomes a heart; the pitcher
lifts away and the heart holds before the loop begins again. A spoon rests
on the saucer, a croissant waits on a napkin in a patch of morning sun, and
a tealight flickers in its glass at the corner. The art version adds an open
book, a sugar bowl, a bud vase and a few beans where the clock was.

Its pitcher, pour and spoon are its own rather than latte_kit's, on purpose.
This is the café series' table scene: the drink is about 19 px across among
the other things on the table, and everything is drawn pixel by pixel at that
scale with coffee_kit alone. The latte-art close-ups (latte_kit) fill the
picture with one cup about 29 px across, drawn from distance fields, with a
larger pitcher and a loop that settles back to plain crema. Putting this
design on latte_kit would change how it looks."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'latte-art'
N = 20
META = {"title": "Latte Art", "category": "everyday",
        "description": "A heart of steamed milk is poured into a latte on a sunny café table. "
                       "#coffee #latteart #pixelart"}

CX, CY = 30.0, 45.0          # the cup's centre
R_SAUCER = 16.4
R_CUP = 11.5                 # outside of the rim
R_LATTE = 9.3                # the drink's surface
SEAMS = (4, 17, 26, 35, 44, 53, 62)   # plank joints: one clear of the clock, one between it and the date

# Sunlight through a window off to the left, laid on the table in four panes.
PATCH = (-2, 29, 19, 66, 8, 47)       # x0, y0, x1, y1, the muntins' x and y
SUNLIGHT = '#3A2810'


def sun_patch(x, y, k=0):
    x0, y0, x1, y1, bx, by = PATCH
    if not (x0 <= x <= x1 and y0 <= y <= y1) or x == bx or y == by:
        return 0.0
    return 1.0


CANDLE = (56, 56)
FLICKER = ck.candle_flicker(N)
CANDLE_LIGHT = ck.glow(CANDLE[0], CANDLE[1], 15, 2.4, FLICKER)


def table(v):
    """Walnut planks running across, each its own tone with a few long grain lines; dark joints."""
    pl = v.back
    for y in range(64):
        plank = sum(1 for s in SEAMS if s <= y)
        tone = 3.0 + (ck.noise(plank, 0, 61) - 0.5) * 0.7
        for x in range(64):
            if y in SEAMS:
                pl.put(x, y, M('walnut', 1.0, 0.4))
                continue
            pl.put(x, y, M('walnut', tone, 0.8))
        if y in SEAMS:
            continue
        # grain: a few long streaks along the plank, kept out of the clock's rows
        for i in range(3):
            if ck.noise(y, i, 63 + plank) > 0.42:
                continue
            gx = int(ck.noise(y, i, 64) * 70) - 6
            ln = 5 + int(ck.noise(y, i, 65) * 10)
            for x in range(gx, gx + ln):
                if 0 <= x < 64 and not (ck.CALM[0] - 1 <= x <= ck.CALM[2] + 1 and 5 <= y <= 24):
                    pl.put(x, y, M('walnut', tone + (0.8 if i % 2 else -0.7), 0.8))


def facing(x, y):
    """How much a round thing's edge at (x, y) faces the light, up and to the left: -1..1."""
    return -math.cos(math.atan2(y - CY, x - CX) + math.pi / 4)


def saucer_and_cup(v):
    pl = v.base
    # the saucer's shadow on the table, down and to the right
    for y in range(int(CY - R_SAUCER) - 1, int(CY + R_SAUCER) + 4):
        for x in range(int(CX - R_SAUCER) - 1, int(CX + R_SAUCER) + 4):
            if math.hypot(x - CX, y - CY) > R_SAUCER + 0.3 and math.hypot(x - CX - 1.5, y - CY - 1.8) <= R_SAUCER + 0.3:
                p = v.back.get(x, y)
                if p:
                    v.back.put(x, y, M('walnut', p[2] - 1.5, p[3]))
    for y in range(int(CY - R_SAUCER) - 1, int(CY + R_SAUCER) + 2):
        for x in range(int(CX - R_SAUCER) - 1, int(CX + R_SAUCER) + 2):
            d = math.hypot(x - CX, y - CY)
            if d > R_SAUCER + 0.3:
                continue
            f = facing(x, y)
            st = 6.6 + 1.2 * f if d > R_SAUCER - 1.0 else 6.0 - 0.4 * f
            pl.put(x, y, M('ceramic', st, 0.7))
    # the cup's shadow on the saucer
    for y in range(int(CY - R_CUP), int(CY + R_CUP) + 4):
        for x in range(int(CX - R_CUP), int(CX + R_CUP) + 4):
            if math.hypot(x - CX, y - CY) > R_CUP + 0.3 and math.hypot(x - CX - 1.3, y - CY - 1.5) <= R_CUP + 0.3:
                p = pl.get(x, y)
                if p and p[1] == 'ceramic':
                    pl.put(x, y, M('ceramic', p[2] - 1.8, p[3]))
    # the handle at four o'clock, resting on the saucer
    hx, hy = CX + R_CUP + 1.2, CY + 3.0
    for y in range(int(hy) - 3, int(hy) + 4):
        for x in range(int(hx) - 3, int(hx) + 4):
            e = math.hypot((x - hx) / 2.5, (y - hy) / 2.1)
            if 0.5 <= e <= 1.05 and math.hypot(x - CX, y - CY) > R_CUP - 0.2:
                pl.put(x, y, M('ceramic', 7.6 if y < hy else 5.0, 0.7))
    # the cup: a thick rim, bright toward the light, and its inner wall
    for y in range(int(CY - R_CUP) - 1, int(CY + R_CUP) + 2):
        for x in range(int(CX - R_CUP) - 1, int(CX + R_CUP) + 2):
            d = math.hypot(x - CX, y - CY)
            if d > R_CUP + 0.3 or d <= R_LATTE + 0.3:
                continue
            f = facing(x, y)
            if d > R_CUP - 0.9:
                st = 7.0 + 1.4 * f
            elif d > R_LATTE + 1.1:
                st = 8.6 + 0.6 * f
            else:
                st = 6.4 - 2.2 * f          # the inner wall: shaded on the side toward the light
            pl.put(x, y, M('ceramic', st, 0.7))


def spoon(v):
    """A teaspoon on the saucer at about seven o'clock, its handle out over the rim."""
    pl = v.base
    for i in range(9):
        x = int(round(CX - 8 - i * 0.8))
        y = int(round(CY + 8 + i * 0.75))
        pl.put(x, y, M('chrome', 7.4 if i % 3 == 0 else 6.2, 0.8))
        pl.put(x + 1, y + 1, M('chrome', 2.6, 0.4))
    bx, by = CX - 7, CY + 7
    for (dx, dy, s) in ((0, 0, 7.4), (1, 0, 6.0), (0, -1, 6.4), (1, -1, 5.0), (2, -1, 3.6), (-1, 0, 5.4),
                        (0, 1, 4.6), (1, 1, 3.4), (1, -2, 4.2), (2, 0, 3.0)):
        pl.put(int(bx + dx), int(by + dy), M('chrome', s, 0.7))


def napkin(v, x0, y0, x1, y1):
    pl = v.base
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = y == y1 or x == x1
            pl.put(x, y, M('linen', 4.6 if edge else 6.0 if (x + y) % 6 else 5.4, 0.8))


def croissant(v, cx, cy):
    """A croissant from above: a fat crescent, horns down, in rolled segments browner at
    their edges and glazed where the light catches them."""
    pl = v.base
    pts = {}
    for y in range(int(cy) - 7, int(cy) + 6):
        for x in range(int(cx) - 9, int(cx) + 10):
            u, w = (x - cx) / 8.6, (y - cy) / 5.6
            outer = u * u + w * w <= 1.0
            inner = ((x - cx) / 5.0) ** 2 + ((y - cy - 4.2) / 3.4) ** 2 <= 1.0
            if outer and not inner:
                pts[(x, y)] = math.atan2(y - cy - 2.0, x - cx)
    for (x, y), a in pts.items():
        seg = (a + math.pi) / (2 * math.pi) * 9.0
        ridge = seg - math.floor(seg) < 0.24
        edge = any((x + dx, y + dy) not in pts for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)))
        lit = (x - cx) * -0.5 + (y - cy) * -0.7
        st = 5.6 + 0.25 * lit - (1.6 if ridge else 0.0) - (0.8 if edge else 0.0)
        pl.put(x, y, M('pastry', st, 0.8))


def tealight(v):
    """A tealight in a little glass, from above: the glass, its tin, the wax pool."""
    pl = v.base
    cx, cy = CANDLE
    for y in range(cy - 5, cy + 6):
        for x in range(cx - 5, cx + 6):
            d = math.hypot(x - cx, y - cy)
            if d > 4.7:
                continue
            if d > 3.8:
                pl.put(x, y, M('glass', 6.2 if (x < cx and y < cy) else 4.0, 0.8))
            elif d > 2.9:
                pl.put(x, y, M('chrome', 4.2, 0.6))
            else:
                pl.put(x, y, M('wax', 5.0, 0.7))
    v.lights.append(CANDLE_LIGHT)


def flame_frames():
    cx, cy = CANDLE
    out = []
    for k in range(N):
        f = FLICKER(k)
        d = {(cx, cy): '#FFF8DC', (cx, cy - 1): '#FFDC80', (cx - 1, cy): '#FFB850', (cx + 1, cy): '#FFB850',
             (cx, cy + 1): '#F09838'}
        if f > 0.92:
            d[(cx, cy - 2)] = '#E88A2C'
        if f < 0.82:
            d[(cx + 1, cy)] = '#D07830'
        out.append(d)
    return out


# ---- the pour

CREMA = ck.RAMPS['crema']
MILK = ck.RAMPS['milk']
P0 = (CX + 0.2, CY - 1.0)       # where the milk goes in


def latte_base(x, y):
    """The drink before any art: crema brown, darker at the rim, a paler ring just inside."""
    d = math.hypot(x - CX, y - CY)
    if d > R_LATTE - 0.9:
        return CREMA[3]
    if d > R_LATTE - 2.0:
        return CREMA[5]
    return CREMA[4]


def shape_val(x, y, k):
    """< 0 inside the milk in frame k: a growing round blob, then a heart pulled from it."""
    if k <= 7:
        t = k / 7
        r = 1.4 + 5.0 * t ** 0.8
        cy = P0[1] + 1.4 * t
        wob = 0.3 * math.sin(k * 2.1 + math.atan2(y - cy, x - P0[0]) * 3)
        return math.hypot(x - P0[0], y - cy) - (r + wob)
    # the pull-through: the round blob's outline blends into the heart's
    a = min(1.0, (k - 7) / 3)
    cx, cy = CX + 0.2, P0[1] + 1.4
    blob = math.hypot(x - P0[0], y - cy) - 6.4
    return (1 - a) * blob + a * heart_dist(x, y, cx, cy)


def heart_dist(x, y, cx, cy):
    """Roughly the distance outside a heart (negative inside): two round lobes, a point below."""
    lr, lx, ly = 3.8, 3.2, cy - 1.6
    lobes = min(math.hypot(x - cx + lx, y - ly), math.hypot(x - cx - lx, y - ly)) - lr
    tip_y = cy + 7.1
    if ly <= y <= tip_y:
        half = 6.0 * (tip_y - y) / (tip_y - ly)
        tri = (abs(x - cx) - half) * 0.8
    else:
        tri = 9.0
    return min(lobes, tri)


def spout_at(k):
    """Where the pitcher's spout is in frame k (None: lifted away)."""
    if k <= 7:
        return (P0[0] + 1.0, P0[1] - 1.0 + (1 if k % 2 else 0) * 0.6)
    if k <= 10:
        t = (k - 7) / 3
        return (P0[0] + 0.6, P0[1] - 3.0 + 12.0 * t)
    return None


def pitcher(d, sx, sy):
    """A steel pitcher from above, tipped toward its spout at (sx, sy): its body beyond the
    rim in shade, a dark edge, the rim bright toward the light, the foam inside, the
    spout's lip, the handle."""
    bx, by = sx + 9.0, sy - 5.0
    rx, ry = 6.0, 5.4
    body = (bx + 1.8, by - 1.4)
    pts = {}
    for y in range(int(by - ry) - 3, int(by + ry) + 3):
        for x in range(int(bx - rx) - 2, int(bx + rx) + 4):
            e = math.hypot((x - bx) / rx, (y - by) / ry)
            eb = math.hypot((x - body[0]) / rx, (y - body[1]) / ry)
            lit = -(x - bx) * 0.7 - (y - by) * 0.7
            if e <= 1.0:
                if e > 0.86:
                    pts[(x, y)] = '#F4F0E8' if lit > 1.0 else '#9A948C' if lit > -2.5 else '#6A6662'
                elif e > 0.68:
                    pts[(x, y)] = '#8A847E' if lit > 0 else '#C4BEB4'      # the inside wall
                else:
                    pts[(x, y)] = '#EDE4D4' if lit > 0 else '#DCCFBC'      # the foam
            elif eb <= 1.0:
                pts[(x, y)] = '#4A4644' if eb > 0.82 else '#6A6662'
    d.update(pts)
    # the spout: a lip running from the rim down to the tip
    for i in range(5):
        t = i / 4
        x = int(round(bx - rx * 0.75 + t * (sx - bx + rx * 0.75)))
        y = int(round(by + ry * 0.6 + t * (sy - by - ry * 0.6)))
        d[(x, y)] = '#FFFCF4' if i < 4 else '#F2EADC'
        d[(x + 1, y)] = '#8A847E'
    # the handle: a loop on the far side
    hx, hy = int(bx + rx + 2), int(by - 1)
    for (dx, dy, c) in ((-1, -2, '#B8B2AA'), (0, -3, '#D6D0C6'), (1, -3, '#D6D0C6'), (2, -2, '#B8B2AA'),
                        (3, -1, '#9A948C'), (3, 0, '#8A847C'), (3, 1, '#7A746C'), (2, 2, '#6A6662'),
                        (1, 2, '#6A6662')):
        d[(hx + dx, hy + dy)] = c


def pour_frames():
    out = []
    for k in range(N):
        d = {}
        for y in range(int(CY - R_LATTE) - 1, int(CY + R_LATTE) + 2):
            for x in range(int(CX - R_LATTE) - 1, int(CX + R_LATTE) + 2):
                if math.hypot(x - CX, y - CY) > R_LATTE + 0.3:
                    continue
                c = latte_base(x, y)
                if k > 0:
                    s = shape_val(x, y, k)
                    if s < -0.4:
                        c = MILK[9] if (x - CX) + (y - CY) < 2 else MILK[8]
                    elif s < 0.5:
                        c = MILK[6]
                d[(x, y)] = c
        sp = spout_at(k)
        if sp:
            pitcher(d, sp[0], sp[1])
        out.append(d)
    return out


# ---- the art version: things on the table where the clock was

def bud_vase(v, cx, cy):
    """A small glass bud vase from above with a sprig of rosemary-green leaves and one cream flower."""
    pl = v.base
    for y in range(cy - 3, cy + 4):
        for x in range(cx - 3, cx + 4):
            d = math.hypot(x - cx, y - cy)
            if 2.0 < d <= 3.3:
                pl.put(x, y, M('glass', 6.0 if (x < cx and y < cy) else 3.8, 0.8))
            elif d <= 2.0:
                pl.put(x, y, M('glass', 2.4, 0.5))
    for (dx, dy, s) in ((-4, -2, 5.0), (-5, -3, 6.0), (-3, -4, 5.4), (3, -3, 4.6), (4, -4, 5.6), (2, 3, 4.4),
                        (-2, 4, 5.0), (-3, 5, 4.0), (5, -2, 4.0), (-6, -3, 4.4)):
        pl.put(cx + dx, cy + dy, M('leaf', s, 0.8))
    for (dx, dy, s) in ((0, 0, 8.4), (-1, 0, 7.2), (1, 0, 7.0), (0, -1, 7.8), (0, 1, 6.4), (-1, -1, 6.8),
                        (1, 1, 5.6), (1, -1, 6.6), (-1, 1, 6.0)):
        pl.put(cx + dx, cy + dy, M('ceramic', s, 0.8))
    pl.put(cx, cy, M('crema', 8.0, 0.6))


def sugar_bowl(v, cx, cy):
    """A little bowl of sugar cubes from above."""
    pl = v.base
    for y in range(cy - 5, cy + 6):
        for x in range(cx - 5, cx + 6):
            d = math.hypot(x - cx, y - cy)
            if d > 4.6:
                continue
            f = -math.cos(math.atan2(y - cy, x - cx) + math.pi / 4)
            if d > 3.5:
                pl.put(x, y, M('ceramic', 6.4 + 1.4 * f, 0.7))
            else:
                pl.put(x, y, M('ceramic', 3.0 - 1.0 * f, 0.6))
    for (x, y) in ((cx - 2, cy - 2), (cx + 1, cy - 1), (cx - 2, cy + 1), (cx + 1, cy + 2)):
        pl.put(x, y, M('milk', 9.0, 0.8))
        pl.put(x + 1, y, M('milk', 7.4, 0.8))
        pl.put(x, y + 1, M('milk', 7.0, 0.8))
        pl.put(x + 1, y + 1, M('milk', 5.6, 0.8))


def book(v, x0, y0):
    """An open paperback from above, face up: two cream pages of grey lines, a shadow in the gutter."""
    pl = v.base
    w, h = 10, 14
    for side in (0, 1):
        for y in range(y0, y0 + h):
            for x in range(x0 + side * w, x0 + side * w + w):
                lx = x - x0 - side * w
                gutter = (side == 0 and lx == w - 1) or (side == 1 and lx == 0)
                if y in (y0, y0 + h - 1) or (side == 0 and lx == 0) or (side == 1 and lx == w - 1):
                    st = 5.2
                elif gutter:
                    st = 4.6
                elif 2 <= lx <= w - 3 and (y - y0) % 2 == 0 and 2 <= y - y0 <= h - 3 and \
                        not (y - y0 == h - 3 and lx > w - 5):
                    st = 5.0
                else:
                    st = 7.6 if side == 0 else 7.0
                pl.put(x, y, M('linen', st, 0.8))
    # the cover peeking out at the bottom edge
    for x in range(x0 - 1, x0 + 2 * w + 1):
        pl.put(x, y0 + h, M('ube', 3.4, 0.6))


def paint(v):
    table(v)
    v.tints.append((sun_patch, SUNLIGHT))
    saucer_and_cup(v)
    spoon(v)
    napkin(v, 0, 30, 13, 42)
    croissant(v, 6.5, 36.5)
    tealight(v)
    if v.art:
        book(v, 8, 6)
        bud_vase(v, 46, 11)
        sugar_bowl(v, 36, 18)
        ck.beans(v.base, ((33, 8), (37, 10), (31, 12), (53, 21), (42, 23)))
    v.anim('pour', pour_frames())
    v.anim('flame', flame_frames(), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=150)
