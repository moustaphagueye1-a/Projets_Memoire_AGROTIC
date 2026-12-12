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
    <div className="max-w-2xl mx-auto px-4 pt-4 pb-24 flex flex-col gap-4">
      <h1 className="font-headline text-lg font-semibold">Profil</h1>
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
      <button onClick={onLogout} className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold">
        Déconnexion
      </button>
    </div>
  )
}