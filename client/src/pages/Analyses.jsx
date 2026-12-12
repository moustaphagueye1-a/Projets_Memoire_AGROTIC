import { Carte, Icone, Nasa, Pluies, Previsions, Situation, Sol } from '../components/Cartes.jsx'
import SectionSemis from '../components/SectionSemis.jsx'
import { Appel } from '../components/Widgets.jsx'
import { useBesoins } from '../lib/appels.js'

const PHASES = [
  { id: 'semis', label: 'Avant semis' },
  { id: 'hivernage', label: 'Hivernage' },
  { id: 'recolte', label: 'Récolte' },
]

function Bientot({ titre, texte }) {
  return (
    <Carte titre={titre}>
      <div className="flex items-start gap-3 text-on-surface-variant">
        <Icone nom="construction" className="text-[22px] shrink-0" />
        <p className="text-sm">{texte}</p>
      </div>
    </Carte>
  )
}

function SituationAgricole({ position }) {
  const { donnees, fonctions } = useBesoins('situation', position)
  return <Situation pluvio={donnees.pluviometrie} semis={fonctions.semis} />
}

// Chaque étape appelle seulement ce qu'elle utilise : les données ne sont pas liées d'avance à une étape.
export default function Analyses({ position, phase, onPhase }) {
  return (
    <div className="max-w-2xl mx-auto px-4 pt-4 pb-24 flex flex-col gap-4">
      <h1 className="font-headline text-lg font-semibold">Analyses</h1>

      <div role="tablist" aria-label="Étape de la campagne" className="grid grid-cols-3 gap-1 p-1 rounded-xl bg-surface-container">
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

      {phase === 'semis' && (
        <>
          <SectionSemis position={position} />
          <Appel nom="sol" position={position}>
            {(sol) => <Sol sol={sol} />}
          </Appel>
        </>
      )}

      {phase === 'hivernage' && (
        <>
          <SituationAgricole position={position} />
          <Appel nom="pluviometrie" position={position}>
            {(pluvio) => <Pluies pluvio={pluvio} />}
          </Appel>
          <Appel nom="meteo" position={position}>
            {(meteo) => <Previsions meteo={meteo} />}
          </Appel>
          <Appel nom="nasa" position={position}>
            {(nasa) => <Nasa nasa={nasa} />}
          </Appel>
        </>
      )}

      {phase === 'recolte' && (
        <Bientot
          titre="Récolte"
          texte="Cette étape sera construite ensuite : choix de la date de récolte, séchage et risques de pluie en fin de cycle pour l’arachide."
        />
      )}
    </div>
  )
}