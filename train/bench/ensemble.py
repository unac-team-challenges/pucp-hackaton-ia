"""Ensembles sobre predicciones guardadas en out/<name>.npz.

uso: python ensemble.py mean NOMBRE A B C          -> promedio simple (p.ej. semillas)
     python ensemble.py blend NOMBRE A B           -> w_v*A + (1-w_v)*B, w por variable ajustado en val
El blend se reporta ajustado en todo val (optimista) y con validación cruzada 2 mitades de val (honesto).
"""
import sys, json
import numpy as np
from common import load, Scorer, fmt, save_preds, rmse, OUT

mode, name, *srcs = sys.argv[1:]
d = load(); sc = Scorer(d)
P = [np.load(f'{OUT}/{s}.npz') for s in srcs]
W = np.linspace(0, 1, 21)


def fit_w(A, B, y):
    return np.array([W[np.argmin([rmse(w * A[..., v:v+1] + (1 - w) * B[..., v:v+1], y[..., v:v+1])[0] for w in W])]
                     for v in range(4)])


def fit_wh(A, B, y, hh):
    """Pesos por variable y por hora UTC (8 grupos x 4 vars)."""
    return {k: fit_w(A[hh == k], B[hh == k], y[hh == k]) for k in np.unique(hh)}


def apply_wh(wh, A, B, hh):
    out = np.empty_like(A)
    for k, w in wh.items():
        m = hh == k; out[m] = w * A[m] + (1 - w) * B[m]
    return out


if mode == 'blendh':  # shortcut: sin predicción de test (solo diagnóstico en val); si gana, se agrega
    from common import hour
    hh = hour(d['ttr'][sc.ev]); A, B = P[0]['val'], P[1]['val']
    val = apply_wh(fit_wh(A, B, sc.y, hh), A, B, hh); s = sc(val)
    # CV por días alternos: las dos mitades cubren todas las horas
    dd = np.array([int(k[6:8]) for k in d['ttr'][sc.ev]]) % 2 == 0
    cv = np.empty_like(A)
    for fit, app in ((dd, ~dd), (~dd, dd)):
        cv[app] = apply_wh(fit_wh(A[fit], B[fit], sc.y[fit], hh[fit]), A[app], B[app], hh[app])
    scv = sc(cv)
    cvv = np.empty_like(A)  # mismo corte, pesos solo por variable, para comparar justo
    for fit, app in ((dd, ~dd), (~dd, dd)):
        w = fit_w(A[fit], B[fit], sc.y[fit]); cvv[app] = w * A[app] + (1 - w) * B[app]
    print(f'{srcs}: CV días alternos  por_hora+var={scv["score"]:.4f}  solo_var={sc(cvv)["score"]:.4f}  (todo val por_hora {s["score"]:.4f})')
    sys.exit()

if mode == 'mean':
    val = np.mean([p['val'] for p in P], 0); test = np.mean([p['test'] for p in P], 0)
    s = sc(val); extra = {}
else:
    A, B = P[0]['val'], P[1]['val']
    w = fit_w(A, B, sc.y)
    val = w * A + (1 - w) * B; test = w * P[0]['test'] + (1 - w) * P[1]['test']
    s = sc(val)
    h = len(A) // 2  # val está en orden temporal: 16-23 jun vs 23-30 jun
    cv = np.empty_like(A)
    for fit, app in ((slice(0, h), slice(h, None)), (slice(h, None), slice(0, h))):
        wf = fit_w(A[fit], B[fit], sc.y[fit]); cv[app] = wf * A[app] + (1 - wf) * B[app]
    scv = sc(cv)
    extra = dict(weights=w.tolist(), cv_score=scv['score'], cv_score_split=scv['score_split'])
    print('pesos por variable (RH,T,U,V) para', srcs[0], ':', w, '| CV 2 mitades:', fmt('cv', scv))
save_preds(name, val, test)
with open(f'{OUT}/results.jsonl', 'a') as f:
    f.write(json.dumps(dict(name=name, args=dict(mode=mode, srcs=srcs), params=None, **s, **extra)) + '\n')
print(fmt(name, s))
