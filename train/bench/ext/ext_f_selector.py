"""R5 (investigacion/30 §9): ¿el score de una red sola predice su aporte a la mezcla? Decide cómo rankear el barrido de la
GPU (fase 4, gpu/resumen_barrido.py ordena por la red sola).
Para cada red guardada (causal, fuera de R12): score sola, correlación de su residuo con el de la mezcla R12 (CV) y
Δ de la mezcla al agregarla (CV por bloques, sin hueco). Luego, correlación de rangos (Spearman) de cada indicador con Δ.
Uso: python ext/ext_f_selector.py"""
import numpy as np
from scipy.stats import spearmanr
from fus import Banco, OUT

C = ('ab_sinfis_s0 ab_sinini_s0 ab_sinmos_s0 ab_sinwmj_s0 fu_c12_s0 fu_dayc_s0 fu_dayf_s0 fu_drop_s0 fu_ema_s0 fu_ep12_s0 '
     'fu_ep40_s0 fu_gfl_s0 fu_gfsb_s0 fu_lead_s0 fu_metric_s0 fu_s2 fu_sw96_s0 fu_t60_s0 fu_uv_s0 fu_wd05_s0 fu_wloss_s0 '
     'ps03_s0 ps10_s0 psfu03_m10 psfu03_s0 res_full_s0 starter_ema starter_hourhot starter_roll24 starter_win7 starter_win9 '
     'starter_wloss st_fis_s1 st_ini_s0 st_ini_s1 st_wmj_s0 st_wmj_s1 unet_full_e14 unet_full_s1').split()
B = Banco(); f = B.cv(B.V, B.V); s0 = B.score(f); R = (f - B.Y)
cands = []
for n in C:
    try: v = np.load(f'{OUT}/{n}.npz')['val'].astype(np.float32)
    except Exception as e: print('omitida', n, e); continue
    sola = B.score(v)
    rc = np.mean([np.corrcoef((v - B.Y)[..., k].ravel(), R[..., k].ravel())[0, 1] for k in range(4)])
    V2 = np.concatenate([B.V, v[None]]); d = B.score(B.cv(V2, V2)) - s0
    cands.append((n, sola, rc, d)); print(f'{n:16s} sola {sola:.4f}  corr_res {rc:.3f}  Δmezcla {d:+.4f}', flush=True)
n, s, r, d = map(np.array, zip(*cands))
print(f'\nR12 {s0:.4f} | {len(n)} redes')
print('Spearman(score sola, Δmezcla)        =', round(spearmanr(s, d)[0], 3))
print('Spearman(−corr del residuo, Δmezcla) =', round(spearmanr(-r, d)[0], 3))
z = lambda x: (x - x.mean()) / x.std()
for w in (0.5, 1, 2):
    print(f'Spearman(z(sola) − {w}·z(corr), Δmezcla) =', round(spearmanr(z(s) - w * z(r), d)[0], 3))
top = np.argsort(-d)[:8]
print('mejores por Δmezcla:', [(n[i], round(float(d[i]), 4), round(float(s[i]), 4)) for i in top])
print('mejores por score sola:', [(n[i], round(float(d[i]), 4), round(float(s[i]), 4)) for i in np.argsort(-s)[:8]])
