"""¿Dónde está el error que queda? Descompone el MSE de una mezcla en escalas:
  media del dominio por hora (sinóptica) | gran escala espacial (suavizado σ=6 px ≈ 18 km) | meso (σ 2-6) | fina (<σ 2)."""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
from common import load, Scorer, split, hour, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); h = hour(d['ttr'])[ev]
P = np.load(f'{OUT}/{sys.argv[1]}.npz')['val'].astype(np.float64); E = P - sc.y
mse = (E ** 2).mean((0, 1, 2))
m = E.mean((1, 2), keepdims=True); R = E - m
L6 = np.stack([gaussian_filter(R[..., v], (0, 6, 6), mode='nearest') for v in range(4)], -1)
L2 = np.stack([gaussian_filter(R[..., v], (0, 2, 2), mode='nearest') for v in range(4)], -1)
parts = {'media dominio': (m ** 2).mean((0, 1, 2)) * np.ones(4), 'gran escala >18km': (L6 ** 2).mean((0, 1, 2)),
         'meso 6-18km': ((L2 - L6) ** 2).mean((0, 1, 2)), 'fina <6km': ((R - L2) ** 2).mean((0, 1, 2))}
print('fracción del MSE por escala (RH, T, U, V); suma ≈ 1 salvo términos cruzados')
for k, v in parts.items(): print(f'  {k:18s}', np.round(v / mse, 3))
# fracción del error persistente dentro del día (media diaria por píxel) frente a la que cambia hora a hora
day = np.array([k[:8] for k in d['ttr'][ev]]); Dm = np.stack([E[day == x].mean(0) for x in day])
print('  sesgo del día por píxel', np.round((Dm ** 2).mean((0, 1, 2)) / mse, 3))
print('  por hora: RMSE/c', {k: np.round(np.sqrt((E[h == k] ** 2).mean((0, 1, 2))) / C_TEST, 2).tolist() for k in (0, 9, 21)})
