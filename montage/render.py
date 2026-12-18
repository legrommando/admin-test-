import json, subprocess, sys, os, re, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
from cut import REELS, SRC, TR, SP
from PIL import Image, ImageDraw, ImageFont

B = f"{SP}/build"
FD = "/usr/share/fonts/opentype/inter/"
FONTS = {"xb": FD + "Inter-ExtraBold.otf", "it": FD + "Inter-SemiBoldItalic.otf"}
RED = (226, 35, 35); BLACK = (15, 15, 15); WHITE = (245, 245, 245); GREY = (120, 115, 110)
FIX = {"gague,": "gag,", "prétation": "une prestation", "boubleur": "boomer", "ch'tard": "boutons",
       "bouton": "boutons", "réseau.": "réseaux.", "aller": "allez", "Gourmand,": "", "remis": "Rémi"}
STOP = set("le la les un une des de du d' à au et ou que qu' qui je j' me m' ma mes mon tu te ton ta tes il elle on nous vous ils "
           "ce c' ça se s' sa son ses en y pour par sur dans avec pas ne n' plus est sont va vais être bah ben bon voilà donc "
           "si l' mais comme aussi un peu".split())
KEY = set("boomer caméra 27 10 scroller léo monteur octobre l'eau couilles n'importe filmer 7 sept jours original plateforme "
          "entretien vidéaste stories influenceuse prestation vendre merde test première réflexion oser poster 8 2 boutons gueule cassée "
          "mot fois".split())

def norm(w):
    return re.sub(r"[^\w']", "", w.lower())

def merged_words(n, a, b):
    out = []
    for s in TR[str(n)]:
        for ws, we, w in s["w"]:
            w = w.strip()
            if not (a <= (ws + we) / 2 <= b): continue
            if out and (w.startswith("'") or w.startswith("-")) and out[-1][2][-1:] not in ",.?!":
                out[-1][1] = min(we, b); out[-1][2] += w
            else:
                out.append([max(ws, a), min(we, b), w])
    for x in out:
        x[2] = FIX.get(x[2], x[2])
    return [x for x in out if x[2]]

def card(path, dark, lines):
    W, H = 1080, 1920
    bg = (17, 17, 17) if dark else (236, 231, 223)
    dot = (40, 40, 40) if dark else (214, 207, 196)
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    for y in range(18, H, 36):
        for x in range(18, W, 36):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=dot)
    fg = WHITE if dark else BLACK
    items = []
    for text, f, size, col in lines:
        c = {"red": RED, "fg": fg, "grey": GREY}[col]
        font = ImageFont.truetype(FONTS[f], size)
        while d.textlength(text, font=font) > W - 120:
            size -= 6; font = ImageFont.truetype(FONTS[f], size)
        bb = d.textbbox((0, 0), text, font=font)
        items.append((text, font, c, bb))
    gap = 26
    total = sum(bb[3] - bb[1] for *_, bb in items) + gap * (len(items) - 1)
    y = 760 - total // 2  # bloc graphique dans la moitié haute, sous-titres en dessous
    for text, font, c, bb in items:
        w = bb[2] - bb[0]
        d.text(((W - w) / 2 - bb[0], y - bb[1]), text, font=font, fill=c)
        y += bb[3] - bb[1] + gap
    im.save(path)

CARDS = {
 "01_intro_jour1": [
  ("boomer", 0, 1.7, 1, [("OK", "xb", 200, "fg"), ("BOOMER", "xb", 200, "red")]),
  ("27", 0, 2.2, 0, [("27", "xb", 420, "red"), ("ANS", "xb", 140, "fg"), ("à observer", "it", 72, "grey")]),
  ("10", 0, 3.0, 0, [("10 ANS", "xb", 200, "fg"), ("DE SCROLL", "xb", 130, "red"), ("à foison", "it", 68, "grey")]),
  ("léo", 0, 2.6, 1, [("LÉO", "xb", 240, "fg"), ("27 ans", "it", 80, "fg"), ("MONTEUR VIDÉO", "xb", 110, "red")]),
  ("d'octobre", 0, 1.4, 0, [("DEPUIS", "it", 80, "fg"), ("OCTOBRE", "xb", 190, "red")]),
  ("l'eau", 0, 1.8, 1, [("SE JETER", "xb", 150, "fg"), ("À L'EAU", "xb", 170, "red")]),
  ("n'importe", 0, 2.0, 0, [("N'IMPORTE", "xb", 150, "fg"), ("QUI", "xb", 280, "red")]),
  ("sept", 0, 2.0, 1, [("7", "xb", 520, "red"), ("JOURS", "xb", 170, "fg")]),
  ("original", 0, 2.4, 0, [("ULTRA", "xb", 150, "fg"), ("ORIGINAL", "xb", 160, "red"), ("(jamais vu)", "it", 70, "grey")]),
  ("entretien", 0, 2.6, 1, [("L'ENTRETIEN", "xb", 130, "fg"), ("avec un collègue", "it", 72, "fg"), ("VIDÉASTE", "xb", 150, "red")]),
  ("stories", 0, 1.9, 0, [("PAS QUE DES", "it", 72, "fg"), ("STORIES", "xb", 190, "red")]),
  ("prestation", 0, 1.6, 0, [("UNE", "it", 80, "fg"), ("PRESTATION", "xb", 150, "red"), ("À VENDRE", "xb", 130, "fg")]),
  ("merde", 1, 9, 1, [("MERDE.", "xb", 220, "red")]),
 ],
 "02_betisier": [
  ("test", 1, 1.8, 0, [("TEST", "xb", 230, "red"), ("1, 2… 1, 2", "it", 84, "fg")]),
  ("première", 0, 2.0, 1, [("PREMIÈRE", "xb", 150, "fg"), ("FOIS ?", "xb", 200, "red")]),
  ("mot", 0, 1.8, 0, [("[MOT", "xb", 170, "fg"), ("INTROUVABLE]", "xb", 120, "red")]),
  ("2", 0, 1.8, 1, [("7…", "xb", 200, "fg"), ("2 JOURS ?", "xb", 170, "red")]),
  ("8", 0, 1.6, 0, [("8", "xb", 520, "red"), ("(non)", "it", 90, "fg")]),
  ("merde", 0, 9, 1, [("MERDE.", "xb", 220, "red")]),
 ],
 "03_pourquoi_je_me_lance": [
  ("réflexion", 0, 1.8, 0, [("DES MOIS DE", "it", 72, "fg"), ("RÉFLEXION", "xb", 160, "red")]),
  ("l'eau", 0, 1.8, 1, [("SE JETER", "xb", 150, "fg"), ("À L'EAU", "xb", 170, "red")]),
  ("n'importe", 0, 2.0, 0, [("N'IMPORTE", "xb", 150, "fg"), ("QUI", "xb", 280, "red")]),
  ("oser", 0, 1.6, 1, [("OSER", "xb", 300, "red")]),
  ("prestation", 0, 9, 0, [("UNE", "it", 80, "fg"), ("PRESTATION", "xb", 150, "red"), ("À VENDRE", "xb", 130, "fg")]),
 ],
}
TITLE = {"01_intro_jour1": "JOUR 1/7", "02_betisier": "BÊTISIER", "03_pourquoi_je_me_lance": "POURQUOI JE ME LANCE"}

def ts(t):
    return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"

def build(name):
    segs = REELS[name]; out = f"{B}/{name}"
    t0 = 0; allw = []; parts = []
    for i, (n, a, b) in enumerate(segs):
        parts.append(f"{out}/s{i:02d}.mkv")
        for ws, we, w in merged_words(n, a, b):
            allw.append([ws - a + t0, we - a + t0, w, i])
        t0 += b - a
    T = t0
    # cartes
    cards = []
    for trig, nth, dur, dark, lines in CARDS[name]:
        hits = [x for x in allw if norm(x[2]) == trig or norm(x[2]).endswith(trig) and trig[0].isalpha() and len(trig) > 3]
        if trig.isdigit(): hits = [x for x in allw if norm(x[2]) == trig]
        if len(hits) <= nth: print("!! trigger introuvable", trig); continue
        st = max(0, hits[nth][0] - 0.05); en = min(T, st + dur)
        p = f"{out}/card_{len(cards)}.png"; card(p, dark, lines)
        cards.append((st, en, dark, p))
    cards.sort(key=lambda c: c[0])
    # ne pas chevaucher
    for k in range(len(cards) - 1):
        if cards[k][1] > cards[k + 1][0]:
            cards[k] = (cards[k][0], cards[k + 1][0], *cards[k][2:])
    cards = [c for c in cards if c[1] - c[0] > 0.2]
    def oncard(t):
        for st, en, dark, _ in cards:
            if st <= t < en: return dark
        return None
    # sous-titres 1-2 mots
    groups = []; g = []
    for w in allw:
        if g and (w[3] != g[-1][3]): groups.append(g); g = []
        g.append(w)
        txt = " ".join(x[2] for x in g)
        if len(g) >= 2 or re.search(r"[,.?!…]$", w[2]) or len(txt) > 11:
            groups.append(g); g = []
    if g: groups.append(g)
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Big,Inter ExtraBold,112,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,5,3,2,60,60,560,1",
           "Style: Title,Inter ExtraBold,56,&H00FFFFFF,&H00FFFFFF,&H002323E2,&H002323E2,-1,0,0,0,100,100,1,0,3,16,0,8,60,60,190,1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    ass.append(f"Dialogue: 2,{ts(0.05)},{ts(2.8)},Title,,0,0,0,,{{\\fad(120,250)}}{TITLE[name]}")
    script = []
    for k, g in enumerate(groups):
        s = g[0][0]; nxt = groups[k + 1][0][0] if k + 1 < len(groups) else T
        e = min(max(g[-1][1] + 0.12, s + 0.3), nxt)
        dark = oncard(s + 0.05)
        light = dark == 0
        base = "&H000F0F0F&" if light else "&H00F5F5F5&"
        bord = "\\bord0\\shad0" if light else ""
        parts_txt = []
        red_used = False
        for x in g:
            w = x[2]; nw = norm(w)
            if nw in STOP and len(g) > 1:
                parts_txt.append(f"{{\\fnInter SemiBold\\i1\\fs70\\c{base}}}{w.lower().rstrip(',.')}")
            else:
                col = base
                if not red_used and (nw in KEY or nw.split("'")[-1] in KEY):
                    col = "&H002323E2&"; red_used = True
                parts_txt.append(f"{{\\fnInter ExtraBold\\i0\\fs112\\c{col}}}{w.upper().rstrip(',.')}")
        script.append(" ".join(x[2] for x in g))
        ass.append(f"Dialogue: 1,{ts(s)},{ts(e)},Big,,0,0,0,,{{{bord}\\fscx85\\fscy85\\t(0,70,\\fscx100\\fscy100)}}" + " ".join(parts_txt))
    open(f"{out}/subs2.ass", "w").write("\n".join(ass) + "\n")
    open(f"{out}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    # rendu des cartes (léger push-in)
    inputs = ["-f", "concat", "-safe", "0", "-i", f"{out}/list.txt"]
    fc = []; last = "0:v"
    for k, (st, en, dark, p) in enumerate(cards):
        d = en - st
        inputs += ["-loop", "1", "-framerate", "30", "-t", f"{d:.3f}", "-i", p]
        fc.append(f"[{k+1}:v]scale=1080:1920,zoompan=z='1.06-0.06*on/({max(d*30,1):.0f})':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,"
                  f"format=yuv420p,setpts=PTS-STARTPTS+{st:.3f}/TB[c{k}]")
        fc.append(f"[{last}][c{k}]overlay=eof_action=pass:enable='between(t,{st:.3f},{en:.3f})'[v{k}]"); last = f"v{k}"
    fc.append(f"[{last}]ass={out}/subs2.ass:fontsdir={FD}[vout]")
    # audio : voix nettoyée + whoosh à chaque carte
    wi = len(cards) + 1
    inputs += ["-i", f"{B}/whoosh.wav"]
    fc.append("[0:a]highpass=f=80,afftdn=nf=-28:nr=10,acompressor=threshold=-24dB:ratio=3:attack=5:release=120:makeup=4[voice]")
    if cards:
        fc.append(f"[{wi}:a]asplit={len(cards)}" + "".join(f"[w{k}]" for k in range(len(cards))))
        for k, (st, *_r) in enumerate(cards):
            dl = int(max(0, st - 0.25) * 1000)
            fc.append(f"[w{k}]volume=0.22,adelay={dl}|{dl}[wd{k}]")
        fc.append("[voice]" + "".join(f"[wd{k}]" for k in range(len(cards))) + f"amix=inputs={len(cards)+1}:normalize=0:duration=first[mix]")
    else:
        fc.append("[voice]anull[mix]")
    fc.append("[mix]loudnorm=I=-14:TP=-1.5:LRA=9[aout]")
    final = f"/home/user/admin-test-/exports/{name}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
                    "-t", f"{T:.3f}", "-ar", "48000", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final], check=True)
    open(f"{out}/script2.txt", "w").write("\n".join(script))
    print(name, f"{T:.1f}s", len(cards), "cartes ->", final, flush=True)

if __name__ == "__main__":
    for k in (sys.argv[1:] or REELS): build(k)
