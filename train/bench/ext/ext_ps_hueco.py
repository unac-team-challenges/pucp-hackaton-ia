"""Lote 10: ¿las pseudo-etiquetas con hueco (psfu03_g0601) suman a una mezcla con hueco? Mezcla NNLS hora+var, suma 1,
shrink 0.3, CV por bloques de semana (como mezcla.py), con miembros _g0601. Compara con el maestro."""
import numpy as np
from scipy.optimize import nnls
from common import load, split, hour, OUT, C_TEST
d = load(); trn, val, ev = split(d['ttr']); t = d['ttr']; hv = hour(t)[ev]
Y = d['Ytr'][ev].astype(np.float64); dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
def blend(V):
    P = np.zeros_like(Y)
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in range(4):
            for k in range(0, 24, 3):
                f, ap = fit & (hv == k), app & (hv == k); w, _ = nnls(V[..., v][:, f].reshape(len(V), -1).T, Y[f, ..., v].ravel()); w = w / w.sum()
                P[ap, ..., v] = np.tensordot(0.7 * w + 0.3 / len(V), V[..., v][:, ap], 1)
    return S(P)
import pandas as pd
from common import climatology
_h = hour(t); _m = trn & (pd.to_datetime(t, format='%Y%m%d%H') < '2024-06-01'); _c = climatology(d['Ytr'][_m], t[_m]); _asd = (d['Ytr'][_m] - _c[_h[_m]]).std((0, 1, 2))
def L(n):
    if n == 'mos_h_t60_g0601': return _c[hv] + np.load(f'{OUT}/tab_mos_t60_g0601_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * _asd
    return np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64)
for n in ['maestro_g0601', 'st_full_g0601', 'psfu03_g0601']: print(f'{n:16s} {S(L(n)):.4f}')
base = ['st_full_g0601', 'starter_g0601', 'unet_nodoy_g0601', 'analog_g0601', 'eof_g0601', 'mos_h_t60_g0601']
V0 = np.stack([L(n) for n in base]); V1 = np.concatenate([V0, L('psfu03_g0601')[None]])
V2 = np.stack([L(n) if n != 'st_full_g0601' else L('psfu03_g0601') for n in base])
print(f'mezcla con hueco (6 del maestro) {blend(V0):.4f} | + psfu03_g0601 {blend(V1):.4f} | psfu03 en lugar de st_full {blend(V2):.4f}')
