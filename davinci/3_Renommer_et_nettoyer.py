# -*- coding: utf-8 -*-
"""
3 - Renommer et nettoyer (DaVinci Resolve, version gratuite OK)

  1. Renomme les clips en série dans Resolve : MonProjet_VID_001, _AUD_001, _IMG_001...
     (seulement les clips qui portent encore le nom du fichier : tes noms
     faits à la main ne sont jamais écrasés). Les fichiers sur le disque
     ne sont PAS renommés.
  2. Repère les médias HORS LIGNE (fichier introuvable) -> couleur Orange.
  3. Repère les clips jamais utilisés dans une timeline -> couleur Beige
     (et, en option, les déplace dans un chutier « _Non_utilises »).

Rien n'est supprimé. Compte rendu dans Workspace > Console.
"""

import os
import re

# ============================ RÉGLAGES (à adapter) ============================
RENOMMER = True
PREFIXE = ""                   # vide = nom du projet
COULEUR_HORS_LIGNE = "Orange"
COULEUR_NON_UTILISE = "Beige"
DEPLACER_NON_UTILISES = False  # True = ranger les inutilisés dans « _Non_utilises »
CHUTIER_NON_UTILISES = "_Non_utilises"
EXTENSIONS = {
    "VID": {".mp4", ".mov", ".mxf", ".avi", ".mkv", ".m4v", ".mts", ".m2ts",
            ".braw", ".r3d", ".webm", ".3gp"},
    "AUD": {".wav", ".mp3", ".aac", ".m4a", ".aif", ".aiff", ".flac", ".ogg"},
    "IMG": {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".dng", ".exr",
            ".psd", ".gif"},
}
# ==============================================================================


def _resolve():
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


def _tous_les_chutiers(chutier):
    yield chutier
    for sous in chutier.GetSubFolderList() or []:
        for c in _tous_les_chutiers(sous):
            yield c


def _chutier(mp, parent, nom):
    for sous in parent.GetSubFolderList() or []:
        if sous.GetName() == nom:
            return sous
    return mp.AddSubFolder(parent, nom)


def _nettoyer(nom):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", nom).strip("_") or "Projet"


def _type(chemin):
    ext = os.path.splitext(chemin)[1].lower()
    for code, exts in EXTENSIONS.items():
        if ext in exts:
            return code
    return None


def ids_utilises(projet):
    """Identifiants des clips présents dans au moins une timeline."""
    ids = set()
    for i in range(1, (projet.GetTimelineCount() or 0) + 1):
        tl = projet.GetTimelineByIndex(i)
        for genre in ("video", "audio"):
            for piste in range(1, (tl.GetTrackCount(genre) or 0) + 1):
                for item in tl.GetItemListInTrack(genre, piste) or []:
                    mpi = item.GetMediaPoolItem()
                    if mpi:
                        ids.add(mpi.GetMediaId())
    return ids


def main():
    r = _resolve()
    if not r:
        print("[ERREUR] Impossible de joindre DaVinci Resolve.")
        return False
    projet = r.GetProjectManager().GetCurrentProject()
    if not projet:
        print("[ERREUR] Aucun projet ouvert.")
        return False
    mp = projet.GetMediaPool()
    racine = mp.GetRootFolder()
    prefixe = _nettoyer(PREFIXE or projet.GetName())

    clips = []
    for ch in _tous_les_chutiers(racine):
        for clip in ch.GetClipList() or []:
            chemin = clip.GetClipProperty("File Path")
            if chemin:  # ignore timelines, générateurs, compound clips
                clips.append((chemin, clip))
    clips.sort(key=lambda c: c[0].lower())
    print("=== Nettoyage du projet « %s » : %d clip(s) ===" % (projet.GetName(), len(clips)))

    # 1) Renommage en série, sans collision avec un passage précédent
    renommes = 0
    if RENOMMER:
        motif = re.compile(r"^%s_(VID|AUD|IMG)_(\d+)$" % re.escape(prefixe))
        compteurs = {"VID": 0, "AUD": 0, "IMG": 0}
        for _, clip in clips:
            m = motif.match(clip.GetName() or "")
            if m:
                compteurs[m.group(1)] = max(compteurs[m.group(1)], int(m.group(2)))
        for chemin, clip in clips:
            code = _type(chemin)
            if not code or clip.GetName() != os.path.basename(chemin):
                continue
            compteurs[code] += 1
            nouveau = "%s_%s_%03d" % (prefixe, code, compteurs[code])
            if clip.SetClipProperty("Clip Name", nouveau):
                renommes += 1
        print("  %d clip(s) renommé(s)" % renommes)

    # 2) Hors ligne
    hors_ligne = [(c, cl) for c, cl in clips if not os.path.exists(c)]
    for chemin, clip in hors_ligne:
        clip.SetClipColor(COULEUR_HORS_LIGNE)
    print("  %d média(s) hors ligne (couleur %s)" % (len(hors_ligne), COULEUR_HORS_LIGNE))
    for chemin, clip in hors_ligne:
        print("     - %s  ->  %s" % (clip.GetName(), chemin))

    # 3) Non utilisés
    utilises = ids_utilises(projet)
    non_utilises = [cl for _, cl in clips if cl.GetMediaId() not in utilises]
    ids_hors_ligne = {cl.GetMediaId() for _, cl in hors_ligne}
    for clip in non_utilises:
        if clip.GetMediaId() not in ids_hors_ligne:  # l'orange « hors ligne » prime
            clip.SetClipColor(COULEUR_NON_UTILISE)
    print("  %d clip(s) jamais utilisé(s) dans une timeline (couleur %s)"
          % (len(non_utilises), COULEUR_NON_UTILISE))
    if DEPLACER_NON_UTILISES and non_utilises:
        cible = _chutier(mp, racine, CHUTIER_NON_UTILISES)
        if mp.MoveClips(non_utilises, cible):
            print("     déplacés dans « %s »" % CHUTIER_NON_UTILISES)
    print("=== Terminé ===")
    return True


if not os.environ.get("TACHES_RESOLVE_TEST"):
    main()
