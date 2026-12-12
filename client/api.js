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

// L'inscription ne pose pas les cookies JWT : on connecte donc l'utilisateur juste après
export const register = async ({ prenom, nom, telephone, email, password }) => {
  await request('/registration/', {
    prenom,
    nom,
    telephone,
    email,
    password1: password,
    password2: password,
  })
  return login(email, password) // le login pose les cookies
}

export const googleLogin = (token) => request('/google/', { access_token: token })
export const logout = () => request('/logout/', undefined, 'POST')

// Données agricoles d'une position (coordonnées arrondies à 2 décimales, environ 1 km)
export const getZone = (lat, lon) =>
  request(`/zone/?lat=${lat.toFixed(2)}&lon=${lon.toFixed(2)}`, undefined, 'GET', ROOT)

// Une donnée générale (meteo, pluviometrie, sol, nasa) ou une fonction (semis), appelée à la demande
const position = (lat, lon) => `?lat=${lat.toFixed(2)}&lon=${lon.toFixed(2)}`
export const getDonnee = (nom, lat, lon) =>
  request(`/donnees/${nom}/${position(lat, lon)}`, undefined, 'GET', ROOT)
export const getFonction = (nom, lat, lon) =>
  request(`/fonctions/${nom}/${position(lat, lon)}`, undefined, 'GET', ROOT)