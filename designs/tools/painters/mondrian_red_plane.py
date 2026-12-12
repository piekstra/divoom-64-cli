"""mondrian-red-plane: Large Red Plane, from Artists II: Colour and Light.

After Piet Mondrian, Composition with Large Red Plane, Yellow, Black, Gray and Blue (1921), drawn
by us from the painting's idea and composition: never copied, traced or sampled. The large red
plane is the painting's; where the smaller planes sit is our own arrangement.

The picture. One large red plane sits off centre. Round it turn smaller planes of yellow, blue,
black, pale grey and off-white, no two of the whites and greys quite the same, divided by black
lines 2 and 3 px wide. Every meeting of two lines is a corner or a T, and some lines stop short
of the edge, where the planes on their two sides run together. Each plane has a very faint,
still brush texture in two close tones.

Face and art. On the art version the red plane is nearly square and sits high and to the right
of centre. On the face an off-white plane runs off the top and the right edge, the clock and date
stand on it, and the red plane lies below it.

The loop, 48 frames at 200 ms. The lines never move. The red warms, and its colour is handed
round the composition like light through coloured glass: the yellow turns amber, the grey below
it takes up straw, the white at the foot takes up a pale blue, the blue beside it brightens, and
the red above the blue warms once more. Each plane lets its tint go as the next takes it up, so
two planes at most are changing.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painters_kit as pk  # noqa: E402
from painters_kit import mix, noise, ease  # noqa: E402

SLUG = 'mondrian-red-plane'
FRAMES, SPEED = 48, 200
META = {"title": "Large Red Plane", "category": "creative",
        "description": "After Piet Mondrian, Composition with Large Red Plane, Yellow, Black, Gray and Blue (1921). "
                       "The arrangement of the smaller planes is our own. The lines stay still while colour passes slowly "
                       "from plane to plane. #mondrian #art #pixelart"}

LINE = '#121016'
# A plane's own colour, and the tint it takes up.
RED = ('#BE2018', '#D6361A')
YELLOW = ('#ECC01E', '#F0901C')
BLUE = ('#1C4494', '#3C7CC8')
STRAW = ('#BCC0BE', '#E6CC70')          # a pale grey
SKY = ('#DEDACC', '#9CBCDC')            # an off-white
WHITE, CREAM, GREY, BLACK = ('#E6E2D4',), ('#E0DAC4',), ('#CACBC4',), ('#1E1C22',)

# When each tint is taken up and let go: (first frame, full, letting go, gone).
PASS = {RED: ((3, 9, 9, 15), (33, 39, 39, 45)), YELLOW: ((9, 15, 15, 21),), STRAW: ((15, 21, 21, 27),),
        SKY: ((21, 27, 27, 33),), BLUE: ((27, 33, 33, 39),)}

# Planes and lines as x0, y0, x1, y1, both ends included.
PLAN = {
    True: {
        'planes': [((20, 10, 51, 43), RED), ((0, 0, 17, 13), CREAM), ((0, 17, 17, 31), YELLOW), ((0, 34, 17, 43), STRAW),
                   ((18, 0, 63, 7), WHITE), ((0, 47, 35, 63), SKY), ((36, 47, 51, 63), BLUE),
                   ((54, 10, 63, 27), GREY), ((54, 30, 63, 48), WHITE), ((54, 49, 63, 63), BLACK)],
        'lines': [(18, 0, 19, 43), (20, 8, 63, 9), (52, 10, 53, 63), (0, 44, 51, 46),
                  (0, 14, 17, 16), (0, 32, 17, 33), (34, 47, 35, 60), (54, 28, 61, 29)],
    },
    False: {
        'planes': [((10, 29, 47, 52), RED), ((0, 0, 7, 14), CREAM), ((0, 17, 7, 36), YELLOW), ((0, 39, 7, 52), STRAW),
                   ((8, 0, 63, 25), WHITE), ((0, 55, 27, 63), SKY), ((28, 55, 47, 63), BLUE),
                   ((51, 29, 63, 42), GREY), ((51, 45, 63, 54), WHITE), ((51, 55, 63, 63), BLACK)],
        'lines': [(8, 0, 9, 52), (10, 26, 63, 28), (48, 29, 50, 63), (0, 53, 47, 54),
                  (0, 15, 7, 16), (0, 37, 7, 38), (26, 55, 27, 61), (51, 43, 61, 44)],
    },
}


def tint(kind, k):
    return max((ease((k - a) / (b - a)) - ease((k - c) / (d - c)) for a, b, c, d in PASS.get(kind, ())), default=0)


def brushed(x, y, i, across):
    """Whether a pixel lies in one of plane i's slightly darker strokes: runs of 4 to 8 px."""
    u, v = (x, y) if across else (y, x)
    return noise((u + int(8 * noise(v, i, 61))) // 6, v // 2, 70 + i) < 0.34


def frame(k, art):
    f = {(x, y): WHITE[0] for y in range(pk.N) for x in range(pk.N)}
    for i, ((x0, y0, x1, y1), kind) in enumerate(PLAN[art]['planes']):
        c = mix(kind[0], kind[-1], tint(kind, k))
        dark = mix(c, '#000000', 0.025)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                f[(x, y)] = dark if brushed(x, y, i, x1 - x0 >= y1 - y0) else c
    for box in PLAN[art]['lines']:
        pk.lay(f, pk.rect(*box, LINE))
    return f


if __name__ == '__main__':
    problems, code = pk.build(SLUG, frame, META, ground='light', n=FRAMES, speed_ms=SPEED, keep=(LINE,))
    for version in ('face', 'art'):
        pk.key_frames(SLUG, (0, 9, 12, 15, 21, 27, 33, 39), version)
        pk.every_frame(SLUG, version)
    pk.panel_view(SLUG, (0, 15, 27))
    pk.finish(problems, code)
