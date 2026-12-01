"""Baselines: climatología, GFS bilineal, MOS lineal por píxel (dos variantes)."""
import time
import numpy as np
from common import load, Scorer, split, hour, climatology, interp, fmt, save_preds


def mos_fit_predict(Ftr, Ytr, Fpred_list, lam=1e-3):
    """Regresión lineal por píxel y variable. F: (n,70,35,k) con columna de unos; Y: (n,70,35,4)."""
    A = np.einsum('nhwk,nhwj->hwkj', Ftr, Ftr) + lam * np.eye(Ftr.shape[-1])
    B = np.einsum('nhwk,nhwv->hwkv', Ftr, Ytr)
    W = np.linalg.solve(A, B)  # (70,35,k,4)
    return [np.einsum('nhwk,hwkv->nhwv', Fp, W) for Fp in Fpred_list]


def feats(XI, t, mu, sd):
    n = len(XI)
    a = 2 * np.pi * hour(t) / 24
    hh = np.broadcast_to(np.stack([np.sin(a), np.cos(a)], 1)[:, None, None, :], (n, 70, 35, 2))
    return np.concatenate([(XI - mu) / sd, hh, np.ones((n, 70, 35, 1), np.float32)], -1).astype(np.float64)


if __name__ == '__main__':
    t0 = time.time()
    d = load(); sc = Scorer(d)
    trn, val, ev = split(d['ttr'])
    t, tte = d['ttr'], d['tte']
    XI, XIte = interp(d['Xtr'], d), interp(d['Xte'], d)
    clim = sc.clim
    print(fmt('climatologia', sc(clim[hour(t[ev])])))
    save_preds('clim', clim[hour(t[ev])], climatology(d['Ytr'], t)[hour(tte)])
    print(fmt('gfs_bilineal', sc(XI[ev])))

    # MOS 1: Y ~ GFS interp (4 vars) + sin/cos hora + 1, por píxel
    mu, sd = XI[trn].mean((0, 1, 2)), XI[trn].std((0, 1, 2))
    Ftr, Fev = feats(XI[trn], t[trn], mu, sd), feats(XI[ev], t[ev], mu, sd)
    (p,) = mos_fit_predict(Ftr, d['Ytr'][trn], [Fev])
    print(fmt('mos_pixel_raw', sc(p)), f'{time.time()-t0:.0f}s')

    # MOS 2: anomalía Y-clim_h ~ anomalía GFS (GFS - clim GFS_h) + 1, por píxel
    gclim = climatology(XI[trn], t[trn])
    def an(XI_, t_):
        n = len(XI_)
        return np.concatenate([(XI_ - gclim[hour(t_)]) / sd, np.ones((n, 70, 35, 1), np.float32)], -1).astype(np.float64)
    (pa,) = mos_fit_predict(an(XI[trn], t[trn]), d['Ytr'][trn] - clim[hour(t[trn])], [an(XI[ev], t[ev])])
    pa = pa + clim[hour(t[ev])]
    print(fmt('mos_pixel_anom', sc(pa)), f'{time.time()-t0:.0f}s')

    # Para test: reentrenar con todo train (feb-jun) y guardar predicciones de la variante mejor
    clim_all = climatology(d['Ytr'], t); gclim = climatology(XI, t)
    (pte,) = mos_fit_predict(an(XI, t), d['Ytr'] - clim_all[hour(t)], [an(XIte, tte)])
    save_preds('mos_anom', pa, pte + clim_all[hour(tte)])
    print(f'total {time.time()-t0:.0f}s')
