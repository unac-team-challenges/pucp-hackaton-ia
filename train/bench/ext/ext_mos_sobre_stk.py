"""ext P17e. Corrector lineal por píxel·hora sobre la base apilada: Y_anom ≈ a·stk + b + β·G (GFS interpolado) con ridge,
ajustado en trn (stk OOF), evaluado en val. Normal y con hueco. ¿Qué queda por corregir sobre stk?"""
import numpy as np, pandas as pd
from common import load, split, hour, interp, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
G = interp(d['Xtr'], d).astype(np.float32); hv = h[ev]
for FIN, suf in [('2024-06-16', ''), ('2024-06-01', '_g0601')]:
    trn = trn0 & (ts < FIN); c = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2))
    B = np.load(f'{OUT}/ext_tab_stk3{suf}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1); Ya = (d['Ytr'] - c[h]) / asd
    Gs = (G - G[trn].mean((0, 1, 2))) / G[trn].std((0, 1, 2))
    S = lambda Q: 1 - (np.sqrt((((c[hv] + Q * asd) - d['Ytr'][ev]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    for lamf in (0.1, 1.0):
        P = np.zeros_like(B[ev])
        for k in range(0, 24, 3):
            f = np.where(trn & (h == k))[0]; q = np.where(ev & (h == k))[0]
            for v in range(4):
                mk = lambda i: np.concatenate([np.ones(B[i].shape[:3] + (1,)), B[i][..., v:v + 1], Gs[i]], -1)
                Af = mk(f); R = lamf * len(f) * np.eye(6); R[0, 0] = R[1, 1] = 0
                w = np.linalg.solve(np.einsum('nijk,nijl->ijkl', Af, Af) + R, np.einsum('nijk,nij->ijk', Af, Ya[f][..., v])[..., None])[..., 0]
                P[hv == k, ..., v] = np.einsum('nijk,ijk->nij', mk(q), w)
        print(f'{"hueco 1 d" if not suf else "hueco 16 d"}: stk3 {S(B[ev]):.4f} | stk3 + corrector lineal por píxel (λ={lamf}) {S(P):.4f}', flush=True)
