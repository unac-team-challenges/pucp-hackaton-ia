"""¿Qué miembros entran con el jurado de 8 semanas? Para cada variante: pesos de los otros 3 exámenes -> examen k
(como la v17 en el test), en los 4 exámenes. Diferencia contra la v16. Uso: python bt_miembros.py extra1 [extra2 ...]"""
import sys, numpy as np
from scipy.optimize import nnls
from bt_eval import EX, V16, miembro, p14, score, d, t, h, climatology

EXTRAS = sys.argv[1:]
C, E = {}, {}
for k, (vs, ve, te) in EX.items():
    D = f'out_bt/{k}'; g = '_g' + te[4:8]
    ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    dia = np.array([x[:8] for x in t[ev]])
    C[k] = {n: miembro(D, n, g, ev, cl, asd) for n in V16 + EXTRAS}
    E[k] = dict(Y=d['Ytr'][ev].astype(np.float32), hv=h[ev], cl=cl[h[ev]], bl=np.isin(dia, sorted(set(dia))[:7]))


def loeo(mem):
    out = []
    for k in EX:
        W = {}
        for v in range(4):
            for hh in range(0, 24, 3):
                A = np.concatenate([np.stack([C[j][n][..., v][E[j]['hv'] == hh].reshape(-1) for n in mem], 1) for j in EX if j != k])
                y = np.concatenate([E[j]['Y'][..., v][E[j]['hv'] == hh].reshape(-1) for j in EX if j != k])
                w, _ = nnls(A.astype(np.float64), y.astype(np.float64)); M = len(mem)
                W[v, hh] = 0.7 * (w / w.sum() if w.sum() > 0 else np.ones(M) / M) + 0.3 / M
        e = E[k]; P = np.zeros_like(e['Y'])
        for (v, hh), w in W.items():
            s = e['hv'] == hh; P[s, ..., v] = np.tensordot(w, np.stack([C[k][n][..., v][s] for n in mem]), 1)
        out.append(score(p14(P, e['cl'], e['hv'], e['bl']), e['Y']))
    return np.array(out)


ref = loeo(V16); print(f"{'v16 (jurado 6 semanas)':34s}" + ' '.join(f'{x:.4f}' for x in ref) + f'  prom {ref.mean():.4f}')
for var in [[x] for x in EXTRAS] + ([EXTRAS] if len(EXTRAS) > 1 else []):
    r = loeo(V16 + var) - ref
    print(f"{'+ ' + ' + '.join(var):34s}" + ' '.join(f'{x:+.4f}' for x in r) + f'  prom {r.mean():+.4f}  gana {(r > 0).sum()}/4')
