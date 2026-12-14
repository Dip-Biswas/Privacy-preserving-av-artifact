# Crawl setup

Full recipe: crawl the CrUX top 100,000 origins from inside each jurisdiction, save homepage HTML, then run vendor detectors.

The crawler is adapted from the open *Papers, Please* artifact. We ran it on geographically matched GCP VMs so sites that geo-fence age gates still see a local visitor.

## 0. What you will produce

For each country code (`gb`, `au`, `tx`, `fr`, `id`, `ca`, `br`, `sg`, `ie`):

| Output | Typical size | Meaning |
| --- | --- | --- |
| `pages/{host}.html` | tens of GB | Rendered homepage HTML |
| `results-json/{host}.json` | hundreds of MB | Per-site detector flags |
| `{code}_prevalence.csv` | ~50–80 MB | One row per site, one column per provider |

A named AVP hit is `1` in any vendor-specific detector column, excluding the four generic heuristics (`CatchAll`, `CmpAgeVerif`, `Generic`, `Ep`). That is the headline prevalence population.

## 1. Hardware we used

| Setting | Value |
| --- | --- |
| VM | GCP `e2-standard-16` (16 vCPU, 64 GB RAM); Brazil and Singapore: `e2-highmem-8` (8 vCPU, 64 GB RAM) |
| Disk | 250 GB balanced persistent disk |
| OS | Ubuntu 24.04 LTS |
| Crawl workers | 20 |
| Analysis workers | 16 |
| Page load timeout | 25 s + 2 s settle (`crawl/crawler/crawl.py`) |
| Browser | Google Chrome (stable channel at crawl time), incognito, xvfb 800×600 |
| Interaction | **None** — homepage GET only |
| Crawl dates | 9–25 July 2026; Ireland 14–16 November 2026; Brazil 11–12 December 2026, Singapore 11–13 December 2026 |

Measured wall time per region (from the timestamps of the control pages each worker fetches at its start and end; see `data/prevalence/`):

| Region | Workers | Wall time |
| --- | --- | --- |
| `gb` | 20 | 12 h |
| `au` | 20 | 19 h |
| `ca` | 20 | 17 h |
| `fr` | 20 | 10 h |
| `id` | 20 | 11 h |
| `tx` | 15 | 37–39 h |
| `br` | 20 | 23 h |
| `sg` | 20 | 31 h |
| `ie` | 15 | 42 h |

`launch.sh` writes the Chrome, Python and Selenium versions and the shuffle seed of a run to `logs/versions.txt`. Budget a GCS bucket for durability; the monitor script rsyncs HTML every ~15 minutes and can auto-stop the VM when workers exit.

## 2. Domain list (CrUX top 100K)

The crawler expects a CSV with header `origin,rank` and full `https://` URLs:

```csv
origin,rank
https://www.example.com,1000
https://docs.google.com,1000
```

CrUX rank bands are coarse (1K / 5K / 10K / 50K / 100K). Many sites share rank `1000`.

**The lists used in the paper are in the repository:** [`data/crux/`](../data/crux/) holds one list per region, `{code}-top100k.csv.gz`. Each is the first 100,000 rows of a CrUX snapshot as published by the [crux-top-lists](https://github.com/zakird/crux-top-lists) project. A snapshot is named after the month of Chrome UX Report data it holds, not the month of the crawl:

| Region | CrUX list | Snapshot | Crawled |
| --- | --- | --- | --- |
| `gb`, `au`, `fr`, `ca`, `id` | country list of the region | `202605` | July 2026 |
| `br`, `sg` | country list of the region | `202605` | December 2026 |
| `ie` | Ireland country list | `202610` | November 2026 |
| `tx` | global (all-country) list, not a US list | `202604` | July 2026 |

Brazil and Singapore were crawled in December with the same `202605` lists as the July regions. [`crawl/lists/build_lists.sh`](../crawl/lists/build_lists.sh) rebuilds all nine lists from these snapshots and checks that each is identical to the shipped copy.

```bash
gunzip -c data/crux/gb-top100k.csv.gz > crawl/lists/gb-top100k.csv
```

A three-row smoke-test file is in [`crawl/lists/example-domains.csv`](../crawl/lists/example-domains.csv).

## 3. Local crawl (small lists only)

Linux (or WSL) with Chrome + Xvfb:

```bash
sudo apt-get update
sudo apt-get install -y xvfb google-chrome-stable   # or install Chrome from Google's .deb

cd crawl/crawler
uv sync

mkdir -p ../../pages ../../logs
head -c 16 /dev/urandom | xxd -p | tr -d '\n' > ../../seed.txt

uv run python main.py ../lists/example-domains.csv \
  -n 1 -w 0 \
  --seed-file ../../seed.txt \
  --container-output-dir ../../pages \
  --num-targets 3
```

`main.py` flags:

| Flag | Meaning |
| --- | --- |
| `-n / --num-workers` | Total worker count (must match how you shard) |
| `-w / --worker` | This worker’s index, `0 … n-1` |
| `--seed-file` | Shared hex seed so every worker shuffles the CSV the **same** way, then takes every *n*-th row |
| `--num-targets` | How many rows to consider from the shuffled list (100000 for a full run) |
| `--container-output-dir` | Directory for `{host}.html` |
| `--proxy` | Optional local SOCKS5 port (`127.0.0.1:PORT`); not used in the paper's crawl |
| `--no-xvfb` | Headless Chrome without Xvfb, for smoke tests on machines without a virtual display. The measurement used headed Chrome on Xvfb, and some sites serve headless browsers differently |

Already-downloaded hosts are skipped. Empty or timed-out visits print `bailing on …` and move on. Each worker also fetches two control pages (`_{worker}_{time}_cf-av_control.html`, `_{worker}_{time}_nocf-av_control.html`) at its start and end; they appear in the CSV with names starting with `_` and are counted in the corpus sizes of Table 2.

**macOS / Windows.** Xvfb is Linux-only. Use the Docker image ([§7](#7-docker)), WSL, or `--no-xvfb` for a smoke test. The analysis steps run on any platform.

## 4. Full GCP crawl

### 4.1 Create project, VM, and bucket

Replace placeholders. Zones should match the jurisdiction so CDN/geo-fences see a local IP.

```bash
export PROJECT=your-gcp-project
export ZONE=europe-west2-a          # example: London for GB
export REGION=europe-west2
export VM=av-crawl-gb
export BUCKET=gs://your-bucket-gb
export COUNTRY_CODE=gb

gcloud config set project "$PROJECT"

gcloud storage buckets create "$BUCKET" --location="$REGION"

gcloud compute instances create "$VM" \
  --zone="$ZONE" \
  --machine-type=e2-standard-16 \
  --image-family=ubuntu-2404-lts-amd64 --image-project=ubuntu-os-cloud \
  --boot-disk-size=250GB --boot-disk-type=pd-balanced \
  --scopes=cloud-platform
```

A copy-paste helper is [`crawl/deploy/provision.sh`](../crawl/deploy/provision.sh).

### 4.2 Copy code and the domain CSV onto the VM

From your laptop, in this repository:

```bash
gcloud compute ssh "crawl@$VM" --zone="$ZONE" \
  --command="rm -rf crawler deploy analysis/prevalence && mkdir -p analysis pages logs"

# Copy the directories into the home directory itself: scp --recurse into an
# existing ~/crawler would create ~/crawler/crawler.
gcloud compute scp --recurse crawl/crawler crawl/deploy "crawl@$VM:~/" --zone="$ZONE"
gcloud compute scp --recurse analysis/prevalence "crawl@$VM:analysis/" --zone="$ZONE"
gcloud compute scp analysis/pyproject.toml analysis/uv.lock analysis/.python-version "crawl@$VM:analysis/" --zone="$ZONE"

gunzip -c "data/crux/${COUNTRY_CODE}-top100k.csv.gz" > "crawl/lists/${COUNTRY_CODE}-top100k.csv"
gcloud compute scp "crawl/lists/${COUNTRY_CODE}-top100k.csv" "crawl@$VM:${COUNTRY_CODE}-top100k.csv" --zone="$ZONE"
gcloud compute ssh "crawl@$VM" --zone="$ZONE" --command="rm -rf crawler/.venv; chmod +x deploy/*.sh"
```

The VM now has `~/crawler`, `~/deploy`, `~/analysis/` (with `prevalence/`, `pyproject.toml`, `uv.lock`, `.python-version`) and the domain list. [`provision.sh`](../crawl/deploy/provision.sh) runs the same steps.

### 4.3 Install Chrome, uv, Python deps

```bash
bash ~/deploy/setup.sh
```

This installs Chrome, Xvfb, tmux, `uv`, and runs `uv sync` in `~/crawler`.

### 4.4 Start the crawl

```bash
export COUNTRY_CODE=gb
export GCS_BUCKET=gs://your-bucket-gb
bash ~/deploy/start-crawl.sh
```

What that does:

1. `launch.sh` — warmup Chrome, then 20 `main.py` workers sharing one seed, `--num-targets 100000`.
2. `monitor.sh` — every 60s prints `workers_alive` and page count; every 15 loops rsyncs `~/pages` to `$GCS_BUCKET/pages/`. When all workers exit and page count ≥ `MIN_PAGES_BEFORE_STOP` (default 50,000), uploads logs and **stops the VM**.

Watch progress:

```bash
tail -f ~/monitor.log
tail -f ~/logs/worker-0.log
ls ~/pages | wc -l
```

Resume after a crash: HTML already on disk is skipped. Re-run `start-crawl.sh` (it kills leftover `main.py` processes first). If the VM auto-stopped, start it and run `start-crawl.sh` again; GCS already has a partial mirror.

### 4.5 Run detectors on the VM

After the crawl (or on a copy of `pages/`):

```bash
export COUNTRY_CODE=gb
export GCS_BUCKET=gs://your-bucket-gb
export PAGES=$HOME/pages
export CSV_OUT=$HOME/gb_prevalence.csv
bash ~/deploy/analyze.sh
```

This starts 16 workers of `python -m prevalence.main`, waits until they exit, combines JSON → CSV, prints a provider histogram, and uploads to GCS.

If analysis dies mid-way, `resume-analysis.sh` continues (JSON files already written are left in place; `main.py` overwrites per file).

## 5. Interpreting `{code}_prevalence.csv`

Important columns:

| Column | Meaning |
| --- | --- |
| `name` | Hostname as crawled |
| `is_empty` | Zero-byte download |
| `parse_error` | Page could not be analysed (BeautifulSoup failed, or a detector crash or time-out in `resume-analysis.sh`) |
| `cloudflare` | Cloudflare challenge/error page |
| `rta` | RTA-5042 meta tag (self-labelled adult) |
| `meta_info` | JSON of which detector checks fired, e.g. `{"Vendor": ["subdomains"]}` |
| Provider columns | `1` if that vendor’s detector fired |

Headline **named AVP** count:

```python
import pandas as pd
df = pd.read_csv("gb_prevalence.csv")
meta = {"Unnamed: 0", "name", "is_empty", "parse_error", "cloudflare", "rta", "meta_info"}
generic = {"CatchAll", "CmpAgeVerif", "Generic", "Ep"}
providers = [c for c in df.columns if c not in meta and c not in generic]
named = df[providers].fillna(0).astype(int).max(axis=1) == 1
print(int(named.sum()), "named AVP sites")
```

`meta_info` tells you *why* a vendor was flagged. A hit on `subdomains` alone (vendor domain string anywhere in HTML) can be a CSP allowlist, not a live SDK.

## 6. Limits

These follow from homepage-only crawling:

- Age gates behind login, payment, or interior pages are invisible.
- Server-side / “headless” age checks leave no client-side script.
- Some vendors also sell KYC; a detector hit is not always an *age* gate.
- Broad domain-string checks (`subdomains`) overcount CSP and documentation links.
- Bot-blocking (Cloudflare) depresses prevalence slightly.

Treat every prevalence number as a **lower bound**.

## 7. Docker

The evaluation image in the repository root ([`Dockerfile`](../Dockerfile)) holds the crawler, the detectors and all their dependencies, and is what the README's evaluation uses for every experiment. The crawler-only image below is smaller and runs `main.py` directly.

[`crawl/crawler/Dockerfile`](../crawl/crawler/Dockerfile) builds Ubuntu 24.04 + Google Chrome + Xvfb + uv, so the crawler runs the same way as on the VMs from any host with Docker. Google Chrome for Linux is published for x86-64 only; on ARM64 hosts `--platform linux/amd64` runs the image under emulation, which is slower.

```bash
cd crawl/crawler
docker build --platform linux/amd64 -t av-crawler .
mkdir -p pages && printf 'deadbeefdeadbeefdeadbeefdeadbeef\n' > pages/seed.txt
docker run --platform linux/amd64 --rm --shm-size=2g -v "$PWD/pages:/data" -v "$PWD/../lists:/lists:ro" av-crawler \
  /lists/example-domains.csv -n 1 -w 0 --seed-file /data/seed.txt \
  --container-output-dir /data --num-targets 3
ls pages/   # example.com control pages plus one HTML file per crawled origin
```

The production crawl used bare VMs (`setup.sh`), not Docker, because 20 parallel Chrome instances are simpler on a dedicated 16-vCPU machine with a large disk.
