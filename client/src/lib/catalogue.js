// Ce que l'application sait afficher et calculer. Deux familles séparées :
//  - DONNEES : générales, liées à aucune fonction. L'utilisateur choisit celles du tableau de bord.
//  - FONCTIONS : chacune déclare les données dont elle a besoin, et ne les appelle que si elle est utilisée.

export const DONNEES = {
  meteo: {
    titre: 'Météo',
    icone: 'partly_cloudy_day',
    description: 'Température, humidité, vent et prévisions à 3 jours (Open-Meteo).',
  },
  pluviometrie: {
    titre: 'Pluviométrie',
    icone: 'rainy',
    description: 'Pluies des 15 derniers jours, cumul et jours secs (Open-Meteo).',
  },
  sol: {
    titre: 'Sol',
    icone: 'landscape',
    description: 'Texture, carbone, pH et réserve utile (iSDAsoil et CIRAD).',
  },
  nasa: {
    titre: 'Climat NASA',
    icone: 'satellite_alt',
    description: 'Températures, rayonnement, ET0 et pluie des 7 derniers jours (NASA POWER).',
  },
}

// « semis » est calculé par Django, qui lit lui-même les pluies de la saison.
export const FONCTIONS = {
  semis: { donnees: ['pluviometrie'], fonctions: ['semis'] },
  // La récolte lit aussi la pluie du jour et les prévisions (Django les appelle) et les affiche dans sa partie ;
  // son résultat dépend de la campagne (semis, cycle) : voir lib/campagne.js.
  recolte: { donnees: ['pluviometrie', 'meteo'], fonctions: [] },
  situation: { donnees: ['pluviometrie'], fonctions: ['semis'] },
  alertes: { donnees: ['meteo', 'pluviometrie'], fonctions: ['semis'] },
}

// Données affichées par défaut sur le tableau de bord (l'utilisateur peut en ajouter ou en retirer)
export const WIDGETS_PAR_DEFAUT = ['meteo']