"""ext P12. Descomposición de la pérdida por hueco: ¿cuánto es sesgo medio de val (por píxel y hora, por píxel, o solo
del dominio) y cuánto es error de patrón? Oráculo: se quita el sesgo medido en val (no realizable, cota)."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
Y = d['Ytr'][ev].astype(np.float64); hv = h[ev]
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
def mos(suf, fin):
    m = trn0 & (ts < fin); cl = climatology(d['Ytr'][m], t[m]).astype(np.float64); asd = (d['Ytr'][m] - cl[h[m]]).std((0, 1, 2))
    return cl[hv] + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd
M = {n: np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in ['st_full_s0', 'st_full_g0601', 'starter_s0', 'starter_g0601', 'analog', 'analog_g0601', 'eof', 'eof_g0601']}
M['mos'] = mos('', '2024-06-16'); M['mos_g0601'] = mos('_g0601', '2024-06-01')
print('miembro          tal cual | -sesgo dominio | -sesgo píxel | -sesgo píxel·hora | sesgo dominio RH,T,U,V')
for n, P in M.items():
    E = P - Y; b0 = E.mean((0, 1, 2)); b1 = E.mean(0); b2 = np.stack([E[hv == k].mean(0) for k in range(24) if (hv == k).any()])
    hk = {k: i for i, k in enumerate([k for k in range(24) if (hv == k).any()])}
    print(f'{n:15s} {S(P):.4f} | {S(P - b0):.4f} | {S(P - b1):.4f} | {S(P - b2[[hk[k] for k in hv]]):.4f} | {np.round(b0, 2)}')
