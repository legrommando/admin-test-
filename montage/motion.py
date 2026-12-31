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
        img = fr.convert("RGBA")
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(lt.getchannel("A").filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.55)))
        img.alpha_composite(sh, (0, 8)); img.alpha_composite(lt)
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
    x0 = int(W * 0.07); x1 = W - x0; y0 = int(H * (0.13 if V else 0.12))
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


def chapter(out, W, H, dur, num, title, list_txt, t0, fps=30, seed=0, work=None):
    """Carte chapitre : image assombrie, petite étiquette rouge « 01 —— » qui glisse, titre géant qui monte ligne par ligne."""
    work = work or out + "_w"
    frames = base_frames(list_txt, t0, dur, fps, W, H, f"{work}/base")
    V = H > W; S = W / 1080 if V else H / 1080
    lines = title.split("\n")
    fonts = [fit_font(F_BLACK, l, W * 0.88, int(170 * S)) for l in lines]
    fk = ImageFont.truetype(F_XB, int(40 * S))
    lh = [f.getbbox(l)[3] - f.getbbox(l)[1] for f, l in zip(fonts, lines)]
    gap = int(22 * S); total = sum(lh) + gap * (len(lines) - 1)
    cy = int(H * (0.42 if V else 0.5)); ytop = cy - total / 2
    x0 = int(W * 0.06)
    layers = []; y = ytop
    for l, f, h in zip(lines, fonts, lh):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        bb = f.getbbox(l); d.text((x0 - bb[0], y - bb[1]), l, font=f, fill=WHITE + (255,))
        layers.append(lay); y += h + gap
    fd = f"{work}/out"; _clear(fd)
    for k, fr in enumerate(frames):
        t = k / fps
        dim = 0.32 + 0.18 * (1 - ease_out(t / 0.25))      # l'image plonge dans le noir
        img = Image.eval(fr, lambda v: int(v * dim)).convert("RGBA")
        # étiquette : barre rouge + numéro, glisse depuis la gauche
        p = ease_out(t / 0.22); d = ImageDraw.Draw(img)
        ky = int(ytop - 80 * S); kx = x0 - int((1 - p) * 120 * S)
        txt = f"{num}"; d.text((kx, ky), txt, font=fk, fill=RED + (int(255 * p),))
        lx = kx + fk.getlength(txt) + 22 * S
        d.rectangle([lx, ky + 20 * S, lx + int(150 * S * p), ky + 26 * S], fill=RED + (int(255 * p),))
        for i, lay in enumerate(layers):
            ti = t - 0.08 - i * 0.09
            if ti <= 0: continue
            q = ease_out(ti / 0.22); dy = int((1 - q) * 60 * S)
            l2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l2.paste(lay, (0, dy))
            l2.putalpha(l2.getchannel("A").point(lambda v: int(v * q)))
            img.alpha_composite(l2)
        grain(img, 8, k).convert("RGB").save(f"{fd}/{k:04d}.jpg", quality=93)
    return _mp4(fd, fps, out)


def incoming_call(out, W, H, dur, name, sub="APPEL ENTRANT", fps=30, work=None):
    """Écran d'appel entrant plein cadre : initiale dans un cercle qui pulse, nom, boutons refuser / répondre ; le téléphone vibre."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    V = H > W; S = (W / 1080 if V else H / 1920) * (1.0 if V else 1.6)
    n = int(dur * fps); cx = W // 2
    fn = fit_font(F_BLACK, name, W * 0.84, int(110 * S)); fs = ImageFont.truetype(F_XB, int(38 * S))
    fi = ImageFont.truetype(F_BLACK, int(150 * S)); fb = ImageFont.truetype(F_XB, int(30 * S))
    ay = int(H * 0.30); R = int(130 * S)
    for k in range(n):
        t = k / fps
        im = Image.new("RGBA", (W, H), (10, 10, 11, 255))
        # halo rouge diffus derrière l'avatar
        hal = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(hal).ellipse([cx - R * 2, ay - R * 2, cx + R * 2, ay + R * 2], fill=RED + (70,))
        im.alpha_composite(hal.filter(ImageFilter.GaussianBlur(int(90 * S))))
        d = ImageDraw.Draw(im)
        for j in range(2):   # anneaux qui pulsent
            ph = ((t * 1.3) + j * 0.5) % 1
            rr = R + int(ph * 120 * S); a = int(180 * (1 - ph))
            d.ellipse([cx - rr, ay - rr, cx + rr, ay + rr], outline=RED + (a,), width=max(2, int(5 * S)))
        d.ellipse([cx - R, ay - R, cx + R, ay + R], fill=(34, 34, 36, 255), outline=WHITE + (255,), width=max(2, int(4 * S)))
        ini = name.strip()[0]; bb = fi.getbbox(ini)
        d.text((cx - (bb[0] + bb[2]) / 2, ay - (bb[1] + bb[3]) / 2), ini, font=fi, fill=WHITE + (255,))
        ny = ay + R + int(110 * S); bb = fn.getbbox(name)
        d.text((cx - (bb[0] + bb[2]) / 2, ny - (bb[1] + bb[3]) / 2), name, font=fn, fill=WHITE + (255,))
        blink = 255 if int(t * 2.5) % 2 == 0 else 150
        tw = sum(fs.getlength(c) for c in sub) + 8 * S * (len(sub) - 1); x = cx - tw / 2
        for c in sub: d.text((x, ny + int(85 * S)), c, font=fs, fill=RED + (blink,)); x += fs.getlength(c) + 8 * S
        by = int(H * (0.80 if V else 0.84)); br = int(72 * S)
        for bx, col, lab, ok in [(cx - int(230 * S), RED, "REFUSER", False), (cx + int(230 * S), WHITE, "RÉPONDRE", True)]:
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=col + (255,))
            ic = (10, 10, 11, 255) if ok else WHITE + (255,)
            # combiné stylisé
            d.arc([bx - br * 0.45, by - br * 0.45, bx + br * 0.45, by + br * 0.45], 200 if ok else 20, 340 if ok else 160, fill=ic, width=int(12 * S))
            lw = fb.getlength(lab); d.text((bx - lw / 2, by + br + int(22 * S)), lab, font=fb, fill=(200, 200, 200, 255))
        # vibration : petit tremblement + entrée en glissant du bas
        p = ease_out(t / 0.25); dx = int(math.sin(t * 70) * 6 * S) if int(t * 2.5) % 2 == 0 else 0
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 0)); frame.paste(grain(im, 6, k), (dx, int((1 - p) * H * 0.12)))
        frame.putalpha(frame.getchannel("A").point(lambda v: int(v * min(1, t / 0.08))))
        frame.save(f"{fd}/{k:04d}.png")
    return _mov(fd, fps, out)


def glitch(out, W, H, dur, list_txt, t0, fps=30, seed=0, work=None):
    """Glitch numérique bref : bandes décalées, couches rouge/bleu séparées, lignes de bruit, une image saute."""
    work = work or out + "_w"
    frames = base_frames(list_txt, t0, dur, fps, W, H, f"{work}/base")
    rng = random.Random(seed); fd = f"{work}/out"; _clear(fd)
    n = len(frames)
    for k, fr in enumerate(frames):
        a = np.array(fr).astype(np.int16)
        amt = math.sin(math.pi * (k + 0.5) / n)          # monte puis redescend
        sh = int(28 * amt) + 4
        out_a = a.copy()
        out_a[..., 0] = np.roll(a[..., 0], sh, axis=1)    # séparation des couches
        out_a[..., 2] = np.roll(a[..., 2], -sh, axis=1)
        for _ in range(int(4 + 10 * amt)):                # bandes horizontales décalées
            y = rng.randrange(0, H - 20); h = rng.randrange(8, int(H * 0.07)); dx = rng.randint(-int(W * 0.18 * amt) - 10, int(W * 0.18 * amt) + 10)
            out_a[y:y + h] = np.roll(out_a[y:y + h], dx, axis=1)
        for _ in range(int(2 + 4 * amt)):                 # bandes rouges / blanches pleines
            y = rng.randrange(0, H - 6); h = rng.randrange(2, 7)
            out_a[y:y + h] = (225, 30, 38) if rng.random() < 0.6 else (240, 240, 240)
        if rng.random() < 0.3 * amt: out_a = 255 - out_a   # une image en négatif
        out_a = np.clip(out_a + np.random.default_rng(k).normal(0, 14 * amt, out_a.shape[:2])[..., None], 0, 255)
        Image.fromarray(out_a.astype(np.uint8)).save(f"{fd}/{k:04d}.jpg", quality=92)
    return _mp4(fd, fps, out)


def before_after(out, W, H, dur, before, after, fps=30, work=None):
    """Écran partagé AVANT (rush brut) / APRÈS (version montée) : les deux moitiés glissent depuis les bords,
    étiquettes en haut, trait blanc au centre. before / after = (fichier vidéo, début en s)."""
    work = work or out + "_w"; os.makedirs(work, exist_ok=True)
    V = H > W; S = W / 1080 if V else H / 1080
    lab = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lab)
    d.rectangle([W // 2 - 3, 0, W // 2 + 3, H], fill=WHITE + (255,))
    f = ImageFont.truetype(F_BLACK, int(64 * S))
    for txt, cx, bg, fg in [("AVANT", W // 4, (30, 30, 32), WHITE), ("APRÈS", 3 * W // 4, RED, WHITE)]:
        tw = f.getlength(txt); bb = f.getbbox(txt); y = int(H * 0.13); px, py = int(26 * S), int(16 * S)
        d.rectangle([cx - tw / 2 - px, y - py, cx + tw / 2 + px, y + (bb[3] - bb[1]) + py], fill=bg + (255,))
        d.text((cx - tw / 2, y - bb[1]), txt, font=f, fill=fg + (255,))
    lab.save(f"{work}/labels.png")
    hw = W // 2; slide = 0.22
    half = lambda i, src, t0, xoff: (f"[{i}:v]trim=start={t0:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,fps={fps},"
                                     f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={hw}:{H}:(iw-{hw})/2+{xoff}:(ih-{H})/2,setsar=1")
    fc = (half(0, *before, 0) + "[l];" + half(1, *after, 0) + "[r];"
          f"color=c=black:s={W}x{H}:r={fps}:d={dur:.3f}[bg];"
          f"[bg][l]overlay=x='-{hw}+{hw}*min(1,t/{slide})*(2-min(1,t/{slide}))':y=0[b1];"
          f"[b1][r]overlay=x='{W}-{hw}*min(1,t/{slide})*(2-min(1,t/{slide}))':y=0[b2];"
          f"[b2][2:v]overlay=0:0,format=yuv420p[v]")
    _run(["ffmpeg", "-v", "error", "-y", "-i", before[0], "-i", after[0], "-loop", "1", "-i", f"{work}/labels.png", "-filter_complex", fc,
          "-map", "[v]", "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast", out])
    return out


# ---------- K : tampon façon mème (Le Raptor) ----------
def stamp(out, W, H, dur, text, sub="", color="red", rot=-8, cy=None, fps=30, work=None):
    """Texte tamponné : arrive trop gros et retombe d'un coup (0,1 s) avec un petit tremblement, cadre épais, légèrement penché."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    V = H > W; S = W / 1080 if V else H / 1080
    col = {"red": RED, "yellow": (255, 214, 0), "white": WHITE}[color]
    f = fit_font(F_BLACK, text, W * 0.78, int(120 * S)); fs = ImageFont.truetype(F_XB, int(40 * S))
    bb = f.getbbox(text); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    sw = int(tw + 70 * S); sh = int(th + (90 if sub else 60) * S)
    card = Image.new("RGBA", (sw + 40, sh + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rectangle([20, 20, 20 + sw, 20 + sh], outline=col + (255,), width=int(12 * S))
    d.text((20 + (sw - tw) / 2 - bb[0], 20 + int(26 * S) - bb[1]), text, font=f, fill=col + (255,))
    if sub:
        sl = fs.getlength(sub); d.text((20 + (sw - sl) / 2, 20 + int(30 * S) + th), sub, font=fs, fill=col + (255,))
    a = np.array(card).astype(np.float32)   # encre irrégulière de tampon
    n = np.random.default_rng(3).random(a.shape[:2]); a[..., 3] *= np.where(n < 0.08, 0.35, 1.0)
    card = Image.fromarray(a.astype(np.uint8)).rotate(rot, expand=True, resample=Image.BICUBIC)
    cy = cy if cy is not None else int(H * (0.25 if V else 0.3))
    for k in range(int(dur * fps)):
        t = k / fps
        s = 1.0 + 0.9 * max(0, 1 - t / 0.09)
        c2 = card.resize((max(1, int(card.width * s)), max(1, int(card.height * s))), Image.BICUBIC)
        jx = int(math.sin(t * 90) * 10 * S * max(0, 1 - (t - 0.09) / 0.25)) if t > 0.09 else 0
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh_ = Image.new("RGBA", c2.size, (0, 0, 0, 0)); sh_.putalpha(c2.getchannel("A").point(lambda v: int(v * 0.45)))
        im.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(10)), (W // 2 - c2.width // 2 + jx + 8, cy - c2.height // 2 + 10))
        im.alpha_composite(c2, (W // 2 - c2.width // 2 + jx, cy - c2.height // 2))
        if t > dur - 0.12: im.putalpha(im.getchannel("A").point(lambda v, q=(dur - t) / 0.12: int(v * q)))
        im.save(f"{fd}/{k:04d}.png")
    return _mov(fd, fps, out)


# ---------- M : annotations au marqueur ----------
F_MARK = f"{HERE}/PermanentMarker-Regular.ttf"


def _poly_part(pts, p):
    """Les p (0..1) premiers pour cent d'une polyligne, pour la dessiner progressivement."""
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(seg) * p; outp = [pts[0]]
    for i, l in enumerate(seg):
        if L <= 0: break
        if L >= l: outp.append(pts[i + 1]); L -= l
        else:
            q = L / l; outp.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * q, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * q)); L = 0
    return outp


def doodle(out, W, H, dur, items, color="yellow", fps=30, work=None):
    """Annotations qui se dessinent : items = dicts {type: arrow|circle|underline|text|check, ...} en coordonnées 1080x1920."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    S = W / 1080
    col = {"yellow": (255, 222, 40), "white": WHITE, "red": RED}[color]
    rng = random.Random(7)
    shapes = []   # (t0, t1, kind, data)
    t = 0.0
    for it in items:
        ty = it["type"]; d0 = it.get("delay", t); dd = it.get("dur", 0.25)
        if ty == "arrow":
            (x0, y0), (x1, y1) = it["from"], it["to"]
            mx, my = (x0 + x1) / 2 + it.get("bend", 60), (y0 + y1) / 2 - it.get("bend", 60) * 0.5
            pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1) for u in np.linspace(0, 1, 30)]
            ang = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0]); hl = 46
            head = [(x1 + hl * math.cos(ang + 2.6), y1 + hl * math.sin(ang + 2.6)), (x1, y1), (x1 + hl * math.cos(ang - 2.6), y1 + hl * math.sin(ang - 2.6))]
            shapes.append((d0, d0 + dd, "line", pts)); shapes.append((d0 + dd, d0 + dd + 0.08, "line", head)); t = d0 + dd + 0.08
        elif ty == "circle":
            cx, cy = it["c"]; rx, ry = it["r"]
            pts = [(cx + rx * (1 + 0.06 * math.sin(3 * a)) * math.cos(a), cy + ry * math.sin(a)) for a in np.linspace(-2.2, -2.2 + 2 * math.pi * 1.08, 60)]
            shapes.append((d0, d0 + dd, "line", pts)); t = d0 + dd
        elif ty == "underline":
            (x0, y0), x1 = it["from"], it["to_x"]
            pts = [(x, y0 + 6 * math.sin((x - x0) / 40)) for x in np.linspace(x0, x1, 25)]
            shapes.append((d0, d0 + dd, "line", pts)); t = d0 + dd
        elif ty == "check":
            x, y = it["at"]; pts = [(x, y), (x + 22, y + 28), (x + 70, y - 40)]
            shapes.append((d0, d0 + 0.12, "line", pts)); t = d0 + 0.12
        elif ty == "text":
            shapes.append((d0, d0 + it.get("dur", 0.28), "text", (it["xy"], it["text"], it.get("size", 90), it.get("rot", -6)))); t = d0 + it.get("dur", 0.28)
    for k in range(int(dur * fps)):
        tt = k / fps
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for t0, t1, kind, data in shapes:
            if tt < t0: continue
            p = min(1, (tt - t0) / max(0.01, t1 - t0))
            if kind == "line":
                pts = [(x * S, y * S) for x, y in _poly_part(data, p)]
                if len(pts) > 1: d.line(pts, fill=col + (255,), width=int(11 * S), joint="curve")
            else:
                (x, y), txt, size, rot = data; n = max(1, int(len(txt) * p))
                f = ImageFont.truetype(F_MARK, int(size * S)); part = txt[:n]
                lay = Image.new("RGBA", (int(f.getlength(txt) + 40), int(size * S * 1.6)), (0, 0, 0, 0))
                ImageDraw.Draw(lay).text((20, 0), part, font=f, fill=col + (255,))
                lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
                im.alpha_composite(lay, (int(x * S - lay.width / 2), int(y * S - lay.height / 2)))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.6)))
        o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o.alpha_composite(sh, (4, 6)); o.alpha_composite(im)
        if tt > dur - 0.15: o.putalpha(o.getchannel("A").point(lambda v, q=(dur - tt) / 0.15: int(v * q)))
        o.save(f"{fd}/{k:04d}.png")
    return _mov(fd, fps, out)


# ---------- N : carte typo plein écran animée (VK Studio) ----------
def kcard(out, W, H, dur, lines, bg="yellow", kicker="", fps=30, work=None):
    """Plein écran couleur : les lignes tombent une à une (rebond), le mot fort en couleur d'accent, léger zoom continu.
    lines = [(texte, "fg"|"acc", taille)]."""
    work = work or out + "_w"; fd = f"{work}/f"; _clear(fd)
    S = W / 1080 if H > W else H / 1080
    pal = {"yellow": ((255, 214, 0), (14, 14, 14), (225, 30, 38)), "black": ((14, 14, 14), (245, 243, 238), (255, 214, 0)),
           "red": ((225, 30, 38), (245, 243, 238), (14, 14, 14)), "cream": ((241, 235, 222), (20, 20, 20), (225, 30, 38))}[bg]
    bgc, fg, acc = pal
    fonts = [fit_font(F_BLACK, t, W * 0.9, int(sz * S)) for t, _, sz in lines]
    hs = [f.getbbox(t)[3] - f.getbbox(t)[1] for f, (t, _, _) in zip(fonts, lines)]
    gap = int(18 * S); total = sum(hs) + gap * (len(lines) - 1); y0 = H * 0.44 - total / 2
    fk = ImageFont.truetype(F_XB, int(38 * S))
    def eob(x):
        x = min(max(x, 0), 1); c1, c3 = 1.7, 2.7; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
    for k in range(int(dur * fps)):
        t = k / fps
        im = Image.new("RGB", (W, H), bgc); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if kicker:
            kw = fk.getlength(kicker); d.text(((W - kw) / 2, y0 - 80 * S), kicker, font=fk, fill=(acc if bg != "red" else fg) + (255,))
        y = y0
        for i, ((txt, c, _), f, h) in enumerate(zip(lines, fonts, hs)):
            ti = t - i * 0.12
            if ti > 0:
                p = eob(ti / 0.22); bb = f.getbbox(txt); tw = bb[2] - bb[0]
                tl = Image.new("RGBA", (int(tw + 20), int(h + 30)), (0, 0, 0, 0))
                ImageDraw.Draw(tl).text((10 - bb[0], 10 - bb[1]), txt, font=f, fill=(acc if c == "acc" else fg) + (255,))
                sc = max(0.05, p); tl = tl.resize((max(1, int(tl.width * sc)), max(1, int(tl.height * sc))), Image.BICUBIC)
                lay.alpha_composite(tl, (int(W / 2 - tl.width / 2), int(y + h / 2 - tl.height / 2)))
            y += h + gap
        z = 1 + 0.04 * t / dur
        lay = lay.resize((int(W * z), int(H * z)), Image.BICUBIC).crop((int(W * (z - 1) / 2), int(H * (z - 1) / 2), int(W * (z - 1) / 2) + W, int(H * (z - 1) / 2) + H))
        im = im.convert("RGBA"); im.alpha_composite(lay)
        grain(im, 5, k).convert("RGB").save(f"{fd}/{k:04d}.jpg", quality=92)
    return _mp4(fd, fps, out)
