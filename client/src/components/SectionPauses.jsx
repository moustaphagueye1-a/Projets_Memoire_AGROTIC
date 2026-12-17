import { useEffect, useState } from 'react'
import { getPauses, getVarietes } from '../api.js'
import { Carte, fr, jourMois } from './Cartes.jsx'

const CLE = 'parcelle_arachide'
const lire = () => {
  try {
    return JSON.parse(localStorage.getItem(CLE)) || {}
  } catch {
    return {}
  }
}

const COULEURS = {
  aucune: 'bg-primary-container text-on-primary-container',
  attention: 'bg-warning-container text-on-warning-container',
  alerte: 'bg-danger-container text-on-danger-container',
  cycle_termine: 'bg-surface-container text-on-surface-variant',
}
const TITRES = { aucune: 'Pas de manque', attention: 'Attention', alerte: 'Alerte', cycle_termine: 'Cycle terminé' }

// Réserve d'eau du sol, avec le seuil sous lequel la plante commence à souffrir
function Reserve({ s }) {
  const part = (v) => `${Math.max(0, Math.min(100, (v / s.taw) * 100))}%`
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-baseline justify-between text-sm">
        <span>Eau disponible pour la plante</span>
        <span className="font-semibold tabular-nums">
          {fr(s.reserve)} mm <span className="font-normal text-on-surface-variant">sur {fr(s.taw)} mm</span>
        </span>
      </div>
      <div
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={Math.round(s.taw)}
        aria-valuenow={Math.round(s.reserve)}
        aria-label="Eau disponible dans le sol"
        className="relative h-2.5 rounded-full bg-surface-container overflow-hidden"
      >
        <div className={`h-full ${s.ks < 1 ? 'bg-danger' : 'bg-secondary-green'}`} style={{ width: part(s.reserve) }} />
        <div className="absolute top-0 h-full w-0.5 bg-on-surface" style={{ left: part(s.seuil_stress) }} />
      </div>
      <p className="text-xs text-on-surface-variant">
        Le trait marque le niveau sous lequel la plante manque d’eau ({fr(s.seuil_stress)} mm).
      </p>
    </div>
  )
}

export default function SectionPauses({ position }) {
  const [varietes, setVarietes] = useState([])
  const [saisie, setSaisie] = useState(lire)
  const [etat, setEtat] = useState({ chargement: false, erreur: '', valeur: null })
  const aujourdhui = new Date().toISOString().slice(0, 10)

  useEffect(() => {
    getVarietes()
      .then((r) => setVarietes(r.varietes))
      .catch((e) => setEtat((x) => ({ ...x, erreur: e.message })))
  }, [])

  const complet = !!(saisie.variete && saisie.semis)
  useEffect(() => {
    if (!complet) return
    let actif = true
    setEtat({ chargement: true, erreur: '', valeur: null })
    getPauses(position.lat, position.lon, saisie.variete, saisie.semis)
      .then((v) => actif && setEtat({ chargement: false, erreur: v.ok ? '' : v.erreur, valeur: v.ok ? v : null }))
      .catch((e) => actif && setEtat({ chargement: false, erreur: e.message, valeur: null }))
    return () => {
      actif = false
    }
  }, [position, saisie.variete, saisie.semis, complet])

  function changer(champ, valeur) {
    const suite = { ...saisie, [champ]: valeur }
    setSaisie(suite)
    try {
      localStorage.setItem(CLE, JSON.stringify(suite))
    } catch {
      /* stockage indisponible : la saisie reste valable pour cette visite */
    }
  }

  const v = etat.valeur
  const choisie = varietes.find((x) => x.nom === saisie.variete)

  return (
    <Carte titre="Manque d’eau de l’arachide">
      <div className="grid grid-cols-2 gap-3">
        <label className="flex flex-col gap-1 text-sm font-semibold">
          Variété
          <select
            value={saisie.variete || ''}
            onChange={(e) => changer('variete', e.target.value)}
            className="min-h-11 rounded-xl border border-outline-variant bg-surface-container-lowest px-2 font-normal"
          >
            <option value="">Choisir…</option>
            {varietes.map((x) => (
              <option key={x.nom} value={x.nom}>
                {x.nom} ({x.cycle_max} j)
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm font-semibold">
          Date de semis
          <input
            type="date"
            value={saisie.semis || ''}
            min={`${new Date().getFullYear()}-05-01`}
            max={aujourdhui}
            onChange={(e) => changer('semis', e.target.value)}
            className="min-h-11 rounded-xl border border-outline-variant bg-surface-container-lowest px-2 font-normal"
          />
        </label>
      </div>
      {choisie && (
        <p className="text-xs text-on-surface-variant">
          Cycle retenu : {choisie.cycle_max} jours.
          {choisie.resistance_secheresse === 'présente' && ' Variété résistante à la sécheresse.'}
        </p>
      )}

      {!complet && (
        <p className="text-sm text-on-surface-variant">Choisissez la variété et la date de semis pour suivre votre champ.</p>
      )}
      {etat.chargement && <p className="text-sm text-on-surface-variant">Calcul en cours…</p>}
      {etat.erreur && (
        <p role="alert" className="text-sm text-danger">
          {etat.erreur}
        </p>
      )}

      {v && (
        <>
          <div className={`rounded-xl p-3 flex flex-col gap-0.5 ${COULEURS[v.alerte.etat]}`}>
            <span className="text-sm font-semibold">{TITRES[v.alerte.etat]}</span>
            <span className="text-sm">{v.alerte.message}</span>
          </div>
          {v.situation ? (
            <>
              <p className="text-sm text-on-surface-variant">
                Jour {v.situation.jas} après semis, stade « {v.situation.stade} ». Récolte prévue vers le{' '}
                {jourMois(v.recolte_prevue)}.
              </p>
              <Reserve s={v.situation} />
            </>
          ) : (
            <p className="text-sm text-on-surface-variant">
              {v.alerte.jours_stress} jour(s) de manque d’eau pendant le cycle, dont{' '}
              {v.alerte.jours_stress_periode_sensible} en période sensible.
            </p>
          )}
          <p className="text-xs text-on-surface-variant pt-3 border-t border-outline-variant">
            Estimation par bilan hydrique FAO-56 : {v.parametres.source_meteo}, sol de{' '}
            {fr(v.parametres.reserve_utile, 0)} mm par mètre ({v.parametres.source_sol}), ruissellement CN{' '}
            {v.parametres.cn} ({v.parametres.source_cn}). Non validée par des mesures de terrain : indicative.
          </p>
        </>
      )}
    </Carte>
  )
}
