"""Por qué fallan ciertos días: ratio por variable del starter, estado del GFS y de Y (WRF) por día. 1 hilo."""
import numpy as np
from common import load, Scorer, hour, C_TEST, OUT, split
d = load(); sc = Scorer(d)
t = d['ttr'][sc.ev]; day = np.array([k[:8] for k in t])
P = np.load(f'{OUT}/starter_s0.npz')['val']; y = sc.y
X = d['Xtr'][sc.ev]; trn = split(d['ttr'])[0]
clim_h = sc.clim[hour(t)]
# anomalía de Y y del GFS respecto a su climatología horaria de train (media de dominio)
Xc = np.stack([d['Xtr'][trn][hour(d['ttr'][trn]) == k].mean(0) for k in range(24)])[hour(t)]
print('día      | ratio starter RH T U V        | GFS: viento dir° vel | anom GFS RH T U V (media dominio) | anom WRF RH T U V')
for u in np.unique(day):
    m = day == u
    r = np.sqrt(((P[m] - y[m]) ** 2).mean((0, 1, 2))) / C_TEST
    gu, gv = X[m][..., 2].mean(), X[m][..., 3].mean()
    ax = (X[m] - Xc[m]).mean((0, 1, 2)); ay = (y[m] - clim_h[m]).mean((0, 1, 2))
    print(f'{u} | {np.round(r, 2)} | {np.degrees(np.arctan2(-gu, -gv)) % 360:5.0f} {np.hypot(gu, gv):4.1f} | {np.round(ax, 1)} | {np.round(ay, 1)}')
# ¿error de nivel (sesgo de dominio) o de patrón espacial? para días 18-21
m = np.isin(day, ['20240618', '20240619', '20240620', '20240621'])
e = P[m] - y[m]; bias = e.mean((1, 2), keepdims=True)
print('18-21 jun: fracción del MSE explicada por sesgo de dominio por hora (RH,T,U,V):', np.round((bias ** 2).mean((0, 1, 2)) / (e ** 2).mean((0, 1, 2)), 2))
e = P[~m] - y[~m]; bias = e.mean((1, 2), keepdims=True)
print('resto     : fracción del MSE explicada por sesgo de dominio por hora (RH,T,U,V):', np.round((bias ** 2).mean((0, 1, 2)) / (e ** 2).mean((0, 1, 2)), 2))
