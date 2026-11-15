# -*- coding: utf-8 -*-
"""Imitation minimale de l'API de script de DaVinci Resolve, pour les tests."""

import itertools
import os

_ids = itertools.count(1)


class Clip:
    def __init__(self, chemin=None, nom=None, type_="Video"):
        self.props = {"File Path": chemin or "", "Clip Name": nom or os.path.basename(chemin or ""),
                      "Type": type_}
        self.couleur = None
        self.id = "id%d" % next(_ids)

    def GetName(self):
        return self.props["Clip Name"]

    def GetClipProperty(self, cle):
        return self.props.get(cle, "")

    def SetClipProperty(self, cle, valeur):
        self.props[cle] = valeur
        return True

    def SetClipColor(self, c):
        self.couleur = c
        return True

    def GetMediaId(self):
        return self.id


class Chutier:
    def __init__(self, nom):
        self.nom, self.sous, self.clips = nom, [], []

    def GetName(self):
        return self.nom

    def GetSubFolderList(self):
        return list(self.sous)

    def GetClipList(self):
        return list(self.clips)


class Item:
    def __init__(self, clip):
        self.clip = clip

    def GetMediaPoolItem(self):
        return self.clip


class Timeline:
    def __init__(self, nom):
        self.nom, self.pistes = nom, {"video": [[]], "audio": [[]]}

    def GetName(self):
        return self.nom

    def GetTrackCount(self, genre):
        return len(self.pistes[genre])

    def GetItemListInTrack(self, genre, i):
        return self.pistes[genre][i - 1]


class MediaPool:
    def __init__(self, projet):
        self.projet, self.racine = projet, Chutier("Master")
        self.courant = self.racine

    def GetRootFolder(self):
        return self.racine

    def AddSubFolder(self, parent, nom):
        c = Chutier(nom)
        parent.sous.append(c)
        return c

    def SetCurrentFolder(self, c):
        self.courant = c
        return True

    def ImportMedia(self, chemins):
        nouveaux = [Clip(p) for p in chemins]
        self.courant.clips.extend(nouveaux)
        return nouveaux

    def CreateEmptyTimeline(self, nom):
        tl = Timeline(nom)
        self.projet.timelines.append(tl)
        self.courant.clips.append(Clip(nom=nom, type_="Timeline"))
        return tl

    def MoveClips(self, clips, cible):
        for ch in _tous(self.racine):
            ch.clips = [c for c in ch.clips if c not in clips]
        cible.clips.extend(clips)
        return True


def _tous(c):
    yield c
    for s in c.sous:
        yield from _tous(s)


class Projet:
    def __init__(self, nom="Mon Projet"):
        self.nom, self.timelines, self.reglages = nom, [], {}
        self.mp = MediaPool(self)
        self.presets = ["YouTube - 1080p", "H.264 Master"]
        self.jobs, self.rendus, self.courante = [], None, None
        self.reglages_rendu = {}

    def GetName(self):
        return self.nom

    def GetMediaPool(self):
        return self.mp

    def GetSetting(self, cle):
        return self.reglages.get(cle, "")

    def SetSetting(self, cle, v):
        if cle == "timelineFrameRate" and self.timelines:
            return False
        self.reglages[cle] = v
        return True

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, i):
        return self.timelines[i - 1]

    def GetCurrentTimeline(self):
        return self.courante

    def SetCurrentTimeline(self, tl):
        self.courante = tl
        return True

    def GetRenderPresetList(self):
        return self.presets

    def LoadRenderPreset(self, p):
        self.reglages_rendu = {}
        return p in self.presets

    def SetRenderSettings(self, d):
        self.reglages_rendu.update(d)
        return True

    def AddRenderJob(self):
        self.jobs.append((self.courante.GetName(), dict(self.reglages_rendu)))
        return "job%d" % len(self.jobs)

    def DeleteAllRenderJobs(self):
        self.jobs = []
        return True

    def StartRendering(self, jobs):
        self.rendus = list(jobs)
        return True


class Fusion:
    def RequestDir(self):
        return None


class Resolve:
    def __init__(self, projet):
        self.projet = projet

    def GetProjectManager(self):
        return self

    def GetCurrentProject(self):
        return self.projet

    def Fusion(self):
        return Fusion()
