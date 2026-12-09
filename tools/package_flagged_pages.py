"""Build the flagged-page archives that accompany the data release.

For one region, selects every page that any detector flagged in the released
prevalence CSV and writes its homepage HTML to ``flagged-pages-{code}.tar.gz``
as ``{code}/{host}.html``. The archives are uploaded next to the repository
snapshot (see docs/DATA.md) so that reviewers can re-run the detectors with
``prevalence.verify_detectors``.

Standard library only. Usage:
    python tools/package_flagged_pages.py --code gb \\
        --csv data/prevalence/gb_prevalence.csv.gz \\
        --pages /path/to/pages            # directory of {host}.html
        [--pages-zip /path/to/pages.zip]  # or a zip of such files
        --out dist/
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import sys
import tarfile
import zipfile
from pathlib import Path

META = {"", "name", "is_empty", "parse_error", "cloudflare", "rta", "meta_info"}


def flagged_hosts(csv_path: Path) -> list[str]:
    opener = gzip.open if csv_path.suffix == ".gz" else open
    with opener(csv_path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        detectors = [c for c in reader.fieldnames or [] if c not in META]
        return sorted(
            row["name"]
            for row in reader
            if any(row.get(c) in ("1", "1.0") for c in detectors)
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--code", required=True)
    ap.add_argument("--csv", type=Path, required=True)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--pages", type=Path)
    src.add_argument("--pages-zip", type=Path)
    ap.add_argument("--out", type=Path, default=Path("dist"))
    args = ap.parse_args()

    hosts = flagged_hosts(args.csv)
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"flagged-pages-{args.code}.tar.gz"

    zf = None
    zindex: dict[str, str] = {}
    if args.pages_zip:
        zf = zipfile.ZipFile(args.pages_zip)
        for n in zf.namelist():
            if n.endswith(".html"):
                zindex.setdefault(Path(n).name, n)

    missing = []
    # Fixed gzip and tar metadata, so the same pages always give the same archive.
    with open(target, "wb") as raw, \
            gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, \
            tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for host in hosts:
            fname = f"{host}.html"
            if zf is not None:
                if fname not in zindex:
                    missing.append(host)
                    continue
                data = zf.read(zindex[fname])
            else:
                p = args.pages / fname
                if not p.exists():
                    missing.append(host)
                    continue
                data = p.read_bytes()
            info = tarfile.TarInfo(f"{args.code}/{fname}")
            info.size = len(data)
            info.mtime = 0
            tar.addfile(info, io.BytesIO(data))

    h = hashlib.sha256()
    with open(target, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    (args.out / f"{target.name}.sha256").write_bytes(f"{digest}  {target.name}\n".encode())
    print(f"{target}: {len(hosts) - len(missing)} of {len(hosts)} flagged pages archived, sha256 {digest}")
    if missing:
        print(f"missing {len(missing)} pages, e.g. {missing[:5]}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
