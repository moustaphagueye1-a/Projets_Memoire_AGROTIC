// Navigation principale : barre du bas sur téléphone, menu à gauche sur ordinateur (à partir de 1024 px).
// Un seul composant : seules les classes changent (préfixe lg:), il n'y a pas deux menus.
const ONGLETS = [
  { id: 'accueil', label: 'Accueil', icone: 'home' },
  { id: 'analyses', label: 'Analyses', icone: 'monitoring' },
  { id: 'assistant', label: 'Assistant', icone: 'psychiatry' },
  { id: 'alertes', label: 'Alertes', icone: 'notifications' },
  { id: 'profil', label: 'Profil', icone: 'person' },
]

export default function Navigation({ actif, onChoisir, nbAlertes, prenom, lieu }) {
  return (
    <nav
      aria-label="Navigation principale"
      className="fixed bottom-0 inset-x-0 z-20 bg-surface-container-lowest border-t border-outline-variant lg:inset-x-auto lg:inset-y-0 lg:left-0 lg:w-60 lg:border-t-0 lg:border-r lg:flex lg:flex-col lg:p-4"
    >
      <div className="hidden lg:flex items-center gap-3 px-2 py-3 mb-4">
        <span className="w-10 h-10 rounded-xl bg-primary text-on-primary flex items-center justify-center">
          <span className="material-symbols-outlined" aria-hidden="true">eco</span>
        </span>
        <span className="font-headline font-bold text-primary">AGRI-ALERTE</span>
      </div>
      <ul className="max-w-2xl mx-auto grid grid-cols-5 lg:max-w-none lg:mx-0 lg:flex lg:flex-col lg:gap-1">
        {ONGLETS.map((o) => {
          const courant = o.id === actif
          return (
            <li key={o.id}>
              <button
                onClick={() => onChoisir(o.id)}
                aria-current={courant ? 'page' : undefined}
                className={`relative w-full min-h-14 py-2 flex flex-col items-center justify-center gap-0.5 text-[11px] font-semibold lg:flex-row lg:justify-start lg:gap-3 lg:px-3 lg:min-h-12 lg:text-sm lg:rounded-xl ${
                  courant ? 'text-primary lg:bg-primary-container' : 'text-on-surface-variant lg:hover:bg-surface-container'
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
                  <span className="absolute top-1.5 left-1/2 ml-2 lg:static lg:ml-auto min-w-4 h-4 px-1 rounded-full bg-danger text-white text-[10px] leading-4 text-center">
                    {nbAlertes}
                  </span>
                )}
              </button>
            </li>
          )
        })}
      </ul>
      {prenom && (
        <div className="hidden lg:flex mt-auto pt-4 border-t border-outline-variant items-center gap-3 px-2">
          <span className="w-10 h-10 rounded-full bg-primary text-on-primary flex items-center justify-center font-bold uppercase shrink-0">
            {prenom[0]}
          </span>
          <span className="min-w-0">
            <span className="block text-sm font-semibold truncate">{prenom}</span>
            {lieu && <span className="block text-xs text-on-surface-variant truncate">{lieu}</span>}
          </span>
        </div>
      )}
    </nav>
  )
}