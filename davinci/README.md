# Tâches ingrates DaVinci Resolve

4 scripts qui font le boulot répétitif dans tes projets DaVinci Resolve.
Ils marchent avec la **version gratuite** : ils se lancent depuis le menu
de Resolve.

| Script | Ce qu'il fait |
|---|---|
| **1_Preparer_le_projet** | Crée les chutiers standard (`01_Video`, `02_Audio`, `03_Images`, `04_Musique`, `05_Graphismes`, `06_Timelines`, `99_A_trier`), règle la résolution et les images/s, et crée la timeline `Montage_V1`. |
| **2_Ranger_les_medias** | Tu choisis un dossier de rushes. Le script importe tout et range chaque fichier : vidéo, audio et images dans leur chutier, avec un sous-chutier par **date** ou par **caméra**. Les fichiers déjà importés sont ignorés. |
| **3_Renommer_et_nettoyer** | Renomme les clips en série (`MonProjet_VID_001`…). Il colore en **orange** les médias hors ligne et en **beige** ceux qui ne sont utilisés dans aucune timeline. En option, il range les inutilisés à part. |
| **4_Rendus_en_lot** | Envoie toutes les timelines (ou celles filtrées) dans la file de rendu avec ton preset, en nommant les fichiers `Projet_Timeline_date`, puis lance le rendu. |

**Sécurité :** aucun script ne supprime, ne déplace ni ne renomme de fichier sur
ton disque. Seul le projet Resolve est modifié. Les noms de clips que tu as
changés à la main ne sont jamais écrasés. Pense quand même à sauvegarder ton
projet avant le premier essai.

## Installation (Windows)

1. Il faut **Python 3** installé (celui du logiciel de tri suffit). Sans lui,
   Resolve n'affiche pas les scripts `.py`.
2. Double-clique sur **`Installer_dans_DaVinci.bat`**.
3. Redémarre Resolve. Les scripts sont dans **Workspace > Scripts > Taches ingrates**.
4. Ouvre **Workspace > Console** pour lire le compte rendu de chaque script.

## Régler à ta sauce

Chaque script commence par un bloc `RÉGLAGES` que tu peux modifier avec le
Bloc-notes. Relance ensuite l'installateur. Les réglages principaux :

- **Préparer** : liste des chutiers, `LARGEUR`/`HAUTEUR`, `IMAGES_PAR_SECONDE`.
  ⚠️ Resolve refuse de changer les images/s une fois qu'une timeline existe :
  lance ce script **en premier**, sur un projet neuf.
- **Ranger** : `SOUS_CHUTIER = "date"`, `"camera"` ou `"aucun"`. Le mode
  `"camera"` utilise le premier sous-dossier (ex. `CAM_A`, `CARTE_02`).
- **Nettoyer** : `RENOMMER`, `PREFIXE`, `DEPLACER_NON_UTILISES`.
- **Rendus** : `PRESET` (nom exact, la liste s'affiche si tu te trompes),
  `FILTRE` (ex. `"_FINAL"`) et `LANCER_LE_RENDU`.

## Limites connues

- Les rendus sont limités à l'UHD 60 i/s dans la version gratuite, comme
  dans Resolve lui-même.
- Si la fenêtre de choix du dossier ne s'ouvre pas, renseigne
  `DOSSIER_RUSHES` ou `DOSSIER_SORTIE` dans le script.
- Les clips utilisés uniquement dans un compound clip ou une timeline
  imbriquée peuvent être signalés comme « non utilisés ».

## Tests (sans Resolve)

```bash
python -m unittest discover -s davinci/tests
```
