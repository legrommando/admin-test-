"""Prépare les fichiers du studio (page Claude) : aperçus légers, bandes d'images, timelines, bibliothèque, journal.
Usage : python3 studio/build.py  (après un rendu ; lit exports/v3 et le dossier de travail du moteur)."""
import json, os, re, subprocess, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "studio"); EXP = os.path.join(ROOT, "exports/v3")
spec = importlib.util.spec_from_file_location("p", os.path.join(ROOT, "montage/projects/2026-12-15_intro.py"))
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
WORK = os.path.join(P.SP, "v3"); BROLL = os.path.join(P.SP, "broll_sel")

VERSIONS = [
    ("J2_ameliore", "J2 · Karaoké amélioré", "La J (ta préférée) + CTA hors zone Insta, BOOMER dès la 1re image, B-roll « se filmer », avant/après en fin."),
    ("K_meme", "K · Mème", "Le Raptor poussé : couleurs franches, mot clé jaune, tampons qui claquent, 5 emojis, zooms serrés."),
    ("L_typo", "L · Typo plein écran", "VK Studio : 7 cartes couleur plein écran où les mots tombent, en alternance avec la face cam."),
    ("M_marqueur", "M · Marqueur", "Look pellicule chaud, annotations jaunes dessinées à la main : cercle, flèches, notes, liste qui se coche."),
    ("N_docu", "N · Docu ciné", "Look pellicule, B-rolls plein cadre sous ta voix, cartes chapitre, écran « mes prestations »."),
    ("J_karaoke_couleur", "J · Karaoké couleur", "La référence que tu as validée : sous-titres karaoké en bandeau, mots géants derrière toi, glitch, appel entrant."),
]
_nm = lambda p: (re.findall(r"IMG_\d+", os.path.basename(p)) or [os.path.basename(p)])[-1]
SRC = {i: _nm(p) for i, p in enumerate(P.SOURCES)} if isinstance(P.SOURCES, (list, tuple)) else {k: _nm(v) for k, v in P.SOURCES.items()}

def run(*a): subprocess.run(a, check=True)

os.makedirs(f"{D}/media/lib", exist_ok=True); os.makedirs(f"{D}/data", exist_ok=True)
out = []
for key, title, desc in VERSIONS:
    full = f"{EXP}/TEST_{key}.mp4"; tl = f"{WORK}/TEST_{key}/timeline.json"
    if not (os.path.exists(full) and os.path.exists(tl)): print("manque", key); continue
    mp4, strip = f"{D}/media/{key}.mp4", f"{D}/media/{key}_strip.jpg"
    if not os.path.exists(mp4) or os.path.getmtime(mp4) < os.path.getmtime(full):
        run("ffmpeg", "-v", "error", "-y", "-i", full, "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "30", "-preset", "slow", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-c:a", "aac", "-b:a", "96k", mp4)
        run("ffmpeg", "-v", "error", "-y", "-i", full, "-vf", "fps=1,scale=72:128,tile=40x1", "-frames:v", "1", "-q:v", "5", strip)
    t = json.load(open(tl))
    for s in t["segments"]: s["file"] = SRC.get(s["src"], str(s["src"]))
    json.dump(t, open(f"{D}/data/{key}.json", "w"), ensure_ascii=False)
    out.append(dict(id=key, title=title, desc=desc, duration=t["duration"], updated=int(os.path.getmtime(full))))

lib = []
for f in sorted(os.listdir(BROLL)):
    if not f.endswith(".mp4"): continue
    n = f[:-4]; th = f"{D}/media/lib/{n}.jpg"
    if not os.path.exists(th):
        run("ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", f"{BROLL}/{f}", "-frames:v", "1", "-vf", "scale=160:-2", "-q:v", "6", th)
    lib.append(n)
cuts = [dict(file=SRC.get(c[0], str(c[0])), a=c[1], b=c[2]) for c in getattr(P, "CUTS", [])]
json.dump(dict(versions=out, broll=lib, cuts=cuts, project="Intro · « À 27 ans, je me lance »"),
          open(f"{D}/data/index.json", "w"), ensure_ascii=False, indent=1)
print(len(out), "versions,", len(lib), "B-rolls,", len(cuts), "coupes")
