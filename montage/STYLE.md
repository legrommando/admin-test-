# Charte de montage — reels face cam de Léo

Références : Le Raptor (mécanique), VK Studio et Valeknoraje (graphisme).

## Moteur
`render3.py` + un fichier projet par tournage (`projects/`). Voir `.claude/skills/montage-reels/SKILL.md`.

## Format
- Vertical 1080x1920, 30 fps, H.264 CRF 19, AAC 192k.
- Reels 9:16 (1080x1920) + vidéo longue 16:9 (1920x1080 : face cam au centre sur fond flouté, B-roll sur les côtés).
- **Voix accélérée x1,12** (atempo, hauteur conservée) : dynamique mais compréhensible.
- Audio voix (le micro de Léo sonne étouffé) : passe-haut 90 Hz, -4 dB à 150 et 320 Hz (boue), +2 dB à 2,8 kHz (présence),
  +12 dB d'aigus au-dessus de 6,5 kHz (air), excitateur, de-esser, 2 compresseurs, limiteur.
  Pas de débruiteur (bruit de fond déjà à -70 dB). Normalisation **-14 LUFS** en 2 passes (TP -1.5).
- **Pas de musique** : Léo l'ajoute lui-même. Bruitages : whoosh (cartes), pop (emojis), boom (cartes plein écran).

## Rythme
- Jump cuts serrés : on enlève les blancs, les hésitations et les reprises.
- Les coupes sont calées sur les silences réels (détection d'énergie), jamais au milieu d'un mot.
- Punch-in alterné (100 % / 112 %) à chaque coupe.
- Best-of des meilleures prises quand une même phrase a été tournée plusieurs fois.
- Fin sur un raté ou une punchline (boucle de visionnage).

## Sous-titres
- 1 à 2 mots par écran, en MAJUSCULES grasses, à 60 % de la hauteur.
- Petits mots (de, le, que…) en petit italique ; mot fort en gros.
- Le mot clé en **rouge** (#E22323). Apparition « pop » (85 % → 100 % en 70 ms).
- v3 (Le Raptor) : police condensée Anton, alignée à gauche, sur 2 lignes (petite ligne + gros mot), avec révélation mot à mot et emojis ponctuels.

## B-roll / cartes
- Sur chaque idée forte (chiffre, promesse, punchline) : carte graphique beige ou noire à points, chiffres et mots en rouge et noir.
- Style Le Raptor : B-roll en carte flottante (coins arrondis, liseré blanc, ombre, légère rotation), sur le haut de l'image.
- B-roll vidéo : Pexels, via l'index public `broll_index.py` (sans clé). Licence Pexels : usage libre, sans attribution obligatoire.
- Whoosh à chaque entrée de carte.

## Déclinaisons
Chaque tournage donne : 1 reel principal + 1 bêtisier + 1 ou 2 extraits thématiques courts.
