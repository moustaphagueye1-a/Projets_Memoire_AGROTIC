import { fr, jourMois } from '../components/Cartes.jsx'

// Alertes déduites des données et fonctions qu'elles déclarent dans le catalogue (voir « alertes »).
// Chaque règle ne s'applique que si sa donnée est disponible : une panne n'empêche pas les autres.
export function construireAlertes({ meteo, pluviometrie }, { semis }, recolte) {
  const liste = []

  // Récolte de la campagne en cours : annonce avant la fin du cycle, puis cycle atteint
  if (recolte?.ok && (recolte.statut === 'approche' || recolte.statut === 'maturite')) {
    const atteint = recolte.statut === 'maturite'
    liste.push({
      niveau: !atteint ? 'info' : recolte.niveau === 'bon' ? 'success' : 'warning',
      icone: 'agriculture',
      titre: atteint ? 'Récolte : cycle atteint' : 'Récolte proche',
      texte: recolte.message,
    })
  }

  if (semis?.ok) {
    // conseil : présent quand le cycle de la variété est connu et que la zone est couverte par l'étude
    const conseil = semis.conseil
    const score = conseil?.score != null ? ` Score : ${fr(conseil.score)} % (cycle de ${conseil.cycle} jours).` : ''
    if (semis.etat === 'faux_depart') {
      liste.push({ niveau: 'warning', icone: 'warning', titre: 'Faux départ détecté', texte: conseil?.message || semis.message })
    } else if (semis.etat === 'semis_possible' || semis.etat === 'saison_confirmee') {
      const pluie = semis.debut ? `Pluie utile du ${jourMois(semis.debut)}.` : ''
      liste.push({
        niveau: conseil?.code === 'trop_tard' ? 'warning' : 'success',
        icone: 'grass',
        titre: conseil?.message || semis.message,
        texte: pluie + score,
      })
    }
  }

  if (pluviometrie?.ok) {
    const hier = pluviometrie.pluies.at(-2)
    if (hier && hier.mm >= 10) {
      liste.push({ niveau: 'success', icone: 'rainy', titre: `Pluie hier : ${fr(hier.mm)} mm`, texte: 'Relevé sur votre zone.' })
    }
    if (semis?.ok && semis.etat !== 'hors_saison' && pluviometrie.jours_secs >= 7) {
      liste.push({
        niveau: 'warning',
        icone: 'sunny',
        titre: `Pause sèche ${pluviometrie.jours_secs_incomplets ? 'd’au moins' : 'de'} ${pluviometrie.jours_secs} jours`,
        texte: 'Attendez la prochaine pluie utile avant de semer.',
      })
    }
  }

  if (meteo?.ok) {
    const forte = meteo.previsions.find((p) => p.mm >= 20)
    if (forte) {
      liste.push({
        niveau: 'warning',
        icone: 'thunderstorm',
        titre: `Forte pluie annoncée le ${jourMois(forte.date)}`,
        texte: `${fr(forte.mm)} mm prévus (probabilité ${fr(forte.proba, 0)} %).`,
      })
    }
  }
  return liste
}