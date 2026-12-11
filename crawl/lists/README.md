# CrUX domain lists

The crawler reads a CSV with header `origin,rank` and full `https://` origins.

- The nine lists used in the paper (100,000 origins each) are in [`data/crux/`](../../data/crux/) as `{code}-top100k.csv.gz`. The `tx` list, crawled from the Texas VM, is the global (all-country) CrUX top-100K list; the other eight are country lists. Unpack one into this folder before a crawl:

  ```bash
  gunzip -c data/crux/gb-top100k.csv.gz > crawl/lists/gb-top100k.csv
  ```

- [`build_lists.sh`](build_lists.sh) rebuilds the eight country lists from the public CrUX snapshots (via the crux-top-lists project: `202605`, and `202610` for Ireland) and checks that the result is identical to the shipped copies. The Texas list is shipped as crawled.
- [`example-domains.csv`](example-domains.csv) is a three-row list for smoke tests.

Unpacked `*-top100k.csv` files are gitignored.

CrUX data: Chrome UX Report, Google, licensed under CC BY 4.0.
