import { useEffect, useSyncExternalStore } from 'react'
import { getDonnee, getFonction } from '../api.js'
import { FONCTIONS } from './catalogue.js'

// Magasin partagé : une même donnée, pour une même position, n'est demandée qu'une seule fois,
// quel que soit le nombre d'écrans qui l'utilisent. Rien n'est demandé tant qu'aucun écran n'en a besoin.
const magasin = new Map()
const abonnes = new Set()
const prevenir = () => abonnes.forEach((f) => f())
const abonner = (f) => {
  abonnes.add(f)
  return () => abonnes.delete(f)
}

const cle = (genre, nom, p) => `${genre}:${nom}:${p.lat.toFixed(2)},${p.lon.toFixed(2)}`

function charger(genre, nom, p) {
  const c = cle(genre, nom, p)
  if (magasin.has(c)) return
  magasin.set(c, { etat: 'chargement' })
  prevenir()
  const appel = genre === 'fonction' ? getFonction : getDonnee
  appel(nom, p.lat, p.lon)
    .then((valeur) => magasin.set(c, { etat: 'ok', valeur }))
    .catch((e) => magasin.set(c, { etat: 'erreur', erreur: e.message }))
    .finally(prevenir)
}

// genre : 'donnee' (meteo, pluviometrie, sol, nasa) ou 'fonction' (semis)
export function useAppel(genre, nom, position) {
  const c = position ? cle(genre, nom, position) : null
  const entree = useSyncExternalStore(abonner, () => (c ? magasin.get(c) : undefined))
  useEffect(() => {
    if (position && !entree) charger(genre, nom, position)
  }, [genre, nom, position, entree])

  return {
    valeur: entree?.etat === 'ok' ? entree.valeur : undefined,
    erreur: entree?.etat === 'erreur' ? entree.erreur : '',
    chargement: !!position && (!entree || entree.etat === 'chargement'),
    recharger: () => {
      if (c) {
        magasin.delete(c)
        prevenir()
      }
    },
  }
}

// Une fonction appelle elle-même ses données, d'après sa déclaration dans le catalogue.
// Chaque composant utilise toujours le même nom de fonction : le nombre d'appels reste fixe.
export function useBesoins(nom, position) {
  const besoin = FONCTIONS[nom]
  const donnees = {}
  const fonctions = {}
  let chargement = false
  for (const d of besoin.donnees) {
    const r = useAppel('donnee', d, position) // eslint-disable-line react-hooks/rules-of-hooks
    donnees[d] = r.valeur
    chargement ||= r.chargement
  }
  for (const f of besoin.fonctions) {
    const r = useAppel('fonction', f, position) // eslint-disable-line react-hooks/rules-of-hooks
    fonctions[f] = r.valeur
    chargement ||= r.chargement
  }
  return { donnees, fonctions, chargement }
}