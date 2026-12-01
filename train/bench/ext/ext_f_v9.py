"""V9 (investigacion/30 §11): suma de las piezas que pasaron, sobre el envío 8 (R12 F2 + P14 [0.9, 1.15]).
Uso: python ext/ext_f_v9.py   (núcleo 15, 1 hilo)"""
from fus import Banco, R12, f2, p14, A8

R8 = [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
RES = 'res_full_s0:res_full_s0_g0601'
def P(lista):
    B = Banco(lista); F = f2(B)
    return B, {'sin': p14(B, F['sin'], B.clim[B.hv], A8), 'con': p14(B, F['con'], B.clim_g[B.hv], A8)}
B0, P0 = P(R12)
for nom, lista in (('R8 + res_full', R8 + [RES]), ('R8 + res_full + ext_stk3', R8 + [RES, 'ext_stk3']),
                   ('R8 + res_full + eof_ncl10', R8 + [RES, 'ext_eof_ncl10']),
                   ('R8 + res_full + ext_stk3 + eof_ncl10', R8 + [RES, 'ext_stk3', 'ext_eof_ncl10'])):
    B, Pn = P(lista)
    print(f'{nom:38s} ' + '  '.join(f'{k} {B.score(Pn[k]):.4f} ({B.score(Pn[k]) - B0.score(P0[k]):+.4f}; boot {B.boot(Pn[k], P0[k])})' for k in ('sin', 'con')), flush=True)
