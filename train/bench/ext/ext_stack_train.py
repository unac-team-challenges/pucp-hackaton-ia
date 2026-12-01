"""ext P17b. Apilado aprendido en TRAIN (fuera de pliegue), no en val: MOS τ=60 y kernel ridge OOF.
Variantes: pesos globales por hora+var | por píxel·hora+var (ridge hacia los globales) | + término de interacción con el
régimen (z RH). Se evalúa en val (normal y con hueco). Nada se ajusta con etiquetas de val."""
import os, numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
for FIN, suf, esuf in [('2024-06-16', '', ''), ('2024-06-01', '_g0601', '_g0601')]:
    trn = trn0 & (ts < FIN); c = climatology(d['Ytr'][trn], t[trn]).astype(np.float64); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2))
    L = lambda f: np.load(f).astype(np.float32).transpose(0, 2, 3, 1)
    M = L(f'{OUT}/tab_mos_t60{suf}_tr.npy'); A = L(f'{OUT}/ext_tab_ana{esuf}_tr.npy'); Ya = ((d['Ytr'] - c[h]) / asd).astype(np.float32)
    Yv = d['Ytr'][ev].astype(np.float64); hv = h[ev]
    S = lambda Q: 1 - (np.sqrt((((c[hv] + Q * asd) - Yv) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    out = {'mos': M[ev], 'analog': A[ev], 'media': 0.5 * (M[ev] + A[ev])}
    G = np.zeros_like(M[ev]); Pp = np.zeros_like(M[ev])
    for k in range(0, 24, 3):
        f = np.where(trn & (h == k))[0]; q = hv == k
        for v in range(4):
            Xf = np.stack([M[f][..., v], A[f][..., v]], -1); y = Ya[f][..., v]
            wg = np.linalg.lstsq(Xf.reshape(-1, 2), y.ravel(), rcond=None)[0]          # global por hora+var (sin intercepto)
            G[q, ..., v] = M[ev][q][..., v] * wg[0] + A[ev][q][..., v] * wg[1]
            lam = 0.5 * len(f)   # por píxel, ridge hacia wg
            XtX = np.einsum('nijk,nijl->ijkl', Xf, Xf) + lam * np.eye(2); Xty = np.einsum('nijk,nij->ijk', Xf, y) + lam * wg
            wp = np.linalg.solve(XtX, Xty[..., None])[..., 0]
            Pp[q, ..., v] = M[ev][q][..., v] * wp[..., 0] + A[ev][q][..., v] * wp[..., 1]
    out['apilado train global'] = G; out['apilado train por píxel'] = Pp
    print(f'--- {"hueco 1 d" if not suf else "hueco 16 d"}: ' + ' | '.join(f'{k} {S(v):.4f}' for k, v in out.items()), flush=True)
