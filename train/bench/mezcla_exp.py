"""G3/G4: variantes de mezcla medidas con CV por días alternos Y hacia adelante (sem 1 -> sem 2).
  nnls_hv   NNLS por hora+variable (referencia de mezcla.py, encogido 0.3)
  caruana   selección con reemplazo (Caruana 2004) por hora+variable, 30 pasos
  alt3      NNLS por hora+variable+banda de altitud (<2500, 2500-4000, >4000 m)
Uso: python mezcla_exp.py m1 m2 ..."""
import sys
import numpy as np
from scipy.optimize import nnls
from common import load, Scorer, split, hour, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); hv = hour(d['ttr'])[ev]; names = sys.argv[1:]
def load_val(n):
    if n != 'mos_h': return np.load(f'{OUT}/{n}.npz')['val']
    from common import climatology
    cl = climatology(d['Ytr'][trn], d['ttr'][trn]); ht = hour(d['ttr']); asd = (d['Ytr'][trn] - cl[ht[trn]]).std((0, 1, 2))
    return cl[ht[ev]] + np.load(f'{OUT}/tab_mos_tr.npy')[ev].astype(np.float32).transpose(0, 2, 3, 1) * asd
V = np.stack([load_val(n) for n in names]).astype(np.float64); Y = sc.y.astype(np.float64); M = len(V)
day = np.array([k[:8] for k in d['ttr'][ev]]); ud = sorted(set(day)); half = np.isin(day, ud[:7]); first = np.isin(day, ud[:7])
dem = d['dem']; band = np.digitize(dem, [2500, 4000])          # (70,35) en {0,1,2}
def w_nnls(A, b):
    w, _ = nnls(A, b); w = w / w.sum() if w.sum() > 0 else np.ones(M) / M; return 0.7 * w + 0.3 / M
def w_car(A, b, steps=30):
    cnt = np.zeros(M); cur = np.zeros(len(b))
    for s in range(1, steps + 1):
        e = [((cur * (s - 1) + A[:, j]) / s - b) @ ((cur * (s - 1) + A[:, j]) / s - b) for j in range(M)]
        j = int(np.argmin(e)); cnt[j] += 1; cur = (cur * (s - 1) + A[:, j]) / s
    return cnt / cnt.sum()
def run(kind, fit, app):
    P = np.zeros_like(Y)
    for v in range(4):
        for k in range(0, 24, 3):
            f, a_ = fit & (hv == k), app & (hv == k)
            if kind == 'alt3':
                for bb in range(3):
                    px = band == bb
                    A = V[:, f][..., v][:, :, px].reshape(M, -1).T; b = Y[f][..., v][:, px].reshape(-1)
                    w = w_nnls(A, b); P[np.ix_(np.where(a_)[0], *np.where(px))] if False else None
                    sub = np.tensordot(w, V[:, a_][..., v][:, :, px], 1); tmp = P[a_][..., v]; tmp[:, px] = sub
                    Pa = P[a_]; Pa[..., v] = tmp; P[a_] = Pa
                continue
            A = V[:, f][..., v].reshape(M, -1).T; b = Y[f][..., v].reshape(-1)
            w = w_nnls(A, b) if kind == 'nnls_hv' else w_car(A, b)
            Pa = P[a_]; Pa[..., v] = np.tensordot(w, V[:, a_][..., v], 1); P[a_] = Pa
    return P
em = lambda Q, m: 1 - (np.sqrt(((Q[m] - Y[m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for kind in ('nnls_hv', 'caruana', 'alt3'):
    P = run(kind, half, ~half) + run(kind, ~half, half)  # cada run llena solo su parte; el resto queda en 0
    Pf = run(kind, first, ~first)
    print(f'{kind:8s} bloques (2 direcciones) {sc(P)["score"]:.4f} | adelante {em(Pf, ~first):.4f}')
