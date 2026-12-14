# Age-verification measurement artifact

Artifact for **"Secure, Accurate, and Privacy-Preserving? An Analysis of Real-world Age Verification Services"**.

It contains:

1. **Prevalence crawl.** The crawler, the provider detectors, the nine CrUX top-100K target lists, the per-site results of the July 2026 crawl of the UK, Texas, France, Australia, Canada and Indonesia, the November 2026 crawl of Ireland and the December 2026 crawl of Brazil and Singapore, and scripts that recompute every prevalence number in the paper.
2. **Adversarial evaluation.** The threat model and the protocol for the ten attack vectors (apparatus, input paths, trials, controls, scoring). No attack code.
3. **Network-traffic inspection.** The measurement checklist. No captures.

The [Evaluation](#evaluation) section below lists the claims this artifact supports, the experiments that check them and the expected output of each.

| | |
| --- | --- |
| Released data | [`docs/DATA.md`](docs/DATA.md) |
| Crawl setup | [`docs/CRAWL.md`](docs/CRAWL.md) |
| Provider detectors | [`docs/DETECTORS.md`](docs/DETECTORS.md) |
| Evaluation catalog | [`docs/ATTACKS.md`](docs/ATTACKS.md) |
| Evaluation guides | [`docs/guides/`](docs/guides/README.md) |
| Evaluation notice | [`docs/NOTICE-EVALUATION.md`](docs/NOTICE-EVALUATION.md) |
| Privacy measurement | [`docs/PRIVACY.md`](docs/PRIVACY.md) |

## Zenodo record

The Zenodo record holds:

- this repository at tag `usenix-ae-v1`;
- `flagged-pages-{gb,au,fr,ca,id,tx,br,sg,ie}.tar.gz`, each with a `.sha256` file: the homepage HTML of every page that any detector flagged in the nine regions (8,097 pages, about 850 MB compressed, 4.6 GB extracted). Only experiment E3 needs them.

## Evaluation

### Claims

| Claim | Experiment |
| --- | --- |
| **C1.** Age-verification signals appear on 0.26–1.47% of each region's corpus, and a named provider on 0.09–0.65% (Table 2). Generic heuristics make up over half of all signals in every region except Texas (36.9%) and Brazil (47.8%). | E2 |
| **C2.** Among self-declared adult (RTA) sites, named-provider deployment ranges from 4.6% (Indonesia) to 23.3% (Texas). An RTA site is about 38× (Canada) to 399× (Brazil) more likely to carry a provider than a non-RTA site (Table 3). | E2 |
| **C3.** The market is concentrated. AgeVerif is the most-detected provider in eight regions (30–55% of named-provider sites), and Yoti leads in Texas (311 sites, 51.2%). AgeGo is in the top three everywhere. The top five providers account for 75–92% of deployments (share of named-provider sites with at least one of the region's five most-detected providers: 75.1–92.2%). Twelve of the eighteen evaluated providers have live deployments; AgeKey credentials are issued through k-ID's OpenAge service, so a k-ID integration counts as an AgeKey deployment (without this rule the count is eleven). | E2 |
| **C4.** The released per-site results of all nine regions are exactly what the released detectors produce on the crawled HTML. | E3 |
| **C5.** The crawler and detectors run end to end and measure a fresh snapshot with the same method as the paper's crawl. | E1, E4, E5 |

Not covered by these experiments: the bypass outcomes and controls (Tables 1, 4 and 5), the AgeKey distribution experiment and the network findings (Table 6), which were obtained by hand against live services and whose tooling is withheld; the precision and recall of the detectors (Section 6.1), which come from manual inspection of the flagged pilot sites; and the content categories of named-provider sites (Section 6.2), which were obtained from the Cloudflare Domain Intelligence API and audited by hand.

### Requirements

- **E1–E4:** Linux, macOS or Windows with 8 GB RAM and 15 GB free disk (the Docker image takes a few GB; E3 over every flagged page needs another 6 GB). The image is x86-64; ARM64 hosts such as Apple silicon run it under emulation, which is slower, or run the experiments natively.
- **E1 and E4** need Internet access.
- **E5** (optional): one cloud VM in the target country with 16 vCPUs, 64 GB RAM and a 250 GB disk.

### Setup

Open a terminal in the repository root. Every command below runs from there, and results go to `outputs/`.

**Docker (recommended; Docker 20.10 or later).** The image holds Ubuntu 24.04, Google Chrome stable, Xvfb, uv, Python 3.13 and the locked Python dependencies. Build it once (a few minutes, needs Internet access), then define `avrun`, which runs a command in a fresh container with `outputs/` and `archives/` mounted.

Linux and macOS (bash or zsh):

```bash
docker build --platform linux/amd64 -t av-artifact .
mkdir -p outputs archives
avrun() { docker run --platform linux/amd64 --rm --shm-size=2g -e WORKERS \
  -v "$PWD/outputs:/artifact/outputs" -v "$PWD/archives:/artifact/archives:ro" \
  av-artifact "$@"; }
```

Windows (PowerShell):

```powershell
docker build --platform linux/amd64 -t av-artifact .
New-Item -ItemType Directory -Force outputs, archives | Out-Null
function avrun { docker run --platform linux/amd64 --rm --shm-size=2g -e WORKERS `
  -v "${PWD}/outputs:/artifact/outputs" -v "${PWD}/archives:/artifact/archives:ro" `
  av-artifact @args }
```

**Native.** Install [uv](https://docs.astral.sh/uv/) 0.8 or later (it installs Python 3.13 and the locked dependencies on first run) and, for the crawls of E1 and E4, Google Chrome stable. On Linux, Xvfb gives the crawler the paper's headed-Chrome configuration; without it (macOS, Windows) the crawler runs headless Chrome. On Windows, run `Set-ExecutionPolicy -Scope Process Bypass` once in the PowerShell window first.

Each experiment is one script, run in one of three ways (all equivalent, except E3 on native Windows; see E3):

| | Command |
| --- | --- |
| Docker, any OS | `avrun bash scripts/<name>.sh` |
| Native Linux or macOS | `bash scripts/<name>.sh` |
| Native Windows | `.\scripts\<name>.ps1` |

### E1: smoke test (about 2 minutes)

`avrun bash scripts/smoke_test.sh` runs the detector unit tests, the runner and combiner on two fixture pages, failure reporting for unreadable pages, the paper-claim check and a three-page crawl. Expected:

- `172 passed`;
- `fixture results as expected: xhamster1.desi -> RTA + Yoti; www.cyberabadpolice.gov.in -> nothing`;
- `crawled pages with content: 3 (expected 3)`;
- `==> smoke test passed`.

Without Internet access, skip the crawl: `avrun env SKIP_CRAWL=1 bash scripts/smoke_test.sh`.

### E2: paper claims (about 1 minute; C1–C3)

`avrun bash scripts/reproduce_paper.sh` verifies [`data/SHA256SUMS`](data/SHA256SUMS), checks that every crawled hostname of each region is in that region's target list, and recomputes Tables 2 and 3, the statements of Sections 5.2 and 6.2 and the provider distribution figure from the released CSVs. Expected: `all checksums OK (18 files)`, `every crawled hostname is in its region's target list` and `114/114 claims match`.

Results in `outputs/`:

- `claims.md`: each claim with its paper value and its computed value;
- `table2.csv`, `table3.csv`, `provider_counts.csv`; `table2.csv` also breaks each corpus down into control, failed and valid pages and gives the prevalence over valid pages only;
- `top5_concentration.csv`: the top-five concentration computed three ways;
- `figure2_top_providers.pdf`: the provider distribution per region.

### E3: detector output (5–90 minutes, 6 GB disk; C4)

Download the nine `flagged-pages-*.tar.gz` archives and their `.sha256` files from the Zenodo record into `archives/`, then run `avrun bash scripts/verify_detectors.sh archives 300`. The second argument is the number of random pages checked per region; `0` checks all 8,097 pages (about 90 minutes with the default of up to 4 workers; set `WORKERS`, e.g. `WORKERS=8 avrun ...`, each worker needs about 1 GB RAM).

For each checked page, the RTA and Cloudflare flags, all 73 detector columns and the `meta_info` evidence must equal the released row. Expected for every region: `archive holds N of N flagged pages (0 missing)` and `checked M pages: M identical, 0 different`, then `all 9 regions: detector output identical to the released CSVs`. The script exits with status 1 on a missing or corrupt archive, a flagged page missing from an archive, or any difference; differences are listed in `outputs/verify_detectors_{code}.csv`.

Run E3 with Docker or natively on Linux. The Windows wheels of `lxml` bundle an older libxml2 (2.11.9, against 2.14 in the Linux wheels used by the crawl and the Docker image), which parses one Australian page, `zure.com.au`, differently; a native Windows run therefore reports `1 different` for `au`.

### E4: live UK re-measurement (about 1 hour; C5)

Run from a UK IP address for comparability, e.g. over a VPN with a UK exit. `avrun bash scripts/recrawl_uk.sh`:

1. writes the 607 UK sites on which the paper detected a named provider to `outputs/gb-named.csv`;
2. checks connectivity: it prints the country websites see (`exit country (from ipinfo.io): GB`, with a warning if it is not GB), then loads `https://example.com` with the crawler's Chrome and stops with status 1 if that fails. With Docker on Linux some VPNs block container traffic; if this check fails there, add `--network host` to the `docker run` in `avrun`;
3. crawls the list with 4 parallel Chrome instances (set `WORKERS` to change this);
4. runs the detectors and compares with the released result.

Expected: `crawled pages with content: X of 607` with X close to 607, and most sites still flagged by the same provider, with AgeVerif, Yoti and AgeGo the leading providers. The exact share depends on when and from where the crawl runs, because websites change and many integrations are geo-dependent.

### E5: full regional crawl (optional; 10–42 compute-hours, 250 GB disk; C5)

[`docs/CRAWL.md`](docs/CRAWL.md) §4 is the complete GCP procedure used in the paper: create a VM in the target country, start 20 crawl workers over the shipped top-100K list, then run the detectors with 16 workers. Measured wall times were 10–31 hours per region with 20 workers, and 37–42 hours for the two regions run with 15 workers (Texas, Ireland); see [`docs/CRAWL.md`](docs/CRAWL.md) §1. Summarise the resulting `{code}_prevalence.csv` with `prevalence.summarize --compare` against the released file. The numbers differ from the paper's because the web has changed since the crawl.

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

| Code | Region | Legal context | GCP zone | Crawled | CrUX target list |
| --- | --- | --- | --- | --- | --- |
| `gb` | United Kingdom | Online Safety Act 2023 | `europe-west2-a` | July 2026 | `gb`, snapshot `202605` |
| `au` | Australia | Online Safety Act / industry codes | `australia-southeast1-a` | July 2026 | `au`, snapshot `202605` |
| `tx` | Texas (US) | HB 1181 | `us-south1-a` | July 2026 | global, snapshot `202604` |
| `fr` | France | SREN / Arcom | `europe-west9-a` | July 2026 | `fr`, snapshot `202605` |
| `id` | Indonesia | PP TUNAS | `asia-southeast2-a` | July 2026 | `id`, snapshot `202605` |
| `ca` | Canada | No federal mandate (control) | `northamerica-northeast1-a` | July 2026 | `ca`, snapshot `202605` |
| `br` | Brazil | ECA Digital (Law 15.211/2025) | `southamerica-east1-a` | December 2026 | `br`, snapshot `202605` |
| `sg` | Singapore | No adult-site mandate | `asia-southeast1-a` | December 2026 | `sg`, snapshot `202605` |
| `ie` | Ireland | Online Safety Code (Coimisiún na Meán) | not recorded | November 2026 | `ie`, snapshot `202610` |

Each list is the first 100,000 rows of a CrUX snapshot (`202605` holds Chrome UX Report data for May 2026). Crawl dates per region are in [`docs/DATA.md`](docs/DATA.md).

## Responsible use

The crawler and detectors measure **which sites load which providers**. They do not open or bypass age gates.

[`docs/ATTACKS.md`](docs/ATTACKS.md) and [`docs/guides/`](docs/guides/README.md) describe *what* was evaluated and under what conditions. Read [`docs/NOTICE-EVALUATION.md`](docs/NOTICE-EVALUATION.md) first. This repository does not publish attack scripts, payloads, toolchain install procedures or provider demo URLs.

## License

Code: MIT ([`LICENSE`](LICENSE)). The crawler and detectors build on the *Papers, Please* artifact; data sources and attributions are in [`NOTICE.md`](NOTICE.md).
