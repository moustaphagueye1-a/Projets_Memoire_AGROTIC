import { Carte, Icone } from '../components/Cartes.jsx'

function Ligne({ icone, label, valeur }) {
  return (
    <div className="flex items-center gap-3 text-sm">
      <Icone nom={icone} className="text-secondary-green text-[20px]" />
      <span className="text-on-surface-variant w-24 shrink-0">{label}</span>
      <span className="font-semibold truncate">{valeur || '—'}</span>
    </div>
  )
}

export default function Profil({ user, lieu, onChanger, onLogout }) {
  const nom = [user.prenom, user.nom].filter(Boolean).join(' ')
  return (
    <div className="max-w-2xl lg:max-w-4xl mx-auto px-4 lg:px-8 pt-4 lg:pt-8 pb-24 lg:pb-10 flex flex-col gap-4">
      <h1 className="font-headline text-lg font-semibold">Profil</h1>
      <div className="flex flex-col gap-4 xl:grid xl:grid-cols-2 xl:gap-6 xl:items-start">
        <Carte titre="Mon compte">
          <Ligne icone="person" label="Nom" valeur={nom} />
          <Ligne icone="mail" label="E-mail" valeur={user.email} />
          <Ligne icone="call" label="Téléphone" valeur={user.telephone} />
        </Carte>
        <Carte titre="Mon exploitation">
          <Ligne icone="location_on" label="Zone" valeur={lieu} />
          <button onClick={onChanger} className="min-h-11 rounded-xl border border-outline-variant text-sm font-semibold">
            Changer la position
          </button>
        </Carte>
      </div>
      <button onClick={onLogout} className="min-h-12 lg:w-60 lg:self-start rounded-xl bg-primary text-on-primary text-sm font-semibold">
        Déconnexion
      </button>
    </div>
  )
}