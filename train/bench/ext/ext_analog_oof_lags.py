"""ext P17a. Kernel ridge de analogos.py (g=0.1, λ=0.1, rezagos 3,6; vecindad ±12 h = todas las horas) FUERA DE PLIEGUE en
todo el train: 5 bloques temporales contiguos de trn (con 1 día de margen); val y test con ajuste en todo trn.
Salida: out/ext_tab_ana_tr.npy (n_tr,4,70,35) y out/ext_tab_ana_te.npy, en anomalía/asd como tab_mos (float16).
FIN: corte del train (2024-06-16 normal; 2024-06-01 = simulación de hueco, sufijo _g0601)."""
import os, numpy as np, pandas as pd
from common import load, split, hour, climatology, C_TEST
FIN = os.environ.get('FIN', '2024-06-16'); SUF = '' if FIN == '2024-06-16' else '_g' + FIN[5:7] + FIN[8:]
LAGS = [int(x) for x in os.environ.get('LAGS', '3,6').split(',')]; SUF += os.environ.get('XSUF', '')
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
trn = trn0 & (ts < FIN)
clim = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'] - clim[h]) / asd).reshape(len(t), -1)
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
def feats(X, tt):
    hh = hour(tt); A = (X - Xc[hh]) / xs; tss = pd.to_datetime(tt, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(tt)}
    return np.concatenate([A.reshape(len(tt), -1)] + [A[np.array([pos.get(x, i) for i, x in enumerate((tss - pd.Timedelta(hours=L)).strftime('%Y%m%d%H'))])].reshape(len(tt), -1) for L in LAGS], 1)
F, Fte = feats(d['Xtr'], t), feats(d['Xte'], d['tte'])
g, lam = 0.1, 0.1
d2 = lambda X, Z: np.maximum((X ** 2).sum(1)[:, None] + (Z ** 2).sum(1)[None] - 2 * X @ Z.T, 0)
def kr(fit, Fp):
    D = d2(F[fit], F[fit]); s = np.median(D[D > 0]); K = np.exp(-g * D / s); Kp = np.exp(-g * d2(Fp, F[fit]) / s)
    return np.linalg.solve(K + lam * np.eye(len(K)), Kp.T).T @ Ya[fit]
P = np.zeros((len(t), 9800), np.float32)
it = np.where(trn)[0]; blocks = np.array_split(it, 5)
for b in blocks:
    lo, hi = ts[b[0]] - pd.Timedelta(days=1), ts[b[-1]] + pd.Timedelta(days=1)
    fit = trn & ~((ts >= lo) & (ts <= hi)); P[b] = kr(fit, F[b]); print('bloque', ts[b[0]].date(), ts[b[-1]].date(), flush=True)
rest = np.where(~trn)[0]; P[rest] = kr(trn, F[rest]); Pte = kr(trn, Fte).astype(np.float32)
sc = lambda Q, m: 1 - (np.sqrt((((clim[h[m]] + Q[m].reshape(-1, 70, 35, 4) * asd) - d['Ytr'][m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
m3 = trn & (h % 3 == 0); print(f'OOF trn 3h {sc(P, m3):.4f} | val {sc(P, ev):.4f}')
tr = lambda Q: Q.reshape(len(Q), 70, 35, 4).transpose(0, 3, 1, 2).astype(np.float16)
np.save(f'out/ext_tab_ana{SUF}_tr.npy', tr(P)); np.save(f'out/ext_tab_ana{SUF}_te.npy', tr(Pte))
