"""ext P17d. EOF (micro_estad.py --model eof, hiperparámetros elegidos allí: 80 PCs GFS, 20 PCs WRF, λ=0.1, vecindad ±3 h)
FUERA DE PLIEGUE en trn (5 bloques contiguos, margen 1 día); val/test con ajuste en trn. Guarda out/ext_tab_eof{suf}_tr/_te.npy."""
import os, numpy as np, pandas as pd
from common import load, split, hour, climatology, C_TEST
FIN = os.environ.get('FIN', '2024-06-16'); SUF = '' if FIN == '2024-06-16' else '_g' + FIN[5:7] + FIN[8:]
LAGS = [int(x) for x in os.environ.get('LAGS', '3,6').split(',')]
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hte = hour(d['tte'])
trn = trn0 & (ts < FIN)
clim = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'] - clim[h]) / asd).reshape(len(t), -1)
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
def feats(X, tt):
    A = (X - Xc[hour(tt)]) / xs; tss = pd.to_datetime(tt, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(tt)}
    return np.concatenate([A.reshape(len(tt), -1)] + [A[np.array([pos.get(x, i) for i, x in enumerate((tss - pd.Timedelta(hours=L)).strftime('%Y%m%d%H'))])].reshape(len(tt), -1) for L in LAGS], 1)
F, Fte = feats(d['Xtr'], t), feats(d['Xte'], d['tte'])
npx, npy, lam = 80, 20, 0.1
near = lambda hh, k: np.minimum((hh - k) % 24, (k - hh) % 24) <= 3
def top(Z, k):   # k primeras direcciones principales de las filas de Z (centrada) vía eigh de la Gram n×n
    w, U = np.linalg.eigh(Z @ Z.T); U = U[:, ::-1][:, :k]; w = np.sqrt(np.maximum(w[::-1][:k], 1e-12))
    return (U / w).T @ Z            # (k, p), filas ortonormales
def fp(itr, Fp):
    mx = F[itr].mean(0); Ux = top(F[itr] - mx, npx)
    my = Ya[itr].mean(0); Uy = top(Ya[itr] - my, npy)
    Zx, Zy = (F[itr] - mx) @ Ux.T, (Ya[itr] - my) @ Uy.T
    B = np.linalg.solve(Zx.T @ Zx + lam * len(itr) * np.eye(npx), Zx.T @ Zy)
    return my + ((Fp - mx) @ Ux.T) @ B @ Uy
def pred(fit, Fp, hp):
    P = np.zeros((len(Fp), 9800), np.float32)
    for k in range(24):
        m = hp == k
        if m.any(): P[m] = fp(np.where(fit & near(h, k))[0], Fp[m])
    return P
P = np.zeros((len(t), 9800), np.float32)
for b in np.array_split(np.where(trn)[0], 5):
    lo, hi = ts[b[0]] - pd.Timedelta(days=1), ts[b[-1]] + pd.Timedelta(days=1)
    P[b] = pred(trn & ~((ts >= lo) & (ts <= hi)), F[b], h[b]); print('bloque', ts[b[0]].date(), flush=True)
rest = np.where(~trn)[0]; P[rest] = pred(trn, F[rest], h[rest]); Pte = pred(trn, Fte, hte)
sc = lambda Q, m: 1 - (np.sqrt((((clim[h[m]] + Q[m].reshape(-1, 70, 35, 4) * asd) - d['Ytr'][m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
print(f'OOF trn 3h {sc(P, trn & (h % 3 == 0)):.4f} | val {sc(P, ev):.4f}')
tr = lambda Q: Q.reshape(len(Q), 70, 35, 4).transpose(0, 3, 1, 2).astype(np.float16)
np.save(f'out/ext_tab_eof{SUF}_tr.npy', tr(P)); np.save(f'out/ext_tab_eof{SUF}_te.npy', tr(Pte))
