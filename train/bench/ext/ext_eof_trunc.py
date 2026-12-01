"""ext P19. Truncar las predicciones al subespacio de las K EOF del WRF de train (anomalía/asd, por variable).
Filtro adaptado al terreno: quita el detalle por píxel que no generaliza en el tiempo. K elegido en una semana, aplicado
en la otra (o fijo). Miembros sueltos y la mezcla R10 CV."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn, val, ev = split(d['ttr']); h = hour(d['ttr']); hv = h[ev]
c = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'][trn] - c[h[trn]]) / asd).astype(np.float64); Yv = d['Ytr'][ev]
U = []
for v in range(4):
    Z = Ya[..., v].reshape(len(Ya), -1); w, Q = np.linalg.eigh(Z @ Z.T); Q = Q[:, ::-1][:, :512]; s = np.sqrt(np.maximum(w[::-1][:512], 1e-12))
    U.append((Q / s).T @ Z)    # (512, 2450) ortonormal
S = lambda P: 1 - (np.sqrt(((P - Yv) ** 2).mean((0, 1, 2))) / C_TEST).mean()
def trunc(P, K):
    A = (P - c[hv]) / asd; out = np.empty_like(A)
    for v in range(4):
        X = A[..., v].reshape(len(A), -1); B = U[v][:K[v] if isinstance(K, list) else K]; out[..., v] = (X @ B.T @ B).reshape(A.shape[:3])
    return c[hv] + out * asd
members = {'st_full_e2': None, 'starter_ens3': None, 'unet_nodoy': None, 'analog': None, 'eof': None, 'R10 CV': 'ext_r10cv'}
Ks = [16, 32, 64, 128, 256, 512]
for n, f in members.items():
    P = np.load(f'{OUT}/{f or n}.npz')['val'].astype(np.float64)
    print(f'{n:13s} base {S(P):.4f} | ' + ' '.join(f'K{K}:{S(trunc(P, K)):.4f}' for K in Ks), flush=True)
