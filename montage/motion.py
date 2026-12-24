"""Effets de motion design « cinéma sombre » (réf. Red Sun, REFERENCES.md).

Chaque fonction écrit un clip d'habillage plein cadre :
  - .mov qtrle ARGB (transparent) pour ce qui se pose SUR l'image : compteur, trait de lumière, interface ;
  - .mp4 opaque pour ce qui recompose l'image elle-même (mot géant DERRIÈRE la tête, écho rouge) : on repart des
    images du montage, étalonnées comme la base, et on recolle Léo détouré par-dessus le texte.
"""
import math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F_BLACK = f"{HERE}/Montserrat-Black.ttf"
F_XB = f"{HERE}/Montserrat-ExtraBold.ttf"
F_SB = f"{HERE}/Montserrat-SemiBold.ttf"
RED = (225, 30, 38)
WHITE = (242, 240, 236)
# étalonnage commun (base et images recomposées) : noir et blanc contrasté, vignette, grain
GRADE = "hue=s=0.08,eq=contrast=1.22:brightness=-0.035:gamma=0.94,vignette=PI/4.6,noise=alls=9:allf=t"


def _run(cmd): subprocess.run(cmd, check=True)


def _clear(d):
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(f"{d}/{f}")


def _mov(fdir, fps, out):
    _run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{fdir}/%04d.png", "-c:v", "qtrle", "-pix_fmt", "argb", out])
    return out


def _mp4(fdir, fps, out):
    _run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{fdir}/%04d.jpg", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
          "-pix_fmt", "yuv420p", out])
    return out


def ease_out(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3


def grain(im, amt=10, seed=0):
    a = np.array(im).astype(np.float32)
    n = np.random.default_rng(seed).normal(0, amt, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), im.mode)


def fit_font(path, text, maxw, start):
    s = start
    while s > 20:
        f = ImageFont.truetype(path, s)
        if f.getlength(text) <= maxw: return f
        s -= 6
    return ImageFont.truetype(path, 20)


def text_layer(W, H, text, font, color=WHITE, cy=None, tracking=0, dirty=True, seed=0):
    """Texte géant blanc « sale » (grain, léger dégradé), centré."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if tracking:
        widths = [font.getlength(c) for c in text]; tw = sum(widths) + tracking * (len(text) - 1)
        x = (W - tw) / 2; bb = font.getbbox(text)
        y = (cy if cy is not None else H // 2) - (bb[1] + bb[3]) / 2
        for c, w in zip(text, widths): d.text((x, y), c, font=font, fill=color + (255,)); x += w + tracking
    else:
        bb = font.getbbox(text); y = (cy if cy is not None else H // 2) - (bb[1] + bb[3]) / 2
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), text, font=font, fill=color + (255,))
    if dirty:
        a = np.array(im).astype(np.float32); rng = np.random.default_rng(seed)
        # texture : grain + taches qui rongent un peu les lettres
        n = rng.normal(0, 1, (H // 6 + 1, W // 6 + 1)).astype(np.float32)
        n = np.array(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)
        a[..., 3] *= np.clip(0.55 + (n / 255) * 0.75, 0, 1)
        g = np.linspace(1.0, 0.78, H, dtype=np.float32)[:, None, None]
        a[..., :3] *= g
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    return im


# ---------- sources : images du montage étalonnées + détourage ----------
def base_frames(list_txt, t0, dur, fps, W, H, d):
    _clear(d)
    _run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", list_txt, "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}",
          "-vf", f"fps={fps},scale={W}:{H},{GRADE}", f"{d}/%04d.png"])
    return [Image.open(f"{d}/{f}").convert("RGB") for f in sorted(os.listdir(d))]


def person_masks(frames):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path="/opt/montage/selfie_multiclass.tflite"), output_confidence_masks=True))
    out = []
    for f in frames:
        sm = f.resize((f.width // 2, f.height // 2))
        m = [np.squeeze(c.numpy_view()) for c in seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.array(sm))).confidence_masks]
        a = (np.clip((m[1] + m[2] + m[3] + m[4] - 0.3) / 0.4, 0, 1) * 255).astype(np.uint8)
        out.append(Image.fromarray(a).resize(f.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.5)))
    return out


# ---------- effets ----------
def bigword(out, W, H, dur, text, list_txt, t0, fps=30, behind=True, cy=None, color="white", seed=0, work=None):
    """Mot géant en haut, entrée en flash blanc flou, léger zoom continu, et Léo passe DEVANT les lettres."""
    work = work or out + "_w"
    frames = base_frames(list_txt, t0, dur, fps, W, H, f"{work}/base")
    masks = person_masks(frames) if behind else [None] * len(frames)
    lines = text.split("\n")
    fonts = [fit_font(F_BLACK, l, W * 0.94, int(H * 0.16)) for l in lines]
    cy = cy if cy is not None else int(H * (0.215 if H > W else 0.30))
    col = RED if color == "red" else WHITE
    lh = [f.getbbox(l)[3] - f.getbbox(l)[1] for f, l in zip(fonts, lines)]
    gap = int(H * 0.018); total = sum(lh) + gap * (len(lines) - 1); y = cy - total / 2
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for l, f, h in zip(lines, fonts, lh):
        layer.alpha_composite(text_layer(W, H, l, f, col, int(y + h / 2), seed=seed)); y += h + gap
    fd = f"{work}/out"; _clear(fd)
    for k, (fr, m) in enumerate(zip(frames, masks)):
        t = k / fps
        s = 1.0 + 0.035 * t / max(dur, 0.1)
        if t < 0.10: s += 0.12 * (1 - t / 0.10)
        lt = layer.resize((int(W * s), int(H * s)), Image.BICUBIC).crop(((int(W * s) - W) // 2, (int(H * s) - H) // 2, (int(W * s) - W) // 2 + W, (int(H * s) - H) // 2 + H))
        if t < 0.10:   # flash : flou + surexposé à l'entrée
            lt = lt.filter(ImageFilter.GaussianBlur(10 * (1 - t / 0.10)))
        img = fr.convert("RGBA"); img.alpha_composite(lt)
        if t < 0.07: img = Image.blend(img, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.35 * (1 - t / 0.07))
        if m is not None:
            p = fr.convert("RGBA"); p.putalpha(m); img.alpha_composite(p)
        img.convert("RGB").save(f"{fd}/{k:04d}.jpg", quality=93)
    return _mp4(fd, fps, out)


def echo(out, W, H, dur, text, list_txt, t0, fps=30, seed=0, work=None):
    """Le mot répété sur toute la hauteur, image teintée rouge (insistance : « ENCORE ENCORE »)."""
    work = work or out + "_w"
    frames = base_frames(list_txt, t0, dur, fps, W, H, f"{work}/base")
    f = fit_font(F_BLACK, text, W * 1.15, int(H * 0.13)); bb = f.getbbox(text); lh = bb[3] - bb[1]
    rows = int(H / (lh * 1.02)) + 1
    fd = f"{work}/out"; _clear(fd)
    for k, fr in enumerate(frames):
        t = k / fps; n_vis = min(rows, 1 + int(t * 30))     # les lignes se remplissent vite, de haut en bas
        g = np.array(fr.convert("L"), np.float32) / 255
        img = np.stack([40 + g * 215, g * 40, g * 45], -1)
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8)).convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for r in range(n_vis):
            y = int(r * lh * 1.02) - bb[1] - int(lh * 0.1)
            a = 255 if r == 0 else max(70, 200 - r * 18)
            d.text((W * 0.5 - f.getlength(text) / 2 - (r % 2) * 40, y), text, font=f, fill=(255, 70, 70, a))
        im.alpha_composite(lay)
        im.convert("RGB").save(f"{fd}/{k:04d}.jpg", quality=93)
    return _mp4(fd, fps, out)


def streak(out, W, H, dur=0.9, fps=30, work=None):
    """Transition : trait de lumière horizontal qui s'ouvre depuis le centre sur fond noir, puis fondu vers l'image."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    n = int(dur * fps); cy = H // 2
    for k in range(n):
        t = k / fps; p = ease_out(t / 0.28)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(glow)
        half = int(W * 0.55 * p)
        d.rectangle([W // 2 - half, cy - 26, W // 2 + half, cy + 26], fill=RED + (200,))
        glow = glow.filter(ImageFilter.GaussianBlur(38))
        im.alpha_composite(glow)
        core = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(core)
        d.rectangle([W // 2 - half, cy - 3, W // 2 + half, cy + 3], fill=(255, 235, 230, 255))
        im.alpha_composite(core.filter(ImageFilter.GaussianBlur(1.6)))
        fade = 1.0 if t < dur - 0.30 else max(0.0, (dur - t) / 0.30)       # fondu de sortie : l'image réapparaît
        a = np.array(im); a[..., 3] = (a[..., 3].astype(np.float32) * fade).astype(np.uint8); Image.fromarray(a).save(f"{fd}/{k:04d}.png")
    return _mov(fd, fps, out)


def counter(out, W, H, dur, a, b, label="", fps=30, cy=None, suffix="", work=None):
    """Chiffre qui défile de a à b (flou de mouvement pendant le défilement), petit label espacé dessous."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    n = int(dur * fps); cy = cy if cy is not None else int(H * 0.25)
    big = ImageFont.truetype(F_BLACK, int(H * 0.115)); small = ImageFont.truetype(F_XB, int(H * 0.026))
    roll = 0.55
    for k in range(n):
        t = k / fps; p = ease_out(t / roll)
        v = round(a + (b - a) * p); txt = f"{v}{suffix}"
        lay = text_layer(W, H, txt, big, WHITE, cy, dirty=True, seed=k // 3)
        if t < roll:   # flou vertical pendant que ça défile
            blur = 14 * (1 - p)
            lay = lay.filter(ImageFilter.BoxBlur(0)).transform(lay.size, Image.AFFINE, (1, 0, 0, 0, 1, 0)).filter(ImageFilter.GaussianBlur(blur * 0.4))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(18)).point(lambda x: int(x * 0.6)))
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.alpha_composite(sh); im.alpha_composite(lay)
        if label and t >= roll * 0.8:
            la = min(1, (t - roll * 0.8) / 0.15)
            ll = text_layer(W, H, label, small, WHITE, cy + int(H * 0.085), tracking=int(H * 0.006), dirty=False)
            ll.putalpha(ll.getchannel("A").point(lambda x: int(x * la))); im.alpha_composite(ll)
        im.save(f"{fd}/{k:04d}.png")
    return _mov(fd, fps, out)


def checklist(out, W, H, dur, title, items, done="VALIDÉ", fps=30, work=None):
    """Fausse interface : titre + barre qui se remplit, puis lignes qui apparaissent et se cochent une à une."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    n = int(dur * fps); V = H > W
    S = (W / 1080 if V else H / 1080) * 1.3
    ft = fit_font(F_BLACK, title, W * 0.86, int(96 * S)); fi = ImageFont.truetype(F_XB, int(46 * S)); fs = ImageFont.truetype(F_XB, int(30 * S))
    x0 = int(W * 0.07); x1 = W - x0; y0 = int(H * (0.17 if V else 0.12))
    rows = len(items); t_bar = 0.45; t_row = min(0.22, (dur - 0.9) / max(1, rows * 2))
    for k in range(n):
        t = k / fps
        im = Image.new("RGBA", (W, H), (8, 8, 9, 255)); d = ImageDraw.Draw(im)
        d.text((x0, y0), title, font=ft, fill=WHITE + (255,))
        by = y0 + int(130 * S); p = ease_out(t / t_bar)
        d.rectangle([x0, by, x1, by + int(22 * S)], outline=(70, 70, 72, 255), width=2)
        d.rectangle([x0 + 3, by + 3, x0 + 3 + int((x1 - x0 - 6) * p), by + int(22 * S) - 3], fill=RED + (255,))
        d.text((x1 - fs.getlength(f"{int(p * 100)} %"), by + int(34 * S)), f"{int(p * 100)} %", font=fs, fill=WHITE + (255,))
        ry = by + int(110 * S)
        for i, it in enumerate(items):
            t_in = t_bar + i * t_row; t_ok = t_bar + rows * t_row + i * t_row
            if t < t_in: break
            a = int(255 * min(1, (t - t_in) / 0.1))
            yy = ry + i * int(100 * S)
            d.rectangle([x0, yy, x1, yy + int(78 * S)], fill=(22, 22, 24, a), outline=(55, 55, 58, a), width=2)
            bx = x0 + int(24 * S); bs = int(36 * S); byy = yy + (int(78 * S) - bs) // 2
            d.rectangle([bx, byy, bx + bs, byy + bs], outline=(200, 200, 200, a), width=3)
            ok = t >= t_ok
            if ok:
                d.rectangle([bx, byy, bx + bs, byy + bs], fill=RED + (a,))
                d.line([(bx + bs * 0.22, byy + bs * 0.52), (bx + bs * 0.43, byy + bs * 0.74), (bx + bs * 0.80, byy + bs * 0.28)], fill=WHITE + (a,), width=int(6 * S))
            d.text((bx + bs + int(26 * S), yy + (int(78 * S) - int(46 * S)) // 2 - 4), it, font=fi, fill=WHITE + (a,))
            st = done if ok else "EN COURS"
            d.text((x1 - int(24 * S) - fs.getlength(st), yy + (int(78 * S) - int(30 * S)) // 2), st, font=fs, fill=(RED if ok else (130, 130, 130)) + (a,))
        im = grain(im, 7, k // 2)
        if t < 0.06: im = Image.blend(im, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.3)
        im.save(f"{fd}/{k:04d}.png")
    return _mov(fd, fps, out)


def black(out, W, H):
    Image.new("RGB", (W, H), (0, 0, 0)).save(out)
    return out
