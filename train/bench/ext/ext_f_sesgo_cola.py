"""M4 (investigacion/30 §11): ¿el sesgo por píxel y hora persiste semanas? Proxy: eof entrenado hasta el 15-may
(ext_eof_c0516_g0516_cola.npz, de ext_f_eof.py con SAVE_COLA=1). Sesgo medido en una ventana etiquetada que el modelo no vio
y restado en la val 16–30 jun. Ventanas: 16–31 may (termina 16 d antes de la val) y 1–15 jun (pegada a la val).
Variantes: factor k y suavizado espacial gaussiano (σ en píxeles) del campo de sesgo.
Uso: python ext/ext_f_sesgo_cola.py   (núcleo 15, 1 hilo)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.ndimage import gaussian_filter
from common import load, hour, OUT, C_TEST

d = load(); z = np.load(f'{OUT}/ext_eof_c0516_g0516_cola.npz'); t, P = z['t'], z['P'].astype(np.float64)
pos = {k: i for i, k in enumerate(d['ttr'])}; Y = d['Ytr'][[pos[k] for k in t]].astype(np.float64); h = hour(t)
val = t >= '2024061600'; W = {'16–31 may': (t >= '2024051600') & (t < '2024060100'), '1–15 jun': (t >= '2024060100') & (t < '2024061600')}
sc = lambda Q: 1 - (np.sqrt(((Q[val] - Y[val]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
r = lambda Q: np.sqrt(((Q[val] - Y[val]) ** 2).mean((0, 1, 2))) / C_TEST
s0 = sc(P); print(f'eof hasta 15-may, val 16–30 jun (hueco 32–46 d): {s0:.4f}  razón {np.round(r(P), 3).tolist()}')
for wn, w in W.items():
    for sig in (0, 2, 5):
        b = np.zeros((24, 70, 35, 4))
        for k in range(0, 24, 3):
            m = (P[w & (h == k)] - Y[w & (h == k)]).mean(0)
            b[k] = np.stack([gaussian_filter(m[..., v], sig) for v in range(4)], -1) if sig else m
        for kf in (0.5, 1.0):
            Q = P - kf * b[h]
            print(f'  sesgo de {wn:9s} σ={sig} k={kf}: {sc(Q):.4f} ({sc(Q) - s0:+.4f})  por var {np.round(r(P) - r(Q), 3).tolist()}', flush=True)
    # solo el escalar del dominio (por hora y var)
    bs = np.zeros((24, 1, 1, 4))
    for k in range(0, 24, 3): bs[k] = (P[w & (h == k)] - Y[w & (h == k)]).mean((0, 1, 2))
    Q = P - bs[h]; print(f'  escalar del dominio de {wn}: {sc(Q):.4f} ({sc(Q) - s0:+.4f})')
