"""Diagnóstico de la v18: qué tan bien aprendida y qué tan nítida sale cada variable, y si la corrección final (P14,
estirar anomalías) conviene con el jurado nuevo. Jurado de la v18 (pesos de los otros exámenes del pool 1-5) aplicado a
los exámenes 1-4, igual que en el test. Guarda docs/diagnostico_v18_{mapas,horas}.png. Uso: python bt_diag.py"""
import numpy as np
from scipy.optimize import nnls
from scipy.ndimage import gaussian_filter
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from bt_eval import EX, EX_TODOS, V17, miembro, p14, A8, d, t, h, climatology
from common import C_TEST, interp

MEM = V17 + ['fu_dil_dayf_s0', 'st_full_valle_s0']; POOL = [1, 2, 3, 4, 5]; M = len(MEM)
VN = ['Humedad (RH)', 'Temperatura (T)', 'Viento este-oeste (U)', 'Viento norte-sur (V)']
C, E = {}, {}
for k in POOL:
    vs, ve, te = EX_TODOS[k]; g = '_g' + te[4:8]; ev = (t >= vs) & (t < ve) & (h % 3 == 0); trn = t < te
    cl = climatology(d['Ytr'][trn], t[trn]); asd = (d['Ytr'][trn] - cl[h[trn]]).std((0, 1, 2))
    dia = np.array([x[:8] for x in t[ev]])
    C[k] = np.stack([miembro(f'out_bt/{k}', n, g, ev, cl, asd) for n in MEM])
    E[k] = dict(Y=d['Ytr'][ev].astype(np.float32), hv=h[ev], cl=cl[h[ev]], bl=np.isin(dia, sorted(set(dia))[:7]), ev=ev)

P, WS = {}, np.zeros((4, 4))          # WS: suma de los pesos NNLS sin normalizar (>1 = el jurado quería estirar)
for k in EX:
    e = E[k]; P[k] = np.zeros_like(e['Y'])
    for v in range(4):
        for hh in range(0, 24, 3):
            A = np.concatenate([C[j][..., v][:, E[j]['hv'] == hh].reshape(M, -1).T for j in POOL if j != k])
            y = np.concatenate([E[j]['Y'][..., v][E[j]['hv'] == hh].reshape(-1) for j in POOL if j != k])
            w, _ = nnls(A.astype(np.float64), y.astype(np.float64)); WS[k - 1, v] += w.sum() / 8
            s = e['hv'] == hh; P[k][s, ..., v] = np.tensordot(0.7 * w / w.sum() + 0.3 / M, C[k][..., v][:, s], 1)
Q = {k: p14(P[k], E[k]['cl'], E[k]['hv'], E[k]['bl']) for k in EX}
rc = lambda X, Y: np.sqrt(((X.astype(np.float64) - Y) ** 2).mean((0, 1, 2))) / C_TEST   # RMSE/C por variable


def hp(X):   # detalle fino del mapa: lo que queda tras quitar el suavizado de ~10 km
    return X - gaussian_filter(X, (0, 3, 3, 0), mode='nearest')


R = {n: [] for n in ('v18', 'clim', 'gfs', 'corr', 'amp', 'det', 'pend')}
for k in EX:
    e = E[k]; Y = e['Y']; pa = Q[k] - e['cl']; ya = Y - e['cl']
    G = interp(d['Xtr'][e['ev']], d)
    R['v18'].append(rc(Q[k], Y)); R['clim'].append(rc(e['cl'], Y)); R['gfs'].append(rc(G, Y))
    R['corr'].append([np.corrcoef(pa[..., v].ravel(), ya[..., v].ravel())[0, 1] for v in range(4)])
    R['amp'].append(pa.std((0, 1, 2)) / ya.std((0, 1, 2)))
    R['det'].append(hp(pa).std((0, 1, 2)) / hp(ya).std((0, 1, 2)))
    R['pend'].append([(pa[..., v] * ya[..., v]).sum() / (pa[..., v] ** 2).sum() for v in range(4)])
R = {n: np.mean(x, 0) for n, x in R.items()}
print('\nPor variable (exámenes 1-4; error = RMSE/C, 0 perfecto, ~1 = climatología del test):')
print(f"{'':24s}{'error v18':>10s}{'GFS solo':>10s}{'climat.':>9s}{'% error quitado':>17s}{'acierta (corr)':>16s}"
      f"{'intensidad':>12s}{'detalle fino':>14s}{'pendiente':>11s}{'suma pesos':>12s}")
for v in range(4):
    print(f'{VN[v]:24s}{R["v18"][v]:10.3f}{R["gfs"][v]:10.3f}{R["clim"][v]:9.3f}{100 * (1 - R["v18"][v] / R["clim"][v]):16.0f}%'
          f'{R["corr"][v]:16.2f}{R["amp"][v]:12.2f}{R["det"][v]:14.2f}{R["pend"][v]:11.2f}{WS[:, v].mean():12.2f}')
print(f'score v18 (prom. 4 exámenes): {1 - R["v18"].mean():.4f}')

HV = np.array([[np.mean([rc(Q[k][E[k]['hv'] == hh], E[k]['Y'][E[k]['hv'] == hh])[v] for k in EX]) for hh in range(0, 24, 3)] for v in range(4)])
print('\nError por hora (UTC; Perú = UTC-5):\n' + ' ' * 24 + ''.join(f'{hh:02d}h({(hh - 5) % 24:02d})'.rjust(9) for hh in range(0, 24, 3)))
for v in range(4):
    print(f'{VN[v]:24s}' + ''.join(f'{x:9.3f}' for x in HV[v]))

print('\nCorrección final por variable (cambio de score frente a la v18 actual, en cada examen):')
ref = {k: rc(Q[k], E[k]['Y']) for k in EX}
for v, grid in enumerate([(0.8, 0.85, 0.95, 1.0), (1.0, 1.05, 1.1, 1.2, 1.25), (0.9, 1.1, 1.2), (0.9, 1.1, 1.2)]):
    for a in grid:
        aa = A8.copy(); aa[v] = a
        dl = np.array([-(rc(p14(P[k], E[k]['cl'], E[k]['hv'], E[k]['bl'], aa), E[k]['Y'])[v] - ref[k][v]) / 4 for k in EX])
        print(f'  P14 {VN[v][:22]:22s} {A8[v]:.2f} -> {a:.2f}: ' + ' '.join(f'{x:+.4f}' for x in dl) + f'  prom {dl.mean():+.4f}  gana {(dl > 0).sum()}/4')
    for s in (1.05, 1.1):
        dl = np.array([-(rc(E[k]['cl'] + s * (Q[k] - E[k]['cl']), E[k]['Y'])[v] - ref[k][v]) / 4 for k in EX])
        print(f'  estirar anomalía {VN[v][:12]:12s} x{s:.2f}:        ' + ' '.join(f'{x:+.4f}' for x in dl) + f'  prom {dl.mean():+.4f}  gana {(dl > 0).sum()}/4')

# --- figuras: un caso del examen 4 (GFS de entrada, v18, WRF real) y el error por hora
e = E[4]; i = np.where(e['hv'] == 21)[0][len(np.where(e['hv'] == 21)[0]) // 2]; tc = t[e['ev']][i]
X = d['Xtr'][e['ev']][i]; ext_w = [d['wlon'][0], d['wlon'][-1], d['wlat'][0], d['wlat'][-1]]
ext_g = [d['glon'][0], d['glon'][-1], d['glat'][-1], d['glat'][0]]
fig, ax = plt.subplots(4, 3, figsize=(10, 17), constrained_layout=True)
U = [('BrBG', '%'), ('RdYlBu_r', 'K'), ('PuOr', 'm/s'), ('PuOr', 'm/s')]
for v in range(4):
    Y = e['Y'][i, ..., v]; lo, hi = np.percentile(Y, [2, 98])
    for c, (img, ttl, ext, org) in enumerate([(X[..., v], 'GFS (entrada, ~28 km)', ext_g, 'upper'), (Q[4][i, ..., v], 'v18 (predicción)', ext_w, 'lower'),
                                              (Y, 'WRF real (respuesta)', ext_w, 'lower')]):
        im = ax[v, c].imshow(img, extent=ext, origin=org, cmap=U[v][0], vmin=lo, vmax=hi, interpolation='nearest')
        ax[v, c].set_xlim(ext_w[:2]); ax[v, c].set_ylim(ext_w[2:]); ax[v, c].set_xticks([]); ax[v, c].set_yticks([])
        ax[v, c].set_title(f'{VN[v]}\n{ttl}' if c == 0 else ttl, fontsize=9)
    fig.colorbar(im, ax=ax[v], shrink=0.8, label=U[v][1])
fig.suptitle(f'Caso {tc[6:8]}-{tc[4:6]}-{tc[:4]} {tc[8:]} UTC ({int(tc[8:]) - 5} h Perú), examen 4 (modelos sin ver esas fechas)', fontsize=10)
fig.savefig('../../docs/diagnostico_v18_mapas.png', dpi=80)
fig, ax = plt.subplots(figsize=(9, 3.2), constrained_layout=True)
im = ax.imshow(HV, cmap='YlOrRd', vmin=0.3, vmax=1, aspect='auto')
for v in range(4):
    for j in range(8):
        ax.text(j, v, f'{HV[v, j]:.2f}', ha='center', va='center', fontsize=9)
ax.set_xticks(range(8), [f'{hh:02d} UTC\n{(hh - 5) % 24:02d} h Perú' for hh in range(0, 24, 3)], fontsize=8); ax.set_yticks(range(4), VN)
ax.set_title('Error de la v18 por hora (RMSE/C: 0 = perfecto, 1 = igual que la climatología)', fontsize=10)
fig.colorbar(im); fig.savefig('../../docs/diagnostico_v18_horas.png', dpi=90); print('\nfiguras en docs/diagnostico_v18_*.png')

# --- dónde falla el viento: error de la v18 / error de la climatología, por píxel (exámenes 1-4)
err = lambda F: np.sqrt(np.mean([((F[k].astype(np.float64) - E[k]['Y']) ** 2).mean(0) for k in EX], 0))
rel = err(Q) / err({k: E[k]['cl'] for k in EX})                       # (70,35,4): <1 = le ganamos a la climatología
dem = d['dem']; sl = np.hypot(*np.gradient(dem.astype(np.float64), 3000.0))
print('\nDónde falla el viento (error v18 / error climatología por píxel; 1 = no le ganamos):')
for v in (2, 3):
    r = rel[..., v]; print(f'  {VN[v]:22s} mediana {np.median(r):.2f} | peor 10 % de píxeles {np.percentile(r, 90):.2f}'
                           f' | corr. con altura {np.corrcoef(r.ravel(), dem.ravel())[0, 1]:+.2f}, con pendiente {np.corrcoef(r.ravel(), sl.ravel())[0, 1]:+.2f}')
    for nm, m in (('bajo (< 3000 m)', dem < 3000), ('medio', (dem >= 3000) & (dem < 4500)), ('alto (> 4500 m)', dem >= 4500)):
        print(f'      {nm:16s} {r[m].mean():.2f}  ({m.mean() * 100:.0f} % del mapa)')
fig, ax = plt.subplots(1, 3, figsize=(10, 6.5), constrained_layout=True)
for c, (img, ttl, cm, lim) in enumerate([(dem, 'Relieve (m)', 'terrain', None), (rel[..., 2], 'Viento U: error / climatología', 'RdYlGn_r', (0.4, 1.1)),
                                          (rel[..., 3], 'Viento V: error / climatología', 'RdYlGn_r', (0.4, 1.1))]):
    im = ax[c].imshow(img, origin='lower', extent=ext_w, cmap=cm, **({} if lim is None else dict(vmin=lim[0], vmax=lim[1])))
    ax[c].contour(dem, levels=[3000, 4500], colors='k', linewidths=0.6, origin='lower', extent=ext_w)
    ax[c].set_title(ttl, fontsize=9); ax[c].set_xticks([]); ax[c].set_yticks([]); fig.colorbar(im, ax=ax[c], shrink=0.7)
fig.suptitle('¿Dónde falla el viento? (verde = le ganamos a la climatología; rojo = no; líneas: 3000 y 4500 m)', fontsize=10)
fig.savefig('../../docs/diagnostico_v18_viento.png', dpi=85); print('figura docs/diagnostico_v18_viento.png')
