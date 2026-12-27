import Campagne from './Campagne.jsx'
import Etapes from './Etapes.jsx'
import { Appel } from './Widgets.jsx'
import { Carte, Icone, fr, jourMois } from './Cartes.jsx'
import { useBesoins } from '../lib/appels.js'
import { aujourdhuiIso, paramsCampagne, useExploitation, useRecolte } from '../lib/exploitation.js'
import { nomCulture } from '../lib/cultures.js'

const jourLong = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })
const jourCourt = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric' })
const ecartJours = (a, b) => Math.round((new Date(`${a}T12:00:00`) - new Date(`${b}T12:00:00`)) / 86400000)

const BON = 'bg-primary-container text-on-primary-container'
const ATTENTION = 'bg-warning-container text-on-warning-container'
const NEUTRE = 'bg-surface-container text-on-surface-variant'

// Étiquette de l'état : le statut (croissance, approche, cycle atteint) et le niveau viennent de Django.
function etiquette(r) {
  if (r.statut === 'maturite') return { texte: 'Cycle atteint', classe: r.niveau === 'bon' ? BON : ATTENTION }
  if (r.statut === 'approche') return { texte: 'Récolte proche', classe: NEUTRE }
  return { texte: 'En croissance', classe: NEUTRE }
}

// ---------------------------------------------------------------- résultat

function Avancement({ campagne, avance }) {
  const ecoule = Math.max(0, ecartJours(aujourdhuiIso(), campagne.semis))
  const pct = Math.min(100, (ecoule / campagne.cycle) * 100)
  const depasse = ecoule - campagne.cycle
  const debutApproche = ((campagne.cycle - avance) / campagne.cycle) * 100
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex justify-between text-xs text-on-surface-variant">
        <span>Semis le {jourMois(campagne.semis)}</span>
        <span className="font-semibold text-on-surface">
          {depasse > 0 ? `Cycle terminé depuis ${depasse} jour${depasse > 1 ? 's' : ''}` : `Jour ${ecoule} sur ${campagne.cycle}`}
        </span>
      </div>
      <div
        role="progressbar"
        aria-label="Avancement du cycle"
        aria-valuemin={0}
        aria-valuemax={campagne.cycle}
        aria-valuenow={Math.min(ecoule, campagne.cycle)}
        className="relative h-2.5 rounded-full bg-surface-container overflow-hidden"
      >
        <div className="absolute inset-y-0 bg-warning-container" style={{ left: `${debutApproche}%`, right: 0 }} />
        <div className="absolute inset-y-0 left-0 bg-primary rounded-full" style={{ width: `${pct}%` }} />
      </div>
      <p className="text-xs text-on-surface-variant">La zone claire marque les {avance} derniers jours avant la maturité.</p>
    </div>
  )
}

function Contenu({ r, campagne }) {
  const etat = etiquette(r)
  const regle = r.regle
  const reste = r.jours_avant_maturite
  const depasse = r.jours_depuis_maturite
  const relatif = reste > 0 ? `dans ${reste} jour${reste > 1 ? 's' : ''}` : depasse > 0 ? `il y a ${depasse} jour${depasse > 1 ? 's' : ''}` : 'aujourd’hui'
  const pluie = !r.pluie.prevision_complete
    ? { valeur: 'Prévision incomplète', sous: `moins de ${regle.sechage_jours} jours connus` }
    : r.pluie.annoncee
      ? { valeur: `Le ${jourMois(r.pluie.premier_jour_pluvieux)}`, sous: `pluie de ${fr(regle.pluie_jour_mm, 0)} mm ou plus` }
      : { valeur: 'Aucune', sous: `pendant ${regle.sechage_jours} jours` }
  const montrerTest = ['approche', 'maturite'].includes(r.statut)

  return (
    <>
      <section aria-label="Récolte" className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3">
        <div className="flex items-baseline justify-between gap-2">
          <h2 className="font-headline text-[15px] font-semibold">Récolte · {nomCulture(r.culture).toLowerCase()}</h2>
          <span className={`px-2 py-0.5 rounded-md text-xs font-semibold text-right ${etat.classe}`}>{etat.texte}</span>
        </div>
        <p className="text-sm">{r.message}</p>
        <Avancement campagne={campagne} avance={regle.avance_annonce_jours} />
        <div className="grid grid-cols-2 gap-2">
          <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-1">
            <Icone nom="event" className="text-secondary-green text-[20px]" />
            <span className="text-xs text-on-surface-variant">Maturité indicative</span>
            <span className="text-[15px] font-semibold">{jourLong(r.date_maturite)}</span>
            <span className="text-xs text-on-surface-variant">{relatif}</span>
          </div>
          <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-1">
            <Icone nom="rainy" className="text-secondary-green text-[20px]" />
            <span className="text-xs text-on-surface-variant">Pluie annoncée</span>
            <span className="text-[15px] font-semibold">{pluie.valeur}</span>
            <span className="text-xs text-on-surface-variant">{pluie.sous}</span>
          </div>
        </div>
        {montrerTest && (
          <div className="rounded-xl bg-primary-container text-on-primary-container p-3 flex flex-col gap-1">
            <span className="flex items-center gap-2 text-sm font-semibold">
              <Icone nom="search_check" className="text-[20px]" />
              {r.test_maturite.nom}
            </span>
            <p className="text-sm">{r.test_maturite.consigne}</p>
          </div>
        )}
        <p className="text-xs text-on-surface-variant pt-3 border-t border-outline-variant">
          Règle : le cycle est atteint à la date de semis plus la durée de la variété
          {r.culture === 'mil' ? ' (cycle minimum pour le mil)' : ''}. L’eau reçue est une estimation (indice WRSI, assez à partir
          de {fr(regle.wrsi_suffisant, 2)}) et la pluie vient des prévisions. La vérification dans le champ reste nécessaire.
        </p>
      </section>
    </>
  )
}

// Fonction « Récolte » : elle lit la campagne de l'agriculteur, appelle Django et affiche le résultat dans sa partie.
// `position` : celle de la parcelle ; `maPosition` : celle de l'utilisateur (pour créer une parcelle).
export default function SectionRecolte({ position, maPosition, onPhase }) {
  const { campagne } = useExploitation()
  return (
    <>
      {!campagne && <Etapes cible="la récolte" onPhase={onPhase} />}
      <Campagne maPosition={maPosition} />
      {campagne && (
        <Appel genre="campagne" nom="recolte" position={position} params={paramsCampagne(campagne)} titre={`Récolte · ${nomCulture(campagne.culture).toLowerCase()}`}>
          {(r) => <Contenu r={r} campagne={campagne} />}
        </Appel>
      )}
    </>
  )
}

// ---------------------------------------------------------------- données appelées par la récolte, affichées dans leur partie

function Bandeau({ position, regle }) {
  const { donnees } = useBesoins('recolte', position)
  const { pluviometrie, meteo } = donnees
  if (!pluviometrie?.ok || !meteo?.ok)
    return <p className="text-sm text-on-surface-variant">Pluie et prévisions indisponibles pour le moment.</p>
  const auj = aujourdhuiIso()
  const vus = new Set()
  const jours = [{ date: auj, mm: pluviometrie.pluie_jour }, ...(meteo.previsions || []).map((p) => ({ date: p.date, mm: p.mm }))]
    .filter((j) => j.date >= auj && !vus.has(j.date) && vus.add(j.date))
    .slice(0, regle.sechage_jours)
  return (
    <ul className="grid gap-2" style={{ gridTemplateColumns: `repeat(${jours.length}, minmax(0, 1fr))` }}>
      {jours.map((j) => {
        const pluvieux = j.mm != null && j.mm >= regle.pluie_jour_mm
        return (
          <li key={j.date} className={`rounded-xl p-2 text-center flex flex-col gap-0.5 ${j.mm == null ? NEUTRE : pluvieux ? ATTENTION : BON}`}>
            <span className="text-xs">{j.date === auj ? 'Aujourd’hui' : jourCourt(j.date)}</span>
            <span className="text-[15px] font-semibold tabular-nums">{j.mm == null ? '—' : `${fr(j.mm)} mm`}</span>
            <span className="text-[11px]">{j.mm == null ? 'inconnu' : pluvieux ? 'pluie' : 'sec'}</span>
          </li>
        )
      })}
    </ul>
  )
}

export function PluieSechage({ position }) {
  const { campagne, valeur } = useRecolte(position)
  if (!campagne || !valeur?.ok) return null
  const regle = valeur.regle
  return (
    <Carte titre={regle.sechage_jours > 1 ? `Pluie des ${regle.sechage_jours} prochains jours` : 'Pluie du jour'} droite="pour le séchage">
      <Bandeau position={position} regle={regle} />
      <p className="text-xs text-on-surface-variant">
        Un jour compte comme pluvieux à partir de {fr(regle.pluie_jour_mm, 0)} mm.{' '}
        {valeur.culture === 'arachide'
          ? `Pour arracher, il faut ${regle.sechage_jours} jours sans pluie : les gousses sèchent au champ après l’arrachage.`
          : 'On coupe un jour sans pluie.'}
      </p>
    </Carte>
  )
}

// Zones de lecture du WRSI (classes FEWS NET : en dessous de 0,60 la campagne est mauvaise ou en échec)
function EchelleWrsi({ wrsi, seuil }) {
  const pos = Math.max(0, Math.min(1, wrsi)) * 100
  return (
    <div className="flex flex-col gap-1">
      <div className="relative h-2.5 rounded-full overflow-hidden flex">
        <div className="bg-danger-container" style={{ width: '60%' }} />
        <div className="bg-warning-container" style={{ width: '20%' }} />
        <div className="bg-primary-container" style={{ width: '20%' }} />
      </div>
      <div className="relative h-4 text-[11px] text-on-surface-variant">
        <span className="absolute -translate-x-1/2" style={{ left: `${pos}%` }}>
          <Icone nom="arrow_drop_up" className="text-[18px] -mt-1.5 text-on-surface" />
        </span>
        <span className="absolute left-0">0</span>
        <span className="absolute -translate-x-1/2" style={{ left: `${seuil * 100}%` }}>{fr(seuil, 2)}</span>
        <span className="absolute right-0">1</span>
      </div>
    </div>
  )
}

export function BilanEau({ position }) {
  const { campagne, valeur } = useRecolte(position)
  if (!campagne || !valeur?.ok) return null
  const eau = valeur.eau
  const seuil = valeur.regle.wrsi_suffisant
  return (
    <Carte titre="Bilan hydrique de la campagne" droite="indice WRSI">
      {valeur.rendement && <p className="text-sm font-semibold">{valeur.rendement.message}</p>}
      {eau.disponible ? (
        <>
          <div className="flex items-baseline gap-3">
            <span className="text-2xl font-bold tabular-nums">{fr(eau.wrsi, 2)}</span>
            <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${eau.suffisante ? BON : ATTENTION}`}>
              Niveau : {eau.classe}
            </span>
          </div>
          <EchelleWrsi wrsi={eau.wrsi} seuil={seuil} />
          <p className="text-sm">
            {eau.suffisante
              ? 'La culture a reçu assez d’eau pendant le cycle.'
              : valeur.culture !== 'arachide'
                ? `La culture a manqué d’eau (indice inférieur à ${fr(seuil, 2)}) : le rendement risque d’être réduit.`
                : `La culture a manqué d’eau (indice inférieur à ${fr(seuil, 2)}) : ne tardez pas à récolter, le risque d’aflatoxine augmente.`}
          </p>
        </>
      ) : (
        <div className="flex items-start gap-3 text-on-surface-variant">
          <Icone nom="hourglass_empty" className="text-[22px] shrink-0" />
          <p className="text-sm">
            Le bilan hydrique n’est pas encore calculé. Pour l’instant, la récolte ne tient pas compte du manque d’eau de la campagne :
            quand l’indice WRSI sera disponible (seuil {fr(seuil, 2)}), il s’affichera ici et adaptera le conseil.
          </p>
        </div>
      )}
    </Carte>
  )
}