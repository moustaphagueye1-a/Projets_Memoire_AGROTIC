import { useState } from 'react'
import { Alertes, ETATS, Icone, Situation } from '../components/Cartes.jsx'
import SatelliteParcelle from '../components/SatelliteParcelle.jsx'
import { NIVEAUX, useVarietesAdaptees } from '../lib/adaptation.js'
import { aujourdhuiIso, useExploitation } from '../lib/exploitation.js'
import { Appel, Personnaliser, WidgetDonnee } from '../components/Widgets.jsx'
import { useBesoins } from '../lib/appels.js'
import { useWidgets } from '../lib/widgets.js'

const RACCOURCIS = [
  { icone: 'grass', label: 'Analyse du semis', onglet: 'analyses', phase: 'semis' },
  { icone: 'rainy', label: 'Pluviométrie', onglet: 'analyses', phase: 'hivernage' },
  { icone: 'landscape', label: 'Sol', onglet: 'analyses', phase: 'semis' },
  { icone: 'agriculture', label: 'Récolte', onglet: 'analyses', phase: 'recolte' },
]

// Carte « Conditions de semis » : une fonction, qui appelle seule ce dont elle a besoin
function CarteSemis({ position, aller }) {
  return (
    <Appel genre="fonction" nom="semis" position={position} titre="Conditions de semis">
      {(semis) => {
        const etat = ETATS[semis.etat] || ETATS.attente
        return (
          <section className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-headline text-[15px] font-semibold">Conditions de semis</h2>
              <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${etat.classe}`}>{etat.badge}</span>
            </div>
            <p className="text-sm text-on-surface-variant">{semis.message}</p>
            <button
              onClick={() => aller('analyses', 'semis')}
              className="min-h-11 rounded-xl bg-primary text-on-primary text-sm font-semibold flex items-center justify-center gap-2"
            >
              <Icone nom="bar_chart" className="text-[18px]" /> Voir l’analyse
            </button>
          </section>
        )
      }}
    </Appel>
  )
}

// Annonce des variétés adaptées à la zone, puis rappel de la campagne : c'est l'entrée du parcours semis, hivernage, récolte.
function CarteCampagne({ aller }) {
  const { parcelle, campagne, varieteChoisie } = useExploitation()
  const { valeur } = useVarietesAdaptees(parcelle)
  if (!parcelle) return null
  const liste = valeur?.varietes || []
  const choisie = liste.find((v) => v.id === (campagne?.varieteId ?? varieteChoisie))
  const bouton = 'min-h-11 rounded-xl bg-primary text-on-primary text-sm font-semibold flex items-center justify-center gap-2'

  if (campagne) {
    const jour = Math.max(0, Math.round((new Date(`${aujourdhuiIso()}T12:00:00`) - new Date(`${campagne.semis}T12:00:00`)) / 86400000))
    return (
      <section className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3">
        <h2 className="font-headline text-[15px] font-semibold">Ma campagne</h2>
        <p className="text-sm">
          Arachide {campagne.variete} · jour {jour} sur {campagne.cycle}
        </p>
        <div className="grid grid-cols-2 gap-2">
          <button onClick={() => aller('analyses', 'hivernage')} className={bouton}>Hivernage</button>
          <button onClick={() => aller('analyses', 'recolte')} className="min-h-11 rounded-xl border border-outline-variant text-sm font-semibold">Récolte</button>
        </div>
      </section>
    )
  }
  if (choisie) {
    return (
      <section className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3">
        <h2 className="font-headline text-[15px] font-semibold">Variété choisie : {choisie.nom}</h2>
        <p className="text-sm text-on-surface-variant">Indiquez votre date de semis pour suivre l’hivernage et la récolte.</p>
        <button onClick={() => aller('analyses', 'semis')} className={bouton}>Continuer</button>
      </section>
    )
  }
  const retenues = liste.filter((v) => v.niveau === 'adaptee').slice(0, 3)
  return (
    <section className="bg-surface-container-lowest border border-secondary-green rounded-2xl p-4 flex flex-col gap-3">
      <h2 className="font-headline text-[15px] font-semibold">Variétés adaptées à votre zone</h2>
      {retenues.length > 0 ? (
        <ul className="flex flex-col gap-1.5">
          {retenues.map((v) => (
            <li key={v.id} className="flex items-center justify-between gap-2 text-sm">
              <span className="font-semibold">{v.nom} <span className="font-normal text-on-surface-variant">({v.cycle_max} j)</span></span>
              <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${NIVEAUX[v.niveau].classe}`}>{NIVEAUX[v.niveau].texte}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-on-surface-variant">Comparez les variétés du catalogue pour votre parcelle.</p>
      )}
      <button onClick={() => aller('analyses', 'semis')} className={bouton}>Choisir ma variété</button>
    </section>
  )
}

function SituationAgricole({ position }) {
  const { donnees, fonctions } = useBesoins('situation', position)
  return <Situation pluvio={donnees.pluviometrie} semis={fonctions.semis} />
}

// Accueil : le tableau de bord de l'utilisateur, puis les fonctions de l'application.
export default function Accueil({ user, position, lieu, alertes, aller, onChanger, onTracer }) {
  const prenom = user.prenom || user.email
  const { choisis, basculer } = useWidgets()
  const [reglage, setReglage] = useState(false)

  return (
    <div className="max-w-2xl lg:max-w-7xl 2xl:max-w-[96rem] mx-auto px-4 lg:px-8 pt-4 lg:pt-8 pb-24 lg:pb-10 flex flex-col gap-4 xl:grid xl:grid-cols-12 xl:gap-6 xl:items-start">
      <header className="flex items-center justify-between gap-3 xl:col-span-12">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-11 h-11 rounded-full bg-primary text-on-primary flex items-center justify-center font-bold shrink-0 uppercase">
            {prenom[0]}
          </div>
          <div className="min-w-0">
            <h1 className="font-headline text-lg font-semibold truncate">Bonjour, {prenom}</h1>
            <p className="flex items-center gap-1 text-xs text-on-surface-variant">
              <Icone nom="location_on" className="text-[15px] text-secondary-green" />
              <span className="truncate">{lieu}</span>
              <button onClick={onChanger} className="ml-1 font-semibold text-primary underline shrink-0">
                Changer
              </button>
            </p>
          </div>
        </div>
        <button
          onClick={() => aller('alertes')}
          aria-label={`Alertes (${alertes.length})`}
          className="relative w-11 h-11 rounded-full bg-surface-container-lowest border border-outline-variant flex items-center justify-center shrink-0"
        >
          <Icone nom="notifications" />
          {alertes.length > 0 && <span className="absolute top-2.5 right-2.5 w-2.5 h-2.5 rounded-full bg-danger" />}
        </button>
      </header>

      {/* Tableau de bord : seulement les données que l'utilisateur a choisies */}
      <section aria-label="Mon tableau de bord" className="flex flex-col gap-4 xl:col-span-7">
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-headline text-[15px] font-semibold">Mon tableau de bord</h2>
          <button
            onClick={() => setReglage(!reglage)}
            aria-expanded={reglage}
            className="min-h-9 px-3 rounded-lg border border-outline-variant text-sm font-semibold flex items-center gap-1.5"
          >
            <Icone nom="tune" className="text-[18px]" /> Personnaliser
          </button>
        </div>

        {reglage && <Personnaliser choisis={choisis} onBasculer={basculer} onFermer={() => setReglage(false)} />}

        {choisis.length === 0 && (
          <p className="text-sm text-on-surface-variant bg-surface-container rounded-xl p-3">
            Aucune donnée affichée. Choisissez la météo, la pluviométrie, le sol ou le climat NASA avec « Personnaliser ».
          </p>
        )}
        {choisis.map((type) => (
          <WidgetDonnee key={type} type={type} position={position} />
        ))}

        <SatelliteParcelle onTracer={onTracer} />
      </section>

      {/* Colonne de droite sur grand écran (1280 px et plus) ; sur téléphone, la suite de la page, dans le même ordre */}
      <div className="flex flex-col gap-4 xl:col-span-5">
        <CarteCampagne aller={aller} />
        <CarteSemis position={position} aller={aller} />

        <button
          onClick={() => aller('assistant')}
          className="text-left bg-surface-container-lowest border border-secondary-green rounded-2xl p-3 flex items-center gap-3"
        >
          <span className="w-10 h-10 rounded-xl bg-primary text-on-primary flex items-center justify-center shrink-0">
            <Icone nom="psychiatry" />
          </span>
          <span className="flex-1 min-w-0">
            <span className="flex items-center gap-2 text-sm font-semibold">
              Agri-Assistant
              <span className="px-1.5 rounded bg-primary text-on-primary text-[10px]">IA</span>
            </span>
            <span className="block text-xs text-on-surface-variant">Posez vos questions sur vos cultures et sols</span>
          </span>
          <Icone nom="chevron_right" className="text-on-surface-variant" />
        </button>

        <SituationAgricole position={position} />

        <section className="flex flex-col gap-2">
          <h2 className="font-headline text-[15px] font-semibold">Accès rapide</h2>
          <div className="grid grid-cols-2 gap-2">
            {RACCOURCIS.map((r) => (
              <button
                key={r.label}
                onClick={() => aller(r.onglet, r.phase)}
                className="min-h-14 bg-surface-container-lowest border border-outline-variant rounded-xl px-3 flex items-center gap-3 text-sm font-semibold text-left"
              >
                <span className="w-9 h-9 rounded-lg bg-primary-container text-secondary-green flex items-center justify-center shrink-0">
                  <Icone nom={r.icone} className="text-[20px]" />
                </span>
                {r.label}
              </button>
            ))}
          </div>
        </section>

        <div className="flex flex-col gap-2">
          <Alertes liste={alertes.slice(0, 2)} />
          {alertes.length > 2 && (
            <button onClick={() => aller('alertes')} className="self-end text-sm font-semibold text-primary underline">
              Tout voir
            </button>
          )}
        </div>
      </div>
    </div>
  )
}