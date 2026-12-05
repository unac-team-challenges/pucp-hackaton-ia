"""N2 (investigacion/30 §12): ridge de campo GFS completo por hora 3-horaria (técnica 1 de agentes/A8, Vicuña: +0.001 LB
solo a las 00 UTC). Entrada: las 17×13×4 casillas del GFS (y opcionalmente t−1, t−2), estandarizadas con trn y
divididas por √p. Forma dual (n días × n días). λ por variable con dejar-uno-fuera analítico, solo con el train.
Objetivos: 'cl' = anomalía sobre la climatología; 'gf' = residuo sobre el GFS bilineal (tab_gfs, como Vicuña).
Guarda out/ext_linc_{obj}{w}{,_g0601}.npz (val = filas ev) y mide: sola, a las 00 UTC frente a v9, y como miembro de v9.
Uso: python ext/ext_f_linc.py   (núcleo 15, 1 hilo)"""
import os
import numpy as np, pandas as pd
from fus import Banco, R12, f2, mide, OUT
from common import hour, roll_mean

R8 = [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
V9 = R8 + ['res_full_s0:res_full_s0_g0601']
B = Banco(V9); d = B.d; h = hour(d['ttr']); X = d['Xtr']; LAM = 10.0 ** np.arange(-6, 1.1, 0.5)
_asdn = (d['Ytr'][B.trn] - B.clim[h[B.trn]]).std((0, 1, 2)).astype(np.float32)
VAR = {'gf3': ('gf', (0, 1, 2)), 'gf3m': ('gf', (0, 1, 2, -24, -72, -168)), 'gf3m7': ('gf', (0, 1, 2, -168)), 'gf3h': ('gf', (0, 1, 2), 1), 'rbf3': ('gf', (0, 1, 2), 0, 'rbf'), 'gf5f': ('gf', (2, 1, 0, -1, -2)), 'gf5fh': ('gf', (2, 1, 0, -1, -2), 1), 'ms3': ('ms', (0, 1, 2))}
MEM = {w: roll_mean(X, d['ttr'], w) for w in (24, 72, 168) if any(-w in v[1] for v in VAR.values())}   # memoria lenta (AlpaCoin): media de las últimas w horas
MS = {True: np.load(f'{OUT}/tab_mos_t60_tr.npy', mmap_mode='r'), False: np.load(f'{OUT}/tab_mos_t60_g0601_tr.npy', mmap_mode='r')}   # en ASD del corte
GF = np.load(f'{OUT}/tab_gfs_tr.npy', mmap_mode='r')   # anomalía/ASD de trn normal -> se pasa a físico
TAU = float(os.environ.get('TAU', 0)); SUF = f'_t{int(TAU)}' if TAU else ''   # TAU>0: peso exp(-edad/TAU), edad = días hasta el fin del corte
DIA = pd.to_datetime(d['ttr'], format='%Y%m%d%H')
def rec(trn, itr):   # √peso por fila (ridge ponderado = filas escaladas)
    if not TAU: return np.ones(len(itr), np.float32)
    return np.sqrt(np.exp(-np.asarray((DIA[trn].max() - DIA[itr]).days, float) / TAU)).astype(np.float32)


def ridge(trn, obj, win, pool=0, kern='lin'):
    asd = (d['Ytr'][trn] - (B.clim if trn is B.trn else B.clim_g)[h[trn]]).std((0, 1, 2)).astype(np.float32)
    cl = B.clim if trn is B.trn else B.clim_g
    ev = np.where(B.ev)[0]; out = np.zeros((len(ev), 70, 35, 4), np.float32); lam_el = []
    for k in range(0, 24, 3):
        itr = np.where(trn & (np.minimum((h - k) % 24, (k - h) % 24) <= pool))[0]; iev = ev[h[ev] == k]   # pool = horas vecinas
        F = lambda ii: np.concatenate([X[np.clip(ii - o, 0, len(X) - 1)].reshape(len(ii), -1) for o in win if abs(o) < 24]
                                      + [MEM[-o][ii].reshape(len(ii), -1) for o in win if o <= -24], 1)   # |o| < 24: X en t−o (o < 0 = hora futura, NO causal); o ≤ −24: memoria
        Ftr, Fev = F(itr), F(iev); mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
        Ftr, Fev = (Ftr - mu) / sd / np.sqrt(Ftr.shape[1]), (Fev - mu) / sd / np.sqrt(Ftr.shape[1])
        base = lambda ii: ((B.clim[h[ii]] + GF[ii].astype(np.float32).transpose(0, 2, 3, 1) * _asdn - cl[h[ii]]) / asd if obj == 'gf' else MS[trn is B.trn][ii].astype(np.float32).transpose(0, 2, 3, 1) if obj == 'ms' else 0)   # ms: residuo sobre el MOS t60 del corte   # GFS bilineal en unidades de este corte
        Ytr = (d['Ytr'][itr] - cl[h[itr]]) / asd - base(itr); r = rec(trn, itr); ym = np.einsum('n,n...->...', r ** 2, Ytr) / (r ** 2).sum()
        Ytr = ((Ytr - ym) * r[:, None, None, None]).reshape(len(itr), -1, 4); Ftr = Ftr * r[:, None]
        K, Ke = Ftr @ Ftr.T, Fev @ Ftr.T
        if kern == 'rbf':   # núcleo RBF con ancho = mediana de las distancias del train
            sq = np.diag(K); D = sq[:, None] + sq[None] - 2 * K; s2 = np.median(D)
            K, Ke = np.exp(-D / s2), np.exp(-((Fev ** 2).sum(1)[:, None] + sq[None] - 2 * Ke) / s2)
        w, U = np.linalg.eigh(K); UY = np.einsum('ni,npv->ipv', U, Ytr)
        pred = np.zeros((len(iev), 70 * 35, 4), np.float32)
        for v in range(4):
            loo = []
            for lam in LAM:   # LOO analítico: e_i / (1 − H_ii), H = K (K + λI)^−1
                f = w / (w + lam); Hd = (U ** 2) @ f; fit = U @ (f[:, None] * UY[..., v])
                loo.append((((Ytr[..., v] - fit) / (1 - Hd)[:, None]) ** 2).mean())
            lam = LAM[int(np.argmin(loo))]; lam_el.append(lam)
            alpha = U @ (UY[..., v] / (w + lam)[:, None]); pred[..., v] = Ke @ alpha
        out[h[ev] == k] = cl[k] + (pred.reshape(-1, 70, 35, 4) + ym + base(iev)) * asd
    return out, lam_el


s0, c0 = mide(B, f2(B)); print(f'v9 (R8 + res_full) F2 + P14: sin {s0:.4f} con {c0:.4f}', flush=True)
F9 = f2(B); m0 = B.hv == 0
import sys
for tag in sys.argv[1:] or VAR:
    obj, win, *ex = VAR[tag]
    if True:
        nom = f'ext_linc_{tag}{SUF}'
        Pv, lv = ridge(B.trn, obj, win, *ex); Pg, lg = ridge(B.trn_g, obj, win, *ex)
        np.savez_compressed(f'{OUT}/{nom}.npz', val=Pv); np.savez_compressed(f'{OUT}/{nom}_g0601.npz', val=Pg)
        s00 = lambda P, Q: (B.score(P, m0), B.score(Q, m0))
        print(f'{nom}: sola sin {B.score(Pv):.4f} con {B.score(Pg):.4f} | 00 UTC sola {s00(Pv, Pg)[0]:.4f}/{s00(Pv, Pg)[1]:.4f}'
              f' v9 {s00(F9["sin"], F9["con"])[0]:.4f}/{s00(F9["sin"], F9["con"])[1]:.4f} | λ (min, mediana, max) {np.min(lv):.0e} {np.median(lv):.0e} {np.max(lv):.0e}', flush=True)
        Bn = Banco(V9 + [nom]); s, c = mide(Bn, f2(Bn)); del Bn
        print(f'   v9 + {nom}: sin {s:.4f} ({s - s0:+.4f}) con {c:.4f} ({c - c0:+.4f})', flush=True)
