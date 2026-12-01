"""F1–F5 (investigacion/30): variantes de los pesos de la mezcla R12, medidas sin hueco, con hueco y cruzadas.
F1 encogimiento; F2 pesos mancomunados (val normal + _g0601 apiladas); F3 encogimiento jerárquico hora×var → var;
F4 pesos compartidos U/V; F5 mediana de los miembros como miembro extra. Además, J2 en las dos direcciones.
Uso: python ext/ext_f_pesos.py   (CPU, ~1 min)"""
import numpy as np
from fus import Banco, linea

B = Banco(); M = len(B.m)
ref = B.tres(); linea('R12 referencia (shrink 0.3)', B, ref)
print(f'J2: pesos _g0601 aplicados a la val normal (G->V): {B.score(B.cv(B.G, B.V)):.4f} (ref sin {B.score(ref["sin"]):.4f})')
print(f'J2: pesos _g0601 en el hueco (con) frente a pesos normales en el hueco (cruz): '
      f'{B.score(ref["con"]) - B.score(ref["cruz"]):+.4f}')

print('\n# F1 encogimiento')
for s in (0.0, 0.15, 0.5, 0.7):
    linea(f'shrink {s}', B, B.tres(shrink=s), ref)

print('\n# F3 encogimiento jerárquico (hora×var -> var), luego 0.3 al promedio')
def fit_jer(Vf, fit, lam=0.5, shrink=0.3):
    Wh = B.fit(Vf, fit, shrink=0.0); Wv = B.fit(Vf, fit, shrink=0.0, by_hour=False)
    return {(k, v): (1 - shrink) * ((1 - lam) * w + lam * Wv[(None, v)]) + shrink / M for (k, v), w in Wh.items()}
for lam in (0.3, 0.5):
    linea(f'jerárquico λ={lam}', B, B.tres(fitfn=fit_jer, lam=lam), ref)

print('\n# F4 pesos compartidos U y V')
def fit_uv(Vf, fit, shrink=0.3):
    W = B.fit(Vf, fit, shrink=shrink)
    for k in range(0, 24, 3):
        f = fit & (B.hv == k)
        A = np.concatenate([Vf[..., v][:, f].reshape(M, -1).T for v in (2, 3)])
        b = np.concatenate([B.Y[f, ..., v].reshape(-1) for v in (2, 3)])
        W[(k, 2)] = W[(k, 3)] = B.nnls_w(A, b, shrink)
    return W
linea('U/V compartidos', B, B.tres(fitfn=fit_uv), ref)

print('\n# F2 pesos mancomunados (V y G apilados en el ajuste)')
P = {'sin': np.zeros_like(B.Y), 'con': np.zeros_like(B.Y)}
for f in (B.A, ~B.A):
    W = {}
    for v in range(4):
        for k in range(0, 24, 3):
            s = f & (B.hv == k)
            A = np.concatenate([X[..., v][:, s].reshape(M, -1).T for X in (B.V, B.G)])
            b = np.tile(B.Y[s, ..., v].reshape(-1), 2)
            W[(k, v)] = B.nnls_w(A, b)
    B.apply(W, B.V, B.hv, P['sin'], ~f); B.apply(W, B.G, B.hv, P['con'], ~f)
s_sin, s_con = B.score(P['sin']), B.score(P['con'])
print(f'mancomunados                       sin {s_sin:.4f}  con {s_con:.4f}  | Δ sin {s_sin - B.score(ref["sin"]):+.4f}  '
      f'con vs J2 {s_con - B.score(ref["con"]):+.4f}  con vs pesos normales (cruz) {s_con - B.score(ref["cruz"]):+.4f}')

print('\n# F5 mediana de los 12 como miembro 13')
med_V, med_G = np.median(B.V, 0)[None], np.median(B.G, 0)[None]
print(f'mediana sola: sin {B.score(med_V[0]):.4f}  con {B.score(med_G[0]):.4f} | promedio simple: sin {B.score(B.V.mean(0)):.4f}  con {B.score(B.G.mean(0)):.4f}')
V0, G0 = B.V, B.G
B.V, B.G = np.concatenate([V0, med_V]), np.concatenate([G0, med_G]); M = len(B.V)
P5 = B.tres(); linea('R12 + mediana', B, P5, ref)
for k in ('sin', 'con', 'cruz'): print(f'   boot {k}: {B.boot(P5[k], ref[k])}')
