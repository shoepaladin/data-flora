"""Step 6 (optional). Wikipedia's opening sentence for groups where animals meet, most useful groups first. Resumable; Wikipedia allows about 50 a minute.
Usage: python3 6_intros.py 600     then run step 5 again. Output: data/intros.json  {group: [article, text]}"""
import sys, time, json, re, urllib.error
from common import *
P = DATA / "intros.json"; D = json.load(open(P, encoding="utf-8")) if P.exists() else {}
def api(p):
    u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(p, format="json", formatversion=2))
    for _ in range(20):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(int(e.headers.get("retry-after") or 30) + 3)
        except OSError: time.sleep(10)
    raise SystemExit("Wikipedia did not answer; run again later")
def tidy(t):
    i = 0
    while (i := t.find("(", i)) >= 0 and i < 160:   # drop pronunciation and word-origin asides
        d = 0
        for j in range(i, len(t)):
            d += (t[j] == "(") - (t[j] == ")")
            if d == 0: break
        else: break
        t = t[:i].rstrip() + t[j + 1:]
    return re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s+", " ", t)).strip()
todo = [x for x in json.load(open(WORK / "meeting-points.json", encoding="utf-8"))[:int(sys.argv[1]) if len(sys.argv) > 1 else 600] if x[0] not in D]
for k in range(0, len(todo), 20):
    b = todo[k:k + 20]; q = api({"action": "query", "titles": "|".join(t for _, t in b), "redirects": 1, "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 2, "exlimit": 20})["query"]
    f = {r["from"]: r["to"] for r in q.get("normalized", []) + q.get("redirects", [])}; X = {p["title"]: p.get("extract", "") for p in q["pages"]}
    for n, t in b:
        for _ in range(4): t = f.get(t, t)
        s = tidy(X.get(t, "")); D[n] = [t, s if re.sub(r" \(.*|/.*", "", n).lower() in s.lower() and len(s) < 420 else ""]   # only when the text is about this very group
    json.dump(D, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(len(D), flush=True); time.sleep(1.5)
