"""Guarda los pesos de la mezcla F2 de un envío en un archivo, para el producto (models/), sin cambiar el cálculo.
pesos[h, v, m]: hora UTC 3-horaria h (0, 3, ..., 21), variable v (RH, T, U, V), miembro m; luego P14 con a = [a_RH, a_T, 1, 1].
Autocontrol: aplicar los pesos guardados a los _todo reproduce out/p0_<nombre>.npz (máx |dif| = 0).
Uso: python ext/ext_pesos.py <nombre> <destino.npz> extra1 [extra2 ...]   (miembros = v9 + extras, como ext_arma.py)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fus import Banco, pesos_mancomunados, A8, R12
from common import OUT
nombre, dest, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
MEM = [n for n in R12 if n not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')] + ['res_full_s0'] + extra
B = Banco(MEM, test=True); W = pesos_mancomunados(B, np.ones(len(B.Y), bool)); H = list(range(0, 24, 3))
pesos = np.array([[W[(h, v)] for v in range(4)] for h in H], np.float64)   # (8, 4, M)
assert np.allclose(pesos.sum(-1), 1) and (pesos >= 0).all()
P = np.zeros(B.T.shape[1:], np.float32)
for i, h in enumerate(H):
    s = B.hte == h
    for v in range(4): P[s, ..., v] = np.tensordot(pesos[i, v], B.T[..., v][:, s], 1)
m3 = B.hte % 3 == 0; ref = np.load(f'{OUT}/p0_{nombre}.npz')['test']
dif = float(np.abs(P[m3] - ref[m3]).max()); print('autocontrol pesos guardados vs', f'p0_{nombre}:', dif); assert dif < 1e-4
np.savez(dest, pesos=pesos, horas_utc=np.array(H), variables=np.array(['RH', 'T', 'U', 'V']), miembros=np.array(MEM),
         p14_a=np.array(A8, np.float32), shrink=np.float32(0.3))
print('guardado', dest, pesos.shape, '| miembros', MEM)
