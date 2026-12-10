#!/usr/bin/env bash
# E4 (Functional, C5): re-crawl the UK sites on which the paper detected a
# named provider, run the detectors on the new pages, and compare with the
# released UK result.
#
# Usage (from the repository root):  bash scripts/recrawl_uk.sh
# WORKERS parallel Chrome instances (default 4).
# Windows (PowerShell): scripts\recrawl_uk.ps1 does the same.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/outputs"
WORKERS="${WORKERS:-4}"
RELEASED="$ROOT/data/prevalence/gb_prevalence.csv.gz"
mkdir -p "$OUT"
rm -rf "$OUT/recrawl" "$OUT/recrawl-json"

echo "==> crawl list: named-provider sites of the released UK crawl"
cd "$ROOT/analysis"
uv sync --frozen
uv run --frozen python -m prevalence.summarize "$RELEASED" --named-targets "$OUT/gb-named.csv"
N=$(($(wc -l < "$OUT/gb-named.csv") - 1))

echo "==> connectivity check"
cd "$ROOT/crawl/crawler"
uv sync --frozen
printf 'deadbeefdeadbeefdeadbeefdeadbeef\n' > "$OUT/seed.txt"
XVFB_FLAG=""
command -v Xvfb >/dev/null 2>&1 || XVFB_FLAG="--no-xvfb"

# Before the hour-long crawl: report the country the sites will see, and load
# one page with the crawler's Chrome, so a machine whose Chrome cannot reach the
# web stops here and not after 607 page-load timeouts.
COUNTRY=$({ curl -fsS -m 15 https://ipinfo.io/country 2>/dev/null || wget -qO- -T 15 https://ipinfo.io/country 2>/dev/null; } | tr -d '[:space:]' || true)
echo "exit country (from ipinfo.io): ${COUNTRY:-unknown}"
if [ "$COUNTRY" != "GB" ]; then
  echo "WARNING: this is not a UK IP address. Run E4 from the UK (or a UK VPN) for a comparable result." >&2
fi
CHECK="$OUT/recrawl-check"
rm -rf "$CHECK"
mkdir -p "$CHECK"
printf 'origin,rank\nhttps://example.com,0\n' > "$CHECK/targets.csv"
uv run --frozen python main.py "$CHECK/targets.csv" -n 1 -w 0 --seed-file "$OUT/seed.txt" \
  --container-output-dir "$CHECK/pages" --num-targets 1 $XVFB_FLAG > "$OUT/recrawl-check.log" 2>&1 || true
if [ ! -s "$CHECK/pages/example.com.html" ]; then
  echo "ERROR: Chrome could not load https://example.com, so every site of the crawl would fail." >&2
  echo "Check this machine's Internet access. On a VPN with Docker on Linux, add --network host to avrun" >&2
  echo "(see E4 in the artifact appendix). Last lines of outputs/recrawl-check.log:" >&2
  tail -n 20 "$OUT/recrawl-check.log" >&2
  exit 1
fi
echo "Chrome loaded https://example.com"

echo "==> crawling $N sites with $WORKERS workers"

pids=()
for w in $(seq 0 $((WORKERS - 1))); do
  uv run --frozen python main.py "$OUT/gb-named.csv" -n "$WORKERS" -w "$w" --seed-file "$OUT/seed.txt" \
    --container-output-dir "$OUT/recrawl" --num-targets "$N" $XVFB_FLAG > "$OUT/recrawl-worker-$w.log" 2>&1 &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || true; done
CRAWLED=$(find "$OUT/recrawl" -maxdepth 1 -name '*.html' ! -name '_*' -size +0 2>/dev/null | wc -l)
echo "crawled pages with content: $CRAWLED of $N"
if [ "$CRAWLED" -eq 0 ]; then
  echo "ERROR: the crawl returned no pages. Last lines of outputs/recrawl-worker-0.log:" >&2
  tail -n 20 "$OUT/recrawl-worker-0.log" >&2
  exit 1
fi

echo "==> detectors on the new pages"
cd "$ROOT/analysis"
uv run --frozen python -m prevalence.main --input-dir "$OUT/recrawl" --output-dir "$OUT/recrawl-json" -n 1 -w 0
uv run --frozen python -m prevalence.combine -i "$OUT/recrawl-json" -o "$OUT/recrawl.csv"

echo "==> comparison with the released UK crawl"
uv run --frozen python -m prevalence.summarize "$OUT/recrawl.csv" --compare "$RELEASED"
