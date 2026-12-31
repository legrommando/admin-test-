"""Projet : vidéo d'intro « Jour 1/7 » (rushs IMG_4541 à IMG_4549, tournés le 15/12/2026)."""
import glob, os
UP = "/root/.claude/uploads/9d34f70b-bdcc-533d-87f1-9390e5c0918b"
SP = "/tmp/claude-0/s/077611155985/scratchpad"
SOURCES = {n: glob.glob(f"{UP}/*IMG_454{n}.mp4")[0] for n in range(1, 10)}
AUDIO_DIR = f"{SP}/audio"          # wav 16 kHz mono par rush (transcribe.py)
TRANSCRIPT = f"{SP}/tr_medium.json"  # mots horodatés Whisper medium
WORK = f"{SP}/v3"
OUT = "/home/user/admin-test-/exports/v3"
BROLL = f"{SP}/broll_sel"          # photos libres retenues
SPEED = 1.18                       # voix accélérée, hauteur conservée (v5 : un peu plus dynamique)

FIX = {"gague,": "gag,", "prétation": "des prestations", "prétations": "prestations", "vite": "8", "boubleur": "boomer", "ch'tard": "boutons", "bouton": "boutons",
       "réseau.": "réseaux.", "aller": "allez", "Gourmand,": "", "remis": "Rémi", "J'ai": "J'ai", "sept": "7", "huit": "8", "zgeig,": "gag,", "Evidemment": "Évidemment"}
# corrections en contexte : (mots normalisés) -> (texte affiché), même longueur ; "" supprime le mot
FIX_SEQ = [
    (("suis", "un", "un", "énorme"), ("suis", "", "un", "énorme")),   # « un boomer, » coupé (26/12)
    (("de", "tout", "le", "ce", "que"), ("de", "tout", "le|monde.", "Ce", "que")),   # « monde » mal horodaté par Whisper (dérush 25/12)
    (("sur", "réseau"), ("sur", "les réseaux")),
    (("toutes", "elles"), ("toutes", "celles")),
    (("ce", "que", "je", "estce", "que", "je"), ("ce", "que", "je", "fais", "et ce que", "je")),
    (("profiter", "des", "services"), ("profiter", "de", "mes services")),
    (("faudra", "le", "choisir"), ("faudra", "me", "choisir.")),
    (("nombreux", "de"), ("nombre", "de")),
    (("putains", "de"), ("putain", "de")),
    (("trèfle", "de", "blagues"), ("trêve", "de", "blague")),
    (("schtars",), ("boutons",)),
    (("parce", "que", "au", "delà"), ("parce", "qu'au-delà", "", "")),
    (("au", "delà"), ("au-delà", "")),
    (("foison", "à"), ("foison", "")),
    (("test", "exactement"), ("test.", "")),
    (("gueule", "cassée"), ("gueule", "cassée. Bref,")),
    (("jours", "petits"), ("jours.", "Voilà,|ça|va|être|des|petits")),
    (("jours", "des", "petits"), ("jours.", "Voilà,|ça|va|être|des", "petits")),
    (("j'ai", "oublié", "le", "mot"), ("putain, j'ai", "oublié", "le", "mot…")),
    (("à", "le", "mettre"), ("à", "me", "mettre")),
    (("pas", "la", "portée"), ("pas", "à la", "portée")),
    (("donc", "vais", "me"), ("donc", "je vais", "me")),
    (("a", "aucun"), ("à", "aucun")),
]
KEY = set("boomer caméra 27 10 scroller léo monteur octobre l'eau couilles n'importe filmer 7 sept jours original plateforme "
          "entretien vidéaste stories influenceuse prestation vendre merde test première réflexion oser poster 8 2 boutons "
          "cassée mot fois smartphone audience possible services choisir".split())


def B(name, fallback_dark, fallback_lines, focus=(0.5, 0.45)):
    """B-roll vidéo/photo si elle existe, sinon carte typographique. focus = point de cadrage (x, y) 0..1."""
    v, p = f"{BROLL}/{name}.mp4", f"{BROLL}/{name}.jpg"
    if os.path.exists(v): return ("vid", v, focus)
    return ("img", p, focus) if os.path.exists(p) else ("type", fallback_dark, fallback_lines)


SEVEN = ("7", 0, 2.0, 1, [("7", "xb", 520, "red"), ("JOURS", "xb", 170, "fg")])
MERDE = ("merde", -1, 9, 1, [("MERDE.", "xb", 220, "red")])

# Dérush v4 : phrases complètes, pauses internes resserrées automatiquement par le moteur.
POURQUOI = [(3, 25.7, 31.4), (3, 32.68, 34.0, "raw"), (3, 34.22, 46.45)]   # se jeter à l'eau / n'importe qui peut le faire
SEPT_JOURS = [(6, 47.03, 49.1, "raw"), (6, 53.36, 55.35, "raw"), (6, 58.14, 63.75, "raw"), (3, 68.3, 72.95)]  # 7 jours, entretien, ultra original
PRESTA = [(9, 28.0, 35.7)]                                                  # au-delà de l'influenceuse : des prestations à vendre
CHUTE = [(8, 0.0, 5.28, "raw")]                                             # « Et oui je vais poster pendant… Merde »

R_INTRO = ([(5, 6.55, 11.2)]                                                # hook boomer
           + [(3, 5.75, 12.55), (3, 14.15, 20.18), (3, 22.55, 24.65)]      # 27 ans à scroller
           + [(4, 37.23, 39.58, "raw"), (4, 43.58, 45.06, "raw")]          # Léo, 27 ans, monteur depuis octobre
           + POURQUOI + SEPT_JOURS
           + [(9, 1.0, 5.85), (9, 7.40, 9.19)]                            # « pas que des stories [de merde] dont… » (coupé à la demande)
           + PRESTA)                                                       # fin sur « une prestation à vendre » (chute « merde » retirée)
R_BETISIER = [(1, 0.85, 7.3), (1, 11.8, 15.6),                              # test micro, « ma première fois »
              (6, 4.45, 11.97, "raw"),                                       # les boutons
              (2, 18.36, 22.4, "raw"),                                             # le mot introuvable
              (3, 50.92, 55.5, "raw"),                                              # « je m'en suis huit… c'est 7 »
              (4, 70.6, 75.32),                                              # « j'allais montrer 8 »
              (6, 16.4, 21.6, "raw")] + CHUTE
R_POURQUOI = [(5, 16.5, 23.65, "raw")] + POURQUOI + [(4, 86.2, 93.95)] + PRESTA
LONG = (
    [(1, 0.85, 7.3), (5, 6.55, 11.2)]                                                     # cold open : test micro + hook boomer
    + [(4, 0.0, 7.9), (4, 8.55, 13.78), (4, 13.8, 18.6), (4, 25.3, 29.9), (4, 30.0, 35.3)]  # « nous y sommes »
    + [(3, 5.75, 12.55), (3, 14.15, 20.18), (3, 22.55, 24.65)]                           # 27 ans à scroller
    + [(4, 37.23, 39.58, "raw"), (4, 43.58, 45.06, "raw"), (4, 47.6, 52.95), (4, 56.02, 62.6)]  # présentation
    + POURQUOI + [(4, 78.0, 81.48), (4, 82.48, 93.95)]                                                       # pourquoi + oser
    + SEPT_JOURS
    + [(9, 1.0, 21.98)] + PRESTA                                                           # pas que des stories, me choisir
    + [(4, 96.68, 100.8)]                                                                  # « on se retrouve »
    + [(3, 50.92, 55.5, "raw"), (4, 70.6, 75.32), (2, 18.36, 22.4, "raw")] + CHUTE                        # bêtisier final
)

BR_COMMON = [
    ("boomer", 0, 1.8, B("boomer", 1, [("OK", "xb", 200, "fg"), ("BOOMER", "xb", 200, "red")], (0.5, 0.12))),
    ("observateur", 0, 1.8, B("binoculars", 0, [("27 ANS", "xb", 200, "red"), ("à observer", "it", 80, "grey")])),
    ("scroller", 0, 2.2, B("scroll", 0, [("10 ANS", "xb", 200, "fg"), ("DE SCROLL", "xb", 130, "red")])),
    ("caméra", 1, 1.6, B("tripod", 1, [("ENFIN", "it", 90, "fg"), ("DERRIÈRE", "xb", 150, "fg"), ("LA CAMÉRA", "xb", 150, "red")])),
    ("léo", 0, 2.4, ("type", 1, [("LÉO", "xb", 240, "fg"), ("27 ans", "it", 80, "fg"), ("MONTEUR VIDÉO", "xb", 110, "red")])),
    ("monteur", 0, 1.6, B("editor", 1, [("MONTEUR", "xb", 170, "red")])),
    ("l'eau", 0, 1.8, B("dive", 1, [("SE JETER", "xb", 150, "fg"), ("À L'EAU", "xb", 170, "red")])),
    ("filmer", 0, 1.5, B("camera", 1, [("SE FILMER", "xb", 160, "red")], (0.5, 0.35))),
    ("n'importe", 0, 2.0, B("crowd", 0, [("N'IMPORTE", "xb", 150, "fg"), ("QUI", "xb", 280, "red")])),
    ("original", 0, 2.2, ("type", 0, [("ULTRA", "xb", 150, "fg"), ("ORIGINAL", "xb", 160, "red"), ("(jamais vu)", "it", 70, "grey")])),
    ("entretien", 0, 2.4, B("podcast", 1, [("L'ENTRETIEN", "xb", 130, "fg"), ("VIDÉASTE", "xb", 150, "red")])),
    ("stories", 0, 1.8, B("selfie", 0, [("PAS QUE DES", "it", 72, "fg"), ("STORIES", "xb", 190, "red")])),
    ("téléphone", 0, 1.4, B("phone", 0, [("MON TÉLÉPHONE", "xb", 140, "red")])),
    ("influenceuse", 0, 1.6, B("influencer", 0, [("INFLUENCEUSE", "xb", 140, "red")], (0.35, 0.3))),
    ("prestation", 0, 1.8, B("handshake", 0, [("UNE", "it", 80, "fg"), ("PRESTATION", "xb", 150, "red"), ("À VENDRE", "xb", 130, "fg")])),
]
# --- motion paper collage (façon Valeknoraje) : réservé aux idées clés, la voix continue dessous ---
def CUT(n, kind="human"): return ("cut", f"{BROLL}/{n}.mp4", kind)
def PHOTO(n): return ("photo", f"{BROLL}/{n}.mp4")
C_BOOMER = ("boomer", 0, 1.8, dict(subject=CUT("boomer"), label=[("OK", 110, "fg"), ("BOOMER", 170, "red")], seed=3))
C_LEO = ("léo", 0, 2.4, dict(subject=("live",), label=[("LÉO", 150, "fg"), ("27 ANS · MONTEUR", 80, "red")], seed=5))
C_EAU = ("l'eau", 0, 1.8, dict(subject=CUT("dive"), motion="fall", label=[("SE JETER", 100, "fg"), ("À L'EAU", 150, "red")], seed=7))
C_SEVEN = ("7", 0, 2.0, dict(bigtext=("7", "fg"), label=[("JOURS", 150, "red")], seed=9))
C_CROWD = ("n'importe", 0, 2.0, dict(subject=PHOTO("crowd"), label=[("N'IMPORTE", 100, "fg"), ("QUI", 170, "red")], label_rot=3, seed=15))
C_PRESTA = ("prestation", 0, 1.8, dict(subject=PHOTO("handshake"), label=[("UNE PRESTATION", 90, "fg"), ("À VENDRE", 140, "red")], seed=11))
C_OSER = ("oser", 0, 1.5, dict(bigtext=("OSER", "fg"), seed=13))
C_TEST = ("test", 1, 1.6, dict(subject=("live",), label=[("TEST", 150, "red"), ("1, 2… 1, 2", 80, "fg")], seed=17))
C_HUIT = ("8", 0, 1.4, dict(bigtext=("8", "fg"), label=[("(ENCORE)", 110, "red")], seed=19))


def without(lst, *trigs):
    return [x for x in lst if x[0] not in trigs]


# emojis : toujours le SENS de la phrase (réfléchir -> cerveau, scroller -> téléphone, etc.)
EMO_INTRO = [("boomer", 0, "👴"), ("observateur", 0, "👀"), ("octobre", 0, "🍂"), ("couilles", 0, "🥚"), ("monde", 0, "🙅"),
             ("caméra", 2, "🎥"), ("vidéaste", 0, "🎬"), ("original", 0, "🤡"), ("plateforme", 0, "📺"),
             ("habitude", 0, "🤳"), ("influenceuse", 0, "💅"), ("vendre", 0, "💼")]
# zooms « punch-in » sur les phrases qui comptent
Z_INTRO = [("abuse", 0, 1.3), ("couilles", 0, 1.5), ("montrer", 0, 1.6), ("ultra", 0, 1.2), ("vendre", 0, 1.4), ("plateforme", 0, 1.2)]

OUTPUTS_V7 = {
    "01_reel_intro_jour1": dict(format="9:16", title="JOUR 1/7", segments=R_INTRO, broll=without(BR_COMMON, "boomer", "léo", "l'eau", "monteur"),
                                collage=[C_BOOMER, C_LEO, C_EAU, C_SEVEN], full=[], emoji=EMO_INTRO, zoom=Z_INTRO, cta="JOUR 2/7 DEMAIN · ABONNE-TOI"),
    "02_reel_betisier": dict(format="9:16", title="BÊTISIER", segments=R_BETISIER,
                             collage=[C_TEST, C_HUIT],
                             broll=[("appellerais", 0, 1.6, B("brain", 1, [("RÉFLÉCHIS", "xb", 170, "red")], (0.5, 0.3))),
                                    ("mot", 0, 1.6, ("type", 0, [("[MOT", "xb", 170, "fg"), ("INTROUVABLE]", "xb", 120, "red")])),
                                    ("8", 1, 1.6, ("type", 1, [("8 ?", "xb", 260, "red"), ("(c'est 7)", "it", 90, "fg")]))],
                             full=[MERDE],
                             emoji=[("test", 0, "🎤"), ("première", 0, "😅"), ("boutons", 0, "🫣"), ("gueule", 1, "🤕"),
                                    ("oublié", 0, "🧠"), ("mot", 0, "🤔"), ("8", 1, "🤦"), ("putain", 1, "🤬")],
                             zoom=[("première", 0, 1.3), ("boutons", 0, 1.3), ("oublié", 0, 1.4), ("alors", 0, 1.4)]),
    "03_reel_pourquoi_je_me_lance": dict(format="9:16", title="POURQUOI JE ME LANCE", segments=R_POURQUOI,
                                         broll=[("réflexion", 0, 1.8, B("brain", 0, [("DES MOIS DE", "it", 72, "fg"), ("RÉFLEXION", "xb", 160, "red")], (0.5, 0.3)))]
                                         + [b for b in BR_COMMON if b[0] in ("filmer", "téléphone", "influenceuse", "prestation")],
                                         collage=[C_EAU, C_CROWD, C_OSER], full=[], cta="LA SUITE DEMAIN · ABONNE-TOI",
                                         emoji=[("temps", 0, "⏳"), ("réflexion", 0, "🧠"), ("couilles", 0, "🥚"), ("monde", 0, "🙅"),
                                                ("caméra", 0, "🎥"), ("suis", 0, "🙋"), ("vendre", 0, "💼")],
                                         zoom=[("putain", 0, 1.3), ("couilles", 0, 1.5), ("montrer", 0, 1.6), ("suis", 0, 1.2), ("vendre", 0, 1.4)]),
    "04_video_longue": dict(format="16:9", title="JOUR 1/7", segments=LONG, collage=[C_BOOMER, C_LEO, C_EAU, C_CROWD, C_SEVEN, C_OSER, C_PRESTA],
                            broll=without(BR_COMMON, "boomer", "léo", "l'eau", "n'importe", "prestation", "monteur") + [("smartphone", 0, 1.8, B("phone", 1, [("SMARTPHONE", "xb", 150, "red")])),
                                               ("audience", 0, 1.8, B("crowd", 1, [("UNE", "it", 80, "fg"), ("AUDIENCE", "xb", 160, "red")])),
                                               ("scène", 0, 1.6, B("camera", 1, [("EN SCÈNE", "xb", 160, "red")], (0.5, 0.35))),
                                               ("services", 0, 1.8, B("editing", 0, [("MES", "it", 80, "fg"), ("SERVICES", "xb", 160, "red")])),
                                               ("appellerais", 0, 1.6, B("brain", 1, [("RÉFLÉCHIS", "xb", 170, "red")], (0.5, 0.3)))],
                            full=[("test", 1, 1.5, 0, [("TEST", "xb", 230, "red"), ("1, 2… 1, 2", "it", 84, "fg")]), ("partie", 0, 1.3, 1, [("BÊTISIER", "xb", 210, "red"), ("(désolé)", "it", 80, "fg")]), MERDE],
                            emoji=EMO_INTRO + [("possible", 0, "🤯"), ("réseaux", 0, "📲"), ("présenter", 0, "👋"),
                                               ("oser", 0, "💪"), ("choisir", 0, "👉"), ("oublié", 0, "🧠")],
                            zoom=Z_INTRO + [("moment", 0, 1.4), ("oser", 0, 1.4), ("choisir", 0, 1.4)]),
}


# ======================= TESTS DE STYLE (déc. 2026) : plus de concept « 7 jours », le reel présente Léo =======================
# Structure : accroche boomer -> 27 ans à scroller -> Léo, monteur -> pourquoi (se jeter à l'eau, n'importe qui) -> pas que des stories -> prestations
R_PRESENTATION = ([(5, 6.55, 11.2)] + [(3, 5.75, 12.55), (3, 14.15, 20.18), (3, 22.55, 24.65)]
                  + [(4, 37.23, 39.58, "raw"), (4, 43.58, 45.06, "raw")] + POURQUOI
                  + [(9, 1.0, 5.85), (9, 7.40, 9.19)] + PRESTA)


def tint(scenes, amt):
    """Applique un dosage imprimé (1) / naturel (0) à une liste de scènes collage."""
    return [(a, b, c, dict(d, print=amt)) for a, b, c, d in scenes]


C_OBS = ("observateur", 0, 1.8, dict(subject=PHOTO("binoculars"), label=[("27 ANS", 110, "fg"), ("À OBSERVER", 130, "red")], label_rot=2, seed=21))
C_SCROLL = ("scroller", 0, 2.0, dict(subject=CUT("phone", "obj"), motion="left", label=[("10 ANS", 110, "fg"), ("À SCROLLER", 140, "red")], seed=23))
C_CAM = ("caméra", 1, 1.6, dict(subject=PHOTO("tripod"), label=[("ENFIN", 90, "fg"), ("DERRIÈRE LA CAMÉRA", 110, "red")], seed=25))
C_STORIES = ("stories", 0, 1.8, dict(subject=PHOTO("selfie"), label=[("PAS QUE DES", 90, "fg"), ("STORIES", 150, "red")], label_rot=3, seed=27))
C_INFLU = ("influenceuse", 0, 1.6, dict(subject=CUT("influencer"), label=[("L'INFLUENCEUSE", 120, "red")], seed=29))
C_PRESTA_END = ("prestation", 0, 2.6, dict(subject=PHOTO("handshake"), label=[("DES PRESTATIONS", 100, "fg"), ("À VENDRE", 150, "red")], seed=11))
# style C : Léo détouré sur le papier, qui parle
L_POURQUOI = ("pourquoi", 0, 2.2, dict(subject=("live",), label=[("POURQUOI", 120, "fg"), ("JE FAIS ÇA ?", 120, "red")], seed=31))
L_NIMPORTE = ("n'importe", 0, 2.6, dict(subject=("live",), label=[("N'IMPORTE QUI", 110, "fg"), ("PEUT LE FAIRE", 120, "red")], seed=33))
L_PRESTA = ("prestation", 0, 2.6, dict(subject=("live",), label=[("J'AI DES PRESTATIONS", 90, "fg"), ("À VENDRE", 150, "red")], seed=35))

_EMO = [e for e in EMO_INTRO if e[0] not in ("original", "plateforme", "vidéaste")]
_Z = [z for z in Z_INTRO if z[0] not in ("ultra", "plateforme")]
_ALL_C = ("boomer", "observateur", "scroller", "caméra", "léo", "monteur", "l'eau", "n'importe", "stories", "influenceuse", "prestation", "téléphone")

OUTPUTS = {
    # A : collage partout, couleurs imprimées (le plus proche de Valek)
    "TEST_A_collage_total": dict(format="9:16", segments=R_PRESENTATION,
        broll=[b for b in BR_COMMON if b[0] in ("filmer",)],
        collage=tint([C_BOOMER, C_OBS, C_SCROLL, C_CAM, C_LEO, C_EAU, C_CROWD, C_STORIES, C_INFLU, C_PRESTA_END], 1.0),
        emoji=[e for e in _EMO if e[0] in ("couilles", "monde", "habitude", "vendre")], zoom=_Z),
    # B : hybride — collage sur les idées clés, cartes flottantes sur le reste, mélange imprimé / naturel
    "TEST_B_hybride": dict(format="9:16", segments=R_PRESENTATION,
        broll=without(BR_COMMON, *[c for c in _ALL_C if c in ("boomer", "léo", "monteur", "l'eau", "n'importe", "influenceuse", "prestation")]),
        collage=tint([C_BOOMER, C_LEO, C_EAU, C_CROWD, C_INFLU, C_PRESTA_END], 0.5), emoji=_EMO, zoom=_Z),
    # C : Léo détouré sur le papier aux moments forts, couleurs naturelles
    "TEST_C_toi_sur_papier": dict(format="9:16", segments=R_PRESENTATION,
        broll=without(BR_COMMON, "boomer", "léo", "monteur", "l'eau", "n'importe", "prestation"),
        collage=tint([C_BOOMER, C_LEO, L_POURQUOI, C_EAU, L_NIMPORTE, L_PRESTA], 0.15), emoji=_EMO, zoom=_Z),
}


# ======================= TEST D : version cohérente (retour de Léo du 22/12) =======================
# Règle : une image SEULEMENT quand la phrase montre quelque chose de concret (un boomer, des jumelles, un téléphone,
# un plongeon, une influenceuse, un logiciel de montage). Sur les idées abstraites (« n'importe qui peut le faire »,
# « pourquoi je fais ça ») : on reste sur Léo, avec au plus un zoom.
# Dérush resserré : « Exactement » parasite du début retiré, « me voici enfin derrière la caméra » retiré (3e fois),
# « justement… aussi… peut y arriver » retirés, second « au-delà de ça » retiré.
R_PRES_D = ([(5, 7.2, 11.2)]                                                  # Est-ce que ça se voit que je suis un boomer…
            + [(3, 5.75, 12.55), (3, 14.15, 20.02)]                           # 27 ans observateur / 10 ans à scroller à foison
            + [(4, 37.23, 39.58, "raw"), (4, 43.58, 45.06, "raw")]            # Léo, 27 ans, monteur depuis octobre
            + [(3, 25.7, 31.4), (3, 32.68, 34.0, "raw"), (3, 34.22, 35.95)]   # pourquoi / se jeter à l'eau / pas à la portée de tout le monde. Ce que je cherche avant tout,
            + [(3, 38.0, 40.5), (3, 41.75, 43.85), (3, 44.7, 46.45)]          # c'est à montrer | que n'importe qui | peut se filmer derrière la caméra
            + [(9, 1.0, 5.85), (9, 7.40, 9.19)]                               # pas que des stories dont j'ai l'habitude de poster tous les jours
            + PRESTA)                                                         # parce qu'au-delà de … l'influenceuse, au-delà de ça, j'ai des prestations à vendre (le 2e « au-delà » garde la phrase clé intelligible)

D_LEO = ("léo", 0, 2.6, dict(subject=("live",), label=[("LÉO", 150, "fg"), ("27 ANS · MONTEUR VIDÉO", 76, "red")], seed=5, print=0.5))
D_PRESTA = ("prestations", 0, 2.6, dict(subject=PHOTO("editor"), label=[("MONTAGE", 120, "fg"), ("VIDÉO", 150, "red")], seed=41, print=0.5))
OUTPUTS["TEST_D_coherent"] = dict(
    format="9:16", segments=R_PRES_D,
    broll=[b for b in BR_COMMON if b[0] in ("observateur", "scroller")],
    collage=tint([C_BOOMER, C_EAU, C_INFLU], 0.5) + [D_LEO, D_PRESTA],
    emoji=[("boomer", 0, "👴"), ("observateur", 0, "👀"), ("habitude", 0, "🤳")],
    zoom=[("abuse", 0, 1.3), ("pourquoi", 0, 1.2), ("couilles", 0, 1.5), ("montrer", 0, 1.4)])


# ======================= TEST E : boîte à outils « cinéma sombre » (réf. Red Sun, REFERENCES.md) =======================
# Même texte que le test D. Seuls changent les éléments de montage : étalonnage noir et blanc + rouge, sous-titres karaoké
# en bandeau, mots géants derrière la tête, écho rouge, compteur, trait de lumière, silence au noir, interface animée,
# B-roll plein cadre étalonné. Toujours la règle : image seulement sur le concret ; sur l'abstrait, de la typo.
OUTPUTS["TEST_E_sombre"] = dict(
    format="9:16", segments=R_PRES_D, grade="dark", caps="box", broll_full=True,
    broll=[("observateur", 0, 1.4, B("binoculars", 0, [])), ("scroller", 0, 1.4, B("scroll", 0, [])),
           ("l'eau", 0, 1.4, B("dive", 0, [])), ("stories", 0, 1.4, B("selfie", 0, [])), ("influenceuse", 0, 1.4, B("influencer", 0, [], (0.35, 0.3)))],
    fx=[("boomer", 0, 1.0, "echo", dict(text="BOOMER")),
        ("27", 0, 1.6, "counter", dict(**{"from": 0, "to": 27, "label": "ANNÉES"})),
        ("10", 0, 0.9, "counter", dict(**{"from": 0, "to": 10, "label": "ANNÉES À SCROLLER"})),
        ("léo", 0, 0.6, "streak", {}),
        ("léo", 0, 0.8, "bigword", dict(text="LÉO")),
        ("monteur", 0, 1.1, "bigword", dict(text="MONTEUR")),
        ("pourquoi", 0, 1.1, "chapter", dict(num="01", title="POURQUOI\nJE ME\nLANCE")),
        ("déjà", 0, 0.30, "glitch", {}),
        ("évidemment", 0, 1.2, "chapter", dict(num="02", title="CE QUI\nT'ATTEND")),
        ("téléphone", 0, 0.9, "call", dict(name="NOUVEAU CLIENT")),
        ("tout", 0, 1.2, "bigword", dict(text="TOUT\nLE MONDE")),
        ("n'importe", 0, 1.3, "bigword", dict(text="N'IMPORTE\nQUI")),
        ("prestations", 0, 2.8, "checklist", dict(title="MES PRESTATIONS", items=["MONTAGE VIDÉO", "SOUS-TITRES", "B-ROLL & MOTION", "MIXAGE AUDIO"], done="DISPO"))],
    zoom=[("abuse", 0, 1.3), ("montrer", 0, 1.4)])


# ======================= Série F/G/H (24/12) : trois styles, même texte, pensés pour retenir =======================
# Commun : accroche écrite dès la 1re image, un changement visuel toutes les 2-3 s, punch-in alterné à chaque coupe,
# appel à l'action en DM sur la phrase « j'ai des prestations à vendre ».
HOOK = "À 27 ANS, JE ME LANCE"
CTA = "ÉCRIS « MONTAGE » EN DM"
CHECK = ("prestations", 0, 2.8, "checklist", dict(title="MES PRESTATIONS", items=["MONTAGE VIDÉO", "SOUS-TITRES", "B-ROLL & MOTION", "MIXAGE AUDIO"], done="DISPO"))

# F : naturel et punchy (Le Raptor / VK) + les meilleurs effets motion, en couleurs
OUTPUTS["TEST_F_punchy"] = dict(
    format="9:16", segments=R_PRES_D, title=HOOK, cta=CTA,
    broll=[b for b in BR_COMMON if b[0] in ("observateur", "scroller")] + [("l'eau", 0, 1.4, B("dive", 0, [])), ("influenceuse", 0, 1.3, B("influencer", 0, [], (0.35, 0.3)))],
    fx=[("boomer", 0, 1.0, "bigword", dict(text="BOOMER", color="red")),
        ("27", 0, 1.5, "counter", dict(**{"from": 0, "to": 27, "label": "ANNÉES"})),
        ("léo", 0, 0.30, "glitch", {}),
        ("monteur", 0, 1.1, "bigword", dict(text="MONTEUR", color="red")),
        ("pourquoi", 0, 0.30, "glitch", {}),
        ("n'importe", 0, 1.3, "bigword", dict(text="N'IMPORTE\nQUI")),
        ("téléphone", 0, 0.9, "call", dict(name="NOUVEAU CLIENT")),
        CHECK],
    emoji=[("couilles", 0, "💪"), ("chaîne", 0, "🎬"), ("jours", 0, "🔥")],
    zoom=[("abuse", 0, 1.3), ("cherche", 0, 1.2), ("montrer", 0, 1.4), ("camera", 0, 1.0)])

# G : cinéma sombre complet (Red Sun) = test E + accroche + CTA
OUTPUTS["TEST_G_sombre"] = dict(OUTPUTS["TEST_E_sombre"], title=HOOK, cta=CTA)

# H : collage papier (Valeknoraje, test D validé) + typo motion sur les idées abstraites
OUTPUTS["TEST_H_papier_motion"] = dict(
    OUTPUTS["TEST_D_coherent"], title=HOOK, cta=CTA,
    fx=[("27", 0, 1.5, "counter", dict(**{"from": 0, "to": 27, "label": "ANNÉES"})),
        ("n'importe", 0, 1.3, "bigword", dict(text="N'IMPORTE\nQUI", color="red"))],
    zoom=[("abuse", 0, 1.3), ("pourquoi", 0, 1.2), ("couilles", 0, 1.5)])


# ======================= Dérush des parasites (25/12) =======================
# Retranscription forcée des hésitations (prompt « euh, bah, ben… ») : Whisper les efface sinon, donc le dérush par mots
# les laissait passer. Intervalles source retirés (bornes recalées sur le point le plus silencieux par le moteur).
CUTS = [(3, 5.55, 6.50),    # caméra ? [voilà] après avoir
        (3, 7.58, 8.52),    # passé, [euh] les 27
        (3, 10.56, 11.18),  # ma vie, [euh] à être
        (3, 14.10, 14.38),  # faisait, [bon] 27 années
        (3, 25.60, 26.12),  # [euh] pourquoi
        (3, 27.24, 27.45),  # ça ? [bah] déjà
        (3, 29.00, 29.58, "x"),  # parce que [bon] porter
        (3, 30.98, 32.64),  # se filmer, [euh, c'est pas, malheureusement] c'est pas la portée
        (3, 34.00, 34.78),  # tout le monde. [voilà] ce que je cherche
        (3, 38.25, 39.25),  # c'est [à…] à montrer
        (3, 42.28, 43.02),  # que [euh] n'importe qui
        (4, 38.02, 38.50),  # Léo, [euh] 27 ans
        (9, 2.96, 3.40),    # cette chaîne, [euh] il n'y aura
        (9, 4.52, 5.04),    # pas que [euh] des stories
        (9, 5.66, 5.90),    # stories [euh]
        (9, 9.14, 11.00),   # tous les jours [en fait, parce que, euh]
        # répétitions (26/12)
        (5, 8.31, 8.84, "x"),    # je suis [un boomer,] un énorme boomer
        (9, 8.56, 8.77, "x"),    # poster [un peu] tous les jours
        (9, 32.80, 34.38, "x"),  # faire l'influenceuse, [au-delà de ça,] j'ai des prestations
        (9, 27.90, 28.72),       # tous les jours [en fait.] parce qu'au-delà
        (9, 35.45, 36.30)]       # à vendre. [souffle]


# I : épuré (Le Raptor pur) — sous-titres, punch-ins, emojis, 4 B-roll concrets, accroche + CTA. Aucun effet motion.
OUTPUTS["TEST_I_epure"] = dict(
    format="9:16", segments=R_PRES_D, title=HOOK, cta=CTA,
    broll=[b for b in BR_COMMON if b[0] in ("observateur", "scroller")] + [("l'eau", 0, 1.4, B("dive", 0, [])), ("influenceuse", 0, 1.3, B("influencer", 0, [], (0.35, 0.3)))],
    emoji=[("boomer", 0, "👴"), ("couilles", 0, "💪"), ("chaîne", 0, "🎬"), ("vendre", 0, "💸")],
    zoom=[("énorme", 0, 1.0), ("abuse", 0, 1.3), ("pourquoi", 0, 1.2), ("montrer", 0, 1.4)])


# J : F en sous-titres karaoké en bandeau (réf. Red Sun), mais en couleurs naturelles
OUTPUTS["TEST_J_karaoke_couleur"] = dict(OUTPUTS["TEST_F_punchy"], caps="box")


# fins des tests (26/12) : CTA sur « prestations » + 1,2 s de fin muette pour le lire
for _k in ("TEST_F_punchy", "TEST_G_sombre", "TEST_H_papier_motion", "TEST_I_epure", "TEST_J_karaoke_couleur"):
    OUTPUTS[_k] = dict(OUTPUTS[_k], cta_trig="prestations", tail=1.2)


# J2 (26/12) : J + les 4 améliorations — CTA hors zone Insta, avant/après en fin, accroche « BOOMER » dès la 1re image,
# B-roll « se filmer » pour relancer le passage calme
BA_AFTER = f"{SP}/ba_after_J2.mp4"   # copie figée de la J (le rendu en cours ne peut pas servir de source)
OUTPUTS["TEST_J2_ameliore"] = dict(
    OUTPUTS["TEST_J_karaoke_couleur"], title=None, tail=2.6,
    broll=[b for b in BR_COMMON if b[0] in ("observateur", "scroller")] + [("l'eau", 0, 1.4, B("dive", 0, [])),
           ("filmer", 0, 1.3, B("tripod", 0, [], (0.62, 0.45))), ("influenceuse", 0, 1.3, B("influencer", 0, [], (0.35, 0.3)))],
    fx=[("estce", 0, 1.8, "bigword", dict(text="BOOMER", color="red")),
        ("27", 0, 1.5, "counter", dict(**{"from": 0, "to": 27, "label": "ANNÉES"})),
        ("léo", 0, 0.30, "glitch", {}),
        ("monteur", 0, 1.1, "bigword", dict(text="MONTEUR", color="red")),
        ("pourquoi", 0, 0.30, "glitch", {}),
        ("n'importe", 0, 1.3, "bigword", dict(text="N'IMPORTE\nQUI")),
        ("téléphone", 0, 0.9, "call", dict(name="NOUVEAU CLIENT")),
        ("prestations", 0, 1.3, "checklist", dict(title="MES PRESTATIONS", items=["MONTAGE VIDÉO", "SOUS-TITRES", "B-ROLL & MOTION", "MIXAGE AUDIO"], done="DISPO")),
        ("vendre", 0, 2.6, "beforeafter", dict(before=(SOURCES[3], 10.15), after=(BA_AFTER, 0.25)))],
    emoji=[("couilles", 0, "💪"), ("chaîne", 0, "🎬"), ("jours", 0, "🔥")])


# ---------- 28/12 : quatre styles neufs, tirés des références (aucun ne reprend F à J2) ----------
_END = dict(format="9:16", segments=R_PRES_D, title=None, cta=CTA, cta_trig="prestations", tail=1.2)
_BRC = lambda *keys: [b for b in BR_COMMON if b[0] in keys]

# K : MÈME (Le Raptor poussé) — couleurs franches, mot clé jaune, tampons qui claquent, emojis, zooms serrés
OUTPUTS["TEST_K_meme"] = dict(_END, grade="pop", keycol="yellow",
    broll=_BRC("observateur", "scroller") + [("l'eau", 0, 1.4, B("dive", 0, [])), ("filmer", 0, 1.3, B("tripod", 0, [], (0.62, 0.45))),
                                            ("influenceuse", 0, 1.3, B("influencer", 0, [], (0.35, 0.3)))],
    fx=[("boomer", 0, 1.1, "stamp", dict(text="BOOMER", sub="CERTIFIÉ 100 %", color="red", rot=-8)),
        ("abuse", 0, 0.9, "stamp", dict(text="J'ABUSE", sub="(UN PEU)", color="yellow", rot=6)),
        ("léo", 0, 1.5, "stamp", dict(text="LÉO, 27 ANS", sub="MONTEUR DEPUIS OCTOBRE", color="white", rot=-4)),
        ("n'importe", 0, 1.2, "stamp", dict(text="N'IMPORTE QUI", color="yellow", rot=-6)),
        ("prestations", 0, 1.9, "stamp", dict(text="DISPO", sub="MONTAGE · SOUS-TITRES · MOTION", color="red", rot=-10))],
    emoji=[("couilles", 0, "💪"), ("monde", 0, "🌍"), ("chaîne", 0, "🎬"), ("jours", 0, "🔥"), ("téléphone", 0, "📱")],
    zoom=[("cherche", 0, 1.1), ("montrer", 0, 1.3), ("évidemment", 0, 1.0), ("aura", 0, 1.0)])

# L : TYPO PLEIN ÉCRAN (VK Studio) — cartes couleur où les mots tombent, en alternance avec la face cam
_KC = lambda trig, dur, lines, bg, kicker="": (trig, 0, dur, "kcard", dict(lines=lines, bg=bg, kicker=kicker))
OUTPUTS["TEST_L_typo"] = dict(_END,
    broll=[("l'eau", 0, 1.4, B("dive", 0, [])), ("influenceuse", 0, 1.3, B("influencer", 0, [], (0.35, 0.3)))],
    fx=[_KC("boomer", 1.0, [("UN ÉNORME", "fg", 140), ("BOOMER", "acc", 240)], "yellow"),
        _KC("27", 1.5, [("27 ANS", "acc", 260), ("À OBSERVER", "fg", 140)], "black"),
        _KC("scroller", 1.2, [("10 ANS", "fg", 230), ("À SCROLLER", "acc", 170)], "yellow"),
        _KC("léo", 1.6, [("LÉO", "fg", 320), ("MONTEUR", "acc", 160)], "red", "27 ANS"),
        _KC("pourquoi", 0.9, [("POURQUOI ?", "fg", 200)], "black"),
        _KC("n'importe", 1.3, [("N'IMPORTE", "fg", 170), ("QUI", "acc", 340)], "yellow"),
        _KC("prestations", 2.0, [("MONTAGE", "fg", 170), ("SOUS-TITRES", "fg", 140), ("MOTION", "acc", 190)], "black", "CE QUE JE VENDS")],
    zoom=[("abuse", 0, 1.3), ("cherche", 0, 1.2), ("montrer", 0, 1.4)])

# M : MARQUEUR — look pellicule chaud, annotations jaunes dessinées à la main sur l'image (flèches, cercles, notes)
_DD = lambda trig, dur, items: (trig, 0, dur, "doodle", dict(items=items))
OUTPUTS["TEST_M_marqueur"] = dict(_END, grade="film", keycol="yellow",
    broll=_BRC("scroller") + [("l'eau", 0, 1.4, B("dive", 0, [])), ("influenceuse", 0, 1.3, B("influencer", 0, [], (0.35, 0.3)))],
    fx=[_DD("boomer", 1.5, [dict(type="circle", c=(520, 840), r=(250, 370), dur=0.3), dict(type="text", xy=(700, 250), text="LE BOOMER", size=95, rot=-8),
                            dict(type="arrow", **{"from": (830, 320), "to": (740, 540)}, bend=-50, dur=0.2)]),
        _DD("27", 1.6, [dict(type="text", xy=(540, 260), text="27 ANS !", size=150, rot=-5), dict(type="underline", **{"from": (300, 360)}, to_x=780, dur=0.2)]),
        _DD("léo", 1.5, [dict(type="text", xy=(250, 300), text="C'EST MOI", size=90, rot=-8),
                         dict(type="arrow", **{"from": (270, 380)}, to=(390, 600), bend=60, dur=0.22)]),
        _DD("monteur", 1.4, [dict(type="text", xy=(540, 240), text="MONTEUR", size=140, rot=-4),
                             dict(type="text", xy=(600, 380), text="depuis octobre", size=70, rot=-4, dur=0.3)]),
        _DD("n'importe", 1.6, [dict(type="text", xy=(540, 260), text="N'IMPORTE QUI", size=110, rot=-6),
                               dict(type="underline", **{"from": (200, 350)}, to_x=880, dur=0.2), dict(type="text", xy=(820, 470), text="(même moi)", size=65, rot=8)]),
        _DD("prestations", 2.3, [dict(type="text", xy=(540, 150), text="MES PRESTAS", size=105, rot=-3),
                                 dict(type="text", xy=(450, 260), text="montage", size=72, rot=0, dur=0.2), dict(type="check", at=(690, 250)),
                                 dict(type="text", xy=(450, 350), text="sous-titres", size=72, rot=0, dur=0.2), dict(type="check", at=(730, 340)),
                                 dict(type="text", xy=(450, 440), text="motion", size=72, rot=0, dur=0.2), dict(type="check", at=(650, 430))])],
    zoom=[("abuse", 0, 1.3), ("cherche", 0, 1.2), ("évidemment", 0, 1.0)])

# N : DOCU CINÉ — look pellicule, B-rolls PLEIN CADRE (la voix continue dessous), cartes chapitre, très peu de graphisme
_BF = lambda trig, dur, name, focus=(0.5, 0.45): (trig, 0, dur, B(name, 0, [], focus))
OUTPUTS["TEST_N_docu"] = dict(_END, grade="film", broll_full=True,
    broll=[_BF("observateur", 1.6, "binoculars"), _BF("scroller", 1.6, "scroll"), _BF("l'eau", 1.4, "dive"), _BF("filmer", 1.3, "tripod", (0.62, 0.45)),
           _BF("n'importe", 1.4, "crowd"), _BF("influenceuse", 1.2, "influencer", (0.35, 0.3))],
    fx=[("léo", 0, 1.4, "bigword", dict(text="LÉO")),
        ("pourquoi", 0, 1.1, "chapter", dict(num="01", title="POURQUOI\nJE ME\nLANCE")),
        ("évidemment", 0, 1.1, "chapter", dict(num="02", title="CE QUI\nT'ATTEND")),
        ("prestations", 0, 2.0, "checklist", dict(title="MES PRESTATIONS", items=["MONTAGE VIDÉO", "SOUS-TITRES", "B-ROLL & MOTION", "MIXAGE AUDIO"], done="DISPO"))],
    zoom=[("abuse", 0, 1.3), ("cherche", 0, 1.2)])


# ---------- studio (page Claude) : chaque demande envoyée depuis la page devient TEST_<version>_S<n> ----------
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "studio"))
import apply as _studio
STUDIO = _studio.build(OUTPUTS, B, f"{SP}/v3")
