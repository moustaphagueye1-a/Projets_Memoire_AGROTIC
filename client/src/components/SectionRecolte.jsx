import Campagne from './Campagne.jsx'
import Etapes from './Etapes.jsx'
import { Appel } from './Widgets.jsx'
import { Carte, Icone, fr, jourMois } from './Cartes.jsx'
import { useBesoins } from '../lib/appels.js'
import { aujourdhuiIso, paramsCampagne, terminerCampagne, useExploitation, useRecolte } from '../lib/exploitation.js'
import { nomCulture } from '../lib/cultures.js'

const jourLong = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })
const jourCourt = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric' })
const ecartJours = (a, b) => Math.round((new Date(`${a}T12:00:00`) - new Date(`${b}T12:00:00`)) / 86400000)

// « MM-JJ » → « 30 octobre »
const jourMoisLong = (mmjj) => new Date(`2001-${mmjj}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })

const BON = 'bg-primary-container text-on-primary-container'
const ATTENTION = 'bg-warning-container text-on-warning-container'
const NEUTRE = 'bg-surface-container text-on-surface-variant'
const DANGER = 'bg-danger-container text-on-danger-container'

// Étiquette de l'état : le statut (croissance, approche, maturité, retard, campagne terminée) et le niveau
// (info, attention, bon) viennent de Django. Après la maturité, « bon moment » n'est dit que pendant `retard_jours`.
function etiquette(r) {
  if (r.statut === 'campagne_terminee') return { texte: 'Campagne terminée ?', classe: NEUTRE }
  if (r.statut === 'retard') return { texte: 'Récolte en retard', classe: DANGER }
  if (r.statut === 'maturite')
    return r.niveau === 'bon' ? { texte: 'Maturité atteinte', classe: BON } : { texte: 'Maturité atteinte : attention', classe: ATTENTION }
  if (r.statut === 'approche') return { texte: 'Récolte proche', classe: NEUTRE }
  return { texte: 'En croissance', classe: NEUTRE }
}

// Le message de Django se termine par la consigne du test de maturité : on l'affiche dans sa propre carte.
function sansTest(message, test) {
  const i = message.indexOf(`${test.nom} :`)
  return i > 0 ? message.slice(0, i).trim() : message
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
  const apercu = sansTest(r.message, r.test_maturite)
  const montrerTest = ['approche', 'maturite', 'retard'].includes(r.statut)

  return (
    <>
      <section aria-label="Récolte" className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3">
        <div className="flex items-baseline justify-between gap-2">
          <h2 className="font-headline text-[15px] font-semibold">Récolte · {nomCulture(r.culture).toLowerCase()}</h2>
          <span className={`px-2 py-0.5 rounded-md text-xs font-semibold text-right ${etat.classe}`}>{etat.texte}</span>
        </div>
        <p className="text-sm">{apercu}</p>
        <Avancement campagne={campagne} avance={regle.avance_annonce_jours} />
        <div className="grid grid-cols-2 gap-2">
          <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-1">
            <Icone nom="event" className="text-secondary-green text-[20px]" />
            <span className="text-xs text-on-surface-variant">Maturité indicative</span>
            <span className="text-[15px] font-semibold">{jourLong(r.date_maturite)}</span>
            <span className="text-xs text-on-surface-variant">{relatif}</span>
          </div>
          {r.statut !== 'campagne_terminee' && (
            <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-1">
              <Icone nom="rainy" className="text-secondary-green text-[20px]" />
              <span className="text-xs text-on-surface-variant">Pluie annoncée</span>
              <span className="text-[15px] font-semibold">{pluie.valeur}</span>
              <span className="text-xs text-on-surface-variant">{pluie.sous}</span>
            </div>
          )}
        </div>
        {r.statut === 'campagne_terminee' && (
          <div className="rounded-xl bg-surface-container p-3 flex flex-col gap-2">
            <p className="text-sm font-semibold">Avez-vous déjà récolté ce champ ?</p>
            <button onClick={() => terminerCampagne()} className="self-start min-h-11 px-4 rounded-xl bg-primary text-on-primary text-sm font-semibold">
              Oui, terminer la campagne
            </button>
            <p className="text-xs text-on-surface-variant">{r.culture !== 'arachide' ? 'Sinon, coupez au prochain jour sans pluie.' : 'Sinon, arrachez sans attendre et triez les gousses abîmées.'}</p>
          </div>
        )}
        {r.eau_sol && r.statut !== 'campagne_terminee' && (
          <div className="rounded-xl bg-surface-container-low p-3 flex flex-col gap-1">
            <span className="flex items-center gap-2 text-sm font-semibold">
              <Icone nom="water_drop" className="text-[20px]" />
              Eau dans le sol
            </span>
            <p className="text-sm">
              À Kaolack, les années passées, le sol n’avait plus d’eau vers le {jourMoisLong(r.eau_sol.sableux)} (sol sableux) ou le{' '}
              {jourMoisLong(r.eau_sol.fin)} (sol fin).
            </p>
            <p className="text-xs text-on-surface-variant">Date habituelle, pas une prévision pour cette année.</p>
          </div>
        )}
        {montrerTest && (
          <div className="rounded-xl bg-primary-container text-on-primary-container p-3 flex flex-col gap-1">
            <span className="flex items-center gap-2 text-sm font-semibold">
              <Icone nom="search_check" className="text-[20px]" />
              {r.test_maturite.nom}
            </span>
            <p className="text-sm">{r.test_maturite.consigne}</p>
            {r.test_maturite.seuil_pct != null && <p className="text-sm font-semibold">Récoltez à partir de {r.test_maturite.seuil_pct} % de gousses mûres.</p>}
          </div>
        )}
        {r.culture === 'mil' ? (
          <p className="text-xs text-on-surface-variant pt-3 border-t border-outline-variant">
            Règle : on commence à vérifier le grain au cycle minimum de la variété (catalogue officiel). Quand le grain est dur, le mil
            sèche sur pied 15 à 30 jours (FAO), puis on coupe un jour sans pluie et les épis sèchent 7 à 15 jours.
          </p>
        ) : r.culture !== 'arachide' ? (
          <p className="text-xs text-on-surface-variant pt-3 border-t border-outline-variant">
            Règle : à partir de la fin du cycle, on vérifie les signes de maturité (FAO), puis on récolte un jour sans pluie.
          </p>
        ) : (
        <p className="text-xs text-on-surface-variant pt-3 border-t border-outline-variant">
            Règle : la maturité indicative est la date de semis plus le cycle de la variété ({campagne.cycle} jours). Une fois la
            maturité atteinte, on conseille d’arracher quand aucune pluie de {fr(regle.pluie_jour_mm, 0)} mm ou plus n’est annoncée pendant{' '}
            {regle.sechage_jours} jours, pour sécher les gousses au champ. Si l’eau reçue pendant la campagne est insuffisante
            (indice WRSI inférieur à {fr(regle.wrsi_suffisant, 2)}), l’alerte reste active mais conseille de ne pas tarder : le
            manque d’eau augmente le risque d’aflatoxine.
            {regle.retard_jours != null && (
              <>
                {' '}Au-delà de {regle.retard_jours} jours après la maturité, la récolte est dite en retard (risque d’aflatoxine et de
                pertes de gousses) ; au-delà de {regle.fin_campagne_jours} jours, la campagne est considérée comme terminée.
              </>
            )}
          </p>
        )}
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
  if (!campagne || !valeur?.ok || valeur.statut === 'campagne_terminee') return null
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