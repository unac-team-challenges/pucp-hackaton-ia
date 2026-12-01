"""ext P10b. Costo de elegir pesos de mezcla con un hueco distinto al de aplicación. 5 miembros comunes.
A = miembros normales (hueco 1-15 d), B = _g0601 (hueco 16-30 d), mismos días de val. Pesos NNLS por hora+var
(suma 1, shrink 0.3, como mezcla.py), CV por bloques de días: ajuste en una mitad (de A o de B), aplicación en la otra
mitad de A o de B. También interpolación lineal de pesos por día según el hueco."""
import numpy as np, pandas as pd
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
Y = d['Ytr'][ev].astype(np.float64); hv = h[ev]; dia = ts[ev].normalize(); ud = np.unique(dia); H1 = np.isin(dia, ud[:7])
def mos(suf, fin):
    m = trn0 & (ts < fin); cl = climatology(d['Ytr'][m], t[m]).astype(np.float64); asd = (d['Ytr'][m] - cl[h[m]]).std((0, 1, 2))
    return cl[hv] + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd
L = lambda ns: [np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in ns]
A = np.stack(L(['st_full_e2', 'starter_ens3', 'analog', 'eof']) + [mos('', '2024-06-16')])
B = np.stack(L(['st_full_g0601', 'starter_g0601', 'analog_g0601', 'eof_g0601']) + [mos('_g0601', '2024-06-01')])
def W(V, f):
    w = np.zeros((8, 4, len(V)))
    for v in range(4):
        for i, k in enumerate(range(0, 24, 3)):
            m = f & (hv == k); x, _ = nnls(V[..., v][:, m].reshape(len(V), -1).T, Y[m, ..., v].ravel()); x = x / x.sum()
            w[i, v] = 0.7 * x + 0.3 / len(V)
    return w
def apply(V, w, m, lam=None):
    P = np.zeros_like(Y[m]); hh = hv[m]
    for i, k in enumerate(range(0, 24, 3)):
        for v in range(4): P[hh == k, ..., v] = np.tensordot(w[i, v], V[:, m][:, hh == k][..., v], 1)
    return P
S = lambda P, m: 1 - (np.sqrt(((P - Y[m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
def cv(Vapp, Vfit):
    P = np.zeros_like(Y)
    for fit, app in [(H1, ~H1), (~H1, H1)]: P[app] = apply(Vapp, W(Vfit, fit), app)
    return S(P, np.ones(len(Y), bool))
print(f'aplicar a A (hueco 1-15): pesos de A {cv(A, A):.4f} | pesos de B {cv(A, B):.4f}')
print(f'aplicar a B (hueco 16-30): pesos de A {cv(B, A):.4f} | pesos de B {cv(B, B):.4f}')
for n, i in zip(['st_full', 'starter', 'analog', 'eof', 'mos'], range(5)):
    print(f'peso medio {n:8s} A {W(A, np.ones(len(Y), bool))[..., i].mean():.3f}  B {W(B, np.ones(len(Y), bool))[..., i].mean():.3f}')
# Validación honesta de pesos interpolados por hueco: ajuste en la 1.ª mitad de A (hueco ~4 d) y de B (~19 d);
# aplicación en las 2.as mitades: A2 (hueco ~11.5, λ=0.5 interpola) y B2 (hueco ~26.5, λ=1.5 extrapola). λ = (g-4)/15.
wA, wB = W(A, H1), W(B, H1); m2 = ~H1
print('--- validación de interpolación (ajuste solo en 1.as mitades, mismo día pareado)')
for nom, V, lams in [('A2 hueco 8-15', A, [0, 0.5, 1]), ('B2 hueco 23-30', B, [0, 1, 1.25, 1.5])]:
    print(nom, ' | '.join(f'λ={l}: {S(apply(V, np.clip((1 - l) * wA + l * wB, 0, None) / np.clip((1 - l) * wA + l * wB, 0, None).sum(-1, keepdims=True), m2), m2):.4f}' for l in lams))
