"""P10 + J2 (1-dic 16:00): pesos de mezcla por tramo de hueco en el test (investigacion/25 P10, ext/ext_j2_cruce.out).

Como la mezcla es lineal en los pesos, mezclar las salidas equivale a mezclar los pesos:
  test(día) = (1 - α) · NORMAL + α · HUECO,  α = A_CORTO si el día está a <= CORTE días del 30-jun (fin del P0), si no A_LARGO.
NORMAL y HUECO son out/<n>.npz de `mezcla.py --todo --save` sin y con `--valfrom _g0601` (mismos miembros).
La val guardada es la de NORMAL (solo informativa). Uso: python tramos.py NORMAL HUECO SALIDA [A_CORTO=0.5] [A_LARGO=1] [CORTE=15]
"""
import sys
import numpy as np, pandas as pd
from common import load, save_preds, OUT

nor, hue, dst = sys.argv[1:4]
a_c, a_l, corte = (float(x) for x in (sys.argv[4:7] + ['0.5', '1', '15'][len(sys.argv[4:7]):]))
d = load(); tte = pd.to_datetime(d['tte'], format='%Y%m%d%H')
gap = (tte.normalize() - pd.Timestamp('2024-06-30')).days.values      # 2-jul = 2 ... 4-ago = 35
alfa = np.where(gap <= corte, a_c, a_l).astype(np.float32)[:, None, None, None]
N, H = np.load(f'{OUT}/{nor}.npz'), np.load(f'{OUT}/{hue}.npz')
assert N['test'].shape == H['test'].shape and gap.min() == 2 and gap.max() == 35
P = (1 - alfa) * N['test'] + alfa * H['test']
# autoprueba: los extremos reproducen las entradas
k = np.where(gap <= corte)[0][0], np.where(gap > corte)[0][0]
assert np.allclose(P[k[0]], (1 - a_c) * N['test'][k[0]] + a_c * H['test'][k[0]]) and np.allclose(P[k[1]], (1 - a_l) * N['test'][k[1]] + a_l * H['test'][k[1]])
print(f'{dst}: α corto {a_c} ({(gap <= corte).sum() // 24} días), α largo {a_l} ({(gap > corte).sum() // 24} días)')
save_preds(dst, N['val'], P)
