// Barre de navigation du bas : 5 onglets, comme dans la maquette.
const ONGLETS = [
  { id: 'accueil', label: 'Accueil', icone: 'home' },
  { id: 'analyses', label: 'Analyses', icone: 'monitoring' },
  { id: 'assistant', label: 'Assistant', icone: 'psychiatry' },
  { id: 'alertes', label: 'Alertes', icone: 'notifications' },
  { id: 'profil', label: 'Profil', icone: 'person' },
]

export default function Navigation({ actif, onChoisir, nbAlertes }) {
  return (
    <nav
      aria-label="Navigation principale"
      className="fixed bottom-0 inset-x-0 z-20 bg-surface-container-lowest border-t border-outline-variant"
    >
      <ul className="max-w-2xl mx-auto grid grid-cols-5">
        {ONGLETS.map((o) => {
          const courant = o.id === actif
          return (
            <li key={o.id}>
              <button
                onClick={() => onChoisir(o.id)}
                aria-current={courant ? 'page' : undefined}
                className={`relative w-full min-h-14 py-2 flex flex-col items-center justify-center gap-0.5 text-[11px] font-semibold ${
                  courant ? 'text-primary' : 'text-on-surface-variant'
                }`}
              >
                <span
                  className="material-symbols-outlined text-[24px]"
                  style={courant ? { fontVariationSettings: "'FILL' 1" } : undefined}
                  aria-hidden="true"
                >
                  {o.icone}
                </span>
                {o.label}
                {o.id === 'alertes' && nbAlertes > 0 && (
                  <span className="absolute top-1.5 left-1/2 ml-2 min-w-4 h-4 px-1 rounded-full bg-danger text-white text-[10px] leading-4 text-center">
                    {nbAlertes}
                  </span>
                )}
              </button>
            </li>
          )
        })}
      </ul>
    </nav>
  )
}