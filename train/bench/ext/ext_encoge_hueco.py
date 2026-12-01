"""ext P3. ¿Con hueco conviene encoger la anomalía hacia la climatología? pred' = clim + a·(pred − clim), a por
variable, elegido en una mitad de val (bloques 7 días) y aplicado en la otra. Se compara el a óptimo de cada miembro
sin hueco y con hueco de 15 días (_g0601). clim = media por hora y píxel del train de cada caso (anterior al corte).
Si con hueco el a óptimo baja claramente de 1, el test (hueco 2-35 d) pediría encoger según la distancia."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
Y = d['Ytr'][ev].astype(np.float64); hv = h[ev]; dd = np.array([k[:8] for k in t[ev]]); ud = np.unique(dd)
halves = [np.isin(dd, ud[:7]), np.isin(dd, ud[7:])]
A = [0.6, 0.7, 0.8, 0.9, 1.0, 1.1]
def run(name, fin):
    cl = climatology(d['Ytr'][trn0 & (ts < fin)], t[trn0 & (ts < fin)]).astype(np.float64)[hv]
    P = np.load(f'{OUT}/{name}.npz')['val'].astype(np.float64); an = P - cl
    err = lambda a, m, v: ((cl[m][..., v] + a * an[m][..., v] - Y[m][..., v]) ** 2).mean()
    tot = np.zeros(4); best = []
    for f, ap in [(0, 1), (1, 0)]:
        for v in range(4):
            a = min(A, key=lambda a: err(a, halves[f], v)); best.append(a); tot[v] += err(a, halves[ap], v) * halves[ap].sum()
    s_cv = 1 - (np.sqrt(tot / len(Y)) / C_TEST).mean(); s0 = 1 - (np.sqrt(((P - Y) ** 2).mean((0, 1, 2))) / C_TEST).mean()
    print(f'{name:18s} sin encoger {s0:.4f} | encogido CV {s_cv:.4f} ({s_cv - s0:+.4f}) | a elegidos (mitad1 RH,T,U,V; mitad2) {best}')
for n, fin in [('st_full_s0', '2024-06-16'), ('st_full_g0601', '2024-06-01'), ('starter_s0', '2024-06-16'), ('starter_g0601', '2024-06-01'),
               ('analog', '2024-06-16'), ('analog_g0601', '2024-06-01'), ('eof', '2024-06-16'), ('eof_g0601', '2024-06-01')]:
    run(n, fin)
