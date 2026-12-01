"""G10: ¿conviene pesar lo reciente (decaimiento exponencial) cuando hay un hueco entre el fin del train y el periodo
a predecir? El test (2-jul..4-ago) está a 2-35 días del fin del train (30-jun): hueco medio ~18 días.
MOS por píxel y hora (ridge ponderado) con train cortado a 15-jun (hueco 1 d) y a 31-may (hueco 16 d); val 16-30 jun.
Peso de cada muestra = exp(-edad/tau), edad = días antes del fin del train."""
import numpy as np, pandas as pd
from common import load, Scorer, split, hour, interp
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t)
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64); ts = pd.to_datetime(t, format='%Y%m%d%H')
def mos(fit, w):
    P = np.zeros(sc.y.shape)
    for k in range(0, 24, 3):
        f = np.where(fit & (h == k))[0]; v = np.where(ev & (h == k))[0]; hv = h[ev] == k; ww = w[f] / w[f].mean()
        Af = np.concatenate([np.ones(G[f].shape[:3] + (1,)), G[f]], -1); Av = np.concatenate([np.ones(G[v].shape[:3] + (1,)), G[v]], -1)
        lam = 1e-3 * len(f); AtA = np.einsum('n,nijk,nijl->ijkl', ww, Af, Af) + lam * np.eye(5); AtA[..., 0, 0] -= lam
        P[hv] = np.stack([np.einsum('nijk,ijk->nij', Av, np.linalg.solve(AtA, np.einsum('n,nijk,nij->ijk', ww, Af, Y[f][..., q])[..., None])[..., 0]) for q in range(4)], -1)
    return sc(P)['score']
for nom, fin in [('hueco 1 d (fin 15-jun)', '2024-06-16'), ('hueco 16 d (fin 31-may)', '2024-06-01'), ('hueco 30 d (fin 17-may)', '2024-05-18')]:
    fit = trn & (ts < fin); edad = (pd.Timestamp(fin) - ts).days.values.astype(float)
    r = [f'tau={tau}:{mos(fit, np.exp(-edad / tau) if tau else np.ones(len(t))):.4f}' for tau in [0, 120, 60, 30, 15]]
    print(f'{nom:26s}', ' '.join(r), flush=True)
