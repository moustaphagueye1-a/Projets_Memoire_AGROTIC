import { useState } from 'react'
import { logout } from '../api.js'
import Localisation from '../components/Localisation.jsx'
import Navigation from '../components/Navigation.jsx'
import { usePosition } from '../lib/usePosition.js'
import { useBesoins } from '../lib/appels.js'
import { construireAlertes } from '../lib/alertes.js'
import Accueil from './Accueil.jsx'
import Analyses from './Analyses.jsx'
import Assistant from './Assistant.jsx'
import Alertes from './Alertes.jsx'
import Profil from './Profil.jsx'

// Espace connecté : une position, cinq onglets. Chaque écran appelle lui-même ses données.
export default function Application({ user, onLogout }) {
  const p = usePosition()
  const [onglet, setOnglet] = useState('accueil')
  const [phase, setPhase] = useState('semis')
  // La fonction « alertes » appelle météo, pluviométrie et semis, et seulement ceux-là
  const besoins = useBesoins('alertes', p.position)

  function aller(cible, etape) {
    setOnglet(cible)
    if (etape) setPhase(etape)
    window.scrollTo(0, 0)
  }

  async function quitter() {
    try {
      await logout()
      onLogout()
    } catch (e) {
      alert(e.message)
    }
  }

  if (!p.position) {
    return (
      <Localisation
        occupe={p.occupe}
        message={p.messagePosition}
        onGps={p.utiliserGps}
        onVille={(v) => p.choisir({ ...v, source: 'ville' })}
      />
    )
  }

  const alertes = construireAlertes(besoins.donnees, besoins.fonctions)

  return (
    <div className="min-h-screen lg:pl-60">
      {onglet === 'accueil' && (
        <Accueil user={user} position={p.position} lieu={p.lieu} alertes={alertes} aller={aller} onChanger={p.changerPosition} />
      )}
      {onglet === 'analyses' && <Analyses position={p.position} phase={phase} onPhase={setPhase} />}
      {onglet === 'assistant' && <Assistant />}
      {onglet === 'alertes' && <Alertes alertes={alertes} />}
      {onglet === 'profil' && <Profil user={user} lieu={p.lieu} onChanger={p.changerPosition} onLogout={quitter} />}
      <Navigation actif={onglet} onChoisir={aller} nbAlertes={alertes.length} />
    </div>
  )
}