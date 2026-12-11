#!/usr/bin/env bash
# Rebuild the eight country CrUX top-100K lists used in the paper (gb, au, fr,
# ca, id, br, sg, ie) and check them against the copies shipped in data/crux/.
# The Texas list (data/crux/tx-top100k.csv.gz) is the global CrUX list as
# crawled and is not rebuilt here.
#
# Source: per-country CrUX snapshots as published by
# https://github.com/zakird/crux-top-lists (data/country/<code>/<snapshot>.csv.gz):
# 202605 for every country except Ireland, which was crawled from 202610.
# Each list is the header plus the first 100,000 rows of that file.
#
# Usage (from the repository root):  bash crawl/lists/build_lists.sh [outdir]
set -euo pipefail

BASE="https://raw.githubusercontent.com/zakird/crux-top-lists/main/data/country"
OUT="${1:-crawl/lists}"
mkdir -p "$OUT"

snapshot() { if [ "$1" = ie ]; then echo 202610; else echo 202605; fi; }

for code in gb au fr ca id br sg ie; do
  snap=$(snapshot "$code")
  echo "==> $code ($snap)"
  curl -fsSL "$BASE/$code/$snap.csv.gz" -o "$OUT/$code-$snap.csv.gz"
  # awk reads to the end, so gunzip never gets SIGPIPE (exit 141) under pipefail
  gunzip -c "$OUT/$code-$snap.csv.gz" | awk 'NR <= 100001' > "$OUT/$code-top100k.csv"
done

echo "==> comparing with data/crux/"
status=0
for code in gb au fr ca id br sg ie; do
  built=$(sha256sum < "$OUT/$code-top100k.csv" | cut -d' ' -f1)
  shipped=$(gunzip -c "data/crux/$code-top100k.csv.gz" | sha256sum | cut -d' ' -f1)
  if [ "$built" = "$shipped" ]; then
    echo "  $code: identical"
  else
    echo "  $code: DIFFERENT (upstream file changed or download incomplete)"
    status=1
  fi
done
exit $status
