"""Télécharge des B-rolls Pexels (vidéos verticales ou photos) pour une liste de requêtes.
Usage: python3 broll_pexels.py dossier "nom=requête" ...   (clé API injectée par le proxy pour api.pexels.com)
Produit dossier/nom.jpg (photo) et dossier/nom.mp4 (clip vidéo court, si trouvé)."""
import json, os, sys, urllib.request, urllib.parse
def get(url, api=False):
    h = {"User-Agent": "ReelEditor/1.0"}
    if api: h["Authorization"] = os.environ.get("PEXELS_API_KEY", "proxy-injected")
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read()
out = sys.argv[1]; os.makedirs(out, exist_ok=True); credits = []
for arg in sys.argv[2:]:
    name, q = arg.split("=", 1)
    v = json.loads(get("https://api.pexels.com/videos/search?" + urllib.parse.urlencode({"query": q, "per_page": 5, "size": "medium"}), True))
    for vid in v.get("videos", []):
        files = sorted([f for f in vid["video_files"] if f.get("width") and 960 <= max(f["width"], f["height"]) <= 1920],
                       key=lambda f: -f["width"] * f["height"])
        if files and vid["duration"] >= 3:
            open(f"{out}/{name}.mp4", "wb").write(get(files[0]["link"]))
            credits.append({"name": name, "type": "video", "url": vid["url"], "author": vid["user"]["name"]}); break
    p = json.loads(get("https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": q, "per_page": 3}), True))
    if p.get("photos"):
        ph = p["photos"][0]; open(f"{out}/{name}.jpg", "wb").write(get(ph["src"]["large2x"]))
        credits.append({"name": name, "type": "photo", "url": ph["url"], "author": ph["photographer"]})
    print(name, "ok", flush=True)
json.dump(credits, open(f"{out}/credits.json", "w"), ensure_ascii=False, indent=1)
