"""Envíos diagnósticos D1/D2 (investigacion/33): P0 de subconjuntos de v10 A, F2 (pesos mancomunados con toda la val).
Autocontrol: el mismo procedimiento con todos los miembros reproduce out/p0_v10a.npz (test, horas que puntúan)."""
import numpy as np
from fus import Banco, pesos_mancomunados
from common import save_preds, OUT
from ext_bosque import V10A
from diag_redes import EST, RED
def arma(l):
    B = Banco(l, test=True); W = pesos_mancomunados(B, np.ones(len(B.Y), bool))
    return B, B.apply(W, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32))
B, P = arma(V10A); m3 = B.hte % 3 == 0
ref = np.load(f'{OUT}/p0_v10a.npz')['test']; dif = float(np.abs(P[m3] - ref[m3]).max())
print(f'autocontrol v10 A: máx |dif| {dif:.2e}', flush=True); assert dif < 1e-3
for nom, l in (('diag_est', EST), ('diag_red', RED)):
    B, P = arma(l); save_preds(f'p0_{nom}', np.zeros_like(B.Y), P)
    print(f'p0_{nom}: media test por var {np.round(P[m3].mean((0, 1, 2)), 3).tolist()} (v10 A {np.round(ref[m3].mean((0, 1, 2)), 3).tolist()})', flush=True)
