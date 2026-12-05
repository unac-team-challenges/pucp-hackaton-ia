"""¿El jurado aprende mejor con más semanas? Simula honestamente cómo se usa en el envío: pesos ajustados en unos
exámenes y aplicados a OTRO examen que no vio (como pesos de 16-30 jun aplicados al test de julio).
  anterior: pesos del examen k-1 -> examen k               (lo que se hace hoy: 2 semanas, las más recientes)
  previos : pesos de los exámenes 1..k-1 juntos -> examen k (más semanas, solo pasado)
  otros 3 : pesos de los otros 3 exámenes -> examen k       (8 semanas menos la evaluada)
Miembros de la v16 (sin ext_eof_ncl10, como bt_eval.py). Uso: python bt_jurado.py"""
import numpy as np
from scipy.optimize import nnls
from bt_eval import EX, V16, miembro, p14, score, d, t, h, climatology

E = {}
for k, (vs, ve, te) in EX.items():
    D = f'out_bt/{k}'; g = '_g' + te[4:8]
    ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    dia = np.array([x[:8] for x in t[ev]])
    E[k] = dict(V=np.stack([miembro(D, n, g, ev, cl, asd) for n in V16]), Y=d['Ytr'][ev].astype(np.float32),
                hv=h[ev], cl=cl[h[ev]], bl=np.isin(dia, sorted(set(dia))[:7]))
M = len(V16)


def pesos(ks, shrink):
    W = {}
    for v in range(4):
        for hh in range(0, 24, 3):
            A = np.concatenate([E[k]['V'][..., v][:, E[k]['hv'] == hh].reshape(M, -1).T for k in ks])
            y = np.concatenate([E[k]['Y'][..., v][E[k]['hv'] == hh].reshape(-1) for k in ks])
            w, _ = nnls(A.astype(np.float64), y.astype(np.float64))
            W[v, hh] = (1 - shrink) * (w / w.sum() if w.sum() > 0 else np.ones(M) / M) + shrink / M
    return W


def aplica(W, k):
    e = E[k]; P = np.zeros_like(e['Y'])
    for (v, hh), w in W.items():
        s = e['hv'] == hh; P[s, ..., v] = np.tensordot(w, e['V'][..., v][:, s], 1)
    return score(p14(P, e['cl'], e['hv'], e['bl']), e['Y'])


for sh in (0.3, 0.1, 0.5):
    print(f'\nshrink {sh}:  examen      2        3        4      prom 2-4 |    1   (otros 3)')
    r = {'anterior (hoy)': [aplica(pesos([k - 1], sh), k) for k in (2, 3, 4)],
         'previos juntos': [aplica(pesos(list(range(1, k)), sh), k) for k in (2, 3, 4)],
         'otros 3': [aplica(pesos([j for j in EX if j != k], sh), k) for k in (2, 3, 4)]}
    o1 = aplica(pesos([2, 3, 4], sh), 1)
    for n, x in r.items():
        print(f'  {n:16s}       ' + '  '.join(f'{v:.4f}' for v in x) + f'   {np.mean(x):.4f}' + (f'   | {o1:.4f}' if n == 'otros 3' else ''))
