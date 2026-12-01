"""LightGBM por variable sobre el residuo Y - climatología_hora, features por píxel, submuestreo de filas."""
import argparse, json, os, time
import numpy as np
import lightgbm as lgb
from common import load, Scorer, split, hour, climatology, windows, interp, dem_feats, fmt, save_preds, OUT

p = argparse.ArgumentParser()
p.add_argument('--frac', type=float, default=0.08, help='fracción de filas (hora x píxel) de train')
p.add_argument('--trees', type=int, default=800)
p.add_argument('--name', default='lgbm')
a = p.parse_args()
t0 = time.time()
rng = np.random.default_rng(0)
d = load(); sc = Scorer(d)
trn, val, ev = split(d['ttr'])
ttr, tte = d['ttr'], d['tte']
clim = sc.clim
offs = (-3, 0, 3)


def gfs_interp(X, t):
    W = windows(X, t, offs)  # (n,3,17,13,4)
    return np.stack([interp(W[:, j], d) for j in range(3)], 1)  # (n,3,70,35,4)


Gtr, Gte = gfs_interp(d['Xtr'], ttr), gfs_interp(d['Xte'], tte)
gclim = climatology(Gtr[trn][:, 1], ttr[trn])
stat = dem_feats(d)  # (4,70,35)
R, C = np.meshgrid(np.arange(70), np.arange(35), indexing='ij')
NAMES = ([f'g{v}' for v in 'rtuv'] + [f'ga{v}' for v in 'rtuv'] + [f'dm3{v}' for v in 'rtuv'] + [f'dp3{v}' for v in 'rtuv']
         + [f'clim{v}' for v in 'rtuv'] + ['dem', 'slope', 'asp_s', 'asp_c', 'row', 'col', 'hour'])


def feats(G, t, idx, pix):
    """idx: índices de hora (n,), pix: índice plano de píxel (n,). -> (n, 27)"""
    r, c = pix // 35, pix % 35
    h = hour(t)[idx]
    g0 = G[idx, 1, r, c]
    return np.concatenate([g0, g0 - gclim[h, r, c], g0 - G[idx, 0, r, c], G[idx, 2, r, c] - g0, clim[h, r, c],
                           stat[:, r, c].T, np.stack([r, c, h], 1)], 1).astype(np.float32)


def all_rows(hidx):
    return np.repeat(hidx, 2450), np.tile(np.arange(2450), len(hidx))


itr = np.where(trn)[0]
n = int(a.frac * len(itr) * 2450)
ih = rng.choice(itr, n); ip = rng.integers(0, 2450, n)
Ftr = feats(Gtr, ttr, ih, ip)
Ytr_res = d['Ytr'][ih, ip // 35, ip % 35] - clim[hour(ttr)[ih], ip // 35, ip % 35]
iev = np.where(ev)[0]
Fev = feats(Gtr, ttr, *all_rows(iev))
ite3 = np.where(hour(tte) % 3 == 0)[0]
Fte = feats(Gte, tte, *all_rows(ite3))
print(f'filas train {len(Ftr)}  features {Ftr.shape[1]}  prep {time.time()-t0:.0f}s', flush=True)

Pev = np.zeros((len(iev), 70, 35, 4), np.float32)
Pte = np.zeros((len(tte), 70, 35, 4), np.float32)
climte = climatology(d['Ytr'][trn], ttr[trn])[hour(tte)]  # base del test = clim de trn (mismo modelo que val)
Pte[:] = climte
for v in range(4):
    m = lgb.LGBMRegressor(n_estimators=a.trees, learning_rate=0.05, num_leaves=63, min_child_samples=50,
                          subsample=0.8, subsample_freq=1, colsample_bytree=0.8, n_jobs=int(os.environ.get("NTHREADS", 12)), random_state=0, verbose=-1)
    m.fit(Ftr, Ytr_res[:, v], feature_name=NAMES)
    Pev[..., v] = clim[hour(ttr[iev])][..., v] + m.predict(Fev).reshape(len(iev), 70, 35)
    Pte[ite3, ..., v] += m.predict(Fte).reshape(len(ite3), 70, 35)
    top = np.argsort(m.feature_importances_)[::-1][:6]
    print(f'var {v} listo {time.time()-t0:.0f}s top: {[NAMES[i] for i in top]}', flush=True)

s = sc(Pev)
save_preds(a.name, Pev, Pte)  # shortcut: test solo tiene horas 3h con modelo; el resto queda en climatología
res = dict(name=a.name, args=vars(a), params=None, epoch_s=None, total_s=time.time() - t0, **s)
with open(f'{OUT}/results.jsonl', 'a') as f: f.write(json.dumps(res) + '\n')
print(fmt(a.name, s), f'total {time.time()-t0:.0f}s')
