#!/usr/bin/env bash
# E1 (Functional): install the analysis environment, run all tests, run the
# detector pipeline on the bundled fixture pages, and crawl the three-origin
# example list.
#
# Usage (from the repository root):  bash scripts/smoke_test.sh
# Set SKIP_CRAWL=1 to skip the live crawl (no Chrome / no network).
# Windows (PowerShell): scripts\smoke_test.ps1 does the same.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/outputs/smoke"
rm -rf "$OUT" && mkdir -p "$OUT"

echo "==> analysis environment"
cd "$ROOT/analysis"
uv sync --frozen

echo "==> unit and end-to-end tests"
uv run --frozen pytest -q

echo "==> detectors on fixture pages"
mkdir -p "$OUT/pages"
cp prevalence/fixtures/*.html "$OUT/pages/"
uv run --frozen python -m prevalence.main --input-dir "$OUT/pages" --output-dir "$OUT/json" -n 1 -w 0
uv run --frozen python -m prevalence.combine -i "$OUT/json" -o "$OUT/fixtures.csv"
uv run --frozen python -m prevalence.artifact_checks fixtures "$OUT/fixtures.csv"

if [ "${SKIP_CRAWL:-0}" = "1" ]; then
  echo "==> crawl skipped (SKIP_CRAWL=1)"
else
  echo "==> crawler: three example origins"
  cd "$ROOT/crawl/crawler"
  uv sync --frozen
  printf 'deadbeefdeadbeefdeadbeefdeadbeef\n' > "$OUT/seed.txt"
  # The paper's crawl used headed Chrome on Xvfb; without Xvfb, use headless Chrome.
  XVFB_FLAG=""
  command -v Xvfb >/dev/null 2>&1 || XVFB_FLAG="--no-xvfb"
  uv run --frozen python main.py ../lists/example-domains.csv -n 1 -w 0 \
    --seed-file "$OUT/seed.txt" --container-output-dir "$OUT/crawl" --num-targets 3 $XVFB_FLAG
  cd "$ROOT/analysis"
  uv run --frozen python -m prevalence.artifact_checks crawl-count "$OUT/crawl" --expect 3
fi
echo "==> smoke test passed"
