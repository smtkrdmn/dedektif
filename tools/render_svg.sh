#!/usr/bin/env bash
# Render an SVG to PNG with headless Chrome.
# Usage: tools/render_svg.sh input.svg output.png WIDTH HEIGHT
set -euo pipefail
in="$(realpath "$1")"; out="$(realpath -m "$2")"; w="${3:-1800}"; h="${4:-900}"
tmp="$(mktemp -d)"
printf '<html><body style="margin:0"><img src="file://%s" width="%s" height="%s"></body></html>' "$in" "$w" "$h" > "$tmp/r.html"
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
  --allow-file-access-from-files --window-size="$w,$h" --screenshot="$out" "file://$tmp/r.html" >/dev/null 2>&1
rm -rf "$tmp"
echo "$out"
