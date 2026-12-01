"""ext P3b. ¿El encogimiento hacia la climatología suma ENCIMA de la mezcla, con y sin hueco?
Mezcla NNLS por hora+variable (pesos que suman 1, como mezcla.py) de 5 miembros con versión de hueco:
st_full, starter, analog, eof, MOS τ=60. CV por bloques. Luego pred' = clim + a·(mezcla − clim), a por variable
elegido en la mitad de ajuste. clim y asd del train de cada caso (anterior al corte)."""
import numpy as np, pandas as pd
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
Y = d['Ytr'][ev].astype(np.float64); hv = h[ev]; dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd)
H1 = np.isin(dd, ud[:7]); A = [0.6, 0.7, 0.8, 0.9, 1.0]
def caso(suf, fin):
    m = trn0 & (ts < fin); cl_all = climatology(d['Ytr'][m], t[m]).astype(np.float64); asd = (d['Ytr'][m] - cl_all[h[m]]).std((0, 1, 2))
    cl = cl_all[hv]
    mos = np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev]
    names = ['st_full_s0', 'starter_s0', 'analog', 'eof'] if not suf else ['st_full_g0601', 'starter_g0601', 'analog_g0601', 'eof_g0601']
    V = np.stack([np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in names] + [cl + mos * asd])
    P = np.zeros_like(Y)
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in range(4):
            for k in range(0, 24, 3):
                f = fit & (hv == k); ap = app & (hv == k)
                w, _ = nnls(V[..., v][:, f].reshape(len(V), -1).T, Y[f, ..., v].ravel()); w = w / w.sum()
                P[ap, ..., v] = np.tensordot(0.7 * w + 0.3 / len(V), V[..., v][:, ap], 1)
    s = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    an = P - cl; tot = np.zeros(4); el = []
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in range(4):
            e = lambda a, mm: ((cl[mm][..., v] + a * an[mm][..., v] - Y[mm][..., v]) ** 2).mean()
            a_ = min(A, key=lambda a: e(a, fit)); el.append(a_); tot[v] += e(a_, app) * app.sum()
    sc_ = 1 - (np.sqrt(tot / len(Y)) / C_TEST).mean()
    print(f'{"hueco 15 d" if suf else "hueco 1 d"}: mezcla5 {s(P):.4f} | + encoger CV {sc_:.4f} ({sc_ - s(P):+.4f}) | a {el}', flush=True)
caso('', '2024-06-16'); caso('_g0601', '2024-06-01')
