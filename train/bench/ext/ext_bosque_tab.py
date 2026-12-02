"""Bosque tabular (investigacion/32_bosque_apilado.md §3): miembro nuevo = LightGBM por variable entrenado en el TRAIN
(~110 días, las 24 h) sobre tablas fuera de pliegue de los miembros estadísticos. A diferencia de P15 (25 §P15) y del
bosque de contraste (ext_bosque.py), no aprende con los 14 días de val: la val queda limpia para medirlo con la vara.

Entradas por píxel (anomalía/ASD del corte): ext_tab_stk (mezcla estadística OOF), tab_linc (ridge de campo completo
OOF), GFS bilineal (tab_gfs) en las 4 variables; hora; media 5x5 del GFS de la propia variable (contexto). Sin fila,
columna ni terreno: el nivel por píxel ya lo traen stk/linc.
Objetivo: Y − linc (variable v). Salida: linc + bosque.
Cortes: ''      ajuste trn            -> out/ext_bosq_tab.npz        {'val'}
        _g0601  ajuste trn < 1-jun    -> out/ext_bosq_tab_g0601.npz  {'val'}
        _todo   ajuste trn ∪ val      -> out/ext_bosq_tab_todo.npz   {'val','test'}  (stk del test: ajuste trn; no hay stk _todo)
Uso: python ext/ext_bosque_tab.py [cortes]   (NT hilos, por omisión 4; ~10–20 min por corte)
"""
import os, sys
import numpy as np, lightgbm as lgb
from scipy.ndimage import uniform_filter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, split, hour, climatology, OUT, C_TEST

NT = int(os.environ.get('NT', '4')); SUB = int(os.environ.get('SUB', '6'))
P = dict(objective='l2', learning_rate=0.05, num_leaves=63, min_data_in_leaf=2000, feature_fraction=0.8,
         bagging_fraction=0.7, bagging_freq=1, lambda_l2=10.0, num_threads=NT, verbose=-1, seed=0)
NR = int(os.environ.get('NR', '400'))
NCL = float(os.environ.get('NCL', '0'))   # objetivo (Y − linc) + λ·(Y − stk): castiga parecerse a la mezcla estadística (30 §11.5)
NAME = 'ext_bosq_tab' + (f'_ncl{int(NCL * 10):02d}' if NCL else '')

d = load(); trn, val, ev = split(d['ttr']); n0 = len(d['ttr'])
t = np.concatenate([d['ttr'], d['tte']]); h = hour(t)
Yall = d['Ytr']
tab = lambda n: np.concatenate([np.load(f'{OUT}/{n}_tr.npy'), np.load(f'{OUT}/{n}_te.npy')]).astype(np.float32).transpose(0, 2, 3, 1)
GF = tab('tab_gfs')
clim_n = climatology(Yall[trn], d['ttr'][trn]); asd_n = (Yall[trn] - clim_n[h[:n0][trn]]).std((0, 1, 2)).astype(np.float32)
GFP = clim_n[h] + GF * asd_n                       # GFS bilineal físico


def corte(suf):
    fit = {'': trn, '_g0601': trn & (d['ttr'] < '2024060100'), '_todo': trn | val}[suf]
    unit = fit if suf != '_todo' else trn          # unidades del corte (como tab_linc_todo)
    cl = climatology(Yall[unit], d['ttr'][unit]); asd = (Yall[unit] - cl[h[:n0][unit]]).std((0, 1, 2)).astype(np.float32)
    stk = tab('ext_tab_stk' + ('' if suf == '_todo' else suf))   # sin stk _todo: el normal ya está en unidades de trn
    lin = tab('tab_linc' + suf)
    gfa = (GFP - cl[h]) / asd                      # GFS en anomalía del corte
    ctx = uniform_filter(gfa, size=(1, 5, 5, 1), mode='nearest')
    Ya = (Yall - cl[h[:n0]]) / asd
    hh = np.broadcast_to(h[:, None, None], gfa.shape[:3]).astype(np.float32)
    rng = np.random.default_rng(0)
    itr = np.where(fit)[0]; iap = np.r_[np.where(ev)[0], n0 + np.arange(len(d['tte']))]
    out = np.zeros((len(iap), 70, 35, 4), np.float32)
    for v in range(4):
        def X(ii):
            return np.concatenate([stk[ii], lin[ii], gfa[ii], ctx[ii][..., v:v + 1], hh[ii][..., None]], -1)
        Xt = X(itr); yt = Ya[itr][..., v] - lin[itr][..., v] + NCL * (Ya[itr][..., v] - stk[itr][..., v])
        m = rng.random(yt.shape) < 1 / SUB          # submuestra de píxeles por tiempo
        bst = lgb.train(P, lgb.Dataset(Xt[m], yt[m]), NR)
        Xa = X(iap); out[..., v] = lin[iap][..., v] + bst.predict(Xa.reshape(-1, Xa.shape[-1])).reshape(Xa.shape[:3])
        print(f'  corte{suf or " normal"} var {v} listo', flush=True)
    phys = cl[h[iap]] + out * asd
    nv = ev.sum(); r = {'val': phys[:nv]}
    if suf == '_todo': r['test'] = phys[nv:]
    np.savez(f'{OUT}/{NAME}{suf}.npz', **r)
    s = 1 - (np.sqrt(((phys[:nv].astype(np.float64) - Yall[ev]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    print(f'{NAME}{suf}: score val {s:.4f} (en _todo la val está dentro del ajuste)', flush=True)


if __name__ == '__main__':
    assert not os.environ.get('TRN_END')
    for suf in (sys.argv[1:] or ['', '_g0601']):
        corte('' if suf == 'normal' else suf)
