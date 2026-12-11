# Age-verification measurement artifact

Artifact for **"Secure, Accurate, and Privacy-Preserving? An Analysis of Real-world Age Verification Services"**.

It contains:

1. **Prevalence crawl.** The crawler, the provider detectors, the nine CrUX top-100K target lists, the per-site results of the July 2026 crawl of the UK, Texas, France, Australia, Canada and Indonesia and of the November 2026 crawl of Brazil, Singapore and Ireland, and scripts that recompute every prevalence number in the paper.
2. **Adversarial evaluation.** The threat model and the protocol for the ten attack vectors (apparatus, input paths, trials, controls, scoring). No attack code.
3. **Network-traffic inspection.** The measurement checklist. No captures.

Reviewers: start with the artifact appendix submitted with the paper (claims, experiments and expected results).

| | |
| --- | --- |
| Released data | [`docs/DATA.md`](docs/DATA.md) |
| Crawl setup | [`docs/CRAWL.md`](docs/CRAWL.md) |
| Provider detectors | [`docs/DETECTORS.md`](docs/DETECTORS.md) |
| Evaluation catalog | [`docs/ATTACKS.md`](docs/ATTACKS.md) |
| Evaluation guides | [`docs/guides/`](docs/guides/README.md) |
| Evaluation notice | [`docs/NOTICE-EVALUATION.md`](docs/NOTICE-EVALUATION.md) |
| Privacy measurement | [`docs/PRIVACY.md`](docs/PRIVACY.md) |

## Quick start

Everything runs on Linux, macOS and Windows, either in Docker or natively. Run the commands from the repository root; results go to `outputs/`.

**Docker** (only Docker needed; the image has Google Chrome, Xvfb, uv, Python 3.13 and every locked dependency):

```bash
docker build --platform linux/amd64 -t av-artifact .
docker run --platform linux/amd64 --rm -v "$PWD/outputs:/artifact/outputs" av-artifact bash scripts/reproduce_paper.sh
docker run --platform linux/amd64 --rm --shm-size=2g -v "$PWD/outputs:/artifact/outputs" av-artifact bash scripts/smoke_test.sh
```

In PowerShell the same commands work with `${PWD}` in place of `$PWD`.

**Native** (needs [uv](https://docs.astral.sh/uv/), which installs Python 3.13 and the locked dependencies, and Google Chrome for the crawl):

| | Linux / macOS | Windows (PowerShell) |
| --- | --- | --- |
| Paper claims (about 1 minute) | `bash scripts/reproduce_paper.sh` | `.\scripts\reproduce_paper.ps1` |
| Tests, fixture pages, 3-page crawl (about 2 minutes) | `bash scripts/smoke_test.sh` | `.\scripts\smoke_test.ps1` |
| Detectors on the flagged-page archives | `bash scripts/verify_detectors.sh archives` | `.\scripts\verify_detectors.ps1 archives` |
| Re-crawl of the UK named-provider sites | `bash scripts/recrawl_uk.sh` | `.\scripts\recrawl_uk.ps1` |

On Windows, run `Set-ExecutionPolicy -Scope Process Bypass` once in the PowerShell window first. `reproduce_paper` prints `114/114 claims match`; tables, figures and `claims.md` are written to `outputs/`. The artifact appendix gives the expected output of each script.

A full 100K-site crawl of one region takes 10–19 hours with 20 workers on a 16-vCPU cloud VM in that country ([`docs/CRAWL.md`](docs/CRAWL.md) §1, §4).

## Repository layout

```
Dockerfile            Evaluation image (Chrome, Xvfb, uv, both locked Python environments)
data/                 Released data (CrUX lists, per-site results)
analysis/             Detectors, CSV combiner, reproduction scripts (uv project)
crawl/crawler/        Selenium homepage crawler (Chrome + Xvfb), Dockerfile
crawl/deploy/         GCP VM setup, 20-way crawl, GCS mirror, 16-way analysis
crawl/lists/          Example list; rebuild script for the CrUX lists
scripts/              One-command runs of the experiments (bash for Linux/macOS/Docker, PowerShell for Windows)
tools/                Packaging of the flagged-page HTML archives
docs/                 Data, crawl, detector, evaluation and privacy documentation
```

## Jurisdictions crawled

| Code | Region | Legal context | GCP zone | CrUX list |
| --- | --- | --- | --- | --- |
| `gb` | United Kingdom | Online Safety Act 2023 | `europe-west2-a` | `gb` |
| `au` | Australia | Online Safety Act / industry codes | `australia-southeast1-a` | `au` |
| `tx` | Texas (US) | HB 1181 | `us-south1-a` | `tx` |
| `fr` | France | SREN / Arcom | `europe-west9-a` | `fr` |
| `id` | Indonesia | PP TUNAS | `asia-southeast2-a` | `id` |
| `br` | Brazil | ECA Digital (Law 15.211/2025) | `southamerica-east1-a` | `br` |
| `sg` | Singapore | No adult-site mandate | `asia-southeast1-a` | `sg` |
| `ie` | Ireland | Online Safety Code (Coimisiún na Meán) | not recorded | `ie` (snapshot `202610`) |
| `ca` | Canada | No federal mandate (control) | `northamerica-northeast1-a` | `ca` |

## Responsible use

The crawler and detectors measure **which sites load which providers**. They do not open or bypass age gates.

[`docs/ATTACKS.md`](docs/ATTACKS.md) and [`docs/guides/`](docs/guides/README.md) describe *what* was evaluated and under what conditions. Read [`docs/NOTICE-EVALUATION.md`](docs/NOTICE-EVALUATION.md) first. This repository does not publish attack scripts, payloads, toolchain install procedures or provider demo URLs.

## License

Code: MIT ([`LICENSE`](LICENSE)). The crawler and detectors build on the *Papers, Please* artifact; data sources and attributions are in [`NOTICE.md`](NOTICE.md).
