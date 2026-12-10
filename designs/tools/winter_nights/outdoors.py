"""Outdoor evenings in the Winter Nights series: the pieces the outdoor designs
(winter-solstice, skating-pond, sledding-hill) share on top of winter_kit.

The sky: the kit's dusk pressed down to a picture's own horizon, a warm glow and
sun pillar that breathe as a `light` layer, stars that come out one at a time,
a young crescent moon, the evening planet, thin clouds lit from below. The land:
the low sun's light and the long shadows it throws toward the viewer, and frost
glinting where the light falls. Life: birds wheeling in a little flock. Lamplight
and houses: a lantern on a post with its flickering flame and the light it pools
on the snow, a snowy cottage with lit windows and a chimney, steam from a cup.

Every function takes a winter_kit Version (v) or returns n frames of
{(x, y): '#rrggbb'} for v.anim().
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winter_kit as wk  # noqa: E402
from winter_kit import M, C, N, mix, rgb, noise, lum  # noqa: E402


def breath(n, depth=0.12, seed=0.0):
    """A slow swell once a loop: 1 at its brightest, 1 - depth at its dimmest; seed shifts it."""
    def f(k):
        if k is None:
            return 1.0
        u = k / n
        return 1.0 - depth * (0.5 - 0.5 * math.cos(2 * math.pi * (u + seed)))
    return f


# ---- the sky

def dusk_stops(horizon, stops=wk.SKY_DUSK, top=26, last=58):
    """The kit's dusk sky with everything below the shared top rows pressed into
    top..horizon, so its warm band reaches the horizon of a picture whose land starts
    above the bottom of the panel. Stops past `last` are left to the sun's own glow."""
    kept = [(y, c) for y, c in stops if y <= last]
    end = kept[-1][0]
    return [(y if y <= top else top + (y - top) * (horizon - top) / (end - top), c) for y, c in kept]


def sky_colour(stops, x, y, glow=None, k=None):
    """The sky at (x, y): the stops' gradient, plus a warm glow around the sun
    glow = (gx, gy, rx, ry, colour, strength(k), pillar): pillar (0..1) adds a sun
    pillar, the column of light ice crystals raise above a winter sun."""
    c = wk.stops_colour(stops, y)
    if glow:
        gx, gy, rx, ry, gc, s = glow[:6]
        a = s(k) if callable(s) else s
        d = math.hypot((x - gx) / rx, (y - gy) / ry)
        if d < 1:
            c = mix(c, gc, min(1.0, a * (1 - d) ** 1.7))
        pillar = glow[6] if len(glow) > 6 else 0
        if pillar and y < gy:
            w = max(0.0, 1 - abs(x - gx) / 1.6)
            h = max(0.0, 1 - (gy - y) / (pillar * 30.0))
            if w > 0 and h > 0:
                c = mix(c, '#FFE6B0', min(1.0, 0.55 * a * w * h ** 1.3))
    return c


def paint_sky(v, stops, y1=N - 1, glow=None):
    """The sky in the backdrop, rows 0..y1, as it is in frame 0."""
    for y in range(0, y1 + 1):
        for x in range(N):
            v.back.put(x, y, C(sky_colour(stops, x, y, glow, 0)))


def breathing_sky(v, stops, glow, y_max, covered):
    """The sky pixels the breathing glow changes from frame to frame: a `light` layer
    of only those pixels, never near the clock on the face."""
    out = [dict() for _ in range(v.n)]
    gx, gy, rx, ry = glow[:4]
    for y in range(max(0, int(gy - ry) - 1), y_max + 1):
        for x in range(max(0, int(gx - rx) - 1), min(N, int(gx + rx) + 2)):
            if (x, y) in covered or (not v.art and wk.near_calm(x, y)):
                continue
            cs = [sky_colour(stops, x, y, glow, k) for k in range(v.n)]
            if len(set(cs)) > 1:
                for k in range(v.n):
                    out[k][(x, y)] = cs[k]
    return out


def stars_coming_out(n, points, seed=13, colours=('#FFFFFF', '#E4EAFF', '#AEB8E0', '#6E78A8'), show=0.7):
    """Stars that come out one at a time across the loop: star i rises from nothing to
    full at its own frame (spread evenly over the loop), holds a twinkle, and sinks
    again, showing for `show` of the loop. Returns n frames."""
    rnd = random.Random(seed)
    order = list(range(len(points)))
    rnd.shuffle(order)
    out = [dict() for _ in range(n)]
    span = max(3, int(round(n * show)))
    for rank, i in enumerate(order):
        x, y = points[i]
        start = int(round(rank * n / max(1, len(points))))
        for j in range(span):
            k = (start + j) % n
            u = j / (span - 1)
            env = math.sin(math.pi * u) ** 0.7     # rise, hold, sink
            tw = 0.85 + 0.15 * math.cos(2 * math.pi * (j / 3.0 + rnd.random() * 0.2))
            lv = env * tw
            c = colours[0] if lv > 0.8 else colours[1] if lv > 0.55 else colours[2] if lv > 0.3 else colours[3]
            out[k][(x, y)] = c
    return out


def sky_lum(stops, glow, x, y):
    return lum(rgb(sky_colour(stops, x, y, glow, 0)))


def faint_stars(v, pts, amount=0.4):
    """Faint stars that are simply there, between the ones coming out: the backdrop's sky
    nudged toward starlight at each point."""
    for (x, y) in pts:
        b = v.back.get(x, y)
        if b and b[0] == 'c':
            v.back.put(x, y, C(mix(b[1], '#C8D0F0', amount)))


CRESCENT = [
    "......+.",
    ".......#",
    ".......#",
    "......##",
    ".....##.",
    "...###..",
    ".++.....",
]


def crescent(v, x0, y0, rows=CRESCENT):
    """A young moon two days old, its lit limb toward the set sun (lower right), the
    rest of its disc faint with earthshine, a soft halo around it."""
    pts = {(x0 + i, y0 + j): ch for j, r in enumerate(rows) for i, ch in enumerate(r) if ch != '.'}
    cx = x0 + 3.6
    cy = y0 + 2.4
    for y in range(y0 - 3, y0 + len(rows) + 3):
        for x in range(x0 - 3, x0 + len(rows[0]) + 3):
            b = v.back.get(x, y)
            if not b or b[0] != 'c' or (x, y) in pts:
                continue
            d = math.hypot(x - cx, y - cy)
            if d <= 3.9:
                v.back.put(x, y, C(mix(b[1], '#4A5288', 0.32)))       # the old moon in the new moon's arms
            elif d <= 6.5:
                v.back.put(x, y, C(mix(b[1], '#8E96C8', 0.16 * (1 - (d - 3.9) / 2.6))))
    for (x, y), ch in pts.items():
        v.back.put(x, y, C(wk.MOON[0] if ch == '#' else wk.MOON[2]))


def planet_frames(n, x, y):
    """The evening planet: a steady bright point whose four-way glint breathes."""
    out = []
    for k in range(n):
        u = 0.5 + 0.5 * math.cos(2 * math.pi * k / n)
        d = {(x, y): '#FFF8E8'}
        if u > 0.35:
            arm = '#C8C4D8' if u > 0.7 else '#7E7EA8'
            for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                d[q] = arm
        out.append(d)
    return out


def cloud_streaks(v, stops, streaks):
    """Long thin clouds high in the dusk, still lit rose-gold from below by the sun that
    has set for the ground: each streak (x0, x1, y) one row tall, tapering to nothing
    at both ends; streaks a row apart read as one bank."""
    for (x0, x1, y) in streaks:
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            body = math.sin(math.pi * t) ** 0.5
            if body < 0.3:
                continue
            sky = wk.stops_colour(stops, y)
            warm = max(0.0, min(1.0, (y - 14) / 14.0))       # lower streaks catch more of the sun
            lit = mix('#6A4E86', '#E08C8A', warm)
            v.back.put(x, y, C(mix(sky, lit, 0.62 * body)))


# ---- life and light on the land

def wheeling_birds(n, cx, cy, rx, ry, flock=((0, 0),), phase=0.0, colour='#141220', flap=4, clear=()):
    """Birds circling lazily on an ellipse (centre, radii) as a little flock: each keeps
    its offset from the first (jackdaws fly in pairs), so they never run into one another,
    their wings beating up and down out of step (`flap` frames a beat). A closed path,
    so the loop is seamless. `clear`: pixels a bird must never cross (the stones), checked
    rather than clipped, since a clipped bird reads as a speck. Returns n frames."""
    up = ((-1, -1), (0, 0), (1, -1))       # a V
    down = ((-1, 1), (0, 0), (1, 1))       # wings swept down
    out = [dict() for _ in range(n)]
    for k in range(n):
        a = 2 * math.pi * (k / n + phase)
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        for b, (ox, oy) in enumerate(flock):
            xi, yi = int(round(x + ox)), int(round(y + oy))
            pose = up if ((k + b * flap // 2 + b) // (flap // 2)) % 2 == 0 else down
            for dx, dy in pose:
                p = (xi + dx, yi + dy)
                if p in clear or not 0 <= p[0] < N:
                    raise ValueError(f'a bird crosses a stone or leaves the panel at {p}, frame {k}')
                out[k][p] = colour
    return out


def low_sun_light(footprints, horizon, sun_x, spread=tuple(range(-5, 6)), y1=N - 1):
    """How much of the low sun reaches each ground pixel (0..1): light comes along the
    ground straight from the sun, so a stone's shadow runs from its footprint
    (x0, x1, base_y) toward the viewer, widening away from the sun as the ground
    nears. Sampled across the sun's width (`spread`, half-pixel steps) for soft edges."""
    lit = {}
    for y in range(horizon, y1 + 1):
        for x in range(N):
            got = 0
            for s in spread:
                vx = sun_x + s * 0.5
                r = (x + 0.5 - vx) / (y - horizon + 0.5)
                hit = False
                for (x0, x1, base) in footprints:
                    if y <= base:
                        continue
                    db = base - horizon + 0.5
                    if (x0 - vx) / db <= r <= (x1 + 1 - vx) / db:
                        hit = True
                        break
                got += 0 if hit else 1
            lit[(x, y)] = got / len(spread)
    return lit


def frost_glints(n, lit, area, count=7, seed=19):
    """Frost catching the last light: points where the sun reaches the snow, each glinting
    for two frames once a loop."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    cands = [(x, y) for (x, y), a in lit.items() if a > 0.6 and x0 <= x <= x1 and y0 <= y <= y1]
    pts = []
    rnd.shuffle(cands)
    for p in cands:
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 4 for q in pts):
            pts.append(p)
        if len(pts) >= count:
            break
    return wk.glints(n, pts, seed=seed, colour='#FFF0D8', on=2)


# ---- lamplight and houses

STEAM = ('#F2F4FA', '#C8CEDE', '#9AA2BC', '#6E7694')     # bright .. faint


def lantern_post(v, x, base, height, big=False, iron=2.2):
    """A lamp post on the snow: an iron post and a lantern on top with a snow cap.
    Returns (glass pixels, (cx, cy) the flame's centre). The glass is left empty: the
    flame is a light layer (lantern_flames) so it can flicker."""
    pl = v.base
    top = base - height
    glass = []
    if big:
        rows = [(top, (0,)), (top + 1, (-1, 0, 1)), (top + 2, (-2, -1, 0, 1, 2))]
        for y, xs in rows:
            for dx in xs:
                pl.put(x + dx, y, M('slate', iron + (1.2 if dx < 0 else 0.4), 0.8))
        for dx in (-1, 0, 1):
            pl.put(x + dx, top - 1, M('snow', 8.0, 0.9))
        for y in range(top + 3, top + 6):
            pl.put(x - 2, y, M('slate', iron + 0.8, 0.9))
            pl.put(x + 2, y, M('slate', iron, 0.9))
            glass += [(x + dx, y) for dx in (-1, 0, 1)]
        for dx in (-2, -1, 0, 1, 2):
            pl.put(x + dx, top + 6, M('slate', iron + 0.6, 0.8))
        for dx in (-1, 0, 1):
            pl.put(x + dx, top + 7, M('slate', iron, 0.7))
        post0 = top + 8
        cy = top + 4
    else:
        pl.put(x, top, M('slate', iron + 0.6, 0.8))
        for dx in (-1, 0, 1):
            pl.put(x + dx, top + 1, M('slate', iron + (0.8 if dx < 0 else 0.2), 0.8))
        pl.put(x, top - 1, M('snow', 7.6, 0.9))
        for y in (top + 2, top + 3):
            pl.put(x - 1, y, M('slate', iron + 0.6, 0.9))
            pl.put(x + 1, y, M('slate', iron, 0.9))
            glass.append((x, y))
        for dx in (-1, 0, 1):
            pl.put(x + dx, top + 4, M('slate', iron + 0.3, 0.8))
        post0 = top + 5
        cy = top + 2.5
    for y in range(post0, base + 1):
        pl.put(x, y, M('slate', iron + 0.4, 0.7))
    return glass, (x, cy)


def lantern_flames(n, glass, fl, centre):
    """A lantern's glass, lit from inside: brightest at the flame, warming and dimming
    with the flicker fl(k). Returns n frames (a `light` layer)."""
    cx, cy = centre
    out = []
    for k in range(n):
        f = fl(k)
        d = {}
        for (x, y) in glass:
            r = math.hypot(x - cx, (y - cy) * 1.2)
            lv = f - 0.18 * r
            d[(x, y)] = wk.LAMP[0] if lv > 0.92 else wk.LAMP[1] if lv > 0.8 else wk.LAMP[2] if lv > 0.66 \
                else wk.LAMP[3]
        out.append(d)
    return out


def lamplight(v, centre, radius, strength, fl, tint=1.0, squash=1.15):
    """Light a lantern or a lit window throws on what is near it: ramp steps added
    (wk.glow) and the lamplight tint, both breathing with fl(k) (None: steady)."""
    cx, cy = centre
    v.lights.append(wk.glow(cx, cy, radius, strength, fl, squash))
    v.tints.append((wk.glow(cx, cy, radius, tint, fl, squash), wk.LAMPLIGHT))


def cottage(v, x0, x1, base, wall_h, roof_h, windows=(), door=None, chimney=None, wall='timber', seed=0):
    """A small cottage seen from the gable end: timber walls, a steep roof deep in snow
    with icicles at the eaves, lit windows (x0, y0, x1, y1) and an optional door
    (x, width) and chimney (x). Returns (window centres, chimney top or None)."""
    pl = v.base
    wall_top = base - wall_h + 1
    cx = (x0 + x1) / 2
    for y in range(wall_top, base + 1):
        for x in range(x0, x1 + 1):
            if not v.free(x, y):
                continue
            board = 0.5 if (x - x0) % 3 == 0 else 0.0
            pl.put(x, y, M(wall, 2.6 + board - (0.6 if x > cx + 1 else 0), 0.8))
    chim = None
    if chimney is not None:
        cy0 = wall_top - roof_h - 1
        for y in range(cy0, wall_top - 1):
            for x in (chimney, chimney + 1):
                if v.free(x, y):
                    pl.put(x, y, M('brick', 3.0 if x == chimney else 2.0, 0.8))
        if v.free(chimney, cy0 - 1):
            pl.put(chimney, cy0 - 1, M('snow', 7.6, 0.9))
            pl.put(chimney + 1, cy0 - 1, M('snow', 6.6, 0.9))
        chim = (chimney + 0.5, cy0 - 1)
    half = (x1 - x0) / 2 + 1
    for i in range(roof_h + 1):
        y = wall_top - 1 - i
        w = half * (1 - i / (roof_h + 0.6))
        for x in range(int(math.floor(cx - w)), int(math.ceil(cx + w)) + 1):
            if not v.free(x, y):
                continue
            edge = abs(x - cx) > w - 1.2
            lit = x < cx
            pl.put(x, y, M('snow', (8.6 if lit else 6.6) + (0.8 if edge else 0) - 0.15 * (roof_h - i), 0.9))
    for x in range(x0 - 1, x1 + 2):
        if noise(x, base, seed + 3) < 0.4 and v.free(x, wall_top):
            pl.put(x, wall_top, M('ice', 7.0, 0.9))       # icicles under the eaves
    centres = []
    for (wx0, wy0, wx1, wy1) in windows:
        centres.append(wk.lit_window(v, wx0, wy0, wx1, wy1, mullion=(wx1 - wx0 >= 3)))
    if door:
        dx, dw = door
        for y in range(base - 4, base + 1):
            for x in range(dx, dx + dw):
                pl.put(x, y, M('timber', 1.4, 0.6))
    return centres, chim


def steam(n, x, y, height, strands=((0, 0.0, 1.0),), amp=0.8, speed=1, period=8, gap=8, gap_len=2,
          lean=0.0, palette=STEAM):
    """Thin wavy strands of steam rising from (x, y): each strand is (dx, phase, share of
    `height` it reaches). The bends and gaps drift up `speed` rows a frame, so n * speed
    must be a multiple of `period` and `gap`. Faint where it leaves the cup, brightest a
    little above, fading out at its top."""
    travel = n * speed
    if travel % period or travel % gap:
        raise ValueError('steam must loop: travel must be a multiple of period and gap')
    out = [dict() for _ in range(n)]
    for (dx, ph, share) in strands:
        top = max(2, int(round(height * share)))
        for k in range(n):
            for h in range(top):
                u = h - k * speed
                if math.floor(u + ph * gap) % gap < gap_len:
                    continue
                a = amp * (0.3 + 0.7 * h / max(1, height - 1))
                xx = int(round(x + dx + lean * h + a * math.sin(2 * math.pi * (u / period + ph))))
                t = h / max(1, top - 1)
                i = 2 if t < 0.15 else 1 if t < 0.35 else 0 if t < 0.55 else 1 if t < 0.75 else 2 if t < 0.9 else 3
                out[k][(xx, y - h)] = palette[i]
    return out
