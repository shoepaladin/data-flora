"""Step 3. Rank animals by the median month, so one news spike does not decide the order.
Kept: species, subspecies, tame forms. A genus is kept only if no species inside it is viewed more (giraffe, most dinosaurs).
Also kept for step 5 to judge: hybrids, breeds and everyday names that Wikidata gives an unusual rank.
Broader groups such as Penguin or Shark are not animals to pick; they appear as branches of the tree.
Output: data/shortlist.json.gz (11,500 rows, more than needed because some fail in step 5)"""
import collections, statistics, urllib.parse
from common import *
SPARE = 11500; SPECIES, SUBSPECIES, GENUS = "Q7432", "Q68947", "Q34740"
# Ranks Wikidata uses for hybrids, breeds, species complexes and subgenera, or leaves blank or unknown for an everyday name (jackal).
# Step 5 then asks Wikipedia's fact box whether, and where, each one belongs.
ODD = {"Q1306176", "Q279749", "Q123575881", "Q3238261", "Q7574964", "Q767728"}
def odd(x): return x["rank"] in ODD or not x["rank"].startswith("Q") and (x["rank"] or not x["sci"])
R = load(DATA / "candidates.json.gz"); T = {q: urllib.parse.unquote(r["a"]).replace(" ", "_") for q, r in R.items()}; want = set(T.values())
import importlib; TAME = set(importlib.import_module("1_collect").TAME)
months = []
for f in sorted((WORK / "views").glob("*.tsv")):
    d = {}
    for l in open(f, encoding="utf-8", errors="replace"):
        t, _, n = l.rstrip("\n").rpartition("\t")
        if t in want: d[t] = int(n)
    months.append(d)
assert months, "run step 2 first"
rows = [dict(q=q, article=T[q].replace("_", " "), sci=r["n"], rank=r["r"], pic=r["i"], months=[m.get(T[q], 0) for m in months], views=round(statistics.median(m.get(T[q], 0) for m in months))) for q, r in R.items()]
top = collections.defaultdict(int)
for x in rows:
    if x["rank"] == SPECIES and x["sci"]: g = x["sci"].split()[0]; top[g] = max(top[g], x["views"])
keep = [x for x in rows if x["rank"] in (SPECIES, SUBSPECIES) or T[x["q"]] in TAME or odd(x) or (x["rank"] == GENUS and x["sci"] and x["views"] >= top[x["sci"].split()[0]])]
keep.sort(key=lambda x: (-x["views"], x["article"])); save(DATA / "shortlist.json.gz", keep[:SPARE])
print(len(rows), "candidates,", len(keep), "eligible; views at 1,000 / 10,000:", keep[999]["views"], keep[9999]["views"])
