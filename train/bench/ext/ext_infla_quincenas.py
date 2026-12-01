"""ext P14e. ¿La anomalía media del periodo está mal calibrada en toda la temporada o solo en junio?
MOS τ=60 fuera de pliegue (tab_mos_t60_tr, 5 bloques) en trn+val, por quincenas: a óptimo para escalar la anomalía
media predicha (píxel·hora) de esa quincena, y anomalías medias predicha/real del dominio. clim = trn (feb–15 jun)."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT
d = load(); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
c = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2))
Pa = np.load(f'{OUT}/tab_mos_t60_tr.npy').astype(np.float64).transpose(0, 2, 3, 1) * asd   # anomalía predicha
Ya = d['Ytr'].astype(np.float64) - c[h]
for q0 in pd.date_range('2024-02-18', '2024-06-30', freq='15D'):
    m = (h % 3 == 0) & (ts >= q0) & (ts < q0 + pd.Timedelta(days=15))
    if m.sum() < 40: continue
    M = np.zeros((m.sum(), 70, 35, 4)); hm = h[m]
    for k in range(0, 24, 3): M[hm == k] = Pa[m][hm == k].mean(0)
    R = Pa[m]; Yq = Ya[m]
    a = [((Yq[..., v] - R[..., v] + M[..., v]) * M[..., v]).sum() / (M[..., v] ** 2).sum() for v in range(2)]   # a óptimo (MCO)
    g = [1 - np.sqrt((((R + (aa - 1) * M - Yq)[..., v]) ** 2).mean()) / np.sqrt(((R - Yq)[..., v] ** 2).mean()) for v, aa in enumerate(a)]
    print(f'{q0.date()} {"val" if val[m].any() else "trn"} | RH pred {R[..., 0].mean():+6.2f} real {Yq[..., 0].mean():+6.2f} a {a[0]:.2f} (mejora RMSE {g[0] * 100:+.1f}%) | T pred {R[..., 1].mean():+.2f} real {Yq[..., 1].mean():+.2f} a {a[1]:.2f} ({g[1] * 100:+.1f}%)')
