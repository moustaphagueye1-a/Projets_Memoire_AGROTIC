import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router'
import { getUser } from './api.js'
import Splash from './pages/Splash.jsx'
import Auth from './pages/Auth.jsx'
import Application from './pages/Application.jsx'

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [splash, setSplash] = useState(true)

  // Au démarrage : est-on déjà connecté ?
  useEffect(() => {
    getUser()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false))
  }, [])

  // L'écran vert reste 2,5 secondes
  useEffect(() => {
    const timer = setTimeout(() => setSplash(false), 5500)
    return () => clearTimeout(timer)
  }, [])

  if (splash || loading) return <Splash />

  const authPage = (mode) =>
    user ? <Navigate to="/" replace /> : <Auth key={mode} mode={mode} onLogin={setUser} />

  return (
    <Routes>
      <Route path="/connexion" element={authPage('login')} />
      <Route path="/inscription" element={authPage('register')} />
      <Route
        path="/"
        element={
          user ? <Application user={user} onLogout={() => setUser(null)} /> : <Navigate to="/connexion" replace />
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}