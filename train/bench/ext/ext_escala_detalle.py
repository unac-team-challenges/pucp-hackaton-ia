"""ext P14. ¿La mezcla tiene el detalle fino en la amplitud óptima? pred = gran escala (gauss σ) + detalle;
pred' = gran + a·detalle (a<1 suaviza, a>1 realza), a por variable y hora elegido en una mitad (bloques), aplicado
en la otra. También: escalar el detalle de la ANOMALÍA (pred − clim) para no tocar la orografía fija."""
import numpy as np
from scipy.ndimage import gaussian_filter
from common import load, split, hour, climatology, C_TEST
d = load(); trn, val, ev = split(d['ttr']); h = hour(d['ttr']); hv = h[ev]; Y = d['Ytr'][ev].astype(np.float64)
cl = climatology(d['Ytr'][trn], d['ttr'][trn]).astype(np.float64)[hv]
P = np.load('out/ext_r10cv.npz')['val'].astype(np.float64); dd = np.array([k[:8] for k in d['ttr'][ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
A = [0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4]
print('base', round(S(P), 4))
for anom in (False, True):
    for sg in (1.5, 3, 6):
        X = P - cl if anom else P; G = gaussian_filter(X, (0, sg, sg, 0), mode='nearest'); Dt = X - G
        Q = P.copy(); el = []
        for fit, app in [(H1, ~H1), (~H1, H1)]:
            for v in range(4):
                for k in range(0, 24, 3):
                    f, ap = fit & (hv == k), app & (hv == k)
                    base = (cl if anom else 0) + G
                    a = min(A, key=lambda a: (((base[f][..., v] if anom else G[f][..., v]) + a * Dt[f][..., v] - Y[f][..., v]) ** 2).mean())
                    Q[ap, ..., v] = (base[ap][..., v] if anom else G[ap][..., v]) + a * Dt[ap][..., v]; el.append(a)
        print(f'{"anomalía" if anom else "campo"} σ={sg}: {S(Q):.4f} ({S(Q) - S(P):+.4f}) | a medio por var', np.round(np.array(el).reshape(2, 4, 8).mean((0, 2)), 2))
