#!/usr/bin/env bash
# Rebuild the five country CrUX top-100K lists used in the paper (gb, au, fr,
# ca, id) and check them against the copies shipped in data/crux/. The Texas
# list (data/crux/tx-top100k.csv.gz) is the global CrUX list as crawled and is
# not rebuilt here.
#
# Source: per-country CrUX snapshot 202605 as published by
# https://github.com/zakird/crux-top-lists (data/country/<code>/202605.csv.gz).
# Each list is the header plus the first 100,000 rows of that file.
#
# Usage (from the repository root):  bash crawl/lists/build_lists.sh [outdir]
set -euo pipefail

SNAPSHOT=202605
BASE="https://raw.githubusercontent.com/zakird/crux-top-lists/main/data/country"
OUT="${1:-crawl/lists}"
mkdir -p "$OUT"

for code in gb au fr ca id; do
  echo "==> $code"
  curl -fsSL "$BASE/$code/$SNAPSHOT.csv.gz" -o "$OUT/$code-$SNAPSHOT.csv.gz"
  # awk reads to the end, so gunzip never gets SIGPIPE (exit 141) under pipefail
  gunzip -c "$OUT/$code-$SNAPSHOT.csv.gz" | awk 'NR <= 100001' > "$OUT/$code-top100k.csv"
done

echo "==> comparing with data/crux/"
status=0
for code in gb au fr ca id; do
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
