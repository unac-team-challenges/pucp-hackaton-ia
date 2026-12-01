"""D4: pesos por parecido al periodo objetivo (importance weighting por cambio de covariables).

Un clasificador logístico separa horas de train de horas del periodo objetivo usando SOLO la X (GFS), que es legal
también en el test. El peso de cada hora de train es p/(1-p) (más alto si su GFS se parece al del objetivo), templado
con un exponente alfa y recortado. Prueba sobre el MOS por píxel y hora (como recencia2.py), solo o junto con la
recencia tau=60, con hueco de 1 día (fin 15-jun) y de 16 días (fin 31-may). Objetivo simulado = val (16-30 jun).
Rasgos del clasificador: media y desviación espacial de la anomalía horaria del GFS por variable + 8 PCs del campo.
Uso: python iw.py            -> tabla de scores
     python iw.py --save     -> además guarda out/iw_test.npy (pesos para todo el train, objetivo = test)
"""
import sys
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import PCA
from common import load, Scorer, split, hour, interp

d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t)
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64); ts = pd.to_datetime(t, format='%Y%m%d%H')


def feats(Xtr, ttr_, Xo, to_, ref):
    """Rasgos de dominio: anomalía horaria (clim GFS de `ref`) -> medias, desvíos y 8 PCs."""
    Xc = np.stack([Xtr[ref & (hour(ttr_) == k)].mean(0) for k in range(24)])
    A = lambda X, tt: (X - Xc[hour(tt)])
    At, Ao = A(Xtr, ttr_), A(Xo, to_)
    sd = At[ref].std((0, 1, 2))
    base = lambda Z: np.concatenate([(Z / sd).mean((1, 2)), (Z / sd).std((1, 2))], 1)
    pca = PCA(8, random_state=0).fit((At[ref] / sd).reshape(ref.sum(), -1))
    f = lambda Z: np.concatenate([base(Z), pca.transform((Z / sd).reshape(len(Z), -1))], 1)
    return f(At), f(Ao)


def iw(fit, Ft, Fo, alpha, clip=10.0):
    """Pesos p/(1-p) para las horas de `fit`, clasificador train(fit) vs objetivo (Fo)."""
    Xc = np.concatenate([Ft[fit], Fo]); yc = np.r_[np.zeros(fit.sum()), np.ones(len(Fo))]
    clf = LogisticRegression(C=0.1, max_iter=2000, class_weight='balanced').fit(Xc, yc)
    p = clf.predict_proba(Ft)[:, 1]; w = np.clip(p / (1 - p), 1 / clip, clip) ** alpha
    w[~fit] = 0; return w / w[fit].mean()


def mos(fit, w):
    P = np.zeros(sc.y.shape)
    for k in range(0, 24, 3):
        f = np.where(fit & (h == k))[0]; v = np.where(ev & (h == k))[0]; hv = h[ev] == k; ww = w[f] / w[f].mean()
        Af = np.concatenate([np.ones(G[f].shape[:3] + (1,)), G[f]], -1); Av = np.concatenate([np.ones(G[v].shape[:3] + (1,)), G[v]], -1)
        lam = 1e-3 * len(f); AtA = np.einsum('n,nijk,nijl->ijkl', ww, Af, Af) + lam * np.eye(5); AtA[..., 0, 0] -= lam
        P[hv] = np.stack([np.einsum('nijk,ijk->nij', Av, np.linalg.solve(AtA, np.einsum('n,nijk,nij->ijk', ww, Af, Y[f][..., q])[..., None])[..., 0]) for q in range(4)], -1)
    return sc(P)['score']


if __name__ == '__main__':
    for nom, fin in [('hueco 1 d (fin 15-jun)', '2024-06-16'), ('hueco 16 d (fin 31-may)', '2024-06-01')]:
        fit = trn & (ts < fin); edad = (pd.Timestamp(fin) - ts).days.values.astype(float); rec = np.exp(-edad / 60)
        Ft, Fo = feats(d['Xtr'], t, d['Xtr'][ev], t[ev], fit)
        out = [f'tau60:{mos(fit, rec):.4f}']
        for al in [0.5, 1.0]:
            W = iw(fit, Ft, Fo, al)
            ess = W[fit].sum() ** 2 / (W[fit] ** 2).sum() / fit.sum()
            out.append(f'iw{al}:{mos(fit, W):.4f} iw{al}*tau60:{mos(fit, W * rec):.4f} (ESS {ess:.2f})')
        print(f'{nom:26s}', ' | '.join(out), flush=True)
    if '--save' in sys.argv:   # objetivo = test, todo el train (P0)
        allm = np.ones(len(t), bool); Ft, Fo = feats(d['Xtr'], t, d['Xte'], d['tte'], allm)
        np.save('out/iw_test.npy', iw(allm, Ft, Fo, 1.0)); print('guardado out/iw_test.npy')
