"""ext P15. Stacking no lineal agrupando píxeles: LightGBM por variable, objetivo = WRF − media de miembros,
features = predicciones de los 10 miembros R10 (de esa variable) − media, media, dispersión entre miembros, clim, dem,
fila, columna, hora, régimen GFS (z de RH, T, U, V del dominio). CV por semanas (ajuste en una, aplicación en otra);
ajuste con 15 % de píxeles al azar. Comparar con NNLS hora+var (0.4814) y combinar 50/50 con él."""
import os, numpy as np, lightgbm as lgb
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn, val, ev = split(d['ttr']); htr = hour(d['ttr']); hv = htr[ev]; Y = d['Ytr'][ev].astype(np.float32)
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2)); cl = clim[hv].astype(np.float32)
R10 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2'.split()
V = np.stack([(cl + np.load(f'{OUT}/tab_mos_t60_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd) if n == 'mos_h_t60' else np.load(f'{OUT}/{n}.npz')['val'].astype(np.float32) for n in R10])
Xc = np.stack([d['Xtr'][trn][htr[trn] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn] - Xc[htr[trn]]).std((0, 1, 2))
z = ((d['Xtr'][ev] - Xc[hv]) / xs).mean((1, 2)).astype(np.float32)
dd = np.array([k[:8] for k in d['ttr'][ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
N, I, J = Y.shape[:3]; ii, jj = np.meshgrid(np.arange(I), np.arange(J), indexing='ij')
def feats(v, m):
    Vm = V[..., v][:, m]; mu = Vm.mean(0); n = m.sum()
    cols = [(Vm - mu).reshape(len(V), -1).T, mu.reshape(-1, 1), Vm.std(0).reshape(-1, 1), cl[m][..., v].reshape(-1, 1),
            np.broadcast_to(d['dem'], (n, I, J)).reshape(-1, 1), np.broadcast_to(ii, (n, I, J)).reshape(-1, 1), np.broadcast_to(jj, (n, I, J)).reshape(-1, 1),
            np.repeat(hv[m], I * J)[:, None], np.repeat(z[m], I * J, axis=0)]
    return np.concatenate(cols, 1).astype(np.float32), mu.reshape(-1)
rng = np.random.default_rng(0); P = V.mean(0).copy()
prm = dict(objective='l2', learning_rate=0.05, num_leaves=63, min_data_in_leaf=500, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=10, num_threads=1, verbose=-1)
for v in range(4):
    for fit, app in [(H1, ~H1), (~H1, H1)]:
        F, mu = feats(v, fit); y = Y[fit][..., v].reshape(-1) - mu; s = rng.random(len(y)) < 0.15
        b = lgb.train(prm, lgb.Dataset(F[s], y[s]), num_boost_round=int(os.environ.get('NR', 300)))
        Fa, mua = feats(v, app); P[app, ..., v] = (mua + b.predict(Fa, num_threads=1)).reshape(app.sum(), I, J)
    print('var', v, 'hecho', flush=True)
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
B = np.load(f'{OUT}/ext_r10cv.npz')['val'].astype(np.float32)
print(f'media simple {S(V.mean(0)):.4f} | NNLS hora+var {S(B):.4f} | GBM {S(P):.4f} | 50/50 GBM+NNLS {S(0.5 * P + 0.5 * B):.4f}')
print('ratio GBM', np.round(np.sqrt(((P - Y) ** 2).mean((0, 1, 2))) / C_TEST, 3), 'NNLS', np.round(np.sqrt(((B - Y) ** 2).mean((0, 1, 2))) / C_TEST, 3))
np.savez_compressed(f'{OUT}/ext_stack_gbm_cv.npz', val=P)
