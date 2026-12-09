# Provider detectors

Each check is a BeautifulSoup / string match on **already downloaded** homepage HTML. Detectors do not open age-gate UIs.

Code: [`analysis/prevalence/avp/`](../analysis/prevalence/avp/). Runner: [`analysis/prevalence/main.py`](../analysis/prevalence/main.py).

## Pipeline

```
pages/*.html
    → python -m prevalence.main --input-dir pages --output-dir results-json -n N -w i
    → one JSON per HTML file
    → python -m prevalence.combine -i results-json -o {code}_prevalence.csv
```

`main.py` sorts the HTML files by name and gives worker `w` every `n`-th file starting at `w`. Empty files set `is_empty`. Challenge/interstitial error pages set `cloudflare` and skip vendors. RTA is a separate meta-tag check ([`analysis/prevalence/rta/`](../analysis/prevalence/rta/)). A page that cannot be read or parsed is skipped and reported on stderr; each worker ends with a line `worker w/n: A pages analysed, S skipped`.

A vendor column is `1` if **any** of that class’s checks returned true (`Detector.detect`). The names of the true checks are stored in `meta_info`.

## Check styles (strict → broad)

| Style | Example | Risk |
| --- | --- | --- |
| Script/iframe URL | `<script src="https://vendor.example/sdk.js">` | Low false positive |
| DOM fingerprint | vendor-specific `id` or CSS class | Low–medium |
| Config flag | JS config boolean enabling the vendor | Low |
| Domain substring | `".vendor.example" in webpage` | **High** — matches CSP allowlists and privacy-policy links |

When you audit a surprising hit, open `meta_info` first. A `subdomains`-only hit with no `scripts` / `iframes` is often not a live SDK.

## Detectors added for this paper (paper Table 7)

Most detectors come from the *Papers, Please* artifact. The paper adds eleven for providers it evaluated that were not covered there. Their signals were taken from the providers' public demos, except for Didit, Everypixel and Luxand, where the authors built their own integrations. The table lists every check in the code, grouped by the signal types of paper Table 7. The check names are the keys that appear in `meta_info`.

Signal types: **Domains**, a specific provider host or endpoint anywhere in the HTML (e.g. `api.agecheck.pro`); **Wildcard**, the provider's domain or `.domain` anywhere in the HTML, which also matches links, CSP entries and plain text; **IDs**, a provider-specific element `id`; **Iframes**, **Scripts**, **`<link>`**, a provider URL in the `src` / `href` of that element; **JS**, an identifier from the provider's JavaScript SDK (package name, global object, constructor, event name or file name).

| Detector (column) | File | Domains | Wildcard | IDs | Iframes | Scripts | `<link>` | JS | Checks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `AgeCheckPro` | [`agecheckpro.py`](../analysis/prevalence/avp/agecheckpro.py) | ✓ | ✓ | | | ✓ | | ✓ | `api_endpoint`; `subdomains`; `scripts`; `npm_sdk`, `js_init` |
| `AgeKey` | [`agekey.py`](../analysis/prevalence/avp/agekey.py) | | ✓ | | | | | | `domain` |
| `AgeMin` | [`agemin.py`](../analysis/prevalence/avp/agemin.py) | | ✓ | | | | | | `domain` |
| `AgeVerifyDev` | [`ageverifydev.py`](../analysis/prevalence/avp/ageverifydev.py) | | ✓ | | | | | | `domain` |
| `AirisIdent` | [`airisident.py`](../analysis/prevalence/avp/airisident.py) | ✓ | ✓ | | | ✓ | ✓ | | `api_domain`; `domain_airisident`, `domain_irisnet`; `wordpress_plugin` (script, link or plugin path) |
| `Didit` | [`didit.py`](../analysis/prevalence/avp/didit.py) | | ✓ | | ✓ | ✓ | | ✓ | `subdomains`; `iframes`; `scripts`; `npm_sdk` |
| `Everypixel` | [`everypixel.py`](../analysis/prevalence/avp/everypixel.py) | ✓ | | | | ✓ | | | `domain`, `age_recognition_endpoint`; `scripts` |
| `GoCam` | [`gocam.py`](../analysis/prevalence/avp/gocam.py) | ✓ | ✓ | | ✓ | ✓ | | ✓ | `avs_cdn_domain`; `gocam_subdomain`, `agerify_domain`; `gocam_iframe`; `cdn_script`, `agerify_script`; `js_sdk_global`, `sdk_filename` |
| `Kid` (k-ID) | [`kid.py`](../analysis/prevalence/avp/kid.py) | ✓ | ✓ | ✓ | ✓ | | | ✓ | `api_domain`; `subdomains`; `iframe_id`, `vpc_container`; `iframe_src`; `agegate_event` |
| `Luxand` | [`luxand.py`](../analysis/prevalence/avp/luxand.py) | | ✓ | | | | | | `domain` |
| `PrivateAV` | [`privateav.py`](../analysis/prevalence/avp/privateav.py) | | ✓ | | | | | | `subdomains` |

Each detector file contains pytest cases built from the HTML snippets the signals were taken from.

## Re-running the detectors on released pages

To confirm that the released per-site results are what these detectors produce, re-run them on the archived HTML of the flagged pages:

```bash
cd analysis
uv run python -m prevalence.verify_detectors --pages /path/to/flagged-pages/gb \
  --csv ../data/prevalence/gb_prevalence.csv.gz --sample 200
```

## Local run

```bash
cd analysis
uv sync
uv run python -m prevalence.main \
  --input-dir /path/to/pages \
  --output-dir /path/to/json \
  -n 4 -w 0
# repeat -w 1,2,3 or use crawl/deploy/analyze.sh on a VM
uv run python -m prevalence.combine -i /path/to/json -o prevalence.csv
```

Tests (from `analysis/`):

```bash
uv run pytest            # detector unit tests, pipeline tests, paper-claim checks (under a minute)
```

## Adding a detector

1. Copy a small detector in `analysis/prevalence/avp/`.
2. Return a `dict[str, bool]` of named checks.
3. Register the class in `DETECTORS` inside `avp/__init__.py`.
4. Prefer script `src` / iframe `src` over a raw domain-substring check.

## Files without a column

`au10tix.py`, `privado.py` and `youverse.py` come from the *Papers, Please* artifact, which also leaves them out of `DETECTORS`. They produce no CSV column; their unit tests still run with the others.

## Named vs generic

Headline prevalence numbers use **named** vendor detectors only. Columns `CatchAll`, `CmpAgeVerif`, `Generic`, and `Ep` are heuristic age-gate detectors and are reported separately.
