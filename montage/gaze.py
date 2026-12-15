"""Détecte les moments où Léo regarde vers le bas (yeux ou tête) dans chaque rush.
Usage : python3 gaze.py <projet.py>   -> écrit <WORK>/../gaze.json  {n: [[t0,t1],...]} (temps source)
Mesure : blendshapes MediaPipe eyeLookDown (L/R) + tangage de la tête (matrice de transformation).
"""
import json, os, subprocess, sys, importlib.util
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

FPS = 10
W, H = 360, 640
MODEL = os.environ.get("FACE_MODEL", "/tmp/claude-0/s/077611155985/scratchpad/models/face_landmarker.task")


def frames(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}",
                          "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def analyse(path, lm):
    out = []
    for i, fr in enumerate(frames(path)):
        r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(fr)), int(i * 1000 / FPS))
        if not r.face_blendshapes:
            out.append((i / FPS, 1.0, 0.0, 0)); continue
        bs = {c.category_name: c.score for c in r.face_blendshapes[0]}
        down = (bs.get("eyeLookDownLeft", 0) + bs.get("eyeLookDownRight", 0)) / 2
        M = np.array(r.facial_transformation_matrixes[0])
        pitch = float(np.degrees(np.arcsin(-M[1, 2])))  # >0 : tête penchée vers le bas (signe vérifié empiriquement plus bas)
        out.append((i / FPS, down, pitch, 1))
    return out


def intervals(series, pitch_ref):
    flags = [(t, (face == 0) or d > 0.42 or (p - pitch_ref) > 9) for t, d, p, face in series]
    iv, cur = [], None
    for t, f in flags:
        if f and cur is None: cur = t
        if not f and cur is not None:
            if t - cur >= 0.25: iv.append([round(cur - 0.08, 2), round(t + 0.05, 2)])
            cur = None
    if cur is not None: iv.append([round(cur, 2), round(flags[-1][0] + 0.1, 2)])
    # fusionne les trous < 0.3 s
    m = []
    for a, b in iv:
        if m and a - m[-1][1] < 0.3: m[-1][1] = b
        else: m.append([a, b])
    return m


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("P", sys.argv[1]); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
    res, raw = {}, {}
    for n, path in sorted(P.SOURCES.items()):
        lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=MODEL), running_mode=vision.RunningMode.VIDEO,
            output_face_blendshapes=True, output_facial_transformation_matrixes=True, num_faces=1))
        s = analyse(path, lm); lm.close()
        ref = float(np.median([p for _, _, p, f in s if f])) if s else 0.0
        raw[n] = {"ref": ref, "s": s}
        res[n] = intervals(s, ref)
        print(n, f"pitch médian {ref:.1f}°", f"{len(res[n])} regards bas", res[n][:8], flush=True)
    d = os.path.dirname(P.TRANSCRIPT)
    json.dump({str(k): v for k, v in res.items()}, open(f"{d}/gaze.json", "w"))
    json.dump({str(k): v for k, v in raw.items()}, open(f"{d}/gaze_raw.json", "w"))
