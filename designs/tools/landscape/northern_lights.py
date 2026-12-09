import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import Grid, sprite, anim_sprite, frames_of, noise, smooth, FRAMES  # noqa: E402
from night_kit import (NightBuilder, color_sprite, grad, add_rgb, twinkle, spruce, hexc, fit_palette)  # noqa: E402

b = NightBuilder('northern-lights')
SKY = ("#030916", "#173450")
TREELINE = 46          # back row of spruces stands here; the snow field runs below


# ---- the aurora: a curtain whose bright lower hem sags low behind the forest
# in the middle and climbs the side bands, rays fading green -> violet upward.
def hem(x, t):
    base = 36.5 - 10.5 * ((x - 30) / 33) ** 2 if x <= 30 else 36.5 - 7.5 * ((x - 30) / 33) ** 2
    return base + 1.1 * math.sin(2 * math.pi * (x / 21.0 - t / FRAMES))


def top_edge(x):
    if x < 12:
        return 25 - (12 - x) * 2.5
    if x > 52:
        return 25 - (x - 52) * 1.7
    return 25.0


def strength(x):
    # strongest in the left band, steady across the middle, a little weaker on the right
    if x < 12:
        return 1.0
    if x > 52:
        return 0.8
    return 0.8 - 0.1 * (x - 12) / 40


GREEN = (34, 215, 120)
TEAL = (20, 150, 135)
VIOLET = (120, 44, 175)


def aurora_frame(t, top_fn=top_edge, hem_fn=hem, clip=True, gain=1.0):
    out = {}
    for x in range(64):
        yb = hem_fn(x, t)
        yt = top_fn(x)
        span = max(yb - yt, 1)
        band = 0.5 + 0.5 * math.sin(2 * math.pi * (x / 13.0 - t / FRAMES))
        fine = 0.75 + 0.25 * noise(x, 0, 3)
        ray = (0.38 + 0.62 * band ** 1.4) * fine
        for y in range(max(0, int(math.floor(yt))), min(TREELINE, int(math.ceil(yb)) + 2)):
            if clip and 12 <= x <= 52 and y < 25:
                continue
            if y > yb:
                s = 0.0
                inten = 0.35 if y - yb < 1 else 0.0
            else:
                s = (yb - y) / span
                inten = math.exp(-1.3 * s) * max(0.0, 1 - s ** 2.6)
                if yb - y < 1:
                    inten = 1.0
            inten *= ray * strength(x) * gain
            if inten < 0.06:
                continue
            gw = max(0.0, 1 - s) ** 1.4
            vw = s ** 1.2
            tw = max(0.0, 1 - abs(s - 0.4) * 2.6)
            add = [inten * (GREEN[i] * gw + TEAL[i] * tw * 0.5 + VIOLET[i] * vw * 1.7) for i in range(3)]
            add = [round(v / 6) * 6 for v in add]
            if max(add) < 6:
                continue
            out[(x, y)] = add_rgb(grad(*SKY, y), add)
    return out


AURORA = [aurora_frame(t) for t in range(FRAMES)]
fit_palette(AURORA, 100)
b.add(color_sprite(AURORA), 'bg', only='face')


# The art version: the same curtain, its rays climbing through the middle of the sky.
def art_top(x):
    return 3 + 2.5 * math.sin(x / 9.0 + 0.8) + (0 if x > 8 else (8 - x) * -0.6)


def art_hem(x, t):
    return hem(x, t) - 2.0 * math.exp(-((x - 30) / 16) ** 2)


ART_AURORA = [aurora_frame(t, art_top, art_hem, clip=False, gain=0.95) for t in range(FRAMES)]
fit_palette(ART_AURORA, 110)
b.art(color_sprite(ART_AURORA), 'bg')

# ---- stars, breathing softly, in the corners and low in the middle
STAR = [
    (56, 2, 0.0, 0.5), (61, 6, 0.3, 0.6), (54, 11, 0.6, 0.4), (62, 13, 0.15, 0.5), (59, 19, 0.8, 0.5),
    (8, 1, 0.45, 0.5), (2, 4, 0.7, 0.4), (10, 8, 0.1, 0.5),
    (17, 27, 0.55, 0.5), (46, 27, 0.25, 0.5), (31, 26, 0.85, 0.4), (55, 24, 0.4, 0.5),
]
STAR_LEGEND = {"a": "#5A6E8C", "b": "#A8B8D0", "c": "#F2F6FF"}
b.add(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in STAR]), STAR_LEGEND), 'bg')
# more stars where the clock and date sit, for the art version
ART_STAR = [(16, 5, 0.2, 0.5), (24, 2, 0.65, 0.4), (33, 7, 0.05, 0.5), (41, 3, 0.5, 0.5), (49, 9, 0.9, 0.4),
            (20, 13, 0.35, 0.5), (37, 16, 0.75, 0.5), (28, 20, 0.15, 0.4), (45, 21, 0.6, 0.5), (14, 22, 0.85, 0.4)]
b.art(anim_sprite(twinkle([(x, y, "abc", ph, d) for x, y, ph, d in ART_STAR]), STAR_LEGEND), 'bg')

# ---- snow field: drifts lit from the aurora side, a faint green cast near the trees
snow = {}
for y in range(TREELINE - 1, 64):
    for x in range(64):
        drift = 1.4 * math.sin(x / 7.0 + y * 0.9) + 1.0 * smooth(x, y, 6) - 0.5
        t = (y - TREELINE) / (63 - TREELINE)
        base = [143 + 55 * t, 162 + 48 * t, 200 + 36 * t]
        base = [v + drift * 5 for v in base]
        if y < TREELINE + 5:
            g = (TREELINE + 5 - y) / 5
            base = [base[0] - 6 * g, base[1] + 14 * g, base[2] + 2 * g]
        snow[(x, y)] = hexc([round(v / 6) * 6 for v in base])
fit_palette([snow], 24)
b.add(color_sprite(snow), 'bg')

# soft drift shadows and crests across the snow
drifts = Grid()
for x in range(64):
    for (y0, amp, k) in [(51, 1.2, 1), (56, 1.6, 2), (61, 1.3, 3)]:
        y = int(round(y0 + amp * math.sin(x / 9.0 + k * 2.1) + 0.6 * math.sin(x / 3.7 + k)))
        if smooth(x, k, 5) < 0.6:
            drifts.set(x, y, 'h')
            drifts.set(x, y + 1, 's')
b.add(sprite(drifts, {"h": "#DCE6F4", "s": "#A2B3D2"}), 'bg')

# ---- the forest: a far row of small spruces, then taller ones framing the sides
FAR = {"p": "#0E222C", "P": "#0A1A24", "s": "#4E6688", "S": "#3C5274", "t": "#1A1820"}
NEAR = {"p": "#16393A", "P": "#0D292C", "s": "#C4D4EA", "S": "#7F95BA", "t": "#2A1E1A"}

far = Grid()
for i, x in enumerate(range(1, 64, 3)):
    h = 6 + int(noise(x, 1, 4) * 5)
    base = TREELINE + (1 if noise(x, 2, 4) > 0.5 else 0)
    spruce(far, x, base, h, 5 + (h > 9), snowy=0.4, k=i)
b.add(sprite(far, FAR), 'bg')

near = Grid()
for (x, base, h, w) in [(3, 52, 24, 9), (9, 50, 15, 7), (14, 49, 9, 5),
                        (59, 52, 30, 10), (52, 50, 14, 7), (63, 51, 16, 6)]:
    spruce(near, x, base, h, w, snowy=0.7, k=x)
b.add(sprite(near, NEAR), 'deco')

# ---- the fox, sitting on the snow facing the lights; its tail flicks once a loop
FOX = {"o": "#C85E2A", "O": "#E58744", "d": "#8A3A1E", "w": "#ECE6DE", "W": "#B8BCCB",
       "k": "#24161A", "e": "#120C0E", "z": "#7C8EB6"}
BODY = [
    "....k.k.......",
    "...odOo.......",
    "..oOOoo.......",
    ".ooOeoo.......",
    "kooooood......",
    "..wwwod.......",
    "...wwOod......",
    "...wwOood.....",
    "...wwOoood....",
    "...wwOooood...",
    "...kwkoooood..",
    "...kwkooooood.",
    "..kk.kkdooooo.",
]
TAILS = [
    # resting: a bushy tail along the snow behind the haunch, white tip
    ["...........ooOOw..",
     ".............dooOww"],
    # the tip lifts a pixel
    ["................ww",
     "...........ooOOOw.",
     ".............ddo.."],
    # and two
    [".................w",
     "................Ow",
     "...........ooOOo..",
     ".............dd..."],
]
FX, FY = 36, 45


def fox(g, k, u):
    lift = [0] * 9 + [1, 2, 2, 2, 1, 0, 0]
    tail = TAILS[lift[k]]
    g.blit(BODY, FX, FY)
    ty = FY + len(BODY) - len(tail)
    g.blit(tail, FX, ty)
    # its shadow on the snow
    for x in range(FX + 1, FX + 17):
        if g.get(x, FY + len(BODY)) == '.':
            g.set(x, FY + len(BODY), 'z')


b.add(anim_sprite(frames_of(fox), FOX), 'anim')

b.finish({"gradient": list(SKY)}, ("#EEF6FF", "#9EF0C8"),
         {"title": "Northern Lights", "category": "nature",
          "description": "Green and violet lights ripple over a snowy spruce forest while a red fox flicks its tail. #aurora #winter #pixelart"},
         speed_ms=180)
