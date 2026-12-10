"""Winter Nights indoors: the pieces of a room at a window at night, for the
designs set on a windowsill (snow-globe, cocoa-window, kwanzaa-kinara).

A wooden window seen from inside, its upper panes keeping the clock's space
plain; the night beyond it (sky, snowy roofs with lit windows, pines); a
deep wooden sill and the shadow of what stands on it; candle flames that
flicker. All painted in the series' materials (winter_kit). Pieces only one
design uses (Snow Globe's frost, curtains and candle) live in that design.
"""
import math
import random

from winter_kit import (M, C, N, LAMP, FLAME, SKY_NIGHT, noise, stops_colour, near_calm, mix)


# ---- the window

class Window:
    """A wooden sash window seen from inside: the glass from (x0, y0) to (x1, y1), a casing
    `casing` px wide round it (the head above, the jambs at the sides), horizontal bars
    across the glass at `rails` (each (y_top, y_bottom)) and upright muntins at `muntins`
    (each (x_left, x_right)). On the face the frame leaves the clock's space alone, so
    put the bars outside it (x 12-52, y 4-25). closed: the casing also runs under the
    glass, with a stool a pixel deeper on each side, and the jambs stop there (a window
    in a wall); otherwise the jambs run to the bottom of the panel (a sill covers them)."""

    def __init__(self, x0, y0, x1, y1, casing=3, rails=(), muntins=(), ramp='timber', base=2.4, closed=False):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.closed = closed
        self.casing = casing
        self.rails = rails
        self.muntins = muntins
        self.ramp = ramp
        self.base = base

    def on_bar(self, x, y):
        return any(a <= y <= b for a, b in self.rails) or any(a <= x <= b for a, b in self.muntins)

    def glass(self):
        """The glass pixels: inside the frame and off every bar."""
        return {(x, y) for y in range(self.y0, self.y1 + 1) for x in range(self.x0, self.x1 + 1)
                if not self.on_bar(x, y)}

    def paint(self, v):
        """The casing and the bars, in the room's light."""
        pl, r, b = v.base, self.ramp, self.base
        cs = self.casing
        # the jambs: a lit outer face, a moulded middle, a dark rebate against the glass
        for y in range(self.y0 - cs, self.y1 + cs + 1 if self.closed else N):
            for i in range(cs):
                for x in (self.x0 - cs + i, self.x1 + cs - i):
                    if not v.free(x, y):
                        continue
                    st = b + (0.9 if i == 0 else 0.3 if i < cs - 1 else -1.0)
                    if i < cs - 1 and noise(x, y // 4, 71) < 0.2:
                        st -= 0.4
                    pl.put(x, y, M(r, st, 0.8 if i < cs - 1 else 0.5))
        # the head: the same mouldings, running across
        for i in range(cs):
            y = self.y0 - cs + i
            for x in range(self.x0 - cs + i + 1, self.x1 + cs - i):
                if v.free(x, y):
                    st = b + (0.9 if i == 0 else 0.3 if i < cs - 1 else -1.0)
                    pl.put(x, y, M(r, st, 0.8 if i < cs - 1 else 0.5))
        if self.closed:
            # the stool under the glass: lit on top, a pixel proud of the jambs
            for i in range(cs):
                y = self.y1 + 1 + i
                for x in range(self.x0 - cs - (1 if i else 0), self.x1 + cs + 1 + (1 if i else 0)):
                    if v.free(x, y):
                        pl.put(x, y, M(r, b + (-1.0 if i == 0 else 1.2 if i == 1 else -0.6), 0.8))
        # muntins: a lit left edge where they are two wide
        for (a, c) in self.muntins:
            for y in range(self.y0, self.y1 + 1):
                for x in range(a, c + 1):
                    if v.free(x, y):
                        pl.put(x, y, M(r, b + (0.8 if x == a and c > a else 0.2), 0.8))
        # rails: the top lit, the underside in shadow
        for (a, c) in self.rails:
            for y in range(a, c + 1):
                for x in range(self.x0, self.x1 + 1):
                    if v.free(x, y):
                        st = b + (1.2 if y == a else -0.4 if y == c else 0.4)
                        pl.put(x, y, M(r, st, 0.8))


# ---- the night beyond the glass

def night_sky(v, stops=SKY_NIGHT, x0=0, y0=0, x1=N - 1, y1=N - 1):
    """The night sky into the backdrop: it may fill the clock's space (dark glass)."""
    for y in range(y0, y1 + 1):
        c = stops_colour(stops, y)
        for x in range(x0, x1 + 1):
            v.back.put(x, y, C(c))


def stars(v, glass, count, seed=7, ymax=40):
    """Still, dim stars on the glass, none beside the clock on the face; returns them."""
    rnd = random.Random(seed)
    pts = sorted(p for p in glass if p[1] <= ymax and (v.art or not near_calm(*p)))
    out = []
    tries = 0
    while len(out) < count and tries < count * 60 and pts:
        tries += 1
        x, y = rnd.choice(pts)
        if any(abs(x - a) < 4 and abs(y - b) < 4 for a, b in out):
            continue
        out.append((x, y))
        v.back.put(x, y, C(mix(stops_colour(SKY_NIGHT, y), '#DCE4FF', 0.45 + 0.3 * rnd.random())))
    return out


def roofline(v, glass, houses, ground_y, pines=(), seed=31, dim=0.0):
    """A snowy street beyond the glass, painted only where the glass is: houses
    (x0, x1, eave_y, peak_y, windows) with snow on their roofs and lit windows
    ((x, y, w, h) each), pines (cx, base_y, h, w), and snow from ground_y down.
    Everything is dim: it is the far side of the street at night; dim takes that
    many more ramp steps off the snow, to push it further back."""
    pl = v.base
    tmp = {}

    def put(x, y, p):
        if (x, y) in glass and v.free(x, y):
            tmp[(x, y)] = p

    for (cx, by, h, w) in pines:
        top = by - h
        for i in range(h):
            y = top + i
            hw = (i + 1) / h * w / 2 * (0.7 + 0.3 * ((i % 3) / 2))
            for x in range(int(round(cx - hw)), int(round(cx + hw)) + 1):
                put(x, y, M('pine', 1.6 + (0.6 if x < cx else 0), 0.3))
            if i % 3 == 0 and i:
                for x in range(int(round(cx - hw)), int(round(cx + hw)) + 1):
                    if noise(x, y, seed) < 0.6:
                        put(x, y, M('snow', (4.6 if x <= cx else 3.6) - dim, 0.4))
        put(cx, top, M('snow', 5.0 - dim, 0.4))
    for (x0, x1, eave, peak, wins) in houses:
        mid = (x0 + x1) / 2
        half = (x1 - x0) / 2 + 1
        for y in range(peak, eave + 1):
            t = (y - peak) / max(1, eave - peak)
            hw = half * t + 0.5
            for x in range(int(math.ceil(mid - hw)), int(math.floor(mid + hw)) + 1):
                edge = y == eave or abs(x - mid) > hw - 1.2
                put(x, y, M('snow', (6.4 if x < mid else 5.2) - (1.0 if edge and y == eave else 0) - dim, 0.5))
        for y in range(eave + 1, ground_y + 1):
            for x in range(x0, x1 + 1):
                put(x, y, M('plaster', 1.6 if x > mid else 2.2, 0.3))
        for (wx, wy, ww, wh) in wins:
            for y in range(wy, wy + wh):
                for x in range(wx, wx + ww):
                    if (x, y) in glass and v.free(x, y):
                        tmp[(x, y)] = C(LAMP[2] if (y == wy and x == wx) else LAMP[3])
    for x in range(min(p[0] for p in glass), max(p[0] for p in glass) + 1):
        for y in range(ground_y, N):
            d = y - ground_y
            st = 5.6 - 0.3 * d + (0.8 if d == 0 else 0) + (0.6 if noise(x, y, seed + 3) < 0.12 else 0)
            put(x, y, M('snow', st - dim, 0.5))
    for p, m in tmp.items():
        pl.put(p[0], p[1], m)
    return tmp


# ---- the sill

def sill(v, y_back, y_nose, x0, x1, ramp='timber', base=3.0, plane=None):
    """A deep wooden sill seen from a little above: its top from y_back (against the
    window) down to the rounded nosing at y_nose, which catches the light, then the
    sill's front edge and the apron under it in shade, to the bottom of the panel.
    The boards run across, each with a long grain line or two."""
    pl = plane or v.base
    for y in range(y_back, N):
        for x in range(x0, x1 + 1):
            if y < y_nose:
                d = (y - y_back) / max(1, y_nose - y_back)
                st = base + 0.6 * d + (-1.2 if y == y_back else 0)
                if noise(x // 9 + y * 3, y, 83) < 0.18 and y > y_back:
                    st -= 0.5
                pl.put(x, y, M(ramp, st, 0.9))
            elif y == y_nose:
                pl.put(x, y, M(ramp, base + 1.8, 1.0))
            elif y == y_nose + 1:
                pl.put(x, y, M(ramp, base - 0.4, 0.6))
            else:
                st = base - 1.4 - 0.15 * (y - y_nose)
                if y == y_nose + 2:
                    st = base - 1.9
                pl.put(x, y, M(ramp, st, 0.5))


def contact_shadow(v, x0, x1, y, depth=1.2, plane=None):
    """Darken a row of whatever is painted there: where an object stands on the sill."""
    pl = plane or v.base
    for x in range(x0, x1 + 1):
        p = pl.get(x, y)
        if p and p[0] == 'm':
            pl.put(x, y, M(p[1], p[2] - depth, p[3]))


# ---- candle flames


def flame_frames(n, wick, flick, seed=0, tall=6):
    """A candle flame above the wick, per frame: an orange root, a white core two pixels
    tall with deep orange either side at its widest, a pale gold body and a tip that sways
    and stretches with flick(k) (up to `tall` px). Returns n frames {(x, y): colour}."""
    wx, wy = wick
    rnd = random.Random(seed)
    sway_ph = rnd.random()
    out = []
    for k in range(n):
        f = flick(k)
        sway = 0.9 * math.sin(2 * math.pi * (2 * k / n + sway_ph))
        lean = int(round(sway))
        half = int(round(sway * 0.5))
        d = {(wx, wy - 1): FLAME[3], (wx, wy - 2): FLAME[0], (wx - 1, wy - 2): FLAME[4],
             (wx + 1, wy - 2): FLAME[4], (wx, wy - 3): FLAME[0]}
        side = 1 if (k * 5 + seed) % 3 == 0 else -1 if (k * 5 + seed) % 3 == 1 else 0
        if side:
            d[(wx + side, wy - 3)] = FLAME[4]
        d[(wx + half, wy - 4)] = FLAME[1]
        if f > 0.80 and tall >= 5:
            d[(wx + lean, wy - 5)] = FLAME[2]
        if f > 0.93 and tall >= 6:
            d[(wx + lean, wy - 6)] = FLAME[3]
        out.append(d)
    return out
