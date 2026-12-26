import { useEffect, useSyncExternalStore } from 'react'
import { getDonnee, getFonction, getPauses, getRecolte } from '../api.js'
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

// Pour une campagne, la clé contient l'identifiant et ce qui la définit (semis, variété) : modifier la campagne
// donne un autre appel.
const cle = (genre, nom, p, params) =>
  `${genre}:${nom}:${p.lat.toFixed(2)},${p.lon.toFixed(2)}` + (nom === 'sol' && p.parcelleId ? `:p${p.parcelleId}` : '') + (params ? `:${params.cle}` : '')

function demander(genre, nom, p, params) {
  if (genre === 'campagne') return nom === 'pauses' ? getPauses(params.campagne) : getRecolte(params.campagne)
  return genre === 'fonction' ? getFonction(nom, p.lat, p.lon, params?.cycle) : getDonnee(nom, p.lat, p.lon, nom === 'sol' ? p.parcelleId : undefined)
}

function charger(genre, nom, p, params) {
  const c = cle(genre, nom, p, params)
  if (magasin.has(c)) return
  magasin.set(c, { etat: 'chargement' })
  prevenir()
  demander(genre, nom, p, params)
    .then((valeur) => magasin.set(c, { etat: 'ok', valeur }))
    .catch((e) => magasin.set(c, { etat: 'erreur', erreur: e.message }))
    .finally(prevenir)
}

// genre : 'donnee' (meteo, pluviometrie, sol, nasa), 'fonction' (semis)
// ou 'campagne' (récolte et pauses : dépendent de la campagne ; params = { campagne: id, cle } ;
// sans params, rien n'est demandé)
export function useAppel(genre, nom, position, params) {
  const actif = !!position && (genre !== 'campagne' || !!params)
  const c = actif ? cle(genre, nom, position, params) : null
  const entree = useSyncExternalStore(abonner, () => (c ? magasin.get(c) : undefined))
  useEffect(() => {
    if (actif && !entree) charger(genre, nom, position, params)
    // params est un nouvel objet à chaque affichage : seules ses valeurs comptent
  }, [genre, nom, position, actif, params?.campagne, params?.cle, entree]) // eslint-disable-line react-hooks/exhaustive-deps

  return {
    valeur: entree?.etat === 'ok' ? entree.valeur : undefined,
    erreur: entree?.etat === 'erreur' ? entree.erreur : '',
    chargement: actif && (!entree || entree.etat === 'chargement'),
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
// paramsFonction : paramètres facultatifs des fonctions (ex. cycle de la variété pour le conseil de semis)
export function useBesoins(nom, position, paramsFonction) {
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
    const r = useAppel('fonction', f, position, paramsFonction) // eslint-disable-line react-hooks/rules-of-hooks
    fonctions[f] = r.valeur
    chargement ||= r.chargement
  }
  return { donnees, fonctions, chargement }
}