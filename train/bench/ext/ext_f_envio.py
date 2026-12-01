"""Arma la mezcla P0 de R12 con pesos mancomunados (F2, investigacion/30) y la guarda en out/<nombre>.npz.
Pesos: NNLS por hora y variable con TODA la val normal y la _g0601 apiladas; test = miembros _todo (P0).
Autocontrol: los pesos normales (solo val normal) aplicados al mismo test reproducen out/p0_r12.npz.
Después: post_p14.py <nombre> <nombre>_p14t 0.8 1.15  y  envio.py ... (no sube nada).
Uso: python ext/ext_f_envio.py p0_r12_man"""
import sys
import numpy as np
from fus import Banco, pesos_mancomunados
from common import save_preds, OUT

nombre = sys.argv[1]
B = Banco(test=True); todo = np.ones(len(B.Y), bool)
Wn = B.fit(B.V, todo)                                     # pesos normales (como mezcla.py --save)
Pn = B.apply(Wn, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32))
ref = np.load(f'{OUT}/p0_r12.npz')['test']; m3 = B.hte % 3 == 0
dif = np.abs(Pn[m3] - ref[m3]).max()
print('autocontrol: |pesos normales − out/p0_r12.npz| máx en el test =', float(dif))
assert dif < 1e-3, 'no reproduce el envío p0_r12'
Wm = pesos_mancomunados(B, todo)
Pm = B.apply(Wm, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32))
from fus import cv_mancomunado
Pv = cv_mancomunado(B)['sin']                             # val fuera de pliegue (solo como registro)
save_preds(nombre, Pv, Pm)
print(f'guardado out/{nombre}.npz | val CV {B.score(Pv):.4f}')
print('RMS de la diferencia con p0_r12 en el test (RH, T, U, V):', np.sqrt(((Pm[m3] - ref[m3]) ** 2).mean((0, 1, 2))).round(3).tolist())
print('pesos 00 UTC de T, normales  :', dict(zip(B.m, np.round(Wn[(0, 1)], 2).tolist())))
print('pesos 00 UTC de T, mancomun. :', dict(zip(B.m, np.round(Wm[(0, 1)], 2).tolist())))
print('peso medio por miembro (normales -> mancomunados):')
for i, n in enumerate(B.m):
    print(f'  {n:14s} {np.mean([w[i] for w in Wn.values()]):.3f} -> {np.mean([w[i] for w in Wm.values()]):.3f}')
