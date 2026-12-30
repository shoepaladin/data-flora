"""Turns the kept pages into two small files: the classification pages, and the facts from each article's fact box."""
import re, json
from common import *
BOX = re.compile(r"\{\{\s*(species ?box|subspecies ?box|infraspecies ?box|automatic[ _]taxobox|auto[ _]?taxobox|taxobox|hybridbox|population taxobox|ichnobox|oobox|paraphyletic group|infobox [\w ]+?)\s*(?=[|\n}<])", re.I)
def field(t, k):
    m = re.search(r"\|\s*" + k + r"\s*=[ \t]*([^\n]*)", t)
    if not m: return None
    v = re.sub(r"<!--.*?-->|<ref.*?(</ref>|/>|$)", "", m[1])
    return re.split(r"\|\s*[\w-]+\s*=|\}\}", v)[0].strip() or None
def plain(v):
    if not v: return None
    v = re.split(r"<br|<small|\{\{", v)[0]
    v = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]|]*)\]\]", r"\1", v)
    return re.sub(r"''+|[\[\]†]|<[^>]*>", "", v).strip() or None
def redirect(x):
    m = re.match(r"\s*#redirect\s*:?\s*\[\[\s*:?([^\]|#]+)", x, re.I); return m[1].strip().replace("_", " ") if m else None
def inside(x, start):
    """The whole template that starts here, found by counting braces, and the same without the templates nested in it."""
    d, out, i = 0, [], start
    while i < len(x):
        two = x[i:i + 2]
        if two == "{{": d += 1; i += 2; continue
        if two == "}}":
            d -= 1; i += 2
            if d == 0: break
            continue
        if d == 1: out.append(x[i])
        i += 1
    return x[start:i], "".join(out)
def facts(t, x):
    """What an article's fact box says. t is the title, x the text above the first heading."""
    whole = x; x = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", x, flags=re.S)
    m = BOX.search(x); full, b = inside(x, m.start()) if m else ("", "")
    b = "\n" + b
    o = {"box": re.sub(r"species box", "speciesbox", m[1].lower().replace("_", " "))} if m else {}
    for k in ("genus", "species", "subspecies", "taxon", "parent"): o[k] = plain(field(b, k)) if m else None
    i = re.search(r"\|\s*image\s*=\s*(?:\[\[)?(?:File:|Image:)?([^\n|\]<{]+\.(?:jpe?g|png|gif|svg|tiff?|webp))", b, re.I); o["image"] = i[1].strip() if i else None
    o["extinct"] = bool(re.search(r"\|\s*extinct\s*=\s*\S|\|\s*status\s*=\s*(EX|fossil)\b", b[:5000], re.I))
    low = t[0].lower() + t[1:]; o["lower"] = bool(re.search(r"\b" + re.escape(re.sub(r" \(.*", "", low)) + r"\b", whole))  # is the name written in lower case mid-sentence?
    # the species an everyday name covers, as listed in the box
    if o.get("box", "").startswith("paraphyletic") or re.search(r"\([A-Z]", o.get("taxon") or ""):
        q = re.search(r"\|\s*(?:includes|subdivision)\s*=(.*)", full, re.S)
        if q: o["members"] = [y[:1].upper() + y[1:].split("|")[0].strip() for y in re.findall(r"\[\[([^\]]+)\]\]", re.split(r"\n\s*\|\s*(?:excludes|synonyms|range)", q[1])[0])][:60]
    return {k: v for k, v in o.items() if v}
def main():
    T, B = {}, {}
    for f in sorted((WORK / "snapshot").glob("*.jl")):
        for l in open(f, encoding="utf-8"):
            t, x = json.loads(l); r = redirect(x)
            if t.startswith("Template:Taxonomy/"):
                n = t.split("Taxonomy/", 1)[1]
                if r: T[n] = {"to": re.split(r"taxonomy/", r, flags=re.I)[-1]}
                else: T[n] = {k: v for k, v in (("rank", (field(x, "rank") or "").lower()), ("link", field(x, "link")), ("parent", field(x, "parent")), ("same", field(x, "same[ _]as")), ("extinct", field(x, "extinct"))) if v}
                continue
            B[t] = {"to": r} if r else facts(t, x)
    save(DATA / "taxonomy.json.gz", T); save(DATA / "boxes.json.gz", B); print(len(T), "classification pages,", len(B), "articles")
if __name__ == "__main__": main()
