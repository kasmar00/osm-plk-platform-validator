"""Apply old->new PLK xlsx differences to the repo TSV, per station, with exceptions.

Usage: apply.py <old.tsv> <new.tsv> <repo.tsv> [exceptions.json]

exceptions.json:
  keep_repo: [name, ...]                 do not change these stations
  override:  {name: [[platform, track], ...]}   use these rows instead of PLK's
  renames:   {old_name: new_name}        rename in place (old name gone from new xlsx)
  allow_empty_track: [name, ...]         accept empty track cells here (tracks not known yet)
"""
import csv
import json
import sys
from collections import Counter, OrderedDict


def load(p):
    d = OrderedDict()
    with open(p, newline="") as f:
        r = csv.reader(f, delimiter="\t")
        next(r)
        for row in r:
            d.setdefault(row[0], []).append(tuple(row[1:3]))
    return d


old, new = load(sys.argv[1]), load(sys.argv[2])
repo_path = sys.argv[3]
exc = {}
if len(sys.argv) > 4:
    with open(sys.argv[4]) as f:
        exc = json.load(f)
KEEP_REPO = set(exc.get("keep_repo", []))
OVERRIDE = {k: [tuple(r) for r in v] for k, v in exc.get("override", {}).items()}
RENAMES = exc.get("renames", {})
ALLOW_EMPTY = set(exc.get("allow_empty_track", []))

with open(repo_path, newline="") as f:
    lines = [l.rstrip("\n").split("\t") for l in f]
header, rows = lines[0], lines[1:]

changed = {}
for n in OrderedDict.fromkeys(list(old) + list(new)):
    o, nw = old.get(n, []), new.get(n, [])
    if n in OVERRIDE:
        changed[n] = OVERRIDE[n]
        continue
    if Counter(o) == Counter(nw):
        continue
    if not nw and n not in RENAMES:
        print("SKIP station missing from new xlsx:", n)
        continue
    if n in KEEP_REPO:
        print("KEEP repo:", n)
        continue
    changed[n] = nw

out = []
seen = set()
i = 0
while i < len(rows):
    n = rows[i][0]
    j = i
    while j < len(rows) and rows[j][0] == n:
        j += 1
    block = rows[i:j]
    if n in RENAMES:
        nn = RENAMES[n]
        out += [[nn, *r] for r in changed[nn]]
        seen.add(nn)
        print("RENAME:", n, "->", nn)
    elif n in changed:
        if Counter(tuple(r[1:]) for r in block) == Counter(changed[n]):
            out += block  # repo already matches: keep repo order
        else:
            out += [[n, *r] for r in changed[n]]
            print("UPDATE:", n)
    else:
        out += block
    seen.add(n)
    i = j

# Insert brand-new stations after their predecessor in new xlsx order.
new_names = list(new)
for n, rs in changed.items():
    if n in seen or n in RENAMES:
        continue
    idx = new_names.index(n)
    prev = next(p for p in reversed(new_names[:idx]) if any(r[0] == p for r in out))
    pos = max(k for k, r in enumerate(out) if r[0] == prev) + 1
    out[pos:pos] = [[n, *r] for r in rs]
    print("NEW station:", n, "after", prev)

for r in out:
    assert len(r) == 3 and r[1] and (r[2] or r[0] in ALLOW_EMPTY), f"row without platform or track: {r}"

with open(repo_path, "w", newline="") as f:
    for r in [header] + out:
        f.write("\t".join(r) + "\n")
print(f"wrote {len(out)} rows to {repo_path}")
