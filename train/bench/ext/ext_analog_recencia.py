"""ext P11. Kernel ridge de analogos.py (g=0.1, lam=0.1, w=12, rezagos 3,6) con pesos de recencia exp(-edad/τ):
ridge ponderado  α = (K + λ·diag(1/s))⁻¹ Y. Predicción barata: P = [(K+λS⁻¹)⁻¹ Kpᵀ]ᵀ Y (pocas columnas).
FIN=2024-06-16 (hueco 1 d, como analog) o 2024-06-01 (hueco 16 d, como analog_g0601). clim/asd/Xc del train cortado."""
import os
import numpy as np, pandas as pd
from common import load, split, hour, climatology, C_TEST
FIN = os.environ.get('FIN', '2024-06-16'); TAUS = [None, 120, 60, 30]
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
trn = trn0 & (ts < FIN)
clim = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'] - clim[h]) / asd).reshape(len(t), -1)
Xc = np.stack([d['Xtr'][trn][h[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[h[trn]]).std((0, 1, 2))
A = (d['Xtr'] - Xc[h]) / xs; pos = {k: i for i, k in enumerate(t)}
F = np.concatenate([A.reshape(len(t), -1)] + [A[np.array([pos.get(x, i) for i, x in enumerate((ts - pd.Timedelta(hours=L)).strftime('%Y%m%d%H'))])].reshape(len(t), -1) for L in (3, 6)], 1)
edad = ((ts[trn].max() - ts).total_seconds() / 86400).values
g, lam, w = 0.1, 0.1, 12; hv = h[ev]; Y = d['Ytr'][ev].astype(np.float64)
P = {tau: np.zeros((ev.sum(), 9800)) for tau in TAUS}
d2 = lambda X, Z: (X ** 2).sum(1)[:, None] + (Z ** 2).sum(1)[None] - 2 * X @ Z.T
for k in range(0, 24, 3):
    i = np.where(trn & (np.minimum((h - k) % 24, (k - h) % 24) <= w))[0]; q = np.where(ev)[0][hv == k]
    D = d2(F[i], F[i]); s = np.median(D[D > 0]); K = np.exp(-g * D / s); Kp = np.exp(-g * d2(F[q], F[i]) / s)
    for tau in TAUS:
        sw = np.ones(len(i)) if tau is None else np.exp(-edad[i] / tau); sw = sw / sw.mean()
        P[tau][hv == k] = np.linalg.solve(K + lam * np.diag(1 / sw), Kp.T).T @ Ya[i]
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for tau in TAUS:
    Q = clim[hv] + P[tau].reshape(-1, 70, 35, 4) * asd
    print(f'FIN {FIN} τ={tau}: {S(Q):.4f}', flush=True)
    if os.environ.get('SAVE') and tau == int(os.environ['SAVE']): np.savez_compressed(f'out/ext_analog_t{tau}_{FIN[5:7]}{FIN[8:]}.npz', val=Q.astype(np.float32))
