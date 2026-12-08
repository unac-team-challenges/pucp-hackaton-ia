"""Escribe un envío (csv + zip) a partir de una mezcla guardada con `mezcla.py --save NOMBRE [--todo]`.

Uso: python envio.py NOMBRE DESTINO      (p. ej. python envio.py p0_seguro tigers_p0_seguro)
- Toma out/NOMBRE.npz['test'] (horas 3-horarias llenas; las demás en cero y el sample no las pide).
- Recorta RH a [0, 100] y cada píxel/variable al rango visto en train (como envio_v1.py).
  SIN_RANGO=1: solo RH a [0, 100]. El recorte al rango del train pierde en 3/4 exámenes (−0,0011): la estación seca
  y fría se sale del rango de feb–jun (plan_mejora_gpu.md §24).
- SESGO="dRH,dT,dU,dV": suma esas constantes DESPUÉS de todos los recortes (sin recortarlas, salvo RH a [0, 100]; así se hizo la v29).
  Con 32 valores = 8 horas × 4 variables (hora 00: dRH,dT,dU,dV; luego 03; ...; 21) suma por hora UTC de cada fila.
- MAPA=ruta.npy: arreglo 70×35×4 (fila 0 = sur) que se suma a todas las filas DESPUÉS de SESGO; luego RH a [0, 100].
- Verifica ids y orden contra sample_submission (write_submission) y que ninguna fila pedida quede en cero.
NO sube nada a Kaggle: eso lo decide el usuario.
"""
import os, sys, zipfile
import numpy as np
from common import load, hour, write_submission, OUT, SUBMITS

name, dst = sys.argv[1], sys.argv[2]
d = load(); tte = d['tte']
P = np.load(f'{OUT}/{name}.npz')['test'].astype(np.float32)
m3 = hour(tte) % 3 == 0
assert (np.abs(P[m3]).sum((1, 2, 3)) > 0).all(), 'hay horas 3-horarias del test en cero'
P[..., 0] = np.clip(P[..., 0], 0, 100)
lo, hi = d['Ytr'].min(0), d['Ytr'].max(0)
print('fracción recortada al rango de train por píxel (RH,T,U,V):', ((P[m3] < lo) | (P[m3] > hi)).mean((0, 1, 2)).round(5))
if os.environ.get('SIN_RANGO') != '1': P = np.clip(P, lo, hi)
if os.environ.get('SESGO'):
    sg = np.array(os.environ['SESGO'].split(','), float); assert sg.size in (4, 32), 'SESGO lleva 4 valores (dRH,dT,dU,dV) o 32 (8 horas × 4)'
    if sg.size == 32: sg = sg.reshape(8, 4)[hour(tte) // 3][:, None, None, :]   # fila de la hora UTC de cada tiempo
    P = P.round(3) + sg; P[..., 0] = np.clip(P[..., 0], 0, 100)   # redondeo antes, como la v29; RH sigue en [0, 100]
if os.environ.get('MAPA'):
    mp = np.load(os.environ['MAPA']); assert mp.shape == (70, 35, 4), 'MAPA es un arreglo 70×35×4'
    P = P + mp; P[..., 0] = np.clip(P[..., 0], 0, 100)   # mismo mapa en todos los tiempos
os.makedirs(SUBMITS, exist_ok=True); path = f'{SUBMITS}/{dst}.csv'
sub = write_submission(P, tte, path)
with zipfile.ZipFile(path + '.zip', 'w', zipfile.ZIP_DEFLATED) as z: z.write(path, f'{dst}.csv')
print(path + '.zip', sub.shape, sub[['RH', 'T', 'U', 'V']].describe().loc[['mean', 'min', 'max']].round(2).to_dict())
