"""P14 (investigacion/25): escala la anomalía media predicha del propio periodo, por semana, píxel y hora.

pred' = pred + (a_v - 1) * m, donde m = media de (pred - clim_trn) sobre cada semana del test, por píxel y hora UTC
(solo horas 3-horarias, las que puntúan). Solo usa la predicción del test (sin etiquetas). U y V no se tocan por
defecto. Riesgo alto (corrección de nivel): se decide únicamente con un envío A/B en el LB.
Uso: python post_p14.py ENTRADA SALIDA a_RH [a_T]      (lee y escribe out/<nombre>.npz; la val se copia sin cambios)
"""
import sys
import numpy as np, pandas as pd
from common import load, split, hour, climatology, save_preds, OUT

src, dst, a_rh = sys.argv[1], sys.argv[2], float(sys.argv[3])
a_t = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
A = np.array([a_rh, a_t, 1.0, 1.0], np.float32)
d = load(); trn = split(d['ttr'])[0]; tte = d['tte']; h = hour(tte)
cl = climatology(d['Ytr'][trn], d['ttr'][trn])[h]
z = np.load(f'{OUT}/{src}.npz'); P = z['test'].astype(np.float32).copy()
wk = ((pd.to_datetime(tte, format='%Y%m%d%H') - pd.Timestamp('2024-07-02')).days // 7).values
m3 = h % 3 == 0
for w in np.unique(wk[m3]):
    for k in range(0, 24, 3):
        s = m3 & (wk == w) & (h == k)
        if s.any(): P[s] += (A - 1) * (P[s] - cl[s]).mean(0)
dm = (P[m3] - z['test'][m3]).mean((0, 1, 2))
print(f'{dst}: cambio medio en el test (RH, T, U, V) = {np.round(dm, 3).tolist()}')
save_preds(dst, z['val'], P)
