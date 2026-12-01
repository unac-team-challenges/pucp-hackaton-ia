"""Arma una versión de envío desde la v9: miembros = v9 + extras, F2 (wG 0.5, shrink 0.3) sobre los _todo, con dos
implementaciones que deben coincidir: (A) la propia de ext_arma_v9.py y (B) fus.py. Autocontrol: (A) con la v9 reproduce
out/p0_v9.npz. Mide además, sin reutilizar números de nadie, el Δ sobre la v9 (F2 + P14 A8, CV por bloques, bootstrap)
y la estabilidad por bloque. Guarda out/p0_<nombre>.npz (sin P14; P14 con post_p14.py).
Uso: python ext/ext_arma.py <nombre> extra1 [extra2 ...]"""
import sys
import numpy as np
import ext_arma_v9 as E   # reutiliza trio/propia; ejecuta su autocontrol R12 al importar
from fus import Banco, pesos_mancomunados, cv_mancomunado, f2, p14, A8
from common import save_preds, OUT
nombre, extra = sys.argv[1], sys.argv[2:]
m3 = E.m3; V9 = E.V9; MEM = V9 + extra
print('autocontrol v9 (A) vs p0_v9:', float(np.abs(E.propia(V9)[m3] - np.load(f'{OUT}/p0_v9.npz')['test'][m3]).max()), flush=True)
PA = E.propia(MEM)
B = Banco(MEM, test=True); W = pesos_mancomunados(B, np.ones(len(B.Y), bool))
PB = B.apply(W, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32))
dif = float(np.abs(PA[m3] - PB[m3]).max()); print(f'{nombre} (A) vs (B) máx |dif|: {dif} | miembros {MEM}', flush=True)
assert dif < 1e-3
n9 = len(V9); q = lambda P, cl: p14(B, P, cl[B.hv], A8)
P9, P10 = f2(B, V=B.V[:n9], G=B.G[:n9]), f2(B)
for k, cl in (('sin', B.clim), ('con', B.clim_g)):
    a, b = q(P10[k], cl), q(P9[k], cl)
    blq = [B.score(a, m) - B.score(b, m) for m in (B.A, ~B.A)]
    print(f'{k}: v9 {B.score(b):.4f} -> {nombre} {B.score(a):.4f} ({B.score(a) - B.score(b):+.4f}) boot {B.boot(a, b)} | bloques {blq[0]:+.4f} {blq[1]:+.4f}', flush=True)
save_preds(f'p0_{nombre}', cv_mancomunado(B)['sin'], PA)
