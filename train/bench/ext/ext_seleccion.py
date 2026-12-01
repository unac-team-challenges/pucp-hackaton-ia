"""Selección de miembros en fusión (1-dic 15:20): ¿qué quitar o agregar a R12?

Misma mezcla que mezcla.py (NNLS por hora UTC 3-horaria y variable, shrink 0.3, CV por bloques 7+7 días),
pero cargando todo una vez. Mide cada cambio en dos vals:
  - normal: miembros entrenados hasta el 15-jun, val 16-30 jun;
  - hueco: miembros <n>_g0601 (hasta el 1-jun), misma val. Solo para candidatos con versión _g0601.
Salida: (1) quitar cada miembro de R12; (2) agregar cada candidato; (3) avance codicioso desde R12.
Uso: python ext/ext_seleccion.py > ext/ext_seleccion.out
"""
import os, sys
import numpy as np
from scipy.optimize import nnls
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load, Scorer, split, hour, climatology, OUT, C_TEST

R12 = 'unet_nodoy analog st_mos_s0 st_mos_s1 st_fis_s0 eof mos_h_t60 unet_full_s0 starter_ens3 st_full_e2 fu_tau60_s0 fu_dil_s0'.split()
NO = ('b2', 'b3', 'b4_', 'blend_', 'cal_', 'mix10', 'p0_', 'ext_r10cv', 'ext_stack', 'ext_stk', 'maestro', '_humo', 'clim',
      'unet_ens2', 'starter_ens6', 'ext_linfull_w1')
d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr']); htr = hour(d['ttr'])
clim = climatology(d['Ytr'][trn], d['ttr'][trn]); asd = (d['Ytr'][trn] - clim[htr[trn]]).std((0, 1, 2))
Y = sc.y; hv = htr[ev]; day = np.array([k[:8] for k in d['ttr'][ev]]); ud = sorted(set(day)); half = np.isin(day, ud[:7])


def val(n, gap):
    if n.startswith('mos_h'):
        if gap: return np.load(f'{OUT}/{n}_g0601_npz.npz')['val']
        tr = np.load(f'{OUT}/tab_mos{n[5:]}_tr.npy').astype(np.float32).transpose(0, 2, 3, 1)
        return clim[hv] + tr[ev] * asd
    return np.load(f'{OUT}/{n}{"_g0601" if gap else ""}.npz')['val']


def gname(n):   # nombre de la versión con hueco (algunas redes sin hueco llevan _s0 y su hueco no)
    for c in (n, n.replace('_s0', '')):
        if os.path.exists(f'{OUT}/{c}_g0601.npz') or (n.startswith('mos_h') and os.path.exists(f'{OUT}/{n}_g0601_npz.npz')): return c
    return None


def cvscore(Vs):
    M = len(Vs); P = np.zeros_like(Y)
    for fit, app in [(half, ~half), (~half, half)]:
        for v in range(4):
            for k in range(0, 24, 3):
                f, ap = fit & (hv == k), app & (hv == k)
                w, _ = nnls(np.stack([x[f, ..., v].ravel() for x in Vs], 1).astype(np.float64), Y[f, ..., v].ravel().astype(np.float64))
                w = w / w.sum() if w.sum() > 0 else np.ones(M) / M; w = 0.7 * w + 0.3 / M
                P[ap, ..., v] = sum(wi * x[ap, ..., v] for wi, x in zip(w, Vs))
    return 1 - (np.sqrt(((P - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()


cand = sorted(f[:-4] for f in os.listdir(OUT) if f.endswith('.npz') and '_g0601' not in f and '_todo' not in f
              and not f.startswith(NO) and f[:-4] not in R12) + ['mos_h']
VN, VG = {}, {}
for n in R12 + cand:
    try:
        x = val(n, False)
        if x.shape != Y.shape: continue
        VN[n] = x; g = gname(n)
        if g: VG[n] = val(g, True)
    except Exception as e: print('salta', n, e)
cand = [n for n in cand if n in VN]
assert all(n in VG for n in R12), [n for n in R12 if n not in VG]
base_n, base_g = cvscore([VN[n] for n in R12]), cvscore([VG[n] for n in R12])
print(f'R12 normal {base_n:.4f} | hueco {base_g:.4f} | candidatos {len(cand)} (con hueco {sum(n in VG for n in cand)})', flush=True)

print('\n## 1. Quitar un miembro de R12 (delta = sin él − R12; positivo = sobra)')
for n in R12:
    r = [m for m in R12 if m != n]
    print(f'  -{n:22s} normal {cvscore([VN[m] for m in r]) - base_n:+.4f} | hueco {cvscore([VG[m] for m in r]) - base_g:+.4f}', flush=True)

print('\n## 2. Agregar un candidato a R12')
add = {}
for n in cand:
    dn = cvscore([VN[m] for m in R12] + [VN[n]]) - base_n
    dg = cvscore([VG[m] for m in R12] + [VG[n]]) - base_g if n in VG else float('nan')
    add[n] = (dn, dg); print(f'  +{n:22s} normal {dn:+.4f} | hueco {dg:+.4f}', flush=True)

print('\n## 3. Avance codicioso (solo candidatos con hueco; entra si suma >= +0.0005 en las dos vals)')
sel, bn, bg = list(R12), base_n, base_g
pool = [n for n in cand if n in VG and add[n][0] > 0 and add[n][1] > 0]
while pool:
    res = {n: (cvscore([VN[m] for m in sel + [n]]) - bn, cvscore([VG[m] for m in sel + [n]]) - bg) for n in pool}
    n = max(res, key=lambda k: min(res[k]))
    if min(res[n]) < 0.0005: break
    sel.append(n); bn += res[n][0]; bg += res[n][1]; pool.remove(n)
    print(f'  entra {n:22s} normal {bn:.4f} ({res[n][0]:+.4f}) | hueco {bg:.4f} ({res[n][1]:+.4f})', flush=True)
print('FINAL', ' '.join(sel), f'| normal {bn:.4f} (+{bn - base_n:.4f}) | hueco {bg:.4f} (+{bg - base_g:.4f})')
