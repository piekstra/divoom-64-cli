"""Face and art versions of several designs on one sheet, frame f of each.

    python sheet.py out.png slug [slug...] [--frame mid|first|N] [--size S]

Renders each <slug>/scene.json and <slug>/art/scene.json from the output
folder (designs/build, or $PIXOO_DESIGNS). --frame picks the frame shown:
`mid` (the default) is each design's middle frame, where a loop that starts
quiet is under way; `first` is frame 0; N is frame N, or the last frame of a
shorter loop.
"""
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landkit import DESIGNS  # noqa: E402
from lib import render_frames  # noqa: E402

args = [a for a in sys.argv[1:]]
for flag in ("--frame", "--size"):
    if flag in args and args.index(flag) + 1 >= len(args):
        sys.exit(f"{flag} needs a value")
frame = args[args.index("--frame") + 1] if "--frame" in args else "mid"
if frame not in ("mid", "first"):
    try:
        frame = int(frame)
    except ValueError:
        sys.exit(f"--frame takes mid, first or a frame number, not {frame}")
    if frame < 0:
        sys.exit(f"--frame takes mid, first or a frame number, not {frame}")
size = int(args[args.index("--size") + 1]) if "--size" in args else 192
args = [a for i, a in enumerate(args) if a not in ("--frame", "--size") and (i == 0 or args[i - 1] not in ("--frame", "--size"))]
out_path, slugs = args[0], args[1:]
G, L = 6, 14
cols = 2  # designs per row, each face + art
w = cols * (2 * size + G) + (cols - 1) * 3 * G
rows = (len(slugs) + cols - 1) // cols
sheet = Image.new("RGB", (w, rows * (size + L + G)), (20, 20, 20))
dr = ImageDraw.Draw(sheet)
for i, s in enumerate(slugs):
    x0 = (i % cols) * (2 * size + 4 * G)
    y0 = (i // cols) * (size + L + G)
    dr.text((x0, y0), s, fill=(230, 230, 230))
    for j, path in enumerate((os.path.join(DESIGNS, s, "scene.json"), os.path.join(DESIGNS, s, "art", "scene.json"))):
        if not os.path.exists(path):
            continue
        with open(path) as f:
            frames = render_frames(json.load(f))
        k = len(frames) // 2 if frame == "mid" else 0 if frame == "first" else min(frame, len(frames) - 1)
        im = Image.fromarray(frames[k])
        sheet.paste(im.resize((size, size), Image.NEAREST), (x0 + j * (size + G), y0 + L))
sheet.save(out_path)
print(out_path)
