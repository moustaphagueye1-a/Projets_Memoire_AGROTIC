import { Nasa, Pluies, Previsions, Sol } from '../components/Cartes.jsx'
import SectionHivernage from '../components/SectionHivernage.jsx'
import SectionRecolte, { BilanEau, PluieSechage } from '../components/SectionRecolte.jsx'
import SectionDemarrer from '../components/SectionDemarrer.jsx'
import SectionSemis from '../components/SectionSemis.jsx'
import { Appel } from '../components/Widgets.jsx'
import { useExploitation, useLieu } from '../lib/exploitation.js'

const PHASES = [
  { id: 'semis', label: 'Avant semis' },
  { id: 'demarrer', label: 'Démarrer' },
  { id: 'hivernage', label: 'Hivernage' },
  { id: 'recolte', label: 'Récolte' },
]

// Deux colonnes sur ordinateur, une seule sur téléphone (mêmes éléments, même ordre).
const DEUX = 'flex flex-col gap-4 xl:grid xl:grid-cols-2 xl:gap-6 xl:items-start'
const COL = 'flex flex-col gap-4'

// Chaque étape appelle seulement ce qu'elle utilise : les données ne sont pas liées d'avance à une étape.
// L'hivernage et la récolte se calculent à l'emplacement de la parcelle choisie (`lieu`), pas à celui de l'utilisateur.
export default function Analyses({ position, phase, onPhase, onTracer }) {
  const lieu = useLieu(position)
  const { campagne, varieteChoisie } = useExploitation()
  // Les données de chaque étape n'apparaissent qu'une fois les formulaires remplis (variété pour le semis, campagne ensuite)
  const semisPret = !!(campagne || varieteChoisie)
  return (
    <div className="max-w-2xl lg:max-w-7xl 2xl:max-w-[96rem] mx-auto px-4 lg:px-8 pt-4 lg:pt-8 pb-24 lg:pb-10 flex flex-col gap-4">
      <h1 className="font-headline text-lg font-semibold">Analyses</h1>

      <div role="tablist" aria-label="Étape de la campagne" className="grid grid-cols-4 gap-1 p-1 rounded-xl bg-surface-container lg:w-[30rem]">
        {PHASES.map((p) => (
          <button
            key={p.id}
            role="tab"
            aria-selected={p.id === phase}
            onClick={() => onPhase(p.id)}
            className={`min-h-10 rounded-lg text-sm font-semibold ${
              p.id === phase ? 'bg-primary text-on-primary' : 'text-on-surface-variant'
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>

      {phase === 'demarrer' && <SectionDemarrer onTracer={onTracer} onPhase={onPhase} />}

      {phase === 'semis' && (
        <div className={semisPret ? DEUX : COL}>
          <div className={COL}>
            <SectionSemis position={position} maPosition={position} onPhase={onPhase} />
          </div>
          {semisPret && (
            <div className={COL}>
              <Appel nom="sol" position={position}>
                {(sol) => <Sol sol={sol} />}
              </Appel>
            </div>
          )}
        </div>
      )}

      {phase === 'hivernage' && (
        <div className={DEUX}>
          <div className={COL}>
            <SectionHivernage position={lieu} maPosition={position} onPhase={onPhase} />
          </div>
          {campagne && (
            <div className={COL}>
              <Appel nom="pluviometrie" position={lieu}>
                {(pluvio) => <Pluies pluvio={pluvio} />}
              </Appel>
              <Appel nom="meteo" position={lieu}>
                {(meteo) => <Previsions meteo={meteo} />}
              </Appel>
              <Appel nom="nasa" position={lieu}>
                {(nasa) => <Nasa nasa={nasa} />}
              </Appel>
            </div>
          )}
        </div>
      )}

      {phase === 'recolte' && (
        <div className={DEUX}>
          <div className={COL}>
            <SectionRecolte position={lieu} maPosition={position} onPhase={onPhase} />
          </div>
          {campagne && (
            <div className={COL}>
              <PluieSechage position={lieu} />
              <BilanEau position={lieu} />
            </div>
          )}
        </div>
      )}
    </div>
  )
}