"""ext P10. Ventaja relativa de cada miembro frente a st_full según los días desde el fin del train (hueco).
Mismos días de val, dos versiones: miembros normales (fin 15-jun: hueco 1..15 d) y _g0601 (fin 31-may: hueco 16..30 d).
Comparar miembros en el mismo día cancela el tiempo meteorológico. Se ajusta pendiente de la ventaja vs hueco."""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
Y = d['Ytr'][ev].astype(np.float64); hv = h[ev]; dia = ts[ev].normalize(); ud = np.unique(dia)
def mos(suf, fin):
    m = trn0 & (ts < fin); cl = climatology(d['Ytr'][m], t[m]).astype(np.float64); asd = (d['Ytr'][m] - cl[h[m]]).std((0, 1, 2))
    return cl[hv] + np.load(f'{OUT}/tab_mos_t60{suf}_tr.npy').astype(np.float64).transpose(0, 2, 3, 1)[ev] * asd
S = lambda P, m: 1 - (np.sqrt(((P[m] - Y[m]) ** 2).mean((0, 1, 2))) / C_TEST).mean()
rows = []
for fin, suf, ref, others in [('2024-06-16', '', 'st_full_e2', {'starter': 'starter_ens3', 'analog': 'analog', 'eof': 'eof'}),
                              ('2024-06-01', '_g0601', 'st_full_g0601', {'starter': 'starter_g0601', 'analog': 'analog_g0601', 'eof': 'eof_g0601'})]:
    R = np.load(f'{OUT}/{ref}.npz')['val'].astype(np.float64); M = {k: np.load(f'{OUT}/{v}.npz')['val'].astype(np.float64) for k, v in others.items()}
    M['mos'] = mos(suf, fin)
    for dd in ud:
        m = dia == dd; gap = (dd - pd.Timestamp(fin)).days + 1
        rows.append(dict(gap=gap, ref=S(R, m), **{k: S(P, m) - S(R, m) for k, P in M.items()}))
df = pd.DataFrame(rows).sort_values('gap')
print(df.round(3).to_string(index=False))
for k in ['starter', 'analog', 'eof', 'mos']:
    b = np.polyfit(df.gap, df[k], 1); print(f'{k:8s} ventaja media {df[k].mean():+.4f} | pendiente {b[0] * 10:+.4f} por 10 días | hueco<=15: {df[df.gap <= 15][k].mean():+.4f}  >15: {df[df.gap > 15][k].mean():+.4f}')
print('st_full por día: pendiente', round(np.polyfit(df.gap, df.ref, 1)[0] * 10, 4), 'por 10 días (confundido con el tiempo)')
