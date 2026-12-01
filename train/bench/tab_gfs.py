"""tab_gfs_{tr,te}.npy (n,4,70,35): GFS interpolado bilineal a la grilla WRF, como anomalía / anom_sd (mismas
referencias que tab_mos en tablas.py). Para `train_nn.py --base gfs` (idea 1 del agente A5)."""
import numpy as np
from common import load, split, hour, interp, climatology, OUT
d = load(); trn, val, ev = split(d['ttr']); ttr, tte = d['ttr'], d['tte']
clim = climatology(d['Ytr'][trn], ttr[trn]).astype(np.float64); asd = (d['Ytr'][trn].astype(np.float64) - clim[hour(ttr[trn])]).std((0, 1, 2))
for X, t, s in [(d['Xtr'], ttr, 'tr'), (d['Xte'], tte, 'te')]:
    A = ((interp(X, d).astype(np.float64) - clim[hour(t)]) / asd).transpose(0, 3, 1, 2)
    np.save(f'{OUT}/tab_gfs_{s}.npy', A.astype(np.float16)); print(s, A.shape, np.abs(A).mean().round(3))
