import { DONNEES } from '../lib/catalogue.js'
import { useAppel } from '../lib/appels.js'
import { Carte, Icone, Meteo, Nasa, Pluies, Previsions, Sol } from './Cartes.jsx'

// Appelle une donnée (ou une fonction) et affiche son état : chargement, panne avec « Réessayer », ou le contenu.
// C'est le seul endroit où un écran déclenche la demande : sans <Appel>, rien n'est demandé.
export function Appel({ genre = 'donnee', nom, position, params, titre, integre = false, children }) {
  const { valeur, erreur, chargement, recharger } = useAppel(genre, nom, position, params)
  const panne = erreur || (valeur && !valeur.ok ? valeur.erreur || 'Données indisponibles pour le moment.' : '')

  if (chargement) {
    return (
      <Carte titre={titre || DONNEES[nom]?.titre || ''} integre={integre}>
        <p className="text-sm text-on-surface-variant">Chargement…</p>
      </Carte>
    )
  }
  if (panne) {
    return (
      <Carte titre={titre || DONNEES[nom]?.titre || ''} integre={integre}>
        <p role="alert" className="text-sm text-on-surface-variant">{panne}</p>
        <button onClick={recharger} className="self-start text-sm font-semibold text-primary underline">
          Réessayer
        </button>
      </Carte>
    )
  }
  return valeur ? children(valeur) : null
}

// Présentation de chaque donnée générale
const RENDU = {
  meteo: (d) => (
    <>
      <Meteo meteo={d} jour={d.date} />
      <Previsions meteo={d} />
    </>
  ),
  pluviometrie: (d) => <Pluies pluvio={d} />,
  sol: (d) => <Sol sol={d} />,
  nasa: (d) => <Nasa nasa={d} />,
}

export function WidgetDonnee({ type, position }) {
  return (
    <Appel nom={type} position={position}>
      {RENDU[type]}
    </Appel>
  )
}

// Choix des données affichées sur le tableau de bord
export function Personnaliser({ choisis, onBasculer, onFermer }) {
  return (
    <section
      aria-label="Personnaliser le tableau de bord"
      className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-headline text-[15px] font-semibold">Données à afficher</h2>
          <p className="text-xs text-on-surface-variant">
            Une donnée n’est demandée que si vous l’affichez ou si une fonction en a besoin.
          </p>
        </div>
        <button onClick={onFermer} className="text-sm font-semibold text-primary underline shrink-0">
          Terminé
        </button>
      </div>
      <ul className="flex flex-col divide-y divide-outline-variant">
        {Object.entries(DONNEES).map(([id, d]) => (
          <li key={id}>
            <label className="py-2.5 flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={choisis.includes(id)}
                onChange={() => onBasculer(id)}
                className="w-5 h-5 accent-primary shrink-0"
              />
              <Icone nom={d.icone} className="text-secondary-green text-[22px]" />
              <span className="min-w-0">
                <span className="text-sm font-semibold block">{d.titre}</span>
                <span className="text-xs text-on-surface-variant block">{d.description}</span>
              </span>
            </label>
          </li>
        ))}
      </ul>
    </section>
  )
}