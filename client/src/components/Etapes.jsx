import { Carte, Icone } from './Cartes.jsx'
import { useExploitation } from '../lib/exploitation.js'

// Ce qu'il reste à renseigner avant d'accéder à l'hivernage ou à la récolte.
export default function Etapes({ cible, onPhase }) {
  const { parcelle, campagne, varieteChoisie } = useExploitation()
  const etapes = [
    { fait: !!parcelle?.contour, texte: 'Parcelle tracée sur la carte satellite' },
    { fait: !!(campagne || varieteChoisie), texte: 'Variété choisie parmi celles de votre zone' },
    { fait: !!campagne, texte: 'Date de semis enregistrée' },
  ]
  return (
    <Carte titre={`Pour accéder à ${cible}`}>
      <p className="text-sm text-on-surface-variant">
        Ces calculs dépendent de votre variété et de votre date de semis. Renseignez-les d’abord.
      </p>
      <ul className="flex flex-col gap-2">
        {etapes.map((e) => (
          <li key={e.texte} className="flex items-center gap-2 text-sm">
            <Icone nom={e.fait ? 'check_circle' : 'radio_button_unchecked'} className={`text-[20px] ${e.fait ? 'text-secondary-green' : 'text-on-surface-variant'}`} />
            <span className={e.fait ? '' : 'font-semibold'}>{e.texte}</span>
          </li>
        ))}
      </ul>
      {!campagne && !varieteChoisie && (
        <button onClick={() => onPhase('semis')} className="min-h-11 rounded-xl bg-primary text-on-primary text-sm font-semibold">
          Voir les variétés adaptées à ma zone
        </button>
      )}
    </Carte>
  )
}