# Analysis

Python 3.13 project managed with [uv](https://docs.astral.sh/uv/) (`uv sync --frozen` installs the pinned environment from `uv.lock`).

| Package / module | Purpose |
| --- | --- |
| `prevalence.avp` | One detector per age-verification provider ([`docs/DETECTORS.md`](../docs/DETECTORS.md)) |
| `prevalence.main` | Run the detectors over a directory of homepage HTML, one JSON per page |
| `prevalence.combine` | Merge the JSON files into a per-region CSV |
| `prevalence.reproduce` | Recompute every prevalence number of the paper from `data/` and compare it with the paper |
| `prevalence.summarize` | Summary of one prevalence CSV, list of its named-provider sites (`--named-targets`), comparison of a re-crawl with a released CSV (`--compare`) |
| `prevalence.verify_detectors` | Re-run the detectors on archived HTML and compare with the released CSV |
| `prevalence.artifact_checks` | Checks shared by the bash and PowerShell scripts in `scripts/` (data checksums, target lists, fixture results, crawl count) |
| `prevalence.interpret`, `prevalence.plots` | Helpers from the *Papers, Please* artifact, kept for reuse |

```bash
uv sync
uv run pytest                                                     # all tests, under a minute
uv run python -m prevalence.reproduce --data ../data --out ../outputs
uv run python -m prevalence.main --input-dir ../pages --output-dir ../results-json -n 1 -w 0
uv run python -m prevalence.combine -i ../results-json -o ../prevalence.csv
```

The notebook dependencies of the original artifact are in an optional group: `uv sync --group notebook`.
