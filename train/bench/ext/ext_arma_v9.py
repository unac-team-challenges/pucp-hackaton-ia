"""Arma la v9 = R8 + res_full_s0, F2 (wG 0.5, shrink 0.3) + P14 [0.9, 1.15] sobre los miembros _todo (P0), con DOS
implementaciones: (A) propia (como ext_verifica_man_p14t09.py) y (B) fus.py (Banco + pesos_mancomunados). Exige que
coincidan. Autocontrol: con R12, (A) reproduce out/p0_r12_man.npz. Guarda out/p0_v9.npz (sin P14; P14 con post_p14.py)."""
import os, sys
import numpy as np
from scipy.optimize import nnls
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, Scorer, split, hour, climatology, OUT, save_preds
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr, hte = hour(d['ttr']), hour(d['tte']); Y = sc.y; hv = htr[ev]
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2)); m3 = hte % 3 == 0
R12 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2 fu_tau60_s0 fu_dil_s0'.split()
V9 = [n for n in R12 if n not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')] + ['res_full_s0']
def trio(n):
    if n.startswith('mos_h'):
        v = clim[hv] + np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd
        t = clim[hte] + np.load(f'{OUT}/tab_mos{n[5:]}_todo_te.npy').astype(np.float32).transpose(0, 2, 3, 1) * asd
        return v, np.load(f'{OUT}/{n}_g0601_npz.npz')['val'], t
    return np.load(f'{OUT}/{n}.npz')['val'], np.load(f'{OUT}/{n}_g0601.npz')['val'], np.load(f'{OUT}/{n}_todo.npz')['test']
def propia(mem):
    V, G, T = (np.stack(x) for x in zip(*[trio(n) for n in mem])); M = len(mem); P = np.zeros(T.shape[1:], np.float32)
    for v in range(4):
        for k in range(0, 24, 3):
            s = hv == k
            A = np.concatenate([V[..., v][:, s].reshape(M, -1).T, G[..., v][:, s].reshape(M, -1).T]).astype(np.float64)
            w, _ = nnls(A, np.tile(Y[s, ..., v].reshape(-1), 2).astype(np.float64)); w = 0.7 * w / w.sum() + 0.3 / M
            a = hte == k; P[a, ..., v] = np.tensordot(w, T[..., v][:, a], 1)
    return P
ref = np.load(f'{OUT}/p0_r12_man.npz')['test']
print('autocontrol R12 (A) vs p0_r12_man:', float(np.abs(propia(R12)[m3] - ref[m3]).max()), flush=True)
PA = propia(V9)
from fus import Banco, pesos_mancomunados, cv_mancomunado
B = Banco(V9, test=True); W = pesos_mancomunados(B, np.ones(len(B.Y), bool))
PB = B.apply(W, B.T, B.hte, np.zeros(B.T.shape[1:], np.float32))
print('v9 (A) vs (B) máx |dif|:', float(np.abs(PA[m3] - PB[m3]).max()), '| miembros', V9, flush=True)
Pv = cv_mancomunado(B)['sin']; print('val CV F2 (sin P14):', round(B.score(Pv), 4))
save_preds('p0_v9', Pv, PA)
