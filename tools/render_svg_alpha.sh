#!/usr/bin/env bash
# Render an SVG to a PNG with transparent background (headless Chrome).
# Usage: tools/render_svg_alpha.sh input.svg output.png WIDTH HEIGHT
set -euo pipefail
in="$(realpath "$1")"; out="$(realpath -m "$2")"; w="$3"; h="$4"
tmp="$(mktemp -d)"
printf '<html><body style="margin:0;background:transparent"><img src="file://%s" width="%s" height="%s"></body></html>' "$in" "$w" "$h" > "$tmp/r.html"
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --default-background-color=00000000 \
  --allow-file-access-from-files --window-size="$w,$h" --screenshot="$out" "file://$tmp/r.html" >/dev/null 2>&1
rm -rf "$tmp"
echo "$out"
