import { useState } from 'react'
import { Carte } from './Cartes.jsx'
import { Formulaire } from './Campagne.jsx'
import {
  choisirParcelle,
  supprimerCampagne,
  supprimerParcelle,
  useExploitation,
} from '../lib/exploitation.js'

const champ = 'min-h-12 rounded-xl bg-white border border-outline-variant px-3 text-sm w-full'
const jour = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
const nomCulture = (c) => (c === 'mil' ? 'Mil' : 'Arachide')

// 1. La parcelle : délimitée sur la carte satellite, modifiable, avec possibilité d'en ajouter une autre.
function MaParcelle({ onTracer }) {
  const ex = useExploitation()
  const [confirmer, setConfirmer] = useState(false)
  const [erreur, setErreur] = useState('')

  if (ex.chargement === 'erreur')
    return (
      <Carte titre="1. Ma parcelle">
        <p role="alert" className="text-sm text-on-surface-variant">{ex.erreur}</p>
        <button onClick={ex.recharger} className="self-start text-sm font-semibold text-primary underline">Réessayer</button>
      </Carte>
    )
  if (ex.parcelles.length === 0)
    return (
      <Carte titre="1. Ma parcelle">
        <p className="text-sm text-on-surface-variant">
          Vous n’avez pas encore de parcelle. Délimitez votre champ sur la carte satellite : les calculs (semis, hivernage, récolte) se feront pour son emplacement.
        </p>
        <button onClick={() => onTracer(null)} className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold">
          Délimiter ma parcelle
        </button>
      </Carte>
    )

  const p = ex.parcelle
  async function supprimer() {
    setErreur(await supprimerParcelle(p.id))
    setConfirmer(false)
  }
  return (
    <Carte titre="1. Ma parcelle">
      <div className="flex flex-col gap-1">
        <label htmlFor="parcelle-demarrer" className="text-xs font-semibold">Parcelle suivie</label>
        <select id="parcelle-demarrer" value={ex.parcelleId ?? ''} onChange={async (e) => setErreur(await choisirParcelle(Number(e.target.value)))} className={champ}>
          {ex.parcelles.map((x) => (
            <option key={x.id} value={x.id}>{x.nom}</option>
          ))}
        </select>
      </div>
      {p && (
        <p className="text-sm text-on-surface-variant">
          {p.contour
            ? `Contour tracé : ${p.surface_ha != null ? `${String(p.surface_ha).replace('.', ',')} ha` : 'surface inconnue'}.`
            : 'Le contour de cette parcelle n’est pas encore tracé.'}
        </p>
      )}
      {erreur && <p role="alert" className="text-sm text-danger">{erreur}</p>}
      <div className="flex flex-wrap gap-2">
        <button onClick={() => onTracer(p)} className="min-h-11 px-4 rounded-xl border border-outline-variant text-sm font-semibold">
          {p?.contour ? 'Modifier le contour' : 'Tracer le contour'}
        </button>
        <button onClick={() => onTracer(null)} className="min-h-11 px-4 rounded-xl border border-outline-variant text-sm font-semibold">
          Nouvelle parcelle
        </button>
      </div>
      {confirmer ? (
        <div className="flex flex-col gap-2">
          <p className="text-sm">Supprimer « {p?.nom} » et toutes ses campagnes ?</p>
          <div className="flex gap-2">
            <button onClick={supprimer} className="flex-1 min-h-11 rounded-xl bg-danger text-on-primary text-sm font-semibold">Oui, supprimer</button>
            <button onClick={() => setConfirmer(false)} className="min-h-11 px-4 rounded-xl border border-outline-variant text-sm font-semibold">Non</button>
          </div>
        </div>
      ) : (
        <button onClick={() => setConfirmer(true)} className="self-start text-sm font-semibold text-on-surface-variant underline">
          Supprimer cette parcelle
        </button>
      )}
    </Carte>
  )
}

// 3. Les campagnes de la parcelle : une campagne relie une parcelle, une culture, une variété et une date de semis.
function MesCampagnes({ onPhase }) {
  const ex = useExploitation()
  const [erreur, setErreur] = useState('')
  const [aSupprimer, setASupprimer] = useState(null)

  if (!ex.parcelle)
    return (
      <Carte titre="Mes campagnes">
        <p className="text-sm text-on-surface-variant">Les campagnes sont rattachées à une parcelle : commencez par la délimiter.</p>
      </Carte>
    )

  async function supprimer(id) {
    setErreur(await supprimerCampagne(id))
    setASupprimer(null)
  }

  return (
    <Carte titre="Mes campagnes" droite={ex.parcelle.nom}>
      {ex.campagnes.length === 0 ? (
        <p className="text-sm text-on-surface-variant">Aucune campagne sur cette parcelle.</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {ex.campagnes.map((c) => (
            <li key={c.id} className="rounded-xl border border-outline-variant p-3 flex flex-col gap-2">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-sm font-semibold">{nomCulture(c.culture)} · {c.variete_nom} ({c.cycle_jours} j)</p>
                  <p className="text-xs text-on-surface-variant">
                    Semée le {jour(c.date_semis)}
                    {c.statut === 'terminee' && c.date_recolte_reelle && ` · récoltée le ${jour(c.date_recolte_reelle)}`}
                  </p>
                </div>
                <span className={`px-2 py-0.5 rounded-md text-xs font-semibold shrink-0 ${c.statut === 'en_cours' ? 'bg-primary-container text-on-primary-container' : 'bg-surface-container text-on-surface-variant'}`}>
                  {c.statut === 'en_cours' ? 'Campagne active' : 'Terminée'}
                </span>
              </div>
              {aSupprimer === c.id ? (
                <div className="flex gap-2">
                  <button onClick={() => supprimer(c.id)} className="flex-1 min-h-10 rounded-xl bg-danger text-on-primary text-sm font-semibold">Oui, supprimer</button>
                  <button onClick={() => setASupprimer(null)} className="min-h-10 px-4 rounded-xl border border-outline-variant text-sm font-semibold">Non</button>
                </div>
              ) : (
                <div className="flex flex-wrap gap-3 items-center">
                  {c.statut === 'en_cours' && (
                    <>
                      <button onClick={() => onPhase('hivernage')} className="text-sm font-semibold text-primary underline">Suivre l’hivernage</button>
                      <button onClick={() => onPhase('recolte')} className="text-sm font-semibold text-primary underline">Préparer la récolte</button>
                    </>
                  )}
                  <button onClick={() => setASupprimer(c.id)} className="text-sm font-semibold text-on-surface-variant underline">Supprimer</button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      {ex.campagne && (
        <p className="text-xs text-on-surface-variant">
          Une parcelle suit une campagne à la fois. Pour en ajouter une autre ici, terminez ou supprimez la campagne active ; sinon, choisissez une autre parcelle (carte « Ma parcelle »).
        </p>
      )}
      {erreur && <p role="alert" className="text-sm text-danger">{erreur}</p>}
    </Carte>
  )
}

// Onglet « Démarrer » : on y vient après « Avant semis ». Parcelle, campagne (culture, variété, date de semis), liste des campagnes.
export default function SectionDemarrer({ onTracer, onPhase }) {
  const ex = useExploitation()
  return (
    <div className="flex flex-col gap-4 xl:grid xl:grid-cols-2 xl:gap-6 xl:items-start">
      <div className="flex flex-col gap-4">
        <MaParcelle onTracer={onTracer} />
        {ex.parcelle && !ex.campagne && <Formulaire key={ex.parcelleId} onFini={() => onPhase('hivernage')} />}
        {ex.parcelle && !ex.campagne && (
          <button onClick={() => onPhase('semis')} className="self-start text-sm font-semibold text-primary underline">
            Voir d’abord les fenêtres de semis
          </button>
        )}
      </div>
      <div className="flex flex-col gap-4">
        <MesCampagnes onPhase={onPhase} />
      </div>
    </div>
  )
}
