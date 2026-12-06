"""LightGBM ampliado (miembro nuevo): por variable, un LightGBM que corrige al GFS píxel a píxel, entrenado con el
train del corte (todas las horas, 1/SUB de los píxeles). A diferencia de ext_bosque_tab.py (investigacion/32 §3), no
usa las tablas de los otros miembros (por eso era redundante) sino lo que funcionó en las redes:
  GFS bilineal (4 var, hora t) + GFS del día de la corrida (00..21 UTC, 8 × 4, como --day full) + memoria lenta
  (medias del GFS de 24 h, 3, 7 y 14 días, como --roll) + contexto 5x5 (4 var) + hora + relieve + fila + columna.
Objetivo: anomalía del WRF − anomalía del GFS (como res_bgfs). Todo en anomalía/ASD de la clim del ajuste.
Corte por entorno (como bt.sh): VAL_START/VAL_END/TRN_END, BENCH_OUT.
  python ext/ext_lgb.py [nombre]          -> OUT/nombre.npz {'val'}            (ajuste trn)
  TODO=1 python ext/ext_lgb.py [nombre]   -> OUT/nombre_todo.npz {'val','test'} (ajuste trn ∪ val; val = la del normal)
NT hilos (10), SUB (6), NR rondas (400). BASE=1: primero una regresión lineal con las mismas
entradas (extrapola) y el LightGBM corrige lo que queda: los árboles solos fallan en T de junio, más frío que todo el
train (linear_tree empeoró: ex. 3 T 0,851 → 0,878)."""
import os, sys, time
import numpy as np, lightgbm as lgb
from scipy.ndimage import uniform_filter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, split, hour, climatology, roll_mean, interp, OUT, C_TEST

NAME = sys.argv[1] if len(sys.argv) > 1 else 'ext_lgb'
TODO = os.environ.get('TODO') == '1'
NT, SUB, NR = int(os.environ.get('NT', 10)), int(os.environ.get('SUB', 6)), int(os.environ.get('NR', 400))
P = dict(objective='l2', learning_rate=0.05, num_leaves=63, min_data_in_leaf=2000, feature_fraction=0.8,
         bagging_fraction=0.7, bagging_freq=1, lambda_l2=10.0, num_threads=NT, verbose=-1, seed=0)
BASE = os.environ.get('BASE') == '1'
t0 = time.time()
d = load(); trn, val, ev = split(d['ttr']); n0 = len(d['ttr'])
fit = trn | val if TODO else trn
X = np.concatenate([d['Xtr'], d['Xte']]); t = np.concatenate([d['ttr'], d['tte']]); h = hour(t); N, NP = len(t), 70 * 35
cl = climatology(d['Ytr'][fit], d['ttr'][fit]); asd = (d['Ytr'][fit] - cl[h[:n0][fit]]).std((0, 1, 2)).astype(np.float32)
an = lambda G, c: ((G - c) / asd).astype(np.float32)
Ga = an(interp(X, d), cl[h])
CTX = uniform_filter(Ga, size=(1, 5, 5, 1), mode='nearest').reshape(N, NP, 4)
R = [an(interp(roll_mean(X, t, w), d), cl.mean(0)).reshape(N, NP, 4) for w in (24, 72, 168, 336)]   # memoria lenta
Ga = Ga.reshape(N, NP, 4)
POS = {s: i for i, s in enumerate(t)}
DIA = np.array([[POS.get(s[:8] + f'{3 * j:02d}', i) for j in range(8)] for i, s in enumerate(t)])   # día de la corrida
fila, col = np.divmod(np.arange(NP), 35); dem = d['dem'].reshape(-1)
Ya = ((d['Ytr'] - cl[h[:n0]]) / asd).astype(np.float32).reshape(n0, NP, 4)


def F(ti, pi):   # una fila por (tiempo, píxel)
    return np.concatenate([Ga[ti, pi], Ga[DIA[ti], pi[:, None]].reshape(len(ti), -1), CTX[ti, pi]] + [r[ti, pi] for r in R]
                          + [np.stack([h[ti] / 24, dem[pi] / 1000, fila[pi] / 70, col[pi] / 35], 1).astype(np.float32)], 1)


rng = np.random.default_rng(0)
itr = np.where(fit)[0]; m = rng.random((len(itr), NP)) < 1 / SUB
ti, pi = np.repeat(itr, NP)[m.ravel()], np.tile(np.arange(NP), len(itr))[m.ravel()]
Xt = F(ti, pi)
iap = np.where(np.r_[np.zeros(n0, bool), hour(d['tte']) % 3 == 0])[0] if TODO else np.where(ev)[0]
ta, pa = np.repeat(iap, NP), np.tile(np.arange(NP), len(iap))
Xa = F(ta, pa); out = np.zeros((len(iap), NP, 4), np.float32)
for v in range(4):
    y = Ya[ti, pi, v] - Ga[ti, pi, v]; bt = ba = 0
    if BASE:   # ridge chica sobre las mismas entradas (con constante)
        A = np.c_[Xt, np.ones(len(Xt), np.float32)].astype(np.float64)
        c = np.linalg.solve(A.T @ A + 1.0 * np.eye(A.shape[1]), A.T @ y); del A
        bt, ba = np.c_[Xt, np.ones(len(Xt))] @ c, np.c_[Xa, np.ones(len(Xa))] @ c
    bst = lgb.train(P, lgb.Dataset(Xt, y - bt), NR)
    out[..., v] = Ga[iap][..., v] + (ba + bst.predict(Xa, num_threads=NT)).reshape(len(iap), NP)
    print(f'  var {v} lista ({time.time() - t0:.0f} s)', flush=True)
phys = (cl[h[iap]] + out.reshape(-1, 70, 35, 4) * asd).astype(np.float32)
if TODO:
    te = np.zeros((len(d['tte']), 70, 35, 4), np.float32); te[hour(d['tte']) % 3 == 0] = phys
    np.savez_compressed(f'{OUT}/{NAME}_todo.npz', val=np.load(f'{OUT}/{NAME}.npz')['val'], test=te)
    print(f'{NAME}_todo guardado; test medio (RH,T,U,V) {phys.mean((0, 1, 2)).round(2).tolist()}')
else:
    np.savez_compressed(f'{OUT}/{NAME}.npz', val=phys, test=np.zeros((1,), np.float32))
    s = 1 - (np.sqrt(((phys.astype(np.float64) - d['Ytr'][ev]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    print(f'{NAME}: score {s:.4f} ({time.time() - t0:.0f} s)')
