"""Mecánica D5 (nueva): separar el "patrón del día" del ciclo horario.
Kernel ridge a nivel DÍA: GFS de las 8 horas 3-horarias del día UTC (usa horas futuras dentro del día) -> media diaria
de la anomalía WRF (70x35x4). Luego corrige una mezcla: P' = P + β·(día_KR − media_del_día(P)), β por variable con CV
por días alternos y también hacia adelante (sem 1 -> sem 2). Responde: ¿el patrón diario se predice mejor mirando el
día completo que hora por hora?  Uso: python diario.py <mezcla_npz>"""
import sys, itertools
import numpy as np
from common import load, Scorer, split, hour, climatology, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t)
clim = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
pos = {k: i for i, k in enumerate(t)}; days = sorted({k[:8] for k in t})
full = [dd for dd in days if all(f'{dd}{k:02d}' in pos for k in range(0, 24, 3))]
I = np.array([[pos[f'{dd}{k:02d}'] for k in range(0, 24, 3)] for dd in full])
F = np.stack([((d['Xtr'][i] - Xc[h[i]]) / xs).reshape(-1) for i in I])                    # (D, 8*17*13*4)
T = np.stack([((d['Ytr'][i] - clim[h[i]]) / asd).mean(0).reshape(-1) for i in I])          # (D, 9800)
dtr = np.array([dd < '20240616' for dd in full]); din = dtr & np.array([dd < '20240601' for dd in full])
def kr(itr, Fp, g, lam):
    D2 = lambda A, B: (A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A @ B.T
    D = D2(F[itr], F[itr]); s = np.median(D[D > 0]); K = np.exp(-g * D / s)
    return np.exp(-g * D2(Fp, F[itr]) / s) @ np.linalg.solve(K + lam * np.eye(len(itr)), T[itr])
r2 = lambda P, Y: 1 - ((P - Y) ** 2).sum() / ((Y - 0) ** 2).sum()
iv = np.where(dtr & ~din)[0]; best = max(itertools.product([0.03, 0.1, 0.3, 1], [0.01, 0.1, 1]),
    key=lambda p: r2(kr(np.where(din)[0], F[iv], *p), T[iv]))
vd = np.where(~dtr)[0]; Pd = kr(np.where(dtr)[0], F[vd], *best)
print(f'día-KR {best}: R² de la media diaria en val {r2(Pd, T[vd]):.3f} (0 = climatología)')
# aplicar a la mezcla
P = np.load(f'{OUT}/{sys.argv[1]}.npz')['val'].astype(np.float64); Y = sc.y; dv = np.array([k[:8] for k in t[ev]])
hv = h[ev]; ud = sorted(set(dv)); C = np.zeros_like(P)
for j, dd in zip(vd, [full[i] for i in vd]):
    m = dv == dd; pm = ((P[m] - clim[hv[m]]) / asd).mean(0)
    C[m] = (Pd[list(vd).index(j)].reshape(70, 35, 4) - pm) * asd
err = lambda Q, i: 1 - (np.sqrt(((Q[i] - Y[i]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
def fitb(f):
    return np.array([np.clip(((Y[f] - P[f])[..., v] * C[f][..., v]).sum() / (C[f][..., v] ** 2).sum(), 0, 1) for v in range(4)])
half = np.isin(dv, ud[::2]); Q = P.copy()
for f, a in [(half, ~half), (~half, half)]: Q[a] = P[a] + fitb(f) * C[a]
first = np.isin(dv, ud[:7]); last = ~first; Q2 = P + fitb(first) * C
allm = np.ones(len(P), bool)
print(f'mezcla {sc(P)["score"]:.4f} -> con día-KR (CV alternos) {sc(Q)["score"]:.4f} | adelante: {err(P, last):.4f} -> {err(Q2, last):.4f} | β {fitb(allm).round(2)}')
