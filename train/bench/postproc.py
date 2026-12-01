"""Micro-pruebas de post-proceso sobre una mezcla guardada (val CV) — B1, B2 y F1 de `18`.
Cada corrección se ajusta en la mitad de los días de val y se aplica a la otra (2 direcciones).
Uso: python postproc.py <nombre_npz>"""
import sys
import numpy as np
from common import load, Scorer, split, hour, climatology, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); h = hour(d['ttr'])[ev]
clim = climatology(d['Ytr'][trn], d['ttr'][trn])[h].astype(np.float64)
P = np.load(f'{OUT}/{sys.argv[1]}.npz')['val'].astype(np.float64); Y = sc.y.astype(np.float64)
day = np.array([k[:8] for k in d['ttr'][ev]]); ud = sorted(set(day)); half = np.isin(day, ud[::2])
err = lambda Q, i: 1 - (np.sqrt(((Q[i] - Y[i]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
def boot(Q):
    rng = np.random.default_rng(0); o = np.array([err(Q, i) - err(P, i) for i in
        (np.concatenate([np.where(day == x)[0] for x in rng.choice(ud, len(ud))]) for _ in range(1000))])
    return f'{o.mean():+.4f} IC90 [{np.quantile(o, .05):+.4f}, {np.quantile(o, .95):+.4f}] P {(o > 0).mean():.2f}'
def cvapply(fn):
    Q = P.copy()
    for f, a in [(half, ~half), (~half, half)]: Q[a] = fn(f, a)
    return Q
print(f'base {sys.argv[1]}: {sc(P)["score"]:.4f}')
for al in (0.25, 0.5, 1.0):   # B1 sesgo por hora y píxel, encogido
    def b1(f, a):
        out = P[a].copy()
        for k in set(h[a]): m = h[f] == k; out[h[a] == k] -= al * (P[f][m] - Y[f][m]).mean(0)
        return out
    print(f'B1 sesgo hora×píxel α={al}: {sc(cvapply(b1))["score"]:.4f}  {boot(cvapply(b1))}')
def b2(f, a):   # B2 escala de la anomalía por variable y hora
    out = P[a].copy()
    for k in set(h[a]):
        m, n = h[f] == k, h[a] == k; A = (P[f][m] - clim[f][m]); B = (Y[f][m] - clim[f][m])
        s = (A * B).sum((0, 1, 2)) / (A * A).sum((0, 1, 2)); out[n] = clim[a][n] + s * (P[a][n] - clim[a][n])
    return out
Q = cvapply(b2); print(f'B2 escala anomalía var×hora: {sc(Q)["score"]:.4f}  {boot(Q)}')
for dt in (np.float16, np.float32):   # F1 precisión
    print(f'F1 predicción en {dt.__name__}: {sc(P.astype(dt).astype(np.float64))["score"]:.6f} (float64 {sc(P)["score"]:.6f})')
# Hacia adelante (como el test): ajustar en los primeros 7 días de val, aplicar a los últimos 7
first = np.isin(day, ud[:7]); last = ~first
def fwd(fn):
    Q = P.copy(); Q[last] = fn(first, last); return Q
errm = lambda Q, m: 1 - (np.sqrt(((Q[m] - Y[m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for al in (0.25, 0.5, 1.0):
    def b1(f, a, al=al):
        out = P[a].copy()
        for k in set(h[a]): m = h[f] == k; out[h[a] == k] -= al * (P[f][m] - Y[f][m]).mean(0)
        return out
    print(f'ADELANTE B1 α={al}: últimos 7 días {errm(P, last):.4f} -> {errm(fwd(b1), last):.4f}')
def b1g(f, a, al=0.5):   # sesgo global por variable y hora (sin píxel), más robusto
    out = P[a].copy()
    for k in set(h[a]): m = h[f] == k; out[h[a] == k] -= al * (P[f][m] - Y[f][m]).mean((0, 1, 2))
    return out
print(f'ADELANTE sesgo var×hora sin píxel α=0.5: {errm(P, last):.4f} -> {errm(fwd(b1g), last):.4f}')
print(f'ADELANTE B2 escala: {errm(P, last):.4f} -> {errm(fwd(b2), last):.4f}')
