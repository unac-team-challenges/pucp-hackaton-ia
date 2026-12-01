"""ext P4b. ¿La pendiente residuo-RH vs anomalía de RH del GFS es estable en el tiempo? Se mide con el MOS τ=60
fuera de pliegue en trn (tab_mos_t60, 5 bloques) por quincenas, y en val con la mezcla R10 (fuera de pliegue).
Si la pendiente cambia de signo o de tamaño entre quincenas, la corrección P4 no viaja al test."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT
d = load(); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
cl = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
M = cl[h] + np.load(f'{OUT}/tab_mos_t60_tr.npy').astype(np.float64).transpose(0, 2, 3, 1) * asd
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
z = ((d['Xtr'] - Xc[h]) / xs).mean((1, 2))[:, 0]; r = (d['Ytr'][..., 0] - M[..., 0]).mean((1, 2))
m3 = h % 3 == 0
for q0 in pd.date_range('2024-02-18', '2024-06-30', freq='15D'):
    m = m3 & (ts >= q0) & (ts < q0 + pd.Timedelta(days=15))
    if m.sum() < 20: continue
    b = np.polyfit(z[m], r[m], 1)[0]
    print(f'{q0.date()} {"val" if val[m].any() else "trn"}  n={m.sum():3d}  z medio {z[m].mean():+.2f}  pendiente MOS {b:+.2f}')
P = np.load(f'{OUT}/ext_r10cv.npz')['val'][..., 0].astype(np.float64).mean((1, 2)); rv = d['Ytr'][ev][..., 0].mean((1, 2)) - P
print(f'val mezcla R10: pendiente {np.polyfit(z[ev], rv, 1)[0]:+.2f}')
