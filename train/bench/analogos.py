"""Análogos / kernel ridge por hora UTC (idea medida por Softflyer: +0.027 en el LB como miembro diverso, `agentes/A1`).

Para cada hora k: kernel ridge RBF entre campos GFS completos (anomalía por hora, t, t-3, t-6; 17x13x4x3) y el campo
WRF completo en anomalía/asd. Entrena con horas de trn en k-w..k+w (w = vecindad de horas). Hiperparámetros
(gamma relativo, lambda, w) elegidos SOLO con un hold interno de trn (1..15-jun); luego se reajusta con todo trn.
Salida: out/analog.npz (val 3h + test) y mezcla con una base guardada, peso por variable con CV por días alternos.
Uso: python analogos.py [base=blend_ens3_unetnd]
"""
import os, sys, itertools
import numpy as np, pandas as pd
from common import INNER_START, TRN_END, load, Scorer, split, hour, climatology, save_preds, OUT, C_TEST

base = sys.argv[1] if len(sys.argv) > 1 else 'blend_ens3_unetnd'
LAGS = [int(x) for x in os.environ.get('LAGS', '3,6').split(',') if x]
NAME = os.environ.get('NAME', 'analog')
# TODO=1 (P0): val sigue con el ajuste en trn (honesto); el test se predice con todo el train (hasta 30-jun). Sufijo _todo.
TODO = os.environ.get('TODO') == '1'
TAU = float(os.environ.get('TAU', 0))   # TAU>0: kernel ridge ponderado exp(-edad/TAU), edad = días hasta la última fila de ajuste
if TAU: NAME += f'_t{int(TAU)}'
if TODO: NAME += '_todo'
if TRN_END: NAME += '_g' + TRN_END[4:8]   # no pisar los miembros reales
assert not (TODO and os.environ.get('RESMOS') == '1'), 'RESMOS con TODO no implementado (miembro marginal)'
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr'])
ttr, tte = d['ttr'], d['tte']; htr, hte = hour(ttr), hour(tte)
clim = climatology(d['Ytr'][trn], ttr[trn]).astype(np.float64)
asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'] - clim[htr]) / asd).reshape(len(ttr), -1)            # (n, 9800)
# RESMOS=1: el kernel aprende el residuo sobre el MOS por hora (fuera de pliegue en trn) y luego se le suma el MOS
RESMOS = os.environ.get('RESMOS') == '1'
BTR = np.load(f'{OUT}/tab_mos_tr.npy').astype(np.float64).transpose(0, 2, 3, 1).reshape(len(ttr), -1) if RESMOS else np.zeros((len(ttr), 1))
BTE = np.load(f'{OUT}/tab_mos_te.npy').astype(np.float64).transpose(0, 2, 3, 1).reshape(len(tte), -1) if RESMOS else np.zeros((len(tte), 1))
Ya = Ya - BTR
Xc = np.stack([d['Xtr'][trn][htr[trn] == k].mean(0) for k in range(24)])
xs = (d['Xtr'][trn] - Xc[htr[trn]]).std((0, 1, 2))


DIA = os.environ.get('DIA') == '1'   # análogos del día: + GFS de las 00..21 UTC del día de la corrida (en vez de LAGS)
KVARS = [int(x) for x in os.environ.get('KVARS', '0,1,2,3').split(',')]   # canales GFS en la distancia (2,3 = solo viento)


def feats(X, t):
    A = ((X - Xc[hour(t)]) / xs)[..., KVARS]; ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(t)}
    out = [A] + ([A[np.array([pos.get(x[:8] + f'{3 * j:02d}', i) for i, x in enumerate(t)])] for j in range(8)] if DIA else [])
    for lag in ([] if DIA else LAGS):
        j = np.array([pos.get(x, i) for i, x in enumerate((ts - pd.Timedelta(hours=lag)).strftime('%Y%m%d%H'))])
        out.append(A[j])
    return np.concatenate([o.reshape(len(t), -1) for o in out], 1)


Ftr, Fte = feats(d['Xtr'], ttr), feats(d['Xte'], tte)


def kr_fit_pred(itr, F_pred, g, lam):
    Xa = Ftr[itr]; d2 = lambda A, B: (A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A @ B.T
    D = d2(Xa, Xa); s = np.median(D[D > 0]); K = np.exp(-g * D / s)
    ts = pd.to_datetime(ttr[itr], format='%Y%m%d%H'); wr = np.exp(-np.asarray((ts.max() - ts).days, float) / TAU) if TAU else np.ones(len(itr))
    alpha = np.linalg.solve(K + lam * np.diag(1 / wr), Ya[itr])
    return np.exp(-g * d2(F_pred, Xa) / s) @ alpha


def near(hh, k, w):
    return np.min([(hh - k) % 24, (k - hh) % 24], 0) <= w


inner_tr = trn & (ttr < INNER_START); inner_va = trn & ~inner_tr & (htr % 3 == 0)
score = lambda P, Y: 1 - (np.sqrt(((P - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
res = {}
for g, lam, w in (itertools.product([0.03, 0.1], [0.03, 0.1, 0.3], [8, 12]) if not os.environ.get('GRID1') else [(0.1, 0.1, 12), (0.1, 0.3, 12), (0.03, 0.1, 12)]):
    P = np.zeros((inner_va.sum(), 9800)); hv = htr[inner_va]
    for k in range(0, 24, 3):
        itr_ = np.where(inner_tr & near(htr, k, w))[0]
        P[hv == k] = kr_fit_pred(itr_, Ftr[inner_va][hv == k], g, lam)
    Pf = clim[hv] + (P + BTR[inner_va]).reshape(-1, 70, 35, 4) * asd
    res[(g, lam, w)] = score(Pf, d['Ytr'][inner_va])
best = max(res, key=lambda k: res[k])
print('hold interno (1-15 jun):', ' '.join(f'{k}:{v:.4f}' for k, v in sorted(res.items(), key=lambda x: -x[1])[:6]))
g, lam, w = best


def predict(F_pred, hp, base, fit=trn):
    P = np.zeros((len(F_pred), 9800))
    for k in range(24):
        m = hp == k
        if m.any(): P[m] = kr_fit_pred(np.where(fit & near(htr, k, w))[0], F_pred[m], g, lam)
    return clim[hp] + (P + base).reshape(-1, 70, 35, 4) * asd


Pv, Pt = predict(Ftr[ev], htr[ev], BTR[ev]), predict(Fte, hte, BTE, np.ones(len(ttr), bool) if TODO else trn)
save_preds(NAME, Pv, Pt)
s = sc(Pv); print(f'analog solo (g={g}, lam={lam}, w={w}): score {s["score"]:.4f} ratio {s["ratio"]}')
hv = htr[ev]; print('por hora:', ' '.join(f'{k:02d}:{score(Pv[hv == k], sc.y[hv == k]):.3f}' for k in range(0, 24, 3)))

# mezcla con la base: peso por variable, CV por días alternos (elige en una mitad, evalúa en la otra)
B = np.load(f'{OUT}/{base}.npz')['val']; day = np.array([k[:8] for k in ttr[ev]]); ud = sorted(set(day))
half = np.isin(day, ud[::2]); ws = np.linspace(0, 1, 21)
def rm(P, Y, v): return np.sqrt(((P[..., v] - Y[..., v]) ** 2).mean())
P = np.zeros_like(B)
for fit, app in [(half, ~half), (~half, half)]:
    for v in range(4):
        wv = ws[np.argmin([rm((1 - x) * B[fit] + x * Pv[fit], sc.y[fit], v) for x in ws])]
        P[app, ..., v] = (1 - wv) * B[app, ..., v] + wv * Pv[app, ..., v]
wall = [ws[np.argmin([rm((1 - x) * B + x * Pv, sc.y, v) for x in ws])] for v in range(4)]
print(f'base {base}: {sc(B)["score"]:.4f} | base+analog CV honesta: {sc(P)["score"]:.4f} | pesos (todo val, referencia): {wall}')
