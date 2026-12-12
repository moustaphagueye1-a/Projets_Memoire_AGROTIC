// Position de l'utilisateur : GPS du navigateur, ou une ville choisie dans la liste.
const CLE = 'agri_position'

export const VILLES = [
  
 
  { nom: 'Kaolack', lat: 14.15, lon: -16.07 }
  
]

// Distance en km entre deux points (formule de haversine)
export function distanceKm(a, b) {
  const rad = (x) => (x * Math.PI) / 180
  const h =
    Math.sin(rad(b.lat - a.lat) / 2) ** 2 +
    Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lon - a.lon) / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(h))
}

export function villeProche(pos) {
  return VILLES.map((v) => ({ nom: v.nom, km: distanceKm(pos, v) })).sort((a, b) => a.km - b.km)[0]
}

export function lirePosition() {
  try {
    const p = JSON.parse(localStorage.getItem(CLE))
    return Number.isFinite(p?.lat) && Number.isFinite(p?.lon) ? p : null
  } catch {
    return null
  }
}

export function sauverPosition(pos) {
  try {
    localStorage.setItem(CLE, JSON.stringify(pos))
  } catch {
    // stockage indisponible : la position sera redemandée à la prochaine visite
  }
}

export function oublierPosition() {
  try {
    localStorage.removeItem(CLE)
  } catch {
    // rien à faire
  }
}

// Demande la position au navigateur (une fenêtre d'autorisation s'ouvre)
export function demanderPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      return reject(new Error('La localisation n’est pas disponible sur cet appareil. Choisissez votre ville.'))
    }
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ lat: p.coords.latitude, lon: p.coords.longitude, source: 'gps' }),
      (e) =>
        reject(
          new Error(
            e.code === 1
              ? 'Localisation refusée. Choisissez votre ville dans la liste.'
              : 'Position introuvable. Choisissez votre ville dans la liste.'
          )
        ),
      { timeout: 15000, maximumAge: 600000 }
    )
  })
}