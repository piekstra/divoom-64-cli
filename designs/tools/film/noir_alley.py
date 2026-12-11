"""noir-alley: Rain-Slick Alley, the second picture of Film I: After Dark.

A narrow brick alley at night, seen down its length: tall walls close in on both
sides, a strip of night sky between their tops, and at the far end a cross street lost
in a cold haze. A lone lamp on a gooseneck bracket on the right wall throws a cone of
warm light down through the rain: the rain shows only inside the cone, as short bright
streaks, and where it lands on the lit pool it splashes and rings the puddle. A man in
a trench coat and a fedora stands just at the edge of the light, a dark silhouette
against the haze, the lamp catching his right side, a cigarette's ember at his mouth.
On the left wall a red neon HOTEL sign hangs vertically, blinking (on, a stutter, dark,
back), lighting the bricks round it red, and the wet ground holds it as long broken red
streaks that come and go with it; the lamp lies in the puddle under it as a broken
warm streak. A drainpipe and a fire escape climb the walls in deep shadow. The face
keeps the sky and the walls' tops plain behind the clock; the art version carries the
walls up with windows and the fire escape, and the rain falls over the whole height,
faint outside the cone.

Drawn flat on the panel in one-point perspective toward VP; the rain, the splashes,
the ripples and the reflections are film_kit's helpers.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix  # noqa: E402

SLUG = 'noir-alley'
FRAMES = 16
SPEED = 140
META = {"title": "Rain-Slick Alley", "category": "creative",
        "description": "A man in a trench coat waits at the edge of a streetlamp's light in a rainy alley "
                       "under a red neon hotel sign. #noir #rain #pixelart"}

NEON = 'red'
LEVELS = fk.blink(FRAMES, '#####.+..#######')

# ---- the alley, in panel pixels, in one-point perspective

VP = (32, 42.5)
FAR = (25, 39, 20, 46)            # the far end: x0, x1, its top, the ground there
SKY = fk.SKY_STORM


def roof_l(x):
    """The row of the left wall's top at x (the walls run up out of the frame)."""
    return VP[1] - (VP[1] - FAR[2]) * (VP[0] - x) / (VP[0] - FAR[0])


def roof_r(x):
    return VP[1] - (VP[1] - FAR[2]) * (x - VP[0]) / (FAR[1] - VP[0])


def base_l(x):
    """The row where the left wall meets the ground at x."""
    return VP[1] + (FAR[3] - VP[1]) * (VP[0] - x) / (VP[0] - FAR[0])


def base_r(x):
    return VP[1] + (FAR[3] - VP[1]) * (x - VP[0]) / (FAR[1] - VP[0])


def region(x, y):
    """What is at panel pixel (x, y): 'left', 'right', 'far', 'sky' or 'ground'."""
    if x < FAR[0]:
        if y >= base_l(x):
            return 'ground'
        return 'left' if y >= roof_l(x) else 'sky'
    if x > FAR[1]:
        if y >= base_r(x):
            return 'ground'
        return 'right' if y >= roof_r(x) else 'sky'
    if y >= FAR[3]:
        return 'ground'
    return 'far' if y >= FAR[2] else 'sky'


# ---- the light

LAMP_AT = (47, 29)                # the bulb
POOL = (45, 57, 15, 4)            # the lit pool on the ground: centre x, y, half width, half height


def in_cone(x, y):
    """Inside the cone of light from the bulb down to its pool (or the pool itself)."""
    lx, ly = LAMP_AT
    cx, cy, hw, hh = POOL
    if ly + 1 <= y <= cy:
        t = (y - ly) / (cy - ly)
        mid = lx + (cx - lx) * t
        return abs(x + 0.5 - mid) <= 1 + (hw - 1) * t
    if y > cy:
        return ((x + 0.5 - cx) / hw) ** 2 + ((y + 0.5 - cy) / (hh + 2)) ** 2 <= 1
    return False


def in_pool(x, y):
    cx, cy, hw, hh = POOL
    return ((x + 0.5 - cx) / hw) ** 2 + ((y + 0.5 - cy) / hh) ** 2 <= 1


# ---- painting

def sky_and_walls(v):
    """The sky strip, the walls in dark brick (courses running to the far end), the far
    end in haze, the wet ground. Returns the pixels of each region."""
    regions = {'left': set(), 'right': set(), 'far': set(), 'sky': set(), 'ground': set()}
    for y in range(64):
        for x in range(64):
            r = region(x, y)
            regions[r].add((x, y))
            if r == 'sky':
                v.back.put(x, y, C(fk.stops_colour(SKY, y)))
            elif r in ('left', 'right'):
                v.back.put(x, y, M('brick', 1.5, 1.0))
            elif r == 'far':
                t = (y - FAR[2]) / (FAR[3] - FAR[2])
                v.back.put(x, y, M('stone', 2.2 + 2.6 * t, 0.5))        # haze thickening toward the street
            else:
                v.back.put(x, y, M('asphalt', 1.5, 1.0))
    return regions


def far_end(v):
    """The building across the cross street, its top in the dark and its foot lost in
    the haze, one window lit low; the street's kerb."""
    x0, x1, top, ground = FAR
    for y in range(top + 6, top + 14):
        for x in range(x0 + 1, x1):
            if v.free(x, y):
                v.base.put(x, y, M('stone', 1.2 + 0.25 * (y - top - 6), 0.5))
    for dx in range(2):
        for dy in range(2):
            if v.free(35 + dx, 28 + dy):
                v.base.put(35 + dx, 28 + dy, C('#7A5C34' if dy else '#94703E'))
    for x in range(x0, x1 + 1):
        v.base.put(x, ground - 1, M('stone', 4.4, 0.6))


def drainpipe(v, regions):
    x = 10
    for y in range(0, int(base_l(x)) + 1):
        if (x, y) in regions['left'] and v.free(x, y):
            v.base.put(x, y, M('iron', 2.2, 0.8))
            v.base.put(x + 1, y, M('iron', 1.2, 0.8))
            if y % 9 == 4:
                v.base.put(x - 1, y, M('iron', 2.6, 0.8))                 # a bracket


def fire_escape(v, regions, art):
    """A fire escape's landing high on the right wall, seen from below as a dark grating
    with a lit edge, and its ladder hanging down, iron in deep shadow. On the face it
    keeps beside the clock."""
    x_from = 46 if art else 54
    for y in range(0, 7):
        for x in range(x_from, 64):
            edge = y == 6
            if v.free(x, y) and (y >= (63 - x) * 0.35 or edge):
                grate = (x + y) % 3 == 0
                v.base.put(x, y, M('iron', 2.8 if edge else 1.6 if grate else 0.8, 1.0))
    for y in range(7, 24):
        for x in (57, 60):
            v.base.put(x, y, M('iron', 2.2 if x == 57 else 1.6, 1.0))          # the ladder's rails
        if y % 3 == 0:
            for x in (58, 59):
                v.base.put(x, y, M('iron', 1.8, 1.0))                          # its rungs


def windows(v, regions, art):
    """Dark windows up the walls; one lit low, high on the left. The face keeps them
    beside the clock; the art version has them all."""
    spots = [('left', 1, 8, 5, 7, True), ('left', 15, 2, 3, 5, False), ('right', 58, 31, 4, 6, False),
             ('left', 15, 24, 3, 5, False), ('right', 46, 10, 3, 5, False), ('right', 45, 2, 3, 4, False)]
    for side, x0, y0, w, h, lit in spots:
        for x in range(x0, x0 + w):
            for y in range(y0, y0 + h):
                if (x, y) not in regions[side] or not v.free(x, y):
                    continue
                if lit:
                    v.base.put(x, y, C('#4E3820' if (x - x0) % 3 == 1 or y == y0 + h - 1 else '#7A5A34'))
                else:
                    v.base.put(x, y, M('glass', 1.2 if y > y0 else 0.6, 0.8))
        for x in range(x0, x0 + w):
            if (x, y0 + h) in regions[side] and v.free(x, y0 + h):
                v.base.put(x, y0 + h, M('stone', 2.4, 0.8))                    # the sill


# ---- the sign

SIGN = (1, 21, 7, 53)             # its box: x0, y0, x1, y1
WORD_AT = (3, 23)


def sign(v):
    """The HOTEL sign's box, hung off the left wall on two arms. Returns the tubes."""
    x0, y0, x1, y1 = SIGN
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            v.base.put(x, y, M('iron', 2.4 if edge else 0.8, 1.0))
    for ay in (y0 + 2, y1 - 2):
        v.base.put(x0 - 1, ay, M('iron', 2.0, 1.0))
    return fk.lettering('HOTEL', *WORD_AT, vertical=True)


# ---- the lamp

def lamp(v):
    """The gooseneck bracket out of the right wall, the shade, the bulb."""
    lx, ly = LAMP_AT
    arm = [(56, 26), (55, 25), (54, 25), (53, 25), (52, 25), (51, 25), (50, 25), (49, 26), (48, 27)]
    for (x, y) in arm:
        v.base.put(x, y, M('iron', 2.8, 1.0))
    for x in (56, 57):
        v.base.put(x, 27, M('iron', 2.2, 1.0))                                # the wall plate
    for dx in range(-2, 3):
        v.base.put(lx + dx, ly - 1, M('iron', 3.2 if dx < 1 else 2.4, 1.0))   # the shade
    v.base.put(lx - 1, ly - 2, M('iron', 2.6, 1.0))
    v.base.put(lx, ly - 2, M('iron', 2.6, 1.0))
    v.base.put(lx - 1, ly, C(fk.LAMP[1]))
    v.base.put(lx, ly, C(fk.LAMP[0]))
    v.base.put(lx + 1, ly, C(fk.LAMP[2]))


# ---- the man

# near black, with the lamp along his right side: bright on the hat and shoulder, dimmer down the coat
FIGURE = ["....hhhhR...",
          "...hhhhhhR..",
          "...bbbbbbR..",
          ".hhhhhhhhhRR",
          "....ffffF...",
          "....fffFFe..",
          "...lfffll...",
          "..lllslllR..",
          ".sssslssssR.",
          "sssssslsssR.",
          "sdssslsssdR.",
          "sdssslsssdsr",
          "sdssslsssdsr",
          "sdBBBBBBBdsr",
          "sdssslsssdsr",
          "sdssslsssdr.",
          ".ssssslsssr.",
          ".ssssslssssr",
          ".ssssslssssr",
          "sssssslssssr",
          "..hh...hhr..",
          "..hh...hhr..",
          "..hh...hhr..",
          ".hhh...hhhr."]
FIGURE_LEGEND = {
    'h': C('#0A090C'), 'b': C('#262029'), 'f': C('#1E1517'), 'F': C('#A06A42'), 'e': C('#FF7A2C'),
    's': C('#15141B'), 'd': C('#0B0A0F'), 'l': C('#2B2932'), 'B': C('#070609'),
    'R': C('#ECBC7C'), 'r': C('#9C6E42'),
}
FIG_AT = (25, 37)


def figure(v):
    """The man in the trench coat. Returns {(x, y): letter}."""
    out = {}
    x0, y0 = FIG_AT
    for j, row in enumerate(FIGURE):
        for i, ch in enumerate(row):
            if ch in FIGURE_LEGEND:
                v.base.put(x0 + i, y0 + j, FIGURE_LEGEND[ch])
                out[(x0 + i, y0 + j)] = ch
    return out


# ---- the ground

PUDDLES = [(10, 60, 9, 3.2), (46, 60, 9, 3), (29, 54, 5, 1.6)]     # centre x, y, half width, half height


def puddles(v, regions):
    """The puddles: darker, glassy patches of the wet ground. Returns their pixels."""
    out = set()
    for (cx, cy, hw, hh) in PUDDLES:
        for y in range(int(cy - hh) - 1, int(cy + hh) + 2):
            for x in range(int(cx - hw) - 1, int(cx + hw) + 2):
                if ((x + 0.5 - cx) / hw) ** 2 + ((y + 0.5 - cy) / hh) ** 2 <= 1 and (x, y) in regions['ground']:
                    v.base.put(x, y, M('asphalt', 0.7, 1.0))
                    out.add((x, y))
    return out


def tube_cols(tubes):
    """How much of each column of the sign is tube: {x: share}."""
    rows = max(y for _, y in tubes) - min(y for _, y in tubes) + 1
    cols = {}
    for (x, _) in tubes:
        cols[x] = cols.get(x, 0) + 1
    return {x: c / rows for x, c in cols.items()}


# ---- the picture

RINGS = [(44, 60), (50, 61), (39, 59)]      # where drops ring the front puddle, and when
RING_AT = [1, 6, 11]


def landings(lands, cone, pud, near_fig):
    """Where rain shows landing on the lit pool: a splash every other frame, where a streak
    lands, each as far as it can be from the one before. Returns the splash frames."""
    cands = [(k, x, y) for k, x, y in lands
             if in_pool(x, y) and (x, y) in cone and (x, y) not in pud and (x, y) not in near_fig]
    chosen = []
    for f in range(0, FRAMES, 2):
        here = [c for c in cands if c[0] in (f, f + 1)]
        if here:
            last = chosen[-1] if chosen else (0, 0, 0)
            chosen.append(max(here, key=lambda c: (abs(c[1] - last[1]) + 2 * abs(c[2] - last[2]), c)))
    return fk.splashes(FRAMES, [(x, y) for _, x, y in chosen], at=[k for k, _, _ in chosen])


def paint(v):
    """The alley, its light and its moving things, into v (the face or the art version)."""
    regions = sky_and_walls(v)
    far_end(v)
    windows(v, regions, v.art)
    drainpipe(v, regions)
    fire_escape(v, regions, v.art)
    pud = puddles(v, regions)
    tubes = sign(v)
    lamp(v)
    fig = figure(v)
    # the lamp: a haze in the cone, a bright pool on the ground, its warmth on the right wall
    lx, ly = LAMP_AT
    cx, cy, hw, hh = POOL
    pool = fk.glow(cx, cy, hw + 2, 2.5, squash=hw / (hh + 1))
    wall_glow = fk.glow(lx, ly + 2, 12, 2.2, squash=0.8)
    cone = {(x, y) for x in range(64) for y in range(64) if in_cone(x, y)} - set(fig)
    def haze(x, y):
        """The cone's light in the rain: brightest under the bulb, thinning toward the pool."""
        if (x, y) not in cone:
            return 0.0
        return 1.7 - 0.9 * min(1.0, (y - ly) / (cy - ly))
    v.lights.append(lambda x, y, k: haze(x, y) + pool(x, y, k) * (1 if (x, y) in regions['ground'] else 0)
                    + (wall_glow(x, y, k) if (x, y) in regions['right'] else 0.0))
    v.tints.append((lambda x, y, k: 0.22 * haze(x, y), '#7A6A48'))
    v.tints.append((lambda x, y, k: 0.12 * (pool(x, y, k) + (wall_glow(x, y, k) if (x, y) in regions['right'] else 0.0)),
                    fk.GLOW['lamp']))
    # the sign's red on the bricks and the ground round it, with the blink
    sx, sy = WORD_AT
    red = fk.glow(sx + 1, (SIGN[1] + SIGN[3]) / 2, 15, 2.4, squash=0.45)
    lit_by_sign = regions['left'] | (regions['ground'] - pud)      # the puddles mirror it instead
    v.lights.append(lambda x, y, k: red(x, y, k) * LEVELS[k] if (k is not None and (x, y) in lit_by_sign) else 0.0)
    v.tints.append((lambda x, y, k: 0.3 * red(x, y, k) * LEVELS[k] if (k is not None and (x, y) in lit_by_sign)
                    else 0.0, fk.GLOW[NEON]))
    v.anim('neon', fk.neon(v, FRAMES, tubes, NEON, LEVELS), role='light', lit=False)
    # the puddles hold the sign (long broken red streaks under it) and the lamp
    cols = tube_cols(tubes)

    def held(k, x, y):
        sc = cols.get(x - 3)
        if x < 20 and LEVELS[k] > 0.2:
            if sc:
                return mix('#000000', fk.NEON[NEON][1], min(1.0, 0.3 + sc) * LEVELS[k])      # the tubes
            if SIGN[0] <= x - 3 <= SIGN[2]:
                return mix('#000000', fk.NEON[NEON][2], 0.45 * LEVELS[k])                   # the box's glow
        if abs(x - lx) <= 1 and x > 30:
            return fk.LAMP[1] if x == lx else fk.LAMP[3]
        if in_cone(x, y) and x > 30:
            return fk.LAMP[5]
        return None
    v.anim('puddles', fk.reflection(v, FRAMES, pud, min(y for _, y in pud) - 1, strength=1.1, streak=0.7,
                                    source=held), role='light', lit=False)
    # rain in the cone, splashing on the pool and ringing the puddles; faint all over in the art
    near_fig = {(x + dx, y + dy) for (x, y) in fig for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    lands = []
    fall = fk.rainfall(FRAMES, (26, ly + 2, 63, 62), 36, seed=5, speed=4, length=4, slant=0.12,
                       head=0.85, tail=0.12, floor=(cy - hh, cy), landed=lands, even=True)
    fall = [{p: a for p, a in f.items() if p in cone and p not in near_fig} for f in fall]
    spl = landings(lands, cone, pud, near_fig)
    rings = fk.ripples(FRAMES, RINGS, size=2, at=RING_AT)
    rings = [{p: a for p, a in f.items() if p in pud} for f in rings]
    rain = []
    for k in range(FRAMES):
        f = {}
        for m in (fall[k], spl[k], rings[k]):
            for p, a in m.items():
                if p not in near_fig:
                    f[p] = max(f.get(p, 0.0), a)
        rain.append(f)
    if v.art:
        dim = fk.rainfall(FRAMES, (0, 0, 63, 63), 40, seed=9, speed=4, length=4, slant=0.12, calm_ok=True,
                          head=0.85, tail=0.12)
        for k in range(FRAMES):
            for p, a in dim[k].items():
                if p not in cone and p not in near_fig and p not in tubes:
                    rain[k][p] = max(rain[k].get(p, 0.0), 0.28 * a)
    v.anim('rain', fk.over(v, rain, '#E8C88C'), lit=False)                  # warm: the lamp's light in it


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
