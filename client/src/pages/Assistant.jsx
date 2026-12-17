import { Carte, Icone } from '../components/Cartes.jsx'

// À brancher à l'étape suivante sur le modèle de l'étudiant (Qwen 3 entraîné sur des données sénégalaises).
export default function Assistant() {
  return (
    <div className="max-w-2xl lg:max-w-4xl mx-auto px-4 lg:px-8 pt-4 lg:pt-8 pb-24 lg:pb-10 flex flex-col gap-3">
      <h1 className="font-headline text-lg font-semibold flex items-center gap-2">
        Agri-Assistant
        <span className="px-1.5 rounded bg-primary text-on-primary text-[10px]">IA</span>
      </h1>
      <Carte titre="Bientôt disponible">
        <div className="flex items-start gap-3 text-on-surface-variant">
          <Icone nom="psychiatry" className="text-[22px] shrink-0" />
          <p className="text-sm">
            L’assistant sera relié à votre modèle et connaîtra la météo, le sol et l’alerte de semis de
            votre zone pour répondre à vos questions sur l’arachide.
          </p>
        </div>
      </Carte>
    </div>
  )
}