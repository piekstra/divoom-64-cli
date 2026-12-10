#!/bin/sh
# Assemble the deployable site: site/build.sh OUT_DIR
#
# Copies the site's files, designs/catalogue.json, designs/playlists.json and
# designs/gallery/ into OUT_DIR. OUT_DIR may be missing, empty, or an earlier
# output of this script, which is cleared first; anything else is refused, so
# a mistyped path cannot be emptied.
set -eu

if [ "$#" -ne 1 ] || [ -z "$1" ]; then
  echo "usage: site/build.sh OUT_DIR" >&2
  exit 2
fi

site=$(CDPATH="" cd -- "$(dirname -- "$0")" && pwd -P)
root=$(CDPATH="" cd -- "$site/.." && pwd -P)
marker=.pixoo-site-build

for f in "$root/designs/catalogue.json" "$root/designs/playlists.json" "$site/index.html" "$site/soundtracks.json"; do
  if [ ! -f "$f" ]; then
    echo "build.sh: missing $f" >&2
    exit 1
  fi
done
if [ ! -d "$root/designs/gallery" ]; then
  echo "build.sh: missing $root/designs/gallery" >&2
  exit 1
fi

created=0
[ -d "$1" ] || created=1
mkdir -p -- "$1"
out=$(CDPATH="" cd -- "$1" && pwd -P)

case "$out" in
  / | "$root" | "$site" | "$site"/* | "$root/designs" | "$root/designs"/* | "$root/src" | "$root/src"/*)
    [ "$created" = 0 ] || rmdir -- "$out"
    echo "build.sh: refusing to build into $out" >&2
    exit 2
    ;;
esac

if [ -n "$(ls -A -- "$out")" ]; then
  if [ ! -f "$out/$marker" ]; then
    echo "build.sh: $out is not empty and was not made by build.sh; choose an empty or new directory" >&2
    exit 2
  fi
  # An earlier build: clear it so removed files do not linger.
  rm -rf -- "${out:?}"/* "${out:?}"/.[!.]* "${out:?}"/..?*
fi

cp -R -- "$site"/. "$out"/
rm -f -- "$out/build.sh" "$out/TUNES.md"
# Tools for working on the site, not part of it.
rm -rf -- "$out/dev"
find "$out" -name .DS_Store -exec rm -f -- {} +
cp -- "$root/designs/catalogue.json" "$out/catalogue.json"
cp -- "$root/designs/playlists.json" "$out/playlists.json"
cp -R -- "$root/designs/gallery" "$out/gallery"
: > "$out/$marker"

echo "build.sh: site assembled in $out"
