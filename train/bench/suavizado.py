"""H21/H22: post-procesos sobre la mezcla fuera de pliegue (out/mix10.npz, val = predicción CV por bloques).
Temporal: P' = (1-a-b)·P_t + a·P_{t-3} + b·P_{t+3} (mismo día; b>0 usa horas futuras del GFS vía el modelo).
Espacial: filtro gaussiano por variable (sigma>0 suaviza; 'unsharp' con k<0 realza).
Parámetros elegidos en una mitad (bloques 7 días) y medidos en la otra, en las 2 direcciones."""
import sys
import numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter
from common import load, Scorer, split, OUT
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); t = d['ttr'][ev]
P = np.load(f'{OUT}/{sys.argv[1] if len(sys.argv) > 1 else "mix10"}.npz')['val'].astype(np.float64); Y = sc.y.astype(np.float64)
ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(t)}; day = np.array([k[:8] for k in t]); ud = np.unique(day)
def sh(L):   # índice de t-L en val, mismo día; si no existe, el propio t
    return np.array([pos.get(x, i) if x[:8] == t[i][:8] else i for i, x in enumerate((ts - pd.Timedelta(hours=L)).strftime('%Y%m%d%H'))])
im, ip = sh(3), sh(-3)
rm = lambda Q, m: np.sqrt(((Q[m] - Y[m]) ** 2).mean((0, 1, 2)))
def score_v(Q, m): return rm(Q, m) / np.array([25.360, 2.0652, 2.6776, 2.0876])
def temporal(a, b): return (1 - a - b) * P + a * P[im] + b * P[ip]
def espacial(s, k):  # k=1: suavizado; k<0: realce unsharp
    if s == 0: return P
    G = np.stack([gaussian_filter(P[..., v], (0, s, s), mode='nearest') for v in range(4)], -1)
    return G if k == 1 else P + (-k) * (P - G)
halves = [np.isin(day, ud[:7]), np.isin(day, ud[7:])]
def cv(cands, fn):   # elige por variable en una mitad, aplica en la otra
    out = np.zeros(4)
    for f, ap in [(0, 1), (1, 0)]:
        S = {c: score_v(fn(*c), halves[f]) for c in cands}
        for v in range(4):
            c = min(S, key=lambda c: S[c][v]); out[v] += score_v(fn(*c), halves[ap])[v] ** 2 * halves[ap].sum()
    return 1 - np.sqrt(out / len(t)).mean(), {v: min({c: score_v(fn(*c), np.ones(len(t), bool)) for c in cands}.items(), key=lambda x: x[1][v])[0] for v in range(4)}
base = 1 - np.sqrt(np.stack([score_v(P, h) ** 2 * h.sum() for h in halves]).sum(0) / len(t)).mean()
print(f'base {base:.4f}')
A = [0, .05, .1, .15, .2]
print('temporal causal  (a,0):', *cv([(a, 0) for a in A], temporal))
print('temporal simétr. (a,a):', *cv([(a, a) for a in A], temporal))
print('temporal libre   (a,b):', *cv([(a, b) for a in A for b in A if a + b < .5], temporal))
print('espacial suav.  (s,1) :', *cv([(s, 1) for s in [0, .5, .75, 1, 1.5]], espacial))
print('espacial realce (s,k) :', *cv([(0, 1)] + [(s, k) for s in [1, 2] for k in [-.1, -.2, -.3]], espacial))
