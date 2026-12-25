// Cartes du tableau de bord : chacune reçoit ses données et ne fait que les afficher.

export const fr = (n, d = 1) =>
  n == null ? '—' : Number(n).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })

const date = (iso) => new Date(iso + 'T12:00:00')
export const jourMois = (iso) => date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })
const jourSemaine = (iso) =>
  date(iso).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' })

export function Icone({ nom, className = '' }) {
  return (
    <span className={`material-symbols-outlined ${className}`} aria-hidden="true">
      {nom}
    </span>
  )
}

// Code météo international (WMO) vers texte et icône
function conditions(code) {
  if (code === 0) return { texte: 'Ciel dégagé', icone: 'wb_sunny' }
  if (code <= 2) return { texte: 'Peu nuageux', icone: 'partly_cloudy_day' }
  if (code === 3) return { texte: 'Nuageux', icone: 'cloud' }
  if (code === 45 || code === 48) return { texte: 'Brouillard', icone: 'foggy' }
  if (code >= 51 && code <= 57) return { texte: 'Bruine', icone: 'rainy_light' }
  if ((code >= 61 && code <= 67) || (code >= 80 && code <= 82)) return { texte: 'Pluie', icone: 'rainy' }
  if (code >= 95) return { texte: 'Orage', icone: 'thunderstorm' }
  return { texte: 'Variable', icone: 'partly_cloudy_day' }
}

export function Carte({ titre, droite, children }) {
  return (
    <section className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-3 lg:p-6 lg:gap-4">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="font-headline text-[15px] font-semibold lg:text-xl lg:font-bold">{titre}</h2>
        {droite && <span className="text-xs text-on-surface-variant text-right">{droite}</span>}
      </div>
      {children}
    </section>
  )
}

export function Indisponible({ titre, source }) {
  return (
    <Carte titre={titre}>
      <p className="text-sm text-on-surface-variant">{source?.erreur || 'Données indisponibles pour le moment.'}</p>
    </Carte>
  )
}

export function Tuile({ icone, label, valeur, unite }) {
  return (
    <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-1 lg:p-4">
      <Icone nom={icone} className="text-secondary-green text-[20px]" />
      <span className="text-xs text-on-surface-variant lg:text-sm">{label}</span>
      <span className="text-[15px] font-semibold tabular-nums lg:text-2xl lg:font-bold">
        {valeur}
        {unite && <span className="text-xs font-normal text-on-surface-variant"> {unite}</span>}
      </span>
    </div>
  )
}

// ------------------------------------------------------------------ météo du jour

export function Meteo({ meteo, jour }) {
  if (!meteo?.ok) return <Indisponible titre="Météo du jour" source={meteo} />
  const c = conditions(meteo.code)
  return (
    <section className="bg-primary text-on-primary rounded-2xl p-4 lg:p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3">
        <div>
          <span className="text-xs font-semibold text-primary-container">
            Météo actuelle · {jourMois(jour)}
          </span>
          <div className="flex items-baseline gap-2.5">
            <span className="font-display text-3xl font-bold tabular-nums">{fr(meteo.temperature, 0)} °C</span>
            <span className="text-sm text-primary-container">{c.texte}</span>
          </div>
          <span className="text-xs text-primary-container">
            Min {fr(meteo.tmin, 0)} °C · Max {fr(meteo.tmax, 0)} °C
          </span>
        </div>
        <div className="w-14 h-14 rounded-xl bg-secondary/40 flex items-center justify-center shrink-0">
          <Icone nom={c.icone} className="text-[36px] text-primary-container" />
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3 pt-3 border-t border-secondary/50">
        {[
          ['Humidité de l’air', `${fr(meteo.humidite, 0)} %`],
          ['Vent', `${fr(meteo.vent_kmh, 0)} km/h`],
        ].map(([label, valeur]) => (
          <div key={label}>
            <span className="text-xs text-primary-container block">{label}</span>
            <span className="text-sm font-semibold tabular-nums">{valeur}</span>
          </div>
        ))}
      </div>
    </section>
  )
}

// ------------------------------------------------------------------ conditions de semis

export const ETATS = {
  hors_saison: { badge: 'Hors saison', classe: 'bg-surface-container text-on-surface-variant' },
  attente: { badge: 'À surveiller', classe: 'bg-warning-container text-on-warning-container' },
  faux_depart: { badge: 'Faux départ', classe: 'bg-danger-container text-on-danger-container' },
  semis_possible: { badge: 'Semis possible', classe: 'bg-primary-container text-on-primary-container' },
  saison_confirmee: { badge: 'Saison confirmée', classe: 'bg-primary-container text-on-primary-container' },
}

export function Semis({ alerte }) {
  if (!alerte?.ok) return <Indisponible titre="Conditions de semis" source={alerte} />
  const etat = ETATS[alerte.etat] || ETATS.attente
  return (
    <Carte titre="Conditions de semis">
      <div>
        <span className={`inline-block px-2 py-0.5 rounded-md text-xs font-semibold ${etat.classe}`}>
          {etat.badge}
        </span>
      </div>
      <p className="text-sm">{alerte.message}</p>
      {alerte.debut && (
        <p className="text-sm text-on-surface-variant">Pluie utile du {jourMois(alerte.debut)}.</p>
      )}
      {alerte.faux_departs?.length > 0 && (
        <p className="text-sm text-on-surface-variant">
          Faux départs : {alerte.faux_departs.map(jourMois).join(', ')}.
        </p>
      )}
      <p className="text-xs text-on-surface-variant">
        Règle {alerte.profil?.toUpperCase()}, calibrée sur Kaolack : indicatif ailleurs.
      </p>
    </Carte>
  )
}

// ------------------------------------------------------------------ situation agricole

export function Situation({ pluvio, semis }) {
  const secs = !pluvio?.ok || (pluvio.jours_secs_incomplets && !pluvio.jours_secs) ? '—'
    : pluvio.jours_secs_incomplets || pluvio.jours_secs >= pluvio.fenetre_jours ? `${pluvio.jours_secs}+` : pluvio.jours_secs
  const hivernage = !semis?.ok ? '—' : semis.etat === 'hors_saison' ? 'Hors saison' : 'Suivi actif'
  return (
    <section aria-label="Situation agricole" className="flex flex-col gap-2">
      <h2 className="font-headline text-[15px] font-semibold lg:text-xl lg:font-bold">Situation agricole</h2>
      <div className="grid grid-cols-3 gap-2 lg:gap-4">
        <Tuile icone="calendar_month" label="Hivernage" valeur={hivernage} />
        <Tuile icone="water_drop" label="Pluie 14 jours" valeur={pluvio?.ok ? fr(pluvio.pluie_14j) : '—'} unite="mm" />
        <Tuile icone="sunny" label="Jours secs d’affilée" valeur={secs} unite="j" />
      </div>
    </section>
  )
}

// ------------------------------------------------------------------ pluies récentes

export function Pluies({ pluvio }) {
  if (!pluvio?.ok) return null
  const { pluies } = pluvio
  const max = Math.max(10, ...pluies.map((p) => p.mm ?? 0))
  return (
    <Carte titre="Pluies des 15 derniers jours" droite={`Max ${fr(max)} mm`}>
      <div
        className="flex items-end gap-1 h-24 lg:h-44"
        role="img"
        aria-label={`Pluies journalières : ${pluies.map((p) => `${jourMois(p.date)} ${fr(p.mm)} mm`).join(', ')}`}
      >
        {pluies.map((p, i) => (
          <div
            key={p.date}
            title={`${jourMois(p.date)} : ${fr(p.mm)} mm`}
            className={`flex-1 rounded-t ${
              p.mm === 0 ? 'bg-outline-variant' : i === pluies.length - 1 ? 'bg-primary' : 'bg-secondary-green'
            }`}
            style={{ height: `${(p.mm / max) * 100}%`, minHeight: 2 }}
          />
        ))}
      </div>
      <div className="flex gap-1 -mt-1" aria-hidden="true">
        {pluies.map((p) => (
          <span key={p.date} className="flex-1 text-center text-[10px] text-on-surface-variant tabular-nums">
            {date(p.date).getDate()}
          </span>
        ))}
      </div>
      <p className="text-xs text-on-surface-variant">
        Total sur 14 jours : {fr(pluvio.pluie_14j)} mm{pluvio.jours_manquants > 0 && ` (${pluvio.jours_manquants} jour(s) manquant(s))`}. La barre foncée est aujourd’hui.
      </p>
    </Carte>
  )
}

// ------------------------------------------------------------------ prévisions

export function Previsions({ meteo }) {
  if (!meteo?.ok || !meteo.previsions?.length) return null
  return (
    <Carte titre="Prévisions à 3 jours">
      <ul className="flex flex-col divide-y divide-outline-variant">
        {meteo.previsions.map((p) => (
          <li key={p.date} className="py-2 flex items-center gap-3">
            <Icone nom={conditions(p.code).icone} className="text-secondary-green text-[22px]" />
            <div className="flex-1 min-w-0">
              <span className="text-sm font-semibold capitalize block">{jourSemaine(p.date)}</span>
              <span className="text-xs text-on-surface-variant">{conditions(p.code).texte}</span>
            </div>
            <div className="text-right">
              <span className="text-sm font-semibold tabular-nums block">
                {fr(p.mm)} mm · {fr(p.proba, 0)} %
              </span>
              <span className="text-xs text-on-surface-variant tabular-nums">
                {fr(p.tmax, 0)}° / {fr(p.tmin, 0)}°
              </span>
            </div>
          </li>
        ))}
      </ul>
    </Carte>
  )
}

// ------------------------------------------------------------------ NASA POWER

export function Nasa({ nasa }) {
  if (!nasa?.ok) return <Indisponible titre="NASA POWER" source={nasa} />
  const r = nasa.resume
  return (
    <Carte titre="NASA POWER" droite={`${nasa.nb_jours} jours, jusqu’au ${jourMois(nasa.derniere_date)}`}>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
        <Tuile icone="thermostat" label="Température moyenne" valeur={fr(r.tmoy)} unite="°C" />
        <Tuile icone="light_mode" label="Rayonnement solaire" valeur={fr(r.rs)} unite="MJ/m²/j" />
        <Tuile icone="water_loss" label="Évapotranspiration (ET0)" valeur={fr(r.et0)} unite="mm/j" />
        <Tuile icone="humidity_percentage" label="Humidité de l’air" valeur={fr(r.rh, 0)} unite="%" />
        <Tuile icone="rainy" label="Pluie mesurée" valeur={fr(r.pluie)} unite="mm" />
      </div>
      <p className="text-xs text-on-surface-variant">
        L’ET0 est l’eau qu’une culture de référence évapore chaque jour : comparez-la aux pluies.
        NASA publie avec quelques jours de retard.
      </p>
    </Carte>
  )
}

// ------------------------------------------------------------------ sol

export function Sol({ sol }) {
  if (!sol?.ok) return <Indisponible titre="Sol de votre zone" source={sol} />
  const parts = [
    ['Sable', sol.sable, 'bg-warning'],
    ['Limon', sol.limon, 'bg-secondary-green'],
    ['Argile', sol.argile, 'bg-primary'],
  ]
  return (
    <Carte titre="Sol de votre zone" droite={sol.texture}>
      <div
        className="flex h-3 rounded-full overflow-hidden"
        role="img"
        aria-label={parts.map(([nom, v]) => `${nom} ${v} %`).join(', ')}
      >
        {parts.map(([nom, v, couleur]) => (
          <div key={nom} className={couleur} style={{ width: `${v}%` }} title={`${nom} ${v} %`} />
        ))}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-on-surface-variant">
        {parts.map(([nom, v, couleur]) => (
          <span key={nom} className="inline-flex items-center gap-1.5">
            <span className={`w-2.5 h-2.5 rounded-sm ${couleur}`} />
            {nom} {v} %
          </span>
        ))}
      </div>
      <div className="grid grid-cols-3 gap-2">
        <Tuile icone="science" label="pH" valeur={fr(sol.ph)} />
        <Tuile icone="compost" label="Carbone organique" valeur={fr(sol.carbone)} unite="g/kg" />
        <Tuile icone="water_drop" label={sol.reserve_source?.startsWith('CIRAD') ? 'Réserve utile' : 'Réserve utile estimée'} valeur={fr(sol.reserve_utile, 0)} unite="mm/m" />
      </div>
      {sol.etude_kaolack && (
        <p className="text-sm bg-primary-container text-on-primary-container rounded-xl p-3">
          Étude iSDAsoil et Rosetta3 près de Kaolack : sol sableux {sol.etude_kaolack.sableux} mm/m, sol
          fin {sol.etude_kaolack.fin} mm/m.
        </p>
      )}
      {sol.capacite_champ != null && sol.point_fletrissement != null && (
        <p className="text-sm text-on-surface-variant">
          Capacité au champ {fr(sol.capacite_champ)} % · point de flétrissement{' '}
          {fr(sol.point_fletrissement)} % (teneur en eau du sol).
        </p>
      )}
      {sol.surface && (
        <p className="text-sm bg-primary-container text-on-primary-container rounded-xl p-3">
          Sol calculé sur la surface de votre parcelle : moyenne de {sol.surface.pixels} pixels de 30 m.
        </p>
      )}
      <p className="text-xs text-on-surface-variant">
        Texture, carbone et pH : {sol.source}. Réserve utile : {sol.reserve_source}.
        {!sol.reserve_source?.startsWith('CIRAD') && ' Elle diffère des mesures locales.'}
      </p>
    </Carte>
  )
}

// ------------------------------------------------------------------ alertes

const NIVEAUX = {
  warning: 'bg-warning-container text-on-warning-container',
  danger: 'bg-danger-container text-on-danger-container',
  success: 'bg-primary-container text-on-primary-container',
  info: 'bg-surface-container text-on-surface',
}

export function Alertes({ liste, titre = 'Alertes récentes' }) {
  return (
    <section className="flex flex-col gap-2">
      {titre && <h2 className="font-headline text-[15px] font-semibold">{titre}</h2>}
      {liste.length === 0 ? (
        <p className="text-sm text-on-surface-variant">Aucune alerte pour le moment.</p>
      ) : (
        liste.map((a) => (
          <article key={a.titre} className={`rounded-2xl p-3 flex gap-3 ${NIVEAUX[a.niveau]}`}>
            <Icone nom={a.icone} className="text-[22px] shrink-0" />
            <div>
              <h3 className="text-sm font-semibold">{a.titre}</h3>
              <p className="text-xs">{a.texte}</p>
            </div>
          </article>
        ))
      )}
    </section>
  )
}