"""Step 4b. Shortlisted articles the snapshot did not hold (renamed since, or new) are read from live Wikipedia instead.
Output: adds to data/boxes.json.gz, marked "live"."""
import json, time, re, urllib.error
from common import *
from snapshot_extract import facts, redirect
B = load(DATA / "boxes.json.gz"); todo = [x["article"] for x in load(DATA / "shortlist.json.gz") if x["article"] not in B]; print(len(todo), "to read")
for k in range(0, len(todo), 50):
    b = todo[k:k + 50]; u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "titles": "|".join(b), "prop": "revisions", "rvprop": "content", "rvslots": "main", "rvsection": 0})
    for _ in range(20):
        try: q = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read())["query"]; break
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(int(e.headers.get("retry-after") or 30) + 3)
    else: raise SystemExit("Wikipedia did not answer; run again later")
    for p in q["pages"]:
        if "revisions" not in p: continue
        x = p["revisions"][0]["slots"]["main"]["content"]; r = redirect(x); B[p["title"]] = dict({"to": r} if r else facts(p["title"], x), live=True)
    save(DATA / "boxes.json.gz", B); time.sleep(1.5)
print(len(B), "articles")
