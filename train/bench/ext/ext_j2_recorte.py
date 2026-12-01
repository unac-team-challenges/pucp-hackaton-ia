"""Revisión J2: recorte de RH al rango de train por píxel, por lado, y por semana del test."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, hour, OUT
d = load(); tte = d['tte']; m3 = hour(tte) % 3 == 0
lo, hi = d['Ytr'].min(0)[..., 0], d['Ytr'].max(0)[..., 0]
wk = ((pd.to_datetime(tte, format='%Y%m%d%H') - pd.Timestamp('2024-07-02')).days // 7).values[m3]
print('píxeles con máx de RH en train < 100:', (hi < 99.9).mean().round(3), '| mín > 0:', (lo > 0.1).mean().round(3))
for n in ['p0_r12', 'p0_r12_p14', 'p0_r12_j2', 'p0_r12_j2_p14']:
    P = np.clip(np.load(f'{OUT}/{n}.npz')['test'][m3][..., 0], 0, 100)
    ab, be = P > hi, P < lo
    print(f'{n:15s} sobre máx {ab.mean():.4f} (exceso medio {(P - hi)[ab].mean() if ab.any() else 0:.2f}) | bajo mín {be.mean():.4f} '
          f'(defecto medio {(lo - P)[be].mean() if be.any() else 0:.2f}) | media RH {P.mean():.2f} | sobre máx por semana', [round(float(ab[wk == w].mean()), 4) for w in np.unique(wk)])
