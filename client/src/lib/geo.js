// Mesures d'un contour : liste de points [longitude, latitude]. Même calcul que exploitation/geometrie.py.
const R = 6371008.8
const rad = (x) => (x * Math.PI) / 180

function enMetres(contour) {
  const lat0 = rad(contour.reduce((s, p) => s + p[1], 0) / contour.length)
  return contour.map(([lon, lat]) => [rad(lon) * Math.cos(lat0) * R, rad(lat) * R])
}

export function mesurer(contour) {
  if (contour.length < 3) return { surfaceHa: 0, perimetreM: 0 }
  const pts = enMetres(contour)
  const [x0, y0] = pts[0]
  let aire = 0
  let perimetre = 0
  pts.forEach((a, i) => {
    const b = pts[(i + 1) % pts.length]
    aire += (a[0] - x0) * (b[1] - y0) - (b[0] - x0) * (a[1] - y0)
    perimetre += Math.hypot(b[0] - a[0], b[1] - a[1])
  })
  return { surfaceHa: Math.abs(aire) / 2 / 10000, perimetreM: perimetre }
}

const cote = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

export function seCroise(contour) {
  if (contour.length < 4) return false
  const pts = enMetres(contour)
  const n = pts.length
  for (let i = 0; i < n; i++) {
    const a = pts[i]
    const b = pts[(i + 1) % n]
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue
      const c = pts[j]
      const d = pts[(j + 1) % n]
      if (cote(a, b, c) * cote(a, b, d) < 0 && cote(c, d, a) * cote(c, d, b) < 0) return true
    }
  }
  return false
}