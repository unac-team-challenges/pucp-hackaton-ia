"""Guarda out/<nombre>.npz = promedio simple de miembros (val y test). Sin pesos ajustados con etiquetas de val:
sirve como maestro honesto de pseudo-etiquetas en la simulación (val hace de test). Uso: python maestro.py nombre m1 m2 ..."""
import sys
import numpy as np
from common import load, split, hour, climatology, save_preds, OUT, Scorer
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr, hte = hour(d['ttr']), hour(d['tte'])
cl = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - cl[htr[trn]]).std((0, 1, 2))
def mem(n):
    if not n.startswith('mos_h'): z = np.load(f'{OUT}/{n}.npz'); return z['val'], z['test']
    sf = n[5:]   # mos_h_t60, mos_h_g0601, mos_h_t60_todo...: tab_mos<sufijo> (con TRN_END, correr con el mismo TRN_END)
    tr = np.load(f'{OUT}/tab_mos{sf}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1); te = np.load(f'{OUT}/tab_mos{sf}_te.npy').astype(np.float32).transpose(0, 2, 3, 1)
    return cl[htr[ev]] + tr[ev] * asd, cl[hte] + te * asd
V, T = zip(*[mem(n) for n in sys.argv[2:]]); Pv, Pt = np.mean(V, 0), np.mean(T, 0)
save_preds(sys.argv[1], Pv, Pt); print(sys.argv[1], 'val', round(sc(Pv)['score'], 4))
