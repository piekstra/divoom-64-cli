"""Winter Nights town: the pieces of a snowy old town at night, in winter_kit's materials.

Steep gable-fronted houses with snow along both slopes (in shadow with a bright rim
when the moon is behind them), half-timbering and icicles under the eaves; brick
chimneys with a snow cap and the smoke that puffs from them; windows lit from inside
that flicker (a lamp, a candle on the sill, a wreath, a little tree, someone looking
out); doors with a wreath; a gas street lamp; a snowman; and coloured lights strung
down a gable. Each lit piece paints into a Version's base plane and returns the
Light it gives (a glow() with its own flicker and the tint it casts), so the panes,
the wall round them and the snow below all breathe together.

Paint back to front: chimneys before the house they stand behind, the far row before
the near one; a later put covers an earlier one.
"""
import math

import winter_kit as wk
from winter_kit import M, C, FLAME, LAMPLIGHT, N, glow, flicker, noise

# Window glass lit from inside: dim amber in a dark room up to lamplight white.
wk.RAMPS.setdefault('pane', ['#2A1608', '#3E2010', '#5A3014', '#7A4418', '#9C5A1E', '#BE7426', '#DC8E34',
                             '#F2A846', '#FFC060', '#FFD682', '#FFE6A8', '#FFF2CE'])
# A flame or a gas mantle: deep orange to white-hot.
wk.RAMPS.setdefault('flame', list(reversed(FLAME)) + ['#FFFFFF'])
# Painted plaster fronts the kit lacks: a faded ochre and a cold blue-grey.
wk.RAMPS.setdefault('ochre', ['#140E08', '#1E150C', '#2A1D10', '#372614', '#453019', '#553B1E', '#664824',
                              '#7A572C', '#906834', '#A87A3E'])
wk.RAMPS.setdefault('bluewash', ['#0C0F1C', '#121728', '#192034', '#212A42', '#2A3550', '#344160', '#404E70',
                                 '#4E5E82', '#5E6E94'])
wk.RAMPS.setdefault('iron', ['#06070C', '#0C0E16', '#141722', '#1E2230', '#2A2F40', '#3A4054', '#4E566C'])


class Light:
    """A light a piece gives: a glow() for v.lights (ramp steps) and the tint it casts on
    what is round it (not on the glass or flame giving it: box x0, y0, x1, y1)."""

    def __init__(self, x, y, radius, strength, n, seed, depth, tint=1.0, box=None):
        self.fl = flicker(n, seed=seed, depth=depth)
        self.add = glow(x, y, radius, strength, self.fl)
        self.tint = None
        if tint:
            spill = glow(x, y + 1, radius * 1.15, tint, self.fl, squash=1.0)
            if box:
                def spill_out(px, py, k, f=spill, b=box):
                    return 0.0 if b[0] <= px <= b[2] and b[1] <= py <= b[3] else f(px, py, k)
                self.tint = spill_out
            else:
                self.tint = spill

    def apply(self, v):
        v.lights.append(self.add)
        if self.tint:
            v.tints.append((self.tint, LAMPLIGHT))


# ---- roofs and houses

class Gable:
    """A gable-fronted house: walls x0..x1 from the eave row down to `ground`, a steep
    gable above (`slope` rows per column), snow `snow` px thick along both slopes and
    piled at the peak, a dark bargeboard under it, and the eave snow overhanging by one.
    lit: which slope faces the moon (-1 left, +1 right, 0 both)."""

    def __init__(self, x0, x1, eave, slope=2.0, ground=N - 1, wall='plaster', wall_step=2.6,
                 snow=2.0, lit=0, trim='timber', overhang=1, peak_x=None, backlit=False):
        self.x0, self.x1, self.eave, self.slope, self.ground = x0, x1, eave, slope, ground
        self.wall, self.wall_step, self.snow, self.lit, self.trim = wall, wall_step, snow, lit, trim
        self.backlit = backlit
        self.px = (x0 + x1) / 2 if peak_x is None else peak_x
        self.half = (x1 - x0) / 2 + overhang
        self.peak_y = int(round(eave - self.half * slope))

    def top(self, x):
        """The first row of the house (snow included) at column x, or None."""
        d = abs(x - self.px)
        if d > self.half + 0.5:
            return None
        return int(math.ceil(self.peak_y + d * self.slope)) - (1 if d < 0.6 else 0)

    def inside(self, x, y):
        t = self.top(x)
        return t is not None and t <= y <= self.ground

    def paint(self, v, plane=None):
        pl = plane or v.base
        x0, x1 = self.x0, self.x1
        self.trim_px = []
        # the walls
        for y in range(self.eave + 1, self.ground + 1):
            for x in range(x0, x1 + 1):
                if not v.free(x, y):
                    continue
                edge = 0.5 if x == x0 else -0.6 if x == x1 else 0.0
                if self.wall == 'brick' and (y - self.eave) % 3 == 0:
                    edge += 0.6
                pl.put(x, y, M(self.wall, self.wall_step + edge - 0.02 * (y - self.eave), 0.8))
        # the gable: snow on the slopes, a bargeboard, the gable wall inside
        for y in range(self.peak_y - 1, self.eave + 1):
            reach = (y - self.peak_y) / self.slope
            for x in range(int(math.floor(self.px - self.half - 1)), int(math.ceil(self.px + self.half + 1)) + 1):
                if not v.free(x, y):
                    continue
                d = abs(x - self.px)
                if d > reach + 0.5 or d > self.half + 0.5:
                    continue
                inward = reach - d          # 0 at the outer edge
                side = -1 if x < self.px else 1
                face = 1.0 if (self.lit == 0 or side == self.lit) else 0.55
                rim = inward < 0.5 * self.slope / 2 + 0.01 or y == self.peak_y - 1
                if self.backlit:
                    # the moon behind: snow in the house's own shadow, a bright rim on top
                    if rim:
                        pl.put(x, y, M('snow', 6.8 + 1.6 * face, 0.9))
                    elif inward < self.snow * 0.5 + 0.01:
                        pl.put(x, y, M('snow', 3.6 + 1.2 * face, 0.9))
                    elif inward < self.snow * 0.5 + 0.51:
                        pl.put(x, y, M(self.trim, 1.2, 0.4))
                        self.trim_px.append((x, y))
                    elif x0 <= x <= x1:
                        pl.put(x, y, M(self.wall, self.wall_step - 0.6, 0.8))
                    continue
                if rim:
                    pl.put(x, y, M('snow', 6.4 + 3.0 * face, 0.9))
                elif inward < self.snow * 0.5 + 0.01:
                    pl.put(x, y, M('snow', 4.6 + 2.4 * face, 0.9))
                elif inward < self.snow * 0.5 + 0.51:
                    pl.put(x, y, M(self.trim, 1.6, 0.4))
                    self.trim_px.append((x, y))
                elif x0 <= x <= x1:
                    pl.put(x, y, M(self.wall, self.wall_step - 0.4, 0.8))
        # snow piled on the eave ends, hanging over the wall by a pixel
        for x in (int(math.floor(self.px - self.half)), int(math.ceil(self.px + self.half))):
            if v.free(x, self.eave):
                pl.put(x, self.eave, M('snow', 7.2, 0.9))
        return self

    def bargeboard(self, side, every=3, skip=1):
        """Points down one slope's bargeboard (side -1 left, +1 right), every `every` rows
        from the peak, for a string of lights."""
        pts = sorted((p for p in self.trim_px if (p[0] - self.px) * side > 0), key=lambda p: p[1])
        out, last = [], None
        for p in pts[skip:]:
            if last is None or p[1] - last >= every:
                out.append(p)
                last = p[1]
        return out


def half_timber(v, house, y0, y1, step=1.2, plane=None):
    """Dark timber beams over a gable's plaster between rows y0 and y1: posts at the
    edges and the middle, a rail at each end, and braces running up to the middle."""
    pl = plane or v.base
    x0, x1 = house.x0, house.x1
    mid = int(round(house.px))
    for y in range(y0, y1 + 1):
        for x in (x0, mid, x1):
            if house.inside(x, y) and v.free(x, y):
                pl.put(x, y, M('timber', step, 0.5))
    for x in range(x0, x1 + 1):
        for y in (y0, y1):
            if house.inside(x, y) and v.free(x, y):
                pl.put(x, y, M('timber', step, 0.5))
    h = y1 - y0
    for i in range(1, h):
        for xa, xb in ((x0, mid), (x1, mid)):
            x = int(round(xa + (xb - xa) * i / h))
            y = y1 - i
            if house.inside(x, y) and v.free(x, y):
                pl.put(x, y, M('timber', step + 0.4, 0.5))


def chimney(v, x0, top, bottom, w=3, ramp='brick', plane=None):
    """A brick chimney x0..x0+w-1 from `top` down to `bottom` (paint the roof after it, so
    the roof hides its foot): courses of brick with mortar between, its left side lit, a
    stone cap a pixel wider and snow on the cap. Returns where its smoke leaves (x, y)."""
    pl = plane or v.base
    for y in range(top + 2, bottom + 1):
        course = (y - top) % 3 == 0
        for i, x in enumerate(range(x0, x0 + w)):
            if not v.free(x, y):
                continue
            side = 1.4 if i == 0 else -0.9 if i == w - 1 else 0.0
            joint = course or ((x + (y - top) // 3) % 3 == 0 and (y - top) % 3 == 2 and i == 1)
            pl.put(x, y, M(ramp, (2.4 if joint else 4.0) + side, 0.7))
    for x in range(x0 - 1, x0 + w + 1):
        if v.free(x, top + 1):
            pl.put(x, top + 1, M('stone', 3.4 if x < x0 + w - 1 else 1.8, 0.6))
        if v.free(x, top) and x0 - 1 < x < x0 + w:
            pl.put(x, top, M('snow', 9.6 if x == x0 else 8.0, 0.9))
    for x in range(x0, x0 + w):
        pl.remove(x, top - 1)
    return x0 + (w - 1) / 2, top - 1


def smoke(n, x, y, height, behind, lean=-0.12, puffs=5, seed=2, r0=0.9, r1=2.4, colour='#C8CEE4',
          strength=0.8):
    """Chimney smoke: `puffs` round puffs leave (x, y) one after another, rise `height` rows
    over the loop, swell from r0 to r1, drift with the wind (`lean` px across a row) and
    sway. Each is laid over what is behind it (behind(x, y) -> '#rrggbb'), thick at the
    chimney and thinning to nothing as it climbs, thinner at its edge and a touch lighter
    on its moonlit upper left. Older puffs are drawn first, so newer ones sit over them."""
    out = [dict() for _ in range(n)]
    for k in range(n):
        order = sorted(range(puffs), key=lambda i: -((k / n + i / puffs) % 1.0))
        for i in order:
            u = (k / n + i / puffs) % 1.0
            h = u * height
            r = r0 + (r1 - r0) * u
            cx = x + lean * h + 0.7 * u * math.sin(2 * math.pi * (u + seed * 0.37))
            cy = y - h
            a0 = strength * (1 - u) ** 1.2
            for yy in range(int(math.floor(cy - r)), int(math.ceil(cy + r)) + 1):
                for xx in range(int(math.floor(cx - r)), int(math.ceil(cx + r)) + 1):
                    d = math.hypot(xx - cx, (yy - cy) * 1.15)
                    if d > r + 0.15:
                        continue
                    a = a0 * (1.0 if d < r - 0.8 else 0.7)
                    if (xx - cx) + (yy - cy) < -0.4 * r:
                        a = min(1.0, a * 1.2)
                    if a < 0.12:
                        continue
                    b = behind(xx, yy)
                    if b is None:
                        continue
                    out[k][(xx, yy)] = wk.mix(b, colour, a)
    return out


def icicles(v, x0, x1, y, seed=0, longest=3, plane=None):
    """Icicles hanging from row y down: one every other column, of uneven length,
    bright at the root."""
    pl = plane or v.base
    for x in range(x0, x1 + 1):
        r = noise(x, y, seed + 13)
        if (x + seed) % 2 or r < 0.25:
            continue
        ln = 1 + int(r * longest)
        for j in range(ln):
            if v.free(x, y + j):
                pl.put(x, y + j, M('ice', 8.6 - 2.2 * j, 0.9))


# ---- windows and doors

def window(v, x0, y0, x1, y1, n, kind='lamp', seed=1, frame='timber', sill=True, strength=1.7,
           radius=7.0, depth=0.9, plane=None):
    """A window lit from inside, x0..x1, y0..y1 with its frame. kind:
    'lamp'   the room lit gold, a cross of muntins;
    'candle' a dim room, a candle on the sill whose flame flickers and lights the glass;
    'wreath' lit, a wreath with a red bow hung in it;
    'tree'   lit, a little dark tree with coloured lights inside;
    'dim'    a low warm glow (a room lit from the next one);
    'watcher' lit, someone small at the sill looking out at the sky, in silhouette.
    Returns the Light it gives (call .apply(v))."""
    pl = plane or v.base
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, h = x1 - x0, y1 - y0
    base = {'lamp': 5.6, 'wreath': 5.6, 'tree': 5.2, 'candle': 1.4, 'dim': 3.0, 'watcher': 5.8}[kind]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            edge = x in (x0, x1) or y in (y0, y1)
            mid = kind in ('lamp', 'dim') and w >= 4 and (x == int(cx) or y == int(cy))
            if edge or mid:
                pl.put(x, y, M(frame, 2.0 if edge else 2.8, 0.5))
                continue
            d = math.hypot((x - cx) / max(1, w), (y - cy) / max(1, h))
            pl.put(x, y, M('pane', base + 1.6 * max(0.0, 0.5 - d) - (0.8 if y == y0 + 1 else 0), 1.0))
    ly = cy
    if kind == 'candle':
        # a white candle on the sill, its flame above it
        cxi = int(round(cx))
        pl.put(cxi, y1 - 1, C('#E8DCC4'))
        pl.put(cxi, y1 - 2, C('#FFF4E0'))
        pl.put(cxi, y1 - 3, M('flame', 3.6, 1.0))
        if y1 - 4 > y0:
            pl.put(cxi, y1 - 4, M('flame', 1.6, 1.0))
        ly = y1 - 3
        strength, radius = 2.4, 5.5
    elif kind == 'wreath':
        # a ring of fir round the middle pane, lit from the upper left, a red bow at its foot
        rx, ry = (w - 2) / 2, (h - 2) / 2
        for y in range(y0 + 1, y1):
            for x in range(x0 + 1, x1):
                e = math.hypot((x - cx) / max(0.5, rx), (y - cy) / max(0.5, ry))
                corner = abs(x - cx) > rx - 0.6 and abs(y - cy) > ry - 0.6
                if e >= 0.72 and not corner:
                    pl.put(x, y, M('green', 4.6 if (x - cx) + (y - cy) < 0 else 3.0, 0.5))
        bx, by = int(round(cx)), y1 - 1
        pl.put(bx, by, M('red', 6.4, 0.5))
        pl.put(bx - 1, by, M('red', 4.6, 0.5))
        pl.put(bx + 1, by, M('red', 4.6, 0.5))
    elif kind == 'watcher':
        hx = int(math.floor(cx))
        for (x, y) in ((hx, y1 - 3), (hx + 1, y1 - 3), (hx, y1 - 2), (hx + 1, y1 - 2),
                       (hx - 1, y1 - 1), (hx, y1 - 1), (hx + 1, y1 - 1), (hx + 2, y1 - 1)):
            if x0 < x < x1 and y0 < y < y1:
                pl.put(x, y, M('wool', 0.6, 0.2))
    elif kind == 'tree':
        tx = int(round(cx))
        th = h - 2
        for i in range(th):
            y = y0 + 1 + i
            hw = int(i * 0.6)
            for x in range(tx - hw, tx + hw + 1):
                if x0 < x < x1:
                    pl.put(x, y, M('pine', 2.6 if x <= tx else 1.6, 0.4))
        pl.put(tx, y0 + 1, M('brass', 6.0, 0.5))
        for (dx, dy, col) in ((-1, 3, '#E2463C'), (1, 4, '#5AB0F0'), (0, 5, '#FFD050'), (-2, 6, '#7ED06A'),
                              (2, 6, '#E2463C')):
            x, y = tx + dx, y0 + 1 + dy
            if x0 < x < x1 and y < y1:
                pl.put(x, y, C(col))
    if sill:
        for x in range(x0 - 1, x1 + 2):
            if v.free(x, y1 + 1):
                pl.put(x, y1 + 1, M('snow', 8.4 if x < x1 else 7.0, 0.9))
    if kind == 'dim':
        strength, radius = 1.0, 5.0
    return Light(cx, ly, radius, strength, n, seed, depth, tint=0.9 if kind != 'dim' else 0.5,
                 box=(x0, y0, x1, y1))


def door(v, x0, y0, x1, y1, wood='red', wreath=True, plane=None):
    """A front door x0..x1, y0..y1 (to the step), panelled, with a wreath at eye level
    and a lit transom over it."""
    pl = plane or v.base
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            if y == y0:
                pl.put(x, y, M('pane', 6.0, 1.0) if x0 < x < x1 else M('timber', 1.6, 0.4))
            elif x in (x0, x1):
                pl.put(x, y, M('timber', 1.6, 0.4))
            else:
                pl.put(x, y, M(wood, 3.2 + (0.6 if x == x0 + 1 else 0) - 0.03 * (y - y0), 0.7))
    if wreath:
        cx = (x0 + x1) / 2
        wy = y0 + 3
        for (dx, dy) in ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)):
            x = int(round(cx + dx - (0.5 if (x1 - x0) % 2 else 0)))
            pl.put(x, wy + dy, M('green', 4.2 if dy < 0 else 3.0, 0.6))
        pl.put(int(round(cx - (0.5 if (x1 - x0) % 2 else 0))), wy + 1, M('red', 6.4, 0.6))


def snowman(v, x, ground, plane=None):
    """A small snowman on the street, its left end at column x, standing on `ground`: two
    balls of snow lit from the left, coal eyes and button, a carrot nose, a green scarf
    and a red knitted hat with a white bobble (bright, so it reads against a dark wall)."""
    pl = plane or v.base
    rows = [  # bottom up: (dx, ramp, step)
        [(1, 'snow', 7.6), (2, 'snow', 7.0), (3, 'snow', 6.0)],
        [(0, 'snow', 8.6), (1, 'snow', 9.0), (2, 'snow', 8.2), (3, 'snow', 7.2), (4, 'snow', 6.0)],
        [(0, 'snow', 9.2), (1, 'snow', 9.8), (2, 'iron', 1.0), (3, 'snow', 7.8), (4, 'snow', 6.4)],
        [(0, 'green', 5.4), (1, 'green', 6.2), (2, 'green', 5.4), (3, 'green', 4.4)],
        [(1, 'snow', 10.4), (2, 'snow', 9.8), (3, 'snow', 8.4), (4, ('c', '#E8782A'))],
        [(1, 'iron', 0.8), (2, 'snow', 10.6), (3, 'iron', 0.8)],
        [(1, 'red', 6.8), (2, 'red', 7.4), (3, 'red', 5.8)],
        [(2, 'snow', 11.0)],
    ]
    for j, row in enumerate(rows):
        for item in row:
            dx = item[0]
            p = C(item[1][1]) if isinstance(item[1], tuple) else M(item[1], item[2], 0.7)
            pl.put(x + dx, ground - j, p)
    pl.put(x, ground - 2, M('green', 4.0, 0.6))      # the scarf's end hangs down


def street_lamp(v, x, ground, top, n, seed=4, plane=None):
    """A gas street lamp: an iron post from the ground to a lantern at `top`, the lantern a
    glass box with a bright mantle, a snow cap on its roof, and a red ribbon on the post.
    Returns its Light."""
    pl = plane or v.base
    for y in range(top + 5, ground + 1):
        pl.put(x, y, M('iron', 2.4 if y < ground - 1 else 3.2, 0.6))
    pl.put(x - 1, ground, M('iron', 2.0, 0.5))
    pl.put(x + 1, ground, M('iron', 1.4, 0.5))
    # lantern: roof, glass with the mantle, base
    pl.put(x, top - 1, M('snow', 10.0, 0.9))
    for xx in (x - 1, x, x + 1):
        pl.put(xx, top, M('iron', 3.0, 0.6))
    pl.put(x - 2, top + 1, M('iron', 2.4, 0.5))
    pl.put(x + 2, top + 1, M('iron', 2.4, 0.5))
    for yy in (top + 1, top + 2, top + 3):
        for xx in (x - 1, x, x + 1):
            if xx == x and yy in (top + 2,):
                pl.put(xx, yy, M('flame', 3.8, 0.35))
            else:
                pl.put(xx, yy, M('flame', 2.0 if yy != top + 3 else 1.4, 0.35))
    for xx in (x - 1, x, x + 1):
        pl.put(xx, top + 4, M('iron', 2.6, 0.5))
    # a red ribbon tied round the post
    ry = top + 7
    pl.put(x, ry, M('red', 6.6, 0.6))
    pl.put(x + 1, ry + 1, M('red', 5.0, 0.6))
    pl.put(x - 1, ry + 1, M('red', 4.0, 0.6))
    return Light(x, top + 2, 11.0, 2.4, n, seed, 0.45, tint=1.2, box=(x - 2, top - 1, x + 2, top + 4))


BULBS = ('#FF5A4A', '#FFD25A', '#62D27A', '#5AA8FF', '#FF8AD0')


def string_lights(points, n, seed=6, colours=BULBS, period=2):
    """Coloured bulbs at `points` along an eave or a gable, each its own colour in turn,
    glowing bright and dim `period` times a loop in a slow chase (every third bulb
    together). Returns n frames (a light layer)."""
    out = [dict() for _ in range(n)]
    for j, (x, y) in enumerate(points):
        c = colours[(j + seed) % len(colours)]
        ph = (j % 3) / 3
        for k in range(n):
            b = 0.5 + 0.5 * math.cos(2 * math.pi * (period * k / n + ph))
            out[k][(x, y)] = c if b > 0.45 else wk.mix(c, '#000000', 0.5)
    return out


# ---- side-gabled stone houses (the eaves to the street), as in old French towns

# Painted tin roofs and weathered copper the kit lacks.
wk.RAMPS.setdefault('tinred', ['#1A0606', '#280A0A', '#3A0E0E', '#4E1412', '#641A16', '#7A221A', '#922C20',
                               '#AA3826', '#C2462E', '#D85838'])
wk.RAMPS.setdefault('tingreen', ['#061410', '#0A1E17', '#0E2A20', '#13362A', '#194434', '#20523E', '#286248',
                                 '#327254', '#3E8462', '#4C9670'])
wk.RAMPS.setdefault('copper', ['#081816', '#0C221F', '#112E2A', '#173B35', '#1E4942', '#26584F', '#30695E',
                               '#3C7B6E', '#4A8E7F', '#5AA290', '#6CB6A2'])
wk.RAMPS.setdefault('fieldstone', ['#110F12', '#19161A', '#221E22', '#2C272B', '#373135', '#433C3F', '#51494A',
                                   '#605657', '#716665', '#847876', '#9A8D89'])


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
    dormers' Lights; chimney_tops lists where their smoke leaves."""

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
        icicles(v, x0 - self.overhang, x1 + self.overhang, eave + 1, seed=self.seed, longest=2, plane=pl)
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
        return Light(cx, (top + base) / 2 + 1, 2.0 + 2 * a, 1.0, n, self.seed + i * 3 + 1, 0.8, tint=0.5,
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
    return Light(cx, cy, radius, strength, n, seed, depth, tint=0.8, box=(x0, y0, x1, y1))


def garland(v, x0, x1, y, bows=True, plane=None):
    """A fir garland swagged under row y from x0 to x1: dips between hooks every 4 columns,
    dark needles lit a shade at the top, a red bow at each end."""
    pl = plane or v.base
    for x in range(x0, x1 + 1):
        u = (x - x0) % 4
        dip = 1 if u in (1, 2) else 0
        pl.put(x, y + dip, M('green', 4.4 if u != 2 else 3.4, 0.7))
        if dip:
            pl.put(x, y, M('green', 2.6, 0.5))
    if bows:
        for x in (x0, x1):
            pl.put(x, y, M('red', 6.4, 0.6))
            pl.put(x, y + 1, M('red', 4.6, 0.6))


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
    garland(v, x0, x1, y0 - 1, plane=pl)
    wx = (x0 + (dx0 if door and dx0 > x0 + 3 else x1)) / 2
    return Light(wx, (y0 + y1) / 2, 7.0, 1.6, n, seed, 0.8, tint=0.9, box=(x0, y0, x1, y1))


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
    return Light(lx, y + 5, 9.0, 2.0, n, seed, 0.6, tint=1.1, box=(lx - 1, y + 2, lx + 1, y + 6))
