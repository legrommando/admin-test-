---
name: montage-reels
description: Monter les rushs face cam de Léo en reels 9:16 et en vidéo longue 16:9, selon sa charte (Le Raptor + VK Studio + Valeknoraje). Utiliser dès que Léo envoie des rushs vidéo à monter, découper en reels, sous-titrer ou mixer.
---

# Montage des rushs de Léo

Lire d'abord `montage/STYLE.md` (la charte) et `montage/REFERENCES.md` (les chaînes et vidéos de référence que Léo a fournies : y ajouter une fiche à chaque nouvelle référence). Le moteur est `montage/render3.py`, piloté par un fichier projet dans `montage/projects/` (modèle : `2026-12-15_intro.py`, sortie `TEST_D_coherent` = la référence validée par Léo).

Dans le skill importé dans Claude (hors dépôt), les mêmes fichiers sont dans `scripts/` à côté de ce SKILL.md : remplacer `montage/` par `scripts/`.

Outils : ffmpeg (avec libass), polices Inter (paquet fonts-inter) et Noto Color Emoji, Python 3 + numpy, Pillow, scipy, faster-whisper, rembg[cpu], mediapipe. Modèles téléchargés une fois dans `/opt/montage/` : `selfie_multiclass.tflite` (storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/) et `sh.rnnn` (raw.githubusercontent.com/GregorR/rnnoise-models, dossier somnolent-hogwash-2018-09-01).

## Étapes
1. **Inventaire** : `ffprobe` de chaque rush (durée, rotation). Planche contact (`fps=6/durée,tile`) pour voir le contenu.
2. **Transcription** : `montage/transcribe.py` (faster-whisper `small`, français, mots horodatés). Le modèle vient de huggingface.co : si l'hôte est bloqué, demander l'accès (et `HF_HUB_DISABLE_XET=1`). Extraire d'abord l'audio en wav 16 kHz mono par rush.
3. **Dérush** : lire les transcriptions, repérer les prises multiples d'une même idée, garder la meilleure phrase de chaque. Couper blancs, hésitations et ratés (les ratés drôles vont au bêtisier). Écrire les segments `(rush, début, fin)` dans un nouveau fichier projet. `"raw"` en 4e champ désactive le calage auto sur les silences.
4. **Habillage** : B-roll (`broll`) sur chaque idée concrète, cartes plein écran (`full`) sur 2-3 punchlines/chiffres, emojis (`emoji`) 4-6 par reel, titre (`title`).
5. **B-roll** (méthode par défaut, sans clé) : `montage/broll_index.py search dossier "nom=mots clés anglais|variante" ...`
   cherche dans l'index public de 400 000 vidéos Pexels (Hugging Face `jovianzm/Pexels-400k`) et fait une planche contact
   `_candidats.jpg` à regarder. Ensuite `broll_index.py get dossier nom=<n° du candidat> ...` télécharge les clips
   (hôtes nécessaires : huggingface.co, cdn-lfs.hf.co, us.aws.cdn.hf.co, www.pexels.com, videos.pexels.com, images.pexels.com).
   Nommer comme dans `B("nom", ...)` du projet ; une vidéo `nom.mp4` est prioritaire sur une photo `nom.jpg`, et sans fichier
   le moteur met une carte typographique. Alternative avec clé API : `broll_pexels.py`.
   Wikimedia Commons ne marche pas depuis le cloud (API en 429 permanent).
6. **Rendu** : `python3 montage/render3.py montage/projects/<projet>.py`. Sorties dans `exports/` (non versionné). Vérifier une planche contact et le loudness (`ebur128`, cible -14 LUFS).
7. **Livrables** : 1 reel principal + 1 bêtisier + 1-2 extraits thématiques en 9:16, et 1 vidéo longue en 16:9. Les envoyer à Léo.

## À ne pas faire
- Pas de musique : Léo la met lui-même.
- Pas d'extraits de films/animes (droits) : B-roll libre de droits uniquement (Pexels).
- Ne jamais couper au milieu d'un mot : vérifier les bornes avec les horodatages des mots.

## Leçons du premier montage (retours de Léo, déc. 2026)
- **Transcription** : utiliser Whisper `medium` pour le texte des sous-titres (le `small` invente des gags : « 2 jours » au lieu de « 7 putain de jours »). Le moteur re-transcrit l'audio final (small) seulement pour recaler les temps.
- **Relire les sous-titres** page par page avant livraison (dump du `subs.ass`) : mots manquants en fin de segment, bégaiements (« un un »), mot orphelin (« C'EST », « FOIS »), fautes (« oublie »). Corriger par le dérush ou `FIX` / `FIX_SEQ`. Chiffres en chiffres (7, 8).
- **Vérifier chaque segment** avec `montage/check_segments.py` : il réécoute chaque coupe et signale les mots tronqués.
- **B-rolls** : Léo veut qu'ils collent au SENS (réfléchir → cerveau, pas une image vague) et qu'ils soient **déjà posés** quand le mot sort. Le moteur ancre la carte sur le début du groupe (« un entretien ») et l'anticipe de 0,22 s.
- **Emojis** : sens littéral du mot, jamais décoratif.
- **Voix** : légèrement accélérée (×1.18), respirations atténuées entre les mots (garde-fou énergie : on ne touche jamais une trame qui ressemble à de la parole).
- **Regards vers le bas** : la détection MediaPipe (`gaze.py`) est trop bruitée pour masquer automatiquement ; demander à Léo les moments qui le gênent.
- **Instagram** : -14 LUFS, couleurs BT.709 balisées, sous-titres et emojis hors des zones d'interface (bas 25 %, colonne d'icônes à droite). Pas de titre « JOUR x/7 » ni d'appel à l'action « JOUR 2/7 DEMAIN » : Léo a abandonné le concept de série, ne les remettre que s'il le demande.
- **Livraison** : pleine qualité via SendUserFile, page Claude (fichiers ≤30 Mo), Drive (≤7 Mo par fichier via le connecteur).

## Leçons du deuxième montage (test D validé par Léo, 22/12/2026)
- **Méthode de travail** : toujours montrer un TEST court (un seul reel) avant de décliner sur les autres vidéos. Léo dit ce qui va ou pas, on recommence. Vérifier soi-même chaque test (planche contact à 2 i/s, transcription de l'audio final) avant de l'envoyer.
- **Cohérence avant quantité** : une image seulement quand la phrase montre quelque chose de CONCRET (un boomer, des jumelles, un téléphone, un plongeon, une influenceuse, un logiciel de montage). Sur les idées abstraites (« n'importe qui peut le faire », « pourquoi je fais ça ») : rester sur Léo, au plus un zoom. Léo a rejeté une foule sur « n'importe qui » : « ça n'a aucun sens ». Viser ~1 habillage toutes les 6 s, pas plus.
- **Le reel principal présente Léo** : accroche → qui il est (Léo, 27 ans, monteur vidéo) → pourquoi il se lance → ce qu'il vend (prestations de montage). Illustrer « prestations » par ce qu'il vend (timeline de montage), pas par une poignée de main.
- **Motion paper collage** (`montage/collage.py`, clé `collage` du projet, façon Valeknoraje) : fond papier crème + ombre de store, soleil rouge, découpe aux ciseaux avec bord papier et ombre, étiquette en papier déchiré scotchée, stop-motion 12 i/s, bruit de papier.
  Sujets : `("cut", vidéo, "human"|"obj")` détouré (rembg) seulement si la découpe est propre (personnes, mains, téléphone ; pas une poignée de main ni une caméra) ; sinon `("photo", vidéo)` en polaroid ; `("live",)` = Léo détouré en direct (MediaPipe multiclass : visage + corps + vêtements, sans le miroir derrière lui) ; `bigtext` pour un chiffre ou un mot.
  Réglages validés : `print=0.5` (mélange imprimé / naturel), étiquette en haut, sujet découpé DEVANT l'étiquette, sous-titres encre noire + mot clé rouge sans contour sur le papier, mais sous-titres blancs habituels sur Léo détouré (t-shirt noir). Jamais de collage sur la dernière phrase s'il y a un appel à l'action.
- **Dérush** : chasser les répétitions (« derrière la caméra » ×3), les mots de remplissage (« justement », « aussi », « peut y arriver ») et les fragments d'une prise précédente au début d'un segment (« Exactement »). Mais ne pas couper une répétition si la phrase clé qui suit devient trop rapide ou inintelligible : vérifier en transcrivant l'audio final.
- **Audio** : anti-clics (`adeclick`), débruiteur RNNoise mélangé à 70 %, bruits entre les mots baissés de 24 dB et remplacés par le silence naturel de la pièce (boucle prise dans les rushs) pour qu'aucune coupe ne tombe dans un trou. On ne peut pas écouter : demander à Léo les minutages des bruits qu'il entend.

## Styles disponibles (choisir avec Léo, ou suivre la référence qu'il donne)
- **Collage papier** (Valeknoraje) : clé `collage`, référence `TEST_D_coherent`.
- **Cinéma sombre** (Red Sun) : `grade="dark"`, `caps="box"`, `broll_full=True`, clé `fx` (bigword, echo, counter, streak, black, checklist). Référence `TEST_E_sombre`. Détail dans `montage/REFERENCES.md`.
- Quand Léo envoie une référence, il veut qu'on reprenne les **éléments de montage et de motion design**, pas le fond ni la structure de la vidéo.

## Dérush des parasites (leçon du 25/12)
- Whisper **efface les « euh »** de ses transcriptions : un dérush basé sur les mots les laisse passer. Retranscrire chaque passage gardé avec `initial_prompt="Euh, alors euh, hum, bah, ben, hein, voilà, euh... Donc euh, en fait, bon."` pour les faire apparaître.
- Chasser aussi les tics qui cassent le rythme : « bon », « voilà » de fin de phrase, « en fait », mots répétés (« c'est à… à montrer »), faux départs. Garder les tics qui font partie de l'humour de Léo (« allez, facile »).
- Lister les coupes dans `CUTS = [(rush, début, fin), ...]` (temps source). Le moteur recale les bornes sur le point le plus silencieux à ±70 ms ; ajouter `"x"` quand il n'y a pas de silence (« que bon porter »).
- `snap()` prolonge la fin d'un segment jusqu'au silence suivant (jusqu'à 0,7 s) : un parasite juste après la fin d'un segment peut donc revenir. Le couper explicitement.
- Vérifier avec `AUDIO_ONLY=1 python3 render3.py projet SORTIE`, puis retranscrire avec le même prompt : zéro hésitation et aucun mot amputé. Les timestamps de mots de Whisper sont approximatifs : en cas de doute, transcrire de petits extraits et regarder l'énergie par tranches de 50 ms.

## Style préféré de Léo pour l'instant (26/12) : TEST_J_karaoke_couleur
Projet `montage/projects/2026-12-15_intro.py`, sortie `TEST_J_karaoke_couleur` (= `TEST_F_punchy` + `caps="box"`). C'est sa préférence actuelle, pas un style figé : il veut continuer à tester d'autres styles. Proposer J comme base, mais toujours avec 1-2 variantes d'un autre style (F, I, G, H ou une nouvelle référence qu'il envoie) pour qu'il compare :
- couleurs naturelles (pas d'étalonnage sombre) ; sous-titres karaoké en bandeau (Montserrat ExtraBold, mot prononcé en noir sur bandeau blanc, 1-3 mots) ;
- accroche écrite dès la 1re image (`title`), punch-in alterné à chaque coupe, un changement visuel toutes les 2-3 s ;
- mots géants rouges derrière la tête sur 2-3 mots forts (`bigword`), compteur sur les chiffres (`counter`), glitch bref en transition, cartes B-roll flottantes SEULEMENT sur le concret, 2-3 emojis ;
- fin : appel entrant (`call`) sur « téléphone », interface `checklist` sur l'offre, CTA DM qui démarre sur le mot de l'offre (`cta_trig`) + `tail=1.2` s de fin muette ;
- dérush : aucun « euh/bon/voilà/en fait », aucune répétition (sauf les répétitions qui font la blague) — voir « Dérush des parasites ».

## Studio (page Claude « Studio de montage », slug d8c97bef-a972-4133-b784-bc372f2fd310)

Léo voit et modifie les versions dans une page à timeline (lecteur + pistes coupes / sous-titres / B-roll / effets / emojis / zooms / CTA).
Quand il dit « studio » (ou qu'il a envoyé une demande) :
1. `db_list` collection `requests` sur la page ; ne garder que `status == "en attente"`.
2. Écrire ces demandes dans `studio/requests.json` (liste de {id, version, changes, note}) : le projet en tire `TEST_<version>_S<n>` (`studio/apply.py`).
   La note libre se traite à la main dans le projet.
3. Rendre chaque `TEST_..._S<n>`, contrôler (planche contact), puis l'ajouter à `VERSIONS` dans `studio/build.py` et lancer `python3 studio/build.py`.
4. Republier les fichiers du dossier `studio/` sur la page (publish_files, mêmes chemins), puis `db_write` merge sur la demande : `status: "fait"`, `reply: "<ce qui a été fait>"`.
Le moteur écrit `timeline.json` à chaque rendu ; `TIMELINE_ONLY=1` s'arrête après (rapide, sert à vérifier une demande).
