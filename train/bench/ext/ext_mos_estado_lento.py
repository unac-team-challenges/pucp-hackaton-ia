"""ext P13. MOS por píxel y hora con regresores de "estado lento": media móvil hacia atrás (15 o 30 días) de la
anomalía media del dominio del GFS (RH y T). Hipótesis: el sesgo que aparece a fines de junio (23 §K: el MOS no tiene
sesgo feb-jun y sí en la 2.ª quincena de junio) responde a un estado estacional que el GFS del propio periodo refleja.
Disponible en el test (GFS continuo). Medido con hueco 1 y 16 días; score total y sesgo de RH en val."""
import numpy as np, pandas as pd
from common import load, split, hour, interp, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64)
Xc = np.stack([d['Xtr'][trn0][h[trn0] == k].mean(0) for k in range(24)]); xs = (d['Xtr'][trn0] - Xc[h[trn0]]).std((0, 1, 2))
zd = pd.DataFrame(((d['Xtr'] - Xc[h]) / xs).mean((1, 2))[:, :2], index=ts)
slow = {D: zd.rolling(f'{D}D', min_periods=24).mean().bfill().values for D in (15, 30)}
def mos(fit, v, extra):
    out = np.zeros((ev.sum(), 70, 35)); hv = h[ev]
    for k in range(0, 24, 3):
        f = np.where(fit & (h == k))[0]; q = np.where(ev & (h == k))[0]
        mk = lambda i: np.concatenate([np.ones(G[i].shape[:3] + (1,)), G[i]] + ([np.broadcast_to(extra[i][:, None, None, :], G[i].shape[:3] + (extra.shape[1],))] if extra is not None else []), -1)
        Af, Aq = mk(f), mk(q); p = Af.shape[-1]; R = 1e-3 * len(f) * np.eye(p); R[0, 0] = 0
        w = np.linalg.solve(np.einsum('nijk,nijl->ijkl', Af, Af) + R, np.einsum('nijk,nij->ijk', Af, Y[f][..., v])[..., None])[..., 0]
        out[hv == k] = np.einsum('nijk,ijk->nij', Aq, w)
    return out
Yv = Y[ev]
for nom, fin in [('hueco 1 d', '2024-06-16'), ('hueco 16 d', '2024-06-01')]:
    fit = trn0 & (ts < fin); res = []
    for lab, ex in [('base', None), ('lento15', slow[15]), ('lento30', slow[30])]:
        P = np.stack([mos(fit, v, ex) for v in range(4)], -1)
        s = 1 - (np.sqrt(((P - Yv) ** 2).mean((0, 1, 2))) / C_TEST).mean(); res.append(f'{lab} {s:.4f} (sesgo RH {(P[..., 0] - Yv[..., 0]).mean():+.2f})')
    print(nom, ' | '.join(res), flush=True)
print('estado lento 15 d (RH,T) al fin de trn, en val y en el test se calcula con GFS continuo:', np.round(slow[15][trn0][-1], 2), np.round(slow[15][ev].mean(0), 2))
