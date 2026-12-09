#!/usr/bin/env bash
# E2 (Reproduced): recompute every prevalence claim of the paper from data/.
#
# Usage (from the repository root):  bash scripts/reproduce_paper.sh
# Windows (PowerShell): scripts\reproduce_paper.ps1 does the same.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/analysis"
uv sync --frozen

echo "==> data integrity"
uv run --frozen python -m prevalence.artifact_checks checksums --data "$ROOT/data"

echo "==> crawl targets: every crawled hostname is in its region's target list"
uv run --frozen python -m prevalence.artifact_checks targets --data "$ROOT/data"

echo "==> E2: paper claims (Tables 2-3, Sec. 5.2/6.2, Figure 2)"
uv run --frozen python -m prevalence.reproduce --data "$ROOT/data" --out "$ROOT/outputs"

echo "==> results in $ROOT/outputs (claims.md, table2.csv, table3.csv, figure2_*.pdf)"
