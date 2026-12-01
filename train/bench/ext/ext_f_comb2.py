"""C1–C4 (investigacion/30 §10): combinaciones sobre el envío 8 (F2 + P14 [0.9, 1.15]) guiadas por el LB.
Base = F2 + P14 [0.9, 1.15, 1, 1] (factores fijos, elegidos antes; P14 por bloque de 7 días como en ext_f_lb8.py).
C1  F2 con más peso al hueco: filas G con peso w_G y V con 1 − w_G (F2 = 0.5). El test va 2–35 d tras el train.
C2  Poda: R8 = R12 sin st_mos_s0, st_mos_s1, st_fis_s0, starter_ens3 (sobran según la sesión principal).
C3  P14 por miembro antes de mezclar (cada miembro corrige su propio nivel; R4 mostró sesgos distintos) y sin P14 final.
C4  Variantes de analog/eof sin hueco como miembro 13 (screening: solo existen sin _g0601).
Medidas: sin (V) y con (G con pesos F2); la ganancia que el LB cobra es ~0.55 × Δ sin (ext_f_lb8.out).
Uso: python ext/ext_f_comb2.py   (núcleo 15, 1 hilo)"""
import numpy as np
from fus import Banco, R12, OUT, p14, f2, mide, A8


B = Banco()
base = mide(B, f2(B)); print(f'base F2 + P14 {A8}: sin {base[0]:.4f} con {base[1]:.4f}  (fus.cv_mancomunado da 0.4836 / 0.4441 sin P14)', flush=True)
def linea(nom, r): print(f'  {nom:46s} sin {r[0]:.4f} ({r[0] - base[0]:+.4f})  con {r[1]:.4f} ({r[1] - base[1]:+.4f})', flush=True)

print('# C1 peso del hueco en F2')
for w in (0.33, 0.67, 0.8, 1.0): linea(f'w_G = {w}', mide(B, f2(B, w)))

print('# C2 poda')
B8 = Banco([m for m in R12 if m not in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3')])
r8 = mide(B8, f2(B8)); linea('R8 (sin st_mos x2, st_fis, starter_ens3)', r8)
for q in ('st_mos_s0', 'st_mos_s1', 'st_fis_s0', 'starter_ens3'):
    Bq = Banco([m for m in R12 if m != q]); linea(f'R12 − {q}', mide(Bq, f2(Bq)))

print('# C3 P14 por miembro antes de mezclar')
cv, cg = B.clim[B.hv], B.clim_g[B.hv]
for a in ([0.9, 1.15, 1, 1], [0.8, 1.15, 1, 1]):
    Vp = np.stack([p14(B, x, cv, a) for x in B.V]); Gp = np.stack([p14(B, x, cg, a) for x in B.G])
    P = f2(B, V=Vp, G=Gp)
    linea(f'por miembro {a}, sin P14 final', mide(B, P, [1, 1, 1, 1]))
    linea(f'por miembro {a} + P14 final {A8}', mide(B, P))

print('# C4 screening sin hueco (miembro 13; pesos solo con V, como mezcla.py, porque no hay _g0601)')
b0 = B.score(p14(B, B.cv(B.V, B.V), cv, A8)); print(f'  ref R12 pesos V + P14: sin {b0:.4f}')
for n in ('analog_F1296336', 'analog_F21181512963369', 'analog_F6336', 'analog_L336', 'analog_L36912', 'analog_L',
          'analog_rm', 'analog_uv', 'anen', 'rff', 'lgbm'):
    v = np.load(f'{OUT}/{n}.npz')['val'].astype(np.float32); V2 = np.concatenate([B.V, v[None]])
    r = B.score(p14(B, B.cv(V2, V2), cv, A8)); print(f'  + {n:24s} sin {r:.4f} ({r - b0:+.4f})  [sola {B.score(v):.4f}]', flush=True)
