"""Banco común de las micro-pruebas de fusión (investigacion/30_cola_fusion.md).

Carga R12 (o la lista que se pida) en tres versiones y mide cualquier idea con la misma vara que mezcla.py:
  V = val de los miembros normales (entrenados hasta el 15-jun; hueco 1–15 d)          -> medida "sin hueco"
  G = val de los miembros _g0601 (entrenados hasta el 1-jun; hueco 16–30 d)            -> medida "con hueco"
  T = test de los miembros _todo (P0, hasta el 30-jun)                                 -> solo para armar envíos
Pesos NNLS por hora UTC (3-horaria) y variable, normalizados, encogidos 0.3 al promedio; CV por bloques 7+7 días en
las 2 direcciones (igual que mezcla.py; reproduce 0.4832 sin hueco y 0.4441 con hueco).
Tres medidas por idea:
  sin  = ajuste en V[mitad A] -> aplica a V[mitad B]
  con  = ajuste en G[A] -> G[B]            (la de mezcla.py --valfrom _g0601)
  cruz = ajuste en V[A] -> G[B]            (como en producción: parámetros de la val normal aplicados a un hueco largo)
Sin etiquetas del test en ningún paso. Importar con TRN_END vacío (este módulo lo exige).
"""
import os, sys
assert not os.environ.get('TRN_END'), 'correr sin TRN_END: el hueco se arma aquí'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST

R12 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2 fu_tau60_s0 fu_dil_s0'.split()
GAP_END = '2024060100'


class Banco:
    def __init__(self, members=R12, test=False):
        d = load(); self.d = d
        trn, val, ev = split(d['ttr']); htr = hour(d['ttr']); self.hte = hour(d['tte'])
        self.trn, self.ev = trn, ev
        self.trn_g = trn & (d['ttr'] < GAP_END)
        self.clim = climatology(d['Ytr'][trn], d['ttr'][trn])            # clim de trn normal (hasta 15-jun)
        self.clim_g = climatology(d['Ytr'][self.trn_g], d['ttr'][self.trn_g])  # clim del trn con hueco (hasta 31-may)
        asd = (d['Ytr'][trn] - self.clim[htr[trn]]).std((0, 1, 2))
        self.Y = d['Ytr'][ev].astype(np.float32); self.hv = htr[ev]
        self.day = np.array([k[:8] for k in d['ttr'][ev]]); self.ud = sorted(set(self.day))
        self.A = np.isin(self.day, self.ud[:7])                              # bloque 1 (7 días) / bloque 2 = ~A
        self.m = list(members)
        V, G, T = [], [], []
        for n in members:
            if n.startswith('mos_h'):
                sf = n[5:]
                tr = np.load(f'{OUT}/tab_mos{sf}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)
                V.append(self.clim[htr[ev]] + tr[ev] * asd)
                G.append(np.load(f'{OUT}/{n}_g0601_npz.npz')['val'])
                if test:
                    te = np.load(f'{OUT}/tab_mos{sf}_todo_te.npy').astype(np.float32).transpose(0, 2, 3, 1)
                    T.append(self.clim[self.hte] + te * asd)
            else:   # 'normal:hueco' cuando los nombres no se emparejan (p. ej. 'fu_ep12_s0:fu_ep12_g0601')
                nv, ng = n.split(':') if ':' in n else (n, f'{n}_g0601')
                V.append(np.load(f'{OUT}/{nv}.npz')['val']); G.append(np.load(f'{OUT}/{ng}.npz')['val'])
                if test: T.append(np.load(f'{OUT}/{nv}_todo.npz')['test'])
        self.V, self.G = np.stack(V).astype(np.float32), np.stack(G).astype(np.float32)
        self.T = np.stack(T).astype(np.float32) if test else None

    # ---------- métrica ----------
    def score(self, P, mask=None):
        i = np.ones(len(self.Y), bool) if mask is None else mask
        r = np.sqrt(((P[i].astype(np.float64) - self.Y[i]) ** 2).mean((0, 1, 2)))
        return float(1 - (r / C_TEST).mean())

    def boot(self, P1, P0, n=1000):
        """Diferencia P1 − P0 por remuestreo de días (sin reajustar: orientativo)."""
        rng = np.random.default_rng(0); idx = {x: np.where(self.day == x)[0] for x in self.ud}; out = []
        for _ in range(n):
            i = np.concatenate([idx[x] for x in rng.choice(self.ud, len(self.ud))])
            out.append(self.score(P1, i) - self.score(P0, i))
        out = np.array(out)
        return f'{out.mean():+.4f} IC90 [{np.quantile(out, .05):+.4f}, {np.quantile(out, .95):+.4f}] P {(out > 0).mean():.2f}'

    # ---------- pesos ----------
    @staticmethod
    def nnls_w(A, b, shrink=0.3):
        M = A.shape[1]; w, _ = nnls(A.astype(np.float64), b.astype(np.float64))
        w = w / w.sum() if w.sum() > 0 else np.ones(M) / M
        return (1 - shrink) * w + shrink / M

    def fit(self, Vf, fit, shrink=0.3, Yf=None, by_hour=True):
        """Pesos {(hora, var): w} ajustados con Vf (M, n, ...) en las horas fit."""
        Yf = self.Y if Yf is None else Yf; M = len(Vf); W = {}
        for v in range(4):
            for k in (range(0, 24, 3) if by_hour else [None]):
                f = fit & ((self.hv == k) if k is not None else True)
                W[(k, v)] = self.nnls_w(Vf[..., v][:, f].reshape(M, -1).T, Yf[f, ..., v].reshape(-1), shrink)
        return W

    @staticmethod
    def apply(W, Va, h_app, P=None, app=None):
        n = Va.shape[1]; P = np.zeros(Va.shape[1:], np.float32) if P is None else P
        app = np.ones(n, bool) if app is None else app
        for (k, v), w in W.items():
            s = app & ((h_app == k) if k is not None else True)
            P[s, ..., v] = np.tensordot(w, Va[..., v][:, s], 1)
        return P

    def cv(self, Vfit, Vapp, fitfn=None, **kw):
        """CV por bloques en 2 direcciones: pesos de Vfit[mitad] aplicados a Vapp[otra mitad]."""
        fitfn = fitfn or self.fit; P = np.zeros(Vapp.shape[1:], np.float32)
        for f in (self.A, ~self.A):
            self.apply(fitfn(Vfit, f, **kw), Vapp, self.hv, P, ~f)
        return P

    def tres(self, fitfn=None, **kw):
        """Las 3 medidas (sin, con, cruz) de una regla de pesos."""
        return {'sin': self.cv(self.V, self.V, fitfn, **kw), 'con': self.cv(self.G, self.G, fitfn, **kw),
                'cruz': self.cv(self.V, self.G, fitfn, **kw)}


def linea(nombre, B, P, ref=None):
    s = {k: B.score(v) for k, v in P.items()}
    txt = f'{nombre:34s} ' + '  '.join(f'{k} {s[k]:.4f}' for k in ('sin', 'con', 'cruz') if k in s)
    if ref is not None:
        txt += '  | Δ ' + '  '.join(f'{k} {s[k] - B.score(ref[k]):+.4f}' for k in ('sin', 'con', 'cruz') if k in s)
    print(txt, flush=True); return s


if __name__ == '__main__':   # self-check: reproduce la referencia de mezcla.py
    B = Banco(); P = B.tres()
    s = linea('R12 (referencia)', B, P)
    assert abs(s['sin'] - 0.4832) < 2e-4 and abs(s['con'] - 0.4441) < 2e-4, s
    print('OK: reproduce mezcla.py (0.4832 sin hueco, 0.4441 con hueco)')


def corrige(B, ref, feats_fn, nombre, ks=('sin', 'con', 'cruz'), quiet=False):
    """Post-proceso lineal de la mezcla: Y − P = Σ b·columna, b por variable con mínimos cuadrados en un bloque y
    aplicado al otro. feats_fn(k, P, fit) -> lista por var de columnas (arreglos con la forma de P[..., v]).
    En 'cruz' los b salen de la val normal ('sin') y se aplican al hueco: como en producción."""
    def ajusta(P, F, fit):
        out = []
        for v in range(4):
            A = np.stack([f[fit].reshape(-1) for f in F[v]], 1).astype(np.float64)
            r = (B.Y[fit, ..., v] - P[fit, ..., v]).reshape(-1).astype(np.float64)
            out.append(np.linalg.lstsq(A, r, rcond=None)[0])
        return out
    res, bs = {}, []
    for k in ks:
        Q = ref[k].copy()
        for f in (B.A, ~B.A):
            kf = 'sin' if k == 'cruz' else k
            b = ajusta(ref[kf], feats_fn(kf, ref[kf], f), f); F = feats_fn(k, ref[k], f)
            for v in range(4):
                Q[~f, ..., v] += sum(bi * c[~f] for bi, c in zip(b[v], F[v]))
            if k != 'cruz': bs.append((k, [np.round(x, 3).tolist() for x in b]))
        res[k] = Q
    if not quiet:
        linea(nombre, B, res, ref)
        print('      b por var (RH T U V) [bloque 1, bloque 2]:', bs)
    return res


def por_var(B, P, ref):
    """Aporte de cada variable a la diferencia de score (suma = Δ score)."""
    r = lambda Q: np.sqrt(((Q.astype(np.float64) - B.Y) ** 2).mean((0, 1, 2))) / C_TEST
    return np.round(-(r(P) - r(ref)) / 4, 4).tolist()


def cv_mancomunado(B, shrink=0.3):
    """F2: pesos NNLS ajustados con la val normal y la _g0601 apiladas (mismas horas, Y duplicada); CV por bloques.
    Devuelve {'sin': aplicado a V, 'con': aplicado a G, 'cruz': igual a 'con'} (no hay versión cruzada: usa ambas)."""
    M = len(B.V); P = {'sin': np.zeros_like(B.Y), 'con': np.zeros_like(B.Y)}
    for f in (B.A, ~B.A):
        W = pesos_mancomunados(B, f, shrink)
        B.apply(W, B.V, B.hv, P['sin'], ~f); B.apply(W, B.G, B.hv, P['con'], ~f)
    P['cruz'] = P['con']; return P


def pesos_mancomunados(B, f, shrink=0.3):
    M = len(B.V); W = {}
    for v in range(4):
        for k in range(0, 24, 3):
            s = f & (B.hv == k)
            A = np.concatenate([X[..., v][:, s].reshape(M, -1).T for X in (B.V, B.G)])
            W[(k, v)] = B.nnls_w(A, np.tile(B.Y[s, ..., v].reshape(-1), 2), shrink)
    return W


# --- añadidos en la ronda de §10 (ext_f_comb2.py, ext_f_r13.py) ---
def p14(B, P, cl, a):
    Q = P.copy(); an = P - cl; a = np.asarray(a, np.float32)
    for blk in (B.A, ~B.A):
        for h in range(0, 24, 3):
            s = blk & (B.hv == h); Q[s] += (a - 1) * an[s].mean(0)
    return Q


def f2(B, wG=0.5, V=None, G=None, shrink=0.3):
    """cv_mancomunado de fus.py con peso por fuente (filas escaladas por sqrt del peso)."""
    V = B.V if V is None else V; G = B.G if G is None else G
    M = len(V); P = {'sin': np.zeros_like(B.Y), 'con': np.zeros_like(B.Y)}
    rv, rg = np.sqrt(2 * (1 - wG)), np.sqrt(2 * wG)
    for f in (B.A, ~B.A):
        W = {}
        for v in range(4):
            for k in range(0, 24, 3):
                s = f & (B.hv == k)
                A = np.concatenate([rv * V[..., v][:, s].reshape(M, -1).T, rg * G[..., v][:, s].reshape(M, -1).T])
                y = B.Y[s, ..., v].reshape(-1)
                W[(k, v)] = B.nnls_w(A, np.concatenate([rv * y, rg * y]), shrink)
        B.apply(W, V, B.hv, P['sin'], ~f); B.apply(W, G, B.hv, P['con'], ~f)
    return P


A8 = [0.9, 1.15, 1, 1]
def mide(B, P, a=A8):
    """(sin, con) de una mezcla {'sin','con'} tras P14 por bloque con factores a."""
    return B.score(p14(B, P['sin'], B.clim[B.hv], a)), B.score(p14(B, P['con'], B.clim_g[B.hv], a))
