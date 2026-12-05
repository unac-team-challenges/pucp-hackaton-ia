"""N2-todo (investigacion/30 §12): P0 del miembro ridge de campo completo. Ajusta con trn ∪ val (hasta el 30-jun),
λ por LOO solo con esos datos, predice el test (horas 3-horarias; las demás quedan en 0, como las mezclas) y guarda
out/ext_linc_{tag}_todo.npz (val = la val del miembro normal, como los demás _todo; test = P0).
Control: con TODO=0 reajusta solo con trn y debe reproducir la val de out/ext_linc_{tag}.npz.
gfd = GFS de las 00..21 UTC del día de la corrida WRF (como --day full de las redes) en vez de t, t−1, t−2.
Uso: python ext/ext_f_linc_todo.py gf3   (núcleo 15, 1 hilo)"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, split, hour, climatology, roll_mean, OUT

tag = sys.argv[1]; WIN = {'gf3': (0, 1, 2), 'gf3m': (0, 1, 2, -24, -72, -168), 'gf3m7': (0, 1, 2, -168), 'rbf3': (0, 1, 2), 'gfd': ()}[tag]
KERN = 'rbf' if tag.startswith('rbf') else 'lin'
TODO = os.environ.get('TODO', '1') == '1'
TAU = float(os.environ.get('TAU', 0)); SUF = f'_t{int(TAU)}' if TAU else ''   # como ext_f_linc.py
d = load(); trn, val, ev = split(d['ttr']); fit = trn | val if TODO else trn
X = np.concatenate([d['Xtr'], d['Xte']]); t = np.concatenate([d['ttr'], d['tte']]); h = hour(t); n0 = len(d['ttr'])
MEM = {w: roll_mean(X, t, w) for w in (24, 72, 168) if -w in WIN}
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[h[:n0][trn]]).std((0, 1, 2)).astype(np.float32)
GF = np.concatenate([np.load(f'{OUT}/tab_gfs_tr.npy'), np.load(f'{OUT}/tab_gfs_te.npy')]).astype(np.float32).transpose(0, 2, 3, 1)
LAM = 10.0 ** np.arange(-6, 1.1, 0.5)
app = np.where(np.r_[np.zeros(n0, bool), hour(d['tte']) % 3 == 0])[0] if TODO else np.where(ev)[0]
out = np.zeros((len(app), 70, 35, 4), np.float32); fit_i = np.where(fit)[0]
POS = {s: i for i, s in enumerate(t)}
first = np.r_[0, n0]   # no mezclar train y test al tomar t−1, t−2
for k in range(0, 24, 3):
    itr = fit_i[h[fit_i] == k]; iap = app[h[app] == k]
    lag = lambda ii, o: np.where(np.isin(ii - o, ii - o) & ((ii - o) >= first[(ii >= n0).astype(int)]), ii - o, ii)
    F = lambda ii: X[np.array([[POS.get(t[i][:8] + f'{3 * j:02d}', i) for j in range(8)] for i in ii])].reshape(len(ii), -1) if tag == 'gfd' else np.concatenate([X[lag(ii, o)].reshape(len(ii), -1) for o in WIN if o >= 0] + [MEM[-o][ii].reshape(len(ii), -1) for o in WIN if o < 0], 1)
    Ftr, Fap = F(itr), F(iap); mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6; p = Ftr.shape[1]
    Ftr, Fap = (Ftr - mu) / sd / np.sqrt(p), (Fap - mu) / sd / np.sqrt(p)
    Ytr = (d['Ytr'][itr] - clim[k]) / asd - GF[itr]
    DIA = pd.to_datetime(t[:n0], format='%Y%m%d%H'); r = np.sqrt(np.exp(-np.asarray((DIA[fit].max() - DIA[itr]).days, float) / TAU)).astype(np.float32) if TAU else np.ones(len(itr), np.float32)
    ym = np.einsum('n,n...->...', r ** 2, Ytr) / (r ** 2).sum(); Ytr = ((Ytr - ym) * r[:, None, None, None]).reshape(len(itr), -1, 4)
    Ftr = Ftr * r[:, None]; K = Ftr @ Ftr.T; Ke = Fap @ Ftr.T
    if KERN == 'rbf':   # igual que ext_f_linc.py: ancho = mediana de las distancias del ajuste
        sq = np.diag(K); D = sq[:, None] + sq[None] - 2 * K; s2 = np.median(D)
        K, Ke = np.exp(-D / s2), np.exp(-((Fap ** 2).sum(1)[:, None] + sq[None] - 2 * Ke) / s2)
    w, U = np.linalg.eigh(K); UY = np.einsum('ni,npv->ipv', U, Ytr)
    pred = np.zeros((len(iap), 70 * 35, 4), np.float32)
    for v in range(4):
        loo = [((((Ytr[..., v] - U @ ((w / (w + l))[:, None] * UY[..., v])) / (1 - (U ** 2) @ (w / (w + l)))[:, None]) ** 2).mean()) for l in LAM]
        l = LAM[int(np.argmin(loo))]; pred[..., v] = Ke @ (U @ (UY[..., v] / (w + l)[:, None]))
    out[h[app] == k] = clim[k] + (pred.reshape(-1, 70, 35, 4) + ym + GF[iap]) * asd
if TODO:
    te = np.zeros((len(d['tte']), 70, 35, 4), np.float32); te[hour(d['tte']) % 3 == 0] = out
    np.savez_compressed(f'{OUT}/ext_linc_{tag}{SUF}_todo.npz', val=np.load(f'{OUT}/ext_linc_{tag}{SUF}.npz')['val'], test=te)
    print(f'guardado out/ext_linc_{tag}_todo.npz; test medio (RH,T,U,V) {te[hour(d["tte"]) % 3 == 0].mean((0, 1, 2)).round(2).tolist()}')
else:
    if os.environ.get('GUARDAR') == '1':   # backtest (bt.sh): guarda la val de este corte
        np.savez_compressed(f'{OUT}/ext_linc_{tag}{SUF}.npz', val=out, test=np.zeros((1,), np.float32)); print(f'guardado ext_linc_{tag}{SUF}.npz (val)')
    else:
        ref = np.load(f'{OUT}/ext_linc_{tag}{SUF}.npz')['val']; print(f'control TODO=0: máx |dif| con la val guardada = {np.abs(out - ref).max():.2e}')
