"""Envío v1 (sin horas futuras): blend_ens3_unetnd + MOS por hora con los pesos medidos en 12 §2.
Modelos entrenados hasta el 15-jun (no con todo el train): sirve para CALIBRAR val <-> LB, no es el envío final."""
import numpy as np, zipfile
from common import load, split, hour, climatology, write_submission, OUT, SUBMITS
d = load(); trn = split(d['ttr'])[0]; tte = d['tte']; h = hour(tte)
clim = climatology(d['Ytr'][trn], d['ttr'][trn])
asd = (d['Ytr'][trn] - clim[hour(d['ttr'][trn])]).std((0, 1, 2))
B = np.load(f'{OUT}/blend_ens3_unetnd.npz')['test']
M = clim[h] + np.load(f'{OUT}/tab_mos_te.npy').astype(np.float32).transpose(0, 2, 3, 1) * asd
W = {0: .9, 3: .1, 6: 0, 9: 0, 12: 0, 15: .1, 18: .3, 21: .3}   # mos_hora_sinfuturo.out, todo val
w = np.array([W.get(k, 0) for k in h], np.float32)[:, None, None, None]
P = (1 - w) * B + w * M
P[..., 0] = np.clip(P[..., 0], 0, 100)
lo, hi = d['Ytr'].min(0), d['Ytr'].max(0)  # rango por píxel y variable visto en train: el MOS extrapola con el test seco
fuera = ((P < lo) | (P > hi)).mean((0, 1, 2)); P = np.clip(P, lo, hi)
print('fracción recortada al rango de train por píxel (RH,T,U,V):', fuera.round(5))
dst = f'{SUBMITS}/tigers_v1_sinfuturo.csv'
sub = write_submission(P, tte, dst)
with zipfile.ZipFile(dst + '.zip', 'w', zipfile.ZIP_DEFLATED) as z: z.write(dst, 'tigers_v1_sinfuturo.csv')
print(sub.shape, sub[['RH', 'T', 'U', 'V']].describe().loc[['mean', 'min', 'max']].round(2))
