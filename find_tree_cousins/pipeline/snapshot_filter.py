"""Reads one decompressed snapshot part on stdin; writes wanted pages as [title, text] lines."""
import sys, re, json, html
from common import *
want = {x["article"] for x in load(DATA / "shortlist.json.gz")}; TAX = "Template:Taxonomy/"
def flush(b, t, out):
    m = re.search(r"<text[^>]*>(.*?)</text>", "".join(b), re.S); x = html.unescape(m[1]) if m else ""
    if not t.startswith(TAX): x = re.split(r"\n==[^=]", x, maxsplit=1)[0][:20000]
    out.write(json.dumps([t, x], ensure_ascii=False) + "\n")
sys.stdin.reconfigure(encoding="utf-8", errors="replace"); buf, on, t = [], False, None
with open(sys.argv[1], "w", encoding="utf-8") as out:
    for l in sys.stdin:
        if l == "  <page>\n": buf, on, t = [], True, None; continue
        if not on: continue
        if t is None and l.startswith("    <title>"):
            t = html.unescape(l[11:-9])
            if not (t.startswith(TAX) or t in want): on = False; continue
        buf.append(l)
        if l == "  </page>\n": flush(buf, t, out); on = False
