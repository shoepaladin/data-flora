"""Step 5. Wikipedia's classification, followed as it is, for the 10,000 most viewed animals.
Each article's fact box names its first classification page; every page names its parent, up to Animalia. Nothing is moved or corrected.
Outputs: docs/data.json (what the page loads), data/animals-10000.csv (for people), data/left-out.csv, data/check-these.csv"""
import csv, re, json, collections, sys, urllib.parse, hashlib
from common import *
SIZE = 10000; ROOT_GROUP = "Animalia"
MAIN = {"regnum": "kingdom", "phylum": "phylum", "classis": "class", "ordo": "order", "familia": "family", "genus": "genus", "species": "species"}
S, T, B, C = (load(DATA / (n + ".json.gz")) for n in ("shortlist", "taxonomy", "boxes", "candidates"))
NOTES = json.load(open(DATA / "group-notes.json", encoding="utf-8"))   # wording only: plural name and a one-line description
CHOSEN = json.load(open(DATA / "chosen-pictures.json", encoding="utf-8"))   # pictures already saved for some animals and groups
INTRO = json.load(open(DATA / "intros.json", encoding="utf-8")) if (DATA / "intros.json").exists() else {}
def page(q):
    """'X/skip' and similar are shortcut copies of X: use X itself when it exists, so that every group has one parent."""
    q = q.strip().replace("_", " ")
    if q not in T: q = next((x for x in (q[:1].upper() + q[1:], q[:1].lower() + q[1:]) if x in T), q)
    b = q.split("/")[0].strip()
    if q.startswith("Incertae sedis"): return q
    return b if T.get(b) else q
def lineage(start):
    out, n, seen = [], start, set()
    while n:
        n = page(n)
        if n in seen: return out, "loop at " + n
        seen.add(n); t = T.get(n)
        if not t: return out, "no classification page for " + n
        if "to" in t: n = t["to"]; continue
        if "same" in t: t = {**(T.get(page(t["same"])) or {}), **{k: v for k, v in t.items() if k != "same"}}
        if not n.startswith("Incertae sedis"): out.append((n, t.get("rank", ""), t.get("link", "")))
        if n == ROOT_GROUP: return out, None
        n = t.get("parent")
    return out, "ends at " + (out[-1][0] if out else "nothing")
clean = lambda n: re.sub(r"\s*\([^)]*\)|/.*", "", n)
def first(b):
    """The first classification page, in the order Wikipedia's own fact boxes use, and the scientific name."""
    k = b.get("box", "") ; g, sp, sub, tx, pa = (b.get(x) for x in ("genus", "species", "subspecies", "taxon", "parent"))
    if "species" in k or k == "population taxobox":
        sci = " ".join(x for x in ((clean(g), sp, sub) if g else (tx,)) if x)
        tries = [pa, g] + ([re.sub(r"^(\S+(?: \([^)]*\))?).*", r"\1", tx), tx.split()[0]] if tx else [])
    else:
        sci = clean(tx or g or ""); tries = [tx, g, pa]
    for q in tries:
        if q and T.get(page(q)): return page(q), sci
    return None, sci
rows, left, used = [], [], set()
for x in S:
    if len(rows) == SIZE: break
    b = B.get(x["article"]); why = None
    if b is None: why = "article not in the snapshot"
    elif "to" in b: why = "now redirects to " + b["to"]
    elif not b.get("box"): why = "article has no fact box, so Wikipedia names no place"
    elif b["box"].startswith("infobox"): why = "about a breed, one fossil or a legend; its fact box names no place in the tree (%s)" % b["box"]
    else:
        s, sci = first(b)
        everyday = b["box"].startswith("paraphyletic") and clean(b.get("taxon") or "") != clean(x["article"]) or x["rank"] == "Q3238261" or bool(b.get("taxon")) and "species" not in b["box"] and s is not None and T.get(s, {}).get("rank") == "subgenus"
        hybrid = b["box"] == "hybridbox"; level = T.get(s, {}).get("rank", "") if s else ""
        if not s: why = "no classification page found"
        elif b.get("taxon") and "species" not in b["box"] and level not in ("genus", "subgenus", "species") and x["rank"] not in ("Q7432", "Q68947", "Q34740"): why = "a broad group, so it is a branch of the tree and not an animal to pick"
        elif x["rank"] == "Q3238261" and any(s == n for r in rows for n, _, _ in r["L"]): why = "a species inside it is viewed more"
        else:
            L, bad = lineage(s)
            if bad: why = "lineage does not reach animals: " + bad
    if why: left.append((x["article"], x["views"], why)); continue
    if hybrid or (everyday and not b.get("taxon")): sci = ""
    elif everyday: sci = b["taxon"]
    elif not sci: sci = x["sci"] or ""
    rows.append(dict(x, sci=sci, L=L, hybrid=hybrid, everyday=everyday, members=b.get("members", []) if everyday else [], pop=b["box"] == "population taxobox", sub=b["box"] == "population taxobox" and " " in sci or "subspecies" in b["box"] and bool(b.get("subspecies") or len((sci or "").split()) > 2), low=b.get("lower", False),
                     out=b.get("extinct", False) or any(str(T.get(n, {}).get("extinct", "")).lower() in ("yes", "true", "†") for n, _, _ in L[:2]), pic=CHOSEN.get(x["article"]) or x["pic"] or b.get("image")))
N = {}
def add(n, p, r, l):
    if n in N and N[n]["p"] != p: sys.exit("two parents for %s: %s and %s" % (n, N[n]["p"], p))
    N[n] = {"p": p, "r": r, "l": l}
for r in rows:
    for i, (n, k, l) in enumerate(r["L"]): add(n, r["L"][i + 1][0] if i + 1 < len(r["L"]) else None, k, l)
# a subspecies sits inside its species, next to the species' own entry
inner = {" ".join(r["sci"].split()[:2]) for r in rows if r["sub"]}
for r in rows:
    k = " ".join(r["sci"].split()[:2]); r["at"] = r["L"][0][0]
    if k in inner and (r["sub"] or r["sci"] == k) and r["at"] != k:
        if k not in N: add(k, r["at"], "species", "")
        if N[k]["p"] == r["at"]: r["at"] = k
kids = collections.defaultdict(set)
for n, v in N.items(): kids[v["p"]].add(n)
for r in rows: kids[r["at"]].add("*" + r["article"])
# groups that never decide anything (one child, not a main rank) are left out of the page's data; order of nesting is unchanged
show = {n for n, v in N.items() if len(kids[n]) > 1 or v["r"] in MAIN or v["p"] is None or any(r["at"] == n for r in ())} | {r["at"] for r in rows}
def up(n):
    n = N[n]["p"]
    while n and n not in show: n = N[n]["p"]
    return n
target = lambda n: re.sub(r"#.*", "", (N[n]["l"] or n).split("|")[0]).strip().replace("_", " ")
links = collections.Counter(target(n) for n in N)
pics = {urllib.parse.unquote(c["a"]).replace("_", " "): urllib.parse.unquote(c["i"]).replace("_", " ") for c in C.values() if c["i"]}
order = []; todo = [ROOT_GROUP]; below = collections.defaultdict(list)
for n in show:
    if up(n): below[up(n)].append(n)
while todo: n = todo.pop(); order.append(n); todo += sorted(below[n], reverse=True)
at = {n: i for i, n in enumerate(order)}
RANKS = ["group"] + list(dict.fromkeys(MAIN.values())); nodes = []
def pic(f):
    """[first two hash letters Commons files are stored under, file name]"""
    if not f: return 0
    f = urllib.parse.unquote(f).replace(" ", "_"); f = f[:1].upper() + f[1:]; return hashlib.md5(f.encode()).hexdigest()[:2] + f
for n in order:
    t = target(n); plainname = re.sub(r"\s*\(.*\)$", "", t); own = links[t] == 1
    nt = NOTES.get(n, ["", ""]) ; meets = len(kids[n]) > 1
    row = [n, at.get(up(n), -1), RANKS.index(MAIN.get(N[n]["r"], "group")), plainname if own and plainname != clean(n) else 0, nt[0] or 0, nt[1] or INTRO.get(n, ["", ""])[1] or 0, (t if own or t == n else 0) if t != n else 1, pic(CHOSEN.get("group:" + n) or (pics.get(t) if own else 0)) if meets else 0]
    if N[n]["r"] == "species": row[6] = 0
    while row[-1] == 0: row.pop()
    nodes.append(row)
# groups with an article, ordered by how many pairs of animals meet there
size = collections.Counter()
for r in rows:
    n = r["at"]
    while n: size[n] += 1; n = N[n]["p"]
def pairs(n): v = [size[k] if k[0] != "*" else 1 for k in kids[n]]; return sum(v) ** 2 - sum(x * x for x in v)
json.dump([[n, target(n)] for n in sorted((n for n in N if len(kids[n]) > 1 and n not in NOTES and (links[target(n)] == 1 or target(n) == n)), key=pairs, reverse=True)], open(WORK / "meeting-points.json", "w", encoding="utf-8"), ensure_ascii=False)
short = collections.Counter(clean(r["article"]) for r in rows)
animals = [[clean(r["article"]) if short[clean(r["article"])] == 1 else r["article"], 0 if r["sci"] == clean(r["article"]) else r["sci"], at[r["at"]], r["low"] + 2 * r["out"] + 4 * r["sub"] + 8 * r["hybrid"] + 16 * r["everyday"] + 32 * r["pop"], pic(r["pic"])] + ([r["article"]] if short[clean(r["article"])] == 1 and clean(r["article"]) != r["article"] else []) for r in rows]
# which listed animals an everyday name covers: matched on article or scientific name, as written in the fact box
who = {}
for i, r in enumerate(rows):
    for k in (r["sci"], r["article"]): who.setdefault(k, i)
def inside(i, r):
    return sorted({who[m] for m in r["members"] if m in who} | {j for j, o in enumerate(rows) if not o["hybrid"] and any(n in r["members"] for n, _, _ in o["L"])} - {i})
covers = {i: [j for j in inside(i, r) if j != i] for i, r in enumerate(rows) if r["everyday"] and not r["article"].startswith("Domestic")}
cached = json.load(open(DOCS / "sheets/index.json")) if (DOCS / "sheets/index.json").exists() else {}
d = {"snapshot": "1 December 2026", "ranks": RANKS, "nodes": nodes, "animals": animals, "covers": covers, "cached": cached}
json.dump(d, open(DOCS / "data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
col = ["kingdom", "phylum", "class", "order", "family", "genus"]; inv = {v: k for k, v in MAIN.items()}
with open(DATA / "animals-10000.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["position", "animal", "scientific name", "median monthly views", "extinct"] + col + ["full lineage", "article", "picture", "kind"])
    for i, r in enumerate(rows, 1):
        w.writerow([i, animals[i - 1][0], r["sci"], r["views"], "yes" if r["out"] else ""] + [next((n for n, k, _ in r["L"] if k == inv[c]), "") for c in col] + [" > ".join(n for n, _, _ in reversed(r["L"])),
                    "https://en.wikipedia.org/wiki/" + r["article"].replace(" ", "_"), "https://commons.wikimedia.org/wiki/File:" + pic(r["pic"])[2:] if r["pic"] else "", "hybrid" if r["hybrid"] else "everyday name" if r["everyday"] else "population" if r["pop"] else "subspecies" if r["sub"] else "species" if " " in r["sci"] else "genus"])
with open(DATA / "left-out.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([("animal", "median monthly views", "why")] + left)
# A check on our own matching, never a reason to change Wikipedia: does Wikidata's name for the article agree with the lineage's genus?
flags = []
for r in rows:
    g = next((clean(n) for n, k, _ in r["L"] if k == "genus"), None); wd = (C[r["q"]]["n"] or "").split()
    if g and wd and wd[0] != g: flags.append((r["article"], r["sci"], C[r["q"]]["n"], next((n for n, k, _ in r["L"] if k == "classis"), ""), next((n for n, k, _ in r["L"] if k == "familia"), "")))
with open(DATA / "check-these.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([("animal", "Wikipedia name", "Wikidata name", "class", "family")] + flags)
print(len(rows), "animals, last has", rows[-1]["views"], "views;", len(left), "left out;", len(N), "groups,", len(nodes), "on the page;", sum(1 for n in N if len(kids[n]) > 1), "meeting points")
print("pictures", sum(bool(r["pic"]) for r in rows), "extinct", sum(r["out"] for r in rows), "subspecies", sum(r["sub"] for r in rows), "name disagreements", len(flags))
print("missing", {c: sum(not any(k == inv[c] for _, k, _ in r["L"]) for r in rows) for c in col}); print("left out:", left[:70])
