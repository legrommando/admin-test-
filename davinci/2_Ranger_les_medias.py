# -*- coding: utf-8 -*-
"""
2 - Ranger les médias (DaVinci Resolve, version gratuite OK)

Tu choisis un dossier de rushes : le script importe tout (sous-dossiers compris)
et range chaque fichier dans le bon chutier :
    vidéo -> 01_Video, audio -> 02_Audio, images -> 03_Images
avec un sous-chutier par date de tournage ou par caméra (au choix).

Les fichiers déjà présents dans le projet ne sont pas réimportés (pas de doublons).
Les fichiers sur le disque ne sont NI déplacés NI modifiés.
Lancer depuis Resolve : Workspace > Scripts > Taches ingrates > 2_Ranger_les_medias
"""

import datetime
import os

# ============================ RÉGLAGES (à adapter) ============================
# Laisse vide pour qu'une fenêtre te demande le dossier à chaque fois.
DOSSIER_RUSHES = ""
# "date"   -> sous-chutier par jour (ex. 2026-11-15), d'après la date du fichier
# "camera" -> sous-chutier par sous-dossier de premier niveau (ex. CAM_A, CARTE_02)
# "aucun"  -> pas de sous-chutier
SOUS_CHUTIER = "date"
CHUTIERS = {"video": "01_Video", "audio": "02_Audio", "image": "03_Images"}
EXTENSIONS = {
    "video": {".mp4", ".mov", ".mxf", ".avi", ".mkv", ".m4v", ".mts", ".m2ts",
              ".braw", ".r3d", ".webm", ".3gp"},
    "audio": {".wav", ".mp3", ".aac", ".m4a", ".aif", ".aiff", ".flac", ".ogg"},
    "image": {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".dng", ".exr",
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


def _norm(chemin):
    return os.path.normcase(os.path.normpath(chemin))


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


def choisir_dossier(r):
    if DOSSIER_RUSHES:
        return DOSSIER_RUSHES
    try:
        d = r.Fusion().RequestDir()
        if d:
            return d
    except Exception:
        pass
    try:
        import tkinter
        from tkinter import filedialog
        racine_tk = tkinter.Tk()
        racine_tk.withdraw()
        d = filedialog.askdirectory(title="Dossier de rushes à importer")
        racine_tk.destroy()
        return d or None
    except Exception:
        return None


def categorie(chemin):
    ext = os.path.splitext(chemin)[1].lower()
    for cat, exts in EXTENSIONS.items():
        if ext in exts:
            return cat
    return None


def cle_sous_chutier(chemin, dossier):
    if SOUS_CHUTIER == "date":
        return datetime.date.fromtimestamp(os.path.getmtime(chemin)).isoformat()
    if SOUS_CHUTIER == "camera":
        relatif = os.path.relpath(os.path.dirname(chemin), dossier)
        premier = relatif.replace("\\", "/").split("/")[0]
        return "Racine" if premier in (".", "") else premier
    return None


def main():
    r = _resolve()
    if not r:
        print("[ERREUR] Impossible de joindre DaVinci Resolve.")
        return False
    projet = r.GetProjectManager().GetCurrentProject()
    if not projet:
        print("[ERREUR] Aucun projet ouvert.")
        return False
    dossier = choisir_dossier(r)
    if not dossier or not os.path.isdir(dossier):
        print("[ERREUR] Aucun dossier valide choisi (%r). Renseigne DOSSIER_RUSHES "
              "en haut du script si la fenêtre de choix ne s'ouvre pas." % dossier)
        return False

    mp = projet.GetMediaPool()
    racine = mp.GetRootFolder()
    deja = set()
    for ch in _tous_les_chutiers(racine):
        for clip in ch.GetClipList() or []:
            p = clip.GetClipProperty("File Path")
            if p:
                deja.add(_norm(p))

    groupes, ignores, doublons = {}, 0, 0
    for base, _, fichiers in os.walk(dossier):
        for nom in sorted(fichiers):
            if nom.startswith("."):
                continue
            chemin = os.path.join(base, nom)
            cat = categorie(chemin)
            if not cat:
                ignores += 1
                continue
            if _norm(chemin) in deja:
                doublons += 1
                continue
            cle = (cat, cle_sous_chutier(chemin, dossier))
            groupes.setdefault(cle, []).append(chemin)

    print("=== Rangement de « %s » ===" % dossier)
    total = 0
    for (cat, sous), chemins in sorted(groupes.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        cible = _chutier(mp, racine, CHUTIERS[cat])
        if sous:
            cible = _chutier(mp, cible, sous)
        mp.SetCurrentFolder(cible)
        importes = mp.ImportMedia(chemins) or []
        total += len(importes)
        chemin_affiche = CHUTIERS[cat] + ("/" + sous if sous else "")
        print("  %-30s %3d importé(s)" % (chemin_affiche, len(importes)))
        if len(importes) < len(chemins):
            print("    [ATTENTION] %d fichier(s) refusé(s) par Resolve (format non "
                  "supporté par la version gratuite ?)" % (len(chemins) - len(importes)))
    mp.SetCurrentFolder(racine)
    print("Total : %d importé(s), %d déjà dans le projet, %d fichier(s) ignoré(s) "
          "(pas des médias)." % (total, doublons, ignores))
    print("=== Terminé ===")
    return True


if not os.environ.get("TACHES_RESOLVE_TEST"):
    main()
