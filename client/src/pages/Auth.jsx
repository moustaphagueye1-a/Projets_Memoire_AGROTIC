import { useState } from 'react'
import { Link } from 'react-router'
import { getUser, googleLogin, login, register } from '../api.js'

const box =
  'flex items-center gap-2 min-h-12 px-3 rounded-xl bg-white border border-outline-variant focus-within:border-primary'

function Field({ label, icon, children, ...props }) {
  return (
    <label className="flex flex-col gap-1">
      <span className="text-xs font-semibold">{label}</span>
      <div className={box}>
        <span className="material-symbols-outlined text-on-surface-variant">{icon}</span>
        <input required className="flex-1 min-w-0 text-sm outline-none" {...props} />
        {children}
      </div>
    </label>
  )
}

const tab = (active) =>
  `py-3 rounded-lg text-center text-xs font-semibold ${
    active ? 'bg-white text-primary shadow-sm' : 'text-on-surface-variant'
  }`

export default function Auth({ mode, onLogin }) {
  const isRegister = mode === 'register'
  const [form, setForm] = useState({ prenom: '', nom: '', telephone: '', email: '', password: '' })
  const [showPassword, setShowPassword] = useState(false)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  function changePhone(e) {
    let chiffres = e.target.value.replace(/\D/g, '')
    if (chiffres.length > 9) chiffres = chiffres.replace(/^(00)?221/, '')
    setForm({ ...form, telephone: chiffres.slice(0, 9) })
  }

  async function run(action) {
    setBusy(true)
    setMessage('')
    try {
      await action()
      onLogin(await getUser())
    } catch (error) {
      setMessage(error.message)
    } finally {
      setBusy(false)
    }
  }

  function submit(e) {
    e.preventDefault()
    const telephone = '+221' + form.telephone
    run(() =>
      isRegister ? register({ ...form, telephone }) : login(form.email, form.password)
    )
  }

  function withGoogle() {
    if (!window.google) return setMessage('Google n’est pas encore chargé. Réessayez.')
    window.google.accounts.oauth2
      .initTokenClient({
        client_id: import.meta.env.VITE_GOOGLE_CLIENT_ID,
        scope: 'openid email profile',
        callback: (resp) => {
          if (resp.error) return setMessage('Connexion Google refusée.')
          run(() => googleLogin(resp.access_token))
        },
      })
      .requestAccessToken()
  }

  return (
    <main className="min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-lg flex flex-col gap-5">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-primary text-on-primary flex items-center justify-center">
            <span className="material-symbols-outlined">eco</span>
          </div>
          <span className="font-headline font-bold text-primary">AGRI-ALERTE</span>
        </div>

        <div>
          <h1 className="font-headline text-2xl font-bold">Bienvenue sur votre espace agricole</h1>
          <p className="text-sm text-on-surface-variant">
            Connectez-vous pour suivre la pluie, l’humidité du sol et le meilleur moment pour semer.
          </p>
        </div>

        <nav className="grid grid-cols-2 gap-1 p-1 rounded-xl bg-[#EAF3E8]">
          <Link to="/connexion" className={tab(!isRegister)}>Connexion</Link>
          <Link to="/inscription" className={tab(isRegister)}>Inscription</Link>
        </nav>

        <div className="bg-white border border-outline-variant rounded-2xl p-4 flex flex-col gap-4">
          {message && (
            <p role="alert" className="p-3 rounded-xl bg-danger-container text-on-danger-container text-sm">
              {message}
            </p>
          )}

          <form onSubmit={submit} className="flex flex-col gap-3">
            {isRegister && (
              <>
                <Field label="Prénom" icon="person" name="prenom" value={form.prenom} onChange={change} />
                <Field label="Nom" icon="badge" name="nom" value={form.nom} onChange={change} />
                <label className="flex flex-col gap-1">
                  <span className="text-xs font-semibold">Téléphone</span>
                  <div className={box}>
                    <span className="material-symbols-outlined text-on-surface-variant">call</span>
                    <span className="text-sm font-semibold">+221</span>
                    <input
                      type="tel"
                      required
                      pattern="[0-9]{9}"
                      title="Saisissez les 9 chiffres de votre numéro"
                      placeholder="771234567"
                      value={form.telephone}
                      onChange={changePhone}
                      className="flex-1 min-w-0 text-sm outline-none"
                    />
                  </div>
                </label>
              </>
            )}

            <Field label="E-mail" icon="mail" name="email" type="email" value={form.email} onChange={change} />
            <Field
              label="Mot de passe"
              icon="lock"
              name="password"
              type={showPassword ? 'text' : 'password'}
              value={form.password}
              onChange={change}
            >
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                aria-label="Afficher ou masquer le mot de passe"
                className="material-symbols-outlined text-on-surface-variant"
              >
                {showPassword ? 'visibility_off' : 'visibility'}
              </button>
            </Field>

            <button disabled={busy} className="min-h-12 rounded-xl bg-primary text-on-primary text-sm font-semibold disabled:opacity-50">
              {busy ? 'Patientez…' : isRegister ? 'Créer mon compte' : 'Se connecter'}
            </button>
          </form>

          <div className="flex items-center gap-3 text-xs text-on-surface-variant">
            <div className="h-px flex-1 bg-outline-variant" />
            ou
            <div className="h-px flex-1 bg-outline-variant" />
          </div>

          <button type="button" onClick={withGoogle} disabled={busy} className="min-h-12 rounded-xl border border-outline-variant text-sm font-semibold">
            Continuer avec Google
          </button>
        </div>
      </div>
    </main>
  )
}