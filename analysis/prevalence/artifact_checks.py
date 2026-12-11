"""Checks used by the artifact-evaluation scripts in scripts/.

The bash (Linux, macOS, Docker) and PowerShell (Windows) versions of each script
call these subcommands, so both versions check exactly the same things.

Usage (from analysis/):
    uv run python -m prevalence.artifact_checks checksums --data ../data
    uv run python -m prevalence.artifact_checks targets --data ../data
    uv run python -m prevalence.artifact_checks fixtures CSV
    uv run python -m prevalence.artifact_checks crawl-count DIR --expect 3
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

REGIONS = ["gb", "tx", "fr", "au", "ca", "id", "br", "sg", "ie"]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def checksums(data: Path) -> bool:
    """Verify every file listed in data/SHA256SUMS (sha256sum format)."""
    bad = []
    lines = (data / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        path = data / name.lstrip("*")
        if not path.is_file() or _sha256(path) != digest:
            bad.append(name.lstrip("*"))
    for name in bad:
        print(f"  checksum FAILED: {name}")
    if not bad:
        print(f"all checksums OK ({len(lines)} files)")
    return not bad


def targets(data: Path) -> bool:
    """Every crawled hostname of a region is in that region's target list.

    Rows whose name starts with "_" are the crawler's control pages and are
    skipped. The hostname of a row is the network location of its origin
    (host, plus port where the origin has one).
    """
    ok = True
    for code in REGIONS:
        with gzip.open(data / "crux" / f"{code}-top100k.csv.gz", "rt", encoding="utf-8", newline="") as fh:
            listed = {urlsplit(o).netloc for o in pd.read_csv(fh)["origin"]}
        names = pd.read_csv(data / "prevalence" / f"{code}_prevalence.csv.gz", usecols=["name"])["name"].astype(str)
        sites = set(names[~names.str.startswith("_")])
        outside = sorted(sites - listed)
        print(f"  {code}: {len(sites):,} crawled hostnames, {len(outside):,} not in {code}-top100k.csv.gz; "
              f"{len(listed - sites):,} of {len(listed):,} listed hostnames have no row")
        for name in outside[:10]:
            print(f"    not in list: {name}")
        ok &= not outside
    if ok:
        print("every crawled hostname is in its region's target list")
    return ok


def fixtures(csv: Path) -> bool:
    """The detector results expected on the two bundled fixture pages."""
    df = pd.read_csv(csv, index_col=0).set_index("name")
    adult = df.loc["xhamster1.desi"]
    other = df.loc["www.cyberabadpolice.gov.in"].drop(["meta_info"]).fillna(0).astype(int)
    ok = adult["rta"] == 1 and adult["Yoti"] == 1 and other.sum() == 0
    if ok:
        print("fixture results as expected: xhamster1.desi -> RTA + Yoti; www.cyberabadpolice.gov.in -> nothing")
    else:
        print("fixture results NOT as expected")
    return bool(ok)


def crawl_count(directory: Path, expect: int) -> bool:
    """Crawled pages with content, not counting the crawler's control pages."""
    n = sum(1 for p in directory.glob("*.html") if not p.name.startswith("_") and p.stat().st_size > 0)
    print(f"crawled pages with content: {n} (expected {expect})")
    if n != expect:
        print("crawl check failed (needs Internet access and Google Chrome)")
    return n == expect


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("checksums")
    p.add_argument("--data", type=Path, default=Path("../data"))
    p = sub.add_parser("targets")
    p.add_argument("--data", type=Path, default=Path("../data"))
    p = sub.add_parser("fixtures")
    p.add_argument("csv", type=Path)
    p = sub.add_parser("crawl-count")
    p.add_argument("directory", type=Path)
    p.add_argument("--expect", type=int, required=True)
    a = ap.parse_args(argv)
    ok = {
        "checksums": lambda: checksums(a.data),
        "targets": lambda: targets(a.data),
        "fixtures": lambda: fixtures(a.csv),
        "crawl-count": lambda: crawl_count(a.directory, a.expect),
    }[a.cmd]()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
