"""ext P9. ¿La ventaja relativa de cada miembro cambia con la sequedad del régimen (z RH del GFS)?
Con miembros de hueco (_g0601, ajustados hasta 31-may) y sin hueco. Val partida en terciles de z (seco/medio/húmedo).
Si un miembro gana terreno en el tercil seco, el test (más seco que todo val) debería pesarlo más."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
Y = d['Ytr'][ev].astype(np.float64); hv = h[ev]
Xc = np.stack([d['Xtr'][trn0][h[trn0] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn0] - Xc[h[trn0]]).std((0, 1, 2))
z = ((d['Xtr'][ev] - Xc[hv]) / xs).mean((1, 2))[:, 0]; q = np.quantile(z, [1 / 3, 2 / 3]); terc = np.digitize(z, q)
def mos(suf, fin):
    m = trn0 & (ts < fin); cl = climatology(d['Ytr'][m], t[m]).astype(np.float64); asd = (d['Ytr'][m] - cl[h[m]]).std((0, 1, 2))
    return cl[hv] + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd
sc = lambda P, m: 1 - (np.sqrt(((P[m] - Y[m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
rh = lambda P, m: np.sqrt(((P[m][..., 0] - Y[m][..., 0]) ** 2).mean())
for suf, fin, names in [('', '2024-06-16', ['st_full_e2', 'starter_ens3', 'unet_nodoy', 'analog', 'eof']), ('_g0601', '2024-06-01', ['st_full_g0601', 'starter_g0601', 'analog_g0601', 'eof_g0601'])]:
    M = {n: np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in names}; M['mos_t60' + suf] = mos(suf, fin)
    print(f'--- {"sin hueco" if not suf else "hueco 15 d"} | score (seco/medio/húmedo) | RMSE RH (seco/medio/húmedo) | sesgo RH seco')
    for n, P in M.items():
        print(f'{n:15s}', ' '.join(f'{sc(P, terc == i):.4f}' for i in range(3)), '|', ' '.join(f'{rh(P, terc == i):5.2f}' for i in range(3)), f'| {(P[terc == 0][..., 0] - Y[terc == 0][..., 0]).mean():+.2f}')
