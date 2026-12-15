"""Cherche des photos libres (domaine public / CC0 uniquement) sur Wikimedia Commons.
Usage: python3 broll_commons.py dossier_sortie "requête 1" "requête 2" ...  -> télécharge 6 candidats par requête."""
import json, sys, os, re, urllib.request, urllib.parse, urllib.error
UA = {"User-Agent": "ReelEditor/1.0 (video editing script)"}
OK = re.compile(r"(public domain|cc0|pd)", re.I)
import time
def get(url, tries=12):
    for t in range(tries):
        try:
            time.sleep(1.2)
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or t == tries - 1: raise
            time.sleep((int(e.headers.get("Retry-After") or 0) or 10) + 3)
def search(q, n=4):
    p = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 40,
         "gsrsearch": f"{q} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1080}
    d = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p)))
    res = []
    for pg in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 99)):
        ii = pg["imageinfo"][0]; lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
        if not OK.search(lic) or ii["width"] < 900 or ii["mime"] not in ("image/jpeg", "image/png"): continue
        if ii["size"] > 15_000_000: continue
        res.append((pg["title"], lic, ii["url"]))
        if len(res) >= n: break
    return res
if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    log = []
    for qi, q in enumerate(sys.argv[2:]):
        for k, (title, lic, url) in enumerate(search(q)):
            fn = f"{out}/q{qi:02d}_{k}.jpg"
            data = get(url)
            from PIL import Image; import io
            im = Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(fn, quality=90); log.append({"file": fn, "query": q, "title": title, "license": lic, "url": url})
            print(fn, "|", q, "|", lic, "|", title[:60])
    json.dump(log, open(f"{out}/sources.json", "w"), ensure_ascii=False, indent=1)
