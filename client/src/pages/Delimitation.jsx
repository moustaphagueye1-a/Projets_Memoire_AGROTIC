import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { enregistrerContour, useExploitation } from '../lib/exploitation.js'
import { mesurer, seCroise } from '../lib/geo.js'
import { VILLES } from '../lib/position.js'

// Imagerie satellite à haute résolution (photo, pas un plan). Elle sert à repérer et tracer le champ ;
// ce n'est pas une image du jour. Le suivi daté vient de Sentinel-2, sur le tableau de bord.
const TUILES = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
const CREDIT = 'Imagerie &copy; Esri, Maxar, Earthstar Geographics'

const sommet = L.divIcon({
  className: '',
  html: '<span style="display:block;width:18px;height:18px;border-radius:50%;background:#fff;border:3px solid #16A34A"></span>',
  iconSize: [18, 18],
  iconAnchor: [9, 9],
})
const enLatLng = (points) => points.map(([lon, lat]) => [lat, lon])
const nombre = (n, decimales = 0) => n.toLocaleString('fr-FR', { maximumFractionDigits: decimales })

// Écran de tracé : navigation sur l'image satellite, un appui par angle du champ.
export default function Delimitation({ parcelle, depart, onValide, onAnnuler }) {
  const { parcelles } = useExploitation()
  const boite = useRef(null)
  const carte = useRef(null)
  const trace = useRef(null)
  const moi = useRef(null)
  const [points, setPoints] = useState(parcelle?.contour || [])
  const [nom, setNom] = useState(parcelle?.nom || (parcelles.length ? `Parcelle ${parcelles.length + 1}` : 'Mon champ'))
  const [message, setMessage] = useState('')
  const [localisation, setLocalisation] = useState(false)
  const [envoi, setEnvoi] = useState(false)

  const { surfaceHa, perimetreM } = mesurer(points)
  const croise = seCroise(points)

  useEffect(() => {
    const centre = depart || VILLES[0]
    const m = L.map(boite.current, { center: [centre.lat, centre.lon], zoom: 16, maxZoom: 19 })
    L.tileLayer(TUILES, { attribution: CREDIT, maxNativeZoom: 17, maxZoom: 19 }).addTo(m)
    L.control.scale({ imperial: false }).addTo(m)
    if (parcelle?.contour) m.fitBounds(enLatLng(parcelle.contour), { padding: [40, 40] })
    m.on('click', (e) => setPoints((liste) => [...liste, [e.latlng.lng, e.latlng.lat]]))
    trace.current = L.layerGroup().addTo(m)
    carte.current = m
    return () => m.remove()
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // Redessine le polygone et ses angles ; chaque angle peut être déplacé
  useEffect(() => {
    const groupe = trace.current
    groupe.clearLayers()
    const forme = L.polygon(enLatLng(points), { color: '#FFFFFF', weight: 2, fillColor: '#16A34A', fillOpacity: 0.25, interactive: false })
    forme.addTo(groupe)
    points.forEach(([lon, lat], i) => {
      const marque = L.marker([lat, lon], { icon: sommet, draggable: true }).addTo(groupe)
      marque.on('drag', () => {
        const copie = enLatLng(points)
        copie[i] = marque.getLatLng()
        forme.setLatLngs(copie)
      })
      marque.on('dragend', () => {
        const { lat: y, lng: x } = marque.getLatLng()
        setPoints((liste) => liste.map((p, j) => (j === i ? [x, y] : p)))
      })
    })
  }, [points])

  function localiser() {
    if (!navigator.geolocation) return setMessage('La localisation n’est pas disponible sur cet appareil.')
    setLocalisation(true)
    setMessage('')
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setLocalisation(false)
        const m = carte.current
        if (!m) return
        const ici = [coords.latitude, coords.longitude]
        moi.current?.remove()
        moi.current = L.layerGroup([
          L.circle(ici, { radius: coords.accuracy, color: '#2563EB', weight: 1, fillOpacity: 0.1, interactive: false }),
          L.circleMarker(ici, { radius: 6, color: '#fff', weight: 2, fillColor: '#2563EB', fillOpacity: 1, interactive: false }),
        ]).addTo(m)
        m.setView(ici, 17)
        if (coords.accuracy > 100) setMessage(`Position approximative (à ${nombre(coords.accuracy)} m près). Déplacez la carte jusqu’à votre champ.`)
      },
      () => {
        setLocalisation(false)
        setMessage('Position non disponible. Déplacez la carte jusqu’à votre champ.')
      },
      { enableHighAccuracy: true, timeout: 15000 }
    )
  }

  async function valider() {
    setEnvoi(true)
    setMessage('')
    const erreur = await enregistrerContour({ id: parcelle?.id, nom: nom.trim(), contour: points })
    setEnvoi(false)
    if (erreur) setMessage(erreur)
    else onValide()
  }

  const bouton = 'min-h-11 px-3 rounded-xl border border-outline-variant bg-white text-sm font-semibold disabled:opacity-50'

  return (
    <main className="max-w-3xl mx-auto px-4 py-4 flex flex-col gap-3">
      <header className="flex items-start justify-between gap-3">
        <div>
          <h1 className="font-headline text-lg font-semibold">Tracez votre champ</h1>
          <p className="text-sm text-on-surface-variant">Activez votre position, puis touchez chaque angle du champ.</p>
        </div>
        <button onClick={onAnnuler} className="text-sm font-semibold text-primary underline shrink-0">
          {parcelle?.contour ? 'Annuler' : 'Plus tard'}
        </button>
      </header>

      <button onClick={localiser} disabled={localisation} className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold disabled:opacity-50">
        {localisation ? 'Localisation en cours…' : 'Activer ma localisation'}
      </button>

      <div ref={boite} className="relative z-0 h-[55vh] min-h-80 rounded-2xl overflow-hidden border border-outline-variant" />

      <div className="flex gap-2">
        <button onClick={() => setPoints(points.slice(0, -1))} disabled={!points.length} className={bouton}>Retirer le dernier point</button>
        <button onClick={() => setPoints([])} disabled={!points.length} className={bouton}>Effacer</button>
      </div>

      <dl className="grid grid-cols-2 gap-2">
        <div className="bg-white border border-outline-variant rounded-xl p-3">
          <dt className="text-xs text-on-surface-variant">Surface</dt>
          <dd className="font-semibold">{points.length >= 3 && !croise ? `${nombre(surfaceHa, 2)} ha` : '—'}</dd>
        </div>
        <div className="bg-white border border-outline-variant rounded-xl p-3">
          <dt className="text-xs text-on-surface-variant">Périmètre</dt>
          <dd className="font-semibold">{points.length >= 3 && !croise ? `${nombre(perimetreM)} m` : '—'}</dd>
        </div>
      </dl>

      {(croise || message) && (
        <p role="alert" className="p-3 rounded-xl bg-warning-container text-on-warning-container text-sm">
          {croise ? 'Les côtés se croisent : déplacez un point ou retirez le dernier.' : message}
        </p>
      )}

      <label className="flex flex-col gap-1">
        <span className="text-xs font-semibold">Nom de la parcelle</span>
        <input value={nom} maxLength={100} onChange={(e) => setNom(e.target.value)} className="min-h-12 px-3 rounded-xl bg-white border border-outline-variant text-sm" />
      </label>

      <button
        onClick={valider}
        disabled={envoi || points.length < 3 || croise || !nom.trim()}
        className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold disabled:opacity-50"
      >
        {envoi ? 'Enregistrement…' : 'Valider le contour'}
      </button>
    </main>
  )
}