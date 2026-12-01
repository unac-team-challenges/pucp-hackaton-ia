"""N2-comb (investigacion/30 §12): combinaciones de miembros ridge sobre v9 (F2 + P14), con bootstrap.
Uso: python ext/ext_f_linc_comb.py 'ext_linc_gf3 ext_linc_rbf3' 'ext_linc_gf3 ext_linc_rbf3 ext_eof_ncl10' ..."""
import sys
from fus import Banco, R12, f2, p14, A8
R8 = [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
import os
V9 = R8 + ['res_full_s0:res_full_s0_g0601'] + os.environ.get('EXTRA', '').split()   # EXTRA='ext_linc_gf3 ext_eof_ncl10' = v10 A
def P(l):
    B = Banco(l); F = f2(B); return B, {'sin': p14(B, F['sin'], B.clim[B.hv], A8), 'con': p14(B, F['con'], B.clim_g[B.hv], A8)}
B0, P0 = P(V9)
for arg in sys.argv[1:]:
    _, Q = P(V9 + arg.split())
    print(f'v9 + {arg:45s} ' + '  '.join(f'{k} {B0.score(Q[k]) - B0.score(P0[k]):+.4f} {B0.boot(Q[k], P0[k])}' for k in ('sin', 'con')), flush=True)
