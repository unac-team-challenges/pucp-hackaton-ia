"""ext P15b. Ablación y hueco del stacking LightGBM. Conjunto de 5 miembros con versión de hueco (A normal, B _g0601).
Variantes de features: full | sin régimen z | sin miembros (solo media, dispersión, clim, dem, fila, col, hora) |
solo estáticas+hora (= corrección de sesgo por píxel·hora aprendida). Score GBM, NNLS, 50/50."""
import os, sys, numpy as np, pandas as pd, lightgbm as lgb
from scipy.optimize import nnls
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H'); hv = h[ev]
Y = d['Ytr'][ev].astype(np.float32); dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd); H1 = np.isin(dd, ud[:7])
N, I, J = Y.shape[:3]; ii, jj = np.meshgrid(np.arange(I), np.arange(J), indexing='ij')
S = lambda Q: 1 - (np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
CASE = os.environ.get('CASE', 'A')
fin, suf = ('2024-06-16', '') if CASE == 'A' else ('2024-06-01', '_g0601')
m_ = trn0 & (ts < fin); c = climatology(d['Ytr'][m_], t[m_]); asd = (d['Ytr'][m_] - c[h[m_]]).std((0, 1, 2)); cl = c[hv].astype(np.float32)
names = ['st_full_e2', 'starter_ens3', 'analog', 'eof'] if not suf else ['st_full_g0601', 'starter_g0601', 'analog_g0601', 'eof_g0601']
V = np.stack([np.load(f'{OUT}/{n}.npz')['val'].astype(np.float32) for n in names] + [cl + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd])
Xc = np.stack([d['Xtr'][m_][h[m_] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][m_] - Xc[h[m_]]).std((0, 1, 2))
z = ((d['Xtr'][ev] - Xc[hv]) / xs).mean((1, 2)).astype(np.float32)
B = np.zeros_like(Y)
for fit, app in [(H1, ~H1), (~H1, H1)]:
    for v in range(4):
        for k in range(0, 24, 3):
            f, ap = fit & (hv == k), app & (hv == k); w, _ = nnls(V[..., v][:, f].reshape(len(V), -1).T, Y[f, ..., v].ravel()); w = w / w.sum()
            B[ap, ..., v] = np.tensordot(0.7 * w + 0.3 / len(V), V[..., v][:, ap], 1)
def feats(v, m, var):
    Vm = V[..., v][:, m]; mu = Vm.mean(0); n = m.sum(); bc = lambda a: np.broadcast_to(a, (n, I, J)).reshape(-1, 1)
    cols = [bc(d['dem']), bc(ii), bc(jj), np.repeat(hv[m], I * J)[:, None], cl[m][..., v].reshape(-1, 1)]
    if var != 'estáticas': cols += [mu.reshape(-1, 1), Vm.std(0).reshape(-1, 1)]
    if var in ('full', 'sin z'): cols += [(Vm - mu).reshape(len(V), -1).T]
    if var == 'full': cols += [np.repeat(z[m], I * J, axis=0)]
    return np.concatenate(cols, 1).astype(np.float32), mu.reshape(-1)
prm = dict(objective='l2', learning_rate=0.05, num_leaves=63, min_data_in_leaf=500, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=10, num_threads=1, verbose=-1)
print(f'caso {CASE}: media {S(V.mean(0)):.4f} NNLS {S(B):.4f}', flush=True)
for var in sys.argv[1:]:
    rng = np.random.default_rng(0); P = V.mean(0).copy()
    for v in range(4):
        for fit, app in [(H1, ~H1), (~H1, H1)]:
            F, mu = feats(v, fit, var); y = Y[fit][..., v].reshape(-1) - mu; s = rng.random(len(y)) < 0.15
            b = lgb.train(prm, lgb.Dataset(F[s], y[s]), num_boost_round=300)
            Fa, mua = feats(v, app, var); P[app, ..., v] = (mua + b.predict(Fa, num_threads=1)).reshape(app.sum(), I, J)
    r = lambda Q: np.round(np.sqrt(((Q - Y) ** 2).mean((0, 1, 2))) / C_TEST, 3)
    print(f'  {var:10s} GBM {S(P):.4f} | 50/50 {S(0.5 * P + 0.5 * B):.4f} ({S(0.5 * P + 0.5 * B) - S(B):+.4f}) | ratio 50/50 {r(0.5 * P + 0.5 * B)} NNLS {r(B)}', flush=True)
