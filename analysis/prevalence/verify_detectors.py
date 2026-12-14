"""Re-run the detectors on archived homepage HTML and compare with the released CSV.

The released ``data/prevalence/{code}_prevalence.csv.gz`` holds the detector
output for every crawled homepage. The HTML of every page that any detector
flagged is archived separately (``flagged-pages-{code}.tar.gz``, see
``docs/DATA.md``). This script runs the current detectors on those pages and
checks that each page gets the same row (RTA flag, Cloudflare flag, every
detector column and the ``meta_info`` evidence) as in the released CSV.

Usage (from analysis/), all nine regions from the downloaded archives:
    uv run python -m prevalence.verify_detectors --archives ARCHIVE_DIR \\
        --data ../data --out ../outputs [--sample 300] [--workers 4]

or one region from a directory of extracted pages:
    uv run python -m prevalence.verify_detectors --pages PAGES_DIR \\
        --csv ../data/prevalence/gb_prevalence.csv.gz [--sample 300]

Exit status is 0 when every archive is present, holds every flagged page of its
CSV, and every checked page matches; 1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tarfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from .avp import COLUMN_NAMES
from .check_site import check_site

REGIONS = ["gb", "au", "fr", "ca", "id", "tx", "br", "sg", "ie"]
COMPARED = [c for c in COLUMN_NAMES if c != "meta_info"]
FLAGS = {"is_empty", "parse_error", "cloudflare", "rta"}  # page flags, not detectors
# Some flagged pages hold several MB of inline data and a worker can need about
# 1 GB on them, so the default stays small enough for an 8 GB machine.
DEFAULT_WORKERS = min(4, os.cpu_count() or 1)


def _run(args: tuple[str, str]) -> tuple[str, dict | str]:
    pages, fname = args
    try:
        return fname, check_site((pages, fname))
    except Exception as e:  # reported as a mismatch below
        return fname, f"{type(e).__name__}: {e}"


def _as_int(v) -> int:
    return 0 if pd.isna(v) else int(v)


def _compare(name: str, row: dict | str, expected: pd.DataFrame) -> dict | None:
    """The mismatch record for one page, or None when it matches."""
    if isinstance(row, str):
        return {"page": name, "problem": f"detector error: {row}"}
    exp = expected.loc[name]
    cols = [c for c in COMPARED if _as_int(row.get(c, 0)) != _as_int(exp.get(c, 0))]
    exp_meta = json.loads(exp["meta_info"]) if isinstance(exp["meta_info"], str) else {}
    got_meta = json.loads(row["meta_info"]) if isinstance(row.get("meta_info"), str) else {}
    if cols or got_meta != exp_meta:
        return {
            "page": name,
            "problem": "different detector output",
            "columns": ";".join(cols),
            "expected_meta_info": json.dumps(exp_meta),
            "computed_meta_info": json.dumps(got_meta),
        }
    return None


def verify_region(pages: Path, csv: Path, sample: int, seed: int, workers: int,
                  report: Path | None) -> bool:
    expected = pd.read_csv(csv, index_col=0, low_memory=False).set_index("name")
    files = sorted(f for f in os.listdir(pages) if f.endswith(".html"))

    # Every page that any detector flagged must be in the archive.
    detectors = [c for c in COMPARED if c not in FLAGS]
    flagged = expected.index[(expected[detectors].fillna(0).astype(int) == 1).any(axis=1)]
    present = {f[: -len(".html")] for f in files}
    missing = sorted(set(flagged) - present)
    mismatches: list[dict] = [{"page": m, "problem": "flagged page missing from archive"} for m in missing]

    if sample and sample < len(files):
        files = random.Random(seed).sample(files, sample)

    not_in_csv = 0
    retry: list[str] = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for fname, row in ex.map(_run, [(str(pages), f) for f in files], chunksize=8):
            name = fname[: -len(".html")]
            if name not in expected.index:
                not_in_csv += 1
                mismatches.append({"page": name, "problem": "page not in released CSV"})
            elif _compare(name, row, expected) is not None:
                retry.append(fname)
    # A page can fail in the pool only because parallel workers ran out of
    # memory. Re-run each such page on its own; a real difference stays different.
    for fname in retry:
        m = _compare(fname[: -len(".html")], _run((str(pages), fname))[1], expected)
        if m is not None:
            mismatches.append(m)

    if report:
        pd.DataFrame(mismatches).to_csv(report, index=False, lineterminator="\n")
    for m in mismatches[:20]:
        print("MISMATCH", m, file=sys.stderr)
    different = len(mismatches) - len(missing)
    print(f"archive holds {len(present)} of {len(flagged)} flagged pages ({len(missing)} missing)")
    print(f"checked {len(files)} pages: {len(files) - different} identical, "
          f"{different} different ({not_in_csv} not in the CSV)", flush=True)
    return not mismatches


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_archives(archives: Path, data: Path, out: Path, sample: int, seed: int,
                    workers: int) -> bool:
    out.mkdir(parents=True, exist_ok=True)
    extract_root = out / "flagged-pages"
    ok = True
    for code in REGIONS:
        print(f"==> {code}", flush=True)
        archive = archives / f"flagged-pages-{code}.tar.gz"
        if not archive.is_file():
            print(f"  MISSING: {archive}", file=sys.stderr)
            ok = False
            continue
        sums = archive.with_name(archive.name + ".sha256")
        if sums.is_file() and sums.read_text().split()[0] != _sha256(archive):
            print(f"  CORRUPT: {archive.name} does not match {sums.name}", file=sys.stderr)
            ok = False
            continue
        # Extract afresh every run, so pages left over from an earlier run are never checked.
        shutil.rmtree(extract_root / code, ignore_errors=True)
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(extract_root, filter="data")
        ok &= verify_region(extract_root / code, data / "prevalence" / f"{code}_prevalence.csv.gz",
                            sample, seed, workers, out / f"verify_detectors_{code}.csv")
    if ok:
        print(f"all {len(REGIONS)} regions: detector output identical to the released CSVs")
    return ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--archives", type=Path, help="directory with the nine flagged-pages-{code}.tar.gz")
    ap.add_argument("--data", type=Path, default=Path("../data"), help="released data directory (with --archives)")
    ap.add_argument("--out", type=Path, default=Path("../outputs"), help="output directory (with --archives)")
    ap.add_argument("--pages", type=Path, help="one region: directory of {host}.html files")
    ap.add_argument("--csv", type=Path, help="one region: released prevalence CSV (.csv or .csv.gz)")
    ap.add_argument("--report", type=Path, default=None, help="one region: write mismatches to this CSV")
    ap.add_argument("--sample", type=int, default=0, help="check a random sample of N pages per region (0 = all)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    args = ap.parse_args(argv)

    if args.archives:
        ok = verify_archives(args.archives, args.data, args.out, args.sample, args.seed, args.workers)
    elif args.pages and args.csv:
        ok = verify_region(args.pages, args.csv, args.sample, args.seed, args.workers, args.report)
    else:
        ap.error("give --archives, or --pages and --csv")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
