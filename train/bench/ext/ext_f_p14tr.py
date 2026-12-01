"""N1 (investigacion/30 §12): ¿se pueden estimar los factores de P14 SIN el LB, con bloques de 7 días del train?
P14 hace Q = P + (a−1)·media_bloque(P − clim). Aquí se mide, en bloques de 7 días del train con hueco (hasta 31-may),
la pendiente a = Σ m_pred·m_real / Σ m_pred² entre la media de bloque de la anomalía predicha (tablas fuera de pliegue)
y la real, por variable y por hora 3-horaria. Si reproduce lo que pidió el LB (RH ≈ 0.9, T ≈ 1.1), se puede afinar
P14 por hora o variable sin mirar el LB. Luego se aplica a v9 (R8 + res_full, F2) y se mide sin / con.
Uso: python ext/ext_f_p14tr.py   (núcleo 15, 1 hilo)"""
import numpy as np, pandas as pd
from fus import Banco, R12, f2, A8, OUT
from common import hour

B = Banco(['res_full_s0:res_full_s0_g0601'] + [m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')])
d = B.d; t = d['ttr']; h = hour(t); trg = B.trn_g & (h % 3 == 0)
asd = (d['Ytr'][B.trn_g] - B.clim_g[h[B.trn_g]]).std((0, 1, 2)).astype(np.float32)
day = pd.to_datetime(t, format='%Y%m%d%H').normalize(); d0 = day[trg].min(); blk = ((day - d0).days // 7).values
idx = np.where(trg)[0]; Ya = ((d['Ytr'][idx] - B.clim_g[h[idx]]) / asd).astype(np.float32); bi, hi = blk[idx], h[idx]
nb = bi.max() + 1; print(f'{nb} bloques de 7 días en trn con hueco ({str(d0)[:10]} – 31-may)')
real = np.stack([[Ya[(bi == b) & (hi == k)].mean(0) for k in range(0, 24, 3)] for b in range(nb)])   # (nb,8,70,35,4)
A = {}
for tab in ('ext_tab_stk', 'ext_tab_ana', 'tab_mos_t60'):
    P = np.load(f'{OUT}/{tab}_g0601_tr.npy', mmap_mode='r')[idx].astype(np.float32).transpose(0, 2, 3, 1)
    pm = np.stack([[P[(bi == b) & (hi == k)].mean(0) for k in range(0, 24, 3)] for b in range(nb)]); del P
    sl = lambda m, r, ax: (m * r).sum(ax) / (m * m).sum(ax)
    a_v = sl(pm, real, (0, 1, 2, 3)); A[tab] = (a_v, sl(pm, real, (0, 2, 3)))       # global por var; por hora y var
    last = sl(pm[-6:], real[-6:], (0, 1, 2, 3))
    bs = np.random.default_rng(0); boots = np.stack([sl(pm[j], real[j], (0, 1, 2, 3)) for j in (bs.integers(0, nb, nb) for _ in range(300))])
    print(f'{tab:12s} a(RH,T,U,V) = {np.round(a_v, 3).tolist()}  IC90 RH [{np.percentile(boots[:, 0], 5):.2f}, {np.percentile(boots[:, 0], 95):.2f}]'
          f' T [{np.percentile(boots[:, 1], 5):.2f}, {np.percentile(boots[:, 1], 95):.2f}] | últimos 6 bloques {np.round(last, 3).tolist()}')
    print('   por hora (RH):', np.round(A[tab][1][:, 0], 2).tolist(), ' (T):', np.round(A[tab][1][:, 1], 2).tolist())

def p14h(P, cl, a):   # a: (4,) o (8,4) por hora 3-horaria
    Q = P.copy(); an = P - cl; a = np.asarray(a, np.float32)
    for bl in (B.A, ~B.A):
        for j, k in enumerate(range(0, 24, 3)):
            s = bl & (B.hv == k); Q[s] += ((a[j] if a.ndim == 2 else a) - 1) * an[s].mean(0)
    return Q
F = f2(B); cv, cg = B.clim[B.hv], B.clim_g[B.hv]
r0 = B.score(p14h(F['sin'], cv, A8)), B.score(p14h(F['con'], cg, A8)); print(f'\nv9 con P14 A8 {A8}: sin {r0[0]:.4f} con {r0[1]:.4f}')
for nom, a in [('sin P14', [1, 1, 1, 1])] + [(f'{tab} global', A[tab][0]) for tab in A] + [(f'{tab} por hora', A[tab][1]) for tab in A]:
    r = B.score(p14h(F['sin'], cv, a)), B.score(p14h(F['con'], cg, a))
    print(f'  {nom:26s} sin {r[0]:.4f} ({r[0] - r0[0]:+.4f}) con {r[1]:.4f} ({r[1] - r0[1]:+.4f})')
