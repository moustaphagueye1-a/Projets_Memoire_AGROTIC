import { useState } from 'react'
import { Carte } from './Cartes.jsx'
import { ajouterParcelle, choisirParcelle, supprimerParcelle, useExploitation } from '../lib/exploitation.js'

const champ = 'min-h-12 rounded-xl bg-white border border-outline-variant px-3 text-sm w-full'
const coord = (n) => n.toFixed(3).replace('.', ',')

function Creation({ position, premiere, nbParcelles, onFini }) {
  const [nom, setNom] = useState(premiere ? 'Mon champ' : `Parcelle ${nbParcelles + 1}`)
  const [erreur, setErreur] = useState('')
  const [occupe, setOccupe] = useState(false)

  async function envoyer(e) {
    e.preventDefault()
    if (!position) return setErreur('Position inconnue : autorisez la localisation sur l’accueil, puis revenez ici.')
    setOccupe(true)
    const message = await ajouterParcelle(nom.trim(), position.lat, position.lon)
    setOccupe(false)
    if (message) setErreur(message)
    else onFini()
  }

  return (
    <form onSubmit={envoyer} className="flex flex-col gap-3">
      <p className="text-sm text-on-surface-variant">
        {premiere
          ? 'Créez votre première parcelle : les analyses (hivernage, récolte) seront calculées pour son emplacement.'
          : 'La nouvelle parcelle sera placée là où vous êtes.'}
      </p>
      <div className="flex flex-col gap-1">
        <label htmlFor="nom-parcelle" className="text-xs font-semibold">Nom de la parcelle</label>
        <input id="nom-parcelle" required maxLength={100} value={nom} onChange={(e) => setNom(e.target.value)} className={champ} />
      </div>
      <p className="text-sm text-on-surface-variant">
        {position
          ? `Emplacement : votre position actuelle (${coord(position.lat)} ; ${coord(position.lon)}, à 100 m près).`
          : 'Emplacement : votre position n’est pas connue.'}
      </p>
      {erreur && <p role="alert" className="text-sm text-danger">{erreur}</p>}
      <div className="flex gap-2">
        <button disabled={occupe} className="flex-1 min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold disabled:opacity-50">
          {occupe ? 'Création…' : 'Créer la parcelle'}
        </button>
        {!premiere && (
          <button type="button" onClick={onFini} className="min-h-12 px-4 rounded-xl border border-outline-variant text-sm font-semibold">
            Annuler
          </button>
        )}
      </div>
    </form>
  )
}

// Les parcelles de l'agriculteur (en base) : choix de la parcelle suivie, ajout, suppression.
// `position` est la position actuelle de l'utilisateur : elle sert à placer une nouvelle parcelle.
export default function Parcelle({ position }) {
  const ex = useExploitation()
  const [ajout, setAjout] = useState(false)
  const [confirmer, setConfirmer] = useState(false)
  const [erreur, setErreur] = useState('')

  if (ex.chargement === 'attente' || ex.chargement === 'chargement')
    return (
      <Carte titre="Mon champ">
        <p className="text-sm text-on-surface-variant">Chargement de vos parcelles…</p>
      </Carte>
    )
  if (ex.chargement === 'erreur')
    return (
      <Carte titre="Mon champ">
        <p role="alert" className="text-sm text-on-surface-variant">{ex.erreur}</p>
        <button onClick={ex.recharger} className="self-start text-sm font-semibold text-primary underline">Réessayer</button>
      </Carte>
    )

  if (ex.parcelles.length === 0 || ajout)
    return (
      <Carte titre={ex.parcelles.length === 0 ? 'Ma première parcelle' : 'Nouvelle parcelle'}>
        <Creation position={position} premiere={ex.parcelles.length === 0} nbParcelles={ex.parcelles.length} onFini={() => setAjout(false)} />
      </Carte>
    )

  async function changer(e) {
    setErreur(await choisirParcelle(Number(e.target.value)))
  }
  async function supprimer() {
    setErreur(await supprimerParcelle(ex.parcelle.id))
    setConfirmer(false)
  }

  return (
    <Carte
      titre="Mon champ"
      droite={
        <button onClick={() => setAjout(true)} className="font-semibold text-primary underline">
          Ajouter
        </button>
      }
    >
      <div className="flex flex-col gap-1">
        <label htmlFor="parcelle" className="text-xs font-semibold">Parcelle suivie</label>
        <select id="parcelle" value={ex.parcelleId ?? ''} onChange={changer} className={champ}>
          {ex.parcelles.map((p) => (
            <option key={p.id} value={p.id}>{p.nom}</option>
          ))}
        </select>
      </div>
      {ex.parcelle && <p className="text-sm text-on-surface-variant">Emplacement : {coord(ex.parcelle.latitude)} ; {coord(ex.parcelle.longitude)}</p>}
      {erreur && <p role="alert" className="text-sm text-danger">{erreur}</p>}
      {confirmer ? (
        <div className="flex flex-col gap-2">
          <p className="text-sm">Supprimer « {ex.parcelle?.nom} » et toutes ses campagnes ?</p>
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