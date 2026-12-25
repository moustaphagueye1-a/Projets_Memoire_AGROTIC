import { useState } from 'react'
import { Carte } from './Cartes.jsx'
import Parcelle from './Parcelle.jsx'
import { ZONES, useVarietesAdaptees } from '../lib/adaptation.js'
import { deCulture, nomCulture } from '../lib/cultures.js'
import {
  aujourdhuiIso,
  choisirVariete,
  cycleDe,
  debutSuivi,
  enregistrerCampagne,
  libelleVariete,
  terminerCampagne,
  useExploitation,
  useVarietes,
} from '../lib/exploitation.js'

const jourLong = (iso, annee) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', ...(annee && { year: 'numeric' }) })
const champ = 'min-h-12 rounded-xl bg-white border border-outline-variant px-3 text-sm w-full'

// Détails de la variété choisie, tirés du catalogue officiel (table Variete, chargée depuis varietes_arachide.json)
function Details({ v }) {
  const classe = v.resistance_secheresse === 'presente' ? 'bg-primary-container text-on-primary-container' : 'bg-surface-container text-on-surface-variant'
  return (
    <div className="rounded-xl bg-surface-container-low p-3 flex flex-col gap-1.5 text-sm">
      <p>
        Cycle retenu : <strong>{cycleDe(v)} jours</strong>
        {v.cycle_min !== v.cycle_max && <span className="text-on-surface-variant"> (catalogue : {v.cycle_min} à {v.cycle_max} jours, on garde la valeur haute)</span>}
      </p>
      <p className="flex items-center gap-2">
        Résistance à la sécheresse :
        <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${classe}`}>{v.resistance_libelle.toLowerCase()}</span>
      </p>
      {v.zone_statut && (
        <p className="flex items-center gap-2">
          Dans votre zone :
          <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${ZONES[v.zone_statut].classe}`}>{ZONES[v.zone_statut].texte}</span>
        </p>
      )}
      {v.zones && <p className="text-on-surface-variant">Zones : {v.zones}</p>}
    </div>
  )
}

export function Formulaire({ campagne, onFini }) {
  const cat = useVarietes()
  const { parcelle, varieteChoisie } = useExploitation()
  const [semis, setSemis] = useState(campagne?.semis || '')
  const depart = campagne?.varieteId ?? varieteChoisie
  const [varieteSel, setVarieteSel] = useState(null) // null : on suit la variété choisie dans « Avant semis »
  const [cultureSel, setCultureSel] = useState(null)
  const [erreur, setErreur] = useState('')
  const [occupe, setOccupe] = useState(false)
  const culture = cultureSel ?? campagne?.culture ?? cat.liste.find((v) => v.id === depart)?.culture ?? 'arachide'
  const adaptees = useVarietesAdaptees(parcelle, culture).valeur?.varietes // classées pour la zone, sinon catalogue brut
  const liste = adaptees || cat.liste.filter((v) => (v.culture || 'arachide') === culture)
  const varieteId = varieteSel ?? (depart && liste.some((v) => v.id === depart) ? String(depart) : '')
  const choisie = liste.find((v) => String(v.id) === varieteId)

  async function envoyer(e) {
    e.preventDefault()
    if (!choisie) return setErreur('Choisissez votre variété.')
    if (!semis || semis > aujourdhuiIso()) return setErreur('Indiquez la date à laquelle vous avez semé (pas une date à venir).')
    if (semis < debutSuivi()) return setErreur(`Le suivi de la saison commence le 1er mai : indiquez un semis à partir du 1er mai ${new Date().getFullYear()}.`)
    setOccupe(true)
    const message = await enregistrerCampagne({ semis, varieteId: choisie.id })
    setOccupe(false)
    if (message) setErreur(message)
    else onFini()
  }

  return (
    <Carte titre={`Ma campagne ${deCulture(culture)}`}>
      <form onSubmit={envoyer} className="flex flex-col gap-3">
        <p className="text-sm text-on-surface-variant">
          L’hivernage et la récolte suivent votre champ : indiquez votre date de semis et votre variété.
        </p>
        <div className="flex flex-col gap-1">
          <label htmlFor="culture" className="text-xs font-semibold">Culture</label>
          <select id="culture" value={culture} disabled={!!campagne} onChange={(e) => { setCultureSel(e.target.value); setVarieteSel('') }} className={champ}>
            <option value="arachide">Arachide</option>
            <option value="mil">Mil</option>
            <option value="mais">Maïs</option>
            <option value="sorgho">Sorgho</option>
          </select>
        </div>
        <div className="flex flex-col gap-1">
          <label htmlFor="variete" className="text-xs font-semibold">Variété</label>
          {(adaptees || cat.etat === 'ok') && (
            <select
              id="variete"
              required
              value={varieteId}
              onChange={(e) => {
                setVarieteSel(e.target.value)
                choisirVariete(Number(e.target.value))
              }}
              className={champ}
            >
              <option value="" disabled>Choisir une variété</option>
              {adaptees ? (
                adaptees.map((v) => (
                  <option key={v.id} value={v.id}>{libelleVariete(v)}</option>
                ))
              ) : (
                liste.map((v) => <option key={v.id} value={v.id}>{libelleVariete(v)}</option>)
              )}
            </select>
          )}
          {!adaptees && (cat.etat === 'chargement' || cat.etat === 'attente') && <p className="text-sm text-on-surface-variant">Chargement des variétés…</p>}
          {!adaptees && cat.etat === 'erreur' && (
            <div className="flex flex-col items-start gap-1">
              <p role="alert" className="text-sm text-on-surface-variant">{cat.erreur}</p>
              <button type="button" onClick={cat.recharger} className="text-sm font-semibold text-primary underline">Réessayer</button>
            </div>
          )}
        </div>
        <label className="flex flex-col gap-1">
          <span className="text-xs font-semibold">Date de semis</span>
          <input type="date" required min={debutSuivi()} max={aujourdhuiIso()} value={semis} onChange={(e) => setSemis(e.target.value)} className={champ} />
        </label>
        {choisie && <Details v={choisie} />}
        {erreur && <p role="alert" className="text-sm text-danger">{erreur}</p>}
        <div className="flex gap-2">
          <button disabled={(!adaptees && cat.etat !== 'ok') || occupe} className="flex-1 min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold disabled:opacity-50">
            {occupe ? 'Enregistrement…' : 'Enregistrer ma campagne'}
          </button>
          {campagne && (
            <button type="button" onClick={onFini} className="min-h-12 px-4 rounded-xl border border-outline-variant text-sm font-semibold">
              Annuler
            </button>
          )}
        </div>
      </form>
    </Carte>
  )
}

function Precedentes({ liste }) {
  if (liste.length === 0) return null
  return (
    <Carte titre="Campagnes précédentes">
      <ul className="flex flex-col gap-2">
        {liste.map((c) => (
          <li key={c.id} className="text-sm flex flex-col">
            <span className="font-semibold">{c.variete_nom} · semée le {jourLong(c.date_semis, true)}</span>
            <span className="text-on-surface-variant">
              Récoltée le {c.date_recolte_reelle ? jourLong(c.date_recolte_reelle, true) : 'date inconnue'}
              {c.wrsi_final != null && <> · WRSI final {c.wrsi_final.toFixed(2).replace('.', ',')}</>}
            </span>
            {c.rendement && <span className="text-on-surface-variant">{c.rendement.message}</span>}
          </li>
        ))}
      </ul>
    </Carte>
  )
}

// Saisie et rappel de la campagne en cours, sur la parcelle choisie : la même carte sert à l'hivernage et à la récolte.
// `maPosition` : position actuelle de l'utilisateur, pour placer une nouvelle parcelle.
export default function Campagne({ maPosition, sansParcelle = false }) {
  const { chargement, parcelle, campagne, terminees } = useExploitation()
  const [edition, setEdition] = useState(false)
  const [confirmer, setConfirmer] = useState(false)
  const [erreur, setErreur] = useState('')

  async function terminer() {
    setErreur(await terminerCampagne())
    setConfirmer(false)
  }

  return (
    <>
      {!sansParcelle && <Parcelle position={maPosition} />}
      {chargement === 'ok' && parcelle && (
        <>
          {!campagne || edition ? (
            <Formulaire campagne={campagne} onFini={() => setEdition(false)} />
          ) : (
            <Carte
              titre="Ma campagne"
              droite={
                <button onClick={() => setEdition(true)} className="font-semibold text-primary underline">
                  Modifier
                </button>
              }
            >
              <p className="text-sm">
                {nomCulture(campagne.culture)} · {campagne.variete} ({campagne.cycle} j) · semée le {jourLong(campagne.semis)}
              </p>
              {erreur && <p role="alert" className="text-sm text-danger">{erreur}</p>}
              {confirmer ? (
                <div className="flex flex-col gap-2">
                  <p className="text-sm">Terminer la campagne ? Elle sera rangée dans les campagnes précédentes avec son bilan.</p>
                  <div className="flex gap-2">
                    <button onClick={terminer} className="flex-1 min-h-11 rounded-xl bg-primary text-on-primary text-sm font-semibold">
                      Oui, terminer
                    </button>
                    <button onClick={() => setConfirmer(false)} className="min-h-11 px-4 rounded-xl border border-outline-variant text-sm font-semibold">
                      Non
                    </button>
                  </div>
                </div>
              ) : (
                <button onClick={() => setConfirmer(true)} className="self-start text-sm font-semibold text-on-surface-variant underline">
                  J’ai récolté : terminer la campagne
                </button>
              )}
            </Carte>
          )}
          <Precedentes liste={terminees} />
        </>
      )}
    </>
  )
}