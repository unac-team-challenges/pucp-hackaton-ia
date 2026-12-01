"""M2b (investigacion/30 §11): ¿qué es el 30–50 % del MSE que cae en la media de 7 días por píxel y hora?
Se separa en: piso de ruido (bloques de 7 días AL AZAR: media de días sueltos), sesgo fijo (media de los 14 días) y
deriva (bloques cronológicos menos el sesgo fijo). Mezcla F2 + P14 [0.9, 1.15], sin y con hueco.
Uso: python ext/ext_f_regimen.py   (núcleo 15, 1 hilo)"""
import numpy as np
from fus import Banco, f2, p14, A8, C_TEST

B = Banco(); F = f2(B); rng = np.random.default_rng(0)
def frac(E, grupos):
    M = np.zeros_like(E)
    for g in grupos:
        for h in range(0, 24, 3):
            s = g & (B.hv == h); M[s] = E[s].mean(0)
    return (M ** 2).mean((0, 1, 2)) / (E ** 2).mean((0, 1, 2))
for k, P, cl in (('sin', F['sin'], B.clim[B.hv]), ('con', F['con'], B.clim_g[B.hv])):
    E = (p14(B, P, cl, A8) - B.Y).astype(np.float64)
    cron = frac(E, (B.A, ~B.A)); fijo = frac(E, (np.ones(len(E), bool),))
    azar = np.mean([frac(E, (lambda A: (A, ~A))(np.isin(B.day, rng.choice(B.ud, 7, replace=False)))) for _ in range(20)], 0)
    print(f'{k}: bloques cronológicos {np.round(cron, 3).tolist()} | al azar (ruido + fijo) {np.round(azar, 3).tolist()} | '
          f'sesgo fijo de 14 d {np.round(fijo, 3).tolist()} | deriva = cron − azar {np.round(cron - azar, 3).tolist()}')
    # cuánto score valdría quitar solo el sesgo fijo (oráculo) o solo la deriva
    for nom, f_ in (('fijo', fijo), ('deriva', np.clip(cron - azar, 0, None))):
        R = np.sqrt((E ** 2).mean((0, 1, 2))); print(f'   oráculo que quita {nom}: +{((R - R * np.sqrt(1 - f_)) / C_TEST).mean():.4f}')
