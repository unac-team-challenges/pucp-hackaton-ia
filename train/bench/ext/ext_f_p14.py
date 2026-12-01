"""F8 (investigacion/30): P14 medido sobre la mezcla R12, sin hueco / con hueco / cruzado, y generalizado.
Notación: c = clim de referencia (train de los miembros), a = P − c, m = media de a en el bloque aplicado
(por píxel y hora UTC; sin etiquetas, como post_p14.py por semana), r = a − m (variación dentro del bloque).
Variantes (todas: Y − P = Σ b·columna, b por variable ajustado en un bloque de 7 días y medido en el otro):
  G   escala global de la anomalía            Y − P = b·a                     (control de ext_f_post.py)
  M   P14: escala solo la media del periodo    Y − P = b·m
  MR  media y variación por separado           Y − P = b1·m + b2·r
  Mh  P14 con b por hora UTC (8 × 4 parámetros)
  Mrec  P14 con c = clim de los últimos 30 días del train de los miembros
  fijos: P14 con a_RH = 0.9 y 0.8 (lo enviado al LB), sin ajuste
Uso: python ext/ext_f_p14.py"""
import numpy as np
from fus import Banco, linea, corrige, por_var

B = Banco(); d = B.d
ref = B.tres(); linea('R12 referencia', B, ref)
CL = {'sin': B.clim[B.hv], 'con': B.clim_g[B.hv], 'cruz': B.clim_g[B.hv]}
from common import hour, climatology
htr = hour(d['ttr'])
def clim_rec(trn_mask, dias=30):
    t = d['ttr'][trn_mask]; ult = sorted(set(k[:8] for k in t))[-dias:]
    s = trn_mask & np.isin(np.array([k[:8] for k in d['ttr']]), ult)
    return climatology(d['Ytr'][s], d['ttr'][s])[B.hv]
CLR = {'sin': clim_rec(B.trn), 'con': clim_rec(B.trn_g)}; CLR['cruz'] = CLR['con']


def media_bloque(a, mask):
    """m: media de a en las horas de mask, por hora UTC y píxel; repartida a esas horas."""
    m = np.zeros_like(a)
    for h in range(0, 24, 3):
        s = mask & (B.hv == h); m[s] = a[s].mean(0)
    return m


def am(k, P, cl=CL):
    a = P - cl[k]; m = np.zeros_like(a)
    for blk in (B.A, ~B.A): m += media_bloque(a, blk)   # cada bloque usa solo su propia media (sin etiquetas)
    return a, m

out = {}
out['G'] = corrige(B, ref, lambda k, P, f: [[am(k, P)[0][..., v]] for v in range(4)], 'G  escala global')
def fM(k, P, f):
    a, m = am(k, P); return [[m[..., v]] for v in range(4)]
out['M'] = corrige(B, ref, fM, 'M  P14 (media del periodo)')
def fMR(k, P, f):
    a, m = am(k, P); return [[m[..., v], (a - m)[..., v]] for v in range(4)]
out['MR'] = corrige(B, ref, fMR, 'MR media + variación')
def fMh(k, P, f):
    a, m = am(k, P); cols = []
    for v in range(4):
        cols.append([np.where((B.hv == h)[:, None, None], m[..., v], 0) for h in range(0, 24, 3)])
    return cols
out['Mh'] = corrige(B, ref, fMh, 'Mh P14 por hora', quiet=False)
def fMrec(k, P, f):
    a, m = am(k, P, CLR); return [[m[..., v]] for v in range(4)]
out['Mrec'] = corrige(B, ref, fMrec, 'Mrec P14 con clim de 30 d recientes')
def fMRrec(k, P, f):
    a, m = am(k, P, CLR); return [[m[..., v], (a - m)[..., v]] for v in range(4)]
out['MRrec'] = corrige(B, ref, fMRrec, 'MRrec media(rec) + variación')

print('\n# P14 fijo (sin ajuste), como los envíos: RH sube (1 − a)·|m|')
for aRH in (0.9, 0.8, 0.7):
    res = {}
    for k in ('sin', 'con', 'cruz'):
        a, m = am(k, ref[k]); Q = ref[k].copy(); Q[..., 0] += (aRH - 1) * m[..., 0]; res[k] = Q
    linea(f'P14 a_RH={aRH}', B, res, ref)
    print('      cambio medio de RH (sin, con):', round(float((res['sin'] - ref['sin'])[..., 0].mean()), 2),
          round(float((res['con'] - ref['con'])[..., 0].mean()), 2), '| aporte por var (con):', por_var(B, res['con'], ref['con']))

print('\n# Aporte por variable (sin | con) de las variantes ajustadas')
for n, r in out.items():
    print(f'{n:6s} sin {por_var(B, r["sin"], ref["sin"])}  con {por_var(B, r["con"], ref["con"])}')
print('\nanomalía media predicha vs real (RH, T) por bloque:')
for k, X in (('sin', ref['sin']), ('con', ref['con'])):
    for nb, blk in (('b1', B.A), ('b2', ~B.A)):
        p = (X[blk] - CL[k][blk]).mean((0, 1, 2)); y = (B.Y[blk] - CL[k][blk]).mean((0, 1, 2))
        print(f'  {k} {nb}: pred RH {p[0]:+.2f} T {p[1]:+.3f} | real RH {y[0]:+.2f} T {y[1]:+.3f}')
