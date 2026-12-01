"""Especialista 00 UTC: MOS lineal por píxel y variable (Y ~ 1 + GFS bilineal RH,T,U,V) ajustado solo con horas 00 UTC de train.
Diagnóstico: cuánto vale a 00 UTC y si reemplazar esa hora en b3 mejora el total. 1 hilo, segundos."""
import numpy as np
from common import load, Scorer, split, hour, interp, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); h = hour(d['ttr'])
tr0, ev0 = trn & (h == 0), ev & (h == 0)
G = interp(d['Xtr'][tr0 | ev0], d); g_tr, g_ev = G[:tr0.sum()], G[tr0.sum():]
Y = d['Ytr'][tr0]
A = np.concatenate([np.ones(g_tr.shape[:3] + (1,)), g_tr], -1)            # (n,70,35,5)
Aev = np.concatenate([np.ones(g_ev.shape[:3] + (1,)), g_ev], -1)
lam = 1e-3 * len(A)
AtA = np.einsum('nijk,nijl->ijkl', A, A) + lam * np.eye(5); AtA[..., 0, 0] -= lam  # ridge leve, sin castigar intercepto
P0 = np.empty(g_ev.shape, np.float32)
for v in range(4):
    beta = np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', A, Y[..., v])[..., None])[..., 0]
    P0[..., v] = np.einsum('nijk,ijk->nij', Aev, beta)
print('días train 00 UTC:', tr0.sum(), ' val:', ev0.sum())
hv = h[ev]; m = hv == 0; y0 = sc.y[m]
for name, P in (('mos00', P0), ('lgbm', np.load(f'{OUT}/lgbm.npz')['val'][m]), ('b3', np.load(f'{OUT}/b3.npz')['val'][m])):
    r = np.sqrt(((P - y0) ** 2).mean((0, 1, 2))) / C_TEST
    print(f'{name:6s} 00 UTC score {1 - r.mean():.3f} ratio {r.round(3)}')
L = np.load(f'{OUT}/lgbm.npz')['val'][m]; B = np.load(f'{OUT}/b3.npz')['val']
for lab, rep in (('b3 + mos00 a 00 UTC', P0), ('b3 + lgbm a 00 UTC', L), ('b3 + media(mos00,lgbm) a 00 UTC', (P0 + L) / 2)):
    Q = B.copy(); Q[m] = rep; print(f'{lab:34s} total {sc(Q)["score"]:.4f}')
