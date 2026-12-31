"""Moteur de montage v3 — style Le Raptor (cartes flottantes, sous-titres Anton mot à mot, emojis, whoosh)
+ graphisme VK Studio / Valeknoraje (cartes plein écran rouge/noir/beige).

Usage : python3 render3.py projet.py [nom_sortie ...]
Le fichier projet définit SOURCES, AUDIO_DIR, TRANSCRIPT, WORK, OUT, OUTPUTS (voir projects/).
"""
import importlib.util, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ANTON = f"{HERE}/Anton-Regular.ttf"
FD = "/usr/share/fonts/opentype/inter/"
INTER = {"xb": FD + "Inter-ExtraBold.otf", "it": FD + "Inter-SemiBoldItalic.otf"}
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
FPS = 30
LEAD = 0.05  # le sous-titre apparaît 50 ms avant le mot (perçu comme synchro)
RED = (226, 35, 35); BLACK = (15, 15, 15); WHITE = (245, 245, 245); GREY = (120, 115, 110)
# Chaîne voix : coupe la boue (150/320 Hz), présence (2,8 kHz), air (>6,5 kHz), excitateur, de-esser, double compression, limiteur
VOICE = ("highpass=f=100,lowpass=f=16000,equalizer=f=320:t=q:w=1.0:g=-6.5,equalizer=f=160:t=q:w=1.0:g=-4,"
         "equalizer=f=700:t=q:w=1.2:g=1,equalizer=f=1600:t=q:w=1.0:g=2.5,equalizer=f=3200:t=q:w=1.0:g=3.5,highshelf=f=6500:g=12,"
         "aexciter=amount=2:drive=5:freq=4500:ceil=14000,deesser=i=0.5,"
         "acompressor=threshold=-20dB:ratio=4:attack=1:release=50:knee=4,"
         "acompressor=threshold=-32dB:ratio=3:attack=12:release=200:makeup=8,alimiter=limit=0.89:attack=2:release=40")
DENOISE = "/opt/montage/sh.rnnn"
GRADE_DARK = "hue=s=0.08,eq=contrast=1.22:brightness=-0.035:gamma=0.94,vignette=PI/4.6,noise=alls=9:allf=t"
GRADES = {"dark": GRADE_DARK,
          # « pop » : couleurs franches et nettes façon vlog humoristique
          "pop": "eq=contrast=1.10:saturation=1.30:gamma=0.97,unsharp=5:5:0.45",
          # « film » : chaud et doux, noirs relevés, vignette, grain léger (look pellicule)
          "film": "eq=contrast=1.04:saturation=0.92,colorbalance=rs=0.06:gs=0.01:bs=-0.06:rh=0.04:bh=-0.05,curves=all='0/0.06 0.5/0.52 1/0.95',vignette=PI/4.5,noise=alls=7:allf=t"}
STOP = set("le la les un une des de du d' à au aux et ou que qu' qui je j' me m' ma mes mon tu te ton ta tes il elle on nous vous ils "
           "ce c' ça se s' sa son ses en y pour par sur dans avec pas ne n' plus est sont va vais être bah ben bon voilà donc "
           "si l' mais comme aussi peu".split())


def run(cmd):
    subprocess.run(cmd, check=True)


def norm(w):
    return re.sub(r"[^\w']", "", w.lower())


# ---------------------------------------------------------------- coupe calée sur les silences
class Snapper:
    def __init__(self, P):
        self.P = P; self.env = {}

    def silent_mask(self, n):
        if n not in self.env:
            x = np.frombuffer(open(f"{self.P.AUDIO_DIR}/{n}.wav", "rb").read()[44:], dtype=np.int16).astype(np.float32) / 32768
            k = len(x) // 160
            db = 20 * np.log10(np.sqrt((x[:k * 160].reshape(k, 160) ** 2).mean(1) + 1e-12))
            self.env[n] = db < np.percentile(db, 15) + 8
        return self.env[n]

    def energy(self, n):
        """Énergie en dB par tranche de 10 ms."""
        if not hasattr(self, "_e"): self._e = {}
        if n not in self._e:
            x = np.frombuffer(open(f"{self.P.AUDIO_DIR}/{n}.wav", "rb").read()[44:], dtype=np.int16).astype(np.float32) / 32768
            k = len(x) // 160
            self._e[n] = 20 * np.log10(np.sqrt((x[:k * 160].reshape(k, 160) ** 2).mean(1) + 1e-12))
        return self._e[n]

    def gain_db(self, n, target=-26.8):
        """Gain pour amener la voix de chaque rush au même niveau (90e percentile des passages parlés)."""
        if not hasattr(self, "_g"): self._g = {}
        if n not in self._g:
            x = np.frombuffer(open(f"{self.P.AUDIO_DIR}/{n}.wav", "rb").read()[44:], dtype=np.int16).astype(np.float32) / 32768
            k = len(x) // 1600; r = 20 * np.log10(np.sqrt((x[:k * 1600].reshape(k, 1600) ** 2).mean(1)) + 1e-9)
            sp = r[r > np.percentile(r, 40)]
            self._g[n] = float(np.clip(target - np.percentile(sp, 90), -6, 9))
        return self._g[n]

    def split_pauses(self, n, a, b, max_gap=0.32, keep=0.09):
        """Découpe un segment aux pauses internes > max_gap (on garde `keep` s de silence de chaque côté)."""
        q = self.silent_mask(n); i0, i1 = int(a * 100), min(int(b * 100), len(q))
        parts = []; start = a; j = i0
        while j < i1:
            if q[j]:
                k = j
                while k < i1 and q[k]: k += 1
                if (k - j) / 100 > max_gap and j > i0 and k < i1:
                    parts.append((start, j / 100 + keep)); start = k / 100 - keep
                j = k
            else:
                j += 1
        parts.append((start, b))
        return [(x, y) for x, y in parts if y - x > 0.08]

    def snap(self, n, a, b, words):
        q = self.silent_mask(n); L = len(q)
        sil = lambda i: q[max(0, i):min(L, i + 6)].all()
        j = int(b * 100)
        while j < min(L, int(b * 100) + 70) and not sil(j): j += 1
        b2 = min(j / 100 + 0.06, L / 100)
        j = int(a * 100)
        while j > max(0, int(a * 100) - 40) and not sil(j - 6): j -= 1
        a2 = max(0, j / 100 - 0.06)
        W = [(ws, we) for ws, we, _ in words]
        nxt = [ws for ws, we in W if ws >= b - 0.02]
        if nxt: b2 = min(b2, nxt[0] - 0.03)
        prv = [min(we, ws + 0.45) for ws, we in W if ws < a - 0.05]
        if prv: a2 = max(a2, prv[-1] + 0.02)
        return round(min(a2, a), 2), round(max(b2, b), 2)


# ---------------------------------------------------------------- graphismes
def dots_bg(W, H, dark):
    bg = (17, 17, 17) if dark else (236, 231, 223); dot = (40, 40, 40) if dark else (214, 207, 196)
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    for y in range(18, H, 36):
        for x in range(18, W, 36):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=dot)
    return im


def type_card(W, H, dark, lines, center_y=None, scale=1.0):
    im = dots_bg(W, H, dark); d = ImageDraw.Draw(im); fg = WHITE if dark else BLACK
    items = []
    for text, f, size, col in lines:
        size = int(size * scale); c = {"red": RED, "fg": fg, "grey": GREY}[col]
        font = ImageFont.truetype(INTER[f], size)
        while d.textlength(text, font=font) > W * 0.88:
            size -= 4; font = ImageFont.truetype(INTER[f], size)
        items.append((text, font, c, d.textbbox((0, 0), text, font=font)))
    gap = int(24 * scale)
    total = sum(bb[3] - bb[1] for *_, bb in items) + gap * (len(items) - 1)
    y = (center_y or H // 2) - total // 2
    for text, font, c, bb in items:
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), text, font=font, fill=c); y += bb[3] - bb[1] + gap
    return im


def cover(img, W, H, zoom=1.0, fx=0.5, fy=0.45):
    iw, ih = img.size; s = max(W / iw, H / ih) * zoom
    nw, nh = int(iw * s + 1), int(ih * s + 1)
    im = img.resize((nw, nh), Image.LANCZOS)
    x = int((nw - W) * fx); y = int((nh - H) * fy)
    return im.crop((x, y, x + W, y + H))


def ease_out_back(t, s=1.7):
    t = min(max(t, 0), 1) - 1
    return t * t * ((s + 1) * t + s) + 1


def float_card_mov(path, content, cw, ch, dur, angle, kenburns=True):
    """Carte flottante animée (pop + léger zoom interne), RGBA -> .mov qtrle"""
    fr = f"{path}_frames"; os.makedirs(fr, exist_ok=True)
    pad = 90; CW, CH = cw + 2 * pad, ch + 2 * pad
    mask = Image.new("L", (cw, ch), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], 30, fill=255)
    border = Image.new("RGBA", (cw + 12, ch + 12), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle([0, 0, cw + 11, ch + 11], 36, fill=(255, 255, 255, 235))
    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([pad - 6, pad + 14, pad + cw + 6, pad + ch + 26], 36, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    n = max(2, int(round(dur * FPS)))
    for f in range(n):
        t = f / FPS
        z = 1.0 + (0.08 * f / n if kenburns else 0)
        if isinstance(content, list): inner = cover(content[min(f, len(content) - 1)], cw, ch)
        else: inner = cover(content, cw, ch, z) if kenburns else content
        layer = shadow.copy()
        layer.alpha_composite(border, (pad - 6, pad - 6))
        cl = inner.convert("RGBA"); cl.putalpha(mask); layer.alpha_composite(cl, (pad, pad))
        s = 0.55 + 0.45 * ease_out_back(t / 0.24)
        a = angle * (1 + 0.6 * (1 - min(t / 0.24, 1)))
        if f >= n - 4: s *= 1 - 0.06 * (f - n + 5)
        lay = layer.resize((max(2, int(CW * s)), max(2, int(CH * s))), Image.BICUBIC).rotate(a, Image.BICUBIC, expand=True)
        if f >= n - 3:
            al = lay.getchannel("A").point(lambda v, k=(n - f) / 4: int(v * k)); lay.putalpha(al)
        canvas = Image.new("RGBA", (int(CW * 1.25), int(CH * 1.25)), (0, 0, 0, 0))
        canvas.alpha_composite(lay, ((canvas.width - lay.width) // 2, (canvas.height - lay.height) // 2))
        canvas.save(f"{fr}/{f:04d}.png")
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{fr}/%04d.png", "-c:v", "qtrle", "-pix_fmt", "argb", f"{path}.mov"])
    return f"{path}.mov", int(CW * 1.25), int(CH * 1.25)


def emoji_mov(path, char, size, dur):
    fr = f"{path}_frames"; os.makedirs(fr, exist_ok=True)
    font = ImageFont.truetype(EMOJI_FONT, 109)
    base = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(base).text((80, 80), char, font=font, embedded_color=True, anchor="mm")
    base = base.crop(base.getbbox()).resize((size, size), Image.LANCZOS)
    n = int(dur * FPS); C = int(size * 1.4)
    for f in range(n):
        t = f / FPS
        s = ease_out_back(t / 0.18, 2.5) if t < 0.18 else 1 + 0.04 * math.sin(t * 9)
        if f >= n - 4: s *= (n - f) / 4
        e = base.resize((max(2, int(size * s)), max(2, int(size * s))), Image.BICUBIC).rotate(8 * math.sin(t * 5), Image.BICUBIC, expand=True)
        cv = Image.new("RGBA", (C, C), (0, 0, 0, 0)); cv.alpha_composite(e, ((C - e.width) // 2, (C - e.height) // 2))
        cv.save(f"{fr}/{f:04d}.png")
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{fr}/%04d.png", "-c:v", "qtrle", "-pix_fmt", "argb", f"{path}.mov"])
    return f"{path}.mov", C


def make_sfx(work):
    s = {}
    for name, expr, d in [("whoosh", None, 0.4),
                          ("pop", "0.7*sin(2*PI*(1300*t-4200*t*t))*exp(-t*38)", 0.14),
                          ("ring", "0.35*(sin(2*PI*440*t)+sin(2*PI*480*t))*lt(mod(t,0.5),0.38)*(1-0.3*lt(mod(t,0.05),0.025))", 1.3),
                          ("glitch", "0.5*(random(0)-0.5)*lt(mod(t,0.06),0.04)+0.3*sin(2*PI*90*t)*lt(t,0.12)", 0.35),
                          ("boom", "0.9*sin(2*PI*(120*t-160*t*t))*exp(-t*5)+0.15*(random(0)-0.5)*exp(-t*20)", 0.7)]:
        p = f"{work}/sfx_{name}.wav"; s[name] = p
        if os.path.exists(p): continue
        src = ("anoisesrc=d=0.4:color=pink:a=0.6,highpass=f=500,lowpass=f=7000,afade=t=in:d=0.28:curve=exp,afade=t=out:st=0.28:d=0.12"
               if expr is None else f"aevalsrc='{expr}':d={d}:s=48000")
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-ar", "48000", "-ac", "2", p])
    return s


def ts(t):
    t = max(0, t); return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


# ---------------------------------------------------------------- synchro sous-titres / B-roll
_MODEL = None


def merge_tokens(words):
    out = []
    for ws, we, w in words:
        w = w.strip()
        if not w: continue
        if out and (w.startswith("'") or w.startswith("-")) and out[-1][2][-1:] not in ",.?!":
            out[-1][1] = we; out[-1][2] += w
        else:
            out.append([ws, we, w])
    return out


def asr_words(wav, cache):
    if os.path.exists(cache): return json.load(open(cache))
    global _MODEL
    if _MODEL is None:
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from faster_whisper import WhisperModel
        _MODEL = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    x = np.frombuffer(open(wav, "rb").read()[44:], dtype=np.int16).astype(np.float32) / 32768
    segs, _ = _MODEL.transcribe(x, language="fr", word_timestamps=True, condition_on_previous_text=False)
    W = merge_tokens([(w.start, w.end, w.word) for sg in segs for w in sg.words])
    json.dump(W, open(cache, "w")); return W


def realign(allw, wav, out, seg_bounds):
    """Les mots prévus (texte des rushs) prennent les horodatages de l'audio final ; ceux non retrouvés sont
    interpolés ; puis chaque début est recalé sur l'attaque réelle du son."""
    import difflib
    import hashlib
    new = asr_words(wav, f"{out}/asr_final_{hashlib.md5(open(wav, 'rb').read()).hexdigest()[:10]}.json")   # cache lié au contenu de l'audio
    A = [norm(x[2]) for x in allw]; Bn = [norm(x[2]) for x in new]
    sm = difflib.SequenceMatcher(None, A, Bn, autojunk=False)
    m = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): m[blk.a + k] = blk.b + k
    matched = sorted(m)
    print(f"   synchro : {len(matched)}/{len(allw)} mots retrouvés dans l'audio final", flush=True)
    res = []
    for i, (s, e, w, seg, *extra) in enumerate(allw):
        if i in m:
            s2, e2 = new[m[i]][0], new[m[i]][1]
        else:
            prv = [j for j in matched if j < i][-1:]; nxt = [j for j in matched if j > i][:1]
            offs = [new[m[j]][0] - allw[j][0] for j in prv + nxt]
            o = sum(offs) / len(offs) if offs else 0.0
            s2, e2 = s + o, e + o
        lo, hi = seg_bounds[seg]
        s2 = min(max(s2, lo), hi - 0.05); e2 = min(max(e2, s2 + 0.05), hi)
        res.append([s2, e2, w, seg, *extra])
    # attaques réelles (énergie, pas de 10 ms)
    x = np.frombuffer(open(wav, "rb").read()[44:], dtype=np.int16).astype(np.float32) / 32768
    k = len(x) // 160
    db = 20 * np.log10(np.sqrt((x[:k * 160].reshape(k, 160) ** 2).mean(1) + 1e-12))
    thr = np.percentile(db, 20) + 10
    prev_end = 0.0
    for r in res:
        i0 = max(1, int((r[0] - 0.15) * 100)); i1 = min(k - 1, int((r[0] + 0.10) * 100))
        for i in range(i0, i1):
            if db[i] >= thr and (db[max(0, i - 3):i] < thr).all() and i / 100 >= prev_end - 0.02:
                r[0] = i / 100; break
        prev_end = r[1]
    for i in range(len(res) - 1):  # ordre strict
        res[i + 1][0] = max(res[i + 1][0], res[i][0] + 0.04)
    return res


# ---------------------------------------------------------------- moteur
def build(P, name, spec):
    fmt = spec.get("format", "9:16"); V = fmt == "9:16"
    SPEED = getattr(P, "SPEED", 1.12)
    W, H = (1080, 1920) if V else (1920, 1080)
    out = f"{P.WORK}/{name}"; os.makedirs(out, exist_ok=True)
    TR = json.load(open(P.TRANSCRIPT)); FIX = P.FIX; KEY = P.KEY
    snapper = Snapper(P)

    def src_words(n):
        return [(ws, we, w) for s in TR[str(n)] for ws, we, w in s["w"]]

    # 1. segments (calage + accélération)
    # coupes de parasites (« euh », « bah », « bon »…) : intervalles source retirés, bornes recalées sur le plus silencieux (±70 ms)
    CUTS = {}
    for n_, ca, cb, *fl in list(getattr(P, "CUTS", [])) + [tuple(c) for c in spec.get("cuts", [])]:   # + coupes demandées dans le studio
        e = snapper.energy(n_)
        def q(t, e=e):
            i0, i1 = max(0, int((t - 0.07) * 100)), min(len(e), int((t + 0.07) * 100) + 1)
            return (i0 + int(np.argmin(e[i0:i1]))) / 100 if i1 > i0 else t
        CUTS.setdefault(n_, []).append((ca, cb) if fl else (q(ca), q(cb)))   # "x" : bornes exactes (pas de silence où se caler)
    def excise(n_, parts_):
        for ca, cb in CUTS.get(n_, []):
            nxt = []
            for x, y in parts_:
                if cb <= x or ca >= y: nxt.append((x, y)); continue
                if ca - x > 0.08: nxt.append((x, ca))
                if y - cb > 0.08: nxt.append((cb, y))
            parts_ = nxt
        return parts_
    segs = []; raw_first = set(); item_first = set()   # 1er sous-segment de chaque coupe (et des coupes "raw", bornes exactes)
    for item in spec["segments"]:
        n, a, b = item[:3]; raw = len(item) > 3 and item[3] == "raw"
        if not raw: a, b = snapper.snap(n, a, b, src_words(n))
        gi = len({g for *_, g in segs})
        for k, (x, y) in enumerate(excise(n, snapper.split_pauses(n, a, b))):
            if k == 0: item_first.add(len(segs))
            if raw and k == 0: raw_first.add(len(segs))
            segs.append((n, x, y, gi))
    parts = []; allw = []; t0 = 0.0
    for i, (n, a, b, gi) in enumerate(segs):
        d = b - a; p = f"{out}/s{i:03d}_{n}_{a:.2f}_{b:.2f}_{gi % 2}.mkv"; parts.append(p)   # nom = contenu : pas de cache périmé
        z = 1.0 if gi % 2 == 0 else 1.12
        vf = (f"scale={int(1080 * z)}:{int(1920 * z)}:flags=lanczos,crop=1080:1920:(iw-1080)/2:(ih-1920)/2.6,unsharp=5:5:0.55:3:3:0,"
              "eq=contrast=1.07:saturation=1.1:gamma=0.97,colortemperature=temperature=5800:mix=0.5,"
              f"setpts=(PTS-STARTPTS)/{SPEED},fps={FPS},trim=duration=__ND__,setpts=PTS-STARTPTS,format=yuv420p")
        nd = round(d / SPEED * FPS) / FPS          # durée exacte, multiple d'une image -> zéro dérive A/V
        vf = vf.replace("__ND__", f"{nd:.6f}")
        af = (f"volume={snapper.gain_db(n):.2f}dB,atempo={SPEED},apad,atrim=duration={nd:.6f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.015,afade=t=out:st={max(0, nd - 0.025):.3f}:d=0.025")
        if not os.path.exists(p):
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", P.SOURCES[n], "-t", f"{d:.3f}", "-vf", vf, "-af", af,
                 "-ar", "48000", "-ac", "2", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-c:a", "pcm_s16le", p])
        # mots (fusion des apostrophes)
        # un mot appartient au segment où il COMMENCE (tokens fusionnés d'abord : c + 'est -> c'est)
        # chaque mot va dans UN seul sous-segment : celui où il commence (les coupes internes d'une pause se
        # recollent bord à bord ; seule la 1re coupe d'un passage tolère un mot commencé un peu avant)
        if i in item_first:
            ok = lambda ws, we: (a - (0.02 if i in raw_first else 0.08) <= ws or we - a > 0.3)
        else:
            lo = segs[i - 1][2] - 0.04; ok = lambda ws, we, lo=lo: ws >= lo
        def clip_cut(ws, we, n=n):   # un mot qui commence dans une coupe et déborde après : il commence à la fin de la coupe
            for ca, cb in CUTS.get(n, []):
                if ca <= ws < cb < we: ws = cb
            return ws
        ws_ = [[max(ws, a), min(we, b), w] for ws, we, w in ((clip_cut(x, y), y, z) for x, y, z in merge_tokens(src_words(n))) if ok(ws, we) and ws < b - 0.04
               and (we - ws < 0.02 or not any(ca - 0.06 <= ws and we <= cb + 0.06 for ca, cb in CUTS.get(n, [])))]   # durée nulle = horodatage douteux : on garde   # seuls les mots entièrement coupés disparaissent
        for ws, we, w in ws_:
            w = FIX.get(w, w)
            if w and re.fullmatch(r"[?!.,…]+", w.strip()):
                if allw: allw[-1][2] += w.strip()
                continue
            if w: allw.append([t0 + (ws - a) / SPEED, t0 + (we - a) / SPEED, w, i, gi])
        t0 += nd
    tail = spec.get("tail", 0)
    if tail:   # fin muette : Léo reste à l'image le temps de lire l'appel à l'action (son remplacé par l'ambiance)
        n, a, b, gi = segs[-1]; z = 1.0 if gi % 2 == 0 else 1.12; nd = round(tail * FPS) / FPS
        p = f"{out}/tail2_{n}_{b:.2f}_{nd:.2f}_{gi % 2}.mkv"; parts.append(p)
        if not os.path.exists(p):
            vf = (f"scale={int(1080 * z)}:{int(1920 * z)}:flags=lanczos,crop=1080:1920:(iw-1080)/2:(ih-1920)/2.6,unsharp=5:5:0.55:3:3:0,"
                  "eq=contrast=1.07:saturation=1.1:gamma=0.97,colortemperature=temperature=5800:mix=0.5,"
                  f"setpts=(PTS-STARTPTS)/{SPEED},fps={FPS},tpad=stop_mode=clone:stop_duration={nd + 1:.3f},trim=duration={nd:.6f},setpts=PTS-STARTPTS,format=yuv420p")
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{b:.3f}", "-i", P.SOURCES[n], "-t", f"{nd * SPEED + 0.2:.3f}", "-vf", vf,
                 "-af", f"volume=0,apad,atrim=duration={nd:.6f},asetpts=PTS-STARTPTS",
                 "-ar", "48000", "-ac", "2", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-c:a", "pcm_s16le", p])
        t0 += nd
    T = t0
    # corrections en contexte (séquences de mots) définies dans le projet
    for pat, rep in getattr(P, "FIX_SEQ", []):
        L = len(pat)
        for i in range(len(allw) - L + 1):
            if all(norm(allw[i + j][2]) == pat[j] for j in range(L)):
                for j in range(L): allw[i + j][2] = rep[j]
    # un remplacement peut contenir plusieurs mots séparés par « | » (mots que Whisper a avalés)
    exp = []
    for x in allw:
        if "|" not in x[2]: exp.append(x); continue
        pp = x[2].split("|"); d = (x[1] - x[0]) / len(pp)
        for j, w in enumerate(pp): exp.append([x[0] + j * d, x[0] + (j + 1) * d, w, *x[3:]])
    allw = [x for x in exp if x[2]]
    open(f"{out}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    if os.environ.get("AUDIO_ONLY"):
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-vn", "-ar", "16000", "-ac", "1", f"{out}/check_audio.wav"]); print("audio:", f"{out}/check_audio.wav", f"{T:.1f}s"); print("mots:", " ".join(x[2] for x in allw)); return
    # 1b. recalage des mots sur l'audio réellement monté (re-transcription + attaques)
    seg_bounds = []; acc = 0.0
    for (n, a, b, _g) in segs:
        nd = round((b - a) / SPEED * FPS) / FPS; seg_bounds.append((acc, acc + nd)); acc += nd
    vo = f"{out}/voice16k.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-vn", "-ac", "1", "-ar", "16000", vo])
    allw = realign(allw, vo, out, seg_bounds)

    ART = {"un", "une", "le", "la", "les", "l", "des", "de", "du", "d", "mon", "ma", "mes", "ton", "ta", "se", "me", "à", "au", "ce", "cet", "cette", "sur", "en"}

    def find(trig, nth, anchor=False):
        idx = [i for i, x in enumerate(allw) if norm(x[2]) == trig or (len(trig) > 3 and (norm(x[2]).endswith(trig) or norm(x[2]).startswith(trig)))]
        if len(idx) <= nth: return None
        i = idx[nth]
        if anchor:  # un habillage arrive sur le groupe de mots (« un ENTRETIEN », « mon TÉLÉPHONE »), pas au milieu
            while i > 0 and norm(allw[i - 1][2]).rstrip("'") in ART and allw[i][0] - allw[i - 1][0] < 0.5 and allw[i - 1][3] == allw[i][3]:
                i -= 1
        return allw[i][0]

    # 2. habillages
    sfx = make_sfx(P.WORK); events = []  # (start, end, kind, data)
    for k, (trig, nth, dur, dark, lines) in enumerate(spec.get("full", [])):
        st = find(trig, nth)
        if st is None: print("!! introuvable", trig); continue
        events.append([max(0, st - 0.08), min(T, st - 0.08 + dur), "full", (dark, lines)])
    for k, (trig, nth, dur, what) in enumerate(spec.get("broll", [])):
        st = find(trig, nth, anchor=True)
        if st is None: print("!! introuvable", trig); continue
        # la carte doit être DÉJÀ posée quand le mot sort : son pop dure ~0.12 s, on anticipe de 0.22 s
        lead = 0.22 if V or what[0] == "type" else 0.10
        events.append([max(0, st - lead), min(T, st - lead + dur), "card", what])
    FX_LEAD = {"bigword": 0.06, "echo": 0.04, "streak": 0.60, "counter": 0.12, "checklist": 0.10, "black": 0.05, "chapter": 0.08, "call": 0.10, "glitch": 0.10, "beforeafter": -0.45, "stamp": 0.02, "doodle": 0.05, "kcard": 0.10}
    for trig, nth, dur, kind, prm in spec.get("fx", []):
        st = find(trig, nth, anchor=kind not in ("bigword", "echo"))
        if st is None: print("!! introuvable (fx)", trig); continue
        events.append([max(0, st - FX_LEAD[kind]), min(T, st - FX_LEAD[kind] + dur), "fx", (kind, prm)])
    for k, (trig, nth, dur, cs) in enumerate(spec.get("collage", [])):
        st = find(trig, nth, anchor=True)
        if st is None: print("!! introuvable (collage)", trig); continue
        events.append([max(0, st - 0.12), min(T, st - 0.12 + dur), "collage", cs])
    events.sort(key=lambda e: e[0])
    for i in range(len(events) - 1):
        if events[i][1] > events[i + 1][0]: events[i][1] = events[i + 1][0]
    events = [e for e in events if e[1] - e[0] > 0.35]
    emojis = []
    for trig, nth, ch in spec.get("emoji", []):
        st = find(trig, nth)
        if st is None: print("!! introuvable", trig); continue
        emojis.append((max(0, st - 0.10), min(T, st + 1.2), ch))

    zooms = []
    for trig, nth, dur in spec.get("zoom", []):
        st = find(trig, nth)
        if st is None: print("!! introuvable (zoom)", trig); continue
        zooms.append((max(0, st - 0.05), min(T, st - 0.05 + dur)))
    zooms = [z for z in zooms if not any(e[2] in ("full", "collage", "fx") and e[0] < z[1] and z[0] < e[1] for e in events)]

    # timeline lisible par le studio (page Claude) : ce que le moteur a réellement posé, et où
    def _lab(x):
        if isinstance(x, (list, tuple)): return " ".join(_lab(y) for y in x if isinstance(y, (str, list, tuple)))
        return x if isinstance(x, str) else ""
    tl = dict(name=os.path.basename(out), duration=round(T, 3), speed=SPEED,
              segments=[dict(src=n, a=round(a, 3), b=round(b, 3), t0=round(x0, 3), t1=round(x1, 3)) for (n, a, b, _g), (x0, x1) in zip(segs, seg_bounds)],
              words=[[round(w[0], 3), round(w[1], 3), w[2]] for w in allw], items=[])
    for track, lst in (("broll", spec.get("broll", [])), ("fx", spec.get("fx", [])), ("emoji", spec.get("emoji", [])), ("zoom", spec.get("zoom", [])), ("full", spec.get("full", [])), ("collage", spec.get("collage", []))):
        for idx, it in enumerate(lst):
            trig, nth = it[0], it[1]
            st = find(trig, nth, anchor=track in ("broll", "collage") or (track == "fx" and it[3] not in ("bigword", "echo")))
            if track == "emoji": kind, dur, prm, label = "emoji", 1.3, {"char": it[2]}, it[2]
            elif track == "fx": kind, dur, prm = it[3], it[2], it[4]; label = prm.get("text") or prm.get("title") or prm.get("name") or _lab([l[0] for l in prm.get("lines", [])]) or kind
            elif track == "broll": dur = it[2]; w = it[3]; kind = w[0]; prm = {"media": os.path.basename(w[1]) if w[0] in ("vid", "img") else ""}; label = prm["media"] or _lab(w[2]) or "carte"
            elif track == "zoom": kind, dur, prm, label = "zoom", it[2], {}, "zoom"
            else: kind, dur, prm, label = track, it[2], {}, track
            tl["items"].append(dict(track=track, idx=idx, kind=kind, trig=trig, nth=nth, dur=dur, label=str(label).replace("\n", " "),
                                    start=None if st is None else round(st, 3), params=json.loads(json.dumps(prm, default=str))))
    if spec.get("cta"):
        c0 = find(spec["cta_trig"], 0) if spec.get("cta_trig") else None
        tl["items"].append(dict(track="cta", idx=0, kind="cta", trig=spec.get("cta_trig", ""), nth=0, dur=None, label=spec["cta"], start=round((c0 - 0.1) if c0 is not None else max(0, T - 2.6), 3), params={}))
    json.dump(tl, open(f"{out}/timeline.json", "w"), ensure_ascii=False)
    if os.environ.get("TIMELINE_ONLY"): print("timeline:", f"{out}/timeline.json"); return

    overlays = []  # (path, start, end, x, y, still)
    audio_fx = []  # (path, start, vol)
    side = 0
    for k, (st, en, kind, data) in enumerate(events):
        d = en - st
        if kind == "fx":
            import motion as M
            M.GRADE = GRADES.get(spec.get("grade"), "null")
            fk, prm = data; clip = f"{out}/fx_{k}"; wk = f"{out}/fx_{k}_w"
            if fk == "bigword":
                M.bigword(clip + ".mp4", W, H, d, prm["text"], f"{out}/list.txt", st, FPS, prm.get("behind", True), color=prm.get("color", "white"), seed=k, work=wk)
                overlays.append((clip + ".mp4", st, en, 0, 0, False)); audio_fx.append((sfx["boom"], st, 0.45))
            elif fk == "echo":
                M.echo(clip + ".mp4", W, H, d, prm["text"], f"{out}/list.txt", st, FPS, seed=k, work=wk)
                overlays.append((clip + ".mp4", st, en, 0, 0, False)); audio_fx.append((sfx["boom"], st, 0.6))
            elif fk == "streak":
                M.streak(clip + ".mov", W, H, d, FPS, work=wk)
                overlays.append((clip + ".mov", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st, 0.35)); audio_fx.append((sfx["boom"], st + 0.05, 0.3))
            elif fk == "counter":
                M.counter(clip + ".mov", W, H, d, prm["from"], prm["to"], prm.get("label", ""), FPS, work=wk)
                overlays.append((clip + ".mov", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st - 0.05, 0.25))
            elif fk == "checklist":
                M.checklist(clip + ".mov", W, H, d, prm["title"], prm["items"], prm.get("done", "VALIDÉ"), FPS, work=wk)
                overlays.append((clip + ".mov", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st - 0.1, 0.25))
                for i in range(len(prm["items"])):   # petit « tic » à chaque case cochée
                    audio_fx.append((sfx["pop"], st + 0.45 + (len(prm["items"]) + i) * min(0.22, (d - 0.9) / max(1, 2 * len(prm["items"]))), 0.25))
            elif fk == "chapter":
                M.chapter(clip + ".mp4", W, H, d, prm["num"], prm["title"], f"{out}/list.txt", st, FPS, seed=k, work=wk)
                overlays.append((clip + ".mp4", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st - 0.08, 0.3)); audio_fx.append((sfx["boom"], st + 0.1, 0.35))
            elif fk == "call":
                M.incoming_call(clip + ".mov", W, H, d, prm["name"], prm.get("sub", "APPEL ENTRANT"), FPS, work=wk)
                overlays.append((clip + ".mov", st, en, 0, 0, False)); audio_fx.append((sfx["ring"], st, 0.22))
            elif fk == "glitch":
                M.glitch(clip + ".mp4", W, H, d, f"{out}/list.txt", st, FPS, seed=k, work=wk)
                overlays.append((clip + ".mp4", st, en, 0, 0, False)); audio_fx.append((sfx["glitch"], st, 0.3))
            elif fk == "stamp":
                M.stamp(clip + ".mov", W, H, d, prm["text"], prm.get("sub", ""), prm.get("color", "red"), prm.get("rot", -8), prm.get("cy"), FPS, work=wk)
                overlays.append((clip + ".mov", st, en, 0, 0, False)); audio_fx.append((sfx["boom"], st, 0.55))
            elif fk == "doodle":
                M.doodle(clip + ".mov", W, H, d, prm["items"], prm.get("color", "yellow"), FPS, work=wk)
                overlays.append((clip + ".mov", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st, 0.18))
            elif fk == "kcard":
                M.kcard(clip + ".mp4", W, H, d, prm["lines"], prm.get("bg", "yellow"), prm.get("kicker", ""), FPS, work=wk)
                overlays.append((clip + ".mp4", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st - 0.2, 0.3)); audio_fx.append((sfx["boom"], st + 0.05, 0.4))
            elif fk == "beforeafter":
                M.before_after(clip + ".mp4", W, H, d, tuple(prm["before"]), tuple(prm["after"]), FPS, work=wk)
                overlays.append((clip + ".mp4", st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st - 0.15, 0.35)); audio_fx.append((sfx["boom"], st + 0.05, 0.3))
            elif fk == "black":
                overlays.append((M.black(clip + ".png", W, H), st, en, 0, 0, True))
        elif kind == "collage":
            from collage import collage_clip, paper_sfx
            if "paper" not in sfx: sfx["paper"] = paper_sfx(f"{P.WORK}/sfx_paper.wav")
            clip = f"{out}/collage_{k}.mp4"
            collage_clip(clip, W, H, d, data, ANTON, FPS, live_src=(f"{out}/list.txt", st), workdir=f"{out}/collage_{k}_w")
            overlays.append((clip, st, en, 0, 0, False)); audio_fx.append((sfx["paper"], st, 0.5)); audio_fx.append((sfx["whoosh"], st - 0.18, 0.22))
        elif kind == "full":
            dark, lines = data
            img = type_card(W, H, dark, lines, center_y=int(H * (0.40 if V else 0.42)), scale=1.0 if V else 0.62)
            p = f"{out}/full_{k}.png"; img.save(p)
            overlays.append((p, st, en, 0, 0, True)); audio_fx.append((sfx["boom"], st, 0.55)); audio_fx.append((sfx["whoosh"], st - 0.25, 0.22))
        elif (not V or spec.get("broll_full")) and data[0] in ("vid", "img"):
            # 16:9 : B-roll plein écran (norme YouTube), la voix continue dessous
            clip = f"{out}/full_broll_{k}.mp4"
            if data[0] == "vid":
                run(["ffmpeg", "-v", "error", "-y", "-ss", "0.5", "-i", data[1], "-t", f"{d:.3f}", "-vf",
                     f"scale={int(W * 1.08)}:{int(H * 1.08)}:force_original_aspect_ratio=increase,crop={int(W * 1.08)}:{int(H * 1.08)}:(iw-{int(W * 1.08)})*{(data[2] if len(data) > 2 else (0.5, 0.4))[0]}:(ih-{int(H * 1.08)})*{(data[2] if len(data) > 2 else (0.5, 0.4))[1]},"
                     f"zoompan=z='1+0.06*on/{max(2, int(d * FPS))}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS}" + (f",{GRADES[spec['grade']]}" if spec.get("grade") in GRADES else "") + ",format=yuv420p",
                     "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast", clip])
            else:
                nfr = max(2, int(d * FPS))
                run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", data[1], "-t", f"{d:.3f}", "-vf",
                     f"scale=2400:1350:force_original_aspect_ratio=increase,crop=2400:1350,zoompan=z='1+0.08*on/{nfr}':d=1:s=1920x1080:fps={FPS},format=yuv420p",
                     "-c:v", "libx264", "-crf", "16", "-preset", "fast", clip])
            overlays.append((clip, st, en, 0, 0, False)); audio_fx.append((sfx["whoosh"], st - 0.15, 0.28))
        else:
            cw, ch = (760, 500) if V else (620, 410)
            fx, fy = data[2] if len(data) > 2 and isinstance(data[2], tuple) else (0.5, 0.45)
            if data[0] == "vid":
                fdir = f"{out}/vid_{k}"; os.makedirs(fdir, exist_ok=True)
                run(["ffmpeg", "-v", "error", "-y", "-ss", "0.5", "-i", data[1], "-t", f"{d + 0.2:.3f}", "-vf",
                     f"fps={FPS},scale={cw * 2}:{ch * 2}:force_original_aspect_ratio=increase,crop={cw}:{ch}:(iw-{cw})*{fx}:(ih-{ch})*{fy}", f"{fdir}/%04d.jpg"])
                content = [Image.open(f"{fdir}/{f}").convert("RGB") for f in sorted(os.listdir(fdir))]; kb = True
            elif data[0] == "img":
                content = Image.open(data[1]).convert("RGB"); kb = True
                content = cover(content, int(cw * 1.1), int(ch * 1.1), 1.0, *(data[2] if len(data) > 2 else (0.5, 0.45)))
            else:
                _, dark, lines = data
                content = type_card(cw, ch, dark, lines, scale=0.78); kb = False
            ang = [-3.5, 2.5, -2, 3][k % 4]
            mov, mw, mh = float_card_mov(f"{out}/card_{k}", content, cw, ch, d, ang, kb)
            if V: x, y = (W - mw) // 2, 330 - mh // 2   # au-dessus des yeux, sous le titre
            else:
                x = (400 - mw // 2) if side % 2 == 0 else (1520 - mw // 2); y = 430 - mh // 2; side += 1
            overlays.append((mov, st, en, x, y, False)); audio_fx.append((sfx["whoosh"], st - 0.12, 0.28))
    for k, (st, en, ch) in enumerate(emojis):
        size = 170 if V else 130
        mov, C = emoji_mov(f"{out}/emoji_{k}", ch, size, en - st)
        x, y = ((820, 1040) if V else (1300, 760))
        overlays.append((mov, st, en, x - C // 2, y - C // 2, False)); audio_fx.append((sfx["pop"], st, 0.35))

    # 3. sous-titres (Anton, mot à mot)
    KC = {"yellow": "&H00D6FF&", "red": "&H2323E2&"}[spec.get("keycol", "red")]
    pages = []; g = []
    for w in allw:
        if g and (w[4] != g[-1][4] or w[0] - g[-1][1] > 0.6): pages.append(g); g = []
        g.append(w)
        if len(g) >= 4 or re.search(r"[.?!…]$", w[2]) or len(" ".join(x[2] for x in g)) > 20 or (len(g) >= 2 and w[2].endswith(",")):
            pages.append(g); g = []
    if g: pages.append(g)
    if V:
        pos = "\\an1\\pos(80,1250)"; small, big = 84, 150
    else:
        pos = "\\an2\\pos(960,1035)"; small, big = 66, 126
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           f"Style: Cap,Anton,{big},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,3,4,1,0,0,0,1",
           f"Style: Tag,Anton,{78 if V else 48},&H00FFFFFF,&H00FFFFFF,&H002323E2,&H002323E2,0,0,0,0,100,100,2,0,3,16,0,8,0,0,{150 if V else 50},1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    # bandeau titre / CTA : au-dessus des sous-titres en bandeau, hors de la zone où Insta affiche légende, pseudo et boutons (bas ~25 %)
    tagpos = ("{\\an2\\pos(540,1215)}" if spec.get("caps") == "box" else "{\\an8\\pos(540,1290)}") if V else ""   # 9:16 : sur la poitrine, libre (pas sous les cartes B-roll ni l'interface Insta)
    if spec.get("title"):
        ass.append(f"Dialogue: 3,{ts(0.05)},{ts(2.6)},Tag,,0,0,0,,{{\\fad(100,250)}}{tagpos}{spec['title']}")
    if spec.get("cta"):
        c0 = find(spec["cta_trig"], 0) if spec.get("cta_trig") else None
        c0 = c0 - 0.1 if c0 is not None else max(0, T - 2.6)
        ass.append(f"Dialogue: 3,{ts(c0)},{ts(T)},Tag,,0,0,0,,{{\\fad(150,0)}}{tagpos}{spec['cta']}")

    def on_full(t):
        return any(e[2] == "full" and e[0] <= t < e[1] for e in events)

    if spec.get("caps") == "box":
        # karaoké en bandeau (réf. Red Sun) : groupe de 1-3 mots, le mot prononcé passe en noir dans un bandeau blanc
        fsz = 104 if V else 74; cyc = 1330 if V else 960
        # libass dimensionne la police sur (ascent + descent), PIL sur le cadratin : on mesure à la taille réellement rendue
        _f1 = ImageFont.truetype(f"{HERE}/Montserrat-ExtraBold.ttf", 1000); _a, _d = _f1.getmetrics()
        fnt = ImageFont.truetype(f"{HERE}/Montserrat-ExtraBold.ttf", max(8, int(fsz * 1000 / (_a + _d) * 0.764))); sp = fnt.getlength(" ") * 0.85 + 16   # 0.764 : mesuré sur le rendu libass
        ass.insert(ass.index("[Events]") - 1, f"Style: BxOff,Montserrat ExtraBold,{fsz},&H00F2F2F2,&H00F2F2F2,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,2,3,7,0,0,0,1")
        ass.insert(ass.index("[Events]") - 1, f"Style: BxOn,Montserrat ExtraBold,{fsz},&H00121212,&H00121212,&H00F2F2F2,&H00000000,0,0,0,0,100,100,0,0,3,9,0,7,0,0,0,1")
        bpages = []; g = []
        for w in allw:
            if g and (w[4] != g[-1][4] or w[0] - g[-1][1] > 0.5): bpages.append(g); g = []
            g.append(w)
            if len(g) >= 3 or re.search(r"[.?!…,]$", w[2]) or len(" ".join(x[2] for x in g)) > 16: bpages.append(g); g = []
        if g: bpages.append(g)
        for pi, g in enumerate(bpages):
            nxt = bpages[pi + 1][0][0] if pi + 1 < len(bpages) else T
            end = min(max(g[-1][1] + 0.2, g[0][0] + 0.45), nxt) - LEAD
            words = [w[2].upper().rstrip(",.") for w in g]
            wid = [fnt.getlength(x) for x in words]; tot = sum(wid) + sp * (len(words) - 1)
            xs = []; x = (W - tot) / 2
            for wd in wid: xs.append(x); x += wd + sp
            for j in range(len(g)):
                s0 = g[j][0] - LEAD; e0 = (g[j + 1][0] - LEAD) if j + 1 < len(g) else end
                if e0 - s0 < 0.03: continue
                for i, wtxt in enumerate(words):
                    stl = "BxOn" if i == j else "BxOff"
                    ass.append(f"Dialogue: 2,{ts(s0)},{ts(e0)},{stl},,0,0,0,,{{\\an4\\pos({xs[i]:.0f},{cyc})}}{wtxt}")
    for pi, g in enumerate(pages if spec.get("caps") != "box" else []):
        nxt = pages[pi + 1][0][0] if pi + 1 < len(pages) else T
        end = min(max(g[-1][1] + 0.25, g[0][0] + 0.5), nxt)
        words = [w[2].upper().rstrip(",.") for w in g]
        nb = 1
        if len(g) >= 2 and len(words[-1]) <= 3 and norm(g[-2][2]) not in STOP: nb = 2
        if len(g) == 1: nb = 1
        top_i = list(range(len(g) - nb)); bot_i = list(range(len(g) - nb, len(g)))
        keyi = [i for i in range(len(g)) if norm(g[i][2]) in KEY or norm(g[i][2]).split("'")[-1] in KEY]
        keyi = keyi[-1:]  # un seul mot clé par écran
        for j in range(len(g)):
            s = g[j][0] - LEAD; e = (g[j + 1][0] - LEAD) if j + 1 < len(g) else end - LEAD
            if e - s < 0.04: continue
            paper = any(ev[2] == "collage" and ev[0] <= s + 0.02 < ev[1] and (ev[3].get("subject") or ("",))[0] != "live" for ev in events)  # sur Léo détouré : sous-titres blancs habituels

            def tok(i, glow=False):
                vis = i <= j; isk = i in keyi
                if glow:
                    if isk and vis: return f"{{\\1a&HFF&\\3a&H30&\\4a&HFF&\\bord14\\blur16\\3c{KC}}}{words[i]}"
                    return f"{{\\alpha&HFF&}}{words[i]}"
                col = KC if isk else "&HFFFFFF&"
                if paper: col = "&H2D28C8&" if isk else "&H171A1D&"   # sur le papier crème : encre noire, mot clé rouge, sans contour
                return f"{{\\alpha&H{'00' if vis else 'FF'}&\\c{col}}}{words[i]}"
            for glow in (False, True):
                top = " ".join(tok(i, glow) for i in top_i)
                bot = " ".join(tok(i, glow) for i in bot_i)
                txt = (f"{{\\fs{small}}}{top}\\N" if top_i else "") + f"{{\\fs{big}}}{bot}"
                if paper: txt = "{\\bord0\\shad0}" + txt
                pop = "\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)" if j == 0 else ""
                if glow and paper: continue
                if glow and not any(i in keyi and i <= j for i in range(len(g))): continue
                ass.append(f"Dialogue: {1 if glow else 2},{ts(s)},{ts(e)},Cap,,0,0,0,,{{{pos}{pop}}}{txt}")
    open(f"{out}/subs.ass", "w").write("\n".join(ass) + "\n")

    # 4. audio : voix traitée + bruitages, normalisation -14 LUFS en 2 passes
    # nettoyage : respirations / bruits ENTRE les mots atténués de 18 dB. Double sécurité : on ne touche
    # jamais une trame dont l'énergie ressemble à de la parole (au cas où un mot serait mal horodaté).
    gate = f"{out}/gate.wav"; sr = 48000; floor = 10 ** (-24 / 20)
    import wave
    with wave.open(vo) as wf: x = np.frombuffer(wf.readframes(wf.getnframes()), "<i2").astype(np.float32) / 32768
    nf = len(x) // 160; db = 20 * np.log10(np.sqrt((x[:nf * 160].reshape(nf, 160) ** 2).mean(1)) + 1e-9)
    gap = np.ones(nf, bool)
    for w in allw: gap[max(0, int((w[0] - 0.07) * 100)):int((w[1] + 0.09) * 100)] = False
    sp = np.median(db[~gap]) if (~gap).any() else -30
    keep = ~gap | (db > sp - 12)
    keep = np.convolve(keep.astype(float), np.ones(13), mode="same") > 0      # ±60 ms autour de tout ce qui est gardé
    print(f"   nettoyage : {100 * (~keep).mean():.0f}% du temps atténué (respirations/bruits)", flush=True)
    env = np.repeat(np.where(keep, 1.0, floor).astype(np.float32), 480)
    env = np.concatenate([env, np.ones(int(T * sr) + sr - len(env), np.float32)]) if len(env) < int(T * sr) + sr else env
    k_ = np.hanning(int(0.03 * sr)); env = np.convolve(env, k_ / k_.sum(), mode="same").astype(np.float32)
    with wave.open(gate, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((np.clip(env, 0, 1) * 32767).astype("<i2").tobytes())
    # « meubler » : là où le bruit est atténué, on glisse le silence naturel de la pièce (pris dans les rushs),
    # pour qu'aucune coupe ne tombe dans un trou numérique. Boucle avec fondus de 120 ms.
    vo48 = f"{out}/voice48k.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-vn", "-ac", "1", "-ar", "48000", vo48])
    with wave.open(vo48) as wf: y = np.frombuffer(wf.readframes(wf.getnframes()), "<i2").astype(np.float32) / 32768
    win = int(0.6 * sr); hop = int(0.05 * sr)
    rms = [np.sqrt((y[i:i + win] ** 2).mean()) for i in range(0, max(1, len(y) - win), hop)]
    i0 = int(np.argmin(rms)) * hop; tone = y[i0:i0 + win].copy(); xf = int(0.12 * sr)
    fade = np.linspace(0, 1, xf, dtype=np.float32); bed = np.zeros(len(env), np.float32); pos = 0
    while pos < len(bed):
        seg = tone.copy(); seg[:xf] *= fade; seg[-xf:] *= fade[::-1]
        L = min(len(seg), len(bed) - pos); bed[pos:pos + L] += seg[:L]; pos += win - xf
    fill = bed * (1 - np.clip(env, 0, 1)) * 0.9
    fillp = f"{out}/roomtone_fill.wav"
    with wave.open(fillp, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((np.clip(fill, -1, 1) * 32767).astype("<i2").tobytes())
    mix = f"{out}/mix.wav"
    ins = ["-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-i", gate, "-i", fillp]
    # nettoyage : anti-clics (bouche, chocs), débruiteur de voix léger (RNNoise, mélangé à 70 % pour garder le naturel)
    clean = "adeclick=w=55:o=75," + (f"arnndn=m={DENOISE}:mix=0.7," if os.path.exists(DENOISE) else "")
    fc = [f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo[g];[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
          f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo[rt];"
          f"[a0][g]amultiply[ag];[ag][rt]amix=inputs=2:normalize=0:duration=first,{clean}{VOICE}[v]"]; labels = ["[v]"]
    for k, (p, st, vol) in enumerate(audio_fx):
        ins += ["-i", p]; dl = int(max(0, st) * 1000)
        fc.append(f"[{k + 3}:a]volume={vol},adelay={dl}|{dl}[f{k}]"); labels.append(f"[f{k}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first[m]")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[m]", "-vn", "-ar", "48000", "-t", f"{T:.3f}", mix])
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
    final_a = f"{out}/final.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", mix, "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
         "-ar", "48000", final_a])

    # 5. vidéo finale
    ins = ["-f", "concat", "-safe", "0", "-i", f"{out}/list.txt"]; fc = []
    if V:
        fc.append(f"[0:v]{GRADES.get(spec.get('grade'), 'null')}[b0]")
    else:
        fc.append("[0:v]split[a][b];[a]scale=1920:3414,crop=1920:1080,gblur=sigma=40,eq=brightness=-0.12:saturation=0.8[bg];"
                  "[b]crop=1080:1350:0:(ih-1350)*0.3,scale=864:1080[fg];[bg][fg]overlay=(W-w)/2:0[b0]")
    last = "b0"
    if zooms:
        zf = 1.16; en_ = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in zooms)
        fc.append(f"[b0]split[bz0][bz1];[bz1]crop=iw/{zf}:ih/{zf}:(iw-iw/{zf})/2:(ih-ih/{zf})*0.3,scale={W}:{H}:flags=lanczos[zz];"
                  f"[bz0][zz]overlay=0:0:enable='{en_}'[bzz]"); last = "bzz"
    for k, (p, st, en, x, y, still) in enumerate(overlays):
        if still: ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{en - st:.3f}", "-i", p]
        else: ins += ["-i", p]
        fc.append(f"[{k + 1}:v]setpts=PTS-STARTPTS+{st:.3f}/TB[o{k}]")
        fc.append(f"[{last}][o{k}]overlay={x}:{y}:eof_action=pass:enable='between(t,{st:.3f},{en:.3f})'[l{k}]"); last = f"l{k}"
    fc.append(f"[{last}]ass={out}/subs.ass:fontsdir={HERE}[vout]")
    ins += ["-i", final_a]
    final = f"{P.OUT}/{name}.mp4"; os.makedirs(P.OUT, exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", f"{len(overlays) + 1}:a",
         "-t", f"{T:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-level", "4.2", "-maxrate", "14M", "-bufsize", "28M",
         "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    print(f"{name}: {T:.1f}s, {len(events)} habillages, {len(emojis)} emojis, {len(zooms)} zooms -> {final}", flush=True)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("projet", sys.argv[1]); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
    for name in (sys.argv[2:] or P.OUTPUTS):
        build(P, name, P.OUTPUTS[name])
