import { useState } from 'react'
import { demanderPosition, lirePosition, oublierPosition, sauverPosition, villeProche } from './position.js'

// Position de l'utilisateur. Elle ne déclenche aucun appel : chaque écran demande ses données lui-même.
export function usePosition() {
  const [position, setPosition] = useState(lirePosition)
  const [occupe, setOccupe] = useState(false)
  const [messagePosition, setMessagePosition] = useState('')

  function choisir(pos) {
    sauverPosition(pos)
    setMessagePosition('')
    setPosition(pos)
  }

  async function utiliserGps() {
    setOccupe(true)
    setMessagePosition('')
    try {
      choisir(await demanderPosition())
    } catch (e) {
      setMessagePosition(e.message)
    } finally {
      setOccupe(false)
    }
  }

  function changerPosition() {
    oublierPosition()
    setPosition(null)
  }

  const proche = position && villeProche(position)
  const lieu =
    position &&
    (position.source === 'ville'
      ? position.nom
      : `Près de ${proche.nom}${proche.km > 3 ? ` (${Math.round(proche.km)} km)` : ''}`)

  return { position, occupe, messagePosition, lieu, choisir, utiliserGps, changerPosition }
}