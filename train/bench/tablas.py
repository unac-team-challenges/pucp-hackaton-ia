"""Tablas nuevas derivadas SOLO de la data oficial (regla 4: "crear variables nuevas a partir de la data oficial").

Genera en out/ (float16, todas las horas de train y de test, grilla WRF 70x35, fila 0 = sur):
  tab_fis_{tr,te}.npy  (n,10,70,35) física: T corregida por altitud, RH recalculada a la altura real, rapidez,
                       viento contra la ladera, coseno cenital, incidencia solar sobre la ladera, régimen del dominio (4)
  tab_mos_{tr,te}.npy  (n,4,70,35)  MOS lineal por píxel y por hora UTC (anomalía / anom_sd). Train = fuera de pliegue
                       (5 bloques temporales); val y test = ajustado con todo trn.
  tab_ini_{tr,te}.npy  (n,4,70,35)  MOS de las 00 UTC del MISMO día (estado inicial estimado del WRF reiniciado)
Las anomalías se calculan frente a la media por hora y píxel de trn (18-feb..15-jun). Solo usa horas <= t.
"""
import numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter
from common import TRN_END, load, split, hour, interp, climatology, OUT

d = load(); trn, val, ev = split(d['ttr'])
import os
# TAU>0 (días): MOS ponderado por recencia exp(-edad/TAU), edad frente al fin de trn (recencia2.py: tau=60 +0.009).
# Solo regenera mos e ini, con sufijo _t<TAU>; fis queda igual.
TAU = float(os.environ.get('TAU', 0)); SUF = f'_t{int(TAU)}' if TAU else ''
# TODO=1 (P0, envío final): el MOS se ajusta con todo el train (18-feb..30-jun); filas de train fuera de pliegue
# (5 bloques sobre todo el train) y test ajustado con todo. Sufijo _todo. fis no cambia. Normalización (clim, asd) = trn.
TODO = os.environ.get('TODO') == '1'
if TODO: SUF += '_todo'
# ANCHOR=gamma (agente A6, idea 3; Rothenhäusler 2021): anchor regression en el MOS, robusta al cambio de régimen.
# Anclas = media móvil causal de 10 días de la anomalía media del dominio del GFS (RH, T, U, V) + constante.
ANCHOR = float(os.environ.get('ANCHOR', 0))
if ANCHOR: SUF += f'_a{ANCHOR:g}'
if TRN_END: assert not TODO; SUF += '_g' + TRN_END[4:8]   # simulación de hueco: tab_mos_g0601, ...
ttr, tte = d['ttr'], d['tte']
Gtr, Gte = interp(d['Xtr'], d).astype(np.float64), interp(d['Xte'], d).astype(np.float64)
dem = d['dem'].astype(np.float64)
zc = gaussian_filter(dem, 4, mode='nearest')  # shortcut: orografía GFS aproximada suavizando el DEM (~27 km); la real no se entrega
dzy, dzx = np.gradient(dem, 3000.0)           # fila hacia el norte, columna hacia el este
GAM, HS = 6.5e-3, 8000.0


def es(Tk):  # presión de vapor de saturación (hPa), Bolton
    Tc = Tk - 273.15
    return 6.112 * np.exp(17.67 * Tc / (Tc + 243.5))


def solar(t):
    """cos cenital e incidencia sobre la ladera, (n,70,35). Usa fecha y hora UTC (no es rasgo de estación: la
    declinación del test, +23..+17°, cae dentro del rango de train, -12..+23°)."""
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    doy = ts.day_of_year.values[:, None, None]; hr = ts.hour.values[:, None, None]
    LAT, LON = np.meshgrid(np.radians(d['wlat']), d['wlon'], indexing='ij')
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365)
    ha = np.radians(15 * (hr + LON / 15 - 12))  # ángulo horario con hora solar local
    cz = np.sin(LAT) * np.sin(dec) + np.cos(LAT) * np.cos(dec) * np.cos(ha)
    az = np.arctan2(np.sin(ha), np.cos(ha) * np.sin(LAT) - np.tan(dec) * np.cos(LAT)) + np.pi  # azimut desde el norte
    slope = np.arctan(np.hypot(dzx, dzy)); asp = np.arctan2(-dzx, -dzy) % (2 * np.pi)   # orientación hacia donde baja
    sz = np.sqrt(np.clip(1 - cz ** 2, 0, 1))
    inc = cz * np.cos(slope) + sz * np.sin(slope) * np.cos(az - asp)
    return np.clip(cz, 0, None), np.clip(inc, 0, None) * (cz > 0)


def fisica(G, t):
    T = G[..., 1] - GAM * (dem - zc)                                  # T llevada a la altura real
    e = G[..., 0] / 100 * es(G[..., 1]) * np.exp(-(dem - zc) / HS)    # q constante: e escala con la presión
    RH = np.clip(100 * e / es(T), 0, 110)
    spd = np.hypot(G[..., 2], G[..., 3])
    up = G[..., 2] * dzx + G[..., 3] * dzy                            # viento contra la ladera (>0 sube)
    cz, inc = solar(t)
    return np.stack([T, RH, spd, up, cz, inc], 1)                     # (n,6,70,35)


Ftr, Fte = fisica(Gtr, ttr), fisica(Gte, tte)
# anomalía por hora y píxel (canales 0-3); los solares van crudos
fclim = np.stack([Ftr[trn][hour(ttr[trn]) == k, :4].mean(0) for k in range(24)])
Ftr[:, :4] -= fclim[hour(ttr)]; Fte[:, :4] -= fclim[hour(tte)]
# régimen: anomalía media del dominio del GFS crudo (4) como mapas constantes
Xc = np.stack([d['Xtr'][trn][hour(ttr[trn]) == k].mean(0) for k in range(24)])
reg = lambda X, t: np.broadcast_to((X - Xc[hour(t)]).mean((1, 2))[:, :, None, None], (len(X), 4, 70, 35))
Ftr = np.concatenate([Ftr, reg(d['Xtr'], ttr)], 1); Fte = np.concatenate([Fte, reg(d['Xte'], tte)], 1)
mu, sd = Ftr[trn].mean((0, 2, 3), keepdims=True), Ftr[trn].std((0, 2, 3), keepdims=True)
if not TAU and not TODO and not TRN_END and not ANCHOR: np.save(f'{OUT}/tab_fis_tr.npy', ((Ftr - mu) / sd).astype(np.float16)); np.save(f'{OUT}/tab_fis_te.npy', ((Fte - mu) / sd).astype(np.float16))
print('fis listo', Ftr.shape)

# MOS por píxel y hora, fuera de pliegue en trn
Y = d['Ytr'].astype(np.float64); clim = climatology(d['Ytr'][trn], ttr[trn]).astype(np.float64)
asd = (Y[trn] - clim[hour(ttr[trn])]).std((0, 1, 2))
A = lambda G: np.concatenate([np.ones(G.shape[:3] + (1,)), G], -1)
htr, hte = hour(ttr), hour(tte)
itr = np.arange(len(ttr)) if TODO else np.where(trn)[0]; folds = np.array_split(itr, 5)
Mtr = np.zeros_like(Y); Mte = np.zeros(Gte.shape)
tsx = pd.to_datetime(ttr, format='%Y%m%d%H'); edad = (tsx[itr].max() - tsx).days.values.astype(float)
WREC = np.exp(-edad / TAU) if TAU else np.ones(len(ttr))


if ANCHOR:
    from common import roll_mean
    _an = (d['Xtr'] - Xc[htr]).mean((1, 2))[:, None, None, :]
    ANC = np.concatenate([np.ones((len(ttr), 1)), roll_mean(_an, ttr, 240).reshape(len(ttr), 4)], 1)


def anchor_tf(Z, fit_idx):
    """(I + (sqrt(gamma)-1) P_A) Z sobre el eje de muestras; P_A = proyección sobre las anclas de las horas de ajuste."""
    Aa = ANC[fit_idx]; Zf = Z.reshape(len(fit_idx), -1)
    return (Zf + (np.sqrt(ANCHOR) - 1) * Aa @ np.linalg.lstsq(Aa, Zf, rcond=None)[0]).reshape(Z.shape)


def fit_pred(fit_idx, pred_G):
    Af = A(Gtr[fit_idx]); n = len(fit_idx); lam = 1e-3 * n; w = WREC[fit_idx] / WREC[fit_idx].mean()
    Yf = Y[fit_idx]
    if ANCHOR: Af, Yf = anchor_tf(Af, fit_idx), anchor_tf(Yf, fit_idx)
    AtA = np.einsum('n,nijk,nijl->ijkl', w, Af, Af) + lam * np.eye(5); AtA[..., 0, 0] -= lam
    Ap = A(pred_G)
    return np.stack([np.einsum('nijk,ijk->nij', Ap, np.linalg.solve(AtA, np.einsum('n,nijk,nij->ijk', w, Af, Yf[..., v])[..., None])[..., 0])
                     for v in range(4)], -1)


for k in range(24):
    for f in folds:
        fk = f[htr[f] == k]; rest = np.setdiff1d(itr, f); rest = rest[htr[rest] == k]
        if len(fk): Mtr[fk] = fit_pred(rest, Gtr[fk])
    allk = itr[htr[itr] == k]
    vk = np.where(~trn & (htr == k))[0] if not TODO else []
    if len(vk): Mtr[vk] = fit_pred(allk, Gtr[vk])
    tk = np.where(hte == k)[0]
    if len(tk): Mte[tk] = fit_pred(allk, Gte[tk])
Atr = ((Mtr - clim[htr]) / asd).transpose(0, 3, 1, 2); Ate = ((Mte - clim[hte]) / asd).transpose(0, 3, 1, 2)
np.save(f'{OUT}/tab_mos{SUF}_tr.npy', Atr.astype(np.float16)); np.save(f'{OUT}/tab_mos{SUF}_te.npy', Ate.astype(np.float16))
ok = ev; r = np.sqrt(((Mtr[ok] - Y[ok]) ** 2).mean((0, 1, 2)))
print('mos listo; RMSE val 3h (RH,T,U,V):', r.round(3))


def init00(Aall, t):
    """Para cada hora, el MOS de las 00 UTC de su mismo día; si falta esa hora, el de la propia hora."""
    day = np.array([k[:8] for k in t]); pos = {k: i for i, k in enumerate(t)}
    idx = np.array([pos.get(dd + '00', i) for i, dd in enumerate(day)])
    return Aall[idx]


np.save(f'{OUT}/tab_ini{SUF}_tr.npy', init00(Atr, ttr).astype(np.float16)); np.save(f'{OUT}/tab_ini{SUF}_te.npy', init00(Ate, tte).astype(np.float16))
print('ini listo')
