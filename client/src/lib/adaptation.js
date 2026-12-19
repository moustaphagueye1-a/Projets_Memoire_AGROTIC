import { useCallback, useEffect, useState } from 'react'
import { getVarietesAdaptees } from '../api.js'

// Variétés (arachide ou mil) classées pour la zone d'une parcelle (calcul fait par Django, voir exploitation/adaptation.py).
// Un classement ne change que si la parcelle change de place : on le garde en mémoire.
const memoire = new Map()
export const oublierAdaptation = () => memoire.clear()

// La variété est-elle citée au catalogue officiel pour la région de la parcelle ? Pas de note, pas de seuil.
export const ZONES = {
  citee: { texte: 'Citée pour votre zone', classe: 'bg-primary-container text-on-primary-container' },
  non_precisee: { texte: 'Zone non précisée', classe: 'bg-surface-container text-on-surface-variant' },
  non_citee: { texte: 'Non citée pour votre zone', classe: 'bg-warning-container text-on-warning-container' },
  inconnue: { texte: 'Zone non évaluée', classe: 'bg-surface-container text-on-surface-variant' },
}

const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
// "06-26" -> "26 juin"
export const jourMoisTexte = (mmjj) => (mmjj ? `${Number(mmjj.slice(3))} ${MOIS[Number(mmjj.slice(0, 2)) - 1]}` : '')

export function useVarietesAdaptees(parcelle, culture = 'arachide') {
  const id = parcelle?.id
  const cle = id ? `${culture}:${id}:${parcelle.latitude}:${parcelle.longitude}` : null
  const [etat, setEtat] = useState({})
  const [essai, setEssai] = useState(0)

  useEffect(() => {
    if (!cle) return
    if (memoire.has(cle)) return setEtat({ cle, valeur: memoire.get(cle) })
    let actif = true
    setEtat({ cle })
    getVarietesAdaptees(id, culture)
      .then((valeur) => {
        memoire.set(cle, valeur)
        if (actif) setEtat({ cle, valeur })
      })
      .catch((e) => actif && setEtat({ cle, erreur: e.message }))
    return () => {
      actif = false
    }
  }, [cle, essai]) // eslint-disable-line react-hooks/exhaustive-deps

  const recharger = useCallback(() => setEssai((n) => n + 1), [])
  const courant = etat.cle === cle ? etat : {}
  return { valeur: courant.valeur, erreur: courant.erreur || '', chargement: !!cle && !courant.valeur && !courant.erreur, recharger }
}