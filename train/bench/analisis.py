"""Análisis por situación sobre predicciones guardadas (val 16-30 jun, horas 3-horarias).

uso: python analisis.py REF MODELO [MODELO...] > out/analisis.md
Score de un subconjunto = 1 - mean_v(RMSE_v / c_test_v), igual que la métrica, pero solo en esas filas/píxeles.
REF es el modelo contra el que se hace el bootstrap pareado por días (diferencia y IC 90 %).
"""
import sys
import numpy as np
from common import load, Scorer, hour, C_TEST, OUT, VARS, dem_feats

names = sys.argv[1:]
d = load(); sc = Scorer(d)
y = sc.y.astype(np.float64)
t = d['ttr'][sc.ev]; h = hour(t); day = np.array([k[:8] for k in t])
P = {n: np.load(f'{OUT}/{n}.npz')['val'].astype(np.float64) for n in names}
E2 = {n: (p - y) ** 2 for n, p in P.items()}  # (112,70,35,4)

dem = d['dem']; slope = dem_feats(d)[1]
X = d['Xtr'][sc.ev]  # GFS (112,17,13,4); canales en el orden de VARS
ws = np.hypot(X[..., 2], X[..., 3]).mean((1, 2)); rh = X[..., 0].mean((1, 2))
terc = lambda v: np.digitize(v, np.quantile(v, [1 / 3, 2 / 3]))


def sc_sub(e2, tm=slice(None), pm=None):
    e = e2[tm]
    e = e[:, pm] if pm is not None else e.reshape(len(e), -1, 4)
    return 1 - (np.sqrt(e.mean((0, 1))) / C_TEST).mean()


def ratio_sub(e2, tm=slice(None), pm=None):
    e = e2[tm]
    e = e[:, pm] if pm is not None else e.reshape(len(e), -1, 4)
    return np.sqrt(e.mean((0, 1))) / C_TEST


def table(title, groups, note=''):
    print(f'\n## {title}\n')
    if note: print(note + '\n')
    print('| grupo | n | ' + ' | '.join(names) + ' | mejor |')
    print('|---|---|' + '---|' * (len(names) + 1))
    for lab, tm, pm, n in groups:
        s = [sc_sub(E2[k], tm, pm) for k in names]
        print(f'| {lab} | {n} | ' + ' | '.join(f'{v:.3f}' for v in s) + f' | {names[int(np.argmax(s))]} |')


print(f'# Análisis por situación · val 16–30 jun (112 horas 3-horarias)\n\nReferencia del bootstrap: `{names[0]}`.')

# 1. Global y por variable
print('\n## 1. Global y ratio RMSE/c por variable (RH, T, U, V)\n')
print('| modelo | score | RH | T | U | V |\n|---|---|---|---|---|---|')
for k in names:
    r = ratio_sub(E2[k]); print(f'| {k} | {sc_sub(E2[k]):.4f} | ' + ' | '.join(f'{v:.3f}' for v in r) + ' |')

# 2. Bootstrap pareado por días contra REF (bloques = días, preserva autocorrelación intradía)
rng = np.random.default_rng(0); ud = np.unique(day); B = 2000
idx = [np.where(day == u)[0] for u in ud]
sse = {k: np.stack([E2[k][i].sum((0, 1, 2)) for i in idx]) for k in names}  # (días,4)
cnt = np.array([len(i) * 70 * 35 for i in idx])
print(f'\n## 2. ¿Mejora real o ruido? Bootstrap pareado por días ({len(ud)} días, {B} remuestreos)\n')
print('Diferencia de score contra la referencia. Si el IC 90 % cruza 0, la diferencia no es concluyente.\n')
print('| modelo | Δscore | IC 90 % | P(mejor que ref) |\n|---|---|---|---|')
bs = rng.integers(0, len(ud), (B, len(ud)))
def boot(k):
    s = sse[k][bs].sum(1) / cnt[bs].sum(1)[:, None]
    return 1 - (np.sqrt(s) / C_TEST).mean(1)
b0 = boot(names[0])
for k in names[1:]:
    dlt = boot(k) - b0
    print(f'| {k} | {sc_sub(E2[k]) - sc_sub(E2[names[0]]):+.4f} | [{np.quantile(dlt, .05):+.4f}, {np.quantile(dlt, .95):+.4f}] | {(dlt > 0).mean():.2f} |')

# 3. Hora UTC
table('3. Por hora UTC (plazo desde el reinicio WRF de 00 UTC)', [(f'{k:02d} UTC', h == k, None, (h == k).sum()) for k in range(0, 24, 3)])

# 4. Relieve
bands = [(0, 1500, 'costa y valle bajo < 1500 m'), (1500, 3000, '1500–3000 m'), (3000, 4000, '3000–4000 m'), (4000, 9e9, 'puna y cordillera > 4000 m')]
table('4. Por banda de altitud (DEM)', [(lab, slice(None), (dem >= a) & (dem < b), int(((dem >= a) & (dem < b)).sum())) for a, b, lab in bands], 'n = píxeles.')
st = terc(slope.ravel()).reshape(slope.shape)
table('5. Por pendiente del terreno (terciles)', [(lab, slice(None), st == i, int((st == i).sum())) for i, lab in enumerate(['suave', 'media', 'fuerte'])], 'n = píxeles.')
edge = np.zeros(dem.shape, bool); edge[:2] = edge[-2:] = True; edge[:, :2] = edge[:, -2:] = True
table('6. Borde (2 píxeles) frente a interior', [('borde', slice(None), edge, int(edge.sum())), ('interior', slice(None), ~edge, int((~edge).sum()))], 'n = píxeles.')

# 7. Régimen sinóptico del GFS
tw, tr = terc(ws), terc(rh)
table('7. Régimen: viento medio del GFS en el dominio (terciles)', [(f'{lab} ({ws[tw == i].min():.1f}–{ws[tw == i].max():.1f} m/s)', tw == i, None, (tw == i).sum()) for i, lab in enumerate(['flojo', 'medio', 'fuerte'])], 'n = horas.')
table('8. Régimen: humedad relativa media del GFS (terciles)', [(f'{lab} ({rh[tr == i].min():.0f}–{rh[tr == i].max():.0f} %)', tr == i, None, (tr == i).sum()) for i, lab in enumerate(['seco', 'medio', 'húmedo'])], 'n = horas.')

# 9. Por día
table('9. Por día', [(u, day == u, None, (day == u).sum()) for u in ud], 'n = horas. Busca días donde un modelo se cae.')

# 10. Quién gana en cada píxel
print('\n## 10. Fracción de píxeles donde cada modelo tiene el menor RMSE (por variable)\n')
R = np.stack([np.sqrt(E2[k].mean(0)) for k in names])  # (m,70,35,4)
w = R.argmin(0)
print('| modelo | ' + ' | '.join(VARS) + ' |\n|---|---|---|---|---|')
for i, k in enumerate(names):
    print(f'| {k} | ' + ' | '.join(f'{(w[..., v] == i).mean():.2f}' for v in range(4)) + ' |')
