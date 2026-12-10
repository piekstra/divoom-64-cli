"""ube-latte: an iced ube latte on the café counter in the morning. Deep
purple ube syrup winds up through the milk in two ribbons that turn slowly
around the glass, under a thick cap of lavender cold foam dusted with ube; a
paper straw leans out of it, and a bead of condensation runs down the glass.
Beside it, a purple yam cut in half and a slice of ube roll cake on a plate.
A little plant on the windowsill shades the sunbeam, and its leaves' shadows
sway on the tiles; a small print of purple hills hangs in the corner. The
art version strings warm lights across the wall."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_kit as ck  # noqa: E402
from coffee_kit import M  # noqa: E402

SLUG = 'ube-latte'
N = 16
META = {"title": "Ube Latte", "category": "everyday",
        "description": "Purple ube swirls through an iced latte under lavender cold foam, beside a slice "
                       "of ube roll cake. #ube #coffee #pixelart"}

COUNTER_Y = 56
GX, RIM, BASE = 31, 30, 55
GLASS = ck.Tumbler(GX, RIM, BASE, 7.2, 6.4)
inside = GLASS.inside
FOAM_TOP, FOAM_BOT = 32, 37
SYRUP_TOP = 50
LIQ_BOTTOM = 52

UBE = ck.RAMPS['ube']
MILK = ck.RAMPS['milk']

SUN_ORIGIN, SUN_DIR = (5.5, 12), (0.62, 1.0)
SUN = ck.sunbeam(origin=SUN_ORIGIN, direction=SUN_DIR, width=13, length=50)
SUNLIGHT = '#34240C'

# Shadows of the sill plant's leaves, laid on the tiles in the sunbeam: x, y, half-width, half-height, sway.
LEAVES = [(13, 29, 2.2, 1.1, 0.9), (17, 31, 1.8, 1.0, 1.2), (12, 33, 1.6, 0.9, 0.7), (19, 35, 2.0, 1.0, 1.0),
          (15, 37, 1.6, 0.9, 0.8)]


def dappled(x, y, k):
    """The sunbeam less the swaying leaf shadows."""
    s = SUN(x, y, k)
    if s <= 0:
        return 0.0
    kk = 0 if k is None else k
    for i, (lx, ly, rx, ry, amp) in enumerate(LEAVES):
        dx = amp * math.sin(2 * math.pi * (kk / N + i * 0.21))
        if ((x - lx - dx) / rx) ** 2 + ((y - ly) / ry) ** 2 <= 1.0:
            return s * 0.15
    return s


def sill_plant(v):
    """A small plant in a pot on the windowsill, dark against the dawn."""
    pl = v.base
    for (x, y) in ((4, 19), (5, 19), (6, 19), (7, 19), (4, 20), (5, 20), (6, 20), (7, 20), (3, 18), (4, 18),
                   (5, 18), (6, 18), (7, 18), (8, 18)):
        pl.put(x, y, ck.C('#3A2420' if x < 6 else '#2A1A18'))
    for (x, y) in ((5, 17), (6, 16), (4, 16), (7, 15), (3, 15), (6, 14), (8, 16), (2, 16), (5, 15), (8, 14),
                   (4, 13), (6, 15), (5, 14), (7, 16), (3, 14), (9, 15)):
        pl.put(x, y, ck.C('#1E2A1E' if (x + y) % 3 else '#2A3A26'))


def yam(v, x0, y1):
    """A purple yam cut in half on the counter: the far half shows its rough brown skin,
    the near half its cut face, violet with a paler heart and a rim of skin."""
    pl = v.base
    for y in range(y1 - 6, y1 + 1):
        for x in range(x0, x0 + 11):
            e = ((x - (x0 + 5)) / 5.6) ** 2 + ((y - (y1 - 3)) / 3.4) ** 2
            if e <= 1.0:
                lit = (x - x0 - 5) * -0.3 + (y - y1 + 3) * -0.6
                st = 4.2 + 0.9 * lit - (1.2 if (x * 5 + y * 3) % 11 == 0 else 0)
                pl.put(x, y, M('pastry', st - 1.0, 0.7))
    cx, cy = x0 + 11.5, y1 - 3.2
    for y in range(y1 - 8, y1 + 1):
        for x in range(x0 + 5, x0 + 19):
            e = ((x - cx) / 5.4) ** 2 + ((y - cy) / 3.9) ** 2
            if e > 1.0:
                continue
            if e > 0.74:
                pl.put(x, y, M('pastry', (3.6 if x < cx else 2.4) - 0.6, 0.7))
            elif e > 0.3:
                pl.put(x, y, M('ube', 6.4 if x < cx else 5.4, 0.7))
            else:
                pl.put(x, y, M('ube', 8.0 if x < cx else 7.2, 0.7))


def roll_cake(v, cx, base_y):
    """A slice of ube roll cake standing on a small plate, its cut face toward us: purple
    sponge rolled around cream, the spiral showing."""
    pl = v.base
    # the plate
    for x in range(cx - 8, cx + 9):
        edge = abs(x - cx) == 8
        pl.put(x, base_y, M('ceramic', 7.0 if x < cx and not edge else 5.4 if not edge else 4.4, 0.7))
    for x in range(cx - 5, cx + 6):
        pl.put(x, base_y + 1 if base_y + 1 < COUNTER_Y else base_y, M('ceramic', 3.4, 0.5))
    r = 6.6
    ccx, ccy = cx + 0.3, base_y - r - 0.3
    disc = []
    for y in range(int(ccy - r) - 1, base_y):
        for x in range(int(ccx - r) - 1, int(ccx + r) + 2):
            d = math.hypot(x - ccx, y - ccy)
            if d <= r + 0.2:
                disc.append((x, y, d))
                outer = d > r - 0.9
                pl.put(x, y, M('ube', (3.2 if x > ccx else 4.4) if outer else (6.4 if x < ccx else 5.4), 0.7))
    # the cream: an Archimedean spiral out from the middle
    th = 0.0
    while th < 6 * math.pi:
        rr = 0.4 + 2.3 * th / (2 * math.pi)
        if rr > r - 1.1:
            break
        x = int(round(ccx + rr * math.cos(th)))
        y = int(round(ccy + rr * math.sin(th)))
        pl.put(x, y, M('milk', 8.8 if x < ccx else 7.8, 0.7))
        th += 0.04


def straw(v):
    """A paper straw leaning out of the foam to the right: cream with purple stripes."""
    pl = v.base
    pts = []
    for i in range(7):
        x = GX + 4 + int(round(i * 0.75))
        y = FOAM_TOP - 1 - i
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        stripe = i % 3 == 1
        pl.put(x, y, M('ube', 6.0, 0.7) if stripe else M('ceramic', 8.0, 0.8))
        pl.put(x + 1, y, M('ube', 4.0, 0.5) if stripe else M('ceramic', 5.6, 0.6))


# ---- the drink

def ribbon_strength(x, y, k):
    """How much ube is in the milk at (x, y), frame k: two ribbons wound around the glass,
    turning once a loop; their backs show paler through the milk. 0..1."""
    xs = list(inside(y))
    xa, xb = xs[0], xs[-1]
    w = (xb - xa) / 2
    cx = (xa + xb) / 2
    best = 0.0
    for ph in (0.0, 0.5):
        ang = 2 * math.pi * ((y - FOAM_BOT) / 11.0 + k / N + ph)
        rx = cx + w * 0.92 * math.sin(ang)
        front = math.cos(ang) > 0
        width = 1.2 + 0.9 * abs(math.cos(ang))
        if abs(x - rx) <= width:
            best = max(best, 1.0 if front else 0.45)
    # the syrup rises into the milk at the bottom
    if y >= SYRUP_TOP - 3:
        best = max(best, 0.3 + 0.7 * (y - (SYRUP_TOP - 3)) / 3)
    return min(1.0, best)


def drink_frames():
    out = []
    for k in range(N):
        d = {}
        # cold foam: a lavender cap, paler at the top, dusted with ube
        for y in range(FOAM_TOP, FOAM_BOT + 1):
            for x in inside(y):
                t = (y - FOAM_TOP) / (FOAM_BOT - FOAM_TOP)
                c = '#F2E6F2' if t < 0.25 else '#E2CDE6' if t < 0.7 else '#CDB0D8'
                if x > GX + 3:
                    c = ck.mix(c, '#8A6A98', 0.2)
                d[(x, y)] = c
        for (x, y) in ((GX - 3, FOAM_TOP), (GX + 1, FOAM_TOP), (GX - 1, FOAM_TOP + 1), (GX + 3, FOAM_TOP + 1),
                       (GX - 5, FOAM_TOP + 1)):
            d[(x, y)] = UBE[6]
        for y in range(FOAM_BOT + 1, LIQ_BOTTOM + 1):
            for x in inside(y):
                g = ribbon_strength(x, y, k)
                right = x > GX + 2
                if y >= SYRUP_TOP:
                    c = UBE[4] if not right else UBE[3]
                elif g >= 0.95:
                    c = UBE[6] if not right else UBE[5]
                elif g >= 0.6:
                    c = UBE[7]
                elif g >= 0.4:
                    c = UBE[8] if not right else '#A27CBA'
                elif g >= 0.25:
                    c = '#D2B8DE'
                else:
                    c = '#EEE2F2' if not right else '#DCCAE4'
                d[(x, y)] = c
        ck.ice(d, ((GX - 5, 38, 5), (GX + 1, 42, 5), (GX - 4, 45, 4)), inside)
        out.append(d)
    return out


def drip_frames():
    """A bead of condensation running down the right of the glass and gathering again."""
    out = []
    x = GLASS.edges(40)[1] + 1
    for k in range(N):
        d = {}
        y = 38 + int(k * 1.0)
        if k < 13:
            d[(x, y)] = '#DCE4E4'
            if k > 2:
                d[(x, y - 1)] = '#7A8A8E'
        out.append(d)
    return out


# ---- the art version: a string of warm lights across the wall

def string_lights():
    """Warm bulbs on a sagging string; each breathes softly, out of step with the others."""
    out = []
    pts = []
    for x in range(12, 56):
        t = (x - 12) / 43
        y = 5 + 7.5 * math.sin(math.pi * t) ** 1.2
        pts.append((x, int(round(y))))
    bulbs = [p for i, p in enumerate(pts) if i % 7 == 3]
    for k in range(N):
        d = {}
        for (x, y) in pts:
            d[(x, y)] = '#3A2A24'
        for i, (x, y) in enumerate(bulbs):
            b = 0.5 + 0.5 * math.cos(2 * math.pi * (k / N + i * 0.29))
            d[(x, y + 1)] = '#FFF0C0' if b > 0.66 else '#FFD27A' if b > 0.33 else '#E8A048'
            d[(x, y + 2)] = '#FFC860' if b > 0.5 else '#C87830'
        out.append(d)
    return out


def dusk_hills(u, w):
    """The print on the wall: purple hills under a peach sky, a pale sun going down."""
    if math.hypot(u - 0.62, w - 0.42) < 0.17:
        return '#F8D8A8'
    hill = 0.55 + 0.14 * math.sin(u * 5.0 + 0.8)
    if w > hill + 0.18:
        return '#3E2252'
    if w > hill:
        return '#6A3E80'
    sky = ['#5E4A86', '#8E5E92', '#C27A8C', '#E8A288']
    return sky[min(3, int(w / max(hill, 0.01) * 4))]


def paint(v):
    ck.window(v, 1, 3, 10, 21, rows=(12,))
    sill_plant(v)
    ck.framed_print(v, 54, 8, 62, 19, dusk_hills)
    ck.tiles(v, 0, 26, 63, COUNTER_Y - 1)
    ck.counter(v, COUNTER_Y)
    yam(v, 6, COUNTER_Y - 1)
    GLASS.draw(v, COUNTER_Y)
    straw(v)
    roll_cake(v, 51, COUNTER_Y - 1)
    v.tints.append((dappled, SUNLIGHT))
    drink = drink_frames()
    v.anim('drink', drink, lit=False)
    v.anim('drip', drip_frames())
    busy = {p for f in drink for p in f}
    dust = ck.motes(N, (10, 26, 24, 46), lambda x, y: 2 * SUN(x, y, 0), busy, count=5, seed=7)
    v.anim('motes', dust)
    if v.art:
        v.anim('lights', string_lights(), lit=False)


if __name__ == '__main__':
    ck.build(SLUG, paint, META, n=N, speed_ms=200)
