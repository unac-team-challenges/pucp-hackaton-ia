"""M6 (investigacion/30 §11): diseño de producción de la corrección de sesgo por píxel, simulado con eof y "hoy" = 15-jun,
"test" = val 16–30 jun. Modelos: eof hasta 31-may (A, ext_eof_c_g0601_cola) y hasta 15-jun (B, ext_eof_c_g0616_cola).
 (i)   P0: B sin corregir (hueco 1–15 d)
 (ii)  cola: A − k·sesgo de A en 1–15 jun (días que A no vio; hueco 16–30 d)
 (iii) híbrido: B − k·sesgo de A en 1–15 jun
 (iv)  control estático: B − k·sesgo de B en 1–15 jun (dentro del train: si gana, es sesgo de estructura, no de régimen)
 (v)   control estático de A: A − k·sesgo de A en 16–31 may (dentro de su train)
Uso: python ext/ext_f_cola_diseno.py   (núcleo 15, 1 hilo)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from common import load, hour, OUT, C_TEST

d = load(); pos = {k: i for i, k in enumerate(d['ttr'])}
def lee(n):
    z = np.load(f'{OUT}/{n}_cola.npz'); t = z['t']
    return {k: (z['P'][i].astype(np.float64)) for i, k in enumerate(t)}
A, Bm = lee('ext_eof_c_g0601'), lee('ext_eof_c_g0616')
tv = sorted(k for k in Bm if k >= '2024061600'); Yv = d['Ytr'][[pos[k] for k in tv]].astype(np.float64); hv = hour(np.array(tv))
def sesgo(M, ini, fin):
    ts = [k for k in M if ini <= k < fin]; h = hour(np.array(ts)); E = np.stack([M[k] for k in ts]) - d['Ytr'][[pos[k] for k in ts]]
    return {x: E[h == x].mean(0) for x in range(0, 24, 3)}
def sc(M, b=None, k=0):
    P = np.stack([M[t] for t in tv]); P = P - k * np.stack([b[x] for x in hv]) if b is not None else P
    return 1 - (np.sqrt(((P - Yv) ** 2).mean((0, 1, 2))) / C_TEST).mean()
bA = sesgo(A, '2024060100', '2024061600'); bB = sesgo(Bm, '2024060100', '2024061600'); bA0 = sesgo(A, '2024051600', '2024060100')
s_i = sc(Bm); print(f'(i)   P0, eof hasta 15-jun:               {s_i:.4f}')
print(f'      eof hasta 31-may sin corregir:     {sc(A):.4f}')
for k in (0.5, 0.75, 1.0):
    print(f'k={k}: (ii) cola {sc(A, bA, k):.4f} ({sc(A, bA, k) - s_i:+.4f} vs P0) | (iii) híbrido {sc(Bm, bA, k):.4f} ({sc(Bm, bA, k) - s_i:+.4f})'
          f' | (iv) estático B {sc(Bm, bB, k):.4f} ({sc(Bm, bB, k) - s_i:+.4f}) | (v) estático A {sc(A, bA0, k):.4f} ({sc(A, bA0, k) - sc(A):+.4f} vs A)')
