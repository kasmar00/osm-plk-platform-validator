"""Extract PLK annex 2.18 xlsx to TSV.

Usage: extract.py <in.xlsx> <out-data.tsv> <out-changes.tsv>
"""
import csv
import sys

import openpyxl


def norm(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


src, data_out, changes_out = sys.argv[1:4]
wb = openpyxl.load_workbook(src, read_only=True)

opis = next((n for n in wb.sheetnames if "opis" in n), None)
if opis:
    for r in wb[opis].iter_rows(min_row=1, max_row=2, values_only=True):
        print("opis:", " | ".join(norm(x) for x in r if x is not None))

ws = wb["Załącznik 2.18 dane"]
with open(data_out, "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["Name", "Platform No.", "Track No."])
    n = 0
    for i, r in enumerate(ws.iter_rows(values_only=True)):
        if i < 7 or all(x is None for x in r[:5]):
            continue
        w.writerow([norm(r[0]), norm(r[3]), norm(r[4])])
        n += 1
print(f"data rows: {n}")

ws = wb["Załącznik 2.18 wykaz zmian"]
with open(changes_out, "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    for i, r in enumerate(ws.iter_rows(values_only=True)):
        if i < 12:
            continue
        w.writerow([norm(x) for x in r[:10]])
