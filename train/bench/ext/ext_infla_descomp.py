"""ext P14c. ¿La ganancia de inflar la anomalía viene del nivel medio del periodo o de la variación?
anom = m + r, m = media de la anomalía PREDICHA en el periodo de aplicación por píxel·hora (realizable en el test: sale de
la propia predicción del test), r = resto. Variantes: escalar solo r, solo m, ambos. Y m del dominio (escalar)."""
import numpy as np
from common import load, split, hour, climatology, C_TEST
d = load(); trn, val, ev = split(d['ttr']); h = hour(d['ttr']); hv = h[ev]; Y = d['Ytr'][ev].astype(np.float64)
cl = climatology(d['Ytr'][trn], d['ttr'][trn]).astype(np.float64)[hv]; P = np.load('out/ext_r10cv.npz')['val'].astype(np.float64)
dd = np.array([k[:8] for k in d['ttr'][ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
A = np.round(np.arange(0.5, 2.01, 0.05), 2)
def mean_ph(X, m):   # media por hora (y píxel) dentro del conjunto m
    M = np.zeros_like(X)
    for k in range(0, 24, 3): M[m & (hv == k)] = X[m & (hv == k)].mean(0)
    return M
X = P - cl
for nivel in ('píxel·hora', 'dominio·hora'):
    m = np.zeros_like(X)
    for s in (H1, ~H1):
        M = mean_ph(X, s); m[s] = M[s] if nivel == 'píxel·hora' else M[s].mean((1, 2), keepdims=True)
    r = X - m
    for modo in ('solo resto', 'solo media', 'ambos (=total)'):
        Q = P.copy(); el = []
        for fit, app in [(H1, ~H1), (~H1, H1)]:
            for v in range(4):
                mk = lambda a, s: cl[s][..., v] + (a if modo != 'solo resto' else 1) * m[s][..., v] + (a if modo != 'solo media' else 1) * r[s][..., v]
                a = min(A, key=lambda a: ((mk(a, fit) - Y[fit][..., v]) ** 2).mean()); Q[app, ..., v] = mk(a, app); el.append(float(a))
        print(f'{nivel:12s} {modo:15s} {S(Q):.4f} ({S(Q) - S(P):+.4f}) a={el}')
print('anomalía media predicha (dominio) por var:', np.round(X.mean((0, 1, 2)), 3), '| anomalía real:', np.round((Y - cl).mean((0, 1, 2)), 3))
