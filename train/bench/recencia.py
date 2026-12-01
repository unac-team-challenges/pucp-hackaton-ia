"""G9: ¿cuánto importa la distancia (en días) entre el fin del entrenamiento y el periodo a predecir?
Ajusta MOS por píxel y hora y kernel ridge (análogos, w=3, g=0.1, λ=0.1) con train cortado en distintas fechas
y mide en val (16-30 jun). También: misma cantidad de datos pero solo los recientes (ventana de 8 semanas).
Simula el test (2 a 35 días después del fin del train) y decide si conviene reentrenar con todo y dar peso a lo reciente."""
import numpy as np, pandas as pd
from common import load, Scorer, split, hour, climatology, interp, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t)
clim = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64)
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
A = ((d['Xtr'] - Xc[h]) / xs).reshape(len(t), -1); ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(t)}
lag = lambda L: A[np.array([pos.get(x, i) for i, x in enumerate((ts - pd.Timedelta(hours=L)).strftime('%Y%m%d%H'))])]
Fz = np.concatenate([A, lag(3), lag(6)], 1); Ya = ((Y - clim[h]) / asd).reshape(len(t), -1)
def mos(fit):
    P = np.zeros(sc.y.shape)
    for k in range(0, 24, 3):
        f = np.where(fit & (h == k))[0]; v = np.where(ev & (h == k))[0]; hv = h[ev] == k
        Af = np.concatenate([np.ones(G[f].shape[:3] + (1,)), G[f]], -1); Av = np.concatenate([np.ones(G[v].shape[:3] + (1,)), G[v]], -1)
        lam = 1e-3 * len(f); AtA = np.einsum('nijk,nijl->ijkl', Af, Af) + lam * np.eye(5); AtA[..., 0, 0] -= lam
        P[hv] = np.stack([np.einsum('nijk,ijk->nij', Av, np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', Af, Y[f][..., v_])[..., None])[..., 0]) for v_ in range(4)], -1)
    return sc(P)['score']
def kr(fit, g=0.1, lam=0.1, w=3):
    P = np.zeros((ev.sum(), 9800)); hv = h[ev]
    for k in range(0, 24, 3):
        near = np.minimum((h - k) % 24, (k - h) % 24) <= w; itr = np.where(fit & near)[0]; Xa = Fz[itr]
        D2 = lambda X1, X2: (X1 ** 2).sum(1)[:, None] + (X2 ** 2).sum(1)[None] - 2 * X1 @ X2.T
        D = D2(Xa, Xa); s = np.median(D[D > 0]); al = np.linalg.solve(np.exp(-g * D / s) + lam * np.eye(len(itr)), Ya[itr])
        P[hv == k] = np.exp(-g * D2(Fz[ev][hv == k], Xa) / s) @ al
    return sc(clim[hv] + P.reshape(-1, 70, 35, 4) * asd)['score']
start = ts.min()
for nom, fit in [('todo trn (fin 15-jun, hueco 1 d)', trn),
                 ('fin 31-may (hueco 16 d)', trn & (ts < '2024-06-01')),
                 ('fin 17-may (hueco 30 d)', trn & (ts < '2024-05-18')),
                 ('solo 8 sem recientes (20-abr..15-jun)', trn & (ts >= '2024-04-20')),
                 ('8 sem antiguas (18-feb..13-abr)', trn & (ts < '2024-04-14'))]:
    print(f'{nom:38s} n={fit.sum():5d}  MOS {mos(fit):.4f}  KR {kr(fit):.4f}', flush=True)
