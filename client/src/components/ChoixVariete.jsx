import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { Carte, Icone } from './Cartes.jsx'
import FicheVariete from './FicheVariete.jsx'
import { ZONES, jourMoisTexte, useVarietesAdaptees } from '../lib/adaptation.js'
import { choisirVariete, libelleVariete, useExploitation } from '../lib/exploitation.js'
import { CULTURES, nomCulture } from '../lib/cultures.js'

const non = 'non renseignée'
const reponse = (texte) => (texte ? texte.charAt(0).toUpperCase() + texte.slice(1) : non)

function Ligne({ label, valeur }) {
  if (!valeur) return null
  return (
    <div className="flex gap-3 text-sm">
      <dt className="w-40 shrink-0 text-on-surface-variant">{label}</dt>
      <dd className="min-w-0">{valeur}</dd>
    </div>
  )
}

export function Fiche({ v }) {
  const r = v.resistances || {}
  const mil = v.culture === 'mil'
  const mais = v.culture === 'mais'
  const sorgho = v.culture === 'sorgho'
  return (
    <dl className="flex flex-col gap-1.5 pt-2">
      <Ligne label="Groupe" valeur={v.groupe} />
      <Ligne label="Cycle" valeur={`${v.cycle_min === v.cycle_max ? v.cycle_max : `${v.cycle_min} à ${v.cycle_max}`} jours`} />
      <Ligne label="Résistance à la sécheresse" valeur={reponse(r.resistance_secheresse)} />
      {sorgho ? (
        <>
          <Ligne label="Panicules à 50 %" valeur={v.floraison_50 ? `${v.floraison_50} jours après semis` : ''} />
          <Ligne label="Photosensibilité" valeur={v.photosensibilite} />
          <Ligne label="Hauteur de la plante" valeur={v.hauteur_cm ? `${v.hauteur_cm} cm` : ''} />
          <Ligne label="Rendement potentiel" valeur={v.rendement_potentiel_grains} />
          <Ligne label="Poids de 1000 grains" valeur={v.poids_1000_grains} />
        </>
      ) : mais ? (
        <>
          <Ligne label="Hauteur de la plante" valeur={v.hauteur_cm ? `${v.hauteur_cm} cm` : ''} />
          <Ligne label="Rendement potentiel" valeur={v.rendement_potentiel_grains} />
        </>
      ) : mil ? (
        <>
          <Ligne label="Floraison à 50 %" valeur={v.floraison_50 ? `${v.floraison_50} jours après semis` : ''} />
          <Ligne label="Photosensibilité" valeur={v.photosensibilite} />
          <Ligne label="Rendement potentiel" valeur={v.rendement_potentiel_grains} />
          <Ligne label="Poids de 1000 grains" valeur={v.poids_1000_grains} />
        </>
      ) : (
        <>
          <Ligne label="Résistance à la rosette" valeur={reponse(r.resistance_rosette)} />
          <Ligne label="Résistance à la cercosporiose" valeur={reponse(r.resistance_cercosporiose)} />
          <Ligne label="Résistance à l’aflatoxine" valeur={reponse(r.resistance_aflatoxine)} />
          <Ligne label="Rendement en graines" valeur={v.rendement_graines} />
          <Ligne label="Teneur en huile" valeur={v.teneur_huile} />
          <Ligne label="Poids de 100 graines" valeur={v.poids_100_graines} />
          <Ligne label="Semences" valeur={v.quantite_semences} />
          <Ligne label="Densité de semis" valeur={v.densite_semis} />
        </>
      )}
      <Ligne label="Zones citées" valeur={v.zones} />
      <Ligne label="Obtenteur" valeur={v.obtenteur} />
    </dl>
  )
}

function Variete({ v, choisie, onChoisir, onOuvrir }) {
  const n = ZONES[v.zone_statut] || ZONES.inconnue
  return (
    <li className={`rounded-xl border p-3 flex flex-col gap-2 ${choisie ? 'border-primary bg-primary-container/40' : 'border-outline-variant bg-white'}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="text-[15px] font-semibold">{v.nom}</h3>
          <p className="text-xs text-on-surface-variant">
            {libelleVariete(v).replace(`${v.nom} `, '')}
            {v.groupe && ` · ${v.groupe}`}
            {` · sécheresse : ${v.resistance_libelle.toLowerCase()}`}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <span className={`px-2 py-0.5 rounded-md text-xs font-semibold text-right ${n.classe}`}>{n.texte}</span>
          <button onClick={() => onOuvrir(v.id)} aria-label={`Ouvrir la fiche de ${v.nom}`} title="Voir la fiche" className="size-9 rounded-lg border border-outline-variant text-primary">
            <Icone nom="open_in_new" className="text-[18px]" />
          </button>
        </div>
      </div>
      <ul className="flex flex-col gap-0.5 text-sm text-on-surface-variant">
        {v.raisons.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
      <details className="text-sm">
        <summary className="cursor-pointer font-semibold text-primary">Toutes les caractéristiques</summary>
        <Fiche v={v} />
      </details>
      <button
        onClick={() => onChoisir(v.id)}
        disabled={choisie}
        className={`min-h-11 rounded-xl text-sm font-semibold ${choisie ? 'bg-primary-container text-on-primary-container' : 'bg-primary text-on-primary'}`}
      >
        {choisie ? 'Variété choisie' : 'Choisir cette variété'}
      </button>
    </li>
  )
}

// Variétés d'une culture (arachide, mil, maïs ou sorgho), classées pour la zone de la parcelle.
function ChoixCulture({ culture }) {
  const { parcelle, varieteChoisie } = useExploitation()
  const { valeur, erreur, chargement, recharger } = useVarietesAdaptees(parcelle, culture)
  const [cycleMax, setCycleMax] = useState(0)
  const [rendementMin, setRendementMin] = useState(0)
  const [citeeSeule, setCiteeSeule] = useState(false)
  // La fiche ouverte est notée dans l'historique : le bouton « retour » du téléphone la referme.
  const navigate = useNavigate()
  const location = useLocation()

  if (chargement)
    return (
      <Carte titre="Variétés adaptées à votre zone">
        <p className="text-sm text-on-surface-variant">Recherche des variétés adaptées à votre zone…</p>
      </Carte>
    )
  if (erreur || !valeur)
    return (
      <Carte titre="Variétés adaptées à votre zone">
        <p role="alert" className="text-sm text-on-surface-variant">{erreur || 'Liste indisponible.'}</p>
        <button onClick={recharger} className="self-start text-sm font-semibold text-primary underline">Réessayer</button>
      </Carte>
    )

  const { zone, varietes } = valeur
  const fiche = varietes.find((v) => v.id === location.state?.fiche)
  const ouvrir = (id) => navigate(location, { state: { ...location.state, fiche: id } })
  const visibles = varietes.filter(
    (v) => (!cycleMax || v.cycle_max <= cycleMax) && (!rendementMin || (v.rendement_t_ha ?? 0) >= rendementMin) && (!citeeSeule || v.zone_statut === 'citee'),
  )
  const cycles = [...new Set(varietes.map((v) => v.cycle_max))].sort((x, y) => x - y)
  const rendements = [2, 2.5, 3].filter((r) => varietes.some((v) => (v.rendement_t_ha ?? 0) >= r))
  const champ = 'min-h-10 rounded-lg bg-white border border-outline-variant px-2 text-sm'

  return (
    <Carte titre="Variétés du catalogue">
      <p className="text-sm">
        {zone.nom ? <>Zone de votre parcelle : <strong>{zone.nom}</strong>.</> : 'Votre parcelle est loin des zones du catalogue.'}
      </p>
      <p className="text-xs text-on-surface-variant">
        Pour chaque variété, le catalogue officiel dit si votre zone est citée. Le dernier semis conseillé vient de l’étude des pluies
        {zone.origine_pluies === 'parcelle' ? ' à l’endroit de votre parcelle' : ' de Kaolack'}
        {zone.etude_pluies ? ` (${zone.annees[0]} à ${zone.annees[1]})` : ' : il n’est pas disponible pour cette position'}.
        Utilisez les filtres pour choisir.
      </p>
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex items-center gap-1.5 text-sm">
          Cycle
          <select value={cycleMax} onChange={(e) => setCycleMax(Number(e.target.value))} className={champ}>
            <option value={0}>Tous</option>
            {cycles.map((c) => (
              <option key={c} value={c}>{c} jours ou moins</option>
            ))}
          </select>
        </label>
        {rendements.length > 0 && (
          <label className="flex items-center gap-1.5 text-sm">
            Rendement
            <select value={rendementMin} onChange={(e) => setRendementMin(Number(e.target.value))} className={champ}>
              <option value={0}>Tous</option>
              {rendements.map((r) => (
                <option key={r} value={r}>{String(r).replace('.', ',')} t/ha ou plus</option>
              ))}
            </select>
          </label>
        )}
        <label className="flex items-center gap-1.5 text-sm">
          <input type="checkbox" checked={citeeSeule} onChange={(e) => setCiteeSeule(e.target.checked)} />
          Citées pour ma zone seulement
        </label>
      </div>
      {rendements.length === 0 && (
        <p className="text-xs text-on-surface-variant">Le catalogue ne donne pas de rendement pour cette culture : filtre indisponible.</p>
      )}
      {visibles.length === 0 && <p className="text-sm text-on-surface-variant">Aucune variété ne correspond à ces filtres.</p>}
      <ul className="flex flex-col gap-3 2xl:grid 2xl:grid-cols-2 2xl:items-start">
        {visibles.map((v) => (
          <Variete key={v.id} v={v} choisie={v.id === varieteChoisie} onChoisir={choisirVariete} onOuvrir={ouvrir} />
        ))}
      </ul>
      {fiche && <FicheVariete v={fiche} choisie={fiche.id === varieteChoisie} onChoisir={(id) => { navigate(-1); choisirVariete(id) }} onRetour={() => navigate(-1)} />}
    </Carte>
  )
}

// Avant le semis : on choisit la culture, puis la variété classée pour la zone.
export default function ChoixVariete() {
  const [culture, setCulture] = useState('arachide')
  return (
    <>
      <div role="tablist" aria-label="Culture" className="grid grid-cols-4 gap-1 p-1 rounded-xl bg-surface-container lg:w-[30rem]">
        {CULTURES.map(([id, label]) => (
          <button
            key={id}
            role="tab"
            aria-selected={culture === id}
            onClick={() => setCulture(id)}
            className={`min-h-10 rounded-lg text-sm font-semibold ${culture === id ? 'bg-primary text-on-primary' : 'text-on-surface-variant'}`}
          >
            {label}
          </button>
        ))}
      </div>
      <ChoixCulture key={culture} culture={culture} />
    </>
  )
}

// Rappel de la variété retenue (utilisé par le semis et l'accueil)
export function MaVariete({ v, onChanger }) {
  const n = ZONES[v.zone_statut] || ZONES.inconnue
  return (
    <Carte titre={`Ma variété · ${nomCulture(v.culture).toLowerCase()}`} droite={onChanger && <button onClick={onChanger} className="font-semibold text-primary underline">Changer</button>}>
      <div className="flex items-center justify-between gap-2">
        <p className="text-[15px] font-semibold">{v.nom} <span className="font-normal text-on-surface-variant">({v.cycle_max} j)</span></p>
        <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${n.classe}`}>{n.texte}</span>
      </div>
      <p className="text-sm text-on-surface-variant">Résistance à la sécheresse : {v.resistance_libelle.toLowerCase()}.</p>
      {v.dernier_semis && (
        <p className="text-sm">Dernier semis conseillé : <strong>{jourMoisTexte(v.dernier_semis)}</strong>.</p>
      )}
    </Carte>
  )
}