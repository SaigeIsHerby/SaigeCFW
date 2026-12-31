#!/bin/bash
# Draws every theme and packs it as the menu wants it. Usage: build_themes.sh <source folder>
# Needs docker (for grit, the DS picture converter), python3 with Pillow, numpy, fonttools, brotli.
set -e
here=$(cd "$(dirname "$0")" && pwd); src=$(realpath "$1"); themes=$src/7zfile/_nds/TWiLightMenu/dsimenu/themes
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
for t in Aurora Sage Sunset Sakura Daylight Carbon; do python3 -W ignore "$here/make_themes.py" $t "$w/$t" "$src/settings/gfx" & done; wait
docker run --rm -u "$(id -u):$(id -g)" -v "$w:/w" -w /w devkitpro/devkitarm:20241104 bash -ec '
  export PATH=$PATH:/opt/devkitpro/tools/bin
  for t in *; do (cd $t; mkdir grf
  for f in grit/*.png; do n=$(basename $f .png); grit $f -W1 -ftr -fh! -gb -gB4 -gTFF00FF -pn16 -o grf/$n.grf; done
  for f in background_grit/*.png; do n=$(basename $f .png); mkdir -p background; grit $f -W1 -ftr -fh! -gb -gB16 -gzl "-gT!" -o background/$n.grf; done) & done; wait'
for t in "$w"/*; do n=$(basename "$t"); rm -rf "$themes/$n"; mkdir "$themes/$n"; cp -r "$t"/{theme.ini,grf,background,ui,battery,volume,quickmenu,settings} "$themes/$n/"; done
python3 -W ignore "$here/make_settings_look.py" "$src"  # the settings and start screen of each theme
