"""A review sheet for one design: face frames 0 and 8, art frames 0 and 8, at 4x.

    python review.py <slug>    -> <temp>/pixoo-designs/review-<slug>.png

Renders <slug>/scene.json and <slug>/art/scene.json from the output folder
(designs/build, or $PIXOO_DESIGNS) with `pixoo preview`.
"""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import DESIGNS, scratch_dir  # noqa: E402
from lib import render_frames  # noqa: E402

d = os.path.join(DESIGNS, sys.argv[1])
S, G = 256, 6
tiles = []
for path in (os.path.join(d, "scene.json"), os.path.join(d, "art", "scene.json")):
    if not os.path.exists(path):
        continue
    with open(path) as f:
        frames = render_frames(json.load(f))
    for k in (0, min(8, len(frames) - 1)):
        tiles.append(Image.fromarray(frames[k]).resize((S, S), Image.NEAREST))
if not tiles:
    sys.exit(f"no scene.json in {d}")
out = Image.new("RGB", (len(tiles) * (S + G) - G, S), (24, 24, 24))
for i, t in enumerate(tiles):
    out.paste(t, (i * (S + G), 0))
p = os.path.join(scratch_dir(), f"review-{sys.argv[1]}.png")
out.save(p)
print(p)
