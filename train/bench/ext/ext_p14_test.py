"""ext P14f. En el TEST: anomalía media predicha (vs clim trn) de cal_r10 (LB 0.47329) y cal_r10p0 (LB 0.48426), y de
miembros normales vs _todo (P0). ¿P0 ya absorbe la corrección P14? ¿La diferencia D = p0 − r10 (que ganó +0.011 en el LB)
apunta en la dirección de la corrección P14 (Δ = (a−1)·m, por semanas)?"""
import numpy as np, pandas as pd
from common import load, split, hour, climatology, OUT
d = load(); trn, val, ev = split(d['ttr']); hte = hour(d['tte']); m3 = hte % 3 == 0
cl = climatology(d['Ytr'][trn], d['ttr'][trn]).astype(np.float64)[hte][m3]; asd = (d['Ytr'][trn] - climatology(d['Ytr'][trn], d['ttr'][trn])[hour(d['ttr'])[trn]]).std((0, 1, 2))
T = lambda n: np.load(f'{OUT}/{n}.npz')['test'].astype(np.float64)[m3]
wk = pd.to_datetime(d['tte'][m3], format='%Y%m%d%H').isocalendar().week.values; hh = hte[m3]
def media(P):
    M = np.zeros_like(P)
    for w in np.unique(wk):
        for k in range(0, 24, 3): s = (wk == w) & (hh == k); M[s] = (P - cl)[s].mean(0)
    return M
fmt = lambda P: ' '.join(f'{x:+6.2f}' for x in (P - cl).mean((0, 1, 2)))
print('anomalía media del test (RH T U V) vs clim trn')
for n in ['cal_r10', 'cal_r10p0', 'analog', 'analog_todo', 'eof', 'eof_todo', 'starter_s0', 'starter_s0_todo']: print(f'{n:16s} {fmt(T(n))}')
for suf in ['', '_todo']:
    P = cl + np.load(f'{OUT}/tab_mos_t60{suf}_te.npy').astype(np.float64).transpose(0, 2, 3, 1)[m3] * asd; print(f'{"mos_t60" + suf:16s} {fmt(P)}')
R, Q = T('cal_r10'), T('cal_r10p0'); D = Q - R; Dl = (np.array([0.8, 1.15, 1, 1]) - 1) * media(R)
for v, nm in enumerate('RH T'.split()):
    a, b = D[..., v].ravel(), Dl[..., v].ravel()
    print(f'{nm}: D medio {a.mean():+.3f} | Δ_P14 medio {b.mean():+.3f} | corr(D, Δ) {np.corrcoef(a, b)[0, 1]:+.2f} | corr de las medias por píxel·hora·semana {np.corrcoef(media(Q)[..., v].ravel() - media(R)[..., v].ravel(), b)[0, 1]:+.2f}')
