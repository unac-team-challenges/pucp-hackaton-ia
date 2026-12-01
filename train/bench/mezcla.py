"""Mezcla general de miembros guardados (out/<nombre>.npz) con pesos por hora UTC y variable.

Pesos = mínimos cuadrados no negativos normalizados a suma 1 (más un encogimiento hacia el promedio simple),
ajustados en la mitad de los días de val y aplicados a la otra mitad (CV honesta por días alternos, 2 direcciones).
Miembro especial 'mos_h': MOS por píxel y hora (de out/tab_mos_*.npy).
Uso: python mezcla.py [--shrink 0.3] [--save nombre] m1 m2 ...
Imprime: score de cada miembro, promedio simple, mezcla por var y mezcla por hora+var (CV), y bootstrap por días.
"""
import argparse
import numpy as np
from scipy.optimize import nnls
from common import load, Scorer, split, hour, climatology, save_preds, OUT, C_TEST

p = argparse.ArgumentParser(); p.add_argument('m', nargs='+'); p.add_argument('--shrink', type=float, default=0.3)
p.add_argument('--save', default=''); p.add_argument('--delta', action='store_true'); p.add_argument('--fwd', action='store_true'); p.add_argument('--cv', default='bloques', choices=['bloques', 'alternos'])
p.add_argument('--todo', action='store_true', help='P0, con --save: el test de cada miembro sale de su versión _todo (entrenada hasta 30-jun); val y pesos, de la honesta')
p.add_argument('--iw', type=float, default=0, help='I2: exponente de los pesos por parecido (0 = sin). Al ajustar los pesos, cada hora de val pesa (p/(1-p))^iw, con p = prob. de que su GFS sea del periodo al que se aplica la mezcla')
p.add_argument('--valfrom', default='', help="sufijo (p. ej. _g0601): los pesos se ajustan con la val de los miembros entrenados con hueco (simula el hueco del test); el test no cambia. Los mos_h* se leen de <n><sufijo>_npz.npz (maestro.py con TRN_END)")
p.add_argument('--vapor', action='store_true', help='K3: mezcla la presión de vapor RH·es(T) en vez de la RH y la reconvierte con la T de la mezcla')
a = p.parse_args()
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr, hte = hour(d['ttr']), hour(d['tte'])
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))


def member(n):
    if n.startswith('mos_h'):   # mos_h = tab_mos; mos_h_t60 = tab_mos_t60 (MOS ponderado por recencia)
        tr = np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)
        te = np.load(f'{OUT}/tab_mos{n[5:]}_te.npy').astype(np.float32).transpose(0, 2, 3, 1)
        return clim[htr[ev]] + tr[ev] * asd, clim[hte] + te * asd
    z = np.load(f'{OUT}/{n}.npz'); return z['val'], z['test']


def member_test_todo(n):
    import os
    if n.startswith('mos_h'):
        f = f'{OUT}/tab_mos{n[5:]}_todo_te.npy'
        return clim[hte] + np.load(f).astype(np.float32).transpose(0, 2, 3, 1) * asd if os.path.exists(f) else None
    f = f'{OUT}/{n}_todo.npz'
    return np.load(f)['test'] if os.path.exists(f) else None


V, T = zip(*[member(n) for n in a.m]); V, T = np.stack(V), np.stack(T)     # (M, n, 70, 35, 4)
if a.valfrom:
    def _vg(n):
        f = f'{OUT}/{n}{a.valfrom}' + ('_npz' if n.startswith('mos_h') else '') + '.npz'
        return np.load(f)['val']
    V = np.stack([_vg(n) for n in a.m])
    print(f'pesos ajustados con la val de los miembros {a.valfrom} (hueco simulado)')
if a.todo:
    falta = []
    for i, n in enumerate(a.m):
        t2 = member_test_todo(n)
        if t2 is None: falta.append(n)
        else: T[i] = t2
    print('P0 test con _todo:', [n for n in a.m if n not in falta], '| SIN _todo (test de trn):', falta)
Y = sc.y; YF = Y
ES = lambda Tk: 6.112 * np.exp(17.67 * (Tk - 273.15) / (Tk - 273.15 + 243.5))   # hPa, Bolton
if a.vapor:   # miembros y objetivo de ajuste en presión de vapor (canal 0)
    V[..., 0] *= ES(V[..., 1]); T[..., 0] *= np.where(T[..., 1] > 0, ES(T[..., 1]), 0); YF = Y.copy(); YF[..., 0] = Y[..., 0] * ES(Y[..., 1])


def back(P):
    if a.vapor:
        ok = P[..., 1] > 0; P[..., 0] = np.where(ok, np.clip(P[..., 0] / np.where(ok, ES(P[..., 1]), 1), 0, 100), 0)
    return P


hv = htr[ev]; day = np.array([k[:8] for k in d['ttr'][ev]]); ud = sorted(set(day)); M = len(a.m)
# bloques (por defecto, auditoría A3): 7 primeros días <-> 7 últimos; alternos: días pares <-> impares (infla ~+0.006)
half = np.isin(day, ud[:7]) if a.cv == 'bloques' else np.isin(day, ud[::2])


RW = np.ones(len(Y))   # peso de cada hora de val al ajustar (I2)
if a.iw:
    from sklearn.linear_model import LogisticRegression
    _Xc = np.stack([d['Xtr'][trn & (htr == k)].mean(0) for k in range(24)])
    _sd = (d['Xtr'][trn] - _Xc[htr[trn]]).std((0, 1, 2))
    _f = lambda X, h: np.concatenate([((X - _Xc[h]) / _sd).mean((1, 2)), ((X - _Xc[h]) / _sd).std((1, 2))], 1)
    FV, FT = _f(d['Xtr'][ev], hv), _f(d['Xte'], hte)


def set_rw(fit_mask, app_mask, to_test):
    """I2: pesos p/(1-p) de las horas de val en fit_mask según su parecido con el periodo destino (val[app] o test[app])."""
    global RW
    RW = np.ones(len(Y))
    if not a.iw: return
    Fo = FT[app_mask] if to_test else FV[app_mask]
    clf = LogisticRegression(C=0.1, max_iter=2000, class_weight='balanced').fit(np.r_[FV[fit_mask], Fo], np.r_[np.zeros(fit_mask.sum()), np.ones(len(Fo))])
    p_ = clf.predict_proba(FV)[:, 1]; RW = np.clip(p_ / (1 - p_), 0.1, 10) ** a.iw


def blend(by_hour, fit_mask, app_mask, P, Vf, Va, h_app, store=None):
    """Pesos ajustados con Vf (val) en fit_mask; aplicados a Va (val o test) en app_mask."""
    set_rw(fit_mask, app_mask, Va.shape[1] != len(Y))
    for v in range(4):
        for k in (range(0, 24, 3) if by_hour else [None]):
            f = fit_mask & ((hv == k) if k is not None else True)
            w = _w(Vf, f, v)
            ap = app_mask if k is None else app_mask & (h_app == k)
            P[ap, ..., v] = np.tensordot(w, Va[..., v][:, ap], 1)
            if store is not None: store[(k, v)] = w
    return P


def _w(Vf, f, v):
    M = len(Vf); A = Vf[..., v][:, f].reshape(M, -1).T.astype(np.float64); b = YF[f, ..., v].reshape(-1).astype(np.float64)
    if a.iw: r = np.repeat(np.sqrt(RW[f]), A.shape[0] // f.sum()); A, b = A * r[:, None], b * r
    w, _ = nnls(A, b); w = w / w.sum() if w.sum() > 0 else np.ones(M) / M
    return (1 - a.shrink) * w + a.shrink / M


def cv(Vs, by_hour=True):
    P = np.zeros_like(Y)
    for fit, app in [(half, ~half), (~half, half)]: blend(by_hour, fit, app, P, Vs, Vs, hv)
    return back(P)


err = lambda Q, i: 1 - (np.sqrt(((Q[i] - Y[i]) ** 2).mean((0, 1, 2))) / C_TEST).mean()


def boot(P, Q, n=1000):
    rng = np.random.default_rng(0); out = []
    for _ in range(n):
        i = np.concatenate([np.where(day == x)[0] for x in rng.choice(ud, len(ud))]); out.append(err(P, i) - err(Q, i))
    out = np.array(out); return f'{out.mean():+.4f}  IC90 [{np.quantile(out, .05):+.4f}, {np.quantile(out, .95):+.4f}]  P(mejor) {(out > 0).mean():.2f}'


if a.fwd:   # pesos ajustados en los 7 primeros días de val, aplicados a los 7 últimos (como el test: hacia adelante)
    first = np.isin(day, ud[:7]); last = ~first; em = lambda Q: 1 - (np.sqrt(((Q[last] - Y[last]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    for nom, bh in [('var', False), ('hora+var', True)]:
        P = np.zeros_like(Y); blend(bh, first, last, P, V, V, hv); back(P)
        print(f'ADELANTE pesos {nom:9s}: {em(P):.4f}')
    print(f'ADELANTE promedio simple: {em(V.mean(0)):.4f} | {a.m[0]}: {em(V[0]):.4f}')
    raise SystemExit
if a.delta:   # micro-prueba: ¿el último miembro suma a la mezcla de los demás?
    P1, P0 = cv(V), cv(V[:-1])
    print(f'DELTA {a.m[-1]:24s} solo {sc(V[-1])["score"]:.4f} | mezcla sin {sc(P0)["score"]:.4f} con {sc(P1)["score"]:.4f} | {boot(P1, P0)}')
    raise SystemExit
for n, x in zip(a.m, V): print(f'{n:28s} {sc(x)["score"]:.4f}')
print(f'{"promedio simple":28s} {sc(V.mean(0))["score"]:.4f}')
res = {}
for nom, bh in [('pesos por var', False), ('pesos por hora+var', True)]:
    P = cv(V, bh)
    res[nom] = P; print(f'{nom + " (CV)":28s} {sc(P)["score"]:.4f}  ratio {sc(P)["ratio"]}')
best = max(res, key=lambda k: sc(res[k])['score'])
print(f'{best} - {a.m[0]}: {boot(res[best], V[0])}')
if a.save:   # pesos finales con todo val (por hora+var) aplicados al test
    W = {}; blend(True, np.ones(len(Y), bool), np.ones(len(Y), bool), np.zeros_like(Y), V, V, hv, W)
    Pt = back(blend(True, np.ones(len(Y), bool), np.ones(len(hte), bool), np.zeros(T.shape[1:], np.float32), V, T, hte))
    save_preds(a.save, res[best], Pt)
    print('guardado', a.save, '| pesos 00 UTC:', {a.m[i]: round(float(W[(0, 1)][i]), 2) for i in range(M)})
