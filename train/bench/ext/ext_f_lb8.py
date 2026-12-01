"""L1–L3 (investigacion/30 §10): qué enseña el envío 8 (LB 0.50451) para orientar la fusión.
L1  Conversión val -> LB: para cada paso medido en el LB (P14 RH 0.9; F2 + T 1.15) se calcula su Δ local con la medida
    que imita producción: "sin" (hueco 1–15 d) y "prod-hueco" (pesos como en el envío aplicados a G: normales -> cruz;
    F2 -> con). El test va 2–35 d tras el fin del train, así que el LB debería parecerse a la media de las dos.
L2  Tamaño del cambio en el test por variable (RMS y media) de cada paso, y el reparto F2 / T del envío 8 en val.
L3  Modelo cuadrático por paso: con g = ganancia en el LB y D = cambio en el test, el multiplicador óptimo del paso es
    k* = 1/2 + 4·c·R·g / |D|² (R = RMSE de la variable en el LB, estimada con la razón de val). Supuesto: el error del
    LB proyectado sobre D es el mismo en todo el test. Se da para varios repartos del +0.0019 entre F2 y T.
Uso: python ext/ext_f_lb8.py   (núcleo 15, 1 hilo)"""
import numpy as np
from fus import Banco, cv_mancomunado, OUT, C_TEST

B = Banco(); ref = B.tres(); man = cv_mancomunado(B)
CL = {'sin': B.clim[B.hv], 'con': B.clim_g[B.hv]}


def p14(P, cl, a):
    """P14 como post_p14.py pero por bloque de 7 días: P + (a−1)·m, m = media de (P − clim) por hora y píxel."""
    Q = P.copy(); an = P - cl
    for blk in (B.A, ~B.A):
        for h in range(0, 24, 3):
            s = blk & (B.hv == h); m = an[s].mean(0)
            Q[s] += (np.asarray(a, np.float32) - 1) * m
    return Q


S = lambda P: B.score(P)
# producción: pesos normales (V) -> en el hueco es "cruz"; F2 -> "con" de F2 (y "sin" de F2 en el tramo corto)
paso = {
    'E5 p0_r12 (pesos normales)':      (ref['sin'], ref['cruz'], [1, 1, 1, 1]),
    'E7 p0_r12_p14 (RH 0.9)':          (ref['sin'], ref['cruz'], [0.9, 1, 1, 1]),
    'F2 + RH 0.9 (man_p14, sin LB)':   (man['sin'], man['con'], [0.9, 1, 1, 1]),
    'E8 man_p14t09 (RH 0.9, T 1.15)':  (man['sin'], man['con'], [0.9, 1.15, 1, 1]),
    'normales + RH 0.9, T 1.15':       (ref['sin'], ref['cruz'], [0.9, 1.15, 1, 1]),
}
sc = {}
print('# L1 score local por paso (sin | prod-hueco | media)')
for k, (ps, pg, a) in paso.items():
    s, g = S(p14(ps, CL['sin'], a)), S(p14(pg, CL['con'], a)); sc[k] = (s, g, (s + g) / 2)
    print(f'  {k:34s} sin {s:.4f} | prod-hueco {g:.4f} | media {(s + g) / 2:.4f}')
LB = {'E5 p0_r12 (pesos normales)': 0.50069, 'E7 p0_r12_p14 (RH 0.9)': 0.50258, 'E8 man_p14t09 (RH 0.9, T 1.15)': 0.50451}
print('\n  paso                         Δ sin    Δ prod-hueco  Δ media | Δ LB    | LB/Δsin LB/Δhueco LB/Δmedia')
for a, b in (('E5 p0_r12 (pesos normales)', 'E7 p0_r12_p14 (RH 0.9)'), ('E7 p0_r12_p14 (RH 0.9)', 'E8 man_p14t09 (RH 0.9, T 1.15)')):
    d = np.subtract(sc[b], sc[a]); dl = LB[b] - LB[a]
    print(f'  {b[:26]:26s} {d[0]:+.4f}  {d[1]:+.4f}      {d[2]:+.4f} | {dl:+.4f} | {dl / d[0]:6.2f}  {dl / d[1]:6.2f}   {dl / d[2]:6.2f}')
e7, f2, e8, tn = (sc[k] for k in ('E7 p0_r12_p14 (RH 0.9)', 'F2 + RH 0.9 (man_p14, sin LB)', 'E8 man_p14t09 (RH 0.9, T 1.15)', 'normales + RH 0.9, T 1.15'))
print('\n# L2 reparto local del envío 8 (sin | prod-hueco | media)')
print('  F2 solo (E7 -> man_p14):           ', np.round(np.subtract(f2, e7), 4).tolist())
print('  T 1.15 sobre F2 (man_p14 -> E8):   ', np.round(np.subtract(e8, f2), 4).tolist())
print('  T 1.15 sobre pesos normales:       ', np.round(np.subtract(tn, e7), 4).tolist())

print('\n# L2 cambio en el test (horas 3-horarias): RMS y media por variable (RH, T, U, V)')
m3 = B.hte % 3 == 0
Tt = {n: np.load(f'{OUT}/{n}.npz')['test'][m3].astype(np.float64) for n in ('p0_r12', 'p0_r12_p14', 'p0_r12_man_p14', 'p0_r12_man_p14t09')}
D = {}
for a, b in (('p0_r12', 'p0_r12_p14'), ('p0_r12_p14', 'p0_r12_man_p14'), ('p0_r12_man_p14', 'p0_r12_man_p14t09')):
    D[b] = Tt[b] - Tt[a]
    print(f'  {a:15s} -> {b:18s} RMS {np.sqrt((D[b] ** 2).mean((0, 1, 2))).round(3).tolist()}  media {D[b].mean((0, 1, 2)).round(3).tolist()}')

print('\n# L3 modelo cuadrático: k* = multiplicador óptimo del paso (1 = el paso enviado)')
rv = np.sqrt(((p14(man['con'], CL['con'], [0.9, 1.15, 1, 1]) - B.Y) ** 2).mean((0, 1, 2))) / C_TEST
R = rv * (1 - 0.50451) / rv.mean() * C_TEST           # RMSE por var en el LB: forma de val, nivel del LB
print('  RMSE estimado en el LB (RH, T, U, V):', R.round(3).tolist())
def kstar(Dv, v, g):
    return 0.5 + 4 * C_TEST[v] * R[v] * g / (Dv[..., v] ** 2).mean()
print(f'  P14 RH (E5 -> E7, g = +0.0019): k* = {kstar(D["p0_r12_p14"], 0, 0.0019):.2f}  -> a_RH óptimo ≈ {1 - 0.1 * kstar(D["p0_r12_p14"], 0, 0.0019):.3f}')
for gT in (0.0019, 0.0014, 0.0010, 0.0005):
    k = kstar(D['p0_r12_man_p14t09'], 1, gT)
    print(f'  T 1.15 con g_T = {gT:+.4f} (F2 = {0.0019 - gT:+.4f}): k* = {k:.2f} -> a_T óptimo ≈ {1 + 0.15 * k:.3f};'
          f' ganancia extra si se envía a_T* ≈ {gT * (k - 1) ** 2 / (2 * k - 1):+.4f}')
