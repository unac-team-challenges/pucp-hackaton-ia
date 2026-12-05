"""P15 (docs/plan_mejora_gpu.md §9): resta al test λ × el sesgo medio del mapa (pred − real) por hora 3-horaria y
variable que tuvo la mezcla con hueco en la val (16–30 jun). Solo el promedio de todo el mapa: el sesgo por píxel es
clima pasajero y no aguanta la distancia; el del mapa sí (se mantiene o crece con 8+ días de separación).
Uso: python post_nivel.py ENTRADA SALIDA SESGO λ   (SESGO = out/<mezcla>_sesgo.npy de ext/arma_v10a.py; la val no cambia)"""
import sys
import numpy as np
from common import load, hour, save_preds, OUT

src, dst, sesgo, lam = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
b = np.load(f'{OUT}/{sesgo}.npy')                       # (8 horas, 4 variables)
z = np.load(f'{OUT}/{src}.npz'); P = z['test'].astype(np.float32).copy(); h = hour(load()['tte'])
for k in range(8): P[h == 3 * k] -= lam * b[k]
print(f'{dst}: λ={lam}; corrección media (RH, T, U, V) = {np.round(-lam * b.mean(0), 3).tolist()}')
save_preds(dst, z['val'], P)
