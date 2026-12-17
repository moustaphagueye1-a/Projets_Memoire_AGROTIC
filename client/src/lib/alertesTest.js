// ============================================================================
// ALERTES DE TEST : fichier temporaire, à supprimer quand les tests sont finis.
// Une fois supprimé, l'application retrouve ses vraies alertes (vides si rien à signaler).
//
// Utilisation : connecté et position choisie, ouvrir  http://localhost:5173/?test=<scénario>
//   tout         toutes les alertes à la fois
//   faux_depart  faux départ détecté
//   semis        fenêtre de semis ouverte (à confirmer)
//   confirme     début de saison confirmé
//   pause        pause sèche de 9 jours
//   pluie        pluie de 25 mm hier
//   orage        forte pluie annoncée
//   vide         aucune alerte
// ============================================================================
import { construireAlertes } from './alertes.js'

const iso = (decalageJours) => {
  const d = new Date()
  d.setDate(d.getDate() + decalageJours)
  return d.toISOString().slice(0, 10)
}

// 15 jours de pluie : hierMm tombe hier (l'avant-dernier élément, comme l'attend alertes.js)
const pluies = (hierMm) =>
  Array.from({ length: 15 }, (_, i) => ({ date: iso(i - 14), mm: i === 13 ? hierMm : 0 }))

const SCENARIOS = {
  faux_depart: {
    semis: { ok: true, etat: 'faux_depart', message: 'Faux départ : attendez la prochaine pluie utile.', debut: null },
  },
  semis: {
    semis: { ok: true, etat: 'semis_possible', message: 'Fenêtre de semis ouverte (à confirmer).', debut: iso(-5) },
  },
  confirme: {
    semis: { ok: true, etat: 'saison_confirmee', message: 'Le début de saison est confirmé.', debut: iso(-35) },
  },
  pause: {
    semis: { ok: true, etat: 'attente', message: 'Attendez, la saison n’a pas démarré.', debut: null },
    pluviometrie: { ok: true, pluies: pluies(0), jours_secs: 9 },
  },
  pluie: {
    pluviometrie: { ok: true, pluies: pluies(25), jours_secs: 0 },
  },
  orage: {
    meteo: { ok: true, previsions: [{ date: iso(1), mm: 32, proba: 80 }] },
  },
  vide: {},
}
SCENARIOS.tout = {
  semis: SCENARIOS.faux_depart.semis,
  pluviometrie: { ok: true, pluies: pluies(25), jours_secs: 9 },
  meteo: SCENARIOS.orage.meteo,
}

// Retourne la liste d'alertes du scénario demandé dans l'adresse (?test=...), sinon null.
export function alertesDeTest() {
  const nom = new URLSearchParams(window.location.search).get('test')
  const s = nom && SCENARIOS[nom]
  if (!s) return null
  return construireAlertes(
    { meteo: s.meteo, pluviometrie: s.pluviometrie },
    { semis: s.semis }
  )
}