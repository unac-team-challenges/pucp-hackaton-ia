"""F6 y F7 (investigacion/30): post-procesos de la mezcla R12 que encogen la anomalía (pred − clim) según una señal
que se conoce sin etiquetas en el test.
  F6  dispersión: g = std entre miembros / su media por hora y var (en el bloque de ajuste).
      Modelo: Y − P = b0·a + b1·a·(g − 1), con a = P − clim.  Se informa b0 solo (escala global) y b0 + b1.
  F7  extrapolación: o = cuánto sale el GFS del rango [q01, q99] de su train (por píxel GFS, canal y hora UTC),
      en desvíos, promediado en el dominio. Modelo: Y − P = b0·a + b1·a·o.
Parámetros por variable, ajustados en un bloque de 7 días y medidos en el otro (sin / con / cruz como en fus.py).
La clim de referencia es la del train de los miembros: hasta el 15-jun (sin) o hasta el 31-may (con, cruz).
Uso: python ext/ext_f_post.py"""
import numpy as np
from fus import Banco, linea
from common import hour

B = Banco(); d = B.d; ev = B.ev
ref = B.tres(); linea('R12 referencia', B, ref)
CL = {'sin': B.clim[B.hv], 'con': B.clim_g[B.hv], 'cruz': B.clim_g[B.hv]}
MEM = {'sin': B.V, 'con': B.G, 'cruz': B.G}


def ajusta(P, Y, feats, fit):
    """b por variable con mínimos cuadrados de Y − P sobre las columnas feats[v] (lista de arreglos como P[..., v])."""
    out = []
    for v in range(4):
        A = np.stack([f[fit].reshape(-1) for f in feats[v]], 1).astype(np.float64)
        r = (Y[fit, ..., v] - P[fit, ..., v]).reshape(-1).astype(np.float64)
        out.append(np.linalg.lstsq(A, r, rcond=None)[0])
    return out


def corrige(nombre, feats_fn):
    """feats_fn(k, P) -> lista por var de columnas; ajusta en un bloque (con los parámetros de 'sin' para cruz)."""
    res, bs = {}, []
    for k in ('sin', 'con', 'cruz'):
        Q = ref[k].copy()
        for f in (B.A, ~B.A):
            kf = 'sin' if k == 'cruz' else k          # cruz: parámetros ajustados con la val normal
            b = ajusta(ref[kf], B.Y, feats_fn(kf, ref[kf], f), f)
            F = feats_fn(k, ref[k], f)
            for v in range(4):
                Q[~f, ..., v] += sum(bi * c[~f] for bi, c in zip(b[v], F[v]))
            if k != 'cruz': bs.append((k, np.round([x[-1] for x in b], 3).tolist()))
        res[k] = Q
    linea(nombre, B, res, ref)
    print('      b (último término, por var RH T U V; bloque 1 y 2):', bs)
    return res


# ---------- F6: dispersión entre miembros ----------
SP = {k: MEM[k].std(0) for k in MEM}
def f6(k, P, fit, solo_b0=False):
    a = P - CL[k]; g = np.empty_like(a)
    for h in range(0, 24, 3):
        s = B.hv == h; g[s] = SP[k][s] / SP[k][fit & s].mean((0, 1, 2))
    return [[a[..., v]] if solo_b0 else [a[..., v], a[..., v] * (g[..., v] - 1)] for v in range(4)]

print('\n# F6 dispersión')
corrige('escala global de la anomalía (b0)', lambda k, P, f: f6(k, P, f, True))
P6 = corrige('b0 + b1·dispersión', f6)

# ---------- F7: extrapolación del GFS ----------
htr = hour(d['ttr']); X = d['Xtr']
def fuera(trn_mask):
    """o (n_val, 4): desvío medio del GFS de val fuera del rango [q01, q99] de trn, por píxel/canal/hora."""
    o = np.zeros((ev.sum(), 4), np.float32); Xv = X[ev]
    for h in range(0, 24, 3):
        Xt = X[trn_mask & (htr == h)]; lo, hi = np.quantile(Xt, [.01, .99], 0); sd = Xt.std(0) + 1e-6
        s = B.hv == h
        o[s] = ((np.maximum(lo - Xv[s], 0) + np.maximum(Xv[s] - hi, 0)) / sd).mean((1, 2))
    return o
OF = {'sin': fuera(B.trn), 'con': fuera(B.trn_g)}; OF['cruz'] = OF['con']
for k in ('sin', 'con'):
    print(f'o medio ({k}) RH T U V:', OF[k].mean(0).round(3).tolist(), '| bloque 1 / 2 RH:',
          round(float(OF[k][B.A, 0].mean()), 3), round(float(OF[k][~B.A, 0].mean()), 3))
def f7(k, P, fit, solo_b0=False):
    a = P - CL[k]
    return [[a[..., v]] if solo_b0 else [a[..., v], a[..., v] * OF[k][:, v, None, None]] for v in range(4)]
print('\n# F7 extrapolación')
P7 = corrige('b0 + b1·fuera de rango', f7)
def f7b(k, P, fit):   # solo el término de extrapolación (sin escala global)
    a = P - CL[k]; return [[a[..., v] * OF[k][:, v, None, None]] for v in range(4)]
P7b = corrige('solo b1·fuera de rango', f7b)

# test: cuánto sale el GFS del test del rango de todo el train (para dimensionar el riesgo)
tt = np.ones(len(d['ttr']), bool); hte = B.hte; o_te = np.zeros((len(hte), 4))
for h in range(0, 24, 3):
    Xt = X[htr == h]; lo, hi = np.quantile(Xt, [.01, .99], 0); sd = Xt.std(0) + 1e-6; s = hte == h
    o_te[s] = ((np.maximum(lo - d['Xte'][s], 0) + np.maximum(d['Xte'][s] - hi, 0)) / sd).mean((1, 2))
print('o medio en el TEST frente a todo el train (RH T U V):', o_te[hte % 3 == 0].mean(0).round(3).tolist())
for k, P in (('F6', P6), ('F7', P7)):
    print(k, 'boot', {s: B.boot(P[s], ref[s]) for s in ('sin', 'con')})
