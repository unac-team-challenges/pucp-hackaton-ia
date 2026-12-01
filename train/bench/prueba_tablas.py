"""Prueba rápida (segundos): ¿las tablas nuevas aportan información? MOS ridge por píxel y hora UTC con
entradas GFS (4) frente a GFS + grupos de la tabla física. Score en val 3h (c del test)."""
import numpy as np
from common import load, Scorer, split, hour, interp, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); h = hour(d['ttr'])
G = interp(d['Xtr'], d).astype(np.float64)
F = np.load(f'{OUT}/tab_fis_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)  # (n,70,35,10)
Gc = np.stack([G[trn & (h == k)].mean(0) for k in range(24)])  # GFS en anomalía por hora y píxel, como la tabla
G = G - Gc[h]; G = G / G[trn].std((0, 1, 2))
Y = d['Ytr'].astype(np.float64)
grupos = {'GFS': [], '+T_alt,RH_alt': [0, 1], '+rapidez,ladera': [2, 3], '+solar': [4, 5], '+régimen': [6, 7, 8, 9], '+todo': list(range(10))}
import sys
LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 1e-3
print('lambda/n =', LAM)
for nom, cols in grupos.items():
    P = np.zeros(sc.y.shape)
    for k in range(0, 24, 3):
        tk, vk = np.where(trn & (h == k))[0], np.where(ev & (h == k))[0]
        Z = lambda i: np.concatenate([np.ones(G[i].shape[:3] + (1,)), G[i], F[i][..., cols]], -1)
        A, Av = Z(tk), Z(vk); p = A.shape[-1]; lam = LAM * len(tk)
        AtA = np.einsum('nijk,nijl->ijkl', A, A) + lam * np.eye(p); AtA[..., 0, 0] -= lam
        m = np.isin(np.where(ev)[0], vk)
        P[m] = np.stack([np.einsum('nijk,ijk->nij', Av, np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', A, Y[tk][..., v])[..., None])[..., 0]) for v in range(4)], -1)
    s = sc(P); print(f'{nom:18s} score {s["score"]:.4f}  ratio {s["ratio"]}')
