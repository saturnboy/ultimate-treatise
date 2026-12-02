#!/usr/bin/env bash
# Render docs/preview.html to docs/preview.png: the repo's social preview card,
# exactly 1280x640 pixels.
#
# Usage: .github/scripts/preview.sh             write docs/preview.png
#        .github/scripts/preview.sh --guides    write docs/preview-guides.png, with the
#                                               80px safe border drawn on it (a check;
#                                               do not upload that one)
#
# Not part of the build or the release: GitHub has no API for the social preview, so
# upload preview.png by hand under Settings > General > Social preview.
#
# Needs Firefox (headless; Safari cannot screenshot from the command line) and
# python3. The page draws the cover art as a CSS mask, which a browser refuses to load
# from file://, so docs/ is served on a throwaway local port for the capture. The
# page's fonts come from Google Fonts, so this needs the network. Set FIREFOX to use a
# browser somewhere other than /Applications.

set -euo pipefail

cd "$(dirname "$0")/../../docs"

firefox="${FIREFOX:-/Applications/Firefox.app/Contents/MacOS/firefox}"
[ -x "$firefox" ] || { echo "preview: no Firefox at $firefox (set FIREFOX)" >&2; exit 2; }

width=1280
height=640

case "${1:-}" in
  "")       out="preview.png";        hash="" ;;
  --guides) out="preview-guides.png"; hash="#guides" ;;
  *)        echo "usage: $0 [--guides]" >&2; exit 2 ;;
esac

port="$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')"
python3 -m http.server "$port" --bind 127.0.0.1 >/dev/null 2>&1 &
server=$!
disown "$server"
profile="$(mktemp -d)"
trap 'kill "$server" 2>/dev/null || true; rm -rf "$profile"' EXIT

# Wait for the server rather than guess how long it takes.
for _ in $(seq 1 50); do
  curl -fs "http://127.0.0.1:$port/preview.html" >/dev/null 2>&1 && break
  sleep 0.1
done

# A throwaway profile, so this never attaches to a Firefox that is already open.
"$firefox" --headless --no-remote --profile "$profile" \
  --window-size="$width,$height" --screenshot "$PWD/$out" \
  "http://127.0.0.1:$port/preview.html$hash" >/dev/null 2>&1

[ -f "$out" ] || { echo "preview: Firefox wrote no $out" >&2; exit 1; }

# Exact size or nothing: a card that is 1px off is cropped or rescaled by GitHub.
got="$(sips -g pixelWidth -g pixelHeight "$out" | awk '/pixelWidth/ {w=$2} /pixelHeight/ {h=$2} END {print w "x" h}')"
if [ "$got" != "${width}x${height}" ]; then
  echo "preview: $out is $got, not ${width}x${height}" >&2
  exit 1
fi
echo "wrote docs/$out ($got)"
