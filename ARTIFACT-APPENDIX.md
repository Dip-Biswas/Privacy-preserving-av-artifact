# Artifact Appendix

Paper title: **Secure, Accurate, and Privacy-Preserving? An Analysis of Real-world Age Verification Services**

Requested badges:

- [x] **Available**
- [x] **Functional**
- [x] **Reproduced**

## Abstract

The artifact contains the measurement pipeline, data and evaluation protocol of the paper's three components:

1. **Prevalence crawl** (Sections 5.1, 6.2; Figure 2). The Selenium crawler, the BeautifulSoup detectors (69 provider detectors, eleven of them new in this paper, and 4 generic age-gate heuristics), the six CrUX top-100K target lists, the per-site detector output for all six regions (UK, Texas, France, Australia, Canada, Indonesia), the HTML of every flagged page, and scripts that recompute every prevalence number in the paper from that data. This component is the subject of the Functional and Reproduced badges.
2. **Adversarial evaluation** (Sections 4, 5.2, 5.3, 6.3; Tables 1, 4, 5). The threat model, apparatus, input paths, trial and control protocol, scoring and a method summary for each of the ten attack vectors ([`docs/ATTACKS.md`](docs/ATTACKS.md), [`docs/guides/`](docs/guides/README.md)). The trials were run by hand against live services and their tooling is withheld for ethical reasons (paper, Ethical Considerations), so this component is documentation only.
3. **Network-traffic inspection** (Sections 5.4, 6.4; Table 6; Appendix B). The recording method and the measured axes ([`docs/PRIVACY.md`](docs/PRIVACY.md)). Captures are not released because they contain session tokens and biometric images.

A Docker image built from the [`Dockerfile`](Dockerfile) contains every dependency of experiments E1–E4, so the evaluation machine needs only Docker.

## Description & Requirements

### Security, privacy, and ethical concerns

- The released code contains no attack tooling. Running it does not interact with any age-verification flow: the crawler loads public homepages once, without clicking, logging in or submitting forms.
- The crawl targets and the flagged-page archives include adult websites. A live crawl (E1, E4, E5) downloads homepage HTML, and E3 extracts the archived homepages of flagged sites; run them on a machine where that is acceptable. The released data contains hostnames and detector flags of public websites, and the public homepage HTML of flagged sites; it contains no personal data.
- [`docs/NOTICE-EVALUATION.md`](docs/NOTICE-EVALUATION.md) states the use restriction for the evaluation protocol.

### How to access

- Zenodo: `https://doi.org/10.5281/zenodo.XXXXXXX`. The record holds the repository at tag `usenix-ae-v1` and the six flagged-page archives `flagged-pages-{gb,au,fr,ca,id,tx}.tar.gz`, each with a `.sha256` file.
- Development repository: `https://github.com/Dip-Biswas/privacy-preserving-av-artifact`

### Hardware dependencies

- E1–E4: a Linux, Windows or macOS machine with 8 GB RAM and 15 GB free disk (the Docker image takes a few GB; E3 over every flagged page needs another 4 GB). The Docker image is x86-64; ARM64 hosts such as Apple silicon run it under emulation, which is slower, or run the experiments natively.
- E1 and E4 need Internet access.
- E5 (optional, full crawl of one region): one cloud VM with 16 vCPUs, 64 GB RAM and a 250 GB disk in the target country (the paper used GCP `e2-standard-16`).

### Software dependencies

Every experiment can be run in one of two ways, on Linux, Windows or macOS; both run the same Python code and check the same results.

- **Docker (recommended):** Docker 20.10 or later (Docker Engine on Linux, Docker Desktop on Windows and macOS). The image (Ubuntu 24.04, Google Chrome stable, Xvfb, uv, Python 3.13 and the locked Python dependencies) is built from the [`Dockerfile`](Dockerfile) in the repository root. Nothing else is installed on the host.
- **Native:** [uv](https://docs.astral.sh/uv/) 0.8 or later, which installs Python 3.13 and the locked dependencies from `uv.lock`, and, for the crawls of E1 and E4, Google Chrome stable (Selenium fetches the matching chromedriver). Linux and macOS use the `scripts/*.sh` scripts with `bash`; Windows 10/11 uses the `scripts/*.ps1` scripts with the built-in Windows PowerShell 5.1 (or PowerShell 7). On Linux, Xvfb gives the crawler the headed-Chrome configuration of the paper; without it (Windows, macOS) the crawler runs headless Chrome.
- E5: Google Cloud SDK and a GCP project with billing.
- The paper's crawl and detector runs used Ubuntu 24.04 and the Chrome stable release of July 2026.

### Benchmarks

The released data in [`data/`](data/), described in [`docs/DATA.md`](docs/DATA.md) and checked by `data/SHA256SUMS`:

- `data/crux/`: the six top-100K target lists, one per region: the CrUX `202605` country lists for the UK, France, Australia, Canada and Indonesia, and the global CrUX list crawled from the Texas VM.
- `data/prevalence/`: per-site detector output of the July 2026 crawl, one CSV per region.
- Flagged-page HTML archives (Zenodo only; about 650 MB compressed, 3.4 GB extracted): the homepage HTML of every page that any detector flagged, 6,081 pages in total.

## Set-up

### Installation

Unpack the repository snapshot from Zenodo (or clone the development repository) and open a terminal in its root. All commands below are run from there. Results go to `outputs/`.

**Docker (Linux, macOS, Windows).** Build the image once, and define `avrun`, which runs a command in a fresh container with `outputs/` and `archives/` of the repository mounted:

```bash
# Linux / macOS (bash or zsh)
docker build --platform linux/amd64 -t av-artifact .     # a few minutes; needs Internet access
mkdir -p outputs archives
avrun() { docker run --platform linux/amd64 --rm --shm-size=2g -e WORKERS -v "$PWD/outputs:/artifact/outputs" -v "$PWD/archives:/artifact/archives:ro" av-artifact "$@"; }
```

```powershell
# Windows (PowerShell)
docker build --platform linux/amd64 -t av-artifact .
New-Item -ItemType Directory -Force outputs, archives | Out-Null
function avrun { docker run --platform linux/amd64 --rm --shm-size=2g -e WORKERS -v "${PWD}/outputs:/artifact/outputs" -v "${PWD}/archives:/artifact/archives:ro" av-artifact @args }
```

**Native.** Install uv (Linux / macOS: `curl -LsSf https://astral.sh/uv/install.sh | sh`; Windows: `powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/install.ps1 | iex"`) and Google Chrome. The first script run installs Python 3.13 and the locked dependencies. On Windows, allow local scripts for the current session first: `Set-ExecutionPolicy -Scope Process Bypass`.

Each experiment is one script, run in one of three equivalent ways:

| | Command |
| --- | --- |
| Docker, any OS | `avrun bash scripts/<name>.sh` |
| Native Linux / macOS | `bash scripts/<name>.sh` |
| Native Windows | `.\scripts\<name>.ps1` |

### Basic Test

```bash
avrun bash scripts/smoke_test.sh        # or: bash scripts/smoke_test.sh   or: .\scripts\smoke_test.ps1
```

Expected: all tests pass (`172 passed`), the detector pipeline flags the bundled adult fixture page as RTA-labelled with a Yoti integration and the other fixture with nothing, the crawler saves the three example homepages (`crawled pages with content: 3 (expected 3)`), and the script ends with `==> smoke test passed`. About 2 minutes. Without Internet access, skip the crawl with `SKIP_CRAWL=1` (Docker: `avrun env SKIP_CRAWL=1 bash scripts/smoke_test.sh`; bash: `SKIP_CRAWL=1 bash scripts/smoke_test.sh`; PowerShell: `$env:SKIP_CRAWL = '1'` before the script).

## Evaluation workflow

### Major Claims

- **(C1)** Age-verification signals appear on 0.26%–1.47% of each region's corpus, and a named provider on 0.09%–0.65%; generic heuristics account for over half of all signals everywhere except Texas (36.9%). Paper: Table 2, Section 6.2. Experiments: E2.
- **(C2)** Among self-declared adult (RTA) sites, named-provider deployment ranges from 4.6% (Indonesia) to 23.3% (Texas), and an RTA site is about 38× (Canada) to 147× (France) more likely to carry a provider than a non-RTA site. Paper: Table 3, Section 6.2. Experiments: E2.
- **(C3)** The market is concentrated: AgeVerif is the most-detected provider in five regions (30–55% of named-provider sites), Yoti leads in Texas (311 sites, 51.2%), AgeGo is in the top three everywhere, and the top five providers account for 75–92% of deployments (here: the share of named-AVP sites with at least one of the region's five most-detected providers, 75.8–90.5%); twelve of the eighteen evaluated providers have live deployments in the crawl. AgeKey credentials are issued through k-ID's OpenAge service, so a k-ID integration counts as an AgeKey deployment; the AgeKey detector itself has no hit, and without this rule the count is eleven. Paper: Sections 5.2 and 6.2, Figure 2. Experiments: E2.
- **(C4)** The released per-site results are exactly what the released detectors produce on the crawled HTML. Experiments: E3.
- **(C5)** The crawler and detectors run end to end and measure a fresh snapshot with the same method. Experiments: E1, E4, optionally E5.

Not covered by the Reproduced badge: the bypass outcomes and controls (Tables 1, 4, 5), the AgeKey distribution experiment and the network findings (Table 6), which were obtained manually against live services and whose tooling is withheld; the precision and recall figures of Section 6.1, which come from manual inspection of the flagged pilot sites; and the content categories of named-provider sites (Section 6.2, Figure 3, Appendix A), which were obtained from the Cloudflare Domain Intelligence API and then audited manually.

### Experiments

Script names below are given in the Docker form; the native forms follow the table in *Installation*.

#### (E1) [Functional smoke test] [2 human-minutes + 2 compute-minutes, after the image build]

See *Basic Test* above (`smoke_test`). Exercises every component: detector unit tests (one or more per detector, built from the HTML each signal was taken from), the runner and combiner on fixture pages, failure reporting for unreadable pages, the paper-claim check, and a three-page crawl (in Docker and on Linux with headed Chrome on Xvfb, as in the paper's crawl).

#### (E2) [Paper claims C1–C3] [1 human-minute + 1 compute-minute]

```bash
avrun bash scripts/reproduce_paper.sh   # or: bash scripts/reproduce_paper.sh   or: .\scripts\reproduce_paper.ps1
```

Verifies `data/SHA256SUMS` and that every crawled hostname of each region is in that region's target list (`every crawled hostname is in its region's target list`), then runs `prevalence.reproduce`, which recomputes Tables 2 and 3, the Section 5.2 and 6.2 statements and Figure 2 from the released CSVs and compares each with the value printed in the paper. Expected: `82/82 claims match`. Results in `outputs/`: `claims.md` (claim, paper value, computed value), `table2.csv`, `table3.csv`, `provider_counts.csv`, `figure2_top_providers.pdf`. The figure plots the numbers behind Figure 2 of the paper in a simpler layout. Two outputs document definitions behind the claims ([`docs/DATA.md`](docs/DATA.md)):

- `table2.csv` breaks each corpus down into control pages, failed pages (empty, parse error, Cloudflare) and valid pages, and gives the prevalence over valid pages only.
- `top5_concentration.csv` gives the top-five concentration three ways: share of named-AVP sites with a top-five provider, share of provider-site detections, and top-five detections per named-AVP site.

#### (E3) [Detector output, C4] [2 human-minutes + 5–60 compute-minutes]

Download the six `flagged-pages-*.tar.gz` archives and their `.sha256` files from the Zenodo record into `archives/` in the repository root, then:

```bash
avrun bash scripts/verify_detectors.sh archives 300
# or: bash scripts/verify_detectors.sh archives 300   or: .\scripts\verify_detectors.ps1 archives 300
```

The second argument is the number of random pages checked per region; `0` checks all 6,081 flagged pages (about an hour with the default of up to 4 parallel workers; set `WORKERS` to change it, e.g. `WORKERS=8 avrun bash scripts/verify_detectors.sh archives 0`, or `$env:WORKERS=8` before `avrun` in PowerShell; about 1 GB of RAM per worker). Expected, for every region: `archive holds N of N flagged pages (0 missing)` and `checked M pages: M identical, 0 different`; at the end, `all six regions: detector output identical to the released CSVs`. Each checked page's RTA flag, Cloudflare flag, all 73 detector columns (69 providers, 4 generic) and the `meta_info` evidence must equal the released row. A missing or corrupt archive, a flagged page missing from an archive, or any difference makes the script exit with status 1; differences are listed in `outputs/verify_detectors_{code}.csv`.

#### (E4) [Live re-measurement, C5] [5 human-minutes + about 1 compute-hour]

Re-crawl the 607 UK sites on which the paper detected a named provider, run the detectors on the new pages and compare with the released result:

```bash
avrun bash scripts/recrawl_uk.sh   # or: bash scripts/recrawl_uk.sh   or: .\scripts\recrawl_uk.ps1
```

Run it from a UK IP address, e.g. over a VPN with a UK exit. With Docker on Linux, some VPNs block the container's traffic; if the connectivity check below fails there, add `--network host` to the `docker run` of `avrun`.

The script writes the crawl list (`outputs/gb-named.csv`) and checks connectivity: it prints the country that websites see (`exit country (from ipinfo.io): GB`), warns if it is not GB, and loads https://example.com with the crawler's Chrome; if that fails, it stops with status 1 before the crawl. It then crawls the list with 4 parallel Chrome instances (`WORKERS` to change; headed Chrome on Xvfb in Docker and on Linux, headless elsewhere), runs the detectors, and prints the comparison. After the crawl it prints `crawled pages with content: X of 607`; if X is 0, it shows the end of a worker log and exits with status 1. Expected: the pipeline completes and reports how many of the 607 sites are still flagged, and by the same provider. Websites change and many integrations are geo-dependent (Section 6.1), so the share depends on when and from where the crawl runs. Most sites are expected to remain flagged, with AgeVerif, Yoti and AgeGo still the leading providers. `prevalence.summarize` leaves out the crawler's control pages, so its page counts are slightly below the corpus sizes of Table 2 ([`docs/DATA.md`](docs/DATA.md)).

#### (E5) [Optional: full regional crawl, C5] [30 human-minutes + 10–40 compute-hours per region]

[`docs/CRAWL.md`](docs/CRAWL.md) §4 gives the complete GCP procedure used in the paper (`provision.sh`, `setup.sh`, `start-crawl.sh`, `analyze.sh`): one `e2-standard-16` VM in the target country, 20 crawl workers over the shipped top-100K list, then 16 detector workers. Measured wall time in the paper's crawl was 10–19 hours per region with 20 workers; Texas ran with 15 workers and took 37–39 hours ([`docs/CRAWL.md`](docs/CRAWL.md) §1). The resulting `{code}_prevalence.csv` can be summarised with `prevalence.summarize` and compared with the released file. Numbers will differ from the paper because the web has changed since July 2026; the method and outputs are the same. Cost is the VM, disk and egress at current GCP prices for those hours.

## Notes on Reusability

- **New providers.** Add a detector class in `analysis/prevalence/avp/` and register it in `DETECTORS` ([`docs/DETECTORS.md`](docs/DETECTORS.md)); include pytest cases from real HTML.
- **New regions or snapshots.** `crawl/lists/build_lists.sh` rebuilds the CrUX country lists and checks them against the released ones; change the country code or snapshot month for others. Run the crawl from a VM in that country.
- **Longitudinal comparison.** `prevalence.summarize --compare` compares any new crawl with the released CSVs.
- **Defensive testing.** `docs/ATTACKS.md` and `docs/guides/` are a test-plan outline for age-verification operators evaluating their own systems.

## Version

Based on the LaTeX template for Artifact Evaluation V20231005. Submission, reviewing and badging methodology followed for the evaluation of this artifact can be found at https://secartifacts.github.io/usenixsec2027/.
