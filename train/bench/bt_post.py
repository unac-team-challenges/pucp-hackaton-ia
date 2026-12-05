"""Backtest de ajustes finales sobre la v15 (sin reentrenar): forma del jurado, miembros climatología/GFS, factores P14,
suavizado espacial. Diferencias contra la v15 en los 4 exámenes de bt.sh. Uso: python bt_post.py"""
import numpy as np
from scipy.ndimage import gaussian_filter
from bt_eval import EX, V15, miembro, mezcla, p14, score, d, t, h, climatology
from common import interp

def suave(P, sig, vars_):
    Q = P.copy()
    for v in vars_: Q[..., v] = gaussian_filter(P[..., v], (0, sig, sig), mode='nearest')
    return Q

R = {}
for k, (vs, ve, te) in EX.items():
    D = f'out_bt/{k}'; g = '_g' + te[4:8]
    ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    Y, hv = d['Ytr'][ev].astype(np.float32), h[ev]
    dia = np.array([x[:8] for x in t[ev]]); bl = np.isin(dia, sorted(set(dia))[:7])
    V = np.stack([miembro(D, n, g, ev, cl, asd) for n in V15])
    C, G = cl[hv][None], interp(d['Xtr'][ev], d).astype(np.float32)[None]
    P0 = mezcla(V, Y, hv, bl); ref = score(p14(P0, cl[hv], hv, bl), Y)
    pr = {'jurado shrink 0': mezcla(V, Y, hv, bl, 0.0), 'jurado shrink 0.6': mezcla(V, Y, hv, bl, 0.6),
          'jurado pesos iguales': mezcla(V, Y, hv, bl, 1.0), 'jurado sin hora': mezcla(V, Y, hv, bl, por_hora=False),
          '+ miembro climatología': mezcla(np.concatenate([V, C]), Y, hv, bl),
          '+ miembro GFS bilineal': mezcla(np.concatenate([V, G]), Y, hv, bl)}
    out = {n: score(p14(P, cl[hv], hv, bl), Y) for n, P in pr.items()}
    for a, n in (([0.8, 1.1, 1, 1], 'P14 RH0.8 T1.1'), ([0.9, 1.15, 0.9, 0.9], 'P14 + viento x0.9'),
                 ([0.9, 1.15, 1.1, 1.1], 'P14 + viento x1.1'), ([1, 1, 1, 1], 'sin P14')):
        out[n] = score(p14(P0, cl[hv], hv, bl, a), Y)
    Q = p14(P0, cl[hv], hv, bl)
    for sig in (1, 2):
        out[f'suavizar viento σ{sig}'] = score(suave(Q, sig, (2, 3)), Y)
        out[f'suavizar todo σ{sig}'] = score(suave(Q, sig, (0, 1, 2, 3)), Y)
    for n, x in out.items(): R.setdefault(n, {})[k] = x - ref
    print(f'examen {k}: v15 {ref:.4f}', flush=True)
print(f"\n{'ajuste (diferencia contra v15)':30s}  ex.1     ex.2     ex.3     ex.4     prom.   gana en")
for n, r in R.items():
    x = [r[k] for k in sorted(r)]
    print(f'{n:30s}' + ''.join(f' {v:+.4f}' for v in x) + f'  {np.mean(x):+.4f}   {sum(v > 0 for v in x)}/4')
