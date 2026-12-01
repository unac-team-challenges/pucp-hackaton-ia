"""ext P19c. Mezcla de 5 (NNLS hora+var, suma 1, shrink 0.3, CV semanas) con redes originales vs truncadas K64, con hueco."""
import numpy as np, pandas as pd
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hv = h[ev]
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
m = trn0 & (ts < '2024-06-01'); c = climatology(d['Ytr'][m], t[m]); asd = (d['Ytr'][m] - c[h[m]]).std((0, 1, 2))
L = lambda n: np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64)
st = [L('analog_g0601'), L('eof_g0601'), c[hv] + np.load(f'{OUT}/tab_mos_t60_g0601_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd]
orig = [L('st_full_g0601'), L('starter_g0601')]; tr = [L('ext_k64_st_full_g0601'), L('ext_k64_starter_g0601')]
print(f'hueco 16 d: originales {blend(np.stack(orig + st)):.4f} | truncadas {blend(np.stack(tr + st)):.4f} | ambas {blend(np.stack(orig + tr + st)):.4f}')
