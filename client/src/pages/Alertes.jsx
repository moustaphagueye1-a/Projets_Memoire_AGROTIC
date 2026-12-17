import { Alertes as ListeAlertes } from '../components/Cartes.jsx'

export default function Alertes({ alertes }) {
  return (
    <div className="max-w-2xl lg:max-w-3xl mx-auto px-4 lg:px-8 pt-4 lg:pt-8 pb-24 lg:pb-10 flex flex-col gap-3">
      <h1 className="font-headline text-lg font-semibold">Alertes</h1>
      <ListeAlertes liste={alertes} titre={null} />
    </div>
  )
}