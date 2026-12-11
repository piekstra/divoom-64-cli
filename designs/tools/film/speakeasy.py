"""speakeasy: Speakeasy, the last picture of Film I: After Dark.

A brick alley in the 1920s, and the door everyone pretends not to know about: heavy,
bottle green, studded with brass, up a step under a sunburst fanlight, with a small
shaded lamp beside it and a black cat on a barrel keeping watch. At the curb a boxy old
sedan idles with its headlamps on, its exhaust puffing. In one loop the brass peephole
slides open and a pair of eyes looks up and down the alley and winks; it shuts; then the
door opens, and gold light falls in a wedge over the step, the wet cobbles and the car's
flank, with a saxophone player's silhouette in it, the fanlight flashing, and a few gold
notes drifting out into the night. Then it eases shut and the alley falls back to
lamplight. Frame 0 is the door open, frame 10 the eyes. The face keeps the wall plain
behind the clock; the art version has the wall's upstairs window, its blind drawn on the
shadows of two people dancing, the fire escape under it, and a moon over the street.

Drawn flat on the panel; the car, the cat, the player and the dancers are sprites. SLOT
and GAP say how far the peephole and the door are open in each frame, and every light
follows them.

Helpers here that another design could use: put_sprite() (a sprite of materials),
brick_wall(), cobbles(), sunburst() (an art-deco fan), puffs() (a car's exhaust), WHEEL
and CAR (a 1920s sedan) and story_sheet() (zooms of chosen frames).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix, noise  # noqa: E402

SLUG = 'speakeasy'
FRAMES = 20
SPEED = 200
META = {"title": "Speakeasy", "category": "creative",
        "description": "A peephole slides open, then a green door: gold light, a saxophone and a party spill "
                       "into a 1920s alley. #speakeasy #jazz #pixelart"}

fk.paint_kit.register_ramps({
    # old brown brick, warmer than the alley's red
    'speak_brick':  ['#0C0706', '#170D0A', '#22130E', '#2E1A12', '#3B2217', '#543020',
                     '#6E402A', '#8A5436', '#A66A43', '#C28453', '#DEA468'],
    # the door's bottle-green paint, gold where the party's light lands
    'speak_door':   ['#040907', '#07120D', '#0B1C15', '#0F281D', '#153628', '#1F4D38',
                     '#2D664A', '#42805C', '#65A070', '#98C488', '#D4E6A8'],
    # the car's oxblood paint
    'speak_paint':  ['#080405', '#120709', '#1D0A0D', '#2A0E12', '#3A1317', '#541B1E',
                     '#742926', '#983C30', '#BE5C3E', '#E08A54', '#FAC080'],
    # cobbles, wet: dark until a light lies on them
    'speak_cobble': ['#080709', '#0F0D10', '#181518', '#221E20', '#2E2828', '#453828',
                     '#644B2C', '#8A6632', '#B4863C', '#DCAC50', '#FCDC8C'],
    # the doorway's warm stone
    'speak_stone':  ['#0B0908', '#14100D', '#1E1813', '#292018', '#362B20', '#4E3F2E',
                     '#67533A', '#826846', '#A08050', '#C49E5C', '#F0CC7C'],
    # the car's black enamel: roof, fenders, tyres
    'speak_black':  ['#040406', '#08080B', '#0D0D11', '#121217', '#191920', '#26252A',
                     '#3E342C', '#604A30', '#8A6638', '#BA8C48', '#E8BC6A'],
    # the car's windows: the night in them, then the gold
    'speak_pane':   ['#06080C', '#0A0D13', '#0F141B', '#151C25', '#1C252F', '#4A3820',
                     '#7A5526', '#A8742E', '#D6983C', '#F4BE58', '#FFE29A'],
})

GOLD = ['#FFF4CC', '#FFE08A', '#FFC452', '#F0A032', '#CC7820', '#94501A', '#5C3014']

# ---- the story: how far the peephole and the door are open, frame by frame

#       party, closing   quiet   peephole               quiet  opening, party
SLOT = [0, 0, 0, 0, 0,   0, 0,   1, 2, 2, 2, 2, 2, 1,   0,   0, 0,   0, 0, 0]      # 0 shut, 1 half, 2 open
GAP = [11, 11, 11, 7, 3, 0, 0,   0, 0, 0, 0, 0, 0, 0,   0,   3, 7,   11, 11, 11]   # columns of light
LOOK = {8: 'left', 9: 'right', 10: 'mid', 11: 'wink', 12: 'wink'}
FULL = 11
OPEN = [g / FULL for g in GAP]
SWAY = [1 if k in (3, 4, 15, 16, 19, 0) else 0 for k in range(FRAMES)]             # the player, bobbing to the beat

# ---- the layout

CX = 20.0                          # the doorway's middle (a pixel edge)
SPRING = 37                        # the row the arch springs from
LEAF = (11, 38, 28, 55)            # the door: x0, y0, x1, y1
CORNER = 56                        # the first column past the end of the wall
FOOT = 57                          # the first row of the cobbles
BULB = (6, 26)
SKY = [(0, '#070A1C'), (30, '#101A3A'), (50, '#22305A')]


def put_sprite(plane, rows, x0, y0, legend, kinds=None, kind=None):
    """Paint rows of letters at (x0, y0) with legend {letter: pixel}, noting each pixel's kind."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                x, y = x0 + i, y0 + j
                if 0 <= x < 64 and 0 <= y < 64:
                    plane.put(x, y, legend[ch])
                    if kinds is not None:
                        kinds[(x, y)] = kind


# ---- the wall

def brick_wall(v, kinds):
    """The wall to the corner, courses of three rows, darker toward the top so the clock
    sits on near black; its foot a course of stone."""
    for y in range(FOOT):
        for x in range(CORNER):
            course = y // 3
            bx = x + (3 if course % 2 else 0)
            dim = 1.55 + 0.6 * max(0, y - 26) / 30
            if y % 3 == 2 or bx % 6 == 5:
                p = M('speak_brick', dim - 0.7, 0.45)
            else:
                d = 0.55 if y >= 27 and noise(bx // 6, course, 3) > 0.78 else 0.0
                p = M('speak_brick', dim + d, 1.0)
            v.back.put(x, y, p)
            kinds[(x, y)] = 'wall'
    for x in range(CORNER):
        v.base.put(x, FOOT - 1, M('speak_stone', 1.6 if x % 8 else 1.0, 0.8))
        kinds[(x, FOOT - 1)] = 'wall'


def street(v, kinds):
    """Past the wall's corner: a slice of night sky with stars, and the street's far roofs."""
    for y in range(FOOT):
        for x in range(CORNER, 64):
            v.back.put(x, y, C(fk.stops_colour(SKY, y)))
    for (x, y, c) in [(58, 4, '#C8D4F0'), (62, 14, '#8090C0'), (59, 19, '#6070A0'), (62, 25, '#A8B8E0'),
                      (57, 29, '#5060A0')]:
        v.base.put(x, y, C(c))
    for y in range(FOOT - 1):                                                    # the wall's corner stones
        long = (y // 3) % 2 == 0
        for x in range(CORNER - (3 if long else 2), CORNER):
            v.back.put(x, y, M('speak_stone', 3.8 - (1.8 if y % 3 == 2 else 0.8 if x < CORNER - 1 else 0), 0.6))
    for x in range(CORNER, 64):                                                  # the far roofs, a window or two lit
        for y in range(38 if x < 60 else 34, FOOT):
            v.base.put(x, y, C('#0B0F22'))
    for (x, y) in [(57, 41), (62, 37), (62, 42)]:
        v.base.put(x, y, C('#B87E38'))
        v.base.put(x, y + 1, C('#80552A'))


def cobbles(v, kinds):
    """Wet cobbles from the wall's foot to the bottom: stones four across and two deep."""
    for y in range(FOOT, 64):
        for x in range(64):
            row = (y - FOOT + 1) // 2
            bx = (x + (2 if row % 2 else 0) + (row // 2) * 1) % 5
            top = (y - FOOT + 1) % 2 == 0
            if bx == 4:
                p = M('speak_cobble', 1.6, 0.55)
            elif top:
                p = M('speak_cobble', 3.4 if bx in (1, 2) else 2.8, 1.0)
            else:
                p = M('speak_cobble', 2.3, 0.88)
            v.back.put(x, y, p)
            kinds[(x, y)] = 'ground'


# ---- the doorway

def sunburst(cx, base_y, r, rays=9, hub=2.4):
    """An art-deco fan of `rays` rays, radius r, sitting on row base_y (its last): returns
    {(x, y): 'hub' | 'ray' | 'gap'}."""
    out = {}
    for y in range(int(base_y - r), base_y + 1):
        for x in range(int(cx - r) - 1, int(cx + r) + 1):
            dx, dy = x + 0.5 - cx, base_y + 1 - (y + 0.5)
            d = math.hypot(dx, dy)
            if d > r + 0.2:
                continue
            if d <= hub:
                out[(x, y)] = 'hub'
            else:
                i = int(min(0.9999, math.atan2(dy, dx) / math.pi) * rays)
                out[(x, y)] = 'ray' if i % 2 == 0 else 'gap'
    return out


def doorway(v, kinds):
    """The arch of stone, the step, and the studded door, shut. Returns the fanlight's pixels."""
    x0, y0, x1, y1 = LEAF
    r_in, r_out = 9.2, 11.2
    for y in range(26, FOOT - 1):
        for x in range(x0 - 2, x1 + 3):
            if y < SPRING:
                d = math.hypot(x + 0.5 - CX, y + 0.5 - SPRING)
                if not (r_in < d <= r_out):
                    continue
                seg = int(math.degrees(math.atan2(SPRING - y - 0.5, x + 0.5 - CX)) // 20)
                p = M('speak_stone', 3.3 if seg % 2 == 0 else 2.6, 1.0)
            else:
                if x0 <= x <= x1:
                    continue
                p = M('speak_stone', 3.3 if ((y - SPRING) // 4) % 2 else 2.6, 1.0)
            v.base.put(x, y, p)
            kinds[(x, y)] = 'arch'
    fan = sunburst(CX, SPRING - 2, 8.2)
    for y in range(26, SPRING + 1):                                             # the frame the fan sits in
        for x in range(x0, x1 + 1):
            d = math.hypot(x + 0.5 - CX, y + 0.5 - SPRING)
            if d <= r_in or y >= SPRING:
                v.base.put(x, y, M('iron', 1.6, 0.6))
                kinds[(x, y)] = 'arch'
    for x in range(x0, x1 + 1):
        v.base.put(x, SPRING, M('brass', 2.6, 0.8))                             # the transom
        kinds[(x, SPRING)] = 'arch'
    for j, row in enumerate(DOOR):
        for i, ch in enumerate(row):
            v.base.put(x0 + i, y0 + j, DOOR_LEGEND[ch])
            kinds[(x0 + i, y0 + j)] = 'door'
    for x in range(x0 - 4, x1 + 5):                                             # the step
        v.base.put(x, FOOT - 1, M('speak_stone', 4.6, 1.0))
        v.base.put(x, FOOT, M('speak_stone', 2.2, 0.8))
        for y in (FOOT - 1, FOOT):
            kinds[(x, y)] = 'step'
    return fan


#        012345678901234567
DOOR = ["eeeeeeeeeeeeeeeeee",
        "dpppdpppddpppdpppd",
        "dpopdpopddpopdpopd",
        "dpppBBBBBBBBBBpppd",
        "dpppBmmmmmmmmBpppd",
        "dpppBnnnnnnooBpppd",
        "dpppBnnnnnnnnBpppd",
        "dpppbbbbbbbbbbpppd",
        "dpppdpppddpppdpppd",
        "dpopdpopddpopdpBpd",
        "dpppdpppddpppdpBpd",
        "dpppdpppddpppdpbpd",
        "dpppdpppddpppdpppd",
        "dpopdpopddpopdpopd",
        "dpppdpppddpppdpppd",
        "dpppdpppddpppdpppd",
        "bBbbBbbBbbBbbBbbBb",
        "bbbbbbbbbbbbbbbbbb"]
DOOR_LEGEND = {
    'e': M('speak_door', 1.2, 0.6), 'd': M('speak_door', 1.8, 0.7), 'p': M('speak_door', 3.6, 1.0),
    'o': M('brass', 5.6, 0.8), 'B': M('brass', 6.0, 0.8), 'b': M('brass', 3.4, 0.8), 'n': M('brass', 1.9, 0.5),
    'm': M('brass', 2.9, 0.5),
}
SLIT = (16, 42, 23, 44)            # the peephole's slot: x0, y0, x1, y1


# ---- the lamp, the barrel and the cat

LAMP = ["..aaaa....",
        ".a....a...",
        "Wa....a...",
        "W....GGG..",
        "....GGGGG.",
        "...GGGGGGG"]
LAMP_LEGEND = {'a': M('brass', 4.6, 0.6), 'W': M('brass', 3.6, 0.6), 'G': M('speak_door', 4.2, 0.4)}

BARREL = [".ooooo.",
          "hhhhhhh",
          "ososoos",
          "ososoos",
          "ososoos",
          "hhhhhhh",
          "ososoos",
          ".hhhhh."]
BARREL_LEGEND = {'o': M('oak', 3.6, 1.0), 's': M('oak', 2.2, 1.0), 'h': M('iron', 3.2, 0.9)}

CAT = [".r...r.",
       ".c..rc.",
       ".cccccr",
       ".cecedr",
       ".ccccc.",
       "..cccr.",
       ".ccccr.",
       ".cccccr",
       ".ccccc."]
CAT_LEGEND = {'c': C('#0B080A'), 'd': C('#0B080A'), 'r': C('#8A5A34'), 'e': C('#D8D060')}


def lamp_and_cat(v, kinds):
    """The shaded lamp on its bracket, up and to the left of the door; the cat on its barrel."""
    put_sprite(v.base, LAMP, 0, 20, LAMP_LEGEND, kinds, 'lamp')
    for x, c in ((4, fk.LAMP[3]), (5, fk.LAMP[1]), (6, fk.LAMP[0]), (7, fk.LAMP[1]), (8, fk.LAMP[3])):
        v.base.put(x, BULB[1], C(c))
    put_sprite(v.base, BARREL, 0, 50, BARREL_LEGEND, kinds, 'barrel')
    put_sprite(v.base, CAT, 0, 41, CAT_LEGEND, kinds, 'cat')
    for y in (49, 50):
        v.base.put(5, y, CAT_LEGEND['c'])


TAILS = {'down': [(5, 51), (5, 52), (5, 53), (4, 54)], 'in': [(5, 51), (4, 52), (4, 53), (3, 53)],
         'out': [(5, 51), (6, 52), (6, 53), (7, 53)]}


def cat_frames(v):
    """The cat's tail, hung over the barrel and swinging, and a blink."""
    out = []
    for k in range(FRAMES):
        f = {p: '#0B080A' for p in TAILS[('down', 'out', 'down', 'in')[(k // 2) % 4] if k < 16 else 'down']}
        if k in (6, 14):
            f.update({(2, 44): '#1E1412', (4, 44): '#1E1412'})
        out.append(f)
    return out


# ---- the car

CAR_AT = (32, 41)
#       0         1         2         3
#      0123456789012345678901234567890
CAR = [".....KKKKKKKKKKKKKKK...........",
       "....KkkkkkkkkkkkkkkkK..........",
       "....bbbbbbbbbbbbbbbbb..........",
       "....bbgggbggggbggggp...........",
       "....bbgggbggggbggggp...........",
       "....bbgggbggggbggggp...........",
       "....bbgggbggggbggggp......c....",
       ".TT.BBBBBBBBBBBBBBBBBBBBBBcc...",
       "TTTbbbbbbbbbbabbbbbbbbbbbbcc...",
       "TTTbbbbbbbbbbbbbbbblblblbbcc...",
       "TOTbbbbbbbbbbbbbbbblblblbbcc...",
       "TTTbbbFFFFFbbbbbbbblblFFFFFc...",
       "TTTbFFkkkkkFFbbbbbbbFFkkkkkFF..",
       ".TTFFkttttkkFFbbbbbFFkttttkkFF.",
       "..rFkttttttkkkFbbbFFkttttttkkF.",
       "....tttttttttkkkkkkkttttttttt..",
       "....tttttttttRRRRRRRtttttttttcc",
       "..e.tttttttttkkkkkkkttttttttt..",
       "....ttttttttt.......ttttttttt..",
       "....ttttttttt.......ttttttttt..",
       ".....ttttttt.........ttttttt...",
       "......ttttt...........ttttt...."]
WHEEL = ["..ttttt..",
         ".tt.s.tt.",
         "tts.s.stt",
         "t..sss..t",
         "tsssOssst",
         "t..sss..t",
         "tts.s.stt",
         ".tt.s.tt.",
         "..ttttt.."]
CAR_LEGEND = {
    'K': M('speak_black', 5.4, 1.0), 'k': M('speak_black', 1.4, 0.8), 'b': M('speak_paint', 3.4, 1.0),
    'B': M('speak_paint', 5.2, 1.0), 'a': M('brass', 5.0, 1.0), 'g': M('speak_pane', 2.6, 0.9),
    'p': M('brass', 4.0, 0.6),
    'l': M('speak_paint', 1.8, 0.8), 'F': M('speak_black', 5.0, 1.0), 'T': M('speak_black', 2.2, 0.9),
    'O': M('brass', 5.0, 0.8), 't': M('speak_black', 1.8, 0.8), 'R': M('speak_black', 6.0, 0.9),
    'c': M('brass', 5.6, 0.8),
    'r': C('#D8321E'), 'e': M('speak_black', 5.4, 0.8),
}


def car(v, kinds):
    """The sedan at the curb, in front of the wall, its nose past the corner; its shadow."""
    x0, y0 = CAR_AT
    for x in range(x0 + 1, 63):                                                  # its shadow on the stones
        for y in (61, 62, 63):
            if y < 63 or 36 <= x <= 60:
                v.base.put(x, y, M('speak_cobble', 0.6, 0.5))
                kinds[(x, y)] = 'shadow'
    put_sprite(v.base, CAR, x0, y0, CAR_LEGEND, kinds, 'car')
    for cx in (4, 20):
        for j, row in enumerate(WHEEL):
            for i, ch in enumerate(row):
                p = {'t': M('speak_black', 3.4, 0.6), 's': M('oak', 4.8, 0.9), 'O': M('brass', 6.0, 0.9),
                     '.': M('speak_black', 0.6, 0.4)}[ch]
                if ch == '.' and (i in (0, 8) or j in (0, 8)):
                    continue                                                     # off the wheel's corners
                v.base.put(x0 + cx + i, y0 + 13 + j, p)
                kinds[(x0 + cx + i, y0 + 13 + j)] = 'car'
    for y in range(45, 57):                                                      # the headlamp's beam
        for x in range(62, 64):
            if abs(y - 50.5) <= 1.5 + (x - 61) * 0.8:
                v.base.put(x, y, C('#4A4232' if x == 63 else '#6A5A36'))
    for j, row in enumerate([".cc.", "cwwh", "cwwh", ".cc."]):                    # and the headlamp
        for i, ch in enumerate(row):
            if ch != '.':
                v.base.put(x0 + 27 + i, y0 + 8 + j, C({'w': '#FFF8E0', 'h': '#FFDE88', 'c': '#C08A38'}[ch]))


# ---- the party

#          01234567890
HORN = ["..hh.hh....",
        "..hhhhhh...",
        ".hhhhhhhhh.",
        "..ddddd....",
        "..dddddd...",
        "...ddss....",
        "..ddd..s...",
        ".dddde.s.SS",
        "dddaaaesSSS",
        "dddaaas.SS.",
        "dddaas.aSS.",
        ".ddaasaeS..",
        ".dddeasSS..",
        ".dddde.S..."]
PLAYER = [["..........."] + HORN + [".tttttt....",            # down on the beat, knees bent
                                   ".ttt.ttte..",
                                   ".ttt..tte.."],
          HORN + [".tttttt....",                              # and up
                  "..tt.tte...",
                  "..tt...te..",
                  ".ttt...tte."]]
# the player stands against the light: a silhouette, only the horn lit
PLAYER_LEGEND = {'h': '#160B0C', 'd': '#1E0F10', 'a': '#321A16', 't': '#1A0D0E', 'e': '#8A4A1C', 's': '#FFF6D0',
                 'S': '#FFF6D0'}


def party(k):
    """What shows through the open door, the whole width of it: warm gold, brightest
    at the top, and the player. {(x, y): colour}."""
    x0, y0, x1, y1 = LEAF
    out = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = (y - y0) / (y1 - y0)
            c = GOLD[2] if t < 0.3 else GOLD[3] if t < 0.7 else mix(GOLD[3], GOLD[4], 0.5) if t < 0.9 else GOLD[4]
            out[(x, y)] = c
    for j, row in enumerate(PLAYER[SWAY[k]]):
        for i, ch in enumerate(row):
            if ch in PLAYER_LEGEND:
                out[(x1 - 10 + i, y0 + j)] = PLAYER_LEGEND[ch]
    return out


def door_frames(v):
    """The door, frame by frame where it is open: the leaf swung in, narrower and nearer the
    hinge on the left, its edge catching the gold; the party in the gap."""
    x0, y0, x1, y1 = LEAF
    w = x1 - x0 + 1
    out = []
    for k in range(FRAMES):
        f = {}
        g = GAP[k]
        if g:
            inside = party(k)
            lw = w - g
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    i = x - x0
                    cut = 1 if i > lw * 0.5 and g > 4 else 0
                    if i < lw and y >= y0 + cut and y <= y1 - cut:
                        sx = x0 + int(i * w / lw)
                        c = v.colour(v.base.get(sx, y), x, y, k)
                        f[(x, y)] = mix(c, '#000000', 0.35)
                        if i == lw - 1:
                            f[(x, y)] = GOLD[2] if y < y1 - 2 else GOLD[3]
                    elif i < lw:
                        f[(x, y)] = GOLD[5]
                    else:
                        f[(x, y)] = inside[(x, y)]
        out.append(f)
    return out


EYES = {
    'mid':   ["gbbbggbbbg", "gwkwggwkwg", "gwkwggwkwg"],
    'left':  ["gbbbggbbbg", "gkwwggkwwg", "gkwwggkwwg"],
    'right': ["gbbbggbbbg", "gwwkggwwkg", "gwwkggwwkg"],
    'wink':  ["ggggggbbbg", "gbbbggwkwg", "ggggggwkwg"],
}


def peephole(v):
    """The peephole, frame by frame where it is open: the shutter slid half way, or a bar of
    gold with a pair of eyes in it."""
    x0, y0, x1, y1 = SLIT
    out = []
    for k in range(FRAMES):
        f = {}
        if SLOT[k] == 1:
            for y in range(y0, y1 + 1):
                for x in range(x0 + 4, x1 + 1):
                    f[(x, y)] = GOLD[2]
        elif SLOT[k] == 2:
            rows = EYES[LOOK[k]]
            for j, row in enumerate(rows):
                for i in range(8):
                    ch = row[i + 1]
                    f[(x0 + i, y0 + j)] = {'g': GOLD[1] if j == 0 else GOLD[2], 'b': '#3A1A0C',
                                           'w': '#FFFFFF', 'k': '#140806'}[ch]
        out.append(f)
    return out


# ---- what drifts out

NOTES = {'one': [".##", ".#.", ".#.", "##.", "##."],
         'two': [".####", ".#..#", ".#..#", "##.##", "##.##"]}
# each note: its shape, the frame it leaves the door, and where it is each frame after
FLIGHTS = [('two', 17, [(30, 42), (32, 38), (35, 35), (39, 32), (43, 30), (47, 28), (50, 27)]),
           ('one', 19, [(30, 41), (32, 38), (34, 35), (37, 33), (41, 31), (45, 29), (49, 28), (52, 27)]),
           ('one', 2, [(30, 40), (32, 37), (34, 34), (38, 32), (42, 30), (46, 29), (49, 28)])]


def notes():
    """The gold notes drifting out of the door and up over the car, fading as they go. n frames
    of {(x, y): alpha}."""
    out = [dict() for _ in range(FRAMES)]
    for (shape, at, path) in FLIGHTS:
        for j, (px, py) in enumerate(path):
            a = {1: 0.3, 2: 0.65}.get(len(path) - j, 1.0)
            for q, row in enumerate(NOTES[shape]):
                for i, ch in enumerate(row):
                    if ch == '#':
                        out[(at + j) % FRAMES][(px + i, py + q)] = a
    return out


def puffs(n, x, y, every=5, life=6):
    """A car's exhaust: a puff every few frames from (x, y), growing as it drifts left and up
    and thinning to nothing. n frames of {(x, y): alpha}."""
    shapes = [["###", "##."], [".##.", "####", "##.."], [".###.", "#####", "####.", ".##.."],
              [".##..", "#.###", "###.#", ".###."], ["..##.", "#...#", "#...#", ".##.."],
              ["..#..", "#....", "....#", ".#..."]]
    out = [dict() for _ in range(n)]
    for s in range(0, n, every):
        for j in range(life):
            sh = shapes[min(j, len(shapes) - 1)]
            px, py = int(round(x - 1.7 * j)), int(round(y - 0.9 * j)) - len(sh) // 2
            for q, row in enumerate(sh):
                for i, ch in enumerate(row):
                    if ch == '#':
                        out[(s + j) % n][(px - len(row) + i, py + q)] = [0.9, 0.8, 0.66, 0.5, 0.34, 0.2][j]
    return out


def shaft(k):
    """The bar of light out of the peephole, in the air down to the stones: {(x, y): alpha}."""
    out = {}
    if SLOT[k] == 2:
        x0, _, x1, y1 = SLIT
        for y in range(y1 + 2, 62):
            t = (y - y1) / (61 - y1)
            for x in range(64):
                if x0 - 2.2 * t <= x <= x1 + 2.2 * t:
                    out[(x, y)] = 0.28 * (1 - t) ** 0.8 + 0.06
    return out


# ---- the picture

def paint(v):
    """The alley, its lights and its moving things, into v (the face or the art version)."""
    kinds = {}
    brick_wall(v, kinds)
    street(v, kinds)
    cobbles(v, kinds)
    fan = doorway(v, kinds)
    lamp_and_cat(v, kinds)
    car(v, kinds)
    if v.art:
        upstairs(v, kinds)
    x0, y0, x1, y1 = LEAF

    # the lamp: a cone down the wall and the door's left side
    bx, by = BULB

    def lamp(x, y, k):
        if y < by:
            return 0.0
        reach = 3.0 + 1.05 * (y - by)
        off = abs(x - bx) / reach
        if off > 1.15:
            return 0.0
        d = math.hypot(x - bx, y - by)
        s = 4.2 * max(0.0, 1 - d / 40) * min(1.0, (1.15 - off) / 0.3)
        return s if kinds.get((x, y)) != 'lamp' else 0.0

    # the party: gold on the wall round the door, and a hard wedge over the step, the stones and the car
    halo = fk.glow(x1, 45, 22, 3.4, squash=0.9)

    def gold(x, y, k):
        g = GAP[k] if k is not None else 0
        if not g or y < 28:
            return 0.0
        what = kinds.get((x, y))
        s = halo(x, y, k) * OPEN[k]
        if what == 'door':
            return 0.0
        if what in ('ground', 'step'):
            d = y - y1
            left, right = x1 + 1 - g - 0.6 * d, x1 + 1 + 3.2 * d
            if left <= x <= right:
                s += 4.6 - 0.10 * max(0, x - x1) - 0.12 * d
        elif what == 'car':
            right = x1 + 1 + 1.9 * (4 + g * 0.6) + (y - 50) * 0.45
            if x <= right and y >= 43:
                s += 4.2 - 0.12 * (x - 32)
        elif what == 'arch' and x > x1 and y > SPRING:
            s += 3.0 * OPEN[k]
        return s

    # the bar of gold the peephole drops on the step and the stones
    def bar(x, y, k):
        if k is None or not SLOT[k] or kinds.get((x, y)) not in ('ground', 'step'):
            return 0.0
        if not 56 <= y <= 61 or abs(x + 0.5 - CX) > 5 + 0.7 * (y - 57):
            return 0.0
        return (2.2 if SLOT[k] == 2 else 1.2) - 0.35 * abs(y - 59)

    # the car's headlamp, on the stones in front and the air round it
    head = fk.glow(60, 50, 9, 2.0)
    v.lights += [lamp, gold, bar, lambda x, y, k: head(x, y, k) * (1 if x >= 58 else 0.4)]
    v.tints.append((lambda x, y, k: 0.10 * lamp(x, y, k), fk.GLOW['lamp']))
    v.tints.append((lambda x, y, k: 0.08 * gold(x, y, k) + 0.08 * bar(x, y, k), '#C07818'))

    if v.art:
        v.lights.append(lambda x, y, k: window_glow(x, y) if y < 26 and kinds.get((x, y)) in ('wall', 'escape')
                        else 0.0)

    # the fanlight: a dim glow, brighter while the door is open
    frames = []
    for k in range(FRAMES):
        a = 0.28 + 0.72 * OPEN[k] if GAP[k] else 0.28 + (0.12 if SLOT[k] else 0)
        bright, dark = mix('#1E120C', GOLD[2], a), mix('#140C0A', GOLD[4], 0.6 * a)
        if k in (19, 0):
            bright, dark = dark, bright
        col = {'ray': bright, 'gap': dark, 'hub': mix('#241408', GOLD[1], a)}
        frames.append({p: col[q] for p, q in fan.items() if p[1] >= 28})
    v.anim('fan', frames, role='light', lit=False)
    door = door_frames(v)
    v.anim('door', door, role='light', lit=False)
    wet = {(x, y) for (x, y), q in kinds.items() if q == 'ground' and 6 <= x <= x1 + 3 and (x, y) not in v.base.px}
    shine = fk.reflection(v, FRAMES, wet, y1 + 2, strength=0.8, streak=0.6,
                          source=lambda k, x, y: door[k].get((x, y)) if GAP[k] and x > x1 - GAP[k] else None)
    v.anim('wet', shine, role='light', lit=False)
    v.anim('shaft', fk.over(v, [shaft(k) for k in range(FRAMES)], GOLD[2]), role='light', lit=False)
    v.anim('peephole', peephole(v), role='light', lit=False)
    v.anim('cat', cat_frames(v), role='light', lit=False)
    smoke = []
    for k, f in enumerate(puffs(FRAMES, 34, 58)):                               # grey, gold in the party's light
        smoke.append({p: mix(v.colour(v.base.get(*p) or v.back.get(*p), *p, k), mix('#B8AC9C', '#FFD890', OPEN[k]), a)
                      for p, a in f.items() if not (GAP[k] and p in door[k])})
    v.anim('exhaust', smoke, lit=False)
    v.anim('notes', fk.over(v, notes(), '#FFD45C'), lit=False)
    if v.art:
        v.anim('dancers', dancers(v), role='light', lit=False)
        v.anim('rail', [rail(v)] * FRAMES, role='light', lit=False)


# ---- the art version: upstairs

WIN = (13, 3, 28, 17)
BLIND = [(3, '#B87828'), (8, '#E4A444'), (17, '#D08A34')]
DANCE = [["................",
          ".f........hhhh..",
          "..fbb....hhhhhh.",
          "..bbbb....mmm...",
          "..bbbb....mmm...",
          "...b..a....m....",
          "..ddddaa.mmmmm..",
          ".addd..aammmmmm.",
          "a.ddd...mmmmm.m.",
          "..ddd....mmmm.m.",
          "..dddd...mmmm...",
          ".fFfFfF..mm.mm..",
          "..l...l..mm..mm.",
          "..l...ll.mm...mm",
          "..l......mm....."],
         ["...f............",
          "....fbb..hhhh...",
          "....bbbbhhhhhh..",
          "....bbbb.mmm....",
          ".....b...mmm....",
          "..a........m....",
          "...addd.ammmm...",
          "....dddaammmmm..",
          "....ddd..mmmmm..",
          "....ddd..mmm.m..",
          "...dddd..mmm....",
          "..FfFfFf.mmmm...",
          "...l..l..mm.mm..",
          "..ll..l..mm..mm.",
          "..l......mm...m."]]
STEPS = [0, 0, 0, 1, 1] * 4


def window_glow(x, y):
    """The upstairs window's light on the wall and the fire escape."""
    d = math.hypot(x - 20.5, y - 11)
    return 2.2 * max(0.0, 1 - d / 19)


def upstairs(v, kinds):
    """The window over the door, its blind lit gold; a dark one beside it; the fire escape; the moon."""
    x0, y0, x1, y1 = WIN
    for y in range(y0 - 1, y1 + 2):
        for x in range(x0 - 1, x1 + 2):
            v.base.put(x, y, M('speak_stone', 3.6, 1.0))
    for x in range(x0 - 2, x1 + 3):
        v.base.put(x, y1 + 1, M('speak_stone', 4.4, 1.0))
        v.base.put(x, y0 - 2, M('speak_stone', 4.0 if x % 5 else 3.0, 1.0))
    for x in range(x0 + 3, x1 - 2):
        v.base.put(x, y0 - 3, M('speak_stone', 4.4, 1.0))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v.base.put(x, y, C(fk.stops_colour(BLIND, y)))
    for y in range(2, 14):                                                        # the dark window beside it
        for x in range(37, 48):
            edge = x in (37, 47) or y == 2
            bar = x == 42 or y == 8
            v.base.put(x, y, M('speak_stone', 3.0, 0.8) if edge else M('speak_black', 1.6, 0.5) if bar
                       else C('#141C34' if (x + y) % 9 < 2 else '#0D1326'))
    for (x, y) in landing():
        v.base.put(x, y, M('speak_black', 6.2 if y in (16, 20) else 5.2, 1.0))
        kinds[(x, y)] = 'escape'
    v.base.put(58, 4, C(fk.stops_colour(SKY, 4)))                                # the moon, where a star was
    for j, row in enumerate(["..##", ".##.", "##..", "##..", "##..", ".##.", "..##"]):
        for i, ch in enumerate(row):
            if ch == '#':
                v.base.put(58 + i, 3 + j, C('#F4E8C0'))


def landing():
    """The fire escape's pixels: its landing and railing, and the ladder down."""
    out = set()
    for x in range(9, 54):
        out |= {(x, 20), (x, 16)}
        if x % 2:
            out.add((x, 21))
        if x % 4 == 1:
            out |= {(x, y) for y in range(16, 20)}
    for y in range(22, 34):
        out |= {(46, y), (50, y)}
        if y % 3 == 0:
            out |= {(x, y) for x in range(46, 51)}
    return out


def rail(v):
    """The landing's iron, in front of the dancers."""
    return {p: v.colour(v.base.get(*p), p[0], p[1], 0) for p in landing()
            if WIN[0] <= p[0] <= WIN[2] and WIN[1] <= p[1] <= WIN[3]}


def dancers(v):
    """The shadows on the blind, turn about."""
    x0, y0, _, _ = WIN
    out = []
    for k in range(FRAMES):
        f = {}
        for j, row in enumerate(DANCE[STEPS[k]]):
            for i, ch in enumerate(row):
                if ch != '.':
                    under = fk.stops_colour(BLIND, y0 + j)
                    f[(x0 + i, y0 + j)] = mix(under, '#4A220E', 0.85 if ch != 'F' else 0.5)
        out.append(f)
    return out


def story_sheet(frames=(0, 2, 4, 6, 9, 10, 12, 14), art=False, scale=8, name=None, box=(0, 0, 63, 63)):
    """Zooms of the frames that tell the story (the kit's own shows 0 and N/2)."""
    import json
    import pathlib
    from PIL import Image
    from lib import render_frames
    out = os.path.join(fk.DESIGNS, SLUG)
    sc = json.loads(pathlib.Path(os.path.join(out, 'art' if art else '', 'scene.json')).read_text())
    fr = render_frames(sc)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    cols = min(len(frames), 2 if scale >= 8 else 4)
    rows = -(-len(frames) // cols)
    sheet = Image.new('RGB', (cols * (w + 8) - 8, rows * (h + 8) - 8), (60, 60, 60))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8')).resize((w, h), Image.NEAREST)
        sheet.paste(im, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
    p = os.path.join(out, name or ('story-art.png' if art else 'story.png'))
    sheet.save(p)
    return p


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    story_sheet()
    story_sheet(art=True)
