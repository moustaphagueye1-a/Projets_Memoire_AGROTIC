import ChoixVariete, { MaVariete } from './ChoixVariete.jsx'
import Parcelle from './Parcelle.jsx'
import { Carte, ETATS, Pluies, fr, jourMois } from './Cartes.jsx'
import { Appel } from './Widgets.jsx'
import { jourMoisTexte, useVarietesAdaptees } from '../lib/adaptation.js'
import { choisirVariete, useExploitation } from '../lib/exploitation.js'

// Pluie des derniers jours comparée au seuil de la règle (ex. 20 mm en 3 jours)
function CumulRecent({ pluvio, regle }) {
  const n = regle.jours_cumul
  const recents = pluvio.pluies.slice(-n)
  const manquants = recents.filter((p) => p.mm == null).length
  const cumul = manquants === recents.length ? null : recents.reduce((somme, p) => somme + (p.mm ?? 0), 0)
  const part = Math.min(100, (cumul / regle.cumul_mm) * 100)
  const atteint = cumul > regle.cumul_mm
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-baseline justify-between gap-2 text-sm">
        <span>Pluie des {n} derniers jours{manquants > 0 && ` (${manquants} manquant(s))`}</span>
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
const CONSEILS = {
  attendre: ETATS.attente,
  faux_depart: ETATS.faux_depart,
  ideale: { badge: 'Date idéale', classe: ETATS.semis_possible.classe },
  tolerable: ETATS.semis_possible,
  trop_tard: { badge: 'Variété plus courte', classe: ETATS.attente.classe },
}

function ConditionsSemis({ position, cycle }) {
  const params = cycle ? { cycle, cle: `c${cycle}` } : undefined
  return (
    <Appel genre="fonction" nom="semis" position={position} params={params} titre="Conditions de semis">
      {(semis) => {
        const conseil = semis.conseil
        const etat = (conseil && CONSEILS[conseil.code]) || ETATS[semis.etat] || ETATS.attente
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

            <p className="text-sm">{conseil ? conseil.message : semis.message}</p>
            {conseil?.score != null && (
              <p className="text-sm">
                Score d’aujourd’hui : <strong>{fr(conseil.score)} %</strong> des années passées, un cycle de {conseil.cycle}{' '}
                jours avait le temps de finir.
              </p>
            )}
            {conseil?.dernier_semis && (
              <p className="text-sm text-on-surface-variant">
                Dernier semis conseillé : {jourMoisTexte(conseil.dernier_semis)}.
              </p>
            )}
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
                Règle {semis.profil?.toUpperCase()} : le début de saison est retenu quand il tombe plus de{' '}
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

// Onglet « Avant semis » : on regarde les variétés et leur dernier semis conseillé pour la zone, on choisit
// culture, variété et conditions de semis. Ensuite seulement on passe à « Démarrer » pour enregistrer la campagne.
export default function SectionSemis({ position, maPosition, onPhase }) {
  const { chargement, parcelle, campagne, varieteChoisie } = useExploitation()
  const idVariete = campagne?.varieteId ?? varieteChoisie
  const arachide = useVarietesAdaptees(parcelle, 'arachide').valeur?.varietes
  const mil = useVarietesAdaptees(parcelle, 'mil').valeur?.varietes
  const mais = useVarietesAdaptees(parcelle, 'mais').valeur?.varietes
  const sorgho = useVarietesAdaptees(parcelle, 'sorgho').valeur?.varietes
  const variete = [...(arachide || []), ...(mil || []), ...(mais || []), ...(sorgho || [])].find((v) => v.id === idVariete)

  if (chargement !== 'ok') return <Carte titre="Semis"><p className="text-sm text-on-surface-variant">Chargement de vos parcelles…</p></Carte>
  if (!parcelle) return <Parcelle position={maPosition} />

  return (
    <>
      <ConditionsSemis position={position} cycle={campagne ? undefined : variete?.cycle_max} />
      {variete ? (
        <MaVariete v={variete} onChanger={campagne ? undefined : () => choisirVariete(null)} />
      ) : (
        <ChoixVariete />
      )}
      {idVariete && !variete && <Carte titre="Ma variété"><p className="text-sm text-on-surface-variant">Chargement de la variété…</p></Carte>}
      {idVariete && (
        <button onClick={() => onPhase('demarrer')} className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold">
          {campagne ? 'Voir ma campagne' : 'Démarrer ma campagne'}
        </button>
      )}
    </>
  )
}
