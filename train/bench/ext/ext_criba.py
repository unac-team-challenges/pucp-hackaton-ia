"""Criba de redes nuevas sobre la v9 (envío 9, LB 0.50519): ¿suma el miembro en la mezcla real? (R5 de investigacion/30 §9)
Base: v9 = R8 + res_full_s0, pesos F2 + P14 A8 [0.9, 1.15], vara de fus.py (CV por bloques 7+7 días).
Por candidato:
  - 'sin' (siempre): pesos NNLS solo con la val normal, base y base+candidato con la misma regla -> Δ y bootstrap.
  - 'F2' (si existe <red>_g0601 o <red sin _s0>_g0601): F2 completo, sin y con hueco -> Δ y bootstrap.
Entra a un envío solo con Δ >= +0.001 en las dos medidas de F2 (y suma acumulada >= +0.004 para gastar un envío).
Uso: python ext/ext_criba.py red1 [red2 ...] | tee -a ext/ext_criba.out"""
import os, sys
import numpy as np
from fus import Banco, R12, f2, p14, A8
from common import OUT

V9 = [n for n in R12 if n not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')] + ['res_full_s0']
B = Banco(V9)
q = lambda P, cl: p14(B, P, cl[B.hv], A8)
F = f2(B); base_f = (q(F['sin'], B.clim), q(F['con'], B.clim_g))
s_f = (B.score(base_f[0]), B.score(base_f[1]))
assert abs(s_f[0] - 0.4921) < 6e-5 and abs(s_f[1] - 0.4566) < 6e-5, f'la base no reproduce la v9 de ext_v9.out: {s_f}'
base_s = q(B.cv(B.V, B.V), B.clim); s_s = B.score(base_s)
print(f'v9 base: F2 sin {s_f[0]:.4f} con {s_f[1]:.4f} | pesos solo normal: sin {s_s:.4f}', flush=True)
for c in sys.argv[1:]:
    v = np.load(f'{OUT}/{c}.npz')['val'].astype(np.float32)[None]
    assert v.shape[1:] == B.V.shape[1:], (c, v.shape)
    Vc = np.concatenate([B.V, v]); r = q(B.cv(Vc, Vc), B.clim)
    print(f'{c:22s} solo {B.score(v[0]):.4f} | sin (pesos normal) {B.score(r) - s_s:+.4f} boot {B.boot(r, base_s)}', flush=True)
    g = next((f'{OUT}/{x}_g0601.npz' for x in (c, c.replace('_s0', '')) if os.path.exists(f'{OUT}/{x}_g0601.npz')), None)
    if g:
        Gc = np.concatenate([B.G, np.load(g)['val'].astype(np.float32)[None]]); Fc = f2(B, V=Vc, G=Gc)
        a, b = q(Fc['sin'], B.clim), q(Fc['con'], B.clim_g)
        print(f'{"":22s} F2 sin {B.score(a) - s_f[0]:+.4f} {B.boot(a, base_f[0])} | con {B.score(b) - s_f[1]:+.4f} {B.boot(b, base_f[1])}', flush=True)
