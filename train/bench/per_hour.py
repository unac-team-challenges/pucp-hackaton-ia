"""Score por hora UTC (00..21) en val 3h. uso: python per_hour.py NOMBRE [NOMBRE...]"""
import sys
import numpy as np
from common import load, Scorer, hour, rmse, C_TEST, OUT

d = load(); sc = Scorer(d)
h = hour(d['ttr'][sc.ev])
for name in sys.argv[1:]:
    P = np.load(f'{OUT}/{name}.npz')['val']
    print(f'## {name}  (score con c_test; ratio RH,T,U,V)')
    for k in range(0, 24, 3):
        m = h == k
        r = rmse(P[m], sc.y[m]) / C_TEST
        rc = rmse(sc.clim[h[m]], sc.y[m]) / C_TEST
        print(f'{k:02d} UTC n={m.sum():2d} score={1 - r.mean():.3f} ratio={r.round(3).tolist()} clim_score={1 - rc.mean():.3f}')
