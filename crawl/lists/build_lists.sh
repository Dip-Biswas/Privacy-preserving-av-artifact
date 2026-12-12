#!/usr/bin/env bash
# Rebuild the nine CrUX top-100K lists used in the paper and check them against
# the copies shipped in data/crux/.
#
# Source: CrUX snapshots as published by https://github.com/zakird/crux-top-lists.
# Each list is the header plus the first 100,000 rows of one snapshot file:
#   gb au fr ca id br sg   country list, snapshot 202605  (data/country/<code>/202605.csv.gz)
#   ie                     country list, snapshot 202610  (data/country/ie/202610.csv.gz)
#   tx                     global list,  snapshot 202604  (data/global/202604.csv.gz);
#                          the Texas VM crawled the global list, not a US list
#
# Usage (from the repository root):  bash crawl/lists/build_lists.sh [outdir]
set -euo pipefail

BASE="https://raw.githubusercontent.com/zakird/crux-top-lists/main/data"
OUT="${1:-crawl/lists}"
mkdir -p "$OUT"

# Path of a region's snapshot file under $BASE.
source_of() {
  case "$1" in
    tx) echo "global/202604.csv.gz" ;;
    ie) echo "country/ie/202610.csv.gz" ;;
    *)  echo "country/$1/202605.csv.gz" ;;
  esac
}

for code in gb au fr ca id br sg ie tx; do
  src=$(source_of "$code")
  echo "==> $code ($src)"
  curl -fsSL "$BASE/$src" -o "$OUT/$code-snapshot.csv.gz"
  # awk reads to the end, so gunzip never gets SIGPIPE (exit 141) under pipefail
  gunzip -c "$OUT/$code-snapshot.csv.gz" | awk 'NR <= 100001' > "$OUT/$code-top100k.csv"
done

echo "==> comparing with data/crux/"
status=0
for code in gb au fr ca id br sg ie tx; do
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
