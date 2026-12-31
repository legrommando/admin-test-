"""Scènes « motion paper collage » façon Valeknoraje.

Fond papier crème avec ombre de store, soleil rouge à l'encre, sujets découpés aux ciseaux (bord papier + ombre portée),
couleurs « imprimées » (désaturées, chaudes, grain), étiquettes en papier déchiré scotchées, animation stop-motion
(12 dessins/s, léger tremblement d'une image à l'autre).

Sujets possibles (clé « subject » de la spec) :
  ("cut", video, "human"|"obj")  sujet d'un B-roll détouré image par image (rembg)
  ("photo", video)               B-roll imprimé façon polaroid, scotché (pour les plans qu'on ne peut pas détourer)
  ("live",)                      Léo lui-même, détouré en direct sur le montage (MediaPipe : visage + corps + vêtements)
  None                           scène purement typographique (bigtext)
"""
import math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance

CREAM = (236, 230, 218)
INK = (29, 26, 23)
RED = (200, 40, 45)
PAPER = (247, 243, 233)
DRAW_FPS = 12
SEG_MODEL = "/opt/montage/selfie_multiclass.tflite"


# ---------- matières ----------
def paper_bg(W, H, seed=0):
    rng = np.random.default_rng(seed)
    base = np.ones((H, W, 3), np.float32) * np.array(CREAM, np.float32)
    n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    n = np.array(Image.fromarray(((n * 18) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) - 128
    base += n[..., None] * 0.35
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = (xx * 0.55 + yy) / (max(W, H) / 7.5)
    base *= (1 - 0.075 * ((np.sin(d * math.pi) * 0.5 + 0.5) ** 3))[..., None]       # ombre de store
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
    base *= (1 - 0.32 * np.clip(r - 0.25, 0, 1))[..., None]                            # vignette
    return Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert("RGBA")


def rough_circle(size, color, seed=0):
    rng = random.Random(seed)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pts = [(size / 2 + size / 2 * (0.97 + 0.03 * rng.random()) * math.cos(2 * math.pi * k / 140),
            size / 2 + size / 2 * (0.97 + 0.03 * rng.random()) * math.sin(2 * math.pi * k / 140)) for k in range(140)]
    ImageDraw.Draw(im).polygon(pts, fill=color + (255,))
    a = np.array(im); a[..., :3] = np.clip(a[..., :3] + np.random.default_rng(seed).normal(0, 9, a.shape[:2])[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(a)


def printed(rgba, amt=1.0):
    """Couleurs « imprimées » : désaturées, contrastées, chaudes, grain. amt 0 = couleurs naturelles (grain léger seul), 1 = imprimé plein."""
    a = rgba.getchannel("A")
    if amt < 1.0:
        nat = np.array(rgba.convert("RGB"), np.float32)
        full = np.array(printed(rgba, 1.0).convert("RGB"), np.float32)
        mix = nat * (1 - amt) + full * amt
        mix += np.random.default_rng(2).normal(0, 3, mix.shape[:2])[..., None] * (1 - amt)
        out = Image.fromarray(mix.clip(0, 255).astype(np.uint8)).convert("RGBA"); out.putalpha(a)
        return out
    rgb = ImageEnhance.Contrast(ImageEnhance.Color(rgba.convert("RGB")).enhance(0.6)).enhance(1.2)
    rgb = ImageOps.posterize(rgb, 5)
    arr = np.array(rgb, np.float32) * np.array([1.04, 1.0, 0.9], np.float32)
    arr += np.random.default_rng(1).normal(0, 6, arr.shape[:2])[..., None]
    out = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA"); out.putalpha(a)
    return out


def drop_shadow(layer, dx=9, dy=15, blur=10, op=0.42):
    W, H = layer.size; out = Image.new("RGBA", (W + 30, H + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", layer.size, (25, 18, 12, 0)); sh.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op)))
    out.alpha_composite(sh, (dx + 6, dy + 6)); out.alpha_composite(layer, (6, 6))
    return out


def paper_cut(rgba, border=8, seed=0):
    """Sujet découpé aux ciseaux : bord papier irrégulier + ombre portée."""
    a = rgba.getchannel("A").point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(0.7))
    pad = border * 3 + 4
    W, H = rgba.width + 2 * pad, rgba.height + 2 * pad
    A = Image.new("L", (W, H), 0); A.paste(a, (pad, pad))
    edge = A.point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MaxFilter(border * 2 + 1))
    e = np.array(edge, np.float32)
    jit = np.array(Image.fromarray((np.random.default_rng(seed).random((H // 7 + 1, W // 7 + 1)) * 255).astype(np.uint8)).resize((W, H)), np.float32)
    edge = Image.fromarray(np.where((e > 0) & (jit < 38), 0, e).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    layer = Image.new("RGBA", (W, H), PAPER + (0,)); layer.putalpha(edge)
    subj = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s2 = rgba.copy(); s2.putalpha(a); subj.paste(s2, (pad, pad))
    layer.alpha_composite(subj)
    return drop_shadow(layer)


def polaroid(rgb, w, h, seed=0, pa=1.0):
    rng = random.Random(seed)
    ph = printed(ImageOps.fit(rgb.convert("RGB"), (w, h), Image.LANCZOS).convert("RGBA"), pa)
    b, bb = int(w * 0.045), int(w * 0.15)
    card = Image.new("RGBA", (w + 2 * b, h + b + bb), PAPER + (255,)); card.alpha_composite(ph, (b, b))
    tape = Image.new("RGBA", (int(w * 0.32), int(w * 0.09)), (238, 228, 198, 175)).rotate(rng.choice([-6, 5]), expand=True, resample=Image.BICUBIC)
    out = Image.new("RGBA", (card.width, card.height + tape.height // 2), (0, 0, 0, 0)); out.alpha_composite(card, (0, tape.height // 2))
    out.alpha_composite(tape, ((card.width - tape.width) // 2, 0))
    return drop_shadow(out)


def torn_strip(lines, font_path, red_bg=False, minw=0, seed=0):
    """Étiquette en papier déchiré + scotch. lines = [(texte, taille, "fg"|"red")]."""
    rng = random.Random(seed); items = []
    for txt, size, col in lines:
        f = ImageFont.truetype(font_path, size); bb = f.getbbox(txt); items.append((txt, f, col, bb))
    gap = 14
    h = sum(bb[3] - bb[1] for *_, bb in items) + gap * (len(items) - 1) + 64
    w = max(minw, max(bb[2] - bb[0] for *_, bb in items) + 84)
    im = Image.new("RGBA", (w, h + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    top = [(x, 15 + rng.randint(-8, 8)) for x in range(0, w + 1, 16)]
    bot = [(x, h + 15 + rng.randint(-8, 8)) for x in range(w, -1, -16)]
    d.polygon(top + bot, fill=(RED if red_bg else PAPER) + (255,))
    y = 15 + 32
    for txt, f, col, bb in items:
        c = PAPER if red_bg else (RED if col == "red" else INK)
        d.text(((w - (bb[2] - bb[0])) // 2 - bb[0], y - bb[1]), txt, font=f, fill=c); y += bb[3] - bb[1] + gap
    tape = Image.new("RGBA", (130, 40), (238, 228, 198, 170)).rotate(rng.choice([-24, 21]), expand=True, resample=Image.BICUBIC)
    im.alpha_composite(tape, (rng.choice([-14, w - 116]), -8))
    return drop_shadow(im, 7, 11, 7, 0.35)


def big_first(spec):
    return bool(spec.get("bigtext"))


def ease_out_back(t, s=1.6):
    t = min(max(t, 0), 1) - 1
    return t * t * ((s + 1) * t + s) + 1


def fit(im, maxw, maxh):
    s = min(maxw / im.width, maxh / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


# ---------- extraction des sujets ----------
def video_frames(path, ss, dur, fps, outdir, scale_w=720):
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir): os.remove(f"{outdir}/{f}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", path, "-t", f"{dur:.3f}", "-vf", f"fps={fps},scale='min({scale_w},iw)':-2",
                    f"{outdir}/%04d.png"], check=True)
    return [Image.open(f"{outdir}/{f}").convert("RGB") for f in sorted(os.listdir(outdir)) if f.endswith(".png")]


_rembg = {}


def rembg_cut(frames, kind):
    from rembg import remove, new_session
    name = "u2net_human_seg" if kind == "human" else "isnet-general-use"
    if name not in _rembg: _rembg[name] = new_session(name)
    return [remove(f, session=_rembg[name]) for f in frames]


def person_cut(frames):
    """Léo détouré (visage + corps + vêtements ; le miroir derrière lui et les cheveux/accessoires sont exclus)."""
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=SEG_MODEL), output_confidence_masks=True))
    out = []
    for f in frames:
        arr = np.array(f)
        m = [np.squeeze(c.numpy_view()) for c in seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=arr)).confidence_masks]
        a = (np.clip((m[2] + m[3] + m[4] - 0.3) / 0.4, 0, 1) * 255).astype(np.uint8)
        o = f.convert("RGBA"); o.putalpha(Image.fromarray(a).filter(ImageFilter.GaussianBlur(1.0))); out.append(o)
    return out


def main_crop(frames, pad=6):
    """Garde la plus grosse forme de chaque image (vire les bouts parasites) et recadre dessus."""
    from scipy import ndimage
    out = []
    for f in frames:
        a = np.array(f.getchannel("A")) > 120
        lab, n = ndimage.label(a)
        if n == 0: out.append(f); continue
        sizes = ndimage.sum(a, lab, range(1, n + 1)); keep = lab == (1 + int(np.argmax(sizes)))
        al = np.array(f.getchannel("A")); al[~ndimage.binary_dilation(keep, iterations=3)] = 0
        g = f.copy(); g.putalpha(Image.fromarray(al))
        ys, xs = np.where(keep)
        out.append(g.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), xs.max() + pad, ys.max() + pad)))
    return out


def union_crop(frames):
    boxes = [f.getchannel("A").point(lambda v: 255 if v > 120 else 0).getbbox() for f in frames]
    boxes = [b for b in boxes if b]
    if not boxes: return frames
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    return [f.crop(box) for f in frames]


# ---------- rendu ----------
def collage_clip(out_mp4, W, H, dur, spec, font_path, fps=30, live_src=None, workdir=None):
    """live_src = (list.txt du montage, début en s) pour le mode « live »."""
    V = H > W; seed = spec.get("seed", 0); rng = random.Random(seed)
    work = workdir or (out_mp4 + "_w"); os.makedirs(work, exist_ok=True)
    subj = spec.get("subject"); live = bool(subj and subj[0] == "live"); pa = spec.get("print", 1.0)
    dfps = 24 if live else DRAW_FPS                       # Léo parle : 24 i/s pour la synchro labiale
    nd = max(2, int(round(dur * dfps)))
    bg = paper_bg(W, H, seed)
    sun = rough_circle(int(W * 0.74) if V else int(H * 0.80), RED, seed) if spec.get("sun", True) else None
    sun_c = (W // 2, int(H * 0.355)) if V else (int(W * 0.34), int(H * 0.47))
    # zone sujet (9:16 : au-dessus des sous-titres, qui occupent ~950-1250 px)
    maxw, maxh = (W * 0.86, H * 0.325) if V else (W * 0.44, H * 0.80)
    frames = []
    if subj:
        if subj[0] == "live":
            lst, t0 = live_src
            d = f"{work}/live"; os.makedirs(d, exist_ok=True)
            for f in os.listdir(d): os.remove(f"{d}/{f}")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}",
                            "-vf", f"fps={dfps},scale=720:-2", f"{d}/%04d.png"], check=True)
            raw = [Image.open(f"{d}/{f}").convert("RGB") for f in sorted(os.listdir(d))]
            cut = union_crop(person_cut(raw))
            maxw, maxh = (W * 0.92, H * 0.62) if V else (W * 0.46, H * 0.92)
            frames = [paper_cut(printed(fit(c, maxw, maxh), pa), 9, seed) for c in cut]
        elif subj[0] == "cut":
            raw = video_frames(subj[1], spec.get("ss", 0.5), dur, DRAW_FPS, f"{work}/src")
            cut = main_crop(rembg_cut(raw, subj[2]))
            # taille constante d'une image à l'autre : on cale sur la hauteur médiane du sujet
            hs = sorted(c.height for c in cut); ws = sorted(c.width for c in cut)
            sc = min(maxw / ws[len(ws) // 2], maxh / hs[len(hs) // 2])
            frames = [paper_cut(printed(c.resize((max(1, int(c.width * sc)), max(1, int(c.height * sc))), Image.LANCZOS), pa), 8, seed) for c in cut]
        elif subj[0] == "photo":
            raw = video_frames(subj[1], spec.get("ss", 0.5), dur, DRAW_FPS, f"{work}/src", 900)
            pw, ph = (int(W * 0.62), int(W * 0.62 * 0.80)) if V else (int(H * 0.62), int(H * 0.62 * 0.75))
            fx = spec.get("focus", (0.5, 0.45))
            frames = [polaroid(ImageOps.fit(r, (pw, ph), Image.LANCZOS, centering=fx), pw, ph, seed, pa) for r in raw]
    label = None
    if spec.get("label"):
        lines = [(t, int(sz * (0.74 if V and not big_first(spec) else 1.0)), c) for t, sz, c in spec["label"]]
        label = torn_strip(lines, font_path, spec.get("label_red", False), int(W * (0.5 if V else 0.3)), seed)
        if label.width > W * (0.9 if V else 0.46): label = fit(label, W * (0.9 if V else 0.46), H)
    big = None
    if spec.get("bigtext"):
        t, col = spec["bigtext"]; f = ImageFont.truetype(font_path, int(H * (0.27 if V else 0.5)))
        bb = f.getbbox(t); big = Image.new("RGBA", (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (0, 0, 0, 0))
        ImageDraw.Draw(big).text((20 - bb[0], 20 - bb[1]), t, font=f, fill=(RED if col == "red" else PAPER if sun else INK) + (255,))
        big = drop_shadow(big, 6, 10, 6, 0.3)
    fdir = f"{work}/frames"; os.makedirs(fdir, exist_ok=True)
    for f in os.listdir(fdir): os.remove(f"{fdir}/{f}")
    motion = spec.get("motion", "up"); jit = (0, 0, 0.0)
    for k in range(nd):
        t = k / dfps
        if k % max(1, dfps // DRAW_FPS) == 0: jit = (rng.randint(-4, 4), rng.randint(-4, 4), rng.uniform(-1.1, 1.1))   # « boil » stop-motion
        jx, jy, jr = jit
        fr = bg.copy()
        if sun is not None:
            s = 0.5 + 0.5 * ease_out_back(t / 0.22)
            sp = sun.resize((max(2, int(sun.width * s)), max(2, int(sun.height * s))), Image.BICUBIC)
            fr.alpha_composite(sp, (sun_c[0] - sp.width // 2, sun_c[1] - sp.height // 2))
        if big is not None:
            bs = 0.6 + 0.4 * ease_out_back((t - 0.04) / 0.22)
            bi = big.resize((max(2, int(big.width * bs)), max(2, int(big.height * bs))), Image.BICUBIC).rotate(jr * 0.6, expand=True, resample=Image.BICUBIC)
            fr.alpha_composite(bi, (sun_c[0] - bi.width // 2 + jx, sun_c[1] - bi.height // 2 + jy))
        def draw_subject():
            if frames:
                sf = frames[min(len(frames) - 1, int(t * (dfps if live else DRAW_FPS)))]
                p = ease_out_back(t / 0.28)
                sf = sf.rotate(jr + (spec.get("tilt", 0)), expand=True, resample=Image.BICUBIC)
                if V:
                    bx = (W - sf.width) // 2
                    by = H - sf.height + 20 if live else (int(H * 0.365 - sf.height / 2) if subj[0] == "photo" else int(H * 0.54) - sf.height)
                else:
                    bx = int(sun_c[0] - sf.width / 2); by = H - sf.height + 20 if live else int(H * 0.50 - sf.height / 2)
                if motion == "up": ox, oy = 0, int((1 - p) * H * (0.18 if live else 0.55))
                elif motion == "fall": ox, oy = 0, int(-(1 - p) * H * 0.55)
                else: ox, oy = int((1 - p) * W * 0.8), 0
                fr.alpha_composite(sf, (bx + ox + jx, by + oy + jy))
        def draw_label():
            if label is not None and t >= 0.10:
                ls = 1.0 + 0.4 * (1 - ease_out_back((t - 0.10) / 0.18))
                lb = label.resize((max(2, int(label.width * ls)), max(2, int(label.height * ls))), Image.BICUBIC).rotate(spec.get("label_rot", -3) + jr * 0.4, expand=True, resample=Image.BICUBIC)
                if V:
                    lx = (W - lb.width) // 2
                    ly = (int(H * 0.50) - lb.height // 2) if big is not None else 70
                else: lx, ly = int(W * 0.73 - lb.width / 2), int(H * 0.42 - lb.height / 2)
                fr.alpha_composite(lb, (lx + jx // 2, max(0, ly + jy // 2)))
        if subj and subj[0] == "cut": draw_label(); draw_subject()   # le sujet découpé passe DEVANT l'étiquette (tête jamais cachée)
        else: draw_subject(); draw_label()
        fr.convert("RGB").save(f"{fdir}/{k:04d}.jpg", quality=92)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(dfps), "-i", f"{fdir}/%04d.jpg", "-t", f"{dur:.3f}",
                    "-vf", f"fps={fps},format=yuv420p", "-c:v", "libx264", "-crf", "16", "-preset", "fast", out_mp4], check=True)
    return out_mp4


def paper_sfx(path, sr=48000, seed=3):
    """Bruit de papier (froissé + claquement) synthétisé."""
    import wave
    rng = np.random.default_rng(seed); n = int(0.40 * sr)
    x = np.diff(np.concatenate([[0], rng.normal(0, 1, n)])).astype(np.float32)
    x = np.convolve(x, np.ones(3) / 3, mode="same").astype(np.float32)
    env = np.zeros(n, np.float32)
    for _ in range(12):
        c = int(rng.integers(0, int(n * 0.7))); L = int(rng.integers(300, 2400))
        env[c:c + L] += np.hanning(L).astype(np.float32)[: max(0, min(L, n - c))] * rng.uniform(0.3, 1.0)
    env += np.exp(-np.arange(n) / (0.04 * sr)).astype(np.float32) * 1.3
    env *= np.exp(-np.arange(n) / (0.18 * sr)).astype(np.float32)
    y = x * env; y = y / (np.abs(y).max() + 1e-9) * 0.7
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.repeat((y * 32767).astype("<i2"), 2).tobytes())
    return path
