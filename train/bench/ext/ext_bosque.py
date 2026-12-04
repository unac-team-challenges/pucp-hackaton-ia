"""Bosque de contraste (investigacion/32_bosque_apilado.md): apilado no lineal con árboles sobre v10 A, sin el
espejismo de P15 (investigacion/25 §P15).

P15 ganaba porque el GBM aprendía el sesgo fijo píxel·hora de una semana y lo copiaba a la siguiente; ese sesgo no
sobrevive al hueco del test. Aquí se le quita el nivel:
  - objetivo  r = Y − mezcla, sin su media por píxel·hora en el bloque de ajuste;
  - entradas  = desvíos de cada miembro respecto a la mezcla (misma variable), dispersión entre miembros y
                anomalía de la mezcla, todas sin su media por píxel·hora del bloque; más la hora. Nada de fila,
                columna, terreno ni clim;
  - salida    = corrección sin su media por píxel·hora en el bloque aplicado (solo usa predicciones: vale en el test).
Así el bosque solo puede aprender la parte día a día (qué miembro acierta según la situación) y P14 no cambia.
Ajuste mancomunado (V[A] + G[A] -> V[B], G[B], y al revés), como F2. Δ medido después de P14 contra v10 A.
Uso: python ext/ext_bosque.py [variantes...]   (por omisión: gbdt rf nivel)
     TODO=1 -> además arma out/ext_bosque_<var>_todo.npy (corrección del test, ajustada con toda la val V+G).
"""
import os, sys
import numpy as np, lightgbm as lgb
from fus import Banco, R12, f2, p14, A8

R8 = [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
V10A = R8 + ['res_full_s0:res_full_s0_g0601', 'ext_linc_gf3', 'ext_eof_ncl10']
NT = int(os.environ.get('NT', '4'))
PAR = {'gbdt': dict(boosting='gbdt', learning_rate=0.05, num_leaves=31, min_data_in_leaf=400, feature_fraction=0.8,
                    bagging_fraction=0.7, bagging_freq=1, lambda_l2=10.0, n=300),
       'rf':   dict(boosting='rf', num_leaves=63, min_data_in_leaf=400, feature_fraction=0.6,
                    bagging_fraction=0.5, bagging_freq=1, n=200)}
PAR['reg'] = dict(boosting='gbdt', learning_rate=0.03, num_leaves=4, min_data_in_leaf=30000, feature_fraction=0.7,
                  bagging_fraction=0.5, bagging_freq=7, lambda_l2=100.0, n=80)   # árboles chicos: hojas >= ~11 mapas
PAR['nivel'] = PAR['gbdt']   # control: igual a gbdt pero SIN quitar el nivel (debe inflarse como P15)


def dm(X, blk, hv):
    """Quita la media por píxel·hora dentro del bloque (X: (n, H, W) o (n, H, W, F))."""
    X = X.copy()
    for h in range(0, 24, 3):
        s = blk & (hv == h); X[s] -= X[s].mean(0, keepdims=True)
    return X


def feats(Mm, mix, cl, v, blk, hv, nivel):
    """(n, H, W, F) para la variable v: desvíos de miembros, dispersión, anomalía de la mezcla."""
    dev = np.moveaxis(Mm[..., v] - mix[None, ..., v], 0, -1)               # (n, H, W, M)
    F = np.concatenate([dev, dev.std(-1, keepdims=True), (mix[..., v] - cl[..., v])[..., None]], -1)
    return F if nivel else dm(F, blk, hv)


def corrige(B, Pm, var, fit_src=('V', 'G'), apply_to=('V', 'G')):
    """Corrección fuera de bloque para cada fuente (dict 'sin'/'con')."""
    p = dict(PAR[var]); n = p.pop('n'); nivel = var == 'nivel'
    p.update(objective='l2', num_threads=NT, verbose=-1, seed=0)
    src = {'V': (B.V, Pm['sin'], B.clim[B.hv]), 'G': (B.G, Pm['con'], B.clim_g[B.hv])}
    out = {k: np.zeros_like(B.Y) for k in apply_to}
    hrs = B.hv[:, None, None] * np.ones(B.Y.shape[1:3], np.float32)          # hora por muestra
    for f in (B.A, ~B.A):
        for v in range(4):
            X, y = [], []
            for k in fit_src:
                Mm, mix, cl = src[k]
                F = feats(Mm, mix, cl, v, f, B.hv, nivel)[f]
                r = (B.Y[..., v] - mix[..., v]); r = (r if nivel else dm(r, f, B.hv))[f]
                X.append(np.concatenate([F, hrs[f][..., None]], -1).reshape(-1, F.shape[-1] + 1)); y.append(r.reshape(-1))
            bst = lgb.train(p, lgb.Dataset(np.concatenate(X), np.concatenate(y)), n)
            for k in apply_to:
                Mm, mix, cl = src[k]; g = ~f
                F = feats(Mm, mix, cl, v, g, B.hv, nivel)[g]
                c = bst.predict(np.concatenate([F, hrs[g][..., None]], -1).reshape(-1, F.shape[-1] + 1)).reshape(F.shape[:3])
                if not nivel:
                    tmp = np.zeros(B.Y.shape[:3], np.float32); tmp[g] = c; c = dm(tmp, g, B.hv)[g]
                out[k][g, ..., v] = c
    return out


if __name__ == '__main__':
    vs = sys.argv[1:] or ['gbdt', 'rf', 'nivel']
    B = Banco(V10A); Pm = f2(B)
    base = {'sin': p14(B, Pm['sin'], B.clim[B.hv], A8), 'con': p14(B, Pm['con'], B.clim_g[B.hv], A8)}
    print(f"v10 A: sin {B.score(base['sin']):.4f}  con {B.score(base['con']):.4f}", flush=True)
    for var in vs:
        C = corrige(B, Pm, var)
        for a in (0.5, 1.0):
            Q = {'sin': p14(B, Pm['sin'] + a * C['V'], B.clim[B.hv], A8),
                 'con': p14(B, Pm['con'] + a * C['G'], B.clim_g[B.hv], A8)}
            print(f'bosque {var:6s} a={a:.1f}  ' + '  '.join(
                f"{k} {B.score(Q[k]) - B.score(base[k]):+.4f} {B.boot(Q[k], base[k], 300)}" for k in ('sin', 'con')),
                flush=True)
        # bloques por separado (puerta P-F: positivo en los 2)
        for nm, msk in (('A', B.A), ('B', ~B.A)):
            Q = {'sin': p14(B, Pm['sin'] + 0.5 * C['V'], B.clim[B.hv], A8), 'con': p14(B, Pm['con'] + 0.5 * C['G'], B.clim_g[B.hv], A8)}
            print(f'   bloque {nm} a=0.5  ' + '  '.join(f"{k} {B.score(Q[k], msk) - B.score(base[k], msk):+.4f}" for k in ('sin', 'con')), flush=True)
