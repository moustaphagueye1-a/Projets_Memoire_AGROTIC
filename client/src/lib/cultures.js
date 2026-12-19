// Cultures suivies par l'application (codes envoyés par Django : arachide, mil, mais, sorgho).
export const CULTURES = [['arachide', 'Arachide'], ['mil', 'Mil'], ['mais', 'Maïs'], ['sorgho', 'Sorgho']]

const NOMS = { arachide: 'Arachide', mil: 'Mil', mais: 'Maïs', sorgho: 'Sorgho' }
const DE = { arachide: 'd’arachide', mil: 'de mil', mais: 'de maïs', sorgho: 'de sorgho' }

// « Arachide », « Mil », « Maïs » ou « Sorgho » (arachide par défaut, comme Django)
export const nomCulture = (c) => NOMS[c] || NOMS.arachide
// « d’arachide », « de mil », « de maïs » ou « de sorgho »
export const deCulture = (c) => DE[c] || DE.arachide
