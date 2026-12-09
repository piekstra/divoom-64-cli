"""Where the generators write.

DESIGNS is the output folder: $PIXOO_DESIGNS when it is set, otherwise
designs/build/ in this repository. Each design gets <DESIGNS>/<slug>/ with
scene.json and meta.json for the face and art/scene.json and art/meta.json
for the art version, which is what export.py reads.

scratch_dir() is for review images and other throwaway files: a folder under
the system temporary directory, made on first use.
"""
import os
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(TOOLS))
DESIGNS = os.path.abspath(os.environ.get('PIXOO_DESIGNS') or os.path.join(ROOT, 'designs', 'build'))
SCRATCH = os.path.join(tempfile.gettempdir(), 'pixoo-designs')


def scratch_dir(*parts):
    """SCRATCH/<parts...>, created if missing."""
    d = os.path.join(SCRATCH, *parts)
    os.makedirs(d, exist_ok=True)
    return d
