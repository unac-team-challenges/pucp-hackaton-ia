"""ext P5. MOS de viento por píxel y hora con dependencia de la dirección del viento del GFS (canalización en valles:
la respuesta del WRF a U/V del GFS cambia según de dónde sopla). Variantes:
  lin   : [1, RH, T, U, V] (como tablas.py)
  int   : lin + [U·|W|, V·|W|, |W|]  (no linealidad por intensidad)
  sect  : lin con coeficientes distintos para viento del este (U_gfs<0) y del oeste (U_gfs>=0) en la celda,
          encogidos hacia el lin (ridge hacia lin con λ grande)
Medido en val con hueco de 1 y 16 días; score solo de U y V (y su efecto en el score total con RH/T del MOS lin)."""
import numpy as np, pandas as pd
from common import load, split, hour, interp, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64); W = np.hypot(G[..., 2], G[..., 3])
def solve(Af, yf, lam):
    p = Af.shape[-1]; AtA = np.einsum('nijk,nijl->ijkl', Af, Af) + lam * np.eye(p); AtA[..., 0, 0] -= lam
    return np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', Af, yf)[..., None])[..., 0]
def feats(i, kind):
    b = [np.ones(G[i].shape[:3] + (1,)), G[i]]
    if kind == 'int': b += [(G[i][..., 2] * W[i])[..., None], (G[i][..., 3] * W[i])[..., None], W[i][..., None]]
    return np.concatenate(b, -1)
def mos(fit, v, kind):
    out = np.zeros((ev.sum(), 70, 35)); hv = h[ev]
    for k in range(0, 24, 3):
        f = np.where(fit & (h == k))[0]; q = np.where(ev & (h == k))[0]; lam = 1e-3 * len(f)
        if kind != 'sect':
            out[hv == k] = np.einsum('nijk,ijk->nij', feats(q, kind), solve(feats(f, kind), Y[f][..., v], lam)); continue
        Af = feats(f, 'lin'); Aq = feats(q, 'lin'); e_f = (G[f][..., 2] < 0)[..., None]; e_q = (G[q][..., 2] < 0)[..., None]
        # [lin, lin·este]: el segundo bloque es la corrección para viento del este, con ridge fuerte (encoge hacia lin)
        A2f = np.concatenate([Af, Af * e_f], -1); A2q = np.concatenate([Aq, Aq * e_q], -1)
        p = A2f.shape[-1]; R = np.diag([0] + [lam] * 4 + [lam * 20] * 5)
        AtA = np.einsum('nijk,nijl->ijkl', A2f, A2f) + R
        w = np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', A2f, Y[f][..., v])[..., None])[..., 0]
        out[hv == k] = np.einsum('nijk,ijk->nij', A2q, w)
    return out
Yv = Y[ev]; r = lambda P, v: np.sqrt(((P - Yv[..., v]) ** 2).mean()) / C_TEST[v]
este = (G[ev][..., 2] < 0).mean(); print(f'fracción de celdas con viento del este en val: {este:.2f}', flush=True)
for nom, fin in [('hueco 1 d', '2024-06-16'), ('hueco 16 d', '2024-06-01')]:
    fit = trn0 & (ts < fin); res = {}
    for kind in ['lin', 'int', 'sect']:
        res[kind] = [r(mos(fit, v, kind), v) for v in (2, 3)]
    base_rt = [r(mos(fit, v, 'lin'), v) for v in (0, 1)]
    tot = {k: 1 - np.mean(base_rt + res[k]) for k in res}
    print(nom, ' | '.join(f'{k}: U {res[k][0]:.4f} V {res[k][1]:.4f} total {tot[k]:.4f}' for k in res), flush=True)
