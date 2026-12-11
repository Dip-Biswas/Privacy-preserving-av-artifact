# Released data

Everything under [`data/`](../data/) is the data behind the paper's prevalence results (Sections 5.1, 5.2, 6.2, Figure 2). [`data/SHA256SUMS`](../data/SHA256SUMS) lists a checksum for every file:

```bash
cd data && sha256sum -c SHA256SUMS                                   # Linux
cd analysis && uv run python -m prevalence.artifact_checks checksums  # any OS
```

## Crawl targets (`data/crux/`)

| File | Content |
| --- | --- |
| `{gb,au,fr,ca,id,br,sg}-top100k.csv.gz` | `origin,rank`: the first 100,000 origins of the per-country CrUX snapshot `202605`. |
| `ie-top100k.csv.gz` | `origin,rank`: the first 100,000 origins of the Ireland CrUX snapshot `202610`, the list the Ireland crawl used. |
| `tx-top100k.csv.gz` | `origin,rank`: the list crawled from the Texas VM, 100,000 origins. It is the global (all-country) CrUX top-100K list, not a US list. |

Each region's results come from its own list: every crawled hostname in `{code}_prevalence.csv.gz` is in `{code}-top100k.csv.gz`. `prevalence.artifact_checks targets` checks this, and `scripts/reproduce_paper.*` runs that check. Because Texas used the global list, its population differs from the other eight regions: 23,879 of its hostnames are in the `202605` US country list.

Source: Chrome UX Report (Google, CC BY 4.0) via the crux-top-lists project. [`crawl/lists/build_lists.sh`](../crawl/lists/build_lists.sh) rebuilds the eight country lists and checks them against the shipped copies. The Texas list is shipped as it was crawled.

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

Every prevalence percentage in Tables 2 and 3 and Section 6.2 uses the corpus as denominator. No control or failed page carries an AV signal, so the numerators are the same over valid pages. `table2.csv` also gives both percentages over valid pages only. Over valid pages the rounded values change in six regions: Texas 1.03% → 1.07% (any signal) and 0.65% → 0.67% (named AVP), UK 1.47% → 1.48%, Canada 1.10% → 1.11%, Indonesia 0.26% → 0.27%, Brazil 0.44% → 0.45%, Singapore 0.65% → 0.66% (any signal). Failed pages are 0.3–0.5% of the corpus in six regions, 0.9% in Brazil, 1.0% in Singapore (mostly Cloudflare pages in both) and 3.3% in Texas (1,863 Cloudflare, 1,160 empty, 38 parse errors).

## Flagged-page HTML (separate download)

The HTML of every page that any detector flagged is archived as `flagged-pages-{code}.tar.gz`, alongside the repository snapshot in the artifact's Zenodo record (see the artifact appendix). Each archive holds `{code}/{host}.html` for the rows of `data/prevalence/{code}_prevalence.csv.gz` with at least one detector set, for the six regions crawled in July 2026; the flagged-page HTML of the Brazil, Singapore and Ireland crawls was not retained. `prevalence.verify_detectors` re-runs the detectors on these pages and compares the result with the released CSV row by row. [`tools/package_flagged_pages.py`](../tools/package_flagged_pages.py) builds the archives from a crawl's `pages/` directory.

The full crawl HTML (tens of GB per region) is not released.

## Not released

- Raw HAR / WebSocket captures from the network inspection (they contain session tokens and biometric images)
- Attack inputs, recordings and the per-trial bypass log (Tables 1, 4, 5)
