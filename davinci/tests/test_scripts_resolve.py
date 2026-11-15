# -*- coding: utf-8 -*-
"""
Tests des scripts DaVinci avec un faux Resolve (aucun besoin du logiciel).

Lancer depuis la racine du repo :  python -m unittest discover -s davinci/tests
"""

import importlib.util
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
os.environ["TACHES_RESOLVE_TEST"] = "1"
import faux_resolve as fr  # noqa: E402


def charger(nom_fichier, projet, **reglages):
    chemin = os.path.join(ICI, "..", nom_fichier)
    spec = importlib.util.spec_from_file_location(nom_fichier[:-3].replace("-", "_"), chemin)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.resolve = fr.Resolve(projet)
    for k, v in reglages.items():
        setattr(mod, k, v)
    return mod


def lancer(mod):
    with redirect_stdout(io.StringIO()) as sortie:
        ok = mod.main()
    return ok, sortie.getvalue()


def noms(chutier):
    return [c.GetName() for c in chutier.GetSubFolderList()]


class TestPreparer(unittest.TestCase):
    def test_cree_puis_relance_sans_doublon(self):
        p = fr.Projet()
        mod = charger("1_Preparer_le_projet.py", p)
        lancer(mod)
        self.assertEqual(noms(p.mp.racine), mod.CHUTIERS)
        self.assertEqual(p.reglages["timelineFrameRate"], "25")
        self.assertEqual([t.GetName() for t in p.timelines], ["Montage_V1"])
        tl_chutier = [c for c in p.mp.racine.sous if c.nom == "06_Timelines"][0]
        self.assertEqual(len(tl_chutier.clips), 1)
        ok, txt = lancer(mod)  # 2e passage : rien de neuf
        self.assertTrue(ok)
        self.assertEqual(len(p.mp.racine.sous), len(mod.CHUTIERS))
        self.assertEqual(len(p.timelines), 1)
        self.assertNotIn("ATTENTION", txt)


class TestRanger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        for rel in ["CAM_A/c1.MP4", "CAM_A/c2.mov", "CAM_B/b1.mp4", "son/s1.wav",
                    "photo.JPG", "notes.txt", ".DS_Store"]:
            chemin = os.path.join(d, rel)
            os.makedirs(os.path.dirname(chemin), exist_ok=True)
            open(chemin, "w").close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_par_camera_et_sans_doublon(self):
        p = fr.Projet()
        mod = charger("2_Ranger_les_medias.py", p, DOSSIER_RUSHES=self.tmp.name,
                      SOUS_CHUTIER="camera")
        ok, txt = lancer(mod)
        self.assertTrue(ok)
        video = [c for c in p.mp.racine.sous if c.nom == "01_Video"][0]
        self.assertEqual(sorted(noms(video)), ["CAM_A", "CAM_B"])
        cam_a = [c for c in video.sous if c.nom == "CAM_A"][0]
        self.assertEqual(len(cam_a.clips), 2)
        self.assertIn("5 importé(s)", txt)
        self.assertIn("1 fichier(s) ignoré(s)", txt)
        ok, txt = lancer(mod)
        self.assertIn("0 importé(s), 5 déjà dans le projet", txt)

    def test_par_date(self):
        p = fr.Projet()
        mod = charger("2_Ranger_les_medias.py", p, DOSSIER_RUSHES=self.tmp.name)
        lancer(mod)
        images = [c for c in p.mp.racine.sous if c.nom == "03_Images"][0]
        self.assertEqual(len(images.sous), 1)
        self.assertRegex(images.sous[0].nom, r"^\d{4}-\d{2}-\d{2}$")

    def test_dossier_invalide(self):
        mod = charger("2_Ranger_les_medias.py", fr.Projet(), DOSSIER_RUSHES="/nexiste/pas")
        ok, txt = lancer(mod)
        self.assertFalse(ok)
        self.assertIn("ERREUR", txt)


class TestNettoyer(unittest.TestCase):
    def test_renomme_couleurs_et_non_utilises(self):
        with tempfile.TemporaryDirectory() as d:
            present = os.path.join(d, "a.mp4")
            open(present, "w").close()
            p = fr.Projet("Mariage Julie & Tom")
            c_ok = fr.Clip(present)
            c_absent = fr.Clip(os.path.join(d, "b.wav"))
            c_manuel = fr.Clip(os.path.join(d, "c.mp4"), nom="Plan drone")
            c_manuel.props["File Path"] = present
            p.mp.racine.clips += [c_ok, c_absent, c_manuel, fr.Clip(nom="TL", type_="Timeline")]
            tl = fr.Timeline("Montage")
            tl.pistes["video"][0].append(fr.Item(c_ok))
            tl.pistes["audio"][0].append(fr.Item(None))  # générateur sans clip
            p.timelines.append(tl)
            mod = charger("3_Renommer_et_nettoyer.py", p, DEPLACER_NON_UTILISES=True)
            ok, txt = lancer(mod)
        self.assertTrue(ok)
        self.assertEqual(c_ok.GetName(), "Mariage_Julie_Tom_VID_001")
        self.assertEqual(c_absent.GetName(), "Mariage_Julie_Tom_AUD_001")
        self.assertEqual(c_manuel.GetName(), "Plan drone")  # nom manuel respecté
        self.assertEqual(c_absent.couleur, "Orange")
        self.assertEqual(c_manuel.couleur, "Beige")
        self.assertIsNone(c_ok.couleur)
        bac = [c for c in p.mp.racine.sous if c.nom == "_Non_utilises"][0]
        self.assertIn(c_manuel, bac.clips)
        self.assertNotIn(c_ok, bac.clips)

    def test_numerotation_continue(self):
        with tempfile.TemporaryDirectory() as d:
            p = fr.Projet("P")
            ancien = fr.Clip(os.path.join(d, "x.mp4"), nom="P_VID_007")
            neuf = fr.Clip(os.path.join(d, "y.mp4"))
            p.mp.racine.clips += [ancien, neuf]
            lancer(charger("3_Renommer_et_nettoyer.py", p))
        self.assertEqual(neuf.GetName(), "P_VID_008")


class TestRendus(unittest.TestCase):
    def test_file_de_rendu(self):
        with tempfile.TemporaryDirectory() as d:
            p = fr.Projet("Clip Pub")
            for n in ["Montage V1", "Teaser_FINAL", "Pub_FINAL"]:
                p.timelines.append(fr.Timeline(n))
            p.courante = p.timelines[0]
            mod = charger("4_Rendus_en_lot.py", p, DOSSIER_SORTIE=d, FILTRE="_FINAL")
            ok, txt = lancer(mod)
        self.assertTrue(ok)
        self.assertEqual([j[0] for j in p.jobs], ["Teaser_FINAL", "Pub_FINAL"])
        self.assertTrue(p.jobs[0][1]["CustomName"].startswith("Clip_Pub_Teaser_FINAL_"))
        self.assertEqual(p.jobs[0][1]["TargetDir"], d)
        self.assertEqual(p.rendus, ["job1", "job2"])
        self.assertIs(p.courante, p.timelines[0])  # timeline d'origine restaurée

    def test_preset_inconnu(self):
        p = fr.Projet()
        p.timelines.append(fr.Timeline("A"))
        ok, txt = lancer(charger("4_Rendus_en_lot.py", p, PRESET="Inexistant"))
        self.assertFalse(ok)
        self.assertIn("H.264 Master", txt)
        self.assertEqual(p.jobs, [])


if __name__ == "__main__":
    unittest.main()
