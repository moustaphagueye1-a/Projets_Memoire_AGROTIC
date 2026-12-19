// Cultures suivies par l'application (codes envoyés par Django : arachide, mil, mais).
export const CULTURES = [['arachide', 'Arachide'], ['mil', 'Mil'], ['mais', 'Maïs']]

const NOMS = { arachide: 'Arachide', mil: 'Mil', mais: 'Maïs' }
const DE = { arachide: 'd’arachide', mil: 'de mil', mais: 'de maïs' }

// « Arachide », « Mil » ou « Maïs » (arachide par défaut, comme Django)
export const nomCulture = (c) => NOMS[c] || NOMS.arachide
// « d’arachide », « de mil » ou « de maïs »
export const deCulture = (c) => DE[c] || DE.arachide
