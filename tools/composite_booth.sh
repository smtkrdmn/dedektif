#!/usr/bin/env bash
# Composite Walt (seated layer) over the Booth Four plate.
# Usage: tools/composite_booth.sh PLATE.png OUT.png
set -euo pipefail
plate="$1"; out="$2"
tmp="$(mktemp -d)"
here="$(cd "$(dirname "$0")/.." && pwd)"
"$here/tools/render_svg_alpha.sh" "$here/characters/src/walt/walt_layer_booth_seated.svg" "$tmp/walt.png" 800 960 >/dev/null
SCALE=${SCALE:-110}          # percent
X=${X:--265}; Y=${Y:-423}      # layer offset (default: Blender plate, table line at y=1215)
convert "$tmp/walt.png" -resize ${SCALE}% "$tmp/w.png"
# optional light match for painted plates: TINT=#rrggbb multiplies Walt by a warm tone
if [ -n "${TINT:-}" ]; then
  convert "$tmp/w.png" \( +clone -fill "$TINT" -colorize 100 \) -compose multiply -composite \( "$tmp/w.png" -alpha extract \) -compose CopyOpacity -composite "$tmp/w.png"
fi
# soft contact shadow on the booth back
convert "$tmp/w.png" -alpha extract -blur 0x18 \( +clone -fill black -colorize 100 \) +swap \
  -compose CopyOpacity -composite -channel A -evaluate multiply 0.4 +channel "$tmp/sh.png"
# gentle vignette
convert -size 2000x3000 radial-gradient:white-black -gravity center -crop 1080x1920+0+0 +repage \
  +level 55%,100% "$tmp/vig.png"
convert "$plate" "$tmp/sh.png" -geometry $((X+22))+$((Y+18)) -composite \
  "$tmp/w.png" -geometry ${X}+${Y} -composite \
  "$tmp/vig.png" -compose multiply -composite "$out"
rm -rf "$tmp"
echo "$out"
