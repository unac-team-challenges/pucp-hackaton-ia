"""ext P14b. Inflar (a>1) la anomalía de la mezcla: total (clim + a·anom) o solo el detalle (σ=3) de la anomalía.
a por variable (4 parámetros) elegido en una mitad (bloques). R10 (hueco 1 d) y mezcla de 5 con/sin hueco."""
import numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hv = h[ev]
Y = d['Ytr'][ev].astype(np.float64); dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
A = np.round(np.arange(0.8, 1.51, 0.05), 2)
def clim_of(fin):
    m = trn0 & (ts < fin); return climatology(d['Ytr'][m], t[m]).astype(np.float64), m
def test(P, cl, nom):
    out = [f'{nom}: base {S(P):.4f}']
    for modo in ('total', 'detalle'):
        X = P - cl; G = gaussian_filter(X, (0, 3, 3, 0), mode='nearest') if modo == 'detalle' else 0 * X; Dt = X - G
        Q = P.copy(); el = []
        for fit, app in [(H1, ~H1), (~H1, H1)]:
            for v in range(4):
                a = min(A, key=lambda a: ((cl[fit][..., v] + G[fit][..., v] + a * Dt[fit][..., v] - Y[fit][..., v]) ** 2).mean())
                Q[app, ..., v] = cl[app][..., v] + G[app][..., v] + a * Dt[app][..., v]; el.append(a)
        out.append(f'{modo} {S(Q):.4f} ({S(Q) - S(P):+.4f}) a={el}')
    print(' | '.join(out), flush=True)
cl_all, _ = clim_of('2024-06-16')
test(np.load(f'{OUT}/ext_r10cv.npz')['val'].astype(np.float64), cl_all[hv], 'R10 CV')
def blend5(suf, fin):
    cl, m = clim_of(fin); asd = (d['Ytr'][m] - cl[h[m]]).std((0, 1, 2))
    names = ['st_full_e2', 'starter_ens3', 'analog', 'eof'] if not suf else ['st_full_g0601', 'starter_g0601', 'analog_g0601', 'eof_g0601']
    V = np.stack([np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in names] + [cl[hv] + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd])
    P = np.zeros_like(Y)
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in range(4):
            for k in range(0, 24, 3):
                f, ap = fit & (hv == k), app & (hv == k); w, _ = nnls(V[..., v][:, f].reshape(len(V), -1).T, Y[f, ..., v].ravel()); w = w / w.sum()
                P[ap, ..., v] = np.tensordot(0.7 * w + 0.3 / len(V), V[..., v][:, ap], 1)
    return P, cl[hv]
for suf, fin in [('', '2024-06-16'), ('_g0601', '2024-06-01')]:
    P, cl = blend5(suf, fin); test(P, cl, f'mezcla5 {"hueco 15 d" if suf else "hueco 1 d"}')
