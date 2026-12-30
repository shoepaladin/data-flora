"""Shared helpers. Set WIKI_CONTACT to a page or address Wikimedia may use to reach you; they ask automated clients for one."""
import os, json, gzip, pathlib, urllib.request, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"; WORK = pathlib.Path(os.environ.get("WORK", ROOT / "work")); DOCS = ROOT / "docs"
for d in (DATA, WORK): d.mkdir(parents=True, exist_ok=True)
UA = "animal-relations/1.0 (%s)" % os.environ.get("WIKI_CONTACT", "no contact given")
def load(p):
    with gzip.open(p, "rt", encoding="utf-8") as f: return json.load(f)
def save(p, d):
    t = str(p) + ".tmp"
    with gzip.GzipFile(t, "wb", mtime=0) as f: f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode())
    os.replace(t, p)
def sparql(q, timeout=62):
    r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q}).encode(),
                               headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read().decode("utf-8", "replace"), strict=False)["results"]["bindings"]
