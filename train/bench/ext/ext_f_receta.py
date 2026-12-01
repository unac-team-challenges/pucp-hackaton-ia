"""R1–R4 (investigacion/30 §9): qué cambiar en el ENTRENAMIENTO (fases de la GPU) mirando el hueco, con lo ya guardado.
R1  Épocas: la receta full con OneCycle de 12 épocas (fu_ep12) en lugar de 25, dentro de la mezcla (pesos F2 y normales).
R2  Curvas por época de los 12 pares normal/_g0601 (logs): en qué época está el pico con y sin hueco y cuánto se pierde
    al terminar en la 25 (lo que guarda train_nn.py). Diagnóstico para fijar épocas de los modelos _todo.
R3  Valor de las semillas con hueco: compuesto de 3 (2) semillas frente a 1 dentro de la mezcla.
R4  Sesgo de régimen de cada miembro con hueco (anomalía media pred − real, RH y T): qué receta exagera menos.
Uso: python ext/ext_f_receta.py"""
import re, numpy as np
from fus import Banco, R12, linea, cv_mancomunado, OUT

def mide(lista, nom, ref=None):
    B = Banco(lista); P = B.tres(); C = cv_mancomunado(B); P['man'] = C['con']; P['man_sin'] = C['sin']
    s = {k: B.score(v) for k, v in P.items()}
    if ref: print(f'{nom:44s} ' + '  '.join(f'{k} {s[k]:.4f} ({s[k] - ref[k]:+.4f})' for k in s), flush=True)
    else: print(f'{nom:44s} ' + '  '.join(f'{k} {s[k]:.4f}' for k in s), flush=True)
    return s

print('# Referencia R12 (sin / con J2 / cruz / F2 con hueco / F2 sin hueco)')
r12 = mide(R12, 'R12')

print('\n# R1 épocas: receta full 1 semilla, 25 épocas frente a 12 (en el lugar de st_full_e2)')
base1 = [m for m in R12 if m != 'st_full_e2']
s25 = mide(base1 + ['st_full_s0:st_full_g0601'], 'R12 con st_full_s0 (25 ép.)', r12)
s12 = mide(base1 + ['fu_ep12_s0:fu_ep12_g0601'], 'R12 con fu_ep12 (12 ép.)', r12)
print('   12 − 25 épocas:', {k: round(s12[k] - s25[k], 4) for k in s12})
s2 = mide(R12 + ['fu_ep12_s0:fu_ep12_g0601'], 'R12 + fu_ep12 (miembro 13)', r12)

print('\n# R3 semillas con hueco: compuesto frente a 1 semilla')
a = mide([m for m in R12 if m != 'starter_ens3'] + ['starter_s0:starter_g0601'], 'starter: 1 semilla en vez de 3', r12)
b = mide(base1 + ['st_full_s0:st_full_g0601'], 'st_full: 1 semilla en vez de 2', r12)

print('\n# R2 curvas por época (logs)')
def curva(f):
    return np.array([float(m.group(1)) for m in re.finditer(r'^ep \d+ .*? score ([0-9.]+)', open(f).read(), re.M)])
pares = [('starter_s0', 'starter_g0601'), ('starter_s1', 'starter_s1_g0601'), ('starter_s2', 'starter_s2_g0601'),
         ('st_full_s0', 'st_full_g0601'), ('st_full_s1', 'st_full_s1_g0601'), ('st_mos_s0', 'st_mos_s0_g0601'),
         ('st_mos_s1', 'st_mos_s1_g0601'), ('st_fis_s0', 'st_fis_s0_g0601'), ('unet_nodoy', 'unet_nodoy_g0601'),
         ('unet_full_s0', 'unet_full_s0_g0601'), ('fu_tau60_s0', 'fu_tau60_s0_g0601'), ('fu_dil_s0', 'fu_dil_s0_g0601')]
CS, CG = [], []
print(f'{"red":14s} {"sin: final / pico @ép":24s} {"con: final / pico @ép":24s}')
for n, g in pares:
    cs, cg = curva(f'{OUT}/{n}.log'), curva(f'{OUT}/{g}.log')
    if len(cs) != 25 or len(cg) != 25: print(n, 'sin 25 épocas, se omite'); continue
    CS.append(cs); CG.append(cg)
    print(f'{n:14s} {cs[-1]:.4f} / {cs.max():.4f} @{cs.argmax() + 1:<6d}   {cg[-1]:.4f} / {cg.max():.4f} @{cg.argmax() + 1}')
CS, CG = np.array(CS), np.array(CG)
print('media de (score época e − score final), 12 redes:')
for e in (8, 10, 12, 15, 18, 20, 22, 25):
    print(f'  ép {e:2d}: sin {np.mean(CS[:, e - 1] - CS[:, -1]):+.4f}  con {np.mean(CG[:, e - 1] - CG[:, -1]):+.4f}  '
          f'redes con ganancia en ambas: {int(((CS[:, e - 1] > CS[:, -1]) & (CG[:, e - 1] > CG[:, -1])).sum())}/{len(CS)}')

print('\n# R4 sesgo de régimen por miembro con hueco (anomalía media del periodo, pred − real; clim de trn < 1-jun)')
B = Banco(R12); cl = B.clim_g[B.hv]; y = (B.Y - cl).mean((0, 1, 2))
for i, n in enumerate(B.m):
    pg = (B.G[i] - cl).mean((0, 1, 2)); pv = (B.V[i] - B.clim[B.hv]).mean((0, 1, 2)); yv = (B.Y - B.clim[B.hv]).mean((0, 1, 2))
    print(f'  {n:14s} con: RH {pg[0] - y[0]:+6.2f} T {pg[1] - y[1]:+.3f} | sin: RH {pv[0] - yv[0]:+6.2f} T {pv[1] - yv[1]:+.3f}')
