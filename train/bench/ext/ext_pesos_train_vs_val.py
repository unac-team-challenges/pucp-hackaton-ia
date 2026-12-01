"""ext P18. ¿Pesos de mezcla aprendidos en TRAIN (OOF, 4 meses) frente a NNLS en VAL (CV por semanas)?
Miembros con OOF en train: MOS t60, analog (KR), eof. Normal y con hueco."""
import numpy as np, pandas as pd
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hv = h[ev]
dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
for FIN, suf in [('2024-06-16', ''), ('2024-06-01', '_g0601')]:
    trn = trn0 & (ts < FIN); c = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2))
    L = lambda f: np.load(f).astype(np.float32).transpose(0, 2, 3, 1)
    C = np.stack([L(f'{OUT}/tab_mos_t60{suf}_tr.npy'), L(f'{OUT}/ext_tab_ana{suf}_tr.npy'), L(f'{OUT}/ext_tab_eof{suf}_tr.npy')])   # anomalía/asd
    Ya = (d['Ytr'] - c[h]) / asd; Yv = d['Ytr'][ev]; S = lambda Q: 1 - (np.sqrt((((c[hv] + Q * asd) - Yv) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    Cv = C[:, ev]; Pt, Pn, Pn1 = (np.zeros_like(Cv[0]) for _ in range(3))
    for k in range(0, 24, 3):
        q = hv == k; f = trn & (h == k)
        for v in range(4):
            w, _ = nnls(C[:, f][..., v].reshape(3, -1).T, Ya[f][..., v].ravel()); Pt[q, ..., v] = np.tensordot(w, Cv[:, q][..., v], 1)
            for fit, app, P in [(H1, ~H1, Pn), (~H1, H1, Pn)]:
                ff, aa = fit & q, app & q; w, _ = nnls(Cv[:, ff][..., v].reshape(3, -1).T, Ya[ev][ff][..., v].ravel()); P[aa, ..., v] = np.tensordot(w, Cv[:, aa][..., v], 1)
            for fit, app in [(H1, ~H1), (~H1, H1)]:   # NNLS en val con suma 1 y shrink 0.3 (como mezcla.py)
                ff, aa = fit & q, app & q; w, _ = nnls(Cv[:, ff][..., v].reshape(3, -1).T, Ya[ev][ff][..., v].ravel()); w = 0.7 * w / w.sum() + 0.1
                Pn1[aa, ..., v] = np.tensordot(w, Cv[:, aa][..., v], 1)
    print(f'{"hueco 1 d" if not suf else "hueco 16 d"}: pesos en train {S(Pt):.4f} | NNLS val libre {S(Pn):.4f} | NNLS val suma1+shrink (mezcla.py) {S(Pn1):.4f} | media {S(Cv.mean(0)):.4f}')
