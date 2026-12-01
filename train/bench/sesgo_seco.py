"""¿Qué miembros se sesgan cuando el aire está seco? (el test es más seco que val: c de RH 1.51x).

En val (16-30 jun, 3-horaria), sesgo medio del dominio (pred - WRF) de RH, T, U, V por tercil de la anomalía de RH del
GFS (media del dominio, frente a la climatología horaria del GFS en trn). Si un miembro tiene sesgo positivo de RH en
el tercil seco, en el test (más seco) tenderá a quedar húmedo. Complementa deriva_test.py (desacuerdo en el test).
Uso: python sesgo_seco.py m1 m2 ...
"""
import sys
import numpy as np
from common import load, Scorer, split, hour, climatology, OUT

d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr = hour(d['ttr'])
cl = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - cl[htr[trn]]).std((0, 1, 2))
Xc = np.stack([d['Xtr'][trn & (htr == k)].mean(0) for k in range(24)])
g = (d['Xtr'][ev] - Xc[htr[ev]])[..., 0].mean((1, 2))                 # anomalía de RH del GFS, media del dominio
gte = (d['Xte'] - Xc[hour(d['tte'])])[..., 0].mean((1, 2))
q = np.quantile(g, [1 / 3, 2 / 3]); bins = np.digitize(g, q)
print(f'anomalía RH del GFS: val terciles < {q[0]:.1f} | {q[0]:.1f}..{q[1]:.1f} | > {q[1]:.1f};  test media {gte.mean():.1f} '
      f'(fracción del test bajo el tercil seco de val: {(gte < q[0]).mean():.2f})')


def val_of(n):
    if n.startswith('mos_h'):
        return cl[htr[ev]] + np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd
    return np.load(f'{OUT}/{n}.npz')['val']


print(f'{"miembro":22s} {"seco (RH,T,U,V)":28s} {"medio":28s} {"húmedo":28s} pendiente RH (sesgo vs anomalía GFS)')
for n in sys.argv[1:]:
    b = (val_of(n) - sc.y).mean((1, 2))                                 # (horas, 4)
    cols = [' '.join(f'{v:+.2f}' for v in b[bins == k].mean(0)).ljust(28) for k in range(3)]
    slope = np.polyfit(g, b[:, 0], 1)[0]
    print(f'{n:22s} ' + ' '.join(cols) + f' {slope:+.3f}')
