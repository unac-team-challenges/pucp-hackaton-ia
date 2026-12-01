"""ext P1/P2. MOS por píxel y hora (ridge, como tablas.py), medido en val 16-30 jun con hueco de 1 y 16 días.
P1 (rocío): para RH, predecir el punto de rocío Td (Magnus) y volver a RH con la T predicha por el MOS de T.
   Idea: Td es casi lineal en el GFS; la RH es acotada y no lineal en el régimen seco del test.
P2 (tendencia): agregar al MOS un regresor lineal en el tiempo (días desde el inicio), extrapolado al periodo objetivo.
Salida: score por variable y RMSE de RH en las horas de val más secas (tercil seco de la anomalía de RH del GFS)."""
import numpy as np, pandas as pd
from common import load, split, hour, interp, C_TEST
d = load(); trn0, val, ev = split(d['ttr']); t = d['ttr']; h = hour(t); ts = pd.to_datetime(t, format='%Y%m%d%H')
G = interp(d['Xtr'], d).astype(np.float64); Y = d['Ytr'].astype(np.float64)
es = lambda Tk: 6.112 * np.exp(17.67 * (Tk - 273.15) / (Tk - 273.15 + 243.5))
def td(RH, Tk):
    a = np.log(np.clip(RH, 1, 100) / 100 * es(Tk) / 6.112); return 273.15 + 243.5 * a / (17.67 - a)
YTD = td(Y[..., 0], Y[..., 1]); GTD = td(G[..., 0], G[..., 1])
day = ((ts - ts[0]).days.values / 30.0)
def mos(fit, target, extra_t=False, use_td=False):
    out = np.zeros((ev.sum(), 70, 35)); hv = h[ev]
    for k in range(0, 24, 3):
        f = np.where(fit & (h == k))[0]; v = np.where(ev & (h == k))[0]
        def A(i):
            cols = [np.ones(G[i].shape[:3] + (1,)), G[i]]
            if use_td: cols.append(GTD[i][..., None])
            if extra_t: cols.append(np.broadcast_to(day[i][:, None, None, None], G[i].shape[:3] + (1,)))
            return np.concatenate(cols, -1)
        Af, Av = A(f), A(v); p = Af.shape[-1]; lam = 1e-3 * len(f)
        AtA = np.einsum('nijk,nijl->ijkl', Af, Af) + lam * np.eye(p); AtA[..., 0, 0] -= lam
        w = np.linalg.solve(AtA, np.einsum('nijk,nij->ijk', Af, target[f])[..., None])[..., 0]
        out[hv == k] = np.einsum('nijk,ijk->nij', Av, w)
    return out
Yv = Y[ev]; ganom = G[ev][..., 0].mean((1, 2)); dry = ganom <= np.quantile(ganom, 1 / 3)
r = lambda P, Q, m=slice(None): np.sqrt(((P[m] - Q[m]) ** 2).mean())
for nom, fin in [('hueco 1 d', '2024-06-16'), ('hueco 16 d', '2024-06-01')]:
    fit = trn0 & (ts < fin)
    T_ = mos(fit, Y[..., 1]); RH_ = mos(fit, Y[..., 0])
    RHtd = np.clip(100 * es(mos(fit, YTD, use_td=True)) / es(T_), 0, 100)
    RHtr = mos(fit, Y[..., 0], extra_t=True); T_tr = mos(fit, Y[..., 1], extra_t=True)
    U_ = mos(fit, Y[..., 2]); V_ = mos(fit, Y[..., 3]); U_tr = mos(fit, Y[..., 2], extra_t=True); V_tr = mos(fit, Y[..., 3], extra_t=True)
    sc = lambda a, b, c, e: 1 - np.mean([r(a, Yv[..., 0]) / C_TEST[0], r(b, Yv[..., 1]) / C_TEST[1], r(c, Yv[..., 2]) / C_TEST[2], r(e, Yv[..., 3]) / C_TEST[3]])
    print(f'{nom}: MOS base {sc(RH_, T_, U_, V_):.4f} | RH vía rocío {sc(RHtd, T_, U_, V_):.4f} | RH promedio directo+rocío {sc((RH_ + RHtd) / 2, T_, U_, V_):.4f} | tendencia {sc(RHtr, T_tr, U_tr, V_tr):.4f}', flush=True)
    print(f'   RMSE RH todo / tercil seco: directo {r(RH_, Yv[..., 0]):.2f}/{r(RH_, Yv[..., 0], dry):.2f} rocío {r(RHtd, Yv[..., 0]):.2f}/{r(RHtd, Yv[..., 0], dry):.2f} tendencia {r(RHtr, Yv[..., 0]):.2f}/{r(RHtr, Yv[..., 0], dry):.2f}', flush=True)
