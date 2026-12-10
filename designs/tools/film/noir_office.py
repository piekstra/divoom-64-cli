"""noir-office: The Detective's Office, the first picture of Film I: After Dark.

A private eye's office at night with the lights off. A tall narrow window down the left
edge has its venetian blinds drawn most of the way down: dark slats with lit gaps, and
under them a red neon BAR sign hung on the building across the street, its glow coming
through the gaps above, rain running down the glass.
The sign's light comes through the blinds as bold red bars that slant down the back
wall (fading out upward in the strip beside the clock), across the man sitting behind
the desk (a silhouette in a fedora, the bars on him only a dark red so his outline
holds, a brighter bar across his eyes, a cigarette raised in one hand, its smoke
rising) and over the desk top and down its front. On the desk: a black rotary telephone, a glass, an ashtray and a
green banker's lamp glowing low, which picks out his right side. The sign stays on,
stutters off, flickers half on and comes back within the loop, and every bar in the
room switches with it. The wall behind the clock stays dark; the art version hangs the
licence there in a gilt frame, a calendar beside it, and a ceiling fan turning slowly
overhead, the bars running up the whole wall.

Drawn flat on the panel: film_kit.bands() lays the bars on each surface (upright ones
slant two across for one down; the desk top's run toward the vanishing point), and
film_kit.projected() lights them with the blink.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix, ramp_colour  # noqa: E402

SLUG = 'noir-office'
FRAMES = 16
SPEED = 150
META = {"title": "The Detective's Office", "category": "creative",
        "description": "Neon through the blinds lays red bars across a detective at his desk at night. "
                       "#noir #rain #pixelart"}

NEON = 'red'
LEVELS = fk.blink(FRAMES, '########.+...###')

# ---- layout, in panel pixels

GLASS_X1 = 8              # the window's glass: x 0-8
CASING = (9, 11)          # its casing
SLAT_P = 4                # the blinds: a dark slat every fourth row, three lit rows between
RAIL_Y = 30               # the blinds' bottom rail; clear glass under it
SILL_Y = 52               # the sill (two rows)
SIGN_AT = (3, 33)         # the neon BAR sign, stacked, under the blinds
WALL_X0 = 12
DESK_BACK, DESK_FRONT = 46, 49     # the desk top's rows
LIP_Y = 50                         # its front edge, catching the light
FRONT_Y1 = 59                      # the foot of its front
FLOOR_Y = 60
DESK_X0 = 13                       # the desk's left end at the front
VP = (36, 22)                      # where the desk top's lines run to

# The bars of light: every BAR_P px along a row, BAR_W lit (two rows of light, four
# dark down a column). Upright surfaces slant two across for one down; the patch of
# light runs from PATCH[0] to PATCH[1] on the wall, fading out upward from FADE[1] to
# FADE[0] in the strip beside the clock.
BAR_P, BAR_W = 12, 4
FADE = (18, 28)
PATCH = (16, 60)
PHASE = {'wall': 3, 'figure': 2, 'phone': 9, 'top': 5}
# How the bars light each thing (ramp steps, red tint): the wall and the desk take them
# bright; the man and the phone only a dark red a step or two above their black, so
# their outlines stay the strongest edge; the bar across his eyes and the glass bright.
LIGHT = {'wall': (1.6, 0.5), 'dark': (1.0, 0.16), 'eyes': (1.6, 0.45)}
SHADOW = (4, 2)          # his shadow on the wall falls this far right and down
LIT_X1 = 44               # the bars on the desk stop here; the lamp has the rest

FIG_X, FIG_Y = 27, 29     # the man's sprite, top left


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


# ---- the room

def wall(v):
    """The back wall: dark plaster, a cornice along the top. Returns its pixels."""
    px = rect(WALL_X0, 0, 63, DESK_BACK)
    for (x, y) in px:
        v.back.put(x, y, M('plaster', 1.1 if y == 0 else 2.0, 1.0))
    return px


def window(v):
    """The window down the left edge: the blinds (a dark slat every fourth row, the night
    showing in the gaps) down to a bottom rail, clear glass under it, the casing and the
    sill, the wall under the sill. Returns (outside, slats, sill): the pixels where the
    night shows, the slats, the sill's top."""
    outside, slats = set(), set()
    for y in range(0, SILL_Y):
        for x in range(0, GLASS_X1 + 1):
            if y < RAIL_Y and y % SLAT_P == 0:
                v.base.put(x, y, M('paper', 1.3, 0.6))
                slats.add((x, y))
            elif y == RAIL_Y:
                v.base.put(x, y, M('paper', 2.6, 0.6))
                slats.add((x, y))
            else:
                v.base.put(x, y, M('glass', 1.5, 1.0))
                outside.add((x, y))
        v.base.put(CASING[0], y, M('panelling', 1.2, 0.6))
        v.base.put(CASING[0] + 1, y, M('panelling', 3.0, 0.8))
        v.base.put(CASING[1], y, M('panelling', 2.0, 0.8))
    sill = set()
    for x in range(0, CASING[1] + 2):
        v.base.put(x, SILL_Y, M('panelling', 3.8, 0.9))
        v.base.put(x, SILL_Y + 1, M('panelling', 1.6, 0.8))
        sill.add((x, SILL_Y))
    for y in range(SILL_Y + 2, FLOOR_Y):
        for x in range(0, DESK_X0):
            v.base.put(x, y, M('panelling', 1.4 if y > SILL_Y + 2 else 0.9, 0.8))
    return outside, slats, sill


def floor(v):
    for x in range(64):
        v.base.put(x, FLOOR_Y, M('oak', 0.5, 0.6))
        for y in range(FLOOR_Y + 1, 64):
            v.base.put(x, y, M('oak', 0.9, 0.6))


def desk(v):
    """The desk: a flat oak top, a bright front edge, a front of two sunk panels.
    Returns (top, lip, front) pixels."""
    top, lip, front = set(), set(), set()
    for y in range(DESK_BACK, DESK_FRONT + 1):
        for x in range(DESK_X0 + DESK_FRONT - y, 64):
            v.base.put(x, y, M('oak', 2.6, 1.0))
            top.add((x, y))
    for x in range(DESK_X0, 64):
        v.base.put(x, LIP_Y, M('oak', 4.6, 1.0))
        lip.add((x, LIP_Y))
        for y in range(LIP_Y + 1, FRONT_Y1 + 1):
            v.base.put(x, y, M('oak', 1.9 if y < FRONT_Y1 else 1.0, 0.9))
            front.add((x, y))
    for (x0, x1) in ((DESK_X0 + 3, 33), (37, 65)):
        y0, y1 = LIP_Y + 2, FRONT_Y1 - 2
        for x in range(x0, min(63, x1) + 1):
            for y in range(y0, y1 + 1):
                if y == y0 or x == x0:
                    st = 1.1                  # the panel's sunk top and left side, in shadow
                elif y == y1 or x == x1:
                    st = 2.8                  # its bottom and right side, catching light
                else:
                    st = 2.2
                v.base.put(x, y, M('oak', st, 0.9))
    return top, lip, front


# ---- the man at the desk

FIGURE = ["........kkkk........",
          ".......kkkkkkK......",
          ".......bbbbbbb......",
          "....rrrrrrrrrrrR....",
          ".......fffffF.......",
          ".......fffffF.......",
          ".......fffffF.......",
          "........fffF.hhHwwe.",
          ".........ctc.hhH....",
          "......sssctcsdsS....",
          "....ssssctcsssdsS...",
          "...sssssstssssdsS...",
          "..sdssssstsssssdsS..",
          "..sdssssstsssssdsS..",
          "..sdsssssssssssdsS..",
          ".ssdssssssssssssdsS.",
          ".ssdssssssssssssdsSS"]
ARM = ["ssssss..",          # his other forearm, lying on the desk, and the hand at its end
       "....hhhH"]
FIGURE_LEGEND = {
    'k': M('felt', 2.6, 0.9), 'K': M('felt', 4.6, 0.9), 'b': M('felt', 0.8, 0.9),
    'r': M('felt', 3.0, 0.9), 'R': M('felt', 4.8, 0.9),
    'f': M('skin', 1.3, 0.8), 'F': M('skin', 4.4, 0.9),
    'c': M('paper', 3.4, 0.9), 't': M('velvet', 1.4, 0.9),
    's': M('suit', 1.6, 0.9), 'S': M('suit', 4.2, 0.9), 'd': M('suit', 0.5, 0.9),
    'h': M('skin', 2.8, 0.9), 'H': M('skin', 4.8, 0.9),
    'w': M('paper', 6.6, 0.9), 'e': C('#FF7A2C'),
}
RIM = 'KRFSH'             # the letters the lamp catches


def sprite(v, x0, y0, rows, legend):
    """Rows of letters into the base, each letter a material from legend. Returns
    {(x, y): letter}."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                v.base.put(x0 + i, y0 + j, legend[ch])
                out[(x0 + i, y0 + j)] = ch
    return out


def figure(v):
    """The man behind the desk. Returns ({(x, y): letter}, the ember's pixel)."""
    px = sprite(v, FIG_X, FIG_Y, FIGURE, FIGURE_LEGEND)
    ember = next(p for p, ch in px.items() if ch == 'e')
    return px, ember


def forearm(v):
    """His other forearm, lying on the desk top. Returns {(x, y): letter}."""
    return sprite(v, FIG_X + 1, DESK_BACK, ARM, FIGURE_LEGEND)


# ---- on the desk

PHONE = ["HHHH......HHHr",
         "HHHHHHHHHHHHHr",
         ".hhh......hhh.",
         "....cbbbbc....",
         "...bbbbbbbb...",
         "..bbbDDDDbbb..",
         ".bbbDdodoDbbr.",
         ".bbbDodooDbbr.",
         ".bbbbDDDDbbbr.",
         "bbbbbbbbbbbbbr",
         "kkkkkkkkkkkkkk"]
LAMP = ["...gGGGGGg...",
        "..gGHHHHHGg..",
        ".gGGGGGGGGGg.",
        "gGGGGGGGGGGGg",
        "ggggggggggggg",
        "..yYYYYYYYy..",
        "......s..c...",
        "......s..c...",
        "......s..o...",
        ".....sSs.....",
        "...bBBBBBb...",
        "..bbbbbbbbb.."]
TUMBLER = ["t..t", "t..t", "tWWt", "tWWt", "tttt"]
ASHTRAY = ["..ww..", "aAAAAa", ".aaaa."]

# where each stands: the x of its middle, the row of its foot
AT = {'phone': (19, 47), 'glass': (39, 47), 'ashtray': (48, 48), 'lamp': (57, 47)}


def stand(name, rows):
    x, y = AT[name]
    return x - len(rows[0]) // 2, y - len(rows) + 1


def props(v):
    """The telephone, the glass, the ashtray and the banker's lamp. Returns {name: pixels}."""
    placed = {}
    placed['phone'] = set(sprite(v, *stand('phone', PHONE), PHONE,
                                 {'H': M('bakelite', 4.8, 0.9), 'h': M('bakelite', 2.6, 0.8),
                                  'c': M('bakelite', 3.6, 0.9), 'b': M('bakelite', 2.2, 0.9),
                                  'D': M('chrome', 4.2, 0.9), 'o': M('bakelite', 0.8, 0.9),
                                  'd': M('paper', 4.6, 0.9), 'k': M('bakelite', 1.0, 0.9),
                                  'r': M('bakelite', 5.6, 0.9)}))
    placed['glass'] = set(sprite(v, *stand('glass', TUMBLER), TUMBLER,
                                 {'t': M('glass', 5.0, 0.9), 'W': M('amber', 3.6, 0.9)}))
    placed['ashtray'] = set(sprite(v, *stand('ashtray', ASHTRAY), ASHTRAY,
                                   {'w': M('paper', 4.6, 0.9), 'A': M('glass', 4.6, 0.9),
                                    'a': M('glass', 3.0, 0.9)}))
    placed['lamp'] = set(sprite(v, *stand('lamp', LAMP), LAMP,
                                {'G': C('#2C8C5A'), 'g': C('#1A5A3A'), 'H': C('#5CC48E'), 'y': C(fk.LAMP[3]),
                                 'Y': C(fk.LAMP[2]), 's': M('brass', 3.4, 0.9), 'S': M('brass', 4.4, 0.9),
                                 'B': M('brass', 4.4, 0.9), 'b': M('brass', 3.0, 0.9),
                                 'c': M('brass', 2.6, 0.9), 'o': M('brass', 4.0, 0.9)}))
    return placed


# ---- the art version's wall and ceiling, where the clock goes on the face

FAN = (34, 3, 12.0, 2.6)       # the ceiling fan's hub (x, y) and its blades' reach across, down


def certificate(v):
    """The licence framed on the wall above him: a gilt frame, a title and lines of
    lettering as blank strokes, a gold seal with a ribbon in its corner."""
    x0, y0, x1, y1 = 27, 10, 40, 19
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                v.base.put(x, y, M('brass', 3.6 if (y == y0 or x == x0) else 2.2, 0.8))
            else:
                v.base.put(x, y, M('paper', 3.4, 0.8))
    for x in range(x0 + 3, x1 - 2):
        v.base.put(x, y0 + 2, M('paper', 1.4, 0.8))                      # the title
    for j, (a, b) in enumerate(((2, 2), (2, 6))):
        for x in range(x0 + a, x1 - b + 1):
            if (x - x0) % 4 != 3:
                v.base.put(x, y0 + 4 + 2 * j, M('paper', 2.2, 0.8))       # the lines
    sx, sy = x1 - 3, y1 - 2
    for dx, dy, st in ((0, 0, 5.2), (1, 0, 4.2), (0, -1, 4.6), (1, -1, 3.6)):
        v.base.put(sx + dx, sy + dy, M('brass', st, 0.8))                  # the seal
    v.base.put(sx, sy + 1, M('velvet', 4.0, 0.8))
    v.base.put(sx + 1, sy + 1, M('velvet', 3.0, 0.8))


def calendar(v):
    """A wall calendar: a dark red heading and a page of blank weeks."""
    x0, y0, x1, y1 = 46, 10, 51, 18
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y <= y0 + 1:
                v.base.put(x, y, M('velvet', 2.6 if y == y0 else 2.0, 0.8))
            elif (y - y0) % 2 == 1 and x0 < x < x1:
                v.base.put(x, y, M('paper', 2.4, 0.8))
            else:
                v.base.put(x, y, M('paper', 3.8 if x > x0 else 3.0, 0.8))
    v.base.put((x0 + x1) // 2, y0 - 1, M('chrome', 3.0, 0.8))                # the nail


def fan_frames(n):
    """The ceiling fan turning slowly: four blades seen from a little below (a flat
    ellipse), a quarter turn over the loop, the hub, its glass bowl and pull chain over
    them, its downrod to the ceiling."""
    cx, cy, rx, ry = FAN
    blade = (ramp_colour('oak', 4.6), ramp_colour('oak', 3.2))
    frames = []
    for k in range(n):
        th0 = (math.pi / 2) * k / n
        f = {}
        for y in range(0, cy + int(ry) + 3):
            for x in range(int(cx - rx) - 2, int(cx + rx) + 3):
                hit = 0
                for sy in (0.17, 0.5, 0.83):
                    for sx in (0.17, 0.5, 0.83):
                        dx, dz = (x + sx - cx - 0.5) / rx, (y + sy - cy - 0.5) / ry
                        for b in range(4):
                            t = th0 + b * math.pi / 2
                            along = dx * math.cos(t) + dz * math.sin(t)
                            across = -dx * math.sin(t) + dz * math.cos(t)
                            if 0.12 < along < 1.0 and abs(across) < 0.07 + 0.09 * along:
                                hit += 1
                                break
                if hit >= 4:
                    f[(x, y)] = blade[0] if hit >= 7 else blade[1]
        for y in range(0, cy):
            f[(cx, y)] = ramp_colour('brass', 2.4)
        for dx in (-1, 0, 1):
            f[(cx + dx, cy)] = ramp_colour('brass', 4.6 if dx < 1 else 3.2)
            f[(cx + dx, cy + 1)] = ramp_colour('frosted', 4.4 if dx < 1 else 3.2)
        f[(cx, cy + 2)] = ramp_colour('frosted', 3.6)
        f[(cx + 1, cy + 2)] = ramp_colour('brass', 2.6)
        f[(cx + 1, cy + 3)] = ramp_colour('brass', 3.6)
        frames.append(f)
    return frames


fk.RAMPS['frosted'] = ['#141214', '#1E1B1C', '#2A2626', '#383230', '#4A423C', '#5E544A',
                       '#746858', '#8C7E68', '#A8987E', '#C4B496', '#E0D2B2']


# ---- the picture

def paint(v):
    """The office, its light and its moving things, into v (the face or the art version)."""
    wall_px = wall(v)
    outside, slats, sill = window(v)
    floor(v)
    if v.art:
        certificate(v)
        calendar(v)
    fig, ember = figure(v)
    top, lip, front = desk(v)
    arm = forearm(v)
    placed = props(v)
    # each surface's pixels that nothing drawn later covers
    things = set(arm) | set().union(*placed.values())
    fig_vis = {p for p, ch in fig.items() if p not in things and p not in top and ch != 'e'}
    shadow = {(x + SHADOW[0], y + SHADOW[1]) for (x, y) in fig}
    # (the art version keeps the clock's space out of the light too, for the licence)
    wall_vis = {p for p in wall_px if p not in fig and p not in things and p not in shadow
                and PATCH[0] <= p[0] <= PATCH[1] and not fk.near_calm(*p)}
    top_vis = {p for p in top | lip if p not in things and p[0] <= LIT_X1}
    front_vis = {p for p in front if p[0] <= LIT_X1 + 10}
    # the bars
    cover = {}
    for p in fk.bands(wall_vis, BAR_P, BAR_W, phase=PHASE['wall']):
        cover[p] = min(1.0, max(0.0, (p[1] - FADE[0]) / (FADE[1] - FADE[0])))
    cover.update(fk.bands(placed['glass'], BAR_P, BAR_W, phase=PHASE['phone']))
    cover.update(fk.bands(top_vis, BAR_P, BAR_W, vp=VP, ref=DESK_FRONT + 0.5, phase=PHASE['top']))
    # down the front the bars carry on from where they leave the edge, slanting again
    edge = {x for (x, y) in top_vis if y == LIP_Y and (x, y) in cover}
    for (x, y) in front_vis:
        if (x - 2 * (y - LIP_Y)) in edge:
            cover[(x, y)] = 1.0
    on_fig = fk.bands(fig_vis | set(arm), BAR_P, BAR_W, phase=PHASE['figure'])
    eyes = {p: 1.0 for p in on_fig if fig.get(p) in ('f', 'F') and p[1] <= FIG_Y + 6}
    dark = {p: 1.0 for p in on_fig if p not in eyes}
    dark.update(fk.bands(placed['phone'], BAR_P, BAR_W, phase=PHASE['phone']))
    for part, cov in (('wall', cover), ('dark', dark), ('eyes', eyes)):
        steps, tint = LIGHT[part]
        fk.projected(v, cov, steps, fk.GLOW[NEON], LEVELS, tint_strength=tint)
    # the night through the gaps: dark, lit red round the sign and faintly all down
    sx, sy = SIGN_AT
    g = fk.glow(sx + 1, sy + 8, 14, 3.0, squash=0.8)
    v.lights.append(lambda x, y, k: ((g(x, y, k) + 0.9) * (LEVELS[k] if k is not None else 1))
                    if (x, y) in outside else 0.0)
    v.tints.append((lambda x, y, k: (0.08 * (g(x, y, k) + 0.9) * (LEVELS[k] if k is not None else 1))
                    if (x, y) in outside else 0.0, fk.GLOW[NEON]))
    # the slats' edges and the wet sill catch the sign
    v.tints.append((lambda x, y, k: (0.18 * LEVELS[k] if (x, y) in slats else 0.55 * LEVELS[k] if (x, y) in sill
                                     else 0.0) if k is not None else 0.0, fk.NEON[NEON][1]))
    # the banker's lamp: a low warm pool on the right of the desk, and his right side
    lx, ly = AT['lamp']
    pool = fk.glow(lx, ly, 13, 2.6, squash=2.2)
    rim = {p for p, ch in fig.items() if ch in RIM}
    lamp_lit = {p for p in top | lip if p[0] > LIT_X1 - 4} | placed['ashtray'] | rim
    v.lights.append(lambda x, y, k: pool(x, y, k) if (x, y) in lamp_lit else 0.0)
    v.tints.append((lambda x, y, k: 0.14 * pool(x, y, k) if (x, y) in lamp_lit else 0.0, fk.GLOW['lamp']))
    # the sign itself, stacked, seen under the blinds
    tubes = fk.lettering('BAR', sx, sy, vertical=True)
    v.anim('neon', fk.neon(v, FRAMES, tubes, NEON, LEVELS, shown=outside), role='light', lit=False)
    # rain running down the glass
    drops = fk.rain_on_glass(FRAMES, outside, 9, seed=5, speed=2, trail=3)
    drops = [{p: a for p, a in f.items() if p not in tubes} for f in drops]
    v.anim('rain', fk.over(v, drops, lambda k, x, y: mix('#B4C0D8', '#FFB0BC', 0.5 * LEVELS[k])), lit=False)
    # smoke from his cigarette
    ex, ey = ember
    sm = fk.smoke(FRAMES, ex, ey - 1, 9, drift=0.15, sway=2.2, gap=6, gap_len=2)
    v.anim('smoke', fk.over(v, [{p: a * 0.75 for p, a in f.items()} for f in sm], '#C8C4CC'), lit=False)
    if v.art:
        v.anim('fan', fan_frames(FRAMES), lit=False)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
