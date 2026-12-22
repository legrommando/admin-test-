---
name: montage-reels
description: Monter les rushs face cam de Léo en reels 9:16 et en vidéo longue 16:9, selon sa charte (Le Raptor + VK Studio + Valeknoraje). Utiliser dès que Léo envoie des rushs vidéo à monter, découper en reels, sous-titrer ou mixer.
---

# Montage des rushs de Léo

Lire d'abord `montage/STYLE.md` (la charte). Le moteur est `montage/render3.py`, piloté par un fichier projet dans `montage/projects/` (modèle : `2026-12-15_intro.py`).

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
- **Instagram** : -14 LUFS, couleurs BT.709 balisées, titre lisible dans les 2 premières secondes, appel à l'action (« JOUR 2/7 DEMAIN ») sur les 2,6 dernières secondes, sous-titres et emojis hors des zones d'interface (bas 25 %, colonne d'icônes à droite).
- **Livraison** : pleine qualité via SendUserFile, page Claude (fichiers ≤30 Mo), Drive (≤7 Mo par fichier via le connecteur).
