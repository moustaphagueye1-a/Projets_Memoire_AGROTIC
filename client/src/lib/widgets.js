import { useState } from 'react'
import { DONNEES, WIDGETS_PAR_DEFAUT } from './catalogue.js'

const CLE = 'agri_widgets'

function lire() {
  try {
    const liste = JSON.parse(localStorage.getItem(CLE))
    if (Array.isArray(liste)) return liste.filter((d) => d in DONNEES)
  } catch {
    // stockage indisponible : on garde le choix par défaut
  }
  return WIDGETS_PAR_DEFAUT
}

// Données que l'utilisateur affiche sur son tableau de bord (mémorisées dans son navigateur).
export function useWidgets() {
  const [choisis, setChoisis] = useState(lire)

  function basculer(nom) {
    const suite = choisis.includes(nom) ? choisis.filter((d) => d !== nom) : [...choisis, nom]
    const ordonnee = Object.keys(DONNEES).filter((d) => suite.includes(d))
    setChoisis(ordonnee)
    try {
      localStorage.setItem(CLE, JSON.stringify(ordonnee))
    } catch {
      // sans stockage, le choix dure jusqu'à la fermeture de la page
    }
  }

  return { choisis, basculer }
}