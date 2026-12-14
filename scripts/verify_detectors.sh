#!/usr/bin/env bash
# E3 (Reproduced): re-run the detectors on the archived HTML of flagged pages
# and compare with the released per-site CSVs.
#
# Usage (from the repository root):
#   bash scripts/verify_detectors.sh ARCHIVE_DIR [SAMPLE]
# ARCHIVE_DIR holds the nine downloaded flagged-pages-{code}.tar.gz files; a
# missing or corrupt archive, or a flagged page missing from an archive, fails
# the run. SAMPLE pages per region (default 300; 0 = every flagged page).
# WORKERS parallel detector processes (default: up to 4).
# Windows (PowerShell): scripts\verify_detectors.ps1 does the same.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ARCH="$(cd "${1:?archive directory}" && pwd)"
SAMPLE="${2:-300}"
cd "$ROOT/analysis"
uv sync --frozen
uv run --frozen python -m prevalence.verify_detectors --archives "$ARCH" \
  --data "$ROOT/data" --out "$ROOT/outputs" --sample "$SAMPLE" ${WORKERS:+--workers "$WORKERS"}
