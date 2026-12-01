"""G2: ¿cuántas PCs del WRF hacen falta? Techo de cualquier modelo que prediga k componentes principales:
proyecta el WRF verdadero de val (anomalía/asd) sobre las k PCs de trn y mide el score de esa reconstrucción."""
import numpy as np
from common import load, Scorer, split, hour, climatology
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); h = hour(d['ttr'])
clim = climatology(d['Ytr'][trn], d['ttr'][trn]).astype(np.float64); asd = (d['Ytr'][trn] - clim[h[trn]]).std((0, 1, 2))
A = ((d['Ytr'] - clim[h]) / asd).reshape(len(h), -1)
U = np.linalg.svd(A[trn] - A[trn].mean(0), full_matrices=False)[2]
for k in (8, 16, 32, 64, 128, 256, 512):
    R = A[trn].mean(0) + (A[ev] - A[trn].mean(0)) @ U[:k].T @ U[:k]
    print(f'k={k:4d}: score de la reconstrucción perfecta {sc(clim[h[ev]] + R.reshape(-1, 70, 35, 4) * asd)["score"]:.4f}')
