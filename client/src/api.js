const API = import.meta.env.VITE_API_URL
const ROOT = API.replace(/\/auth\/?$/, '') // http://localhost:8000/api

async function request(path, body, method = body ? 'POST' : 'GET', base = API) {
  let response
  try {
    response = await fetch(base + path, {
      method,
      credentials: 'include', // envoie et reçoit les cookies JWT
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new Error('Serveur injoignable. Django est-il lancé ?')
  }
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const message = Object.values(data).flat().join(' ')
    throw new Error(message || `Erreur ${response.status}`)
  }
  return data
}

export const getUser = () => request('/user/')
export const login = (email, password) => request('/login/', { email, password })
export const register = ({ prenom, nom, telephone, email, password }) =>
  request('/registration/', {
    prenom,
    nom,
    telephone,
    email,
    password1: password,
    password2: password,
  })
export const googleLogin = (token) => request('/google/', { access_token: token })
export const logout = () => request('/logout/', undefined, 'POST')

// Données agricoles d'une position (coordonnées arrondies à 2 décimales, environ 1 km)
export const getZone = (lat, lon) =>
  request(`/zone/?lat=${lat.toFixed(2)}&lon=${lon.toFixed(2)}`, undefined, 'GET', ROOT)

// Une donnée générale (meteo, pluviometrie, sol, nasa) ou une fonction (semis), appelée à la demande
const position = (lat, lon) => `?lat=${lat.toFixed(2)}&lon=${lon.toFixed(2)}`
// parcelleId : pour le sol, moyenne sur la surface de la parcelle tracée (sinon sol du point central)
export const getDonnee = (nom, lat, lon, parcelleId) =>
  request(`/donnees/${nom}/${position(lat, lon)}${parcelleId ? `&parcelle=${parcelleId}` : ''}`, undefined, 'GET', ROOT)
export const getFonction = (nom, lat, lon, cycle) =>
  request(`/fonctions/${nom}/${position(lat, lon)}${cycle ? `&cycle=${cycle}` : ''}`, undefined, 'GET', ROOT)

// Récolte : le résultat dépend de la culture de l'agriculteur (date de semis, cycle de la variété)
// Exploitation de l'agriculteur : variétés (catalogue), parcelles et campagnes enregistrées en base
const EXPLOITATION = '/exploitation'
export const getVarietes = () => request(`${EXPLOITATION}/varietes/`, undefined, 'GET', ROOT) // toutes les cultures ; chaque variété porte sa culture
export const getParcelles = () => request(`${EXPLOITATION}/parcelles/`, undefined, 'GET', ROOT)
export const creerParcelle = (nom, lat, lon) =>
  request(`${EXPLOITATION}/parcelles/`, { nom, latitude: lat, longitude: lon }, 'POST', ROOT)
export const supprimerParcelle = (id) => request(`${EXPLOITATION}/parcelles/${id}/`, undefined, 'DELETE', ROOT)
export const getCampagnes = (parcelleId) => request(`${EXPLOITATION}/campagnes/?parcelle=${parcelleId}`, undefined, 'GET', ROOT)
export const creerCampagne = (donnees) => request(`${EXPLOITATION}/campagnes/`, donnees, 'POST', ROOT)
export const modifierCampagne = (id, donnees) => request(`${EXPLOITATION}/campagnes/${id}/`, donnees, 'PATCH', ROOT)
export const supprimerCampagneApi = (id) => request(`${EXPLOITATION}/campagnes/${id}/`, undefined, 'DELETE', ROOT)
export const terminerCampagneApi = (id) => request(`${EXPLOITATION}/campagnes/${id}/terminer/`, {}, 'POST', ROOT)

// Récolte et pauses sèches d'une campagne enregistrée : position, semis, cycle et variété viennent de la base
export const getRecolte = (campagneId) => request(`/recolte/?campagne=${campagneId}`, undefined, 'GET', ROOT)
export const getPauses = (campagneId) => request(`/pauses/?campagne=${campagneId}`, undefined, 'GET', ROOT)

// Contour tracé sur l'image satellite : liste de points [longitude, latitude]
export const creerParcelleContour = (nom, contour) =>
  request(`${EXPLOITATION}/parcelles/`, { nom, contour }, 'POST', ROOT)
export const modifierParcelle = (id, donnees) => request(`${EXPLOITATION}/parcelles/${id}/`, donnees, 'PATCH', ROOT)
export const getSatellite = (id) => request(`${EXPLOITATION}/parcelles/${id}/satellite/`, undefined, 'GET', ROOT)

// Variétés (arachide ou mil) classées pour la zone d'une parcelle
export const getVarietesAdaptees = (parcelleId, culture = 'arachide') =>
  request(`${EXPLOITATION}/varietes/adaptees/?parcelle=${parcelleId}&culture=${culture}`, undefined, 'GET', ROOT)