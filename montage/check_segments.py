"""Contrôle des raccords : retranscrit chaque segment coupé (rush source, bornes après calage) et le compare
au texte attendu. Signale les mots perdus en début/fin et les mots parasites.
Usage : python3 check_segments.py projet.py [sortie ...]"""
import importlib.util, json, os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render3 as R
spec = importlib.util.spec_from_file_location("p", sys.argv[1]); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
from faster_whisper import WhisperModel
M = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
TR = json.load(open(P.TRANSCRIPT)); sn = R.Snapper(P); AUD = {}
def audio(n):
    if n not in AUD:
        AUD[n] = np.frombuffer(open(f"{P.AUDIO_DIR}/{n}.wav", "rb").read()[44:], dtype=np.int16).astype(np.float32) / 32768
    return AUD[n]
def words(n): return [(ws, we, w) for s in TR[str(n)] for ws, we, w in s["w"]]
for name in (sys.argv[2:] or P.OUTPUTS):
    print("=" * 20, name)
    for i, it in enumerate(P.OUTPUTS[name]["segments"]):
        n, a, b = it[:3]
        if not (len(it) > 3 and it[3] == "raw"): a, b = sn.snap(n, a, b, words(n))
        exp = " ".join(R.merge_tokens([(x, y, w) for x, y, w in words(n) if a <= (x + y) / 2 <= b]) and
                       [w for _, _, w in R.merge_tokens([(x, y, w) for x, y, w in words(n) if a <= (x + y) / 2 <= b])])
        clip = np.concatenate([np.zeros(8000, np.float32), audio(n)[int(a * 16000):int(b * 16000)], np.zeros(8000, np.float32)])
        segs, _ = M.transcribe(clip, language="fr", condition_on_previous_text=False, vad_filter=False)
        got = " ".join(s.text.strip() for s in segs)
        print(f"[{i:02d}] r{n} {a:6.2f}-{b:6.2f}\n   attendu : {exp}\n   entendu : {got}", flush=True)
