"""Verificación independiente (sesión principal, 1-dic) de tigers_p0_r12_man_p14t09 sin usar fus.py:
F2 (NNLS con val normal + val _g0601 apiladas, shrink 0.3, por hora 3-horaria y var) sobre test _todo, luego P14 (0.9, 1.15)."""
import os, sys, subprocess
import numpy as np, pandas as pd
from scipy.optimize import nnls
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, Scorer, split, hour, climatology, OUT
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr, hte = hour(d['ttr']), hour(d['tte']); Y = sc.y; hv = htr[ev]
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
R12 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2 fu_tau60_s0 fu_dil_s0'.split()
def trio(n):
    if n.startswith('mos_h'):
        v = clim[hv] + np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)[ev] * asd
        t = clim[hte] + np.load(f'{OUT}/tab_mos{n[5:]}_todo_te.npy').astype(np.float32).transpose(0, 2, 3, 1) * asd
        return v, np.load(f'{OUT}/{n}_g0601_npz.npz')['val'], t
    return np.load(f'{OUT}/{n}.npz')['val'], np.load(f'{OUT}/{n}_g0601.npz')['val'], np.load(f'{OUT}/{n}_todo.npz')['test']
V, G, T = (np.stack(x) for x in zip(*[trio(n) for n in R12])); M = len(R12)
P = np.zeros(T.shape[1:], np.float32)
for v in range(4):
    for k in range(0, 24, 3):
        s = hv == k
        A = np.concatenate([V[..., v][:, s].reshape(M, -1).T, G[..., v][:, s].reshape(M, -1).T]).astype(np.float64)
        w, _ = nnls(A, np.tile(Y[s, ..., v].reshape(-1), 2).astype(np.float64)); w = 0.7 * w / w.sum() + 0.3 / M
        a = hte == k; P[a, ..., v] = np.tensordot(w, T[..., v][:, a], 1)
m3 = hte % 3 == 0
ref = np.load(f'{OUT}/p0_r12_man.npz')['test']
print('1. F2 propio vs out/p0_r12_man.npz, máx |dif| en horas que puntúan:', float(np.abs(P[m3] - ref[m3]).max()))
np.savez(f'{OUT}/_verif_man.npz', val=np.load(f'{OUT}/p0_r12_man.npz')['val'], test=P)
py = sys.executable
subprocess.run([py, 'post_p14.py', '_verif_man', '_verif_man_p14t09', '0.9', '1.15'], check=True)
q = np.load(f'{OUT}/_verif_man_p14t09.npz')['test']; r = np.load(f'{OUT}/p0_r12_man_p14t09.npz')['test']
print('2. P14(0.9, 1.15) propio vs out/p0_r12_man_p14t09.npz, máx |dif|:', float(np.abs(q[m3] - r[m3]).max()))
cur = np.load(f'{OUT}/p0_r12_p14.npz')['test']
print('3. cambio medio frente al envío actual (RH,T,U,V):', np.round((r[m3] - cur[m3]).mean((0, 1, 2)), 3).tolist())
