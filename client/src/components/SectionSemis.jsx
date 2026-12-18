import Campagne from './Campagne.jsx'
import ChoixVariete, { MaVariete } from './ChoixVariete.jsx'
import Parcelle from './Parcelle.jsx'
import { Carte, ETATS, Pluies, fr, jourMois } from './Cartes.jsx'
import { Appel } from './Widgets.jsx'
import { useVarietesAdaptees } from '../lib/adaptation.js'
import { choisirVariete, useExploitation } from '../lib/exploitation.js'

// Pluie des derniers jours comparée au seuil de la règle (ex. 20 mm en 3 jours)
function CumulRecent({ pluvio, regle }) {
  const n = regle.jours_cumul
  const cumul = pluvio.pluies.slice(-n).reduce((somme, p) => somme + p.mm, 0)
  const part = Math.min(100, (cumul / regle.cumul_mm) * 100)
  const atteint = cumul >= regle.cumul_mm
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-baseline justify-between gap-2 text-sm">
        <span>Pluie des {n} derniers jours</span>
        <span className="font-semibold tabular-nums">
          {fr(cumul)} mm <span className="font-normal text-on-surface-variant">sur {regle.cumul_mm} mm</span>
        </span>
      </div>
      <div
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={regle.cumul_mm}
        aria-valuenow={Math.min(cumul, regle.cumul_mm)}
        aria-label="Pluie récente par rapport au seuil"
        className="h-2 rounded-full bg-surface-container overflow-hidden"
      >
        <div className={`h-full ${atteint ? 'bg-primary' : 'bg-secondary-green'}`} style={{ width: `${part}%` }} />
      </div>
      <p className="text-xs text-on-surface-variant">
        {atteint ? 'Le seuil de pluie est atteint.' : 'Le seuil de pluie n’est pas atteint.'}
      </p>
    </div>
  )
}

// Fonction « Semis » : elle appelle la fonction de Django (état de la saison) et la pluviométrie
// (voir catalogue.js), et affiche les deux dans sa propre partie.
function ConditionsSemis({ position }) {
  return (
    <Appel genre="fonction" nom="semis" position={position} titre="Conditions de semis">
      {(semis) => {
        const etat = ETATS[semis.etat] || ETATS.attente
        const regle = semis.regle
        return (
          <section
            aria-label="Semis"
            className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3"
          >
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-headline text-[15px] font-semibold">Conditions de semis</h2>
              <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${etat.classe}`}>{etat.badge}</span>
            </div>

            <p className="text-sm">{semis.message}</p>
            {semis.debut && (
              <p className="text-sm text-on-surface-variant">Pluie utile du {jourMois(semis.debut)}.</p>
            )}
            {semis.faux_departs?.length > 0 && (
              <p className="text-sm text-on-surface-variant">
                Faux départs : {semis.faux_departs.map(jourMois).join(', ')}.
              </p>
            )}

            {/* Donnée appelée par le semis : la pluviométrie récente */}
            <Appel nom="pluviometrie" position={position} integre>
              {(pluvio) => (
                <>
                  {regle && <CumulRecent pluvio={pluvio} regle={regle} />}
                  <Pluies pluvio={pluvio} integre />
                </>
              )}
            </Appel>

            {regle && (
              <p className="text-xs text-on-surface-variant pt-3 border-t border-outline-variant">
                Règle {semis.profil?.toUpperCase()} : le début de saison est retenu quand il tombe au moins{' '}
                {regle.cumul_mm} mm en {regle.jours_cumul} jours, sans séquence sèche de {regle.sequence_seche} jours
                dans les {regle.fenetre_jours} jours suivants (un jour est sec sous {regle.jour_sec_mm} mm).
                Calibrée sur Kaolack : indicative ailleurs.
              </p>
            )}
          </section>
        )
      }}
    </Appel>
  )
}

// Fonction « Semis » : on choisit d'abord la variété (classée pour la zone), puis on lit les conditions de semis,
// puis on enregistre la date de semis. La variété et la date alimentent ensuite l'hivernage et la récolte.
export default function SectionSemis({ position, maPosition, onPhase }) {
  const { chargement, parcelle, campagne, varieteChoisie } = useExploitation()
  const idVariete = campagne?.varieteId ?? varieteChoisie
  const { valeur } = useVarietesAdaptees(parcelle)
  const variete = valeur?.varietes.find((v) => v.id === idVariete)

  if (chargement !== 'ok') return <Carte titre="Semis"><p className="text-sm text-on-surface-variant">Chargement de vos parcelles…</p></Carte>
  if (!parcelle) return <Parcelle position={maPosition} />

  if (!idVariete)
    return (
      <>
        <Carte titre="Avant de semer">
          <p className="text-sm text-on-surface-variant">
            Choisissez d’abord votre variété. Les conditions de semis et la suite de la campagne (hivernage, récolte) s’appuient sur son cycle.
          </p>
        </Carte>
        <ChoixVariete />
      </>
    )

  return (
    <>
      {variete && <MaVariete v={variete} onChanger={campagne ? undefined : () => choisirVariete(null)} />}
      <ConditionsSemis position={position} />
      <Campagne maPosition={maPosition} sansParcelle />
      {campagne && (
        <div className="grid grid-cols-2 gap-2">
          <button onClick={() => onPhase('hivernage')} className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold">
            Suivre l’hivernage
          </button>
          <button onClick={() => onPhase('recolte')} className="min-h-12 rounded-xl border border-outline-variant text-sm font-semibold">
            Préparer la récolte
          </button>
        </div>
      )}
    </>
  )
}