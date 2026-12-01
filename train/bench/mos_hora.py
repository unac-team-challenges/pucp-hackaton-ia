"""¿Hasta qué hora vale un especialista lineal? MOS por píxel ajustado solo con cada hora UTC (como mos00.py),
comparado con b3 en esa hora, y mezcla w*MOS+(1-w)*b3 por hora con CV por días alternos. 1 hilo."""
import numpy as np
from common import load, Scorer, split, hour, interp, OUT, C_TEST
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); h = hour(d['ttr'])
import sys; BASE = sys.argv[1] if len(sys.argv) > 1 else 'b3'
B = np.load(f'{OUT}/{BASE}.npz')['val']; hv = h[ev]
dd = np.array([int(k[6:8]) for k in d['ttr'][ev]]) % 2 == 0
W = np.linspace(0, 1, 11); Q = B.copy()
sc_ = lambda P, y: 1 - (np.sqrt(((P - y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
for k in range(0, 24, 3):
    trk, evk = trn & (h == k), ev & (h == k)
    G = interp(d['Xtr'][trk | evk], d); n = trk.sum()
    A = np.concatenate([np.ones(G.shape[:3] + (1,)), G], -1); Y = d['Ytr'][trk]
    AtA = np.einsum('nijk,nijl->ijkl', A[:n], A[:n]) + 1e-3 * n * np.eye(5); AtA[..., 0, 0] -= 1e-3 * n
    M = np.stack([np.einsum('nijk,ijk->nij', A[n:], np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', A[:n], Y[..., v])[..., None])[..., 0])
                  for v in range(4)], -1)
    m = hv == k; y = sc.y[m]; b = B[m]; dk = dd[m]
    cv = np.empty_like(b)  # peso único por hora (todas las vars), elegido en una mitad de días y aplicado a la otra
    for f, a in ((dk, ~dk), (~dk, dk)):
        w = W[np.argmax([sc_(x * M[f] + (1 - x) * b[f], y[f]) for x in W])]; cv[a] = w * M[a] + (1 - w) * b[a]
    Q[m] = cv
    wall = W[np.argmax([sc_(x * M + (1 - x) * b, y) for x in W])]
    print(f'{k:02d} UTC  MOS_hora {sc_(M, y):.3f}  base {sc_(b, y):.3f}  mezcla_CV {sc_(cv, y):.3f}  peso_MOS(todo val) {wall:.1f}')
print(f'total {BASE} {sc(B)["score"]:.4f} -> {BASE} + MOS por hora (CV días alternos) {sc(Q)["score"]:.4f}')
