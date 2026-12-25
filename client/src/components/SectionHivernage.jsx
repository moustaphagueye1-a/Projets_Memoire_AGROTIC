import Campagne from './Campagne.jsx'
import Etapes from './Etapes.jsx'
import { Appel } from './Widgets.jsx'
import { Carte, Icone, fr, jourMois } from './Cartes.jsx'
import { paramsCampagne, useExploitation } from '../lib/exploitation.js'
import { nomCulture } from '../lib/cultures.js'

const jourLong = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })

const BON = 'bg-primary-container text-on-primary-container'
const ATTENTION = 'bg-warning-container text-on-warning-container'
const DANGER = 'bg-danger-container text-on-danger-container'
const NEUTRE = 'bg-surface-container text-on-surface-variant'

// Période où le manque d'eau coûte le plus cher : de 30 à 70 jours après le semis (Cirad).
// Django l'envoie dans `periode_sensible` (arachide : 30 à 70 jours ; mil : la floraison de la variété ; maïs et sorgho : la mi-saison).
const PERIODE_SENSIBLE_ARACHIDE = [30, 70]

// Le champ `etat` et le message viennent de Django (pauses_seches/pauses.py : evaluer_alerte).
const ETATS = {
  aucune: { texte: 'Pas de manque d’eau', classe: BON, icone: 'water_drop' },
  attention: { texte: 'Manque d’eau probable', classe: ATTENTION, icone: 'warning' },
  alerte: { texte: 'La plante manque d’eau', classe: DANGER, icone: 'error' },
  cycle_termine: { texte: 'Cycle terminé', classe: NEUTRE, icone: 'flag' },
}

function Tuile({ icone, label, valeur, sous }) {
  return (
    <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-1 min-w-0">
      <Icone nom={icone} className="text-secondary-green text-[20px]" />
      <span className="text-xs text-on-surface-variant">{label}</span>
      <span className="text-[15px] font-semibold">{valeur}</span>
      {sous && <span className="text-xs text-on-surface-variant">{sous}</span>}
    </div>
  )
}

// ---------------------------------------------------------------- alerte

function Alerte({ a, culture, rendement }) {
  const e = ETATS[a.etat] || ETATS.aucune
  return (
    <section aria-label="Alerte de manque d’eau" className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="font-headline text-[15px] font-semibold">Manque d’eau · {nomCulture(culture).toLowerCase()}</h2>
        <span className={`px-2 py-0.5 rounded-md text-xs font-semibold text-right ${e.classe}`}>{e.texte}</span>
      </div>
      <div className={`rounded-xl p-3 flex items-start gap-3 ${e.classe}`}>
        <Icone nom={e.icone} className="text-[22px] shrink-0" />
        <div className="flex flex-col gap-1">
          <p className="text-sm font-semibold">{a.message}</p>
          {a.date_stress && <p className="text-sm">Premier jour de manque d’eau attendu : le {jourLong(a.date_stress)}.</p>}
        </div>
      </div>
      {a.etat === 'cycle_termine' && (
        <div className="grid grid-cols-3 gap-2">
          <Tuile icone="event_busy" label="Jours de stress" valeur={a.jours_stress} />
          <Tuile icone="trending_flat" label="Plus longue pause" valeur={`${a.plus_longue_sequence} j`} />
          <Tuile icone="grass" label="En période sensible" valeur={`${a.jours_stress_periode_sensible} j`} />
        </div>
      )}
      {rendement && <p className="text-sm">{rendement.message}</p>}
      {a.previsions_disponibles === false && (
        <p className="text-xs text-on-surface-variant">Les prévisions de pluie ne sont pas disponibles : l’alerte repose sur les jours déjà observés.</p>
      )}
    </section>
  )
}

// ---------------------------------------------------------------- situation du jour

function Reserve({ s }) {
  const pct = Math.max(0, Math.min(100, (s.reserve / s.taw) * 100))
  const seuil = Math.max(0, Math.min(100, (s.seuil_stress / s.taw) * 100))
  const stress = s.reserve < s.seuil_stress
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex justify-between text-xs text-on-surface-variant">
        <span>Réserve en eau du sol</span>
        <span className="font-semibold text-on-surface tabular-nums">{fr(s.reserve, 0)} mm sur {fr(s.taw, 0)} mm</span>
      </div>
      <div
        role="meter"
        aria-label="Réserve en eau du sol"
        aria-valuemin={0}
        aria-valuemax={Math.round(s.taw)}
        aria-valuenow={Math.round(s.reserve)}
        className="relative h-3 rounded-full bg-surface-container overflow-hidden"
      >
        <div className={`absolute inset-y-0 left-0 rounded-full ${stress ? 'bg-warning' : 'bg-primary'}`} style={{ width: `${pct}%` }} />
        <div className="absolute inset-y-0 w-0.5 bg-on-surface" style={{ left: `${seuil}%` }} />
      </div>
      <p className="text-xs text-on-surface-variant">
        Le trait marque le seuil de stress ({fr(s.seuil_stress, 0)} mm) : sous ce seuil, la plante manque d’eau.
      </p>
    </div>
  )
}

function Situation({ r }) {
  const s = r.situation
  if (!s) return null
  return (
    <Carte titre="Où en est mon champ aujourd’hui" droite={jourLong(r.date)}>
      <div className="grid grid-cols-2 gap-2">
        <Tuile icone="calendar_month" label="Avancement" valeur={`Jour ${s.jas} sur ${r.cycle}`} sous={`récolte prévue le ${jourLong(r.recolte_prevue)}`} />
        <Tuile icone="psychiatry" label="Stade de la plante" valeur={s.stade} />
        <Tuile icone="straighten" label="Profondeur des racines" valeur={`${fr(s.racines_m * 100, 0)} cm`} sous="elle augmente avec la croissance" />
        <Tuile
          icone="humidity_percentage"
          label="Confort hydrique"
          valeur={s.ks >= 1 ? 'Aucun stress' : `Stress · Ks ${fr(s.ks, 2)}`}
          sous={s.ks >= 1 ? 'la plante boit à volonté' : 'la plante ralentit sa croissance'}
        />
      </div>
      <Reserve s={s} />
    </Carte>
  )
}

// ---------------------------------------------------------------- courbe de la réserve en eau

const L = { w: 640, h: 236, g: 38, d: 14, t: 20, b: 26 }

function Courbe({ jours, periode }) {
  const n = jours.length
  const pw = L.w - L.g - L.d
  const ph = L.h - L.t - L.b
  const ymax = Math.max(...jours.map((j) => j.taw), 1) * 1.05
  const x = (i) => L.g + (n > 1 ? (i * pw) / (n - 1) : 0)
  const y = (v) => L.t + ph * (1 - v / ymax)
  const ligne = (cle) => jours.map((j, i) => `${x(i).toFixed(1)},${y(j[cle]).toFixed(1)}`).join(' ')

  const sensibles = jours.map((j, i) => (j.jas >= periode[0] && j.jas <= periode[1] ? i : -1)).filter((i) => i >= 0)
  const iPrev = jours.findIndex((j) => j.prevision)
  const pas = Math.max(1, Math.round(n / 5))
  const reperes = jours.map((j, i) => i).filter((i) => i % pas === 0)
  const graduations = [0, ymax / 2, ymax].map((v) => Math.round(v))

  return (
    <svg viewBox={`0 0 ${L.w} ${L.h}`} role="img" aria-label="Courbe de la réserve en eau du sol depuis le semis" className="w-full h-auto">
      {sensibles.length > 0 && (
        <rect x={x(sensibles[0])} y={L.t} width={Math.max(x(sensibles[sensibles.length - 1]) - x(sensibles[0]), 2)} height={ph} fill="var(--color-warning-container)" opacity="0.7" />
      )}
      {iPrev >= 0 && <rect x={x(iPrev)} y={L.t} width={Math.max(x(n - 1) - x(iPrev), 2)} height={ph} fill="var(--color-surface-container)" opacity="0.9" />}
      {graduations.map((v) => (
        <g key={v}>
          <line x1={L.g} x2={L.w - L.d} y1={y(v)} y2={y(v)} stroke="var(--color-outline-variant)" strokeWidth="1" />
          <text x={L.g - 6} y={y(v) + 4} textAnchor="end" fontSize="11" fill="var(--color-on-surface-variant)">{v}</text>
        </g>
      ))}
      <text x="4" y="11" fontSize="11" fill="var(--color-on-surface-variant)">mm</text>
      <polyline points={ligne('taw')} fill="none" stroke="var(--color-on-surface-variant)" strokeWidth="1.5" strokeDasharray="5 4" />
      <polyline points={ligne('seuil_stress')} fill="none" stroke="var(--color-warning)" strokeWidth="2" strokeDasharray="5 3" />
      <polyline points={ligne('reserve')} fill="none" stroke="var(--color-primary)" strokeWidth="2.5" strokeLinejoin="round" />
      {jours.map((j, i) => j.stress && <circle key={j.date} cx={x(i)} cy={y(j.reserve)} r="3.5" fill="var(--color-danger)" />)}
      {reperes.map((i) => (
        <text key={i} x={x(i)} y={L.h - 8} textAnchor={i === 0 ? 'start' : i / (n - 1) > 0.9 ? 'end' : 'middle'} fontSize="11" fill="var(--color-on-surface-variant)">
          {jourMois(jours[i].date)}
        </text>
      ))}
    </svg>
  )
}

function BarresPluie({ jours }) {
  const n = jours.length
  const H = 54
  const pw = L.w - L.g - L.d
  const max = Math.max(...jours.map((j) => j.pluie), 10)
  const pas = pw / Math.max(n, 1)
  return (
    <svg viewBox={`0 0 ${L.w} ${H}`} role="img" aria-label="Pluie de chaque jour depuis le semis" className="w-full h-auto">
      <text x="4" y="12" fontSize="11" fill="var(--color-on-surface-variant)">pluie</text>
      <line x1={L.g} x2={L.w - L.d} y1={H - 2} y2={H - 2} stroke="var(--color-outline-variant)" strokeWidth="1" />
      {jours.map((j, i) =>
        j.pluie > 0 ? (
          <rect
            key={j.date}
            x={L.g + i * pas}
            y={H - 2 - ((H - 8) * j.pluie) / max}
            width={Math.max(pas - 0.5, 1)}
            height={((H - 8) * j.pluie) / max}
            fill="var(--color-secondary-green)"
            opacity={j.prevision ? 0.45 : 1}
          />
        ) : null
      )}
    </svg>
  )
}

function Cle({ couleur, texte, ligne }) {
  return (
    <li className="flex items-center gap-1.5">
      <span className={`shrink-0 ${ligne ? 'w-4 h-0.5' : 'w-3 h-3 rounded-sm'}`} style={{ background: couleur, borderTop: ligne === 'tirets' ? `2px dashed ${couleur}` : undefined, height: ligne === 'tirets' ? 0 : undefined }} />
      {texte}
    </li>
  )
}

function Suivi({ r }) {
  const periode = r.periode_sensible || PERIODE_SENSIBLE_ARACHIDE
  const jours = r.jours || []
  if (jours.length < 2)
    return (
      <Carte titre="Réserve en eau depuis le semis">
        <p className="text-sm text-on-surface-variant">Le suivi commence : la courbe s’affichera dès le deuxième jour de la campagne.</p>
      </Carte>
    )
  const nbStress = jours.filter((j) => j.stress && !j.prevision).length
  return (
    <Carte titre="Réserve en eau depuis le semis" droite={`${jours.length} jours`}>
      <Courbe jours={jours} periode={periode} />
      <BarresPluie jours={jours} />
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-on-surface-variant">
        <Cle couleur="var(--color-primary)" texte="Réserve du sol" ligne="plein" />
        <Cle couleur="var(--color-warning)" texte="Seuil de stress" ligne="tirets" />
        <Cle couleur="var(--color-on-surface-variant)" texte="Capacité maximale" ligne="tirets" />
        <Cle couleur="var(--color-danger)" texte="Jour de stress" />
        <Cle couleur="var(--color-warning-container)" texte={periode[0] === periode[1] ? `Floraison (jour ${periode[0]})` : `Période sensible (jours ${periode[0]} à ${periode[1]})`} />
        {jours.some((j) => j.prevision) && <Cle couleur="var(--color-surface-container)" texte="Prévision" />}
      </ul>
      <p className="text-sm">
        {nbStress === 0
          ? 'Aucun jour de manque d’eau depuis le semis.'
          : `${nbStress} jour${nbStress > 1 ? 's' : ''} de manque d’eau depuis le semis.`}
      </p>
    </Carte>
  )
}

// ---------------------------------------------------------------- ensemble

function Contenu({ r }) {
  const p = r.parametres || {}
  return (
    <>
      <Alerte a={r.alerte} culture={r.culture} rendement={r.rendement} />
      <Situation r={r} />
      <Suivi r={r} />
      <p className="text-xs text-on-surface-variant px-1">
        Méthode : bilan hydrique FAO-56 calculé chaque jour depuis le 1er mai. Pluie et évapotranspiration de référence
        ({p.source_meteo || 'Open-Meteo'}), moins le ruissellement
        {p.cn != null && <> (CN {fr(p.cn, 0)}{p.source_cn ? ` : ${p.source_cn}` : ''})</>}, dans un sol dont la réserve utile est
        {p.reserve_utile != null ? <> de {fr(p.reserve_utile, 0)} mm par mètre{p.source_sol ? ` (${p.source_sol})` : ''}</> : ' inconnue'}. Le manque d’eau
        commence quand la réserve passe sous le seuil de stress. Les jours à venir sont des prévisions.
      </p>
    </>
  )
}

// Fonction « Hivernage » : elle lit la campagne, appelle le suivi hydrique de Django (pauses sèches) et l'affiche dans sa partie.
// `position` : celle de la parcelle ; `maPosition` : celle de l'utilisateur (pour créer une parcelle).
export default function SectionHivernage({ position, maPosition, onPhase }) {
  const { campagne } = useExploitation()
  return (
    <>
      {!campagne && <Etapes cible="l’hivernage" onPhase={onPhase} />}
      <Campagne maPosition={maPosition} />
      {campagne ? (
        <Appel genre="campagne" nom="pauses" position={position} params={paramsCampagne(campagne)} titre={`Suivi hydrique · ${nomCulture(campagne.culture).toLowerCase()}`}>
          {(r) => <Contenu r={r} />}
        </Appel>
      ) : null}
    </>
  )
}