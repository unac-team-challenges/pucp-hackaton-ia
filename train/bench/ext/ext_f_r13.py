"""R13 (investigacion/30 §9–§10): R12 + res_full_s0 (ResUNet) y R8 + res_full_s0, con hueco, en F2 + P14 [0.9, 1.15].
Medidas: sin (F2 → V), con (F2 → G), cruz (pesos normales de V → G, como un envío sin F2); todas con P14 [0.9, 1.15].
Bootstrap por días (sin reajustar) de la diferencia frente a R12 en sin y con.
Regla: entra si suma >= +0.001 sin y con hueco; merece envío si llega a >= +0.004 sin hueco (LB ≈ 0.55 × Δ sin, ext_f_lb8.out).
Uso: python ext/ext_f_r13.py   (requiere out/res_full_s0_g0601.npz; núcleo 15, 1 hilo)"""
from fus import Banco, R12, f2, p14, A8, pesos_mancomunados

POD = ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')
R8 = [m for m in R12 if m not in POD]
RES = 'res_full_s0:res_full_s0_g0601'
P, B = {}, None
for nom, lista in (('R12', R12), ('R12 + res_full', R12 + [RES]), ('R8', R8), ('R8 + res_full', R8 + [RES])):
    B = Banco(lista); F = f2(B)
    P[nom] = {'sin': p14(B, F['sin'], B.clim[B.hv], A8), 'con': p14(B, F['con'], B.clim_g[B.hv], A8),
              'cruz': p14(B, B.cv(B.V, B.G), B.clim_g[B.hv], A8)}
    s = {k: B.score(v) for k, v in P[nom].items()}; r = {k: B.score(v) for k, v in P['R12'].items()}
    print(f'{nom:16s} ' + '  '.join(f'{k} {s[k]:.4f} ({s[k] - r[k]:+.4f})' for k in ('sin', 'con', 'cruz')), flush=True)
    if nom != 'R12':
        for k in ('sin', 'con'): print(f'   bootstrap {k}: {B.boot(P[nom][k], P["R12"][k])}', flush=True)
    if nom.endswith('res_full'):
        W = pesos_mancomunados(B, B.A); print('   peso medio de res_full_s0 en F2 (bloque A):', round(float(sum(w[-1] for w in W.values()) / len(W)), 3))
b = Banco([RES]); print('res_full sola: sin', round(b.score(b.V[0]), 4), 'con', round(b.score(b.G[0]), 4))
