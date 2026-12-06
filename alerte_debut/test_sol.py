import numpy as np
import pandas as pd
from django.test import SimpleTestCase

from .sol import (SOLS, candidats, evaluer_sol, fenetre_depuis_taux, fin_de_saison,
                  simuler_stock, taux_reussite)


def serie(valeurs, debut='2026-05-01'):
    idx = pd.date_range(debut, periods=len(valeurs), freq='D')
    return pd.Series(valeurs, index=idx, dtype='float64')


class TestStock(SimpleTestCase):
    def test_le_stock_reste_entre_zero_et_taw(self):
        p = serie([0, 80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        s = simuler_stock(p, taw=13.5, perte=2.0)
        self.assertTrue((s >= 0).all())
        self.assertTrue((s <= 13.5).all())

    def test_bilan_exact_sans_depassement(self):
        s = simuler_stock(serie([10, 0, 0]), taw=50, perte=2.0)
        self.assertEqual(list(s.round(6)), [8.0, 6.0, 4.0])

    def test_le_ruissellement_reduit_le_stock(self):
        sans = simuler_stock(serie([10]), taw=50, perte=2.0, ruissellement=0.0)
        avec = simuler_stock(serie([10]), taw=50, perte=2.0, ruissellement=0.3)
        self.assertLess(avec.iloc[0], sans.iloc[0])


class TestFauxDepart(SimpleTestCase):
    def sequence(self, pause):
        # 25 mm sur 3 jours, puis une pause sèche, puis une pluie de 20 mm
        return serie([0] * 5 + [10, 10, 5] + [0] * pause + [20] + [0] * 3)

    def test_meme_pluie_sol_sableux_faux_depart_sol_fin_vrai_depart(self):
        p = self.sequence(8)
        sable = evaluer_sol(p, 'sableux')
        fin = evaluer_sol(p, 'fin')
        self.assertEqual(sable['faux_departs'], ['2026-05-07'])
        self.assertEqual(fin['faux_departs'], [])
        self.assertEqual(fin['debut'], '2026-05-08')

    def test_pause_longue_faux_depart_sur_les_deux_sols(self):
        p = self.sequence(14)
        self.assertEqual(evaluer_sol(p, 'sableux')['faux_departs'], ['2026-05-07'])
        self.assertEqual(evaluer_sol(p, 'fin')['faux_departs'], ['2026-05-08'])

    def test_pluie_trop_faible_aucun_depart(self):
        r = evaluer_sol(serie([0] * 5 + [4, 4, 4] + [0] * 10), 'sableux')
        self.assertEqual(r['etat'], 'attente')
        self.assertEqual(r['faux_departs'], [])

    def test_une_pluie_peut_etre_insuffisante_pour_germer_sur_sol_fin(self):
        p = serie([0] * 5 + [5, 5, 5] + [0] * 20)
        self.assertEqual(len(candidats(p, 15, 3)), 1)
        self.assertEqual(evaluer_sol(p, 'fin')['etat'], 'attente')

    def test_plage_de_reserve_utile(self):
        for sol in SOLS.values():
            ru = sol['ru_mm_par_m']
            self.assertLessEqual(ru['min'], ru['central'])
            self.assertLessEqual(ru['central'], ru['max'])


class TestFinDeSaison(SimpleTestCase):
    def annee(self, derniere_pluie):
        """Pluie tous les 3 jours jusqu'à derniere_pluie (jour de l'année), puis plus rien."""
        idx = pd.date_range('2026-05-01', '2026-12-31', freq='D')
        p = pd.Series(0.0, index=idx)
        for d in pd.date_range('2026-06-15', derniere_pluie, freq='3D'):
            p[d] = 12.0
        return p

    def test_fin_apres_le_15_septembre(self):
        p = self.annee('2026-10-04')
        fin = fin_de_saison(p, 2026)
        self.assertEqual(fin.date().isoformat(), '2026-10-04')

    def test_fin_avant_le_15_septembre(self):
        p = self.annee('2026-09-02')          # la dernière pluie tombe le 1er septembre
        fin = fin_de_saison(p, 2026)
        self.assertEqual(fin.date().isoformat(), '2026-09-01')

    def test_pas_de_pluie_du_tout(self):
        idx = pd.date_range('2026-05-01', '2026-12-31', freq='D')
        self.assertIsNone(fin_de_saison(pd.Series(0.0, index=idx), 2026))


class TestTauxReussite(SimpleTestCase):
    def test_semis_trop_tard_echoue_semis_au_bon_moment_reussit(self):
        # Pluie régulière (12 mm tous les 3 jours) du 15 juin au 30 septembre
        idx = pd.date_range('2026-05-01', '2026-12-31', freq='D')
        p = pd.Series(0.0, index=idx)
        for d in pd.date_range('2026-06-15', '2026-09-30', freq='3D'):
            p[d] = 12.0
        fins = {2026: fin_de_saison(p, 2026)}
        taux, n = taux_reussite(p, fins, 'fin', 'central', cycles=(90,))
        self.assertEqual(n, 1)
        self.assertEqual(taux.loc['06-25', 90], 1.0)       # sol humide, cycle fini le 23 sept.
        self.assertEqual(taux.loc['07-15', 90], 0.0)       # cycle de 90 j fini le 13 oct. : trop tard
        self.assertEqual(taux.loc['06-01', 90], 0.0)       # sol sec, pas de germination

    def test_annee_sans_fin_de_saison_ignoree(self):
        idx = pd.date_range('2026-05-01', '2026-12-31', freq='D')
        taux, n = taux_reussite(pd.Series(0.0, index=idx), {2026: None}, 'fin')
        self.assertEqual(n, 0)

    def test_fenetre_depuis_taux(self):
        s = pd.Series([0.1, 0.9, 0.95, 0.85, 0.2], index=['06-01', '06-02', '06-03', '06-04', '06-05'])
        f = fenetre_depuis_taux(s, 0.8)
        self.assertEqual((f['ouverture'], f['fermeture'], f['meilleur_jour']),
                         ('06-02', '06-04', '06-03'))


class TestEt0Manquante(SimpleTestCase):
    def test_et0_manquante_leve_une_erreur_au_lieu_d_etre_comblee(self):
        p = serie([0, 10, 0, 0, 0])
        et0 = serie([np.nan, np.nan, 5.0, 5.0, 5.0])
        with self.assertRaises(ValueError) as e:
            evaluer_sol(p, 'sableux', et0_serie=et0)
        self.assertIn('2026-05-01', str(e.exception))

    def test_et0_complete_est_acceptee(self):
        p = serie([0, 10, 0, 0, 0])
        et0 = serie([5.0] * 5)
        self.assertEqual(evaluer_sol(p, 'sableux', et0_serie=et0)['etat'], 'attente')

    def test_perte_en_serie_incomplete_refusee_par_simuler_stock(self):
        with self.assertRaises(ValueError):
            simuler_stock(serie([0, 0, 0]), taw=10, perte=serie([1.0, 1.0], ))
