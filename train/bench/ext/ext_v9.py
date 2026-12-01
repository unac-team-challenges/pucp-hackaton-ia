"""v9 (sesión principal, 1-dic ~16:50): ¿qué combinación supera al envío 8 (R12 + F2 + P14 [0.9, 1.15], LB 0.50451)?
Variantes: R12 / R8 (poda del investigador) × con o sin res_full_s0. Todas con F2 (wG 0.5) + P14 A8, medidas con la vara
de fus.py (sin y con hueco, CV por bloques) y bootstrap por días frente al envío 8. Regla de envío: >= +0.004 sin hueco
(≈ +0.002 LB con el factor 0.55 medido); el usuario puede aceptar menos como apuesta.
Uso: python ext/ext_v9.py > ext/ext_v9.out"""
from fus import Banco, R12, f2, mide, p14, A8
R8 = [n for n in R12 if n not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')]
VAR = {'R12 (envío 8)': R12, 'R8': R8, 'R12+res': R12 + ['res_full_s0'], 'R8+res': R8 + ['res_full_s0']}
B = {k: Banco(v) for k, v in VAR.items()}
P = {k: f2(b) for k, b in B.items()}
Q = {k: (p14(B[k], P[k]['sin'], B[k].clim[B[k].hv], A8), p14(B[k], P[k]['con'], B[k].clim_g[B[k].hv], A8)) for k in B}
b0 = B['R12 (envío 8)']; s0 = (b0.score(Q['R12 (envío 8)'][0]), b0.score(Q['R12 (envío 8)'][1]))
print(f'envío 8 local: sin {s0[0]:.4f} con {s0[1]:.4f}', flush=True)
for k in VAR:
    if k.startswith('R12 ('): continue
    s = (B[k].score(Q[k][0]), B[k].score(Q[k][1]))
    print(f'{k:8s} sin {s[0]:.4f} ({s[0]-s0[0]:+.4f}) con {s[1]:.4f} ({s[1]-s0[1]:+.4f}) | LB esperado {0.50451 + 0.55*(s[0]-s0[0]):.5f}', flush=True)
    print('   boot sin', b0.boot(Q[k][0], Q['R12 (envío 8)'][0]), '| con', b0.boot(Q[k][1], Q['R12 (envío 8)'][1]), flush=True)
