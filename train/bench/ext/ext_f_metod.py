"""M1–M3 (investigacion/30 §11): metodologías de entrenamiento nuevas para la GPU, con datos ya guardados.
M1 (a) booster: las redes con base apilada MOS+analog+eof fuera de pliegue (P17: ext_stk, ext_stk3, con _g0601) como
   miembro 13 de R12 en F2 + P14 [0.9, 1.15].
M2 (c) entrada en anomalía del periodo: techo de lo que puede ganar cualquier arreglo del régimen. Se parte el error de la
   mezcla (F2 + P14) en la media del bloque de 7 días por píxel y hora (régimen) y el resto (dentro del periodo).
M3 (d) diversidad: ¿se suman las fuentes de residuo poco correlacionado? (res_full_s0 = arquitectura, fu_dayf_s0 = contexto
   diario, starter_win7 = ventana). Solo sin hueco (sin _g0601), pesos V.
Uso: python ext/ext_f_metod.py   (núcleo 15, 1 hilo)"""
import numpy as np
from fus import Banco, R12, f2, mide, p14, A8, OUT, C_TEST

B = Banco(); s0, c0 = mide(B, f2(B)); print(f'R12 F2 + P14: sin {s0:.4f} con {c0:.4f}', flush=True)
print('# M1 booster (P17) como miembro 13')
for n in ('ext_stk', 'ext_stk3'):
    b = Banco([n]); Bn = Banco(R12 + [n]); s, c = mide(Bn, f2(Bn))
    print(f'  + {n:9s} sola {b.score(b.V[0]):.4f} / {b.score(b.G[0]):.4f} | mezcla sin {s:.4f} ({s - s0:+.4f}) con {c:.4f} ({c - c0:+.4f})', flush=True)

print('# M2 error de la mezcla: régimen (media de 7 d por píxel y hora) frente a dentro del periodo')
F = f2(B)
for k, P, cl in (('sin', F['sin'], B.clim[B.hv]), ('con', F['con'], B.clim_g[B.hv])):
    for nom, Q in (('sin P14', P), ('con P14', p14(B, P, cl, A8))):
        E = (Q - B.Y).astype(np.float64); M = np.zeros_like(E)
        for blk in (B.A, ~B.A):
            for h in range(0, 24, 3):
                s = blk & (B.hv == h); M[s] = E[s].mean(0)
        tot = np.sqrt((E ** 2).mean((0, 1, 2))); rest = np.sqrt(((E - M) ** 2).mean((0, 1, 2)))
        gain = ((tot - rest) / C_TEST).mean()
        print(f'  {k} {nom}: fracción del MSE en el régimen (RH,T,U,V) {np.round((M ** 2).mean((0, 1, 2)) / (E ** 2).mean((0, 1, 2)), 3).tolist()}'
              f' | score si el régimen fuera perfecto: +{gain:.4f}', flush=True)

print('# M3 ¿se suman las diversidades? (miembros extra sobre R12, pesos V + P14, sin hueco)')
cv = B.clim[B.hv]; b0 = B.score(p14(B, B.cv(B.V, B.V), cv, A8))
X = {n: np.load(f'{OUT}/{n}.npz')['val'].astype(np.float32)[None] for n in ('res_full_s0', 'fu_dayf_s0', 'starter_win7')}
for combo in (['res_full_s0'], ['fu_dayf_s0'], ['starter_win7'], ['res_full_s0', 'fu_dayf_s0'], ['res_full_s0', 'fu_dayf_s0', 'starter_win7']):
    V2 = np.concatenate([B.V] + [X[n] for n in combo]); r = B.score(p14(B, B.cv(V2, V2), cv, A8))
    print(f'  + {" + ".join(combo):45s} sin {r:.4f} ({r - b0:+.4f})', flush=True)
