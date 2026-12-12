import { Alertes as ListeAlertes } from '../components/Cartes.jsx'

export default function Alertes({ alertes }) {
  return (
    <div className="max-w-2xl mx-auto px-4 pt-4 pb-24 flex flex-col gap-3">
      <h1 className="font-headline text-lg font-semibold">Alertes</h1>
      <ListeAlertes liste={alertes} titre={null} />
    </div>
  )
}