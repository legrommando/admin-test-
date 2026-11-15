# -*- coding: utf-8 -*-
"""
4 - Rendus en lot (DaVinci Resolve, version gratuite OK)

Ajoute toutes les timelines du projet (ou celles dont le nom contient FILTRE)
à la file de rendu avec ton preset, avec un nom de fichier propre :
    MonProjet_Montage_V1_2026-11-15.mp4
puis lance le rendu.

Lancer depuis Resolve : Workspace > Scripts > Taches ingrates > 4_Rendus_en_lot
Le preset doit exister : page Deliver > Render Settings > « ... » > Save as New Preset.
"""

import datetime
import os
import re

# ============================ RÉGLAGES (à adapter) ============================
PRESET = "YouTube - 1080p"   # nom exact du preset (si absent : la liste s'affiche)
DOSSIER_SORTIE = ""          # vide = une fenêtre te le demande
FILTRE = ""                  # ex. "_FINAL" : seulement les timelines qui contiennent ça
LANCER_LE_RENDU = True       # False = remplir la file sans lancer
VIDER_LA_FILE_AVANT = False  # True = supprime les anciens jobs de la file avant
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


def _nettoyer(nom):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", nom).strip("_")


def choisir_dossier(r):
    if DOSSIER_SORTIE:
        return DOSSIER_SORTIE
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
        d = filedialog.askdirectory(title="Dossier où enregistrer les rendus")
        racine_tk.destroy()
        return d or None
    except Exception:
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

    presets = projet.GetRenderPresetList() or []
    if PRESET not in presets:
        print("[ERREUR] Preset « %s » introuvable. Presets disponibles :" % PRESET)
        for p in presets:
            print("   - %s" % p)
        return False
    sortie = choisir_dossier(r)
    if not sortie or not os.path.isdir(sortie):
        print("[ERREUR] Aucun dossier de sortie valide (%r)." % sortie)
        return False

    if VIDER_LA_FILE_AVANT:
        projet.DeleteAllRenderJobs()

    timelines = [projet.GetTimelineByIndex(i)
                 for i in range(1, (projet.GetTimelineCount() or 0) + 1)]
    timelines = [t for t in timelines if FILTRE in t.GetName()]
    if not timelines:
        print("[ERREUR] Aucune timeline à rendre (filtre : %r)." % FILTRE)
        return False

    courante = projet.GetCurrentTimeline()
    jour = datetime.date.today().isoformat()
    projet_nom = _nettoyer(projet.GetName())
    jobs = []
    print("=== Rendus en lot : %d timeline(s), preset « %s » ===" % (len(timelines), PRESET))
    for tl in timelines:
        projet.SetCurrentTimeline(tl)
        projet.LoadRenderPreset(PRESET)  # le preset écrase les réglages : on le charge d'abord
        nom = "%s_%s_%s" % (projet_nom, _nettoyer(tl.GetName()), jour)
        projet.SetRenderSettings({"SelectAllFrames": True, "TargetDir": sortie,
                                  "CustomName": nom})
        job = projet.AddRenderJob()
        if job:
            jobs.append(job)
            print("  + %s" % nom)
        else:
            print("  [ATTENTION] « %s » refusée par Resolve (réglages du preset "
                  "incompatibles avec la version gratuite ?)" % tl.GetName())
    if courante:
        projet.SetCurrentTimeline(courante)

    if jobs and LANCER_LE_RENDU:
        projet.StartRendering(jobs)
        print("Rendu lancé (%d job(s)) -> %s. Suivi dans la page Deliver." % (len(jobs), sortie))
    elif jobs:
        print("%d job(s) ajouté(s) à la file, non lancés (LANCER_LE_RENDU = False)." % len(jobs))
    print("=== Terminé ===")
    return bool(jobs)


if not os.environ.get("TACHES_RESOLVE_TEST"):
    main()
