"""v17: jurado con 8 semanas. Pesos NNLS por hora 3-horaria y variable (shrink 0.3) ajustados con los 4 exámenes del
backtest juntos (bt.sh: modelos con hueco de 15 días, como el test), aplicados a las versiones _todo de los miembros.
Antes los pesos salían de 2 semanas (16-30 jun). En bt_jurado.py, aprender de 6 semanas en vez de 2: +0,0031.
Sin ext_eof_ncl10 (no está en los exámenes; quitarlo cuesta −0,0003 en la val de junio).
POOL="1 2 3 4 5": exámenes de donde aprende el jurado (v18: 1-5, ~10 semanas; el 6 empeora, bt_miembros.py).
Guarda out/$NOMBRE.npz (p0_v17 por defecto; después: post_p14.py y envio.py).
TOP=k: poda; se queda con los k miembros de más peso medio y reajusta el jurado solo con ellos.
BENCH_BT: carpeta de los exámenes (por omisión out_bt; reproducir_v32.sh usa otra para no pisarla).
Uso: BENCH_OUT=<out con los _todo> [BENCH_BT=..] [POOL=..] [NOMBRE=..] [TOP=..] python arma_v17.py [extra ...]"""
import os, sys
import numpy as np
from scipy.optimize import nnls
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ext'))
from bt_eval import EX_TODOS, V16, miembro, d, t, h, climatology
from fus import Banco
from common import save_preds

MEM = V16 + sys.argv[1:]                                   # nombres del backtest
BAN = ['unet_nodoy' if n == 'unet_nodoy_s0' else n for n in MEM]   # nombres en el out de los _todo
POOL = [int(x) for x in os.environ.get('POOL', '1 2 3 4').split()]; NOMBRE = os.environ.get('NOMBRE', 'p0_v17')
E = []
for k in POOL:
    vs, ve, te = EX_TODOS[k]
    D = os.path.join(os.environ.get('BENCH_BT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out_bt')), str(k)); g = '_g' + te[4:8]
    ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    E.append((np.stack([miembro(D, n, g, ev, cl, asd) for n in MEM]), d['Ytr'][ev].astype(np.float32), h[ev]))


def jurado(E):
    M = len(E[0][0]); W = {}
    for v in range(4):
        for hh in range(0, 24, 3):
            A = np.concatenate([V[..., v][:, hv == hh].reshape(M, -1).T for V, Y, hv in E])
            y = np.concatenate([Y[..., v][hv == hh].reshape(-1) for V, Y, hv in E])
            w, _ = nnls(A.astype(np.float64), y.astype(np.float64))
            W[(hh, v)] = 0.7 * (w / w.sum() if w.sum() > 0 else np.ones(M) / M) + 0.3 / M
    return W


W = jurado(E)
TOP = int(os.environ.get('TOP', 0))
if TOP:   # poda: los TOP miembros de más peso medio, y el jurado de nuevo solo con ellos
    keep = np.sort(np.argsort(-np.mean([W[x] for x in W], 0))[:TOP])
    print('fuera:', ', '.join(BAN[i] for i in range(len(BAN)) if i not in keep))
    MEM, BAN = [MEM[i] for i in keep], [BAN[i] for i in keep]; E = [(V[keep], Y, hv) for V, Y, hv in E]; W = jurado(E)
B = Banco(BAN, test=True)
save_preds(NOMBRE, B.apply(W, B.V, B.hv), B.apply(W, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32)))
pm = np.mean([W[x] for x in W], 0)
print(NOMBRE, 'guardado. Exámenes', POOL, '. Peso medio por miembro:', ', '.join(f'{n} {p:.2f}' for n, p in sorted(zip(BAN, pm), key=lambda x: -x[1])))
