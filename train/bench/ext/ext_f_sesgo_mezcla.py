"""M5 (investigacion/30 §11): sesgo por píxel y hora de la MEZCLA (F2 + P14 [0.9, 1.15]) y de miembros sueltos, medido en
un bloque de 7 días de la val y restado en el otro (las 2 direcciones). Sin y con hueco. Factor k y suavizado σ.
Uso: python ext/ext_f_sesgo_mezcla.py   (núcleo 15, 1 hilo)"""
import numpy as np
from scipy.ndimage import gaussian_filter
from fus import Banco, f2, p14, A8

B = Banco(); F = f2(B)
def corr(P, k, sig):
    Q = P.copy()
    for fit, app in ((B.A, ~B.A), (~B.A, B.A)):
        for h in range(0, 24, 3):
            m = (P[fit & (B.hv == h)] - B.Y[fit & (B.hv == h)]).mean(0)
            if sig: m = np.stack([gaussian_filter(m[..., v], sig) for v in range(4)], -1)
            Q[app & (B.hv == h)] -= k * m
    return Q
casos = {'mezcla sin': p14(B, F['sin'], B.clim[B.hv], A8), 'mezcla con': p14(B, F['con'], B.clim_g[B.hv], A8)}
for n in ('st_full_e2', 'eof', 'analog', 'unet_full_s0'):
    i = B.m.index(n); casos[f'{n} sin'] = B.V[i]; casos[f'{n} con'] = B.G[i]
for nom, P in casos.items():
    s0 = B.score(P); out = []
    for sig in (0, 2):
        for k in (0.5, 1.0): out.append(f'σ{sig} k{k} {B.score(corr(P, k, sig)) - s0:+.4f}')
    print(f'{nom:18s} {s0:.4f} | ' + '  '.join(out), flush=True)
