"""ext P17c. Base apilada en train: stk = w_M·MOS_t60 + w_A·analog_OOF por hora+var (pesos de MCO en trn fuera de pliegue).
Guarda out/ext_tab_stk{suf}_tr.npy / _te.npy (formato tab_*: (n,4,70,35) float16, anomalía/asd) y out/ext_stk{suf}.npz
(val, test en unidades físicas) para mezcla.py. Imprime los pesos (¿suman >1? = los miembros estadísticos están encogidos)."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hte = hour(d['tte'])
for FIN, suf in [('2024-06-16', ''), ('2024-06-01', '_g0601')]:
    trn = trn0 & (ts < FIN); c = climatology(d['Ytr'][trn], t[trn]).astype(np.float32); asd = (d['Ytr'][trn] - c[h[trn]]).std((0, 1, 2)).astype(np.float32)
    L = lambda f: np.load(f).astype(np.float32).transpose(0, 2, 3, 1)
    M, A = L(f'{OUT}/tab_mos_t60{suf}_tr.npy'), L(f'{OUT}/ext_tab_ana{suf}_tr.npy'); Mt, At = L(f'{OUT}/tab_mos_t60{suf}_te.npy'), L(f'{OUT}/ext_tab_ana{suf}_te.npy')
    Ya = (d['Ytr'] - c[h]) / asd; P, Pt = np.zeros_like(M), np.zeros_like(Mt); W = np.zeros((24, 4, 2))
    for k in range(24):
        f = trn & (h == k)
        for v in range(4):
            W[k, v] = np.linalg.lstsq(np.stack([M[f][..., v].ravel(), A[f][..., v].ravel()], 1), Ya[f][..., v].ravel(), rcond=None)[0]
            P[h == k, ..., v] = W[k, v, 0] * M[h == k][..., v] + W[k, v, 1] * A[h == k][..., v]
            Pt[hte == k, ..., v] = W[k, v, 0] * Mt[hte == k][..., v] + W[k, v, 1] * At[hte == k][..., v]
    print(suf or 'normal', 'pesos medios (MOS, analog) por var:', np.round(W.mean(0), 2).tolist(), '| suma media', np.round(W.sum(-1).mean(), 2))
    tr = lambda Q: Q.transpose(0, 3, 1, 2).astype(np.float16)
    np.save(f'{OUT}/ext_tab_stk{suf}_tr.npy', tr(P)); np.save(f'{OUT}/ext_tab_stk{suf}_te.npy', tr(Pt))
    np.savez_compressed(f'{OUT}/ext_stk{suf}.npz', val=(c[h[ev]] + P[ev] * asd).astype(np.float32), test=(c[hte] + Pt * asd).astype(np.float32))
