"""quebec-winter: an evening in the old Lower Town of Québec under snow. Across a narrow
street stand grey stone houses with steep painted tin roofs, red and green, snow lying
on them, dormers and casement windows lit gold, shopfronts dressed with fir garlands
and blank signs on iron brackets. Above them the cliff rises to the great château on
its top: copper-green roofs gone soft with snow, round turrets, rows of lit windows,
and its tall tower beside the clock. The near house on the left has a lantern on a
bracket; on the right, stone steps climb toward the upper town. A horse-drawn sleigh,
its driver in a fur hat and a red blanket on the seat, comes down from behind the
steps and passes along the street. Chimneys smoke and snow falls. The art version
raises the château into the sky where the clock was."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
import town_kit as tk  # noqa: E402
from winter_kit import M, N, noise  # noqa: E402

SLUG = 'quebec-winter'
FRAMES = 20
SPEED = 180
STEP = 4              # px the sleigh moves a frame
META = {"title": "Old Québec", "category": "nature",
        "description": "A horse-drawn sleigh passes snowy stone houses in Old Québec's Lower Town, the château "
                       "lit on the cliff above. #quebec #winter #pixelart"}

STREET = 53           # the street's first row of snow
STEPS_X = 47          # where the steps' side wall begins, in front of the street
SKY = wk.SKY_DUSK


# ---- the Lower Town's houses: side-gabled stone, the eaves to the street

# Painted tin roofs.
wk.register_ramps({'tinred': ['#1A0606', '#280A0A', '#3A0E0E', '#4E1412', '#641A16', '#7A221A', '#922C20',
                              '#AA3826', '#C2462E', '#D85838']})
wk.register_ramps({'tingreen': ['#061410', '#0A1E17', '#0E2A20', '#13362A', '#194434', '#20523E', '#286248',
                                '#327254', '#3E8462', '#4C9670']})


def stone_wall(v, x0, x1, y0, y1, ramp='fieldstone', step=3.0, seed=0, plane=None, edge=True):
    """A wall of laid stone x0..x1, y0..y1: courses two rows high, stones of uneven length
    a shade apart, the left edge lit and the right in shadow."""
    pl = plane or v.base
    for y in range(y0, y1 + 1):
        course = (y - y0) // 2
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            stone = int((x + course * 3 + int(noise(course, seed, 3) * 4)) // 3)
            s = step + 0.5 * (noise(stone, course, seed) - 0.5)
            if (y - y0) % 2 == 1 and noise(x, course, seed + 7) < 0.3:
                s -= 0.5          # a mortar line under some stones
            if edge and x == x0:
                s += 0.6
            elif edge and x == x1:
                s -= 0.6
            pl.put(x, y, M(ramp, s, 0.8))


class EaveHouse:
    """A side-gabled house seen from the street: a wall x0..x1 from eave+1 down to
    `ground`; above it the roof plane from `ridge` to `eave` in painted tin (standing
    seams every other column), snow lying on its upper part down to a ragged edge and
    caught along the eave, icicles under it; dormers (their middle columns) with lit
    windows and snowy caps; and stone stacks that rise above the ridge into chimneys
    (chimneys: the left column of each, default one at each end). paint() returns the
    dormers' Lights; chimney_tops lists where the smoke of the last paint() leaves."""

    def __init__(self, x0, x1, eave, ridge, ground=N - 1, wall='fieldstone', wall_step=3.0, roof='tinred',
                 roof_step=4.0, snow=0.45, dormers=(), chimneys=None, seed=0, overhang=1, dormer_half=2):
        self.x0, self.x1, self.eave, self.ridge, self.ground = x0, x1, eave, ridge, ground
        self.wall, self.wall_step, self.roof, self.roof_step = wall, wall_step, roof, roof_step
        self.snow, self.dormers, self.seed, self.overhang = snow, dormers, seed, overhang
        self.dormer_half = dormer_half
        self.chimneys = (x0, x1 - 2) if chimneys is None else chimneys
        self.chimney_tops = []

    def paint(self, v, n=16, plane=None):
        pl = plane or v.base
        self.chimney_tops = []
        x0, x1, eave, ridge = self.x0, self.x1, self.eave, self.ridge
        stone_wall(v, x0, x1, eave + 1, self.ground, self.wall, self.wall_step, self.seed, pl)
        h = eave - ridge
        lights = []
        for x in range(x0 - self.overhang, x1 + self.overhang + 1):
            edge = ridge + h * (self.snow + 0.22 * (noise(x // 2, self.seed, 11) - 0.5))
            for y in range(ridge, eave + 1):
                if not v.free(x, y):
                    continue
                t = (y - ridge) / max(1, h)
                if y == ridge:
                    pl.put(x, y, M('snow', 10.0, 0.9))
                elif y < edge:
                    pl.put(x, y, M('snow', 8.6 - 1.6 * t - (0.6 if x % 4 == 0 else 0), 0.9))
                elif y == eave:
                    pl.put(x, y, M('snow', 7.6, 0.9))
                else:
                    seam = (x - x0) % 2 == 1
                    pl.put(x, y, M(self.roof, self.roof_step + 1.4 * (1 - t) - (1.0 if seam else 0), 0.6))
        tk.icicles(v, x0 - self.overhang, x1 + self.overhang, eave + 1, seed=self.seed, longest=2, plane=pl)
        for i, cx in enumerate(self.dormers):
            lights.append(self.dormer(v, cx, n, i, pl))
        for side in self.chimneys:
            top = ridge - 4
            stone_wall(v, side, side + 2, top + 1, eave, self.wall, self.wall_step + 0.6, self.seed + side, pl)
            for x in range(side - 1, side + 4):
                if v.free(x, top + 1):
                    pl.put(x, top + 1, M('stone', 3.6 if x < side + 2 else 2.2, 0.6))
            for x in range(side, side + 3):
                if v.free(x, top):
                    pl.put(x, top, M('snow', 9.6 if x == side else 8.2, 0.9))
            self.chimney_tops.append((side + 1, top - 1))
        return lights

    def dormer(self, v, cx, n, i, pl):
        """A dormer on the roof: a small gabled box (dormer_half px each side of its middle),
        its window lit, its cap under snow."""
        top = self.ridge + 1
        base = self.eave - 1
        a = self.dormer_half
        for y in range(top, base + 1):
            for x in range(cx - a, cx + a + 1):
                if not v.free(x, y):
                    continue
                if y == top:
                    if abs(x - cx) <= a - 1 or a == 1:
                        pl.put(x, y, M('snow', 10.0 if x <= cx else 9.0, 0.9))
                elif y == top + 1 and a > 1:
                    pl.put(x, y, M('snow', 9.0 if x < cx else 7.6, 0.9))
                elif abs(x - cx) == a:
                    pl.put(x, y, M(self.roof, self.roof_step + 1.0 if x < cx else self.roof_step - 1.0, 0.5))
                elif y == base:
                    pl.put(x, y, M('snow', 8.0, 0.9))
                elif a > 1 and abs(x - cx) == 1 and y == top + 2:
                    pl.put(x, y, M('timber', 2.0, 0.5))
                else:
                    pl.put(x, y, M('pane', 6.4 - (0.8 if y == top + (2 if a > 1 else 1) else 0), 1.0))
        return tk.Light(cx, (top + base) / 2 + 1, 2.0 + 2 * a, 1.0, n, self.seed + i * 3 + 1, 0.8, tint=0.5,
                     box=(cx - a, top, cx + a, base))


def casement(v, x0, y0, x1, y1, n, seed=1, shutters=None, strength=1.5, radius=6.0, plane=None,
             base=5.8, depth=0.9):
    """A tall casement window lit from inside, x0..x1, y0..y1 with its frame: a mullion
    down the middle and glazing bars every other row (small panes), a sill of snow, and
    painted shutters folded back either side (a ramp name, or None)."""
    pl = plane or v.base
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = x1 - x0, y1 - y0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            edge = x in (x0, x1) or y in (y0, y1)
            bar = (w >= 4 and x == int(round(cx))) or ((y - y0) % 2 == 0)
            if edge or bar:
                pl.put(x, y, M('timber', 2.0 if edge else 3.0, 0.5))
            else:
                d = math.hypot((x - cx) / max(1, w), (y - cy) / max(1, h))
                pl.put(x, y, M('pane', base + 1.4 * max(0.0, 0.5 - d), 1.0))
        if shutters:
            for sx in (x0 - 1, x1 + 1):
                if v.free(sx, y):
                    pl.put(sx, y, M(shutters, 3.6 if (y - y0) % 2 else 2.8, 0.6))
    for x in range(x0 - (2 if shutters else 1), x1 + (3 if shutters else 2)):
        if v.free(x, y1 + 1):
            pl.put(x, y1 + 1, M('snow', 8.6 if x < x1 else 7.2, 0.9))
    return tk.Light(cx, cy, radius, strength, n, seed, depth, tint=0.8, box=(x0, y0, x1, y1))


def shopfront(v, x0, y0, x1, y1, n, seed=1, door=None, plane=None, wood='green'):
    """A shop's ground floor x0..x1, y0..y1: a painted wooden front, a wide display window
    lit warm (glazing bars every few columns), a fir garland over it, and a door (its x
    range) with a lit pane. Returns the Light of the window."""
    pl = plane or v.base
    dx0, dx1 = door if door else (None, None)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            if door and dx0 <= x <= dx1:
                if x in (dx0, dx1) or y == y0:
                    pl.put(x, y, M('timber', 2.0, 0.5))
                elif y == y0 + 1 or y == y0 + 2:
                    pl.put(x, y, M('pane', 6.0, 1.0))
                else:
                    pl.put(x, y, M(wood, 3.0 + (0.6 if x == dx0 + 1 else 0), 0.7))
                continue
            if x in (x0, x1) or y in (y0, y1) or y == y1 - 1:
                pl.put(x, y, M(wood, 3.6 if y == y0 else 2.4, 0.7))
            elif (x - x0) % 4 == 0:
                pl.put(x, y, M('timber', 2.6, 0.5))
            else:
                pl.put(x, y, M('pane', 6.2 + (0.6 if y < (y0 + y1) / 2 else 0), 1.0))
    tk.garland(v, x0, x1, y0 - 1, plane=pl)
    wx = (x0 + (dx0 if door and dx0 > x0 + 3 else x1)) / 2
    return tk.Light(wx, (y0 + y1) / 2, 7.0, 1.6, n, seed, 0.8, tint=0.9, box=(x0, y0, x1, y1))


def hanging_sign(v, x, y, w=5, h=3, side=1, board='red', plane=None):
    """A blank shop sign hung from an iron bracket fixed to the wall at (x, y), reaching
    `side` (+1 right, -1 left): the bracket a scrolled line, the board painted with a
    gilt edge."""
    pl = plane or v.base
    for i in range(w + 1):
        pl.put(x + side * i, y, M('iron', 3.0, 0.6))
    pl.put(x + side, y + 1, M('iron', 2.4, 0.6))
    bx0 = x + side * 1 if side > 0 else x - w
    for j in range(h):
        for i in range(w):
            xx, yy = bx0 + i, y + 1 + j + 1
            edge = i in (0, w - 1) or j in (0, h - 1)
            pl.put(xx, yy, M('brass', 4.6, 0.7) if edge else M(board, 4.4, 0.7))
    for i in (1, w - 2):
        pl.put(bx0 + i, y + 1, M('iron', 2.0, 0.5))


def wall_lantern(v, x, y, n, side=1, seed=8, plane=None):
    """A lantern on an iron bracket from the wall at (x, y), hanging `side` of it: a little
    glass box with a flame, a snow cap. Returns its Light."""
    pl = plane or v.base
    for i in range(1, 4):
        pl.put(x + side * i, y, M('iron', 3.0, 0.6))
    pl.put(x + side, y + 1, M('iron', 2.2, 0.5))
    lx = x + side * 3
    pl.put(lx, y + 1, M('iron', 2.6, 0.5))
    pl.put(lx, y + 2, M('snow', 9.6, 0.9))
    for xx in (lx - 1, lx, lx + 1):
        pl.put(xx, y + 3, M('iron', 2.8, 0.6))
        pl.put(xx, y + 4, M('flame', 3.6 if xx == lx else 2.0, 0.35))
        pl.put(xx, y + 5, M('flame', 2.4 if xx == lx else 1.6, 0.35))
        pl.put(xx, y + 6, M('iron', 2.2, 0.5))
    return tk.Light(lx, y + 5, 9.0, 2.0, n, seed, 0.6, tint=1.1, box=(lx - 1, y + 2, lx + 1, y + 6))


# ---- the château on the cliff


def cone(v, cx, tip, base, ramp='copper', step=4.0, snowy=True, plane=None):
    """A turret's pointed roof: a cone from its tip down to `base`, lit on the left,
    with snow lying on its lit side."""
    pl = plane or v.base
    h = base - tip
    for y in range(tip, base + 1):
        hw = (y - tip) / max(1, h) * 2.4
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw)) + 1):
            if abs(x - cx) > hw + 0.3 or not v.free(x, y):
                continue
            lit = x < cx
            s = step + (1.6 if lit else -0.8)
            if snowy and lit and noise_band(x, y) and y > tip:
                pl.put(x, y, M('snow', 8.0, 0.9))
            else:
                pl.put(x, y, M(ramp, s, 0.6))
    if v.free(int(round(cx)), tip - 1):
        pl.put(int(round(cx)), tip - 1, M('brass', 5.0, 0.6))


def noise_band(x, y):
    return wk.noise(x, y // 2, 61) < 0.45


def turret(v, cx, tip, roof_base, foot, plane=None):
    """A round turret: a brick shaft rounded by its shading, a slit of light, and a cone."""
    pl = plane or v.base
    for y in range(roof_base + 1, foot + 1):
        for i, x in enumerate(range(cx - 2, cx + 2)):
            if not v.free(x, y):
                continue
            pl.put(x, y, M('brick', (5.6, 4.6, 3.6, 2.4)[i] + 1.6 * (y - roof_base) / max(1, foot - roof_base), 0.7))
        if (y - roof_base) % 4 == 2 and v.free(cx, y):
            pl.put(cx, y, M('pane', 5.6, 1.0))
    cone(v, cx - 0.5, tip, roof_base, plane=pl)


def chateau_wing(v, x0, x1, roof_top, eave, foot, seed=0, plane=None):
    """A wing of the château: brick walls with rows of windows, most lit; a steep copper
    roof above with snow lying in patches, a snowy ridge and a row of dormer lights."""
    pl = plane or v.base
    for y in range(eave + 1, foot + 1):
        row = (y - eave) % 3
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            if row == 2 and (x - x0) % 3 == 1:
                lit = wk.noise(x, y, seed) < 0.78
                pl.put(x, y, M('pane', 6.0 + 1.2 * wk.noise(x, y, seed + 1), 1.0) if lit else M('slate', 2.0, 0.5))
            elif row == 0:
                pl.put(x, y, M('stone', 4.0, 0.6))
            else:
                flood = 2.2 * (y - eave) / max(1, foot - eave)
                pl.put(x, y, M('brick', 3.4 + flood + (0.6 if x == x0 else 0), 0.7))
    h = eave - roof_top
    dormer_rows = [roof_top + h // 2] if h < 8 else [roof_top + 3, roof_top + 3 + (h - 3) // 2]
    for y in range(roof_top, eave + 1):
        hip = (eave - y) // 2          # the roof is hipped: its ends lean in toward the ridge
        for x in range(x0 - 1 + hip, x1 + 2 - hip):
            if not v.free(x, y):
                continue
            t = (y - roof_top) / max(1, h)
            j = dormer_rows.index(y) if y in dormer_rows else (dormer_rows.index(y + 1) if y + 1 in dormer_rows else 0)
            dormer = (x - x0 + 2 * j) % 4 == 2 and x0 + 1 < x < x1 - 1
            end = x in (x0 - 1 + hip, x1 + 1 - hip)
            if y == roof_top:
                pl.put(x, y, M('snow', 9.6, 0.9))
            elif y == eave:
                pl.put(x, y, M('snow', 7.2, 0.9))
            elif h >= 3 and y in dormer_rows and dormer:
                pl.put(x, y, M('pane', 6.4, 1.0))
            elif h >= 3 and y + 1 in dormer_rows and dormer:
                pl.put(x, y, M('snow', 9.0, 0.9))
            elif end:
                pl.put(x, y, M('snow', 8.4, 0.9) if x < x0 + 2 else M('copper', 2.8, 0.6))
            elif (y - roof_top) % 4 == 2 and wk.noise(x // 3, y, seed + 5) < 0.75:
                pl.put(x, y, M('snow', 7.8 - 1.2 * t, 0.9))
            else:
                pl.put(x, y, M('copper', 4.8 - 1.4 * t + (0.4 if x % 2 == 0 else 0), 0.6))


def tower(v, x0, x1, roof_tip, eave, foot, plane=None):
    """The château's tall tower: brick, windows in rows, a steep hipped copper roof with
    snow down its lit side, little corner turrets and a gilt finial."""
    pl = plane or v.base
    cx = (x0 + x1) / 2
    for y in range(eave + 1, foot + 1):
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            row = (y - eave) % 3
            if row == 2 and (x - x0) % 2 == 1 and x0 < x < x1:
                pl.put(x, y, M('pane', 6.2 + wk.noise(x, y, 4), 1.0) if wk.noise(x, y, 9) < 0.8
                       else M('slate', 2.0, 0.5))
            else:
                flood = 2.0 * max(0.0, (y - foot + 14) / 14)
                pl.put(x, y, M('brick', 3.6 + flood + (1.0 if x == x0 else -0.8 if x == x1 else 0), 0.7))
    h = eave - roof_tip
    for y in range(roof_tip, eave + 1):
        hw = 0.5 + (y - roof_tip) / max(1, h) * ((x1 - x0) / 2 + 0.5)
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw)) + 1):
            if abs(x - cx) > hw + 0.2 or not v.free(x, y):
                continue
            lit = x < cx
            if y == eave:
                pl.put(x, y, M('snow', 7.6, 0.9))
            elif lit and wk.noise(x, y // 2, 17) < 0.5:
                pl.put(x, y, M('snow', 8.6, 0.9))
            else:
                pl.put(x, y, M('copper', 5.2 if lit else 3.2, 0.6))
    for y in (roof_tip - 1, roof_tip - 2):
        pl.put(int(math.floor(cx)), y, M('brass', 5.6, 0.6))
    for tx in (x0, x1):
        cone(v, tx, eave - 3, eave + 1, plane=pl)


def chateau(v):
    """The château along the clifftop: wings under steep roofs, turrets, and the tall
    tower at the right (beside the clock on the face)."""
    if v.art:
        chateau_wing(v, 14, 25, 19, 24, 31, seed=2)
        chateau_wing(v, 26, 47, 8, 17, 31, seed=1)
        chateau_wing(v, 47, 52, 15, 20, 31, seed=3)
        turret(v, 16, 13, 20, 31)
        turret(v, 27, 4, 12, 31)
        turret(v, 46, 3, 11, 31)
        tower(v, 53, 62, 1, 13, 36)
    else:
        chateau_wing(v, 29, 52, 28, 31, 37, seed=1)
        turret(v, 31, 26, 30, 37)
        turret(v, 45, 26, 30, 37)
        tower(v, 53, 62, 5, 15, 38)


def cliff_top(v, x):
    """The clifftop's edge: under the château, and lower at the left of the face."""
    if v.art:
        return 32 if x > 13 else 33
    return 31 + int(round(2 * wk.noise(x // 3, 0, 5))) if x < 29 else 36


def cliff(v):
    """The rock face below the clifftop, snow on its ledges and along its top, a few dark
    pines clinging to it, down to the roofs of the Lower Town."""
    pl = v.base
    for x in range(12, N):
        top = cliff_top(v, x)
        for y in range(top, 46):
            if not v.free(x, y):
                continue
            d = y - top
            ledge = (y + int(3 * wk.noise(x // 4, y // 3, 6))) % 4 == 0
            s = 3.0 + 1.4 * wk.noise(x // 2, y // 3, 7) - 0.05 * d + (0.6 if x % 5 == 0 else 0)
            if d == 0:
                pl.put(x, y, M('snow', 9.0, 0.9))
            elif d == 1:
                pl.put(x, y, M('snow', 6.6, 0.8))
            elif ledge and wk.noise(x // 2, y, 8) < 0.6:
                pl.put(x, y, M('snow', 6.4 + wk.noise(x // 2, y, 9), 0.8))
            else:
                pl.put(x, y, M('stone', s, 0.6))
    if not v.art:
        for (cx, base, h) in ((16, 33, 6), (21, 34, 5), (25, 33, 5)):
            wk.pine(v, cx, base, h, 5, snowy=0.85, seed=cx, base=3.0)


# ---- the street


def steps(v, n):
    """Stone steps climbing to the right toward the upper town, their side wall in front
    of the street: treads under snow, an iron railing looped with a fir garland, a little
    shop with a lit arched door under them and a street lamp at their foot. Returns the
    Lights."""
    pl = v.base
    for x in range(STEPS_X, N):
        tread = 50 - (x - STEPS_X) // 2
        for y in range(tread, N):
            d = y - tread
            if d == 0:
                pl.put(x, y, M('snow', 9.8 if (x - STEPS_X) % 2 == 0 else 8.8, 0.9))
            elif d == 1:
                pl.put(x, y, M('snow', 6.6, 0.8))
            else:
                course = d // 2
                block = (x + 3 * (course % 2)) // 4
                s = 4.6 + 0.8 * wk.noise(block, course, 3) - 0.04 * d
                pl.put(x, y, M('fieldstone', s - (0.9 if d % 2 == 0 or (x + 3 * (course % 2)) % 4 == 0 else 0), 0.7))
        pl.put(x, tread - 4, M('iron', 3.0, 0.6))
        if (x - STEPS_X) % 4 == 1:
            for y in range(tread - 3, tread):
                pl.put(x, y, M('iron', 2.4, 0.5))
        # fir garland looped along the railing
        u = (x - STEPS_X) % 4
        pl.put(x, tread - 3 + (1 if u in (2, 3) else 0), M('green', 4.2 if u != 3 else 3.2, 0.6))
        if u == 1 and (x - STEPS_X) % 8 == 1:
            pl.put(x, tread - 3, M('red', 6.2, 0.6))
    # a shop under the steps: an arched doorway, its glass lit
    for y in range(52, 61):
        for x in range(51, 57):
            if y == 52 and x in (51, 56):
                continue
            edge = x in (51, 56) or y == 52 or (y == 53 and x in (52, 55))
            if edge:
                pl.put(x, y, M('stone', 5.2, 0.7))
            elif y < 56:
                pl.put(x, y, M('pane', 6.6 if y > 53 else 5.6, 1.0))
            elif x in (53, 54) and y >= 56:
                pl.put(x, y, M('pane', 5.2, 1.0) if y == 56 else M('red', 3.6, 0.7))
            else:
                pl.put(x, y, M('red', 3.0 if x < 53 else 2.4, 0.7))
    tk.garland(v, 51, 56, 51)
    hanging_sign(v, 57, 54, w=4, h=3, side=1, board='tingreen')
    lights = [tk.Light(53.5, 55, 6, 1.5, n, 41, 0.8, tint=0.9, box=(51, 52, 56, 60))]
    return lights + [tk.street_lamp(v, STEPS_X - 1, STREET + 2, 39, n, seed=9)]


def near_house(v, n):
    """The near house on the left, its corner in front of the street: a green tin roof
    with a dormer, a tall chimney, a shuttered window, a lantern on its bracket and a
    shopfront. Returns its Lights and its chimney top."""
    lights = []
    h = EaveHouse(-8, 12, 26, 18, ground=N - 1, wall='fieldstone', wall_step=2.6, roof='tingreen',
                     roof_step=3.6, dormers=(7,), chimneys=(1,), seed=3, snow=0.35)
    lights += h.paint(v, n)
    lights.append(casement(v, 2, 30, 7, 37, n, seed=21, shutters='red'))
    lights.append(shopfront(v, 0, 46, 11, 58, n, seed=22, door=(7, 10)))
    lights.append(wall_lantern(v, 12, 38, n, side=-1, seed=23))
    return lights, h.chimney_tops


def far_houses(v, n):
    """The houses across the street: a storey of shops under steep tin roofs with dormers."""
    lights, tops = [], []
    a = EaveHouse(13, 29, 44, 38, ground=STREET - 1, wall='fieldstone', wall_step=3.6, roof='tinred',
                     roof_step=4.2, dormers=(17, 22), chimneys=(13, 26), seed=5, snow=0.3, dormer_half=1)
    b = EaveHouse(30, 47, 43, 37, ground=STREET - 1, wall='plaster', wall_step=5.0, roof='tingreen',
                     roof_step=4.4, dormers=(34, 38, 42), chimneys=(45,), seed=6, snow=0.3, dormer_half=1)
    for hs in (a, b):
        lights += hs.paint(v, n)
        tops += hs.chimney_tops
    lights.append(shopfront(v, 14, 46, 28, STREET - 1, n, seed=33, door=(25, 27), wood='red'))
    lights.append(shopfront(v, 31, 46, 44, STREET - 1, n, seed=36, door=(32, 34)))
    hanging_sign(v, 29, 44, w=4, h=3, side=1, board='green')
    return lights, tops


def street(v):
    """The snowy street, its runner tracks worn along it."""
    wk.snowfield(v, lambda x: STREET, x0=0, x1=63, base=6.6, fall=0.18, sparkle=0.0)
    for x in range(12, 50):
        v.base.put(x, 61, M('snow', 4.4, 0.6))
        v.base.put(x, 63, M('snow', 4.6, 0.6))


# ---- the horse and sleigh, going left


# The horse, facing left (the way it walks): b coat, l its lit top line, m mane, forelock
# and tail, e eye, K harness leather, g brass and bells, P the red pompom on its bridle.
HORSE = [
    "...mm.P.........",
    "..bllm..........",
    ".bbebbm.........",
    "bbb.bbbm........",
    "bb...bbbmllllll.",
    ".....KgbbKbbbbbm",
    ".....KbbbKbbbbbm",
    ".....bbbbgbbbbbm",
    "......bbbbbbbb.m",
]
LEG_ROWS = 4
# (column, near) for each leg; poses walk them in diagonal pairs.
LEGS = {'nf': (6, True), 'ff': (7, False), 'nh': (12, True), 'fh': (13, False)}
STRIDE = {  # x offset of each leg row, top down; None where the leg is not
    'fwd': (0, 0, -1, -1), 'back': (0, 0, 1, 1), 'down': (0, 0, 0, 0), 'up': (0, 0, 1, None),
}
POSES = [
    {'nf': 'fwd', 'fh': 'fwd', 'ff': 'back', 'nh': 'back'},
    {'nf': 'down', 'fh': 'down', 'ff': 'up', 'nh': 'up'},
    {'ff': 'fwd', 'nh': 'fwd', 'nf': 'back', 'fh': 'back'},
    {'ff': 'down', 'nh': 'down', 'nf': 'up', 'fh': 'up'},
]
# The sleigh, a carriole: its dash curling up in front, a driver in a fur hat with the
# arrow sash at his waist, a red blanket over the side, gilt trim and iron runners.
SLEIGH = [
    ".......jk.......",
    "......jkkk......",
    "......kkkk......",
    "......fff.......",
    "......cccc......",
    "tt...cccccc.sss.",
    "s.t..xyxzxsRsss.",
    "s.st.RRRRRRRRss.",
    ".s.sRRRRRRRRRRs.",
    "..ssssssssssssss",
    "...tttttttttttt.",
    "u..u.......u..u.",
    ".uuuuuuuuuuuuuu.",
]
COLOURS = {'b': '#7A4A2C', 'l': '#9A6640', 'm': '#2A1810', 'e': '#1A0E0A', 'K': '#24140E', 'g': '#E8B848',
           'P': '#E0302A', 'd': '#4E2E1C', 'h': '#1A1210',
           'k': '#5A4030', 'j': '#806048', 'f': '#D89A78', 'c': '#384058', 'x': '#D83828', 'y': '#E8B848', 'z': '#3A6AB0',
           'R': '#C02A24', 's': '#2E1418', 't': '#D0A848', 'u': '#141218'}
OUTLINE = '#100A0E'
LEATHER = '#2A1A14'
HORSE_W, SLEIGH_W, GAP = 16, 16, 1
TEAM_W = HORSE_W + GAP + SLEIGH_W


def line(a, b):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(round(x0 + (x1 - x0) * t / n), round(y0 + (y1 - y0) * t / n)) for t in range(n + 1)]


def team(x, k, ground):
    """The horse walking (pose k % 4) and the sleigh behind it, the horse's nose at column
    x, its hooves and the runners on row `ground`; shafts and reins join them."""
    body = {}

    def stamp(rows, x0, top):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    body[(x0 + i, top + j)] = COLOURS[ch]

    top = ground - len(HORSE) - LEG_ROWS + 1
    stamp(HORSE, x, top)
    legs = {}
    pose = POSES[k % 4]
    for name in ('ff', 'fh', 'nf', 'nh'):            # far legs first, near ones over them
        col, near = LEGS[name]
        offs = STRIDE[pose[name]]
        last = max(j for j, o in enumerate(offs) if o is not None)
        for j, o in enumerate(offs):
            if o is None:
                continue
            c = 'h' if j == last else ('b' if near else 'd')
            legs[(x + col + o, ground - LEG_ROWS + 1 + j)] = COLOURS[c]
    sx = x + HORSE_W + GAP
    stamp(SLEIGH, sx, ground - len(SLEIGH) + 1)
    # a dark outline round the bodies above the legs, so they read against the lit shops
    rim = {}
    for (px, py) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (px + dx, py + dy)
            if q not in body and q not in legs and q[1] <= ground - LEG_ROWS:
                rim[q] = OUTLINE
    out = dict(rim)
    out.update(body)
    out.update(legs)
    for p in line((x + 6, ground - 6), (sx + 1, ground - 5)):    # the near shaft
        out[p] = LEATHER if p not in body or p[0] < sx else out[p]
    for p in line((x + 2, top + 3), (sx + 5, top + 5)):          # the reins, mouth to hands
        if p not in body:
            out[p] = LEATHER
    return out


def sleigh_frames(v, at0, ground):
    """n frames of the team going left STEP px a frame, the horse's nose at column at0 in
    frame 0, drawn behind the near house and the steps. It wraps round once a loop, from
    gone behind the house to coming out from behind the steps: the wrap is placed where
    it is out of sight on both sides."""
    span = STEP * v.n

    def frame(x, k):
        f = team(x, k, ground)
        return {p: c for p, c in f.items() if 0 <= p[0] < N and 0 <= p[1] < N and p not in v.front}

    for lo in range(at0 - span + 1, at0 + 1):
        xs = [lo + (at0 - lo - STEP * k) % span for k in range(v.n)]
        wraps = [k for k in range(v.n) if xs[(k + 1) % v.n] > xs[k]]
        if all(not frame(xs[k], k) and not frame(xs[(k + 1) % v.n], k + 1) for k in wraps):
            return [frame(x, k) for k, x in enumerate(xs)]
    raise SystemExit('no wrap hides the sleigh: widen what stands in front of it')


def paint(v):
    n = v.n
    stars = wk.sky(v, SKY, stars=30 if v.art else 12, seed=21)
    star_cols = {p: v.back.get(*p) for p in stars}
    cliff(v)
    chateau(v)
    lights = []
    l, tops = far_houses(v, n)
    lights += l
    street(v)
    before = dict(v.base.px)
    lights += steps(v, n)
    l, near_tops = near_house(v, n)
    lights += l
    v.front = {p for p, c in v.base.px.items() if before.get(p) != c}    # what stands in front of the sleigh
    for li in lights:
        li.apply(v)
    # the château's windows glow and breathe together
    v.lights.append(wk.glow(40, 33, 26, 0.9, wk.flicker(n, seed=5, depth=0.5), squash=2.0))

    team_frames = sleigh_frames(v, 13, STREET + 8)
    v.anim('sleigh', team_frames)

    shining = [p for p in stars if v.back.get(*p) == star_cols[p] and p not in v.base.px][::2]
    v.anim('twinkle', wk.twinkle(n, shining, seed=6, period=2), role='light', lit=False)

    def behind(x, y, far=False):
        """The colour smoke is laid over: the painted scene (as it stands in frame 0) or
        the sky; the far chimneys' smoke stays behind the near house and the steps."""
        if not (0 <= x < N and 0 <= y < N) or far and (x, y) in v.front:
            return None
        p = v.base.get(x, y) or v.back.get(x, y)
        return v.colour(p, x, y, 0) if p else None

    smoke = [dict() for _ in range(n)]
    plumes = [tk.smoke(n, x, y, 16, behind, lean=0.12, puffs=5, seed=4, r0=1.0, r1=2.6) for (x, y) in near_tops]
    plumes += [tk.smoke(n, x + 1, y, 6, lambda a, b: behind(a, b, True), lean=0.3, puffs=4, seed=7 + i,
                        r0=0.9, r1=1.9, strength=1.0) for i, (x, y) in enumerate(tops)]
    for s in plumes:
        for k in range(n):
            smoke[k].update(s[k])
    if not v.art:
        smoke = [{p: c for p, c in f.items() if not wk.near_calm(*p)} for f in smoke]
    v.anim('smoke', smoke)

    flakes = wk.snowfall(n, (0, 0, 63, 63), 18 if v.art else 14, seed=9, speed=1, calm_ok=v.art)
    flakes = wk.spaced(flakes, [team_frames, smoke])
    v.anim('snow', flakes)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
