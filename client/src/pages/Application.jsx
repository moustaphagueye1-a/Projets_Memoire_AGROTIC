import { useState } from 'react'
import { logout } from '../api.js'
import Localisation from '../components/Localisation.jsx'
import Navigation from '../components/Navigation.jsx'
import { usePosition } from '../lib/usePosition.js'
import { useBesoins } from '../lib/appels.js'
import { construireAlertes } from '../lib/alertes.js'
import { useExploitation, useLieu, useVarietes, useRecolte } from '../lib/exploitation.js'
import Delimitation from './Delimitation.jsx'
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
  const ex = useExploitation()
  // Les calculs portent sur la parcelle choisie, sinon sur la position de l'utilisateur
  const point = useLieu(p.position)
  const [trace, setTrace] = useState(null) // { parcelle } quand on modifie un contour
  const [plusTard, setPlusTard] = useState(false)
  // La fonction « alertes » appelle météo, pluviométrie et semis, et seulement ceux-là
  // Sans campagne en cours, la variété choisie donne le cycle : l'alerte de semis porte alors le conseil et le score
  const { liste: varietes } = useVarietes()
  const cycle = ex.campagne ? undefined : varietes.find((v) => v.id === ex.varieteChoisie)?.cycle_max
  const besoins = useBesoins('alertes', point, cycle ? { cycle, cle: `c${cycle}` } : undefined)

  const recolte = useRecolte(point)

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

  if (ex.chargement === 'attente' || ex.chargement === 'chargement') {
    return <p className="min-h-screen flex items-center justify-center text-sm">Chargement de vos parcelles…</p>
  }

  // Après la connexion, tant qu'aucun champ n'est tracé, on passe par la carte satellite
  const premierTrace = ex.chargement === 'ok' && !plusTard && !ex.parcelles.some((x) => x.contour)
  if (trace || premierTrace) {
    return (
      <Delimitation
        parcelle={trace ? trace.parcelle : ex.parcelle}
        depart={p.position}
        onValide={() => {
          const retour = trace?.retour
          setTrace(null)
          if (retour) aller('analyses', retour)
          else aller('accueil')
        }}
        onAnnuler={() => (trace ? setTrace(null) : setPlusTard(true))}
      />
    )
  }

  const alertes = construireAlertes(besoins.donnees, besoins.fonctions, recolte.campagne ? recolte.valeur : null)

  return (
    <div className="min-h-screen lg:pl-60">
      {onglet === 'accueil' && (
        <Accueil
          user={user}
          position={point}
          lieu={p.lieu}
          alertes={alertes}
          aller={aller}
          onChanger={p.changerPosition}
          onTracer={(parcelle) => setTrace({ parcelle })}
        />
      )}
      {onglet === 'analyses' && (
        <Analyses position={p.position} phase={phase} onPhase={setPhase} onTracer={(parcelle) => setTrace({ parcelle, retour: 'demarrer' })} />
      )}
      {onglet === 'assistant' && <Assistant />}
      {onglet === 'alertes' && <Alertes alertes={alertes} />}
      {onglet === 'profil' && <Profil user={user} lieu={p.lieu} onChanger={p.changerPosition} onLogout={quitter} />}
      <Navigation actif={onglet} onChoisir={aller} nbAlertes={alertes.length} prenom={user.prenom || user.email} lieu={p.lieu} />
    </div>
  )
}