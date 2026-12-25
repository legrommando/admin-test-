# Base de références de montage (fournies par Léo)

Chaque fiche dit ce qu'on reprend et comment le moteur peut le faire. Le style par défaut reste `STYLE.md` ;
on pioche ici quand Léo demande un style précis ou un nouveau format.

| Réf | Format | À retenir |
|---|---|---|
| Le Raptor (YouTube) | face cam humoristique | cartes B-roll flottantes, sous-titres Anton mot à mot, emojis, whooshes |
| VK Studio / Valeknoraje | shorts graphiques | cartes typo, **motion paper collage** (voir `collage.py`) |
| « Red Sun » (coach Julien, reel Insta, enreg. du 24/12/2026) | storytelling sombre + pitch d'offre | ci-dessous |
| Potatoz (YouTube @potatozfr) | ? | **pas encore analysé** : lien seul, YouTube inaccessible depuis le cloud. Demander un enregistrement d'écran |
| Marc Eksuzyan (Insta @marc_eksuzyan) | ? | **pas encore analysé** : lien seul, Instagram inaccessible. Demander un enregistrement d'écran |

## Boîte à outils « cinéma sombre » (tirée de Red Sun) : ce que Léo veut reprendre

Léo veut les ÉLÉMENTS DE MONTAGE et de motion design, pas le fond ni la structure de la vidéo. Tout est dans le moteur
(`motion.py`, test de référence `TEST_E_sombre` dans le projet du 15/12) :

| Élément | Clé projet | Usage |
|---|---|---|
| Étalonnage noir et blanc contrasté, vignette, grain ; le rouge seulement dans les graphismes | `grade="dark"` | toute la vidéo |
| Sous-titres karaoké : 1-3 mots Montserrat ExtraBold, le mot prononcé en noir dans un bandeau blanc | `caps="box"` | toute la vidéo |
| Mot géant en haut, entrée en flash blanc flou, Léo passe DEVANT les lettres | `fx: (mot, n, durée, "bigword", {text, behind})` | mot fort, prénom, idée abstraite |
| Écho : le mot répété sur toute la hauteur, image teintée rouge | `"echo", {text}` | insistance (« un ÉNORME boomer ») |
| Compteur qui défile avec flou, label espacé dessous | `"counter", {from, to, label}` | chiffres, années |
| Trait de lumière rouge horizontal sur noir, puis fondu | `"streak", {}` | changement de partie |
| Silence au noir (seul le sous-titre reste) | `"black", {}` | question, bascule |
| Fausse interface : barre qui se remplit, lignes cochées une à une | `"checklist", {title, items, done}` | offre, liste, étapes |
| B-roll plein cadre étalonné avec léger zoom avant | `broll_full=True` | images concrètes |

Pas encore fait : cartes « chapitre » (étiquette rouge « MODULE 01 —— » + titre géant sur une image), appel entrant,
glitch. Calage sous-titres : libass rend Montserrat à 0,764 × la mesure PIL (mesuré), déjà compensé.

## « Red Sun » : storytelling cinéma sombre qui mène à une offre (89 s)

**Structure (la vraie force)**
1. 0–35 s : **histoire en voix off**, sans visage. Une expérience scientifique (1967, chiens, chocs électriques, « la plupart ne sautent pas la barrière »). Phrases courtes, une image par phrase.
2. 35 s : **bascule vers le spectateur**, « Maintenant, venons-en à toi. Oui, toi. », sur écran noir. Silence visuel.
3. 46 s : **face cam**, avec présentation éclair (« Moi c'est Julien, je suis coach »), puis le problème qui l'agace.
4. 54–82 s : **l'offre, expliquée en maquettes d'interface** : modules, déblocage par niveau, tâches, appel du coach. Le visage alterne avec des écrans plein cadre.
5. Fin : **la métaphore de l'histoire revient** (« la barrière, je ne peux pas la sauter à ta place ») + **carte de marque** sur fond clair (« RED SUN · Reprends le contrôle · Bientôt disponible · Places limitées »).

**Image**
- Étalonnage noir et gris désaturé, fort contraste, grain, vignette. **Le rouge est la seule couleur** (accent, lueurs, flashs).
- **Typographie géante** pleine largeur (« 1967 », « ÉLECTRIQUES », « ABANDONNER », « CORPS », « PRODUCTIVITÉ ») : texturée (craquelée, sale), parfois **passée derrière le sujet** (effet de profondeur), parfois en rouge plein écran.
- Images d'illustration cinéma, très littérales (chien, labo, couloir, porte « SORTIE », buste grec pour « l'esprit », horloge pour « le temps »), avec un léger zoom avant.
- **Maquettes d'interface animées** pour expliquer le produit : barre de progression « LEVELING niveau 1 → 100 % », liste de tâches qui se cochent, appel entrant « JULIEN », liste « OBJECTIF / PROGRAMMATION / NUTRITION » qui s'empile.
- Transitions : trait de lumière rouge horizontal, scintillement, glitch, écrans noirs.
- Face cam serrée, fond sombre, même étalonnage désaturé.

**Sous-titres** : sans-serif grasse (type Montserrat ExtraBold), MAJUSCULES, 1 à 3 mots, au centre-bas ; **le mot clé en noir dans un bandeau blanc** (inversé), le reste en blanc avec un contour.

**Son** : voix off posée sur une musique sombre (fond vers −30 dB sous la voix), impacts sur les mots forts.

**Faisable avec le moteur**
- Étalonnage sombre + rouge seul (ffmpeg `eq`/`hue`/`colorchannelmixer` + grain) : facile.
- Sous-titres à bandeau inversé (ASS, BorderStyle 3 sur le mot clé) : facile.
- Typo géante texturée, et **derrière le sujet** grâce au détourage MediaPipe déjà en place (`collage.person_cut`) : faisable.
- Trait de lumière rouge / flash / glitch en transition : facile.
- Maquettes d'interface : faisables en PIL, mais **sur mesure pour chaque offre** (il faut le contenu réel des prestations de Léo).
- Images cinéma : Pexels couvre en partie ; pas de génération d'images ici.
- Limite : ce format repose d'abord sur l'**écriture** (une histoire qui sert de métaphore à l'offre). Il faut un script et une voix off tournés pour ça ; un rush face cam improvisé ne suffit pas.
