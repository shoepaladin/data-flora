"""Step 7 (optional). Save small copies of the pictures of the most viewed animals, 25 to a sheet, so the page works without Wikimedia.
Wikimedia allowed this project about 3 pictures a minute, so 1,000 take about 6 hours. Resumable. Needs: pip install pillow
Usage: python3 7_pictures.py 300     then run step 5 again. Outputs: docs/sheets/*.jpg and docs/sheets/index.json"""
import sys, time, json, re, html, io, urllib.error
from common import *
from PIL import Image, ImageOps
COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 300; MINUTES = float(sys.argv[2]) if len(sys.argv) > 2 else 1e9
S = DOCS / "sheets"; S.mkdir(parents=True, exist_ok=True); IX = S / "index.json"; I = json.load(open(IX, encoding="utf-8")) if IX.exists() else {}
def get(u):
    for _ in range(30):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: print("HTTP", e.code, u[:120]); return None
            time.sleep(int(e.headers.get("retry-after") or 20) + 3)
        except OSError: time.sleep(10)
D = json.load(open(DOCS / "data.json", encoding="utf-8")); files = list(dict.fromkeys(a[4][2:] for a in D["animals"][:COUNT] if a[4])); todo = [f for f in files if f not in I]; end = time.time() + 60 * MINUTES
print(len(files), "wanted,", len(todo), "to fetch", flush=True)
for k in range(0, len(todo), 50):
    r = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "titles": "|".join("File:" + f for f in todo[k:k + 50]), "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 330, "iiextmetadatafilter": "LicenseShortName|Artist"}))
    if not r: print("Commons did not answer; run again later"); break
    d = json.loads(r)
    for p in d["query"]["pages"]:
        if time.time() > end: print("time is up"); sys.exit()
        if "imageinfo" not in p: continue
        if p["imageinfo"][0].get("extmetadata", {}).get("LicenseShortName", {}).get("value", "").startswith("GFDL"): continue   # GFDL needs its full text shipped with copies
        a = p["imageinfo"][0]; m = a.get("extmetadata", {}); raw = get(a["thumburl"].split("?")[0].replace("thumb.wikimedia.org", "upload.wikimedia.org")) if a.get("thumburl") else None
        if not raw: continue
        n = len(I) and max(v[0] * 25 + v[1] for v in I.values()) + 1; s, i = divmod(n, 25); f = S / f"{s}.png"
        try: im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGBA")
        except Exception as e: print("unreadable", p["title"], e); continue
        bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); j = S / f"{s}.jpg"
        sheet = Image.open(f) if f.exists() else Image.open(j).convert("RGB") if j.exists() else Image.new("RGB", (1600, 1200), "white")
        sheet.paste(ImageOps.fit(bg.convert("RGB"), (320, 240), Image.LANCZOS, centering=(.5, .08 if im.height > im.width else .4)), (i % 5 * 320, i // 5 * 240))
        sheet.save(f); sheet.save(j, quality=80, optimize=True)   # the .png is a lossless working copy, removed when the sheet is full
        if i == 24: f.unlink()
        au = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")))).strip()[:80]
        I[p["title"][5:].replace(" ", "_")] = [s, i, au or "Author not stated", m.get("LicenseShortName", {}).get("value", "see source")]
        json.dump(I, open(IX, "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(len(I), p["title"], flush=True); time.sleep(1.5)
