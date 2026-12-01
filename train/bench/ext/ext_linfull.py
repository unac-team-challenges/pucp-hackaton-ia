"""ext P7 (idea de Vicuña, A8): ridge sobre el campo GFS completo (17x13x4 = 884 entradas, anomalía por hora) ->
campo WRF completo (anomalía/asd), una por hora UTC, lambda por dejar-uno-fuera (forma cerrada) en trn.
Guarda out/ext_linfull.npz (val 3h y test, test ajustado con trn como los miembros de la referencia)."""
import os
import numpy as np
from common import load, Scorer, split, hour, climatology, save_preds, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); ttr, tte = d['ttr'], d['tte']; htr, hte = hour(ttr), hour(tte)
clim = climatology(d['Ytr'][trn], ttr[trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'] - clim[htr]) / asd).reshape(len(ttr), -1)
Xc = np.stack([d['Xtr'][trn][htr[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[htr[trn]]).std((0, 1, 2))
F = lambda X, h: ((X - Xc[h]) / xs).reshape(len(X), -1)
Ftr, Fte = F(d['Xtr'], htr), F(d['Xte'], hte)
W = int(os.environ.get('W', 0))   # vecindad de horas para entrenar (0 = solo la hora k)
Pv = np.zeros((ev.sum(), 9800)); Pt = np.zeros((len(tte), 9800)); hv = htr[ev]
for k in range(24):
    near = np.minimum((htr - k) % 24, (k - htr) % 24) <= W
    i = np.where(trn & near)[0]; X = Ftr[i]; Yk = Ya[i]; mu = Yk.mean(0)
    K = X @ X.T; ev_, U = np.linalg.eigh(K); UtY = U.T @ (Yk - mu)
    # lambda elegido con hold interno temporal (1-15 jun), no LOO: horas vecinas se parecen y LOO elige lambda chico
    hold = ttr[i] >= '2024060100'; Xa, Ya_ = X[~hold], Yk[~hold]; mua = Ya_.mean(0); Ka = Xa @ Xa.T; ea, Ua = np.linalg.eigh(Ka); UtYa = Ua.T @ (Ya_ - mua)
    best = None
    for lam in np.logspace(-1, 6, 22):
        pred = mua + X[hold] @ Xa.T @ (Ua @ (UtYa / (ea + lam)[:, None]))
        e = ((pred - Yk[hold]) ** 2).mean()
        if best is None or e < best[0]: best = (e, lam)
    lam = best[1]; alpha = U @ (UtY / (ev_ + lam)[:, None])
    if (hv == k).any(): Pv[hv == k] = mu + Ftr[ev][hv == k] @ X.T @ alpha
    if (hte == k).any(): Pt[hte == k] = mu + Fte[hte == k] @ X.T @ alpha
    if k % 3 == 0: print(f'hora {k:02d} lambda {lam:.0f} n {len(i)}', flush=True)
Pv = clim[hv] + Pv.reshape(-1, 70, 35, 4) * asd; Pt = clim[hte] + Pt.reshape(-1, 70, 35, 4) * asd
s = sc(Pv); print('ext_linfull val', round(s['score'], 4), 'ratio', s['ratio'], 'por hora', s.get('by_hour', ''))
Y = sc.y
print('skill por hora:', ' '.join(f'{k:02d}:{1 - (np.sqrt(((Pv[hv == k] - Y[hv == k]) ** 2).mean((0, 1, 2))) / C_TEST).mean():.3f}' for k in range(0, 24, 3)))
save_preds('ext_linfull' + (f'_w{W}' if W else ''), Pv.astype(np.float32), Pt.astype(np.float32))
