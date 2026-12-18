import { useState } from 'react'
import { Carte } from './Cartes.jsx'
import { NIVEAUX, jourMoisTexte, useVarietesAdaptees } from '../lib/adaptation.js'
import { choisirVariete, libelleVariete, useExploitation } from '../lib/exploitation.js'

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

function Fiche({ v }) {
  const r = v.resistances || {}
  return (
    <dl className="flex flex-col gap-1.5 pt-2">
      <Ligne label="Groupe" valeur={v.groupe} />
      <Ligne label="Cycle" valeur={`${v.cycle_min === v.cycle_max ? v.cycle_max : `${v.cycle_min} à ${v.cycle_max}`} jours`} />
      <Ligne label="Résistance à la sécheresse" valeur={reponse(r.resistance_secheresse)} />
      <Ligne label="Résistance à la rosette" valeur={reponse(r.resistance_rosette)} />
      <Ligne label="Résistance à la cercosporiose" valeur={reponse(r.resistance_cercosporiose)} />
      <Ligne label="Résistance à l’aflatoxine" valeur={reponse(r.resistance_aflatoxine)} />
      <Ligne label="Rendement en graines" valeur={v.rendement_graines} />
      <Ligne label="Teneur en huile" valeur={v.teneur_huile} />
      <Ligne label="Poids de 100 graines" valeur={v.poids_100_graines} />
      <Ligne label="Semences" valeur={v.quantite_semences} />
      <Ligne label="Densité de semis" valeur={v.densite_semis} />
      <Ligne label="Zones citées" valeur={v.zones} />
      <Ligne label="Obtenteur" valeur={v.obtenteur} />
    </dl>
  )
}

function Variete({ v, choisie, onChoisir }) {
  const n = NIVEAUX[v.niveau]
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
        <span className={`px-2 py-0.5 rounded-md text-xs font-semibold text-right shrink-0 ${n.classe}`}>{n.texte}</span>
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

// Premier écran de la campagne : les variétés du catalogue, classées pour la zone de la parcelle.
export default function ChoixVariete() {
  const { parcelle, varieteChoisie } = useExploitation()
  const { valeur, erreur, chargement, recharger } = useVarietesAdaptees(parcelle)
  const [toutes, setToutes] = useState(false)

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
  const retenues = varietes.filter((v) => v.niveau !== 'peu_adaptee')
  const ecartees = varietes.length - retenues.length
  const visibles = toutes ? varietes : retenues

  return (
    <Carte titre="Variétés adaptées à votre zone">
      <p className="text-sm">
        {zone.nom ? <>Zone de votre parcelle : <strong>{zone.nom}</strong>.</> : 'Votre parcelle est loin des zones du catalogue.'}
      </p>
      <p className="text-xs text-on-surface-variant">
        {zone.etude_pluies
          ? `Classement établi avec les zones citées au catalogue officiel et l’étude des pluies de Kaolack (${zone.annees[0]} à ${zone.annees[1]}).`
          : 'Classement établi avec les zones citées au catalogue officiel. L’étude des pluies n’existe que pour Kaolack : ici, le cycle n’est pas comparé à la saison.'}
      </p>
      <ul className="flex flex-col gap-3">
        {visibles.map((v) => (
          <Variete key={v.id} v={v} choisie={v.id === varieteChoisie} onChoisir={choisirVariete} />
        ))}
      </ul>
      {ecartees > 0 && (
        <button onClick={() => setToutes(!toutes)} className="self-start text-sm font-semibold text-primary underline">
          {toutes ? 'Masquer les variétés peu adaptées' : `Voir aussi les ${ecartees} variétés peu adaptées`}
        </button>
      )}
    </Carte>
  )
}

// Rappel de la variété retenue (utilisé par le semis et l'accueil)
export function MaVariete({ v, onChanger }) {
  const n = NIVEAUX[v.niveau]
  return (
    <Carte titre="Ma variété" droite={onChanger && <button onClick={onChanger} className="font-semibold text-primary underline">Changer</button>}>
      <div className="flex items-center justify-between gap-2">
        <p className="text-[15px] font-semibold">{v.nom} <span className="font-normal text-on-surface-variant">({v.cycle_max} j)</span></p>
        <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${n.classe}`}>{n.texte}</span>
      </div>
      <p className="text-sm text-on-surface-variant">Résistance à la sécheresse : {v.resistance_libelle.toLowerCase()}.</p>
      {v.dernier_semis && (
        <p className="text-sm">Dernier semis conseillé à Kaolack : <strong>{jourMoisTexte(v.dernier_semis)}</strong>.</p>
      )}
    </Carte>
  )
}