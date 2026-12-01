"""Techo con oráculo (NO es un modelo legal: usa Y verdadero como entrada). Mide cuánta información aporta conocer el
estado del WRF. Ridge por píxel y hora UTC: Y_t ~ 1 + GFS_t (4) [+ Y verdadero de referencia (4)].
  A) solo GFS_t                          (= MOS por hora)
  B) + Y verdadero a 00 UTC del mismo día (estado inicial perfecto)
  C) + Y verdadero a t-3                  (estado perfecto 3 h antes)
  D) + MOS de 00 UTC del día              (estado inicial estimado, LEGAL)
Score en val 3h (c del test), por hora y total."""
import numpy as np
from common import load, Scorer, split, hour, interp, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t)
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64)
pos = {k: i for i, k in enumerate(t)}
i00 = np.array([pos.get(k[:8] + '00', -1) for k in t])
import pandas as pd
im3 = np.array([pos.get(x, -1) for x in (pd.to_datetime(t, format='%Y%m%d%H') - pd.Timedelta(hours=3)).strftime('%Y%m%d%H')])
M = np.load(f'{OUT}/tab_mos_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)  # anomalía MOS / asd (fuera de pliegue)
ref = {'A_GFS': None, 'B_+Y00_verdad': (Y, i00), 'C_+Yt-3_verdad': (Y, im3), 'D_+MOS00_legal': (M, i00)}
sc_ = lambda P, y: 1 - (np.sqrt(((P - y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
hv = h[ev]
for nom, r in ref.items():
    P = np.zeros(sc.y.shape); per = []
    for k in range(0, 24, 3):
        ok = (i00 >= 0) if r is None else (r[1] >= 0)
        tk = np.where(trn & (h == k) & ok)[0]; vk = np.where(ev & (h == k))[0]
        def Z(i):
            z = [np.ones(G[i].shape[:3] + (1,)), G[i]]
            if r is not None:
                j = r[1][i]; z.append(np.where((j >= 0)[:, None, None, None], r[0][np.maximum(j, 0)], 0))
            return np.concatenate(z, -1)
        A, Av = Z(tk), Z(vk); p = A.shape[-1]; lam = 1e-3 * len(tk)
        AtA = np.einsum('nijk,nijl->ijkl', A, A) + lam * np.eye(p); AtA[..., 0, 0] -= lam
        Pk = np.stack([np.einsum('nijk,ijk->nij', Av, np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', A, Y[tk][..., v])[..., None])[..., 0]) for v in range(4)], -1)
        m = hv == k; P[m] = Pk; per.append(sc_(Pk, sc.y[m]))
    print(f'{nom:16s} total {sc(P)["score"]:.4f} | por hora 00..21: ' + ' '.join(f'{x:.3f}' for x in per))
