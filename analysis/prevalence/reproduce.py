"""Recompute the paper's prevalence results from the released data.

Covers Section 5.2 (detected providers), Section 6.2 (Tables 2 and 3, the
provider ecosystem) and Figure 2.
Every number the paper states is checked against the value computed here and
reported as MATCH or MISMATCH.

Usage (from analysis/):
    uv run python -m prevalence.reproduce --data ../data --out ../outputs

Outputs (in --out):
    claims.md, claims.csv        every checked claim: paper value vs computed value
    table2.csv, table3.csv       Tables 2 and 3; table2.csv also breaks the corpus
                                 down (target list, control pages, failed pages,
                                 valid pages) and gives the prevalence over valid
                                 pages only
    provider_counts.csv          sites per named provider and region
    top5_concentration.csv       top-five provider concentration under three
                                 definitions
    figure2_top_providers.pdf    Figure 2

Exit status is 0 when every claim matches and 1 otherwise.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

# Paper order of regions (Tables 2 and 3): the six crawled in July 2026, then
# Brazil and Singapore (crawled December 2026) and Ireland (November 2026).
REGIONS = ["gb", "tx", "fr", "au", "ca", "id", "br", "sg", "ie"]
LABELS = {
    "gb": "UK",
    "tx": "Texas",
    "fr": "France",
    "au": "Australia",
    "ca": "Canada",
    "id": "Indonesia",
    "br": "Brazil",
    "sg": "Singapore",
    "ie": "Ireland",
}
LABELS_INV = {v: k for k, v in LABELS.items()}

META = {"Unnamed: 0", "name", "is_empty", "parse_error", "cloudflare", "rta", "meta_info"}
# Heuristic detectors that flag an age gate without naming a vendor.
GENERIC = ["CatchAll", "CmpAgeVerif", "Generic", "Ep"]

# The eighteen providers evaluated in Section 5.2, as detector column names.
STANDALONE = [
    "AgeVerif", "Luxand", "Everypixel", "Didit",  # free trials
    "Veriff", "AgeMin", "PrivateAV", "AgeKey", "AgeGo", "AgeCheckPro",
    "AirisIdent", "AgeVerifyDev", "GoCam",  # public demos
]
VIA_PLATFORMS = ["Kid", "Yoti", "Incode", "VerifyMyAge", "Persona"]
# AgeKey credentials are issued through k-ID's OpenAge service, so a k-ID
# integration on a site is also counted as an AgeKey deployment.
ALSO_COUNTS_AS = {"AgeKey": ["Kid"]}


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #


def find(path_stem: Path) -> Path:
    for p in (path_stem, path_stem.with_name(path_stem.name + ".gz")):
        if p.exists():
            return p
    raise FileNotFoundError(path_stem)


def load_prevalence(data: Path, code: str) -> pd.DataFrame:
    df = pd.read_csv(find(data / "prevalence" / f"{code}_prevalence.csv"), index_col=0, low_memory=False)
    detector_cols = [c for c in df.columns if c not in META]
    df[detector_cols] = df[detector_cols].fillna(0).astype(int)
    df["rta"] = df["rta"].fillna(0).astype(int)
    return df


def provider_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in META and c not in GENERIC]


def target_hostnames(data: Path, code: str) -> set[str]:
    """Hostnames (host, plus port where the origin has one) of a region's target list."""
    with gzip.open(data / "crux" / f"{code}-top100k.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        return {urlsplit(o).netloc for o in pd.read_csv(fh)["origin"]}


# --------------------------------------------------------------------------- #
# Claim bookkeeping
# --------------------------------------------------------------------------- #


@dataclass
class Claim:
    ident: str
    where: str
    what: str
    paper: str
    computed: str
    ok: bool


CLAIMS: list[Claim] = []


def decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def check_num(ident: str, where: str, what: str, paper: str, value: float) -> None:
    """Match when the computed value, rounded like the paper's number, equals it."""
    nd = decimals(paper)
    computed = f"{value:.{nd}f}"
    ok = math.isclose(round(value, nd), float(paper), abs_tol=10 ** (-nd) / 1000)
    CLAIMS.append(Claim(ident, where, what, paper, computed, ok))


def check_int(ident: str, where: str, what: str, paper: int, value: int) -> None:
    CLAIMS.append(Claim(ident, where, what, f"{paper:,}", f"{value:,}", paper == value))


def check_true(ident: str, where: str, what: str, paper: str, computed: str, ok: bool) -> None:
    CLAIMS.append(Claim(ident, where, what, paper, computed, ok))


def pct(n: float, d: float) -> float:
    return 100.0 * n / d if d else float("nan")


# --------------------------------------------------------------------------- #
# Paper values
# --------------------------------------------------------------------------- #

TABLE2 = {  # corpus, any AV signal (n, %), named AVP (n, %)
    "gb": (98270, 1444, "1.47", 607, "0.62"),
    "tx": (93276, 962, "1.03", 607, "0.65"),
    "fr": (97548, 1050, "1.08", 503, "0.52"),
    "au": (96572, 1329, "1.38", 408, "0.42"),
    "ca": (96203, 1058, "1.10", 223, "0.23"),
    "id": (90164, 238, "0.26", 82, "0.09"),
    "br": (96563, 418, "0.43", 218, "0.23"),
    "sg": (87227, 571, "0.65", 195, "0.22"),
    "ie": (99030, 1027, "1.04", 249, "0.25"),
}
TABLE3 = {  # RTA sites, RTA w/ AVP (n, %), non-RTA w/ AVP (n, %)
    "gb": (1477, 339, "23.0", 268, "0.277"),
    "tx": (1830, 427, "23.3", 180, "0.197"),
    "fr": (1912, 375, "19.6", 128, "0.134"),
    "au": (1255, 263, "21.0", 145, "0.152"),
    "ca": (1406, 81, "5.8", 142, "0.150"),
    "id": (1126, 52, "4.6", 30, "0.034"),
    "br": (807, 168, "20.8", 50, "0.052"),
    "sg": (2026, 108, "5.3", 87, "0.102"),
    "ie": (1232, 109, "8.8", 140, "0.143"),
}


# --------------------------------------------------------------------------- #
# Section 6.2: Tables 2 and 3, provider ecosystem
# --------------------------------------------------------------------------- #


def prevalence(data: Path, out: Path) -> dict[str, pd.Series]:
    t2_rows, t3_rows, prov_rows, top5_rows = [], [], [], []
    shares: dict[str, pd.Series] = {}
    generic_share: dict[str, float] = {}
    ratio: dict[str, float] = {}
    detected_anywhere: dict[str, int] = {p: 0 for p in STANDALONE + VIA_PLATFORMS}

    for code in REGIONS:
        df = load_prevalence(data, code)
        prov = provider_columns(df)
        named = df[prov].max(axis=1) == 1
        any_av = df[prov + GENERIC].max(axis=1) == 1
        rta = df["rta"] == 1
        # The paper's corpus is every row of the region CSV: crawled pages plus
        # the crawler's control pages, including pages that came back empty,
        # could not be parsed or were Cloudflare error pages. The breakdown and
        # the prevalence over valid pages only are written to table2.csv.
        control = df["name"].astype(str).str.startswith("_")
        failed = ~control & df[["is_empty", "parse_error", "cloudflare"]].fillna(0).eq(1).any(axis=1)
        valid = ~control & ~failed
        listed = target_hostnames(data, code)
        corpus = len(df)

        t2_rows.append({
            "region": LABELS[code], "corpus": corpus,
            "any_av_signal": int(any_av.sum()), "any_av_pct": round(pct(any_av.sum(), corpus), 2),
            "named_avp": int(named.sum()), "named_avp_pct": round(pct(named.sum(), corpus), 2),
            "target_list_hostnames": len(listed),
            "target_hostnames_without_row": len(listed - set(df.loc[~control, "name"].astype(str))),
            "control_pages": int(control.sum()),
            "failed_pages": int(failed.sum()),
            "empty_pages": int((~control & df["is_empty"].fillna(0).eq(1)).sum()),
            "parse_error_pages": int((~control & df["parse_error"].fillna(0).eq(1)).sum()),
            "cloudflare_pages": int((~control & df["cloudflare"].fillna(0).eq(1)).sum()),
            "valid_pages": int(valid.sum()),
            "av_signals_on_control_or_failed_pages": int((any_av & ~valid).sum()),
            "any_av_pct_of_valid_pages": round(pct((any_av & valid).sum(), valid.sum()), 2),
            "named_avp_pct_of_valid_pages": round(pct((named & valid).sum(), valid.sum()), 2),
        })
        n_rta, n_nonrta = int(rta.sum()), corpus - int(rta.sum())
        rta_av, nonrta_av = int((rta & named).sum()), int((~rta & named).sum())
        t3_rows.append({
            "region": LABELS[code], "rta_sites": n_rta,
            "rta_with_avp": rta_av, "rta_with_avp_pct": round(pct(rta_av, n_rta), 1),
            "non_rta_with_avp": nonrta_av, "non_rta_with_avp_pct": round(pct(nonrta_av, n_nonrta), 3),
        })

        c, a_n, a_p, n_n, n_p = TABLE2[code]
        where = "Table 2"
        check_int(f"T2.{code}.corpus", where, f"{LABELS[code]}: corpus (all rows of the region CSV, "
                  "including control and failed pages)", c, corpus)
        check_int(f"T2.{code}.any", where, f"{LABELS[code]}: any AV signal", a_n, int(any_av.sum()))
        check_num(f"T2.{code}.any_pct", where, f"{LABELS[code]}: any AV signal (%)", a_p, pct(any_av.sum(), corpus))
        check_int(f"T2.{code}.named", where, f"{LABELS[code]}: named AVP", n_n, int(named.sum()))
        check_num(f"T2.{code}.named_pct", where, f"{LABELS[code]}: named AVP (%)", n_p, pct(named.sum(), corpus))

        r_n, ra_n, ra_p, nr_n, nr_p = TABLE3[code]
        where = "Table 3"
        check_int(f"T3.{code}.rta", where, f"{LABELS[code]}: RTA sites", r_n, n_rta)
        check_int(f"T3.{code}.rta_av", where, f"{LABELS[code]}: RTA with AVP", ra_n, rta_av)
        check_num(f"T3.{code}.rta_av_pct", where, f"{LABELS[code]}: RTA with AVP (%)", ra_p, pct(rta_av, n_rta))
        check_int(f"T3.{code}.nonrta_av", where, f"{LABELS[code]}: non-RTA with AVP", nr_n, nonrta_av)
        check_num(f"T3.{code}.nonrta_av_pct", where, f"{LABELS[code]}: non-RTA with AVP (%)", nr_p, pct(nonrta_av, n_nonrta))

        generic_share[code] = pct((any_av & ~named).sum(), any_av.sum())
        ratio[code] = pct(rta_av, n_rta) / pct(nonrta_av, n_nonrta)

        counts = df.loc[named, prov].sum().sort_values(ascending=False, kind="stable")
        counts = counts[counts > 0]
        shares[code] = counts / named.sum() * 100
        # Top-five concentration. A site with two providers counts once per
        # provider in "provider-site detections" but once in "named-AVP sites".
        top = list(counts.index[:5])
        top_sites = int((df.loc[named, top].max(axis=1) == 1).sum())
        top5_rows.append({
            "region": LABELS[code], "top5_providers": "; ".join(top),
            "named_avp_sites": int(named.sum()), "provider_site_detections": int(counts.sum()),
            "top5_detections": int(counts.iloc[:5].sum()), "named_avp_sites_with_a_top5_provider": top_sites,
            "pct_of_named_avp_sites_with_a_top5_provider": round(pct(top_sites, named.sum()), 1),
            "pct_of_provider_site_detections": round(pct(counts.iloc[:5].sum(), counts.sum()), 1),
            "top5_detections_per_named_avp_site_pct": round(pct(counts.iloc[:5].sum(), named.sum()), 1),
        })
        for p, n in counts.items():
            prov_rows.append({"region": LABELS[code], "provider": p, "sites": int(n),
                              "pct_of_named_avp_sites": round(100 * n / named.sum(), 1)})
        for p in detected_anywhere:
            cols = [p] + ALSO_COUNTS_AS.get(p, [])
            detected_anywhere[p] += int(df[cols].max(axis=1).sum())

    pd.DataFrame(t2_rows).to_csv(out / "table2.csv", index=False, lineterminator="\n")
    pd.DataFrame(t3_rows).to_csv(out / "table3.csv", index=False, lineterminator="\n")
    pd.DataFrame(prov_rows).to_csv(out / "provider_counts.csv", index=False, lineterminator="\n")
    pd.DataFrame(top5_rows).to_csv(out / "top5_concentration.csv", index=False, lineterminator="\n")

    # Generic share of all AV signals (Section 6.2, text under Table 2).
    others = {c: v for c, v in generic_share.items() if c != "tx"}
    lo, hi = min(others, key=others.get), max(others, key=others.get)
    where = "Sec. 6.2"
    check_num("S62.generic.tx", where, "Generic-only share of AV signals, Texas (%)", "36.9", generic_share["tx"])
    check_true("S62.generic.min", where, "Lowest generic share outside Texas is Brazil",
               "Brazil", LABELS[lo], lo == "br")
    check_num("S62.generic.br", where, "Generic-only share, Brazil (%)", "47.8", generic_share["br"])
    check_num("S62.generic.fr", where, "Generic-only share, France (%)", "52.1", generic_share["fr"])
    check_true("S62.generic.max", where, "Highest generic share is Canada", "Canada", LABELS[hi], hi == "ca")
    check_num("S62.generic.ca", where, "Generic-only share, Canada (%)", "78.9", generic_share["ca"])
    rest = {c: v for c, v in others.items() if c != "br"}
    check_true("S62.generic.half", where, "Generic share above 50% everywhere except Texas and Brazil", "true",
               ", ".join(f"{LABELS[c]} {v:.1f}" for c, v in rest.items()), all(v > 50 for v in rest.values()))

    # RTA vs non-RTA likelihood.
    lo, hi = min(ratio, key=ratio.get), max(ratio, key=ratio.get)
    check_true("S62.ratio.min", where, "Smallest RTA/non-RTA AVP ratio is Canada", "Canada", LABELS[lo], lo == "ca")
    check_num("S62.ratio.ca", where, "RTA/non-RTA AVP ratio, Canada (x)", "38", ratio["ca"])
    check_true("S62.ratio.max", where, "Largest RTA/non-RTA AVP ratio is Brazil", "Brazil", LABELS[hi], hi == "br")
    check_num("S62.ratio.br", where, "RTA/non-RTA AVP ratio, Brazil (x)", "399", ratio["br"])
    check_num("S62.ratio.fr", where, "RTA/non-RTA AVP ratio, France (x)", "147", ratio["fr"])
    order = sorted(REGIONS, key=lambda c: -pct(*[(t["rta_with_avp"], t["rta_sites"]) for t in t3_rows
                                                 if t["region"] == LABELS[c]][0]))
    expected = ["tx", "gb", "au", "br", "fr", "ie", "ca", "sg", "id"]
    check_true("S62.rta.order", where, "RTA compliance order", ", ".join(LABELS[c] for c in expected),
               ", ".join(LABELS[c] for c in order), order == expected)

    # Provider ecosystem.
    leaders = {c: s.index[0] for c, s in shares.items()}
    av_regions = [c for c, p in leaders.items() if p == "AgeVerif"]
    check_true("S62.agev.lead", where, "AgeVerif is the most-detected provider in eight regions (all but Texas)",
               "8 (not Texas)", f"{len(av_regions)} ({', '.join(LABELS[c] for c in av_regions)})",
               sorted(av_regions) == sorted(c for c in REGIONS if c != "tx"))
    av = {c: shares[c]["AgeVerif"] for c in av_regions}
    # The paper gives this range in whole percent, so the ends are rounded.
    check_true("S62.agev.range", where, "AgeVerif covers 30-55% of named-AVP sites where it leads "
               "(rounded to whole percent)", "30-55", f"{min(av.values()):.1f}-{max(av.values()):.1f}",
               round(min(av.values())) >= 30 and round(max(av.values())) <= 55)
    tx = load_prevalence(data, "tx")
    check_int("S62.tx.yoti", where, "Texas: Yoti sites", 311, int(tx["Yoti"].sum()))
    check_num("S62.tx.yoti_pct", where, "Texas: Yoti share of named-AVP sites (%)", "51.2", shares["tx"]["Yoti"])
    check_num("S62.tx.agev_pct", where, "Texas: AgeVerif share (%)", "16.5", shares["tx"]["AgeVerif"])
    check_num("S62.tx.agego_pct", where, "Texas: AgeGo share (%)", "11.7", shares["tx"]["AgeGo"])
    check_true("S62.tx.lead", where, "Texas leader is Yoti", "Yoti", leaders["tx"], leaders["tx"] == "Yoti")
    top3 = {c: list(s.index[:3]) for c, s in shares.items()}
    check_true("S62.agego.top3", where, f"AgeGo is in the top three in all {len(REGIONS)} regions",
               f"{len(REGIONS)}/{len(REGIONS)}", f"{sum('AgeGo' in t for t in top3.values())}/{len(REGIONS)}",
               all("AgeGo" in t for t in top3.values()))
    # Share of named-AVP sites on which at least one of the region's five
    # most-detected providers is present (each site counted once).
    top5 = {LABELS_INV[r["region"]]: r["pct_of_named_avp_sites_with_a_top5_provider"] for r in top5_rows}
    # Whole percent in the paper, so the ends are rounded.
    check_true("S62.top5", where, "Top five providers account for 75-92% of detected deployments "
               "(share of named-AVP sites with at least one top-five provider, rounded to whole percent)",
               "75-92", f"{min(top5.values()):.1f}-{max(top5.values()):.1f}",
               round(min(top5.values())) >= 75 and round(max(top5.values())) <= 92)
    big3 = {"AgeVerif", "Yoti", "AgeGo"}
    overall = pd.concat([s for s in shares.values()], axis=1).fillna(0).mean(axis=1).sort_values(ascending=False)
    check_true("S62.big3", where, "AgeVerif, Yoti and AgeGo are the three most deployed providers overall",
               "AgeVerif, Yoti, AgeGo", ", ".join(overall.index[:3]), set(overall.index[:3]) == big3)

    # Section 5.2: how many of the eighteen evaluated providers the crawl detects.
    detected = [p for p, n in detected_anywhere.items() if n > 0]
    check_int("S52.detected", "Sec. 5.2", "Evaluated providers with a live deployment in the full crawl "
              "(k-ID detections also count for AgeKey)", 12, len(detected))

    return shares


# --------------------------------------------------------------------------- #
# Figures
# --------------------------------------------------------------------------- #


def figure2(shares: dict[str, pd.Series], out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(3, 3, figsize=(12, 9), sharey=True)
    for ax, code in zip(axes.flat, REGIONS):
        top = shares[code].iloc[:5]
        ax.bar(range(len(top)), top.values, color="#4C72B0")
        ax.set_xticks(range(len(top)), top.index, rotation=35, ha="right", fontsize=9)
        ax.set_title(LABELS[code])
        for i, v in enumerate(top.values):
            ax.text(i, v + 1, f"{v:.0f}%", ha="center", fontsize=8)
    top_share = max(shares[code].iloc[:5].max() for code in REGIONS)
    axes.flat[0].set_ylim(0, top_share * 1.15)  # room for the labels (axes share y)
    for ax in axes[:, 0]:
        ax.set_ylabel("% of named-AVP sites")
    fig.suptitle("Figure 2: five most-detected providers per region")
    fig.tight_layout()
    fig.savefig(out / "figure2_top_providers.pdf")
    fig.savefig(out / "figure2_top_providers.png", dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- #


def write_claims(out: Path) -> int:
    with open(out / "claims.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "where", "claim", "paper", "computed", "status"])
        for c in CLAIMS:
            w.writerow([c.ident, c.where, c.what, c.paper, c.computed, "MATCH" if c.ok else "MISMATCH"])
    bad = [c for c in CLAIMS if not c.ok]
    md = ["# Paper claims recomputed from the released data", "",
          f"{len(CLAIMS) - len(bad)} of {len(CLAIMS)} claims match.", "",
          "| id | where | claim | paper | computed | status |", "|---|---|---|---|---|---|"]
    for c in CLAIMS:
        md.append(f"| {c.ident} | {c.where} | {c.what} | {c.paper} | {c.computed} | "
                  f"{'MATCH' if c.ok else '**MISMATCH**'} |")
    (out / "claims.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return len(bad)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=Path("../data"))
    ap.add_argument("--out", type=Path, default=Path("../outputs"))
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    CLAIMS.clear()
    shares = prevalence(args.data, args.out)
    figure2(shares, args.out)
    n_bad = write_claims(args.out)

    width = max(len(c.ident) for c in CLAIMS)
    for c in CLAIMS:
        status = "MATCH   " if c.ok else "MISMATCH"
        print(f"{status}  {c.ident:<{width}}  paper={c.paper:<14} computed={c.computed:<14} {c.what}")
    print(f"\n{len(CLAIMS) - n_bad}/{len(CLAIMS)} claims match. Details: {args.out / 'claims.md'}")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
