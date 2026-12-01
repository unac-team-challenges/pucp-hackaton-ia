"""ext P19b. Guarda versiones truncadas (K EOF del WRF de train, por variable) de los miembros red: out/ext_k{K}_{n}.npz
(val y test). Base EOF de trn (o de trn<FIN para miembros _g0601). Imprime el score en val."""
import os, sys, numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hv, hte = h[ev], hour(d['tte'])
K = int(os.environ.get('K', 64)); FIN = os.environ.get('FIN', '2024-06-16'); trn = trn0 & (ts < FIN)
c = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2)); Ya = ((d['Ytr'][trn] - c[h[trn]]) / asd).astype(np.float64)
U = []
for v in range(4):
    Z = Ya[..., v].reshape(len(Ya), -1); w, Q = np.linalg.eigh(Z @ Z.T); Q = Q[:, ::-1][:, :K]; U.append((Q / np.sqrt(w[::-1][:K])).T @ Z)
def trunc(P, hh):
    A = (P - c[hh]) / asd; out = np.empty_like(A)
    for v in range(4): X = A[..., v].reshape(len(A), -1); out[..., v] = (X @ U[v].T @ U[v]).reshape(A.shape[:3])
    return (c[hh] + out * asd).astype(np.float32)
S = lambda P: 1 - (np.sqrt(((P - d['Ytr'][ev]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for n in sys.argv[1:]:
    z = np.load(f'{OUT}/{n}.npz'); Pv = trunc(z['val'].astype(np.float64), hv)
    Pt = z['test'].astype(np.float64); m3 = np.abs(Pt).sum((1, 2, 3)) > 0; T = np.zeros_like(Pt, dtype=np.float32); T[m3] = trunc(Pt[m3], hte[m3])
    np.savez_compressed(f'{OUT}/ext_k{K}_{n}.npz', val=Pv, test=T); print(f'{n}: {S(z["val"]):.4f} -> K{K} {S(Pv):.4f}', flush=True)
