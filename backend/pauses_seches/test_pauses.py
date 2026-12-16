from datetime import date, timedelta

from django.test import SimpleTestCase

from . import pauses

SEMIS = date(2026, 7, 1)


def serie(valeur, fin=SEMIS + timedelta(days=90), pluies=None):
    jours = [date(2026, 5, 1) + timedelta(days=i) for i in range((fin - date(2026, 5, 1)).days + 1)]
    s = {d: valeur for d in jours}
    s.update(pluies or {})
    return s


def lancer(pluie, cycle=90, ru=88.0, cn=68):
    return pauses.bilan(pluie, serie(5.0, max(pluie)), SEMIS, cycle, ru, cn)


class TestParametres(SimpleTestCase):
    def test_fins_de_stade(self):
        self.assertEqual(pauses.fins_stades(90), [17, 42, 73, 90])
        self.assertEqual(pauses.fins_stades(105), [20, 48, 85, 105])
        self.assertEqual(pauses.fins_stades(130), [25, 60, 105, 130])

    def test_kc_et_racines(self):
        self.assertEqual(pauses.kc_du_jour(-10, 90), 0.4)
        self.assertEqual(pauses.kc_du_jour(50, 90), 1.15)
        self.assertAlmostEqual(pauses.kc_du_jour(90, 90), 0.6)
        self.assertEqual(pauses.profondeur_racines(0, 90), 0.2)
        self.assertEqual(pauses.profondeur_racines(42, 90), 1.0)
        self.assertEqual(pauses.profondeur_racines(85, 90), 1.0)  # ne remonte pas en fin de cycle

    def test_ruissellement(self):
        self.assertEqual(pauses.ruissellement(15, 68), 0.0)
        self.assertAlmostEqual(pauses.ruissellement(40, 68), 1.9, places=1)
        self.assertAlmostEqual(pauses.ruissellement(80, 68), 17.9, places=1)


class TestBilan(SimpleTestCase):
    def test_eau_conservee(self):
        pluie = serie(0.0, pluies={date(2026, 5, 1) + timedelta(days=i): 70.0 for i in range(50, 130, 4)})
        jours = lancer(pluie)
        entree = sum(x.pluie for x in jours)
        sortie = sum(x.ruissellement + x.eta + x.drainage for x in jours)
        self.assertAlmostEqual(entree, sortie + jours[-1].reserve + jours[-1].sous_racines, places=6)

    def test_sans_pluie_stress_total(self):
        jours = lancer(serie(0.0))
        self.assertTrue(all(x.ks == 0 and x.eta == 0 for x in jours))

    def test_pluie_suffisante_pas_de_stress(self):
        jours = lancer(serie(8.0))
        self.assertTrue(all(x.ks == 1 for x in jours if x.jas >= 0))

    def test_jour_manquant_refuse(self):
        pluie = serie(1.0)
        del pluie[date(2026, 6, 3)]
        with self.assertRaises(ValueError):
            pauses.bilan(pluie, serie(5.0), SEMIS, 90, 88.0, 68)


class TestAlerte(SimpleTestCase):
    def evaluer(self, pluie, aujourdhui, cycle=90):
        return pauses.evaluer_alerte(lancer(pluie, cycle), aujourdhui, SEMIS, cycle)

    def pluies_jusqu_a(self, dernier):
        return serie(0.0, pluies={date(2026, 5, 1) + timedelta(days=i): 8.0
                                  for i in range((dernier - date(2026, 5, 1)).days + 1)})

    def test_aucune_attention_alerte(self):
        arret = SEMIS + timedelta(days=45)
        pluie = self.pluies_jusqu_a(arret)
        jours = lancer(pluie)
        premier = next(x.date for x in jours if x.jas >= 0 and x.ks < 1)
        self.assertEqual(self.evaluer(pluie, premier - timedelta(days=6))["etat"], "aucune")
        r = self.evaluer(pluie, premier - timedelta(days=3))
        self.assertEqual(r["etat"], "attention")
        self.assertEqual(r["date_stress"], premier.isoformat())
        r = self.evaluer(pluie, premier)
        self.assertEqual(r["etat"], "alerte")
        self.assertTrue(r["periode_sensible"])

    def test_cycle_termine(self):
        fin = SEMIS + timedelta(days=90)
        r = self.evaluer(self.pluies_jusqu_a(fin), fin + timedelta(days=1))
        self.assertEqual((r["etat"], r["jours_stress"]), ("cycle_termine", 0))
