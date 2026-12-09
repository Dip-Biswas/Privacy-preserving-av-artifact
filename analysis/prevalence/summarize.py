"""Summarise a prevalence CSV, or turn its named-AVP sites into a crawl list.

Summary (Table 2/3-style numbers and the top providers of one CSV):
    uv run python -m prevalence.summarize ../data/prevalence/gb_prevalence.csv.gz

Re-crawl list of the sites a CSV flagged with a named provider:
    uv run python -m prevalence.summarize ../data/prevalence/gb_prevalence.csv.gz \\
        --named-targets ../crawl/lists/gb-named.csv

Compare a fresh crawl of that list with the released result:
    uv run python -m prevalence.summarize NEW.csv --compare ../data/prevalence/gb_prevalence.csv.gz
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

META = {"Unnamed: 0", "name", "is_empty", "parse_error", "cloudflare", "rta", "meta_info"}
GENERIC = ["CatchAll", "CmpAgeVerif", "Generic", "Ep"]


def load(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, low_memory=False)
    cols = [c for c in df.columns if c not in META]
    df[cols] = df[cols].fillna(0).astype(int)
    df["rta"] = df["rta"].fillna(0).astype(int)
    df = df[~df["name"].astype(str).str.startswith("_")]  # crawler control pages
    return df


def providers(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in META and c not in GENERIC]


def named_mask(df: pd.DataFrame) -> pd.Series:
    return df[providers(df)].max(axis=1) == 1


def summary(df: pd.DataFrame, top: int = 10) -> str:
    named = named_mask(df)
    any_av = df[providers(df) + [g for g in GENERIC if g in df]].max(axis=1) == 1
    rta = df["rta"] == 1
    n = len(df)
    lines = [
        f"pages (excluding control pages): {n:,}",
        f"empty / parse error / Cloudflare: {int(df['is_empty'].sum())} / "
        f"{int(df['parse_error'].sum())} / {int(df['cloudflare'].sum())}",
        f"any AV signal: {int(any_av.sum())} ({100 * any_av.mean():.2f}%)",
        f"named AVP:     {int(named.sum())} ({100 * named.mean():.2f}%)",
        f"RTA-labelled:  {int(rta.sum())}, of which with named AVP: {int((rta & named).sum())}",
        "top providers (sites, % of named-AVP sites):",
    ]
    counts = df.loc[named, providers(df)].sum().sort_values(ascending=False)
    for p, c in counts[counts > 0].head(top).items():
        lines.append(f"  {p:<18} {int(c):>5}  {100 * c / max(named.sum(), 1):5.1f}%")
    return "\n".join(lines)


def compare(new: pd.DataFrame, old: pd.DataFrame) -> str:
    """For the sites present in both, how many named-AVP detections persist."""
    old_named = old[named_mask(old)].set_index("name")
    new_idx = new.set_index("name")
    both = old_named.index.intersection(new_idx.index)
    still = named_mask(new_idx.loc[both].reset_index()).sum() if len(both) else 0
    same_provider = 0
    for name in both:
        a = {p for p in providers(old) if old_named.at[name, p] == 1}
        b = {p for p in providers(new) if p in new_idx.columns and new_idx.at[name, p] == 1}
        same_provider += bool(a & b)
    return (
        f"released named-AVP sites: {len(old_named)}; re-crawled: {len(both)}\n"
        f"still flagged by a named detector: {still} ({100 * still / max(len(both), 1):.1f}%)\n"
        f"flagged by at least one of the same providers: {same_provider} "
        f"({100 * same_provider / max(len(both), 1):.1f}%)"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv", type=Path)
    ap.add_argument("--named-targets", type=Path, help="write an origin,rank crawl list of named-AVP sites")
    ap.add_argument("--compare", type=Path, help="released CSV to compare a re-crawl against")
    args = ap.parse_args(argv)

    df = load(args.csv)
    print(summary(df))
    if args.named_targets:
        names = sorted(df.loc[named_mask(df), "name"].astype(str))
        args.named_targets.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"origin": [f"https://{n}" for n in names], "rank": 0}).to_csv(
            args.named_targets, index=False, lineterminator="\n")
        print(f"\nwrote {len(names)} origins to {args.named_targets}")
    if args.compare:
        print("\n" + compare(df, load(args.compare)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
