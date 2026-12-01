"""N2-aud (investigacion/30 §12): auditoría del miembro ridge de campo completo. Sobre v9 (R8 + res_full, F2 + P14):
+ linc, + linc + ext_eof_ncl10; bootstrap por días; optimismo de selección (elegir en un bloque, medir en el otro);
cruz (pesos de V aplicados a G). Uso: python ext/ext_f_linc_aud.py ext_linc_gf3   (núcleo 15, 1 hilo)"""
import sys, numpy as np
from fus import Banco, R12, f2, p14, A8

L = sys.argv[1]
R8 = [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
V9 = R8 + ['res_full_s0:res_full_s0_g0601']
C = {'v9': V9, 'v9+linc': V9 + [L], 'v9+ncl': V9 + ['ext_eof_ncl10'], 'v9+linc+ncl': V9 + [L, 'ext_eof_ncl10']}
P = {}
for n, l in C.items():
    B = Banco(l); F = f2(B)
    P[n] = {'sin': p14(B, F['sin'], B.clim[B.hv], A8), 'con': p14(B, F['con'], B.clim_g[B.hv], A8),
            'cruz': p14(B, B.cv(B.V, B.G), B.clim_g[B.hv], A8)}
    if n != 'v9': del B
B = Banco(V9)
for n in C:
    s = {k: B.score(v) for k, v in P[n].items()}; r = {k: B.score(v) for k, v in P['v9'].items()}
    print(f'{n:13s} ' + '  '.join(f'{k} {s[k]:.4f} ({s[k] - r[k]:+.4f})' for k in s), flush=True)
    if n != 'v9':
        for k in ('sin', 'con'): print(f'    bootstrap {k}: {B.boot(P[n][k], P["v9"][k])}', flush=True)
        a = {b: {k: B.score(P[n][k], m) - B.score(P['v9'][k], m) for k in ('sin', 'con')} for b, m in (('A', B.A), ('B', ~B.A))}
        print(f'    por bloque: A sin {a["A"]["sin"]:+.4f} con {a["A"]["con"]:+.4f} | B sin {a["B"]["sin"]:+.4f} con {a["B"]["con"]:+.4f}', flush=True)
