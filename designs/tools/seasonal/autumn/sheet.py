"""Every frame of one scene on a sheet, enlarged.

    python sheet.py scene.json out.png [scale]
"""
import pathlib
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import render_frames  # noqa: E402


def sheet(scene_path, out, scale=5, cols=4, frames=None):
    s = json.loads(pathlib.Path(scene_path).read_text())
    fr = render_frames(s)
    idx = frames or list(range(len(fr)))
    rows = (len(idx) + cols - 1) // cols
    W = 64*scale+4
    img = Image.new('RGB', (cols*W, rows*W), (40,40,40))
    for k, i in enumerate(idx):
        f = Image.fromarray(fr[i]).resize((64*scale, 64*scale), Image.NEAREST)
        img.paste(f, ((k%cols)*W+2, (k//cols)*W+2))
    img.save(out)


if __name__ == '__main__':
    sheet(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv)>3 else 5)
