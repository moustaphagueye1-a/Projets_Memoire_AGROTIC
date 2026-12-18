import { useCallback, useEffect, useState } from 'react'
import { getSatellite } from '../api.js'
import { choisirParcelle, useExploitation } from '../lib/exploitation.js'
import { Carte } from './Cartes.jsx'

const memoire = new Map() // évite de redemander les images à chaque changement d'onglet
const DUREE_MS = 45 * 60 * 1000 // les liens d'images expirent

const jourMois = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`
const virgule = (n) => n.toFixed(2).replace('.', ',')

function useSatellite(parcelle) {
  const cle = parcelle?.contour ? `${parcelle.id}:${JSON.stringify(parcelle.contour)}` : null
  const [etat, setEtat] = useState({})
  const [essai, setEssai] = useState(0)

  useEffect(() => {
    if (!cle) return
    const garde = memoire.get(cle)
    if (garde && Date.now() - garde.quand < DUREE_MS) return setEtat({ cle, valeur: garde.valeur })
    let actif = true
    setEtat({ cle })
    getSatellite(parcelle.id)
      .then((valeur) => {
        if (!valeur.ok) throw new Error(valeur.erreur)
        memoire.set(cle, { valeur, quand: Date.now() })
        if (actif) setEtat({ cle, valeur })
      })
      .catch((e) => actif && setEtat({ cle, erreur: e.message }))
    return () => {
      actif = false
    }
  }, [cle, essai]) // eslint-disable-line react-hooks/exhaustive-deps

  const recharger = useCallback(() => {
    memoire.delete(cle)
    setEssai((n) => n + 1)
  }, [cle])

  return { ...(etat.cle === cle ? etat : {}), recharger }
}

// Courbe du NDVI : l'axe horizontal respecte l'écart réel entre les dates
function Courbe({ serie }) {
  const L = 320
  const H = 130
  const jours = serie.map((p) => Date.parse(p.date) / 86400000)
  const x = (i) => 28 + ((jours[i] - jours[0]) / (jours.at(-1) - jours[0] || 1)) * (L - 40)
  const max = Math.max(0.8, ...serie.map((p) => p.ndvi))
  const y = (v) => H - 20 - (Math.max(v, 0) / max) * (H - 30)
  return (
    <svg viewBox={`0 0 ${L} ${H}`} className="w-full" role="img" aria-label={`NDVI du ${jourMois(serie[0].date)} au ${jourMois(serie.at(-1).date)}`}>
      {[0, 0.2, 0.4, 0.6, 0.8].map((v) => (
        <g key={v}>
          <line x1="28" x2={L - 8} y1={y(v)} y2={y(v)} stroke="#DCE5DA" />
          <text x="0" y={y(v) + 3} fontSize="9" fill="#647067">{String(v).replace('.', ',')}</text>
        </g>
      ))}
      <polyline points={serie.map((p, i) => `${x(i)},${y(p.ndvi)}`).join(' ')} fill="none" stroke="#16A34A" strokeWidth="2" />
      {serie.map((p, i) => (
        <circle key={p.date} cx={x(i)} cy={y(p.ndvi)} r="3" fill="#14532D">
          <title>{`${jourMois(p.date)} : ${virgule(p.ndvi)}`}</title>
        </circle>
      ))}
      <text x="28" y={H - 4} fontSize="9" fill="#647067">{jourMois(serie[0].date)}</text>
      <text x={L - 8} y={H - 4} fontSize="9" fill="#647067" textAnchor="end">{jourMois(serie.at(-1).date)}</text>
    </svg>
  )
}

// Variation par rapport à la dernière image vieille d'au moins 14 jours
function variation(serie) {
  const fin = serie.at(-1)
  const avant = serie.findLast((p) => Date.parse(fin.date) - Date.parse(p.date) >= 14 * 86400000)
  if (!avant) return null
  const ecart = fin.ndvi - avant.ndvi
  return `${ecart >= 0 ? '+' : ''}${virgule(ecart)} depuis le ${jourMois(avant.date)}`
}

function Vue({ src, titre }) {
  return (
    <figure className="relative">
      <img src={src} alt={`${titre} de la parcelle`} className="w-full rounded-xl border border-outline-variant" />
      <figcaption className="absolute top-2 left-2 px-2 py-0.5 rounded-md bg-white text-xs font-semibold">{titre}</figcaption>
    </figure>
  )
}

export default function SatelliteParcelle({ onTracer }) {
  const { parcelle, parcelles } = useExploitation()
  const { valeur, erreur, recharger } = useSatellite(parcelle)

  return (
    <Carte
      titre="Ma parcelle vue par satellite"
      droite={
        <button onClick={() => onTracer(parcelle)} className="font-semibold text-primary underline">
          {parcelle?.contour ? 'Modifier le contour' : 'Tracer le contour'}
        </button>
      }
    >
      {parcelles.length > 1 && (
        <select
          aria-label="Parcelle affichée"
          value={parcelle?.id ?? ''}
          onChange={(e) => choisirParcelle(Number(e.target.value))}
          className="min-h-11 px-3 rounded-xl bg-white border border-outline-variant text-sm"
        >
          {parcelles.map((p) => (
            <option key={p.id} value={p.id}>{p.nom}</option>
          ))}
        </select>
      )}

      {!parcelle?.contour ? (
        <p className="text-sm text-on-surface-variant">Tracez le contour de votre champ pour voir son image satellite et son NDVI.</p>
      ) : (
        <>
          <p className="text-sm text-on-surface-variant">
            {parcelle.nom} · {virgule(parcelle.surface_ha)} ha
            {valeur && ` · image Sentinel-2 du ${jourMois(valeur.date)}`}
          </p>

          {erreur ? (
            <>
              <p role="alert" className="text-sm text-on-surface-variant">{erreur}</p>
              <button onClick={recharger} className="self-start text-sm font-semibold text-primary underline">Réessayer</button>
            </>
          ) : !valeur ? (
            <p className="text-sm text-on-surface-variant">Recherche des images satellite…</p>
          ) : (
            <>
              <div className="grid grid-cols-2 gap-2">
                <Vue src={valeur.image_couleurs} titre="Satellite" />
                <Vue src={valeur.image_ndvi} titre="NDVI" />
              </div>
              <div className="flex items-center gap-2 text-xs text-on-surface-variant">
                <span>0,1 sol nu</span>
                <span className="flex-1 h-2 rounded-full" style={{ background: 'linear-gradient(90deg,#d7191c,#fdae61,#ffd700,#a6d96a,#1a9641)' }} />
                <span>0,8 dense</span>
              </div>
              <div className="flex items-baseline justify-between gap-2">
                <h3 className="text-sm font-semibold">NDVI moyen : {virgule(valeur.ndvi)}</h3>
                <span className="text-xs text-on-surface-variant">{variation(valeur.serie)}</span>
              </div>
              <Courbe serie={valeur.serie} />
            </>
          )}
        </>
      )}
    </Carte>
  )
}