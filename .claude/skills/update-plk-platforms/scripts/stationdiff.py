"""Per-station multiset diff of PLK platform TSVs.

Usage: stationdiff.py <old.tsv> <new.tsv> <repo.tsv>
Prints each station whose rows differ between old and new, with the repo rows,
and marks values that match known PLK error patterns.
"""
import csv
import re
import sys
from collections import Counter, OrderedDict

# Known PLK error patterns (see SKILL.md). Valid suffixes such as 1b, 1F, TGE do not match.
SUSPECT = [
    (re.compile(r"^$"), "empty"),
    (re.compile(r"^\d+[xz]$"), "x/z suffix"),
    (re.compile(r"\.$"), "trailing dot"),
    (re.compile(r"[()]"), "parentheses/note"),
    (re.compile(r"^0\d"), "leading zero"),
    (re.compile(r"\s"), "whitespace"),
    (re.compile(r"^\d+N$"), "N suffix"),
]


def load(p):
    d = OrderedDict()
    with open(p, newline="") as f:
        r = csv.reader(f, delimiter="\t")
        next(r)
        for row in r:
            d.setdefault(row[0], []).append(tuple(row[1:3]))
    return d


def suspects(rows):
    out = []
    for plat, track in rows:
        for rx, why in SUSPECT:
            for kind, v in (("platform", plat), ("track", track)):
                if rx.search(v):
                    out.append(f"{kind} {v!r}: {why}")
    dup = [k for k, c in Counter(rows).items() if c > 1]
    out += [f"duplicate row {k}" for k in dup]
    return out


old, new, repo = (load(p) for p in sys.argv[1:4])
names = list(OrderedDict.fromkeys(list(old) + list(new)))
count = 0
for n in names:
    o, nw = old.get(n, []), new.get(n, [])
    if Counter(o) == Counter(nw):
        continue
    count += 1
    rp = repo.get(n, [])
    if Counter(rp) == Counter(nw):
        state = "(repo==new)"
    elif Counter(rp) == Counter(o):
        state = "(repo==old)"
    else:
        state = "(REPO DIFFERS FROM OLD AND NEW)"
    print(f"### {n!r}")
    print("  old :", o)
    print("  new :", nw)
    print("  repo:", rp, state)
    for s in suspects(nw):
        print("  SUSPECT:", s)
print(f"\n{count} stations changed")
