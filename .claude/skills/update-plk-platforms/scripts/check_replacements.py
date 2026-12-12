"""Check replacement_platforms.py keys against the TSV.

Usage: check_replacements.py <platforms-plk.tsv> <replacement_platforms.py>
Reports keys that match no TSV row, and replacements whose value PLK now publishes.
"""
import ast
import csv
import sys

with open(sys.argv[1], newline="") as f:
    r = csv.reader(f, delimiter="\t")
    next(r)
    rows = {tuple(x[:3]) for x in r}

with open(sys.argv[2]) as f:
    tree = ast.parse(f.read())
repl = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and any(
        getattr(t, "id", None) == "replacement_platforms" for t in node.targets
    ):
        repl = ast.literal_eval(node.value)
assert repl is not None, "replacement_platforms not found"

ok = True
for key, (plat, track) in repl.items():
    name = key[0]
    if key not in rows:
        ok = False
        print("NO TSV ROW (update or remove key):", key)
    if (name, plat, track) in rows and (name, plat, track) != key:
        ok = False
        print("PLK NOW HAS REPLACED VALUE (remove?):", key, "->", (plat, track))
print("all replacement keys OK" if ok else "check the lines above")
