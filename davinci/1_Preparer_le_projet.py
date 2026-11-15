# -*- coding: utf-8 -*-
"""
1 - Préparer le projet (DaVinci Resolve, version gratuite OK)

Crée en un clic :
  - la structure de chutiers standard,
  - les réglages du projet (résolution, images/seconde),
  - les timelines de base.

Ne supprime rien et ne touche pas à ce qui existe déjà : relançable sans risque.
Lancer depuis Resolve : Workspace > Scripts > Taches ingrates > 1_Preparer_le_projet
Le compte rendu s'affiche dans Workspace > Console.
"""

import os

# ============================ RÉGLAGES (à adapter) ============================
CHUTIERS = [
    "01_Video",
    "02_Audio",
    "03_Images",
    "04_Musique",
    "05_Graphismes",
    "06_Timelines",
    "99_A_trier",
]
LARGEUR = 1920
HAUTEUR = 1080
IMAGES_PAR_SECONDE = "25"          # "23.976", "24", "25", "29.97", "30", "50", "60"
TIMELINES = ["Montage_V1"]         # timelines vides créées si absentes
CHUTIER_DES_TIMELINES = "06_Timelines"
# ==============================================================================


def _resolve():
    """Récupère l'objet Resolve (injecté par Resolve quand on lance le script)."""
    try:
        return resolve  # noqa: F821
    except NameError:
        pass
    try:
        return bmd.scriptapp("Resolve")  # noqa: F821
    except NameError:
        pass
    try:
        import DaVinciResolveScript as dvr
        return dvr.scriptapp("Resolve")
    except ImportError:
        return None


def _noms_timelines(projet):
    return {projet.GetTimelineByIndex(i).GetName()
            for i in range(1, (projet.GetTimelineCount() or 0) + 1)}


def main():
    r = _resolve()
    if not r:
        print("[ERREUR] Impossible de joindre DaVinci Resolve. Lance ce script "
              "depuis le menu Workspace > Scripts de Resolve.")
        return False
    projet = r.GetProjectManager().GetCurrentProject()
    if not projet:
        print("[ERREUR] Aucun projet ouvert.")
        return False
    print("=== Préparation du projet « %s » ===" % projet.GetName())

    # 1) Chutiers
    mp = projet.GetMediaPool()
    racine = mp.GetRootFolder()
    existants = {f.GetName(): f for f in (racine.GetSubFolderList() or [])}
    for nom in CHUTIERS:
        if nom in existants:
            print("  chutier « %s » : déjà présent" % nom)
        else:
            existants[nom] = mp.AddSubFolder(racine, nom)
            print("  chutier « %s » : créé" % nom)

    # 2) Réglages (AVANT les timelines : l'image/s se fige ensuite)
    reglages = {
        "timelineResolutionWidth": str(LARGEUR),
        "timelineResolutionHeight": str(HAUTEUR),
        "timelineFrameRate": IMAGES_PAR_SECONDE,
    }
    for cle, valeur in reglages.items():
        if str(projet.GetSetting(cle)) == valeur:
            print("  réglage %s = %s : déjà bon" % (cle, valeur))
        elif projet.SetSetting(cle, valeur):
            print("  réglage %s = %s : appliqué" % (cle, valeur))
        else:
            print("  [ATTENTION] réglage %s = %s refusé par Resolve (l'image/s ne "
                  "peut plus changer si une timeline existe déjà)." % (cle, valeur))

    # 3) Timelines
    deja = _noms_timelines(projet)
    cible = existants.get(CHUTIER_DES_TIMELINES)
    if cible:
        mp.SetCurrentFolder(cible)
    for nom in TIMELINES:
        if nom in deja:
            print("  timeline « %s » : déjà présente" % nom)
        elif mp.CreateEmptyTimeline(nom):
            print("  timeline « %s » : créée" % nom)
        else:
            print("  [ATTENTION] timeline « %s » : création refusée" % nom)
    mp.SetCurrentFolder(racine)
    print("=== Terminé ===")
    return True


if not os.environ.get("TACHES_RESOLVE_TEST"):
    main()
