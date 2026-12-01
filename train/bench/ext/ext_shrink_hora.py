"""ext P8: encogimiento de la mezcla distinto por hora. Combina predicciones CV (fuera de pliegue) de mezcla.py R10
guardadas con --shrink 0 / 0.1 / 0.3 / 0.5, eligiendo el shrink de cada hora. Informa score por hora y combinaciones."""
import numpy as np
from common import load, split, hour, C_TEST
d = load(); trn, val, ev = split(d['ttr']); Y = d['Ytr'][ev].astype(np.float64); hv = hour(d['ttr'])[ev]
P = {s: np.load(f'out/ext_r10cv{t}.npz')['val'].astype(np.float64) for s, t in [(0, '_s0'), (0.1, '_s01'), (0.3, ''), (0.5, '_s05')]}
sc = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for s in P: print(f'shrink {s}: total {sc(P[s]):.4f} |', ' '.join(f'{k:02d}:{1 - (np.sqrt(((P[s][hv == k] - Y[hv == k]) ** 2).mean((0, 1, 2))) / C_TEST).mean():.4f}' for k in range(0, 24, 3)))
for s00 in (0, 0.1):
    Q = P[0.3].copy(); Q[hv == 0] = P[s00][hv == 0]; print(f'shrink 0.3 salvo 00 UTC={s00}: {sc(Q):.4f} ({sc(Q) - sc(P[0.3]):+.4f})')
# Regla de 2 parámetros (no elegida hora a hora): 00 UTC sin encoger, resto 0.5
Q = P[0.5].copy(); Q[hv == 0] = P[0][hv == 0]; print(f'regla 00=0, resto=0.5: {sc(Q):.4f} ({sc(Q) - sc(P[0.3]):+.4f})')
Q = P[0.3].copy(); Q[hv == 0] = P[0][hv == 0]; Q[hv == 3] = P[0][hv == 3]; print(f'00 y 03 sin encoger, resto 0.3: {sc(Q):.4f} ({sc(Q) - sc(P[0.3]):+.4f})')
