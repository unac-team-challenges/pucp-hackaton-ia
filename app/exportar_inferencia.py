"""Exporta a models/inferencia_v10a.npz lo que `app/pronosticar.py` necesita para predecir con un GFS nuevo, y
comprueba que reproduce las predicciones del test de Kaggle de cada miembro que viaja.

Se corre UNA vez, con la data oficial en data/ (train.npz, test.npz, static.npz). Reproduce, sin cambios:
  - train_nn.py: mu_x, sd_x, clim y anom_sd sobre trn (18-feb..15-jun), los mismos en las 7 redes `_todo`;
  - tablas.py con TODO=1: MOS por píxel y hora ajustado con todo el train (TAU=0 para las redes, TAU=60 para el
    miembro mos_h_t60), normalización de las tablas físicas y la climatología del GFS de trn.
Solo guarda estadísticas y coeficientes (ningún dato del WRF ni del GFS por hora).

Comprobación (si BENCH_OUT apunta a las predicciones guardadas, p. ej. el paquete out/ de la v10a):
  max |pronosticar - out/<red>_todo.npz['test']| por miembro, en el test completo.
Uso:  BENCH_OUT=/ruta/out python app/exportar_inferencia.py   (BENCH_OUT necesita ext_tab_stk_tr.npy para ext_eof_ncl10)
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

APP = Path(__file__).resolve().parent
os.environ.setdefault('BENCH_DATA', str(APP.parent / 'data'))
assert not os.environ.get('TRN_END'), 'exportar sin TRN_END: los pesos _todo usan trn hasta el 15-jun'
sys.path.insert(0, str(APP))
import pronosticar as pr  # noqa: E402
from common import load, split, hour, climatology, interp  # noqa: E402

d = load(); trn, val, ev = split(d['ttr']); ttr = d['ttr']; htr = hour(ttr)
st = dict(dem=d['dem'], glat=d['glat'], glon=d['glon'], wlat=d['wlat'], wlon=d['wlon'])
P = {}
# train_nn.py (float32, igual que allí)
P['mu_x'] = d['Xtr'][trn].mean((0, 1, 2)); P['sd_x'] = d['Xtr'][trn].std((0, 1, 2))
P['clim'] = climatology(d['Ytr'][trn], ttr[trn])
P['anom_sd'] = (d['Ytr'][trn] - P['clim'][htr[trn]]).std((0, 1, 2))
# tablas.py (float64, igual que allí)
Gtr = interp(d['Xtr'], d).astype(np.float64)
Ftr = pr.fisica(Gtr, ttr, st)
P['fis_clim'] = np.stack([Ftr[trn][htr[trn] == k, :4].mean(0) for k in range(24)])
Ftr[:, :4] -= P['fis_clim'][htr]
P['Xc'] = np.stack([d['Xtr'][trn][htr[trn] == k].mean(0) for k in range(24)])
reg = (d['Xtr'] - P['Xc'][htr]).mean((1, 2))
Ftr = np.concatenate([Ftr, np.broadcast_to(reg[:, :, None, None], (len(ttr), 4, 70, 35))], 1)
P['fis_mu'] = Ftr[trn].mean((0, 2, 3), keepdims=True)[0]; P['fis_sd'] = Ftr[trn].std((0, 2, 3), keepdims=True)[0]
del Ftr
Y = d['Ytr'].astype(np.float64); clim64 = P['clim'].astype(np.float64)
P['asd_tab'] = (Y[trn] - clim64[htr[trn]]).std((0, 1, 2))


def coeficientes(tau):
    """beta (24,70,35,5,4) de tablas.py::fit_pred con TODO=1: todo el train, ridge 1e-3·n, recencia exp(-edad/tau)."""
    ts = pd.to_datetime(ttr, format='%Y%m%d%H'); edad = (ts.max() - ts).days.values.astype(float)
    W = np.exp(-edad / tau) if tau else np.ones(len(ttr))
    beta = np.zeros((24, 70, 35, 5, 4))
    for k in range(24):
        f = np.where(htr == k)[0]; Af = pr.diseño(Gtr[f]); lam = 1e-3 * len(f); w = W[f] / W[f].mean()
        AtA = np.einsum('n,nijk,nijl->ijkl', w, Af, Af) + lam * np.eye(5); AtA[..., 0, 0] -= lam
        for v in range(4):
            beta[k, ..., v] = np.linalg.solve(AtA, np.einsum('n,nijk,nij->ijk', w, Af, Y[f, ..., v])[..., None])[..., 0]
    return beta


P['beta_todo'], P['beta_t60_todo'] = coeficientes(0), coeficientes(60)
# rango de la entrada en train (aviso "fuera de lo visto" en el producto)
P['Xp01'], P['Xp99'] = np.percentile(d['Xtr'], [1, 99], axis=0).astype(np.float32)
dst = pr.MODELS / 'inferencia_v10a.npz'
np.savez_compressed(dst, **P)
print('guardado', dst, f'{dst.stat().st_size / 1e6:.1f} MB', {k: v.shape for k, v in P.items()})
del Gtr


def factores_eof(ncl, npx=80, npy=20, lam=0.1):
    """micro_estad.py / ext/ext_f_eof.py --model eof con TODO=1 (hp 80,20,0.1; rezagos 3 y 6 h): por hora UTC k, PCA del
    GFS y del WRF con las horas a ±3 h de k de todo el train y ridge entre ambos. Predicción = my + (F − mx)·Kx·Uy.
    ncl > 0: objetivo (1+λ)·Y − λ·M con M = out/ext_tab_stk_tr.npy (ext_eof_ncl10)."""
    Ya = ((d['Ytr'] - clim64[htr]) / P['asd_tab']).reshape(len(ttr), -1)
    if ncl:
        M = np.load(f"{os.environ['BENCH_OUT']}/ext_tab_stk_tr.npy").astype(np.float64).transpose(0, 2, 3, 1).reshape(len(ttr), -1)
        Ya = Ya + ncl * (Ya - M)
    Ftr = pr.feats_eof(d['Xtr'], ttr, P['Xc'], P['eof_xs'])
    E = {k: [] for k in ('mx', 'Kx', 'my', 'Uy')}
    for k in range(24):
        it = np.where(np.minimum((htr - k) % 24, (k - htr) % 24) <= 3)[0]
        mx = Ftr[it].mean(0); Ux = np.linalg.svd(Ftr[it] - mx, full_matrices=False)[2][:npx]
        my = Ya[it].mean(0); Uy = np.linalg.svd(Ya[it] - my, full_matrices=False)[2][:npy]
        Zx, Zy = (Ftr[it] - mx) @ Ux.T, (Ya[it] - my) @ Uy.T
        B = np.linalg.solve(Zx.T @ Zx + lam * len(it) * np.eye(npx), Zx.T @ Zy)
        for n, v in zip(E, (mx, Ux.T @ B, my, Uy)): E[n].append(v)
    return {n: np.stack(v) for n, v in E.items()}


P['eof_xs'] = (d['Xtr'][trn] - P['Xc'][htr[trn]]).std((0, 1, 2))
E = {}
for m, ncl in (('eof', 0), ('ext_eof_ncl10', 1.0)):
    E.update({f'{m}__{n}': v for n, v in factores_eof(ncl).items()})
E['eof_xs'] = P['eof_xs']
dst_e = pr.MODELS / 'eof_v10a.npz'
np.savez_compressed(dst_e, **{k: v.astype(np.float32) for k, v in E.items()})   # float32: ~50 MB en vez de ~100
print('guardado', dst_e, f'{dst_e.stat().st_size / 1e6:.1f} MB')

# ---------------------------------------------------------------- comprobación contra Kaggle
OUT = os.environ.get('BENCH_OUT')
if OUT:
    import torch
    torch.set_num_threads(int(os.environ.get('NTHREADS', 2)))
    P = pr.parametros(); X, t = d['Xte'], d['tte']
    M, tab = pr.miembros(X, t, st, P)
    print('horas del test sin sus 00 UTC:', int((~tab['ok']).sum()))
    for m in pr.VIAJAN:
        if m == 'mos_h_t60':   # como ext/fus.py::Banco
            ref = P['clim'][hour(t)] + np.load(f'{OUT}/tab_mos_t60_todo_te.npy').astype(np.float32).transpose(0, 2, 3, 1) * P['anom_sd']
        else:   # redes y eof: sus predicciones _todo del test
            ref = np.load(f'{OUT}/{m}_todo.npz')['test']
        dif = np.abs(M[m] - ref).max((0, 1, 2))
        print(f'{m:14s} max |producto - Kaggle| (RH,T,U,V) = {np.round(dif, 5).tolist()}')
