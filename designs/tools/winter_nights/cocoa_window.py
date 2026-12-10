"""cocoa-window: a mug of cocoa on a deep windowsill on a snowy night, seen close.
A big red mug with a white snowflake on it holds cocoa topped with marshmallows
and a candy cane; steam curls up from it past the right side of the window. A
cookie waits on a little plate, and a book lies face down beside it. At the
left a ginger cat sits on the sill with its back to the room, ears up,
watching the snow, and its tail hangs over the edge of the sill and flicks.
Beyond the glass the snow falls steadily past a street lamp and the lit
windows of the houses across the street. A string of fairy lights runs along
the bottom of the window, twinkling, and a chunky knitted blanket is thrown
over the front of the sill at the right. Lamplight from the room warms the
sill, the mug and the cat. The art version fills the big upper pane too: the moon,
twinkling stars, snow across the whole glass, and fairy lights looped along
the top."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, N, near_calm, mix  # noqa: E402
import indoors  # noqa: E402

SLUG = 'cocoa-window'
FRAMES = 16
SPEED = 180
META = {"title": "Cocoa by the Window", "category": "everyday",
        "description": "A steaming mug of cocoa sits on a windowsill while a cat watches the snow fall and "
                       "flicks its tail. #cocoa #snow #pixelart"}

WIN = indoors.Window(4, -4, 59, 42, casing=4, rails=((26, 28), (41, 42)), ramp='timber', base=3.0)
SILL_BACK, SILL_NOSE = 43, 52
LAMP_AT = (78, 22)      # the room's lamp, off the panel to the right


def room_light(x, y, k):
    return wk.glow(*LAMP_AT, 90, 3.2)(x, y, k)


# ---- outside

STREET_LAMP = (24, 30)


def street(v, glass):
    """The far side of the street through the lower sash: two houses with lit windows,
    a pine, snow on the ground, and a street lamp whose light pools on the snow under it
    (and warms the flakes falling past it)."""
    lower = {p for p in glass if p[1] > 28}
    tmp = indoors.roofline(v, lower, [(12, 22, 35, 31, ((15, 37, 2, 2), (19, 37, 2, 2))),
                                      (34, 47, 34, 29, ((37, 36, 2, 2), (42, 36, 3, 2)))],
                           ground_y=40, pines=((30, 40, 9, 6),), dim=1.0)
    lx, ly = STREET_LAMP
    for y in range(ly + 1, 41):
        v.base.put(lx, y, M('stone', 2.0, 0.2))
    v.base.put(lx - 1, ly, C('#3A3440'))
    v.base.put(lx + 1, ly, C('#3A3440'))
    v.base.put(lx, ly - 1, C('#3A3440'))
    v.base.put(lx, ly, C(wk.LAMP[1]))
    v.base.put(lx, ly + 1, C(wk.LAMP[3]))
    # its pool of light on the snow under it
    for (x, y) in lower:
        if y >= 40 and abs(x - lx) <= 6:
            p = v.base.get(x, y)
            if p and p[0] == 'm' and p[1] == 'snow':
                v.base.put(x, y, M('snow', p[2] + 2.2 * (1 - abs(x - lx) / 7), p[3]))
    return tmp


# ---- the cat

CAT = ["..#.........#....",
       "..##.......##....",
       ".###.......###...",
       ".####.....####...",
       ".#############...",
       "###############..",
       "###############..",
       "###############..",
       "###############..",
       ".#############...",
       "..###########....",
       "...#########.....",
       "...#########.....",
       "..###########....",
       "..###########....",
       ".#############...",
       ".#############...",
       ".##############..",
       "###############..",
       "################.",
       "################.",
       "################.",
       "#################",
       "#################",
       ".###############."]
CAT_X0, CAT_Y0 = 1, 26
CAT_BASE = CAT_Y0 + len(CAT) - 1
CAT_HEAD = CAT_Y0 + 10       # the first row of its neck


def cat(v):
    """A ginger tabby seen from behind, sitting on the sill: a round head with its ears
    up, a short neck, a pear of a body wide at the haunches, darker stripes curving round
    its back and the back of its head, lit from the room on the right."""
    pl = v.base
    px = {(CAT_X0 + i, CAT_Y0 + j) for j, row in enumerate(CAT) for i, ch in enumerate(row) if ch == '#'}
    for (x, y) in px:
        row = [a for (a, b) in px if b == y]
        lo, hi = min(row), max(row)
        mid = (lo + hi) / 2
        u = (x - mid) / max(1.0, (hi - lo) / 2)
        st = 6.2 + 1.2 * u
        if (x + 1, y) not in px:
            st += 1.2      # the rim the lamp catches
        if (x - 1, y) not in px:
            st -= 0.7
        if (x, y - 1) not in px:
            st += 0.5
        ear = y < CAT_Y0 + 4
        if ear and (x, y - 1) not in px:
            st -= 0.6
        head = y < CAT_HEAD
        arc = y + 0.12 * (x - mid) ** 2
        if not head and y >= CAT_HEAD + 2 and abs(u) < 0.8 and int(arc) % 3 == 0:
            st -= 1.2
        if head and not ear and y in (CAT_Y0 + 5, CAT_Y0 + 7) and abs(x - mid) <= 2:
            st -= 1.1
        if y == CAT_HEAD and abs(u) < 0.9:
            st -= 0.8     # the shadow under the head
        pl.put(x, y, M('gingerbread', st, 0.9))
    return px


TAIL_POSES = [0.55, 0.65, 0.7, 0.65, 0.5, 0.1, -0.55, -0.85, -0.6, -0.1, 0.3, 0.5, 0.55, 0.5, 0.45, 0.5]


def tail_frames(v, n):
    """The tail: from the cat's hip along the sill, over its edge and hanging down; the
    lower half curls to one side and the other, a slow sway with one quick flick."""
    out = []
    root = (CAT_X0 + 15, CAT_BASE - 1)
    for k in range(n):
        bend = TAIL_POSES[k % len(TAIL_POSES)]
        pts = []
        x, y = root
        ang = math.radians(25)              # first along the sill, toward the front
        length = 16.0
        s = 0.0
        while s < length:
            t = s / length
            if y >= SILL_NOSE - 0.5:
                target = math.radians(90 - 150 * bend * max(0.0, (t - 0.25) / 0.75) ** 1.6)
                ang += (target - ang) * 0.35
            else:
                ang = math.radians(25 + 50 * min(1.0, s / 3.0))
            pts.append((x, y, t))
            x += 0.5 * math.cos(ang)
            y += 0.5 * math.sin(ang)
            s += 0.5
        d = {}
        for (px_, py_, t) in pts:
            r = 1.2 - 0.4 * t
            for yy in range(int(py_ - 2), int(py_ + 3)):
                for xx in range(int(px_ - 2), int(px_ + 3)):
                    dd = math.hypot(xx - px_, yy - py_)
                    if dd <= r:
                        band = int(t * 16) % 4 == 3
                        lit = xx >= px_
                        st = 6.0 + (1.0 if lit else -0.6) - (1.4 if band else 0) - (1.0 if t > 0.9 else 0)
                        key = (xx, yy)
                        if key not in d or d[key][0] > dd:
                            d[key] = (dd, st)
        out.append({p: v.colour(M('gingerbread', st, 0.9), p[0], p[1], k) for p, (_, st) in d.items()})
    return out


# ---- the mug of cocoa

MUG_X0, MUG_X1, MUG_TOP, MUG_BOT = 47, 60, 35, 50
FLAKE = ["...x...", ".x.x.x.", "..xxx..", "xxxxxxx", "..xxx..", ".x.x.x.", "...x..."]


def mug(v):
    """A big red mug with its handle to the left: a white snowflake on its front and a
    band of white dots near the rim and the foot; cocoa inside under marshmallows, and
    a candy cane hooked over the rim."""
    pl = v.base
    cx = (MUG_X0 + MUG_X1) / 2
    hw = (MUG_X1 - MUG_X0) / 2
    for y in range(MUG_TOP + 1, MUG_BOT + 1):
        for x in range(MUG_X0, MUG_X1 + 1):
            if y == MUG_BOT and x in (MUG_X0, MUG_X1):
                continue
            u = (x - cx) / hw
            st = 6.0 + 1.6 * u
            if x == MUG_X1:
                st -= 0.6
            if x == MUG_X0:
                st -= 0.6
            if y == MUG_BOT:
                st -= 1.6
            pl.put(x, y, M('red', st, 0.9))
    # the rim: a red ring round the cocoa, seen from a little above
    for x in range(MUG_X0, MUG_X1 + 1):
        pl.put(x, MUG_TOP, M('red', 7.2 + 1.0 * (x - cx) / hw, 0.9))
    for x in range(MUG_X0 + 1, MUG_X1):
        pl.put(x, MUG_TOP + 1, M('fur', 3.2 + 0.8 * (x - cx) / hw, 0.7))     # cocoa
    pl.put(MUG_X0 + 1, MUG_TOP - 1, M('red', 6.6, 0.9))
    for x in range(MUG_X0 + 2, MUG_X1 - 1):
        pl.put(x, MUG_TOP - 1, M('red', 7.6 + 0.8 * (x - cx) / hw, 0.9))
    pl.put(MUG_X1 - 1, MUG_TOP - 1, M('red', 7.6, 0.9))
    # marshmallows on the cocoa
    for (mx, my) in ((50, MUG_TOP - 1), (53, MUG_TOP - 2), (56, MUG_TOP - 1)):
        for dx in (0, 1):
            for dy in (0, 1):
                pl.put(mx + dx, my + dy, M('icing', (7.0 if dy == 0 else 5.6) + (0.6 if dx else 0), 0.9))
    # the white pattern
    for j, row in enumerate(FLAKE):
        for i, ch in enumerate(row):
            if ch == 'x':
                pl.put(int(cx) - 3 + i + 1, 39 + j, M('icing', 6.2 + 0.8 * (i - 3) / 3, 0.9))
    for x in range(MUG_X0 + 1, MUG_X1, 2):
        pl.put(x, MUG_TOP + 2, M('icing', 5.6 + 0.8 * (x - cx) / hw, 0.9))
        pl.put(x, MUG_BOT - 2, M('icing', 5.4 + 0.8 * (x - cx) / hw, 0.9))
    # the handle, a chunky loop on the left
    hx, hy = MUG_X0 - 0.5, 42.5
    for y in range(37, 49):
        for x in range(MUG_X0 - 5, MUG_X0):
            e = math.hypot((x - hx) / 4.2, (y - hy) / 5.2)
            if 0.62 <= e <= 1.0:
                pl.put(x, y, M('red', 5.2 + (0.9 if y < hy else -0.4) - (0.8 if e > 0.9 else 0), 0.9))
    # the candy cane: a striped crook hooked over the back of the rim
    cane = [(50, 34), (50, 33), (50, 32), (50, 31), (50, 30), (50, 29), (49, 28), (48, 28), (47, 29), (47, 30)]
    for i, (x, y) in enumerate(cane):
        white = (i // 1) % 2 == 0
        pl.put(x, y, M('icing', 7.0, 0.9) if white else M('red', 7.6, 0.9))
        if i < 6:
            pl.put(x + 1, y, M('icing', 5.6, 0.9) if not white else M('red', 6.0, 0.9))


def steam_frames(v, n, avoid_calm):
    """Thin strands of steam curling up from the cocoa and drifting right, beside the
    clock: faint as they leave the cup, palest a little above, fading out at the top;
    the glass shows through them."""
    strands = ((53.5, 0.0, 22), (56.0, 0.45, 15))
    period, gap, gap_len = 16, 8, 2
    out = [dict() for _ in range(n)]
    for (x0, ph, height) in strands:
        for k in range(n):
            for h in range(height):
                u = h - k
                if math.floor(u + ph * gap) % gap < gap_len:
                    continue
                a = 1.5 * (0.3 + 0.7 * h / height)
                x = int(round(x0 + 0.17 * h + a * math.sin(2 * math.pi * (u / period + ph))))
                y = MUG_TOP - 3 - h
                if avoid_calm and near_calm(x, y):
                    continue
                t = h / max(1, height - 1)
                alpha = 0.3 if t < 0.1 else 0.68 if t < 0.45 else 0.5 if t < 0.75 else 0.28
                p = v.base.get(x, y) or v.back.get(x, y)
                under = v.colour(p, x, y, k) if p else '#101830'
                out[k][(x, y)] = mix(under, '#FFF0DC', alpha)
    return out


# ---- the plate, the cookie and the book

def plate_and_cookie(v, cx, y):
    pl = v.base
    for yy in range(y - 1, y + 2):
        for x in range(cx - 7, cx + 8):
            e = ((x - cx) / 7.2) ** 2 + ((yy - y) / 1.7) ** 2
            if e <= 1.0:
                st = 7.6 if yy == y - 1 else 6.4 if yy == y else 4.8
                if e > 0.75 and yy == y:
                    st = 7.8
                pl.put(x, yy, M('ceramic', st + 0.5 * (x - cx) / 7, 0.9))
    # the cookie, a bite out of its right side
    for yy in range(y - 4, y):
        for x in range(cx - 4, cx + 5):
            e = ((x - cx) / 4.3) ** 2 + ((yy - (y - 2)) / 2.2) ** 2
            bite = math.hypot(x - (cx + 4.2), yy - (y - 3.4)) < 1.6
            if e <= 1.0 and not bite:
                st = 7.6 + 0.8 * (x - cx) / 4 - (1.6 if yy == y - 1 else 0) + (0.6 if yy == y - 4 else 0)
                pl.put(x, yy, M('gingerbread', st, 0.9))
    for (x, yy) in ((cx - 2, y - 3), (cx + 1, y - 2), (cx - 1, y - 1), (cx + 2, y - 4)):
        pl.put(x, yy, M('fur', 1.8, 0.6))


BOOK = ["...SSSSSSS...",
        "..cCCCCCCCc..",
        ".PcCCCCCCCcP.",
        "PPcCCCCCCCcPP",
        "PPccccccccccP"]
BOOK_LEGEND = {'S': M('green', 8.4, 0.9), 'C': M('green', 6.6, 0.9), 'c': M('green', 5.0, 0.9),
               'P': M('wax', 7.6, 0.9)}


def sprite(v, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                v.base.put(x0 + i, y0 + j, legend[ch])


# ---- the knitted blanket over the sill's edge

def blanket(v, x_left, top):
    """A chunky knitted blanket thrown over the front of the sill at the right: a rolled
    fold along the sill's edge, then cream cables running down with darker purl between
    them, and a red band with a row of cream stitches across it."""
    pl = v.base
    for y in range(top, N):
        xl = int(round(x_left + 0.45 * (y - top) + (1.5 if y == top else 0)))
        for x in range(xl, N):
            d = y - top
            col = (x - xl) % 5
            if d <= 1:
                # the fold: a rounded roll catching the light on top
                st = 7.2 if d == 0 else 5.8
                st += 0.4 * math.cos(2 * math.pi * x / 5)
                pl.put(x, y, M('ceramic', st, 0.9))
                continue
            if 6 <= d <= 8:
                ramp, st = 'red', 5.6 + (0.8 if d == 6 else -0.6 if d == 8 else 0)
                if d == 7 and col == 2:
                    ramp, st = 'ceramic', 6.2
            elif col in (3, 4):
                ramp, st = 'ceramic', 3.8 + (0.3 if col == 3 else 0)       # purl between the cables
            else:
                twist = (d + (0 if col else 1)) % 3 == 0
                ramp, st = 'ceramic', 5.6 + (0.9 if col == 1 else 0) + (0.7 if twist else 0)
            if x == xl:
                st -= 1.0
            pl.put(x, y, M(ramp, st, 0.85))


# ---- fairy lights

def fairy_wire(v, pts):
    for (x, y) in pts:
        if v.free(x, y):
            v.base.put(x, y, M('slate', 2.0, 0.4))


def swag(x0, x1, y, sag):
    """Points of a wire hung between x0 and x1 at row y, sagging `sag` px in the middle."""
    out = []
    for x in range(x0, x1 + 1):
        t = (x - x0) / max(1, x1 - x0)
        out.append((x, int(round(y + sag * 4 * t * (1 - t)))))
    return out


def fairy_frames(n, bulbs, seed=5):
    """Each bulb glows brighter and dimmer at its own time; warm white and soft amber."""
    rnd = random.Random(seed)
    out = [dict() for _ in range(n)]
    for i, (x, y) in enumerate(bulbs):
        ph = rnd.random()
        warm = i % 3 == 1
        for k in range(n):
            c = 0.5 + 0.5 * math.cos(2 * math.pi * (k / n + ph))
            step = 0 if c > 0.75 else 1 if c > 0.4 else 2 if c > 0.15 else 3
            out[k][(x, y)] = wk.LAMP[min(len(wk.LAMP) - 1, step + (1 if warm else 0))]
    return out


# ---- the picture

def paint(v):
    glass = WIN.glass()
    indoors.night_sky(v, x0=WIN.x0, x1=WIN.x1, y1=WIN.y1)
    sky_stars = indoors.stars(v, {p for p in glass if p[1] < 26}, 9 if v.art else 4, seed=12, ymax=24)
    if v.art:
        wk.moon(v, 16, 10, 3.4)
    street(v, glass)
    WIN.paint(v)
    indoors.sill(v, SILL_BACK, SILL_NOSE, 0, N - 1, base=3.4)
    # fairy lights along the bottom rail
    low_wire = swag(WIN.x0, WIN.x1, 41, 1)
    fairy_wire(v, low_wire)
    bulbs = [(x, y + 1) for (x, y) in low_wire[2::5]]
    top_bulbs = []
    if v.art:
        for a, b in ((WIN.x0, 22), (22, 41), (41, WIN.x1)):
            w = swag(a, b, 1, 4)
            fairy_wire(v, w)
            top_bulbs += [(x, y + 1) for (x, y) in w[3:-2:4]]
    before = {b: v.base.get(*b) for b in bulbs + top_bulbs}
    cat(v)
    sprite(v, 19, 45, BOOK, BOOK_LEGEND)
    plate_and_cookie(v, 34, 49)
    mug(v)
    indoors.contact_shadow(v, MUG_X0 - 1, MUG_X1 + 1, MUG_BOT + 1)
    blanket(v, 40, SILL_NOSE)
    indoors.contact_shadow(v, 26, 42, 51)
    indoors.contact_shadow(v, CAT_X0, CAT_X0 + 17, CAT_BASE + 1)
    view = {p for p in glass if v.base.get(*p) is None or v.base.get(*p)[0] == 'c'}
    outside = lambda x, y: (x, y) in view  # noqa: E731
    v.lights.append(lambda x, y, k: 0.0 if outside(x, y) else room_light(x, y, k))
    v.tints.append((lambda x, y, k: 0.0 if outside(x, y) else min(0.6, 0.18 * room_light(x, y, k)),
                    wk.LAMPLIGHT))
    tail = tail_frames(v, FRAMES)
    v.anim('tail', tail, lit=False)
    steam = steam_frames(v, FRAMES, not v.art)
    v.anim('steam', steam, lit=False)
    lights = fairy_frames(FRAMES, [b for b in bulbs + top_bulbs if v.base.get(*b) is before[b]])
    v.anim('fairy', lights, role='light', lit=False)
    fall = wk.snowfall(FRAMES, (WIN.x0, 0, WIN.x1, WIN.y1), 40 if v.art else 30, seed=9, speed=1, sway=0.6,
                       calm_ok=v.art)
    lx, ly = STREET_LAMP
    fall = [{p: (mix(c, '#FFD890', 0.45) if math.hypot(p[0] - lx, p[1] - ly) < 7 else c)
             for p, c in f.items() if p in view} for f in fall]
    fall = wk.spaced(fall, [steam, tail, lights])
    v.anim('snow', fall, lit=False)
    if v.art:
        v.anim('stars', wk.twinkle(FRAMES, [p for p in sky_stars if p in view][:8], seed=4), role='light',
               lit=False)


if __name__ == '__main__':
    wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
