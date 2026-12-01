"""ext/ext_f_eof.py — COPIA de micro_estad.py (1-dic 16:40, investigacion/30 §10) con --hp npx,npy,lam fijo (sin búsqueda
interna, para caber en 1 hilo). Solo --model eof.
Micro-pruebas de modelos estadísticos clásicos/modernos como miembros de la mezcla (CPU, 1-2 hilos, < 5 min).

  --model eof   Regresión en componentes principales (EOF/PCA): PCs del GFS (t y rezagos) -> PCs del WRF (anomalía),
                ridge entre ambos espacios. Es el downscaling estadístico clásico (reduced-rank / EOF regression).
  --model anen  Analog Ensemble (Delle Monache 2013): promedio ponderado de los K días análogos más parecidos.
  --model rff   Random Fourier Features + ridge: aproximación del kernel RBF que usa TODAS las horas a la vez
                (permite más muestras que el kernel ridge exacto).
Hiperparámetros elegidos SOLO en un hold interno de trn (1..15-jun); luego se reajusta con todo trn.
Guarda out/<model>.npz (val 3h + test) para `mezcla.py --delta`.
"""
import argparse, itertools, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from common import INNER_START, TRN_END, load, Scorer, split, hour, climatology, save_preds, C_TEST, OUT

p = argparse.ArgumentParser(); p.add_argument('--model', required=True, choices=['eof', 'anen', 'rff'])
p.add_argument('--lags', default='3,6'); p.add_argument('--hp', default='80,20,0.1'); p.add_argument('--name', default=''); a = p.parse_args()
LAGS = [int(x) for x in a.lags.split(',') if x]; NAME = a.name or a.model
import os
# TODO=1 (P0): val sigue con el ajuste en trn (honesto); el test se predice con todo el train (hasta 30-jun). Sufijo _todo.
TODO = os.environ.get('TODO') == '1'
if TODO: NAME += '_todo'
if TRN_END: NAME += '_g' + TRN_END[4:8]   # no pisar los miembros reales
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr'])
ttr, tte = d['ttr'], d['tte']; htr, hte = hour(ttr), hour(tte)
clim = climatology(d['Ytr'][trn], ttr[trn]).astype(np.float64)
asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
Ya = ((d['Ytr'] - clim[htr]) / asd).reshape(len(ttr), -1)
Xc = np.stack([d['Xtr'][trn][htr[trn] == k].mean(0) for k in range(24)])
xs = (d['Xtr'][trn] - Xc[htr[trn]]).std((0, 1, 2))


def feats(X, t):
    A = (X - Xc[hour(t)]) / xs; ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(t)}
    out = [A]
    for lag in LAGS:
        j = np.array([pos.get(x, i) for i, x in enumerate((ts - pd.Timedelta(hours=lag)).strftime('%Y%m%d%H'))])
        out.append(A[j])
    return np.concatenate([o.reshape(len(t), -1) for o in out], 1)


Ftr, Fte = feats(d['Xtr'], ttr), feats(d['Xte'], tte)
NCL = float(os.environ.get('NCL_LAMBDA', 0))   # §11 (b): objetivo (1+λ)·Y − λ·M, M = OOF honesto de la mezcla estadística
if NCL:
    _suf = '_g' + TRN_END[4:8] if TRN_END else ''
    M = np.load(f'{OUT}/ext_tab_stk{_suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1).reshape(len(ttr), -1)
    _e = lambda Z: 1 - (np.sqrt(((Z - Ya[ev]).reshape(-1, 70, 35, 4) ** 2 * asd ** 2).mean((0, 1, 2))) / C_TEST).mean()
    print(f'control: score de la base apilada M en val = {_e(M[ev]):.4f} (P17: ~0.466 sin hueco)', flush=True)
    Ya = Ya + NCL * (Ya - M)
BL = os.environ.get('BASE_LINC') == '1'   # §12 N4: eof sobre el residuo de la ridge de campo completo (tab_linc, fuera de pliegue en trn)
if BL:
    assert not TODO, 'BASE_LINC: solo normal y _g0601 (micro-prueba)'
    _s = '_g' + TRN_END[4:8] if TRN_END else ''
    Ltr = np.load(f'{OUT}/tab_linc{_s}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1).reshape(len(ttr), -1)
    Lte = np.load(f'{OUT}/tab_linc{_s}_te.npy').astype(np.float64).transpose(0, 2, 3, 1).reshape(len(tte), -1)
    Ya = Ya - Ltr
near = lambda hh, k, w: np.minimum((hh - k) % 24, (k - hh) % 24) <= w
cyc = lambda h: np.stack([np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)], 1)


def fit_pred(itr, Fp, hp, hpar):
    if a.model == 'eof':
        npx, npy, lam = hpar
        mx = Ftr[itr].mean(0); Ux = np.linalg.svd(Ftr[itr] - mx, full_matrices=False)[2][:npx]
        my = Ya[itr].mean(0); Uy = np.linalg.svd(Ya[itr] - my, full_matrices=False)[2][:npy]
        Zx, Zy = (Ftr[itr] - mx) @ Ux.T, (Ya[itr] - my) @ Uy.T
        B = np.linalg.solve(Zx.T @ Zx + lam * len(itr) * np.eye(npx), Zx.T @ Zy)
        return my + ((Fp - mx) @ Ux.T) @ B @ Uy
    if a.model == 'anen':
        K, tau = hpar
        D = ((Fp ** 2).sum(1)[:, None] + (Ftr[itr] ** 2).sum(1)[None] - 2 * Fp @ Ftr[itr].T) / Ftr.shape[1]
        idx = np.argsort(D, 1)[:, :K]; dk = np.take_along_axis(D, idx, 1)
        w = np.exp(-(dk - dk[:, :1]) / tau); w /= w.sum(1, keepdims=True)
        return np.einsum('nk,nkj->nj', w, Ya[itr][idx])
    if a.model == 'rff':
        nf, g, lam = hpar; rng = np.random.default_rng(0)
        Xf = np.concatenate([Ftr[itr], 3 * cyc(htr[itr])], 1); Xp = np.concatenate([Fp, 3 * cyc(hp)], 1)
        W = rng.normal(0, np.sqrt(2 * g / Xf.shape[1]), (Xf.shape[1], nf)); b = rng.uniform(0, 2 * np.pi, nf)
        phi = lambda X: np.sqrt(2 / nf) * np.cos(X @ W + b)
        Pf = phi(Xf); B = np.linalg.solve(Pf.T @ Pf + lam * np.eye(nf), Pf.T @ Ya[itr])
        return phi(Xp) @ B


GRID = {'eof': list(itertools.product([20, 40, 80], [20, 40, 80], [1e-3, 1e-2, 1e-1])),
        'anen': list(itertools.product([5, 10, 20, 40], [0.05, 0.2, 1.0])),
        'rff': list(itertools.product([2000, 4000], [0.3, 1.0], [1e-2, 1e-1, 1]))}[a.model]
W_HOURS = 3  # vecindad de horas para eof/anen (como el mejor de analogos.py)
score = lambda P, Y: 1 - (np.sqrt(((P - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()


def predict(mask_fit, Fp, hp, hpar):
    P = np.zeros((len(Fp), 9800))
    if a.model == 'rff':
        return fit_pred(np.where(mask_fit)[0], Fp, hp, hpar)
    for k in range(24):
        m = hp == k
        if m.any(): P[m] = fit_pred(np.where(mask_fit & near(htr, k, W_HOURS))[0], Fp[m], hp[m], hpar)
    return P


phys = lambda P, h: clim[h] + P.reshape(-1, 70, 35, 4) * asd
inner_tr = trn & (ttr < INNER_START); inner_va = trn & ~inner_tr & (htr % 3 == 0)
_h = a.hp.split(','); best = (int(_h[0]), int(_h[1]), float(_h[2]))   # fijo: sin hold interno
Pv = phys(predict(trn, Ftr[ev], htr[ev], best) + (Ltr[ev] if BL else 0), htr[ev]); Pt = phys(predict(np.ones(len(ttr), bool) if TODO else trn, Fte, hte, best) + (Lte if BL else 0), hte)
save_preds(NAME, Pv, Pt); s = sc(Pv); hv = htr[ev]
print(f'{NAME} {best}: score {s["score"]:.4f} ratio {s["ratio"]} | por hora ' + ' '.join(f'{score(Pv[hv == k], sc.y[hv == k]):.3f}' for k in range(0, 24, 3)))
if os.environ.get('SAVE_COLA') and TRN_END:   # §11: predicciones 3-horarias de TODAS las horas desde TRN_END (cola sin ver + val)
    j = np.where((ttr >= os.environ.get('COLA_DESDE', TRN_END)) & (htr % 3 == 0))[0]
    np.savez(f'{OUT}/{NAME}_cola.npz', t=ttr[j], P=phys(predict(trn, Ftr[j], htr[j], best), htr[j]).astype(np.float32))
    print('cola guardada:', len(j), 'horas desde', ttr[j][0])
