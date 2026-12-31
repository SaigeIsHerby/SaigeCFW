#!/bin/bash
# Build TWiLight Menu++ and lay out the DSi SD card files, as upstream's release.yml does.
# Usage: saigecfw/build-saigecfw.sh <new output folder>     needs: docker, git, curl, 7z, python3
# Each component group builds in its own source copy: `make -j` and shared trees both break
# (universal/bootstub and universal/bootloader_menu are shared between components).
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:?output folder}"); [ ! -e "$out" ] || { echo "$out already exists"; exit 1; }
mkdir -p "$out/src" "$out/log" "$out/sd" "$out/nds-bootstrap"
git clone -q --recurse-submodules "$here/.." "$out/src/base"
cd "$out/src/base"
curl -fsSL -o "$out/pages.7z" https://github.com/DS-Homebrew/twilight-manual/releases/download/pages/pages.7z
7z x -y -omanual/nitrofiles "$out/pages.7z" >/dev/null
curl -fsSL -o "$out/nb.7z" https://github.com/DS-Homebrew/nds-bootstrap/releases/download/v2.17.0/nds-bootstrap.7z
7z x -y -o"$out/nds-bootstrap" "$out/nb.7z" >/dev/null
# SaigeCFW: recolour the manual pages (needs python3 with Pillow, numpy, scipy)
python3 "$here/make_matching.py" manual "$out/src/base"
# The themes, fonts, logo and icons are already in the patch; tools/ draws them again
group() { n=$1; shift; cp -a "$out/src/base" "$out/src/$n"
  # same path as upstream's CI, because one component embeds its source path
  docker run --rm -v "$out/src/$n:/__w/TWiLightMenu/TWiLightMenu" -w /__w/TWiLightMenu/TWiLightMenu devkitpro/devkitarm:20241104 bash -ec '
    git config --global --add safe.directory "*"; export PROJECT=$PWD
    for c in "$@"; do t=dist; [ $c != resources ] || t=; make -C $c $t PROJECT=$PWD; done' _ "$@" > "$out/log/$n.txt" 2>&1; }
pids=(); group a romsel_dsimenutheme booter 3dssplash & pids+=($!)
group b romsel_r4theme gbapatcher slot1launch resources & pids+=($!)
group c romsel_aktheme quickmenu booter_fc & pids+=($!)
group d title settings manual imageview & pids+=($!)
for p in "${pids[@]}"; do wait $p || { echo "build failed, see $out/log"; exit 1; }; done
cd "$out/sd"; for g in a b c d; do cp -a "$out/src/$g/7zfile/." .; done
mkdir -p _nds/nds-bootstrap _nds/TWiLightMenu/{icons,extras/fonts,gamesettings,boxart} _nds/TWiLightMenu/{3dsmenu,akmenu,dsimenu,r4menu}/themes "DSi&3DS - SD card users/_nds"
cp "$out"/nds-bootstrap/{release-bootstrap.ver,nds-bootstrap-release.nds} _nds/
cp "$out/nds-bootstrap/nds-bootstrap-hb-release.nds" "DSi&3DS - SD card users/_nds/"
printf 'TWiLight Menu++: %s\nnds-bootstrap: %s\n\nRocketRobz, ahezard\n' "v27.25.1 (SaigeCFW 1.3)" "$(cat _nds/release-bootstrap.ver)" > version.txt
cp -r "DSi - CFW users/SDNAND root/." .; cp -r "DSi - SD card users/." .; cp -r "DSi&3DS - SD card users/." .
mkdir "$out/unused"; mv *" users" "Better DSi Menu Music" "Extra UI Music" Multimedia "Virtual Console"* debug _nds/TWiLightMenu/{bootplg,gbaswitch}.srldr "$out/unused/"
find . -name .gitkeep -delete
echo "SD card files: $out/sd"
