"""Applique les demandes du studio (page Claude) à une version : crée OUTPUTS[<base>_S<n>] dans le projet.
Les demandes sont stockées dans studio/requests.json (copiées depuis la base de la page) :
[{"id":..., "version": "K_meme", "changes": [...], "note": ...}, ...]
Le projet appelle build(OUTPUTS, B, SOURCES) à la fin de son fichier."""
import copy, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REQ = os.path.join(HERE, "requests.json")
KEYS = {"broll": "broll", "fx": "fx", "emoji": "emoji", "zoom": "zoom"}


def src_time(tl, t):
    """temps de la vidéo montée -> (rush, temps dans le rush)"""
    for s in tl["segments"]:
        if s["t0"] - 1e-3 <= t <= s["t1"] + 1e-3:
            return s["src"], s["a"] + (t - s["t0"]) * tl["speed"]
    return None, None


def _fx(kind, trig, nth, dur, p):
    p = dict(p)
    if kind == "kcard" and "text" in p and "lines" not in p:
        p = dict(lines=[(l, "acc" if i == len(p["text"].split("\n")) - 1 else "fg", 200) for i, l in enumerate(p["text"].split("\n"))], bg=p.get("bg", "yellow"))
    return (trig, nth, dur, kind, p)


def apply(spec, changes, tl, B):
    s = copy.deepcopy({k: list(v) if isinstance(v, list) else v for k, v in spec.items()})
    for k in KEYS.values(): s[k] = list(s.get(k, []))
    dead = {k: set() for k in KEYS.values()}
    for c in changes:
        op, tr = c["op"], c.get("track")
        if op == "cut":
            w = tl["words"][c["word"]]; n, a = src_time(tl, w[0]); _, b = src_time(tl, w[1])
            if n is not None: s.setdefault("cuts", []).append((n, round(a - 0.03, 3), round(b + 0.05, 3)))
            continue
        if tr not in KEYS: continue
        L = s[KEYS[tr]]
        if op == "delete": dead[tr].add(c["idx"]); continue
        if op == "edit":
            old = L[c["idx"]]
            if tr == "broll":
                m = c["params"].get("media"); w = old[3]
                L[c["idx"]] = (c["trig"], c["nth"], c["dur"], B(m, 0, [], w[2] if w[0] in ("vid", "img") else (0.5, 0.45)) if m else w)
            elif tr == "fx": L[c["idx"]] = _fx(old[3], c["trig"], c["nth"], c["dur"], {**old[4], **c["params"]})
            elif tr == "emoji": L[c["idx"]] = (c["trig"], c["nth"], c["params"].get("char", old[2]))
            elif tr == "zoom": L[c["idx"]] = (c["trig"], c["nth"], c["dur"])
        if op == "add":
            if tr == "broll": L.append((c["trig"], c["nth"], c["dur"], B(c["params"].get("media", "tripod"), 0, [])))
            elif tr == "fx": L.append(_fx(c["kind"], c["trig"], c["nth"], c["dur"], c["params"]))
            elif tr == "emoji": L.append((c["trig"], c["nth"], c["params"].get("char", "🔥")))
            elif tr == "zoom": L.append((c["trig"], c["nth"], c["dur"]))
    for tr, k in KEYS.items():
        s[k] = [x for i, x in enumerate(s[k]) if i not in dead[tr] or i >= len(spec.get(k, []))]
    return s


def build(OUTPUTS, B, workdir):
    if not os.path.exists(REQ): return []
    made = []; count = {}
    for r in json.load(open(REQ)):
        base = "TEST_" + r["version"]
        if base not in OUTPUTS: continue
        tlp = os.path.join(workdir, base, "timeline.json")
        if not os.path.exists(tlp): continue
        count[base] = count.get(base, 0) + 1
        name = f"{base}_S{count[base]}"
        OUTPUTS[name] = apply(OUTPUTS[base], r["changes"], json.load(open(tlp)), B)
        made.append((name, r.get("id")))
    return made
