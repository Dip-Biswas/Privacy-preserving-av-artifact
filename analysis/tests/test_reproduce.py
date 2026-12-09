"""End-to-end checks on the released data (no network)."""

from pathlib import Path

import pandas as pd

from prevalence import reproduce

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def test_every_paper_claim_matches(tmp_path):
    status = reproduce.main(["--data", str(DATA), "--out", str(tmp_path)])
    claims = pd.read_csv(tmp_path / "claims.csv")
    assert (claims["status"] == "MATCH").all(), claims[claims["status"] != "MATCH"].to_string()
    assert status == 0
    for name in ["table2.csv", "table3.csv", "figure2_top_providers.pdf"]:
        assert (tmp_path / name).exists()

