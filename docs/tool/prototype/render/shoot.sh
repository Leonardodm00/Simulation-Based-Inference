#!/bin/sh
# shoot.sh <frame> [render.js options...]
# Renders a frame at rest at 1440x900, 1280x800 and 1100x760 (device scale 1), with the audit and the DOM texts,
# into out/<frame>/. Takes the machine's heavy-job lock itself (do not wrap it in another flock).
set -eu
[ $# -ge 1 ] || { echo "usage: ./shoot.sh <frame> [more render.js options, e.g. --props '{\"layer\":\"expert\"}' --scale 1,2]" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
if [ -z "${DC_HEAVY_LOCKED:-}" ]; then DC_HEAVY_LOCKED=1 exec flock /tmp/heavy.lock "$0" "$@"; fi
FRAME=$1; shift
NAME=$(basename "$FRAME" .html); NAME=$(basename "$NAME" .dc)
OUT="$HERE/out/$NAME"
rm -rf "$OUT"; mkdir -p "$OUT"
cd "$HERE"
node render.js "$FRAME" --size 1440x900,1280x800,1100x760 --shot --audit --texts --out "$OUT" "$@"
