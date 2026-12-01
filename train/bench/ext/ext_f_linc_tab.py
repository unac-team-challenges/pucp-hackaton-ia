"""N4 (investigacion/30 §12): tablas tab_linc{,_g0601,_todo}_tr/_te.npy (formato tab_*: (n,4,70,35) float16, anomalía/ASD
del corte) para usar la ridge de campo completo (N2, linc_gf3) como BASE de las redes (--base linc) o como entrada.
Las 24 horas (las redes entrenan con todas). Filas del ajuste: fuera de pliegue por bloques de 7 días (con λ ≈ 0 la ridge
interpola dentro de la muestra y dejaría a la red sin residuo). Filas fuera del ajuste y test: ajuste completo.
λ fijo 1e-3 (el LOO de N2 elige ≤ 1e-3 y da lo mismo). Cortes: normal (trn), _g0601 (trn < 1-jun), _todo (trn ∪ val,
en unidades de trn normal, como tab_mos_t60_todo). Control: el score de la val de la tabla normal ≈ linc_gf3 (0.3817).
Uso: python ext/ext_f_linc_tab.py   (núcleo 15, 1 hilo; ~10 min)"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, split, hour, climatology, OUT, C_TEST

d = load(); trn, val, ev = split(d['ttr']); n0 = len(d['ttr']); LAM = 1e-3; WIN = (0, 1, 2)
X = np.concatenate([d['Xtr'], d['Xte']]); t = np.concatenate([d['ttr'], d['tte']]); h = hour(t)
GF = np.concatenate([np.load(f'{OUT}/tab_gfs_tr.npy'), np.load(f'{OUT}/tab_gfs_te.npy')]).astype(np.float32).transpose(0, 2, 3, 1)
clim_n = climatology(d['Ytr'][trn], d['ttr'][trn]); asd_n = (d['Ytr'][trn] - clim_n[h[:n0][trn]]).std((0, 1, 2)).astype(np.float32)
GFP = clim_n[h] + GF * asd_n                                    # GFS bilineal en unidades físicas
day = pd.to_datetime(t, format='%Y%m%d%H').normalize()
start = np.r_[0, n0]; lag = lambda ii, o: np.where(ii - o >= start[(ii >= n0).astype(int)], ii - o, ii)   # no cruzar train/test
feat = lambda ii: np.concatenate([X[lag(ii, o)].reshape(len(ii), -1) for o in WIN], 1)


def fitpred(itr, iap, cl, asd):
    Ftr, Fap = feat(itr), feat(iap); mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6; p = Ftr.shape[1]
    Ftr, Fap = (Ftr - mu) / sd / np.sqrt(p), (Fap - mu) / sd / np.sqrt(p)
    Y = ((d['Ytr'][itr] - GFP[itr]) / asd).reshape(len(itr), -1); ym = Y.mean(0)
    a = np.linalg.solve(Ftr @ Ftr.T + LAM * np.eye(len(itr)), Y - ym)
    return ((Fap @ Ftr.T) @ a + ym).reshape(-1, 70, 35, 4) * asd + GFP[iap] - cl[h[iap]]   # anomalía física sobre cl


for suf, fit, unit in (('', trn, trn), ('_g0601', trn & (d['ttr'] < '2024060100'), trn & (d['ttr'] < '2024060100')), ('_todo', trn | val, trn)):
    cl = climatology(d['Ytr'][unit], d['ttr'][unit]); asd = (d['Ytr'][unit] - cl[h[:n0][unit]]).std((0, 1, 2)).astype(np.float32)
    A = np.zeros((len(t), 70, 35, 4), np.float32); fi = np.where(fit)[0]
    blk = ((day[fi] - day[fi].min()).days // 7).values
    for k in range(24):
        rest = np.r_[np.where(~fit[:n0] & (h[:n0] == k))[0], n0 + np.where(h[n0:] == k)[0]]
        fk = fi[h[fi] == k]; bk = blk[h[fi] == k]
        A[rest] = fitpred(fk, rest, cl, asd)
        for b in np.unique(bk): A[fk[bk == b]] = fitpred(fk[bk != b], fk[bk == b], cl, asd)
    T = (A / asd).transpose(0, 3, 1, 2).astype(np.float16)
    np.save(f'{OUT}/tab_linc{suf}_tr.npy', T[:n0]); np.save(f'{OUT}/tab_linc{suf}_te.npy', T[n0:])
    e = A[:n0][ev] + cl[h[:n0][ev]]; r = np.sqrt(((e - d['Ytr'][ev]) ** 2).mean((0, 1, 2)))
    o = A[:n0][fit & (h[:n0] % 3 == 0)] + cl[h[:n0][fit & (h[:n0] % 3 == 0)]]; ro = np.sqrt(((o - d['Ytr'][fit & (h[:n0] % 3 == 0)]) ** 2).mean((0, 1, 2)))
    print(f'tab_linc{suf}: val {1 - (r / C_TEST).mean():.4f} | OOF del ajuste (3-horario) {1 - (ro / C_TEST).mean():.4f}', flush=True)
