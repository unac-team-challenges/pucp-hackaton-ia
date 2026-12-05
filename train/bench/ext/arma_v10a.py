"""Jurado de la v10a: pesos F2 por hora y variable (fus.py) sobre los 11 miembros, aplicados a los _todo -> out/p0_v10a.npz.
Igual que la implementación (B) de ext_arma.py, sin sus autocontroles de R12/v9 (piden miembros que la v10a no usa).
Imprime la val (sin hueco / con hueco; envío 10: 0.4945 / 0.4613) y la diferencia con los pesos del envío 10
(models/mezcla_v10a.npz). Uso: python ext/arma_v10a.py [miembro_extra ...]
Con miembros extra guarda out/p0_v10a_<extras>.npz y no compara pesos (el envío 10 no los tiene)."""
import os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); sys.path.insert(0, os.path.dirname(AQUI))
from fus import Banco, pesos_mancomunados, cv_mancomunado, f2, p14, A8, R12
from common import save_preds, OUT

MEM = [n for n in R12 if n not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')] + ['res_full_s0', 'ext_linc_gf3', 'ext_eof_ncl10']
EXTRA = sys.argv[1:]; MEM += EXTRA; NOMBRE = '_'.join(['p0_v10a'] + EXTRA)
B = Banco(MEM, test=True); W = pesos_mancomunados(B, np.ones(len(B.Y), bool))
save_preds(NOMBRE, cv_mancomunado(B)['sin'], B.apply(W, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32)))

F = f2(B)
print(f"val {NOMBRE[3:]} + P14: sin hueco {B.score(p14(B, F['sin'], B.clim[B.hv], A8)):.4f} | "
      f"con hueco {B.score(p14(B, F['con'], B.clim_g[B.hv], A8)):.4f}   (envío 10: 0.4945 | 0.4613)")
# P15: sesgo medio del mapa (pred − real) por hora 3-horaria y variable de la mezcla con hueco + P14, para post_nivel.py
Q = p14(B, F['con'], B.clim_g[B.hv], A8)
np.save(f'{OUT}/{NOMBRE}_sesgo.npy', np.stack([(Q[B.hv == h] - B.Y[B.hv == h]).mean((0, 1, 2)) for h in range(0, 24, 3)]))
if EXTRA: sys.exit()
ref = np.load(os.path.join(AQUI, '..', '..', '..', 'models', 'mezcla_v10a.npz'))
assert list(ref['miembros']) == MEM, (list(ref['miembros']), MEM)
pesos = np.array([[W[(h, v)] for v in range(4)] for h in range(0, 24, 3)])
print(f"pesos vs envío 10: máx |dif| {np.abs(pesos - ref['pesos']).max():.4f}")
