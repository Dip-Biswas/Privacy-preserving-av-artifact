"""Detector runner and CSV combiner on the bundled fixture pages."""

import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ANALYSIS = Path(__file__).resolve().parents[1]
FIXTURES = ANALYSIS / "prevalence" / "fixtures"


def test_main_and_combine(tmp_path):
    pages, js = tmp_path / "pages", tmp_path / "json"
    pages.mkdir()
    for f in FIXTURES.glob("*.html"):
        shutil.copy(f, pages)
    (pages / "empty.example.html").write_bytes(b"")
    subprocess.run([sys.executable, "-m", "prevalence.main", "--input-dir", str(pages),
                    "--output-dir", str(js), "-n", "1", "-w", "0"], cwd=ANALYSIS, check=True)
    out = tmp_path / "out.csv"
    subprocess.run([sys.executable, "-m", "prevalence.combine", "-i", str(js), "-o", str(out)],
                   cwd=ANALYSIS, check=True)
    df = pd.read_csv(out, index_col=0).set_index("name")
    assert len(df) == 3
    assert df.loc["xhamster1.desi", "rta"] == 1
    assert df.loc["xhamster1.desi", "Yoti"] == 1
    assert df.loc["www.cyberabadpolice.gov.in", "Yoti"] == 0
    assert df.loc["empty.example", "is_empty"] == 1


def test_unreadable_page_is_reported(tmp_path):
    pages, js = tmp_path / "pages", tmp_path / "json"
    pages.mkdir()
    (pages / "bad.example.html").write_bytes(b"\xff\xfe\x00not utf-8 \x81\x82")
    r = subprocess.run([sys.executable, "-m", "prevalence.main", "--input-dir", str(pages),
                        "--output-dir", str(js), "-n", "1", "-w", "0"], cwd=ANALYSIS,
                       capture_output=True, text=True, check=True)
    assert "skipped bad.example.html" in r.stderr
    assert "0 pages analysed, 1 skipped" in r.stderr
