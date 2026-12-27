"""ET0 journalière de Kaolack : données NASA POWER + formule FAO-56 Penman-Monteith.

À lancer depuis le dossier backend : python extraire_et0.py
Produit : et0_kaolack.csv (colonne et0_mm, 1981 au 30/11/2026).
"""
import numpy as np
import pandas as pd
import requests

LAT, LON, ALT = 14.15, -16.07, 8.0   # coordonnées approximatives, altitude en mètres (à vérifier)
URL = 'https://power.larc.nasa.gov/api/temporal/daily/point'
VARIABLES = 'T2M,T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN'


def e0(t):
    """Pression de vapeur saturante (kPa) à la température t (°C)."""
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def et0_fao56(tmax, tmin, rh_moy, u2, rs, lat, jour, alt):
    """ET0 (mm/jour) par Penman-Monteith FAO-56 (Allen et al., 1998), flux de chaleur du sol nul.

    rh_moy en %, u2 en m/s à 2 m, rs en MJ/m2/jour, jour = numéro du jour dans l'année.
    L'humidité réelle est tirée de l'humidité relative moyenne (équation 19 de FAO-56).
    """
    tmoy = (tmax + tmin) / 2.0
    es = (e0(tmax) + e0(tmin)) / 2.0
    ea = rh_moy / 100.0 * es
    delta = 4098.0 * e0(tmoy) / (tmoy + 237.3) ** 2
    pression = 101.3 * ((293.0 - 0.0065 * alt) / 293.0) ** 5.26
    gamma = 0.000665 * pression
    phi = np.radians(lat)
    dr = 1.0 + 0.033 * np.cos(2 * np.pi * jour / 365.0)
    decl = 0.409 * np.sin(2 * np.pi * jour / 365.0 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(decl), -1.0, 1.0))
    ra = (24 * 60 / np.pi) * 0.0820 * dr * (
        ws * np.sin(phi) * np.sin(decl) + np.cos(phi) * np.cos(decl) * np.sin(ws))
    rso = (0.75 + 2e-5 * alt) * ra
    rns = 0.77 * rs
    rapport = np.clip(rs / rso, 0.3, 1.0)
    rnl = 4.903e-9 * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2.0 * (
        0.34 - 0.14 * np.sqrt(ea)) * (1.35 * rapport - 0.35)
    rn = rns - rnl
    num = 0.408 * delta * rn + gamma * 900.0 / (tmoy + 273.0) * u2 * (es - ea)
    return num / (delta + gamma * (1.0 + 0.34 * u2))


def telecharger(debut, fin):
    r = requests.get(URL, params={'parameters': VARIABLES, 'community': 'AG',
                                  'longitude': LON, 'latitude': LAT,
                                  'start': debut, 'end': fin, 'format': 'JSON'}, timeout=180)
    r.raise_for_status()
    df = pd.DataFrame(r.json()['properties']['parameter'])
    df.index = pd.to_datetime(df.index, format='%Y%m%d')
    return df.replace(-999, np.nan)


def calculer(df):
    df = df.sort_index().interpolate(limit=3)
    rs = df['ALLSKY_SFC_SW_DWN']
    if rs.mean() < 12:      # Kaolack reçoit environ 20 MJ/m2/jour : sinon l'unité est le kWh/m2/jour
        print('Rayonnement lu en kWh/m2/jour : conversion en MJ/m2/jour (x 3,6)')
        rs = rs * 3.6
    et0 = et0_fao56(df['T2M_MAX'], df['T2M_MIN'], df['RH2M'], df['WS2M'], rs,
                    LAT, df.index.dayofyear.values, ALT)
    return pd.DataFrame({'et0_mm': et0, 'tmax': df['T2M_MAX'], 'tmin': df['T2M_MIN'],
                         'rh': df['RH2M'], 'vent_2m': df['WS2M'], 'rs_mj': rs})


def main():
    morceaux = []
    for debut, fin in (('19810101', '19951231'), ('19960101', '20101231'),
                       ('20110101', '20261130')):
        print('Téléchargement NASA POWER', debut, fin)
        morceaux.append(telecharger(debut, fin))
    df = calculer(pd.concat(morceaux))
    df[['et0_mm']].round(2).to_csv('et0_kaolack.csv', index_label='date')
    print(len(df), 'jours, valeurs manquantes :', int(df['et0_mm'].isna().sum()))
    mensuel = df['et0_mm'].groupby(df.index.month).mean().round(1)
    print('ET0 moyenne par mois (mm/jour) :')
    print(mensuel.to_string())
    print('Fichier écrit : et0_kaolack.csv')


if __name__ == '__main__':
    main()