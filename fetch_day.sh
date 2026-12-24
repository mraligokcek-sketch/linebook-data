#!/usr/bin/env bash
# Usage: fetch_day.sh YYYY-MM-DD   (streams the adsb.lol archive for that day into build_day.py)
set -euo pipefail
day="$1"; y="${day:0:4}"; d="${day//-/.}"
tag="v$d-planes-readsb-prod-0"
base="https://github.com/adsblol/globe_history_$y/releases/download/$tag/$tag"
if [ -s "data/${AIRLINES%%,*}/$day.json" ]; then echo "$day already built"; exit 0; fi
if curl -sfL -r 0-0 -o /dev/null "$base.tar"; then
  curl -sfL --retry 3 "$base.tar" | python3 build_day.py "$day"
elif curl -sfL -r 0-0 -o /dev/null "$base.tar.aa"; then
  { for s in aa ab ac ad ae; do curl -sfL --retry 3 "$base.tar.$s" || break; done; } | python3 build_day.py "$day"
else
  echo "$day not published yet"
fi
