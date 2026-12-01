"""ext P17c. Base apilada en train: stk = w_M·MOS_t60 + w_A·analog_OOF por hora+var (pesos de MCO en trn fuera de pliegue).
Guarda out/ext_tab_stk3{suf}_tr.npy / _te.npy (formato tab_*: (n,4,70,35) float16, anomalía/asd) y out/ext_stk3{suf}.npz
(val, test en unidades físicas) para mezcla.py. Imprime los pesos (¿suman >1? = los miembros estadísticos están encogidos)."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hte = hour(d['tte'])
for FIN, suf in [('2024-06-16', ''), ('2024-06-01', '_g0601')]:
    trn = trn0 & (ts < FIN); c = climatology(d['Ytr'][trn], t[trn]).astype(np.float32); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2)).astype(np.float32)
    L = lambda f: np.load(f).astype(np.float32).transpose(0, 2, 3, 1)
    C = [L(f'{OUT}/tab_mos_t60{suf}_tr.npy'), L(f'{OUT}/ext_tab_ana{suf}_tr.npy'), L(f'{OUT}/ext_tab_eof{suf}_tr.npy')]; Ct = [L(f'{OUT}/tab_mos_t60{suf}_te.npy'), L(f'{OUT}/ext_tab_ana{suf}_te.npy'), L(f'{OUT}/ext_tab_eof{suf}_te.npy')]; M, Mt = C[0], Ct[0]
    Ya = (d['Ytr'] - c[h]) / asd; P, Pt = np.zeros_like(M), np.zeros_like(Mt); W = np.zeros((24, 4, 3))
    for k in range(24):
        f = trn & (h == k)
        for v in range(4):
            W[k, v] = np.linalg.lstsq(np.stack([c_[f][..., v].ravel() for c_ in C], 1), Ya[f][..., v].ravel(), rcond=None)[0]
            P[h == k, ..., v] = sum(W[k, v, j] * C[j][h == k][..., v] for j in range(3))
            Pt[hte == k, ..., v] = sum(W[k, v, j] * Ct[j][hte == k][..., v] for j in range(3))
    print(suf or 'normal', 'pesos medios (MOS, analog, eof) por var:', np.round(W.mean(0), 2).tolist(), '| suma media', np.round(W.sum(-1).mean(), 2))
    tr = lambda Q: Q.transpose(0, 3, 1, 2).astype(np.float16)
    np.save(f'{OUT}/ext_tab_stk3{suf}_tr.npy', tr(P)); np.save(f'{OUT}/ext_tab_stk3{suf}_te.npy', tr(Pt))
    np.savez_compressed(f'{OUT}/ext_stk3{suf}.npz', val=(c[h[ev]] + P[ev] * asd).astype(np.float32), test=(c[hte] + Pt * asd).astype(np.float32))
    Yv = d['Ytr'][ev]; sc = lambda Q: 1 - (np.sqrt(((Q - Yv) ** 2).mean((0, 1, 2))) / __import__('common').C_TEST).mean()
    print('  val stk3', round(sc(c[h[ev]] + P[ev] * asd), 4))
