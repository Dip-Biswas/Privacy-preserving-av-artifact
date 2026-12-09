"""Detectors stay fast on pages with multi-megabyte attribute values.

Some crawled homepages inline images as data: URIs of tens of megabytes
(e.g. <img src="data:image/png;base64,...">). Attribute regexes of the form
`.+X.+` backtrack quadratically on such values; the detectors use the
equivalent `[^\\n]X[^\\n]` form instead.
"""

import random
import re
import time

from bs4 import BeautifulSoup

from prevalence.avp.agechecked import AgeChecked
from prevalence.avp.agego import AgeGo
from prevalence.avp.ageverif import AgeVerif
from prevalence.avp.id_me import IdMe

PAIRS = [
    (r".+\.ageverif\.com.+", r"[^\n]\.ageverif\.com[^\n]"),
    (r".+\.(verifico\.io|agechecked\.com).+", r"[^\n]\.(verifico\.io|agechecked\.com)[^\n]"),
    (r".+?\.agego\.com.+?", r"[^\n]\.agego\.com[^\n]"),
    (r".*groups\.id\.me/", r"groups\.id\.me/"),
]


def test_rewritten_patterns_match_the_originals():
    rng = random.Random(0)
    pieces = ["a", "/", "\n", ".", "ageverif.com", ".ageverif.com", ".verifico.io",
              ".agechecked.com", ".agego.com", "groups.id.me/", "GROUPS.ID.ME/", "x"]
    for old, new in PAIRS:
        for flags in (0, re.I):
            o, n = re.compile(old, flags), re.compile(new, flags)
            for _ in range(3000):
                s = "".join(rng.choice(pieces) for _ in range(rng.randint(0, 8)))
                assert bool(o.search(s)) == bool(n.search(s)), (old, s)


def test_huge_data_uri_is_fast():
    blob = "data:image/png;base64," + "A" * 5_000_000
    html = (f'<html><head><script src="{blob}"></script><link href="{blob}">'
            f'</head><body><img src="{blob}"><a href="{blob}">x</a></body></html>')
    soup = BeautifulSoup(html, "lxml")
    start = time.perf_counter()
    for det in (AgeVerif, AgeChecked, AgeGo, IdMe):
        det.run_checks(html, soup)
    assert time.perf_counter() - start < 10
