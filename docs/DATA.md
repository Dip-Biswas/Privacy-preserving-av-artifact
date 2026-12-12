# Released data

Everything under [`data/`](../data/) is the data behind the paper's prevalence results (Sections 5.1, 5.2, 6.2, Figure 2). [`data/SHA256SUMS`](../data/SHA256SUMS) lists a checksum for every file:

```bash
cd data && sha256sum -c SHA256SUMS                                   # Linux
cd analysis && uv run python -m prevalence.artifact_checks checksums  # any OS
```

## Crawl targets (`data/crux/`)

| File | Content |
| --- | --- |
Every list is `origin,rank` and holds the first 100,000 origins of a CrUX snapshot. A snapshot is named after the month of Chrome UX Report data it holds (`202605` is the data for May 2026); it is not the month of the crawl.

| File | CrUX list | Snapshot |
| --- | --- | --- |
| `{gb,au,fr,ca,id,br,sg}-top100k.csv.gz` | the region's country list | `202605` |
| `ie-top100k.csv.gz` | Ireland country list | `202610` |
| `tx-top100k.csv.gz` | global (all-country) list | `202604` |

Each region's results come from its own list: every crawled hostname in `{code}_prevalence.csv.gz` is in `{code}-top100k.csv.gz`. `prevalence.artifact_checks targets` checks this, and `scripts/reproduce_paper.*` runs that check. Brazil and Singapore were crawled in November 2026 from the same `202605` lists as the July regions; Ireland's crawl used the newer `202610` list. The Texas VM crawled the global list, not a US list, so its population differs from the other eight regions: 23,419 of its crawled hostnames are in the `202604` US top-100K list.

Source: Chrome UX Report (Google, CC BY 4.0) via the crux-top-lists project. [`crawl/lists/build_lists.sh`](../crawl/lists/build_lists.sh) rebuilds all nine lists from that source and checks them against the shipped copies.

## Per-site detector output (`data/prevalence/`)

`{gb,tx,fr,au,ca,id,br,sg,ie}_prevalence.csv.gz`: one row per crawled homepage, written by `prevalence.combine`. These are the files the paper's tables are computed from.

| Column | Meaning |
| --- | --- |
| (unnamed first column) | Row index from `combine.py` |
| `name` | Hostname as crawled. Names starting with `_` are the crawler's control pages (two per worker at start and end); `_warmup` is the setup check of `launch.sh`. They are part of the corpus counts of Table 2 (60–140 per region). Both control URLs are `https://example.com`; the `cf` / `nocf` part of the file name is inherited from the *Papers, Please* crawler. `prevalence.summarize` leaves them out, so its page count is slightly lower than Table 2's corpus (UK: 98,149 against 98,270). |
| `is_empty` | 1 if the saved HTML was empty |
| `parse_error` | 1 if the page could not be analysed: BeautifulSoup failed, or (pages finished by `crawl/deploy/resume-analysis.sh`) the detectors crashed or exceeded the per-page time limit |
| `cloudflare` | 1 for a Cloudflare challenge / error page (detectors not run) |
| `rta` | 1 if the page carries a self-declared adult label: a `RATING` meta tag with `RTA-5042-1996-1400-1577-RTA` or `mature`, or a PICS label |
| `meta_info` | JSON: for every detector that fired, the names of its checks that matched |
| one column per detector | 1 if any check of that detector matched |

Named-AVP sites are rows with a 1 in any provider column. The columns `CatchAll`, `CmpAgeVerif`, `Generic` and `Ep` are generic age-gate heuristics; together with the provider columns they make up "any AV signal" in Table 2.

The UK, Texas, France, Australia, Canada and Indonesia were crawled from 9 to 25 July 2026, Brazil on 8–9 November 2026, Singapore on 10–11 November 2026 and Ireland on 14–16 November 2026.

### Corpus and denominators

The counts of a region, as `prevalence.reproduce` writes them to `outputs/table2.csv`:

| Term | Definition |
| --- | --- |
| Target list | The hostnames of `data/crux/{code}-top100k.csv.gz` (just under 100,000 per region; some origins share a hostname) |
| Hostnames without a row | Target hostnames with no row in the CSV: the crawler saved no page for them (bot blocking, timeouts, unreachable hosts) |
| Corpus (Table 2) | Every row of `{code}_prevalence.csv.gz`, i.e. crawled pages plus control pages, including failed pages |
| Control pages | Rows whose `name` starts with `_` (see above) |
| Failed pages | Non-control rows with `is_empty`, `parse_error` or `cloudflare` set; the detectors found nothing on them |
| Valid pages | Corpus minus control pages minus failed pages |

Every prevalence percentage in Tables 2 and 3 and Section 6.2 uses the corpus as denominator. No control or failed page carries an AV signal, so the numerators are the same over valid pages, and only the denominator changes. The table gives, for every region, the breakdown of the corpus and both prevalence values (corpus / valid pages); `table2.csv` holds the same numbers.

| Region | Corpus | Control pages | Failed pages | Valid pages | Any AV signal | Named AVP |
| --- | --- | --- | --- | --- | --- | --- |
| UK | 98,270 | 121 | 394 (0.4%) | 97,755 | 1.47% / 1.48% | 0.62% / 0.62% |
| Texas | 93,276 | 60 | 3,061 (3.3%) | 90,155 | 1.03% / 1.07% | 0.65% / 0.67% |
| France | 97,548 | 81 | 371 (0.4%) | 97,096 | 1.08% / 1.08% | 0.52% / 0.52% |
| Australia | 96,572 | 121 | 422 (0.4%) | 96,029 | 1.38% / 1.38% | 0.42% / 0.42% |
| Canada | 96,203 | 81 | 483 (0.5%) | 95,639 | 1.10% / 1.11% | 0.23% / 0.23% |
| Indonesia | 90,164 | 81 | 311 (0.3%) | 89,772 | 0.26% / 0.27% | 0.09% / 0.09% |
| Brazil | 95,379 | 81 | 828 (0.9%) | 94,470 | 0.44% / 0.45% | 0.23% / 0.23% |
| Singapore | 83,649 | 81 | 833 (1.0%) | 82,735 | 0.65% / 0.66% | 0.23% / 0.23% |
| Ireland | 99,030 | 140 | 478 (0.5%) | 98,412 | 1.04% / 1.04% | 0.25% / 0.25% |

Failed pages are Cloudflare challenge pages, empty pages and parse errors; `table2.csv` gives the three counts per region.

## Flagged-page HTML (separate download)

The HTML of every page that any detector flagged is archived as `flagged-pages-{code}.tar.gz`, alongside the repository snapshot in the artifact's Zenodo record (see the [README](../README.md#zenodo-record)). Each archive holds `{code}/{host}.html` for the rows of `data/prevalence/{code}_prevalence.csv.gz` with at least one detector set, for the six regions crawled in July 2026; the flagged-page HTML of the Brazil, Singapore and Ireland crawls was not retained. `prevalence.verify_detectors` re-runs the detectors on these pages and compares the result with the released CSV row by row. [`tools/package_flagged_pages.py`](../tools/package_flagged_pages.py) builds the archives from a crawl's `pages/` directory.

The full crawl HTML (tens of GB per region) is not released.

## Not released

- Raw HAR / WebSocket captures from the network inspection (they contain session tokens and biometric images)
- Attack inputs, recordings and the per-trial bypass log (Tables 1, 4, 5)
