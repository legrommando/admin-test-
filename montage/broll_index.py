"""B-roll Pexels SANS clé API : recherche dans l'index public Hugging Face jovianzm/Pexels-400k (titres + liens),
puis téléchargement via le lien public www.pexels.com/download/video/<id> (redirige vers videos.pexels.com).
  python3 broll_index.py search dossier "nom=mots clés" ...   -> planche contact dossier/_candidats.jpg + candidats.json
  python3 broll_index.py get dossier nom=<index candidat> ...  -> dossier/nom.mp4 (+ credits.json)"""
import io, json, os, re, sys, urllib.request
INDEX = os.environ.get("PEXELS_INDEX", "/tmp/pexels_400k.parquet")
UA = {"User-Agent": "Mozilla/5.0 (ReelEditor)"}

def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()

def ensure_index():
    if not os.path.exists(INDEX):
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from huggingface_hub import hf_hub_download
        p = hf_hub_download("jovianzm/Pexels-400k", "pexels_400k.parquet", repo_type="dataset", local_dir=os.path.dirname(INDEX))
        os.replace(p, INDEX)
    import pyarrow.parquet as pq
    return pq.read_table(INDEX).to_pylist()

def search(rows, q, n=4):
    terms = [t for t in q.lower().split() if t]
    res = []
    for r in rows:
        if not r["sfw"] or not (4 <= r["duration"] <= 90): continue
        t = r["title"].lower()
        if all(re.search(r"\b" + re.escape(w), t) for w in terms):
            res.append(r)
    res.sort(key=lambda r: -(r["view_count"] or 0))
    return res[:n]

if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    cj = f"{out}/candidats.json"
    if mode == "search":
        from PIL import Image, ImageDraw
        rows = ensure_index(); cands = json.load(open(cj)) if os.path.exists(cj) else {}
        for arg in sys.argv[3:]:
            name, q = arg.split("=", 1)
            found = []
            for alt in q.split("|"):
                found += [r for r in search(rows, alt.strip()) if r not in found]
            cands[name] = found[:6]
        json.dump(cands, open(cj, "w"), ensure_ascii=False, indent=1)
        names = list(cands); W, H = 320, 180
        sheet = Image.new("RGB", (W * 6, (H + 24) * len(names)), (20, 20, 20)); d = ImageDraw.Draw(sheet)
        for y, name in enumerate(names):
            for x, r in enumerate(cands[name]):
                try:
                    im = Image.open(io.BytesIO(fetch(r["thumbnail"] + "?auto=compress&w=640"))).convert("RGB")
                    im.thumbnail((W, H)); sheet.paste(im, (x * W, y * (H + 24) + 24))
                except Exception as e: print("vignette", e)
                d.text((x * W + 4, y * (H + 24) + 4), f"{name}={x}  {r['title'][:38]}", fill=(255, 255, 0))
        sheet.save(f"{out}/_candidats.jpg", quality=85); print("planche:", f"{out}/_candidats.jpg")
    else:
        cands = json.load(open(cj)); credits = []
        for arg in sys.argv[3:]:
            name, i = arg.split("="); r = cands[name][int(i)]
            vid = r["video"].rstrip("/").split("/")[-1]
            open(f"{out}/{name}.mp4", "wb").write(fetch(f"https://www.pexels.com/download/video/{vid}/"))
            credits.append({"name": name, "title": r["title"], "pexels_id": vid}); print(name, "ok", flush=True)
        json.dump(credits, open(f"{out}/credits.json", "w"), ensure_ascii=False, indent=1)
