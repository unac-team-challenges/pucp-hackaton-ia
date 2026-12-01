"""ext P14d. Escalar la anomalía media del periodo (píxel·hora) con hueco y con a transferido entre mezclas.
mezcla5 normal (A) y _g0601 (B), mismos días. CV por bloques (a de una semana -> otra semana) y transferencia:
a ajustado en toda la val de A aplicado a B y viceversa. Ventana de la media: la mitad (7 días) de aplicación."""
import numpy as np, pandas as pd
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hv = h[ev]
Y = d['Ytr'][ev].astype(np.float64); dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7]); ALL = np.ones(len(Y), bool)
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
A_ = np.round(np.arange(0.5, 1.61, 0.05), 2)
cl = climatology(d['Ytr'][trn0 & (ts < '2024-06-16')], t[trn0 & (ts < '2024-06-16')]).astype(np.float64)[hv]   # misma clim de referencia
def blend5(suf, fin):
    m = trn0 & (ts < fin); c = climatology(d['Ytr'][m], t[m]).astype(np.float64); asd = (d['Ytr'][m] - c[h[m]]).std((0, 1, 2))
    names = ['st_full_e2', 'starter_ens3', 'analog', 'eof'] if not suf else ['st_full_g0601', 'starter_g0601', 'analog_g0601', 'eof_g0601']
    V = np.stack([np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in names] + [c[hv] + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd])
    P = np.zeros_like(Y)
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        for v in range(4):
            for k in range(0, 24, 3):
                f, ap = fit & (hv == k), app & (hv == k); w, _ = nnls(V[..., v][:, f].reshape(len(V), -1).T, Y[f, ..., v].ravel()); w = w / w.sum()
                P[ap, ..., v] = np.tensordot(0.7 * w + 0.3 / len(V), V[..., v][:, ap], 1)
    return P
def media(P):   # anomalía media por píxel·hora dentro de cada semana (realizable en el test)
    M = np.zeros_like(P)
    for s in (H1, ~H1):
        for k in range(0, 24, 3): M[s & (hv == k)] = (P - cl)[s & (hv == k)].mean(0)
    return M
corr = lambda P, M, a: P + (np.array(a) - 1) * M
def fit_a(P, M, s): return [min(A_, key=lambda a: ((P[s][..., v] + (a - 1) * M[s][..., v] - Y[s][..., v]) ** 2).mean()) for v in range(4)]
R = {'A (hueco 1-15)': blend5('', '2024-06-16'), 'B (hueco 16-30)': blend5('_g0601', '2024-06-01')}
aT = {}
for n, P in R.items():
    M = media(P); Q = P.copy(); el = []
    for fit, app in [(H1, ~H1), (~H1, H1)]: a = fit_a(P, M, fit); Q[app] = corr(P, M, a)[app]; el.append(a)
    aT[n] = fit_a(P, M, ALL)
    print(f'{n}: base {S(P):.4f} | CV semanas {S(Q):.4f} ({S(Q) - S(P):+.4f}) a={[list(map(float, e)) for e in el]} | a toda val {list(map(float, aT[n]))}')
(nA, PA), (nB, PB) = R.items()
print(f'a de A aplicado a B: {S(corr(PB, media(PB), aT[nA])):.4f} ({S(corr(PB, media(PB), aT[nA])) - S(PB):+.4f})')
print(f'a de B aplicado a A: {S(corr(PA, media(PA), aT[nB])):.4f} ({S(corr(PA, media(PA), aT[nB])) - S(PA):+.4f})')
for v, nm in enumerate('RH T U V'.split()):
    print(f'{nm}: anomalía media predicha A {(PA - cl)[..., v].mean():+.3f}  B {(PB - cl)[..., v].mean():+.3f}  real {(Y - cl)[..., v].mean():+.3f}')
