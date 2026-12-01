"""Auditoría §11.4: optimismo de selección de la v9. Se elige el mejor conjunto mirando solo un bloque de 7 días de la
val (media de sin y con) y se mide su ganancia frente a R12 en el OTRO bloque; las 2 direcciones.
Uso: python ext/ext_f_v9_optimismo.py   (núcleo 15, 1 hilo, con tope de RAM)"""
import numpy as np
from fus import Banco, R12, f2, p14, A8

R8 = [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
RES = 'res_full_s0:res_full_s0_g0601'
C = {'R12': R12, 'R8': R8, 'R12+res': R12 + [RES], 'R8+res': R8 + [RES], 'R8+res+stk3': R8 + [RES, 'ext_stk3'],
     'R8+res+ncl': R8 + [RES, 'ext_eof_ncl10'], 'R8+res+stk3+ncl': R8 + [RES, 'ext_stk3', 'ext_eof_ncl10']}
S = {}
for n, l in C.items():
    B = Banco(l); F = f2(B); P = {'sin': p14(B, F['sin'], B.clim[B.hv], A8), 'con': p14(B, F['con'], B.clim_g[B.hv], A8)}
    iA, iB = np.where(B.A)[0], np.where(~B.A)[0]
    S[n] = {blk: {k: B.score(P[k], i) for k in ('sin', 'con')} for blk, i in (('A', iA), ('B', iB))}
    del B, F, P
for sel, med in (('A', 'B'), ('B', 'A')):
    g = {n: np.mean([S[n][sel][k] - S['R12'][sel][k] for k in ('sin', 'con')]) for n in C}
    best = max(g, key=g.get)
    print(f'elige en {sel}: {best} (Δ en {sel} {g[best]:+.4f}) -> mide en {med}: sin {S[best][med]["sin"] - S["R12"][med]["sin"]:+.4f}'
          f' con {S[best][med]["con"] - S["R12"][med]["con"]:+.4f}')
for n in C:
    print(f'  {n:16s} ' + '  '.join(f'{b}: sin {S[n][b]["sin"] - S["R12"][b]["sin"]:+.4f} con {S[n][b]["con"] - S["R12"][b]["con"]:+.4f}' for b in 'AB'))
