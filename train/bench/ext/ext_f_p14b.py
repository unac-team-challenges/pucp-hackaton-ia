"""F8b (investigacion/30): configuraciones fijas de P14 que se enviarían, P14 por banda de altitud, sensibilidad a la
clim de referencia y combinación con los pesos mancomunados (F2). Misma vara que ext_f_p14.py.
Uso: python ext/ext_f_p14b.py"""
import numpy as np
from fus import Banco, linea, corrige, por_var, cv_mancomunado
from common import climatology

B = Banco(); d = B.d
ref = B.tres(); linea('R12 referencia', B, ref)
CL = {'sin': B.clim[B.hv], 'con': B.clim_g[B.hv], 'cruz': B.clim_g[B.hv]}


def m_de(P, cl):
    a = P - cl; m = np.zeros_like(a)
    for blk in (B.A, ~B.A):
        for h in range(0, 24, 3):
            s = blk & (B.hv == h); m[s] = a[s].mean(0)
    return m


def fija(P, k, A, cl=None):
    m = m_de(P, CL[k] if cl is None else cl); return P + (np.asarray(A, np.float32) - 1) * m

print('# Configuraciones fijas (sin ajuste en val), sobre la mezcla R12 normal')
for A in ([0.9, 1, 1, 1], [0.9, 1.15, 1, 1], [0.8, 1, 1, 1], [0.8, 1.15, 1, 1], [0.8, 1.1, 1, 1], [0.85, 1.15, 1, 1]):
    r = {k: fija(ref[k], k, A) for k in ref}
    linea(f'a = {A}', B, r, ref); print('      aporte por var (sin | con):', por_var(B, r['sin'], ref['sin']), por_var(B, r['con'], ref['con']))

print('\n# Sensibilidad a la clim de referencia (con hueco; miembros hasta el 31-may)')
for fin in ('2024051700', '2024060100', '2024061600'):
    s = B.trn & (d['ttr'] < fin) if fin != '2024061600' else B.trn
    cl = climatology(d['Ytr'][s], d['ttr'][s])[B.hv]
    r = fija(ref['con'], 'con', [0.8, 1.15, 1, 1], cl)
    print(f'  ref hasta {fin[:8]}: con {B.score(r):.4f} (Δ {B.score(r) - B.score(ref["con"]):+.4f})')

print('\n# P14 (b ajustado) por banda de altitud (terciles del DEM)')
dem = d['dem']; q = np.quantile(dem, [1 / 3, 2 / 3]); banda = np.digitize(dem, q)   # (70, 35): 0 bajo, 2 alto
def fMz(k, P, f):
    m = m_de(P, CL[k]); return [[np.where(banda == z, m[..., v], 0) for z in range(3)] for v in range(4)]
corrige(B, ref, fMz, 'M por banda de altitud')
def fM(k, P, f):
    m = m_de(P, CL[k]); return [[m[..., v]] for v in range(4)]
M1 = corrige(B, ref, fM, 'M (referencia de F8)')

print('\n# Combinaciones con pesos mancomunados (F2)')
man = cv_mancomunado(B); linea('F2 mancomunados', B, man, ref)
c1 = {k: fija(man[k], k, [0.8, 1.15, 1, 1]) for k in man}; linea('F2 + P14 [0.8, 1.15]', B, c1, ref)
c2 = {k: fija(man[k], k, [0.9, 1.15, 1, 1]) for k in man}; linea('F2 + P14 [0.9, 1.15]', B, c2, ref)
c0 = {k: fija(ref[k], k, [0.9, 1, 1, 1]) for k in ref}; linea('envío actual (R12 + P14 0.9)', B, c0, ref)
for nom, c in (('F2+P14[0.8,1.15]', c1), ('F2+P14[0.9,1.15]', c2)):
    print(f'{nom} frente al envío actual:', {k: round(B.score(c[k]) - B.score(c0[k]), 4) for k in ('sin', 'con', 'cruz')})
    print('   boot sin:', B.boot(c['sin'], c0['sin']), '| con:', B.boot(c['con'], c0['con']))
