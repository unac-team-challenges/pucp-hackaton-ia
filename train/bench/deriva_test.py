"""Deriva de cada miembro en el test, semana a semana (idea de A3 C2, ampliada a todos los miembros).

Para cada miembro y cada semana del test (2-jul..4-ago, horas 3-horarias): media del dominio de RH, T, U, V menos la
mediana de los demás miembros. Si un miembro se separa del consenso cada vez más con las semanas, está extrapolando
(como `unet_s0` con el día del año: +2.2 de RH y -0.7 K en la última semana). Sin etiquetas del test: solo detecta
desacuerdo creciente, no cuál tiene razón. Marca con '!' |desvío| > 1.0 RH, 0.3 K, 0.2 m/s en alguna semana.
Uso: python deriva_test.py m1 m2 ...   (acepta nombres _todo)
"""
import sys
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT

d = load(); trn = split(d['ttr'])[0]; tte = d['tte']; hte = hour(tte); m3 = hte % 3 == 0
cl = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - cl[hour(d['ttr'][trn])]).std((0, 1, 2))


def test_of(n):
    if n.startswith('mos_h'):
        return cl[hte] + np.load(f'{OUT}/tab_mos{n[5:]}_te.npy').astype(np.float32).transpose(0, 2, 3, 1) * asd
    return np.load(f'{OUT}/{n}.npz')['test']


names = sys.argv[1:]
D = np.stack([test_of(n)[m3].mean((1, 2)) for n in names])          # (M, horas3, 4) media del dominio
assert not (np.abs(D).sum(-1) == 0).any(), 'algún miembro tiene horas 3-horarias en cero en el test'
wk = ((pd.to_datetime(tte[m3], format='%Y%m%d%H') - pd.Timestamp('2024-07-02')).days // 7).values
TH = np.array([1.0, 0.3, 0.2, 0.2])
print(f'{"miembro":24s} ' + ' '.join(f'sem{w}(RH,T,U,V)'.ljust(26) for w in np.unique(wk)))
for i, n in enumerate(names):
    med = np.median(np.delete(D, i, 0), 0); dev = D[i] - med
    cols = []
    for w in np.unique(wk):
        x = dev[wk == w].mean(0); cols.append((' '.join(f'{v:+.2f}' for v in x) + (' !' if (np.abs(x) > TH).any() else '')).ljust(26))
    print(f'{n:24s} ' + ' '.join(cols))
