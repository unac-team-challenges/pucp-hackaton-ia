"""Revisión J2 (1-dic 15:40): score por miembro y variable en val normal y con hueco; fuga en el MOS con hueco."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, Scorer, split, hour, climatology, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr = hour(d['ttr']); Y = sc.y; hv = htr[ev]
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
R12 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2 fu_tau60_s0 fu_dil_s0'.split()
def vn(n):
    if n.startswith('mos_h'): return clim[hv] + np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd
    return np.load(f'{OUT}/{n}.npz')['val']
def vg(n): return np.load(f'{OUT}/{n}_g0601' + ('_npz' if n.startswith('mos_h') else '') + '.npz')['val']
r = lambda P, m=slice(None): np.sqrt(((P[m] - Y[m]) ** 2).mean((0, 1, 2))) / C_TEST
print(f'{"miembro":14s} {"normal ratio RH T U V":34s} {"hueco ratio RH T U V":34s} score n / h')
for n in R12:
    a, b = r(vn(n)), r(vg(n))
    print(f'{n:14s} {np.round(a,3)!s:34s} {np.round(b,3)!s:34s} {1-a.mean():.4f} / {1-b.mean():.4f}')
m0 = hv == 0
print('\nT a las 00 UTC (ratio):', {n: round(float(r(vg(n), m0)[1]), 3) for n in R12})
print('T a las 00 UTC normal  :', {n: round(float(r(vn(n), m0)[1]), 3) for n in R12})
# fuga: el MOS con hueco no debe ser mejor que el normal en val
print('\nmos_h_t60 hueco - normal por var (positivo = hueco peor, lo esperado):', np.round(r(vg('mos_h_t60')) - r(vn('mos_h_t60')), 4))
