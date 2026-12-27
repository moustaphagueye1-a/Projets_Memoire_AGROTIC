import { createPortal } from 'react-dom'
import { Icone } from './Cartes.jsx'
import { Fiche } from './ChoixVariete.jsx'
import { ZONES, jourMoisTexte } from '../lib/adaptation.js'
import { nomCulture } from '../lib/cultures.js'

// Tuile d'un chiffre clé. Une valeur absente reste grise.
function Chiffre({ icone, label, valeur }) {
  return (
    <div className={`rounded-2xl border border-outline-variant p-4 flex flex-col justify-between gap-3 ${valeur ? 'bg-surface-container-lowest' : 'bg-surface-container-low'}`}>
      <span className="flex items-center gap-2 text-xs text-on-surface-variant">
        <Icone nom={icone} className="text-[18px]" />
        {label}
      </span>
      <span className={valeur ? 'text-[15px] font-semibold' : 'text-sm text-on-surface-variant'}>{valeur || 'Non renseignée'}</span>
    </div>
  )
}

// Page d'une variété, affichée par-dessus la liste (qui garde ses filtres et sa position).
export default function FicheVariete({ v, choisie, onChoisir, onRetour }) {
  const n = ZONES[v.zone_statut] || ZONES.inconnue
  const alerte = v.zone_statut === 'non_citee'
  const cycle = `${v.cycle_min === v.cycle_max ? v.cycle_max : `${v.cycle_min} à ${v.cycle_max}`} jours`
  const secheresse = /non renseign/i.test(v.resistance_libelle) ? '' : v.resistance_libelle
  const raisons = v.raisons.filter((r) => !v.dernier_semis || !/^(À Kaolack|Pour votre parcelle), un semis/.test(r))
  const particulier =
    v.culture === 'mais'
      ? { icone: 'height', label: 'Hauteur de la plante', valeur: v.hauteur_cm && `${v.hauteur_cm} cm` }
      : v.culture === 'mil' || v.culture === 'sorgho'
        ? { icone: 'eco', label: v.culture === 'mil' ? 'Floraison à 50 %' : 'Panicules à 50 %', valeur: v.floraison_50 && `${v.floraison_50} jours après semis` }
        : { icone: 'opacity', label: 'Teneur en huile', valeur: v.teneur_huile }

  return createPortal(
    <div role="dialog" aria-modal="true" aria-label={`Fiche ${v.nom}`} className="fixed inset-0 z-50 bg-surface overflow-y-auto overscroll-contain lg:bg-on-surface/40 lg:p-8 lg:flex">
      <div className="mx-auto max-w-md md:max-w-2xl min-h-full flex flex-col lg:w-full lg:max-w-4xl lg:min-h-0 lg:m-auto lg:bg-surface lg:rounded-3xl lg:shadow-xl">
        <header className="flex items-start gap-3 px-4 py-4 border-b border-outline-variant lg:px-6">
          <button onClick={onRetour} aria-label="Retour à la liste" className="size-11 shrink-0 rounded-xl border border-outline-variant bg-surface-container-lowest">
            <Icone nom="arrow_back" className="text-[20px]" />
          </button>
          <div className="min-w-0 flex flex-col items-start gap-1">
            <h2 className="font-headline text-xl font-bold">{v.nom}</h2>
            <p className="text-sm text-on-surface-variant">{nomCulture(v.culture)} · {cycle}</p>
            <span className={`mt-1 px-3 py-1 rounded-full text-xs font-semibold ${n.classe}`}>{n.texte}</span>
          </div>
        </header>

        <div className="flex-1 flex flex-col gap-3 p-4 lg:grid lg:grid-cols-2 lg:items-start lg:gap-4 lg:p-6">
          <section className={`rounded-2xl border p-4 flex flex-col gap-2 ${alerte ? 'border-warning bg-warning-container text-on-warning-container' : 'border-outline-variant bg-surface-container-lowest'}`}>
            <h3 className="flex items-center gap-2 text-[15px] font-semibold">
              <Icone nom={alerte ? 'warning' : 'check_circle'} className={`text-[20px] ${alerte ? '' : 'text-secondary-green'}`} />
              {alerte ? 'À vérifier avant de choisir' : 'Pourquoi cette variété ?'}
            </h3>
            {raisons.map((r) => (
              <p key={r} className="text-sm">{r}</p>
            ))}
            {v.dernier_semis && (
              <p className="flex justify-between gap-3 rounded-xl bg-surface-container-low text-on-surface px-3 py-3 text-sm">
                <span className="text-on-surface-variant">Dernier semis conseillé</span>
                <strong>{jourMoisTexte(v.dernier_semis)}</strong>
              </p>
            )}
          </section>

          <div className="grid grid-cols-2 gap-3 lg:self-stretch">
            <Chiffre icone="schedule" label="Cycle" valeur={cycle} />
            <Chiffre icone="agriculture" label="Rendement potentiel" valeur={v.rendement_potentiel_grains || v.rendement_graines} />
            <Chiffre {...particulier} />
            <Chiffre icone="water_drop" label="Sécheresse" valeur={secheresse} />
          </div>

          <details className="group rounded-2xl border border-outline-variant bg-surface-container-lowest p-4 text-sm lg:col-span-2">
            <summary className="flex items-center justify-between cursor-pointer list-none font-semibold">
              Toutes les caractéristiques
              <Icone nom="expand_more" className="text-[20px] group-open:rotate-180" />
            </summary>
            <Fiche v={v} />
          </details>
          <p className="text-xs text-center text-on-surface-variant lg:col-span-2">Source : catalogue officiel des variétés</p>
        </div>

        <div className="sticky bottom-0 bg-surface border-t border-outline-variant p-4 pb-[calc(1rem+env(safe-area-inset-bottom))] lg:rounded-b-3xl lg:flex lg:justify-end lg:px-6">
          <button
            onClick={() => onChoisir(v.id)}
            disabled={choisie}
            className={`w-full lg:w-72 min-h-12 rounded-xl flex items-center justify-center gap-2 text-sm font-semibold ${choisie ? 'bg-primary-container text-on-primary-container' : 'bg-primary text-on-primary'}`}
          >
            <Icone nom="check_circle" className="text-[18px]" />
            {choisie ? 'Variété choisie' : 'Choisir cette variété'}
          </button>
        </div>
      </div>
    </div>,
    document.body,
  )
}
