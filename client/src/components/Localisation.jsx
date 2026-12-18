import { useState } from 'react'
import { VILLES } from '../lib/position.js'

// Écran affiché tant que l'utilisateur n'a pas indiqué où se trouve son exploitation.
export default function Localisation({ occupe, message, onGps, onVille }) {
  const [ville, setVille] = useState('')
  return (
    <main className="min-h-screen px-4 py-8 max-w-xl mx-auto flex flex-col justify-center">
      <section className="bg-surface-container-lowest border border-outline-variant rounded-2xl p-4 flex flex-col gap-4">
        <div className="flex items-start gap-3">
          <span className="material-symbols-outlined text-secondary-green" aria-hidden="true">
            my_location
          </span>
          <div>
            <h1 className="font-headline text-[15px] font-semibold">Où se trouve votre exploitation ?</h1>
            <p className="text-sm text-on-surface-variant">
              Votre position sert à afficher la météo, les données NASA et le sol de votre zone. Elle
              reste dans votre navigateur ; pour ces données, le serveur reçoit des coordonnées arrondies.
              Le contour de votre champ, si vous le validez à l’écran suivant, est enregistré avec votre compte.
            </p>
          </div>
        </div>

        {message && (
          <p role="alert" className="p-3 rounded-xl bg-warning-container text-on-warning-container text-sm">
            {message}
          </p>
        )}

        <button
          onClick={onGps}
          disabled={occupe}
          className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold disabled:opacity-50"
        >
          {occupe ? 'Localisation en cours…' : 'Utiliser ma position'}
        </button>

        <div className="flex items-center gap-3 text-xs text-on-surface-variant">
          <div className="h-px flex-1 bg-outline-variant" />
          ou choisir une ville
          <div className="h-px flex-1 bg-outline-variant" />
        </div>

        <div className="flex gap-2">
          <select
            value={ville}
            onChange={(e) => setVille(e.target.value)}
            aria-label="Ville"
            className="flex-1 min-h-12 px-3 rounded-xl bg-white border border-outline-variant text-sm"
          >
            <option value="">Choisir…</option>
            {VILLES.map((v) => (
              <option key={v.nom} value={v.nom}>
                {v.nom}
              </option>
            ))}
          </select>
          <button
            disabled={!ville}
            onClick={() => onVille(VILLES.find((v) => v.nom === ville))}
            className="min-h-12 px-4 rounded-xl border border-outline-variant text-sm font-semibold disabled:opacity-50"
          >
            Valider
          </button>
        </div>
      </section>
    </main>
  )
}