"""jazz-trio: Jazz Trio, Music I: Late Night Radio's jazz night.

A small club's corner stage late at night, seen from a table near the front. One warm
spotlight falls through the haze onto the stage: on the face its beam rises out of the calm
dark under the date, a wedge of warm air that widens to a bright pool on the boards. A deep
red velvet curtain hangs behind, its folds lit where the beam spills on them and fading into
the dark above.

In the beam's middle a bassist in a dark suit stands behind his upright bass: its varnish
glowing amber, the scroll and tuners at his cheek, the f-holes and the pale bridge, the
endpin on the boards and their shadow under them. His left hand is high on the neck with the
elbow out; his right arm comes round the bass's side to pluck at the end of the fingerboard.
At the left a pianist sits side-on at a small black grand, the propped lid's edge gleaming in
a long diagonal and the gold of the plate showing under it. At the back right a drummer in a
dusty blue shirt sits behind a small kit: a cream bass drum head in a wine-red hoop, a rack
tom, a snare, the hi-hat open a crack and a ride cymbal tipped toward him, catching the light.
In the foreground the back of a listener's head is rimmed by the stage light, and on a little
round table a candle burns in a red glass beside a short glass of whisky.

The loop is one bar of the tune (16 frames at 144 ms, 104 bpm). The bassist plucks on every
beat (his hand pulls through the strings in frames 1-2, 5-6, 9-10 and 13-14) and sways once a
loop, his head, shoulders and the bass's scroll leaning toward the neck in frames 2-6 and away
in frames 10-14. The pianist's hands lift off the keys on the off-beats (frames 2-3, 10-11)
and move up a key for frames 4-7. The drummer's brush sweeps round the snare twice a loop and
his right hand taps the ride on two and four. Six thin ribbons of smoke drift right and rise
slowly through the beam, brighter where it lights them, each fading in and out over the loop
so the loop closes on nothing; the candle's flame and the glow through its glass breathe
gently. No pixel changes faster than twice a second.

The art version fills the space over the stage: the curtain's folds run up to a valance of
velvet swags with a gold fringe, a batten crosses the stage with two dark lamps and the
spotlight between them, its lens at the beam's apex, and the whole cone falls from it, with
four more ribbons of smoke high in the beam.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
import paint_kit  # noqa: E402
from music_kit import M, C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'jazz-trio'
FRAMES = 16
SPEED = 144          # a frame is a sixteenth at the tune's 104 bpm: the loop is one bar, a pluck a beat
META = {"title": "Jazz Trio", "category": "creative",
        "description": "A jazz trio plays under one warm spotlight on a small club stage: a double bass, a "
                       "grand piano and drums, with a candle and a drink on a table in front. "
                       "#jazz #livemusic #pixelart"}

# A warm charcoal for the players' suits and hair: the kit's cloth is cool and turns steel blue
# under the beam.
mk.register_ramps({
    'jazz_suit': ['#060405', '#0C0909', '#130E0E', '#1A1414', '#231B1A', '#2E2422', '#3B2F2B', '#4A3B35',
                  '#5C4A42', '#705A50', '#866C60'],
})

# ---- the spotlight: one warm beam from a lamp over the stage, centred on the bassist

CX = 32.0                         # the beam's middle, over the bass
APEX = (CX, 14.0)
FOOT = 57
BEAM = mk.cone(APEX, FOOT, 1.0, 22.0, soft=2.0)


def beam(x, y):
    return BEAM.get((x, y), 0.0)


def air_fade(v, y):
    """How much of the beam shows in the air at row y: on the face it rises out of the calm dark
    under the date; in the art version it runs up to the lamp."""
    if v.art:
        return smoothstep((y - 15) / 3.0)
    return smoothstep((y - 26) / 7.0)


def stage_light(v):
    v.lights.append(lambda x, y, k: 5.0 * beam(x, y))
    v.lights.append(paint_kit.glow(CX, 46, 40, 2.4))
    v.lights.append(paint_kit.glow(5, 38, 11, 1.6))          # the beam's edge on the pianist
    v.lights.append(paint_kit.glow(51, 38, 13, 1.6))         # and on the drummer
    v.tints.append((lambda x, y, k: 0.25 * beam(x, y), mk.SPOTLIGHT))


# ---- the curtain behind the stage: velvet folds, lit where the beam spills on them

RIDGES = [1.5, 6.5, 11.0, 16.5, 21.0, 26.5, 31.5, 37.0, 42.0, 47.0, 52.5, 57.0, 62.5]
SPILL = paint_kit.glow(CX, 42, 30, 3.0, squash=0.9)


def fold(x, y):
    """The curtain's fold profile at (x, y): 1 on a ridge facing out, -1 in a trough."""
    best = 9.0
    for i, r in enumerate(RIDGES):
        rx = r + 0.6 * math.sin(y / 7.0 + i * 1.7)
        d = x + 0.5 - rx
        if abs(d) < abs(best):
            best = d
    return math.cos(math.pi * min(1.0, abs(best) / 2.6))


def curtain(v):
    for y in range(N):
        show = smoothstep((y + 4) / 10.0) if v.art else smoothstep((y - 23) / 11.0)
        if show <= 0:
            continue
        for x in range(N):
            p = v.back.get(x, y)
            if p is None:
                continue
            f = fold(x, y)
            lit = SPILL(x, y, None) + 2.6 * beam(x, y)
            step = 1.0 + 0.9 * f + lit * (0.6 + 0.4 * f)
            c = v.tinted(paint_kit.ramp_colour('velvet', step), x, y, 0, 0.6)
            v.back.put(x, y, C(mix(p[1], c, show)))


def air(v):
    """The beam in the haze: a warm wedge over the curtain wherever nothing stands in front."""
    for (x, y), s in BEAM.items():
        if v.base.get(x, y) is not None or not (0 <= x < N and 0 <= y < N):
            continue
        if not v.art and near_calm(x, y):
            continue
        p = v.back.get(x, y)
        if p and p[0] == 'c':
            v.back.put(x, y, C(mix(p[1], mk.SPOT[3], 0.44 * s * air_fade(v, y))))


# ---- sprites

def grid(x0, y0, rows):
    """A character grid as {(x, y): char}, '.' and ' ' left out."""
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in '. ':
                out[(x0 + i, y0 + j)] = ch
    return out


def paint_grid(v, px, legend):
    for (x, y), ch in px.items():
        if ch in legend:
            mk.put(v, x, y, legend[ch])


# ---- the stage

BACK, FRONT = 48, 57      # the boards, back to front
LIP = 58                  # the stage's front edge


def pool(x, y):
    """The beam's bright pool on the boards."""
    d = math.hypot((x + 0.5 - CX) / 23.0, (y + 0.5 - 53.5) / 5.5)
    return smoothstep(1.25 * (1 - d))


# the shadows the players and their instruments throw on the boards under the beam:
# centre x, y, half width, half height, how many steps darker
SHADOWS = [(31.5, 56.6, 7.5, 1.3, 3.0), (14.0, 51.6, 10.0, 1.0, 1.4), (50.5, 49.6, 9.0, 0.9, 1.4)]


def shade(x, y):
    out = 0.0
    for (cx, cy, rx, ry, depth) in SHADOWS:
        d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
        out += depth * smoothstep(1.4 * (1 - d))
    return out


def stage(v):
    for y in range(BACK, FRONT + 1):
        for x in range(N):
            step = 0.9 + 4.6 * pool(x, y) + 0.4 * (y - BACK) / (FRONT - BACK) - shade(x, y)
            seam = y in (50, 53) and (x * 5 + y) % 9 == 0
            mk.put(v, x, y, M('wood', step - (0.9 if seam else 0.0), 0.4))
    for x in range(N):
        mk.put(v, x, BACK - 1, M('wood', 0.2, 0.15))       # the shadow where the boards meet the curtain
        mk.put(v, x, LIP, M('wood', 3.2 + 2.4 * pool(x, FRONT), 0.5))
        for y in range(LIP + 1, LIP + 3):
            mk.put(v, x, y, M('wood', 1.1 - 0.4 * (y - LIP), 0.25))
        for y in range(LIP + 3, N):
            mk.put(v, x, y, C('#08060A'))


# ---- the pianist at a small grand, side-on, at the left

PIANIST = [
    # 0    5    10
    "..HHh.....",   # 34 hair, lit on top
    ".hhFF.....",   # 35
    ".hfFFf....",   # 36 the nose toward the keys
    "..fff.....",   # 37
    ".JJcn.....",   # 38 shoulders, collar, neck
    "JjjjjJ....",   # 39
    "Jjjjjjs...",   # 40 the forearm toward the keys
    "Jjjjjj....",   # 41
    "Jjjjj.....",   # 42
    ".jjjj.....",   # 43
    ".jjjj.....",   # 44
    "..tttttt..",   # 45 thighs along the bench
    "wwwwwwwt..",   # 46 the bench; a shin down to the pedals
    ".w....wt..",   # 47
    ".w....wt..",   # 48
    ".w....wt..",   # 49
    ".w....wt..",   # 50
    ".w....woo.",   # 51
]
PIANIST_LEGEND = {
    'H': M('jazz_suit', 2.4, 0.8), 'h': M('jazz_suit', 0.8, 0.4),
    'F': M('skin_fair', 3.4, 0.9), 'f': M('skin_fair', 2.0, 0.5),
    'J': M('jazz_suit', 3.4, 0.9), 'j': M('jazz_suit', 1.4, 0.4), 'c': M('ivory', 3.4, 0.8),
    'n': M('skin_fair', 1.8, 0.5), 's': M('jazz_suit', 2.6, 0.7), 't': M('jazz_suit', 1.8, 0.5),
    'o': M('vinyl', 1.5, 0.6),
    'w': M('wood', 2.2, 0.6),
}

LID_HINGE, LID_TIP = (10, 39), (21, 30)


def lid_top(x):
    (x0, y0), (x1, y1) = LID_HINGE, LID_TIP
    return int(round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)))


def piano(v):
    """A small grand side-on: the keys at the pianist's end, the black case with its curved tail,
    the lid propped open toward the beam with its top edge gleaming, the gold plate inside."""
    px = {}
    for x in range(10, 22):
        t = lid_top(x)
        px[(x, t)] = 'L'
        px[(x, t + 1)] = 'l'
        for y in range(t + 2, 40):
            px[(x, y)] = 'i'
    for y in range(32, 40):
        px[(19, y)] = 'p'                           # the prop stick
    for x in range(12, 18):
        px[(x, 39)] = 'G'                           # the plate's gold, just over the rim
    for x in range(9, 22):
        px[(x, 40)] = 'R'                           # the rim
    for y in range(41, 46):
        x1 = {41: 22, 42: 22, 43: 21, 44: 21, 45: 20}[y]
        for x in range(9 if y < 45 else 10, x1 + 1):
            px[(x, y)] = 'Q' if (y == 42 and 11 <= x <= 19) else 'P'
    for x in range(6, 9):
        px[(x, 41)] = 'K'                           # the keys
        px[(x, 42)] = 'k'
    for y in range(46, 52):
        px[(10, y)] = 'g'
        px[(20, y)] = 'g'
        if y < 50:
            px[(13, y)] = 'p'
    for x in (12, 13, 14):
        px[(x, 50)] = 'b'
    px[(10, 52)] = 'b'
    px[(20, 52)] = 'b'
    legend = {
        'L': C('#FFE9B8'), 'l': M('vinyl', 2.4, 0.6), 'i': M('vinyl', 0.4, 0.2), 'p': M('vinyl', 2.6, 0.6),
        'G': M('brass', 2.4, 0.8), 'R': M('vinyl', 5.6, 1.0), 'P': M('vinyl', 0.9, 0.4), 'Q': M('vinyl', 2.6, 0.8),
        'K': M('ivory', 4.2, 0.9), 'k': M('vinyl', 1.0, 0.3), 'g': M('vinyl', 1.8, 0.5), 'b': M('brass', 3.0, 0.8),
    }
    paint_grid(v, px, legend)
    paint_grid(v, grid(0, 34, PIANIST), PIANIST_LEGEND)


def pianist_hands(v, k):
    """The pianist's hands over the keys, comping: they lift on the off-beats."""
    lift = 1 if (k % 8) in (2, 3) else 0
    slide = [0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0][k]
    f = {}
    for (x, y) in ((6 + slide, 40 - lift), (7 + slide, 40 - lift)):
        f[(x, y)] = v.colour(M('skin_fair', 3.6, 0.9), x, y, k)
    return f


# ---- the bassist and the double bass, the picture's middle and its story

SWAY = [0, 0, 1, 1, 1, 1, 1, 0, 0, 0, -1, -1, -1, -1, -1, 0]
PLUCK = [1 if k % 4 in (1, 2) else 0 for k in range(FRAMES)]       # the hand pulls through on each beat

# The player stands behind the bass: his head and shoulders over it, the right arm round its
# side to pluck, the left hand high on the neck with the elbow out.
BASSIST = [
    # 24  28   33
    "..HHHh........",   # 29 hair
    "..hhFF........",   # 30 his face turned down toward the neck
    "..hfFF........",   # 31
    "...ffF........",   # 32
    "....n.........",   # 33
    ".uVVVWVVu.....",   # 34 shoulders, the shirt between the lapels
    "uvvvvwvvvvu...",   # 35
    "uvvvvvvvvvvVV.",   # 36 the left elbow out past the neck
    "uvvvvvvvvvvvv.",   # 37
    "uvvvvvvvvvv...",   # 38
    "uvvvvvv.......",   # 39
    "uvvvv.........",   # 40
    "uvvv..........",   # 41
    ".vvv..........",   # 42
    ".vvv..........",   # 43
    ".ttt..........",   # 44
    ".ttt..........",   # 45
    ".Ttt..........",   # 46
    ".Tt...........",   # 47
    ".Tt...........",   # 48
    ".Tt...........",   # 49
    ".Tt...........",   # 50
    ".Tt...........",   # 51
    ".Tt...........",   # 52
    ".Tt...........",   # 53
    ".Ttt.......t..",   # 54
    "..ttt.....tt..",   # 55
    ".zzzz.....zzz.",   # 56
]
BASSIST_LEGEND = {
    'H': M('jazz_suit', 1.6, 0.6), 'h': M('jazz_suit', 0.6, 0.3),
    'F': M('skin_deep', 3.6, 0.9), 'f': M('skin_deep', 2.0, 0.5), 'n': M('skin_deep', 1.6, 0.5),
    'W': M('ivory', 2.6, 0.9), 'w': M('ivory', 1.2, 0.6),
    'V': M('jazz_suit', 3.0, 1.0), 'v': M('jazz_suit', 0.9, 0.35), 'u': M('jazz_suit', 1.8, 0.6),
    't': M('jazz_suit', 0.8, 0.35), 'T': M('jazz_suit', 1.8, 0.7),
    'z': M('vinyl', 1.4, 0.6),
}

BASS = [
    # 26   31   36
    "....dbsKd....",   # 38 shoulders, where the neck meets the body
    "...dBBsKbd...",   # 39
    "..dBgBsKbbd..",   # 40 upper bout
    "..dBBBsKbbd..",   # 41
    "..dBBBsKbbd..",   # 42
    "..dBBbsKbbd..",   # 43
    "...dBbsKbd...",   # 44 the waist, the fingerboard's end
    "...dbbsbbd...",   # 45
    "..dBbbsbbbd..",   # 46
    ".dBgobsbobbd.",   # 47 the f-holes
    "dBBobrrrbobbd",   # 48 the bridge between them
    "dBBobbpbbobbd",   # 49
    "dBobbbpbbbobd",   # 50
    "dBbbbbpbbbbbd",   # 51
    ".dbbbbpbbbbd.",   # 52
    "..dbbbbbbbd..",   # 53
    "...ddddddd...",   # 54
    "......e......",   # 55 the endpin
    "......e......",   # 56
]
BASS_LEGEND = {
    'B': M('wood', 5.0, 1.0), 'b': M('wood', 3.2, 0.8), 'd': M('wood', 1.0, 0.25), 'g': C('#FFD8A0'),
    'K': M('vinyl', 1.2, 0.4), 's': M('ivory', 2.6, 0.7),
    'r': M('ivory', 4.0, 0.9), 'p': M('vinyl', 0.8, 0.4), 'o': C('#120604'), 'e': M('chrome', 3.0, 0.7),
}
# the scroll: a tight dark curl over a one-pixel pegbox, set below his crown and to the side of
# his face, so his head is the only round lit shape up there; one pale catch of light on the
# curl's top, and a tuning key out to each side of the pegbox as single pixels (rows 30-33)
SCROLL = [
    # 31
    "..Lc",   # 30
    "..cc",   # 31
    ".pc.",   # 32
    "..cp",   # 33
]
SCROLL_LEGEND = {'L': M('ivory', 5.6, 0.4), 'c': M('wood', 0.6, 0.12), 'p': M('brass', 2.4, 0.4)}
assert all(len(r) == 13 for r in BASS) and all(len(r) == 14 for r in BASSIST)


def bass_group(k):
    """{(x, y): material} for the bassist and the bass in frame k, back to front."""
    s = SWAY[k]
    out = {}
    for (x, y), ch in grid(24, 29, BASSIST).items():
        dx = s if y <= 35 else 0
        out[(x + dx, y)] = BASSIST_LEGEND[ch]
    for (x, y), ch in grid(26, 38, BASS).items():
        out[(x, y)] = BASS_LEGEND[ch]
    # the neck, its top leaning with the player
    for y in range(34, 38):
        dx = s if y <= 34 else 0
        out[(32 + dx, y)] = M('ivory', 2.6, 0.7)
        out[(33 + dx, y)] = M('vinyl', 1.4, 0.5)
    for (x, y), ch in grid(31, 30, SCROLL).items():
        out[(x + s, y)] = SCROLL_LEGEND[ch]
    # the left hand high on the neck
    out[(32, 35)] = M('skin_deep', 3.8, 0.9)
    out[(33, 35)] = M('skin_deep', 2.6, 0.6)
    out[(34, 36)] = M('jazz_suit', 3.0, 1.0)
    # the right forearm round the bass's side, the cuff and the plucking hand
    for (x, y) in ((25, 42), (26, 43), (27, 43), (28, 44)):
        out[(x, y)] = M('jazz_suit', 3.0, 1.0)
    out[(29, 44)] = M('ivory', 3.4, 0.9)
    if PLUCK[k]:
        out[(29, 45)] = M('jazz_suit', 2.2, 0.8)
        out[(30, 45)] = M('skin_deep', 3.8, 0.9)
        out[(31, 46)] = M('skin_deep', 2.6, 0.6)
    else:
        out[(30, 44)] = M('skin_deep', 3.8, 0.9)
        out[(31, 45)] = M('skin_deep', 2.6, 0.6)
    return out


# ---- the drummer behind a small kit, at the back right

KIT = [
    # 38   43   48   53   58   63
    "YYYG......................",   # 32 the ride, tipped toward him
    ".yyYYY................c...",   # 33
    "....yyYY...........yYYYYy.",   # 34           the hi-hat, open a crack
    "....c.yy..............c...",   # 35
    "....c..............yYYYYy.",   # 36
    "....c...IIII..........c...",   # 37 the rack tom
    "....c...EDDD..........c...",   # 38
    "....c...EDDD...IIIII..c...",   # 39            the snare
    "....c.....DDDDDCCCCC..c...",   # 40 the bass drum
    "....c....DIIIIIccccc..c...",   # 41
    "....c...DIIIIIIID.c...c...",   # 42
    "....c...DIIIIIIID.c...c...",   # 43
    "....c...DIIIIIIID.c...c...",   # 44
    "....c...DIiiiiiID.c...c...",   # 45
    "....c...DiiiiiiiD.c...c...",   # 46
    "....c...DiiiiiiiD.c...c...",   # 47
    "...c.c...DiiiiiD.c.c.c.c..",   # 48
    "..c...c...DDDDD.c...c...c.",   # 49
]
KIT_LEGEND = {
    'Y': M('brass', 4.4, 1.0), 'y': M('brass', 2.0, 0.6), 'G': C('#FFF0B0'),
    'I': M('ivory', 3.6, 0.9), 'i': M('ivory', 2.4, 0.5),
    'D': M('lacquer', 2.0, 0.6), 'E': M('lacquer', 3.6, 0.9), 'c': M('chrome', 0.8, 0.3),
    'C': M('chrome', 3.6, 0.9),
}
DRUMMER = [
    # 47   53
    "..HHH..",   # 30
    "..FFf..",   # 31
    "..fFf..",   # 32
    "...n...",   # 33
    "UUUUUUU",   # 34 shoulders
    ".uuuuu.",   # 35
    ".uuuuu.",   # 36
    "..uuu..",   # 37
    "..uuu..",   # 38
]
DRUMMER_LEGEND = {
    'H': M('jazz_suit', 2.2, 0.8), 'F': M('skin_warm', 3.6, 0.9), 'f': M('skin_warm', 2.2, 0.5),
    'n': M('skin_warm', 1.6, 0.5), 'U': M('glass', 4.6, 1.0), 'u': M('glass', 3.0, 0.6),
}
assert all(len(r) == 26 for r in KIT)


def kit(v):
    paint_grid(v, grid(47, 30, DRUMMER), DRUMMER_LEGEND)
    paint_grid(v, grid(38, 32, KIT), KIT_LEGEND)


SWEEP = [56, 56, 55, 55, 54, 54, 55, 55]      # the brush hand's column, round the snare twice a loop


def drummer_arms(v, k):
    """The left hand sweeps a brush round the snare; the right taps the ride on two and four."""
    f = {}
    sleeve = M('glass', 4.2, 0.9)
    hand = M('skin_warm', 3.8, 0.9)
    hx = SWEEP[k % 8]
    f[(54, 35)] = sleeve
    f[(55, 36)] = sleeve
    f[(hx, 37)] = sleeve
    f[(hx, 38)] = hand
    tap = k % 8 in (3, 4)
    if tap:
        f[(46, 35)] = sleeve
        f[(45, 34)] = hand
    else:
        f[(46, 34)] = sleeve
        f[(46, 33)] = hand
    out = {p: v.colour(m, p[0], p[1], k) for p, m in f.items()}
    out[(hx + 1, 39)] = '#B8B8C4'           # the brush's wires on the snare
    return out


# ---- the foreground: a little round table with a candle in a glass and a drink, a listener

TABLE_C = (51.0, 59.6)
TABLE_R = (15.0, 2.3)


def table(v):
    """The top of a little round table in front of us, seen at a low angle: its far edge catches
    the stage light, the candle lights the rest, and its front edge drops into the dark."""
    cx, cy = TABLE_C
    rx, ry = TABLE_R
    for x in range(int(cx - rx) - 1, N):
        dx = (x + 0.5 - cx) / rx
        if abs(dx) >= 1:
            continue
        h = ry * math.sqrt(1 - dx * dx)
        top, bottom = int(math.floor(cy - h + 0.5)), int(math.floor(cy + h + 0.5))
        for y in range(top, bottom + 1):
            mk.put(v, x, y, M('wood', 2.8, 0.35) if y == top else M('wood', 1.8, 0.8))
        mk.put(v, x, bottom + 1, M('wood', 2.6, 0.6))
        for y in range(bottom + 2, N):
            mk.put(v, x, y, M('wood', 0.8, 0.3))


CANDLE = (45, 56)          # the glass's top-left


def candle_breath(n, lo=0.736, hi=0.984):
    """The candle's strength each frame, lo..hi: two uneven breaths a loop, each rise and fall a
    quarter of the loop long, so no pixel it lights goes up, down and up again in under 0.5 s.
    (paint_kit.flicker's quicker waver turns three times a loop: over 16 frames of 144 ms a pixel
    near a ramp step rose, fell and rose again in 3 frames.)"""
    w = [math.sin(2 * math.pi * 2 * k / n) + 0.3 * math.sin(2 * math.pi * (k / n + 0.1)) for k in range(n)]
    wl, wh = min(w), max(w)
    return [lo + (hi - lo) * (x - wl) / (wh - wl) for x in w]


def candle_glass(v):
    x0, y0 = CANDLE
    rows = [".rRr.", "aAWAa", "aAAAa", ".bab."]
    legend = {'r': C('#C85A34'), 'R': C('#FF9C58'), 'a': C('#9A3222'), 'A': C('#D85E34'), 'W': C('#FFB070'),
              'b': C('#5A1C14')}
    paint_grid(v, grid(x0, y0, rows), legend)


def drink(v):
    rows = ["G...G",
            "g...g",
            "gAaag",
            "gaWag",
            "GgggG"]
    legend = {'g': C('#4A4450'), 'G': C('#B8B0BC'), 'a': M('brass', 2.2, 0.9), 'A': M('brass', 4.0, 1.0),
              'W': C('#E8DCC8')}
    paint_grid(v, grid(52, 55, rows), legend)


LISTENER = [
    # 8    13   18   23
    "......eEEE........",   # 51 the back of a listener's head, a thin warm rim along its top
    ".....qhhhhE.......",   # 52 from the stage light up to his right
    ".....hhhhhhe......",   # 53
    ".....hhhhhhh......",   # 54
    ".....hhhhhhh......",   # 55
    "......hhhhh.......",   # 56
    ".......hhh........",   # 57
    "...rrrrcccrrrr....",   # 58 shoulders
    "..rcccccccccccr...",   # 59
    ".rcccccccccccccr..",   # 60
    ".cccccccccccccccc.",   # 61
    "cccccccccccccccccc",   # 62
    "cccccccccccccccccc",   # 63
]
LISTENER_LEGEND = {'h': C('#0A0608'), 'c': C('#0D0A10'), 'r': C('#6A3E28'),
                   'E': C('#C47E48'), 'e': C('#8C5634'), 'q': C('#4A2A1C')}


def listener(v):
    paint_grid(v, grid(8, 51, LISTENER), LISTENER_LEGEND)


def candle_frames(v, levels):
    """The flame over the glass and the glow through it, breathing with the candle (a light layer)."""
    x0, y0 = CANDLE
    out = []
    for k in range(FRAMES):
        t = max(0.0, min(1.0, (levels[k] - 0.72) / 0.28))
        out.append({(x0 + 2, y0 - 1): mix('#FFB868', '#FFF6DA', t),
                    (x0 + 2, y0 - 2): mix('#8A4422', '#FFC870', t),
                    (x0 + 2, y0): mix('#E07A40', '#FFC488', t),
                    (x0 + 2, y0 + 1): mix('#E0763A', '#FFBE80', t)})
    return out


# ---- smoke drifting through the beam

# Thin curling ribbons of smoke: x and row at the start of the loop, half length, px drifted a
# loop, phase, curl. Each fades in and out over the loop, so the loop closes on nothing.
WISPS = [(18, 31, 6, 7, 0.0, 0.8), (29, 29, 7, 6, 0.33, 0.6), (36, 33, 6, 7, 0.66, 0.8),
         (21, 38, 5, 6, 0.5, 0.7), (38, 41, 5, 6, 0.15, 0.7), (25, 34, 6, 6, 0.85, 0.7)]
ART_WISPS = [(24, 18, 7, 7, 0.25, 0.8), (34, 21, 7, 6, 0.6, 0.7), (27, 25, 6, 8, 0.9, 0.8),
             (38, 17, 5, 5, 0.45, 0.6)]


def smoke(v, under):
    wisps = WISPS + (ART_WISPS if v.art else [])
    out = []
    for k in range(FRAMES):
        dens = {}
        for (x0, y0, ln, drift, ph, amp) in wisps:
            t = (k / FRAMES + ph) % 1.0
            a = math.sin(math.pi * t) ** 2
            cx = x0 + drift * t
            cy = y0 - 2.0 * t
            for x in range(int(cx - ln) - 1, int(cx + ln) + 2):
                u = (x + 0.5 - cx) / ln
                if abs(u) >= 1:
                    continue
                env = (1 - u * u) ** 2
                yc = cy + amp * math.sin(2.4 * u + math.pi * t + ph * 6)
                for y in range(int(yc) - 2, int(yc) + 3):
                    d = a * env * math.exp(-((y + 0.5 - yc) / 0.75) ** 2)
                    dens[(x, y)] = dens.get((x, y), 0.0) + d
        f = {}
        for (x, y), d in dens.items():
            if not (0 <= x < N and 0 <= y < N):
                continue
            if not v.art and (near_calm(x, y) or y < 28):
                continue
            if (x, y) not in under:
                continue
            lit = beam(x, y) * air_fade(v, y)
            a = min(1.0, d) * (0.06 + 0.5 * lit)
            if a < 0.05:
                continue
            f[(x, y)] = mix(under[(x, y)], mix('#6A5A60', mk.SPOT[1], lit), a)
        out.append(f)
    return out


# ---- the art version: the curtain's valance, and the light rig over the stage

BATTEN = 10                # the pipe the lamps hang from
SWAG = 8                   # the valance's swags, px wide


def valance(v):
    """Swags of the same velvet along the top of the curtain, each hanging lowest in its middle,
    with a gold fringe along their edge."""
    for x in range(N):
        u = ((x + 0.5) % SWAG) / SWAG
        low = 2.6 + 2.2 * math.sin(math.pi * u)
        for y in range(0, int(low) + 2):
            if y <= low:
                step = 1.0 + 1.6 * (y / low) + 0.8 * math.sin(math.pi * u)
                v.back.put(x, y, C(paint_kit.ramp_colour('velvet', step)))
            elif y <= low + 1:
                v.back.put(x, y, C(mix(paint_kit.ramp_colour('brass', 3.0 + 1.5 * math.sin(math.pi * u)),
                                       '#000000', 0.15)))


def rig(v):
    """The batten across the stage, the spotlight hanging from it over the bass, its lens at the
    beam's apex, and two dark lamps beside it."""
    for x in range(N):
        v.base.put(x, BATTEN, M('chrome', 2.0, 0.6))
        v.base.put(x, BATTEN + 1, M('chrome', 0.8, 0.4))
    can = ["..c..", ".cCc.", "cCCCc", "cCCCc", ".LLL."]
    paint_grid(v, grid(30, BATTEN - 1, can), {'c': M('vinyl', 2.2, 0.6), 'C': M('vinyl', 3.8, 0.8),
                                              'L': C(mk.SPOT[0])})
    for x0 in (10, 50):
        paint_grid(v, grid(x0, BATTEN - 1, ["..c..", ".ccc.", "cCCCc", "cCCCc", ".lll."]),
                   {'c': M('vinyl', 1.2, 0.5), 'C': M('vinyl', 2.0, 0.6), 'l': C('#2E2224')})
    mk.halo(v, CX, BATTEN + 3.5, 5, mk.SPOT[1], strength=0.4)


# ---- the picture

def paint(v):
    mk.backdrop(v, mk.WALL)
    stage_light(v)
    curtain(v)
    levels = candle_breath(FRAMES)
    mk.light(v, CANDLE[0] + 1.5, CANDLE[1] + 1, 12, 3.4, tint='amber', tint_share=0.3, levels=levels)
    stage(v)
    if v.art:
        valance(v)
        rig(v)
    piano(v)
    kit(v)
    groups = [bass_group(k) for k in range(FRAMES)]
    frames = [{p: v.colour(m, p[0], p[1], k) for p, m in g.items()} for k, g in enumerate(groups)]
    still, moving = mk.still_and_moving(frames)
    for (x, y), c in still.items():
        mk.put(v, x, y, C(c))
    table(v)
    candle_glass(v)
    drink(v)
    listener(v)
    air(v)
    # what the smoke drifts over: the backdrop wherever nothing stands in front of it
    under = {(x, y): v.back.get(x, y)[1] for x in range(N) for y in range(N)
             if v.base.get(x, y) is None and v.back.get(x, y)}
    v.anim('smoke', smoke(v, under), role='light', lit=False)
    v.anim('bassist', moving, lit=False)
    v.anim('pianist', [pianist_hands(v, k) for k in range(FRAMES)], lit=False)
    v.anim('drummer', [drummer_arms(v, k) for k in range(FRAMES)], lit=False)
    v.anim('candle', candle_frames(v, levels), role='light', lit=False)


if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
