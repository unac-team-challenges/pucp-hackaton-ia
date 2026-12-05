"""Variables del valle (docs/plan_mejora_gpu.md §13), derivadas SOLO del GFS y del DEM oficiales. El viento V (norte-sur)
es la peor variable (RMSE/clim 0,75; 0,94 a las 21 UTC): en el Callejón de Huaylas lo mueven la canalización por el
valle y las brisas térmicas de ladera, que el GFS (27 km) no resuelve.
Genera out/tab_valle_{tr,te}.npy (n,8,70,35), estandarizadas con trn (respeta TRN_END / VAL_START):
  0 viento a lo largo del eje local del valle   1 viento a través del valle
  2 (0) × coseno cenital (de día)               3 viento contra la ladera × sol sobre la ladera (ladera calentada)
  4-7 gradiente a escala del dominio del GFS crudo: dT/dx, dT/dy, dRH/dx, dRH/dy (contraste costa–Amazonía, motor térmico)
Eje del valle: autovector de menor curvatura del Hessiano del DEM suavizado (σ = 3 px ≈ 9 km), orientado al norte.
Uso: python valle.py"""
import numpy as np, pandas as pd
from scipy.ndimage import gaussian_filter
from common import load, split, interp, OUT

d = load(); trn = split(d['ttr'])[0]
zs = gaussian_filter(d['dem'].astype(np.float64), 3, mode='nearest')
gy, gx = np.gradient(zs, 3000.0)                    # fila = norte, columna = este
hyy, hyx = np.gradient(gy, 3000.0); hxy, hxx = np.gradient(gx, 3000.0)
H = np.stack([np.stack([hxx, (hxy + hyx) / 2], -1), np.stack([(hxy + hyx) / 2, hyy], -1)], -2)   # (70,35,2,2) en (x, y)
w, v = np.linalg.eigh(H)
ax = np.take_along_axis(v, np.argmin(np.abs(w), -1)[..., None, None], -1)[..., 0]   # (70,35,2) = (ex, ey)
ax *= np.where(ax[..., 1:] < 0, -1, 1)              # sentido: hacia el norte
dzy, dzx = np.gradient(d['dem'].astype(np.float64), 3000.0)
gx_, gy_ = np.linspace(-1, 1, 13), np.linspace(-1, 1, 17)


def solar(t):   # igual que tablas.py: coseno cenital e incidencia sobre la ladera
    ts = pd.to_datetime(t, format='%Y%m%d%H'); doy = ts.day_of_year.values[:, None, None]; hr = ts.hour.values[:, None, None]
    LAT, LON = np.meshgrid(np.radians(d['wlat']), d['wlon'], indexing='ij')
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365); ha = np.radians(15 * (hr + LON / 15 - 12))
    cz = np.sin(LAT) * np.sin(dec) + np.cos(LAT) * np.cos(dec) * np.cos(ha)
    az = np.arctan2(np.sin(ha), np.cos(ha) * np.sin(LAT) - np.tan(dec) * np.cos(LAT)) + np.pi
    slope = np.arctan(np.hypot(dzx, dzy)); asp = np.arctan2(-dzx, -dzy) % (2 * np.pi); sz = np.sqrt(np.clip(1 - cz ** 2, 0, 1))
    inc = cz * np.cos(slope) + sz * np.sin(slope) * np.cos(az - asp)
    return np.clip(cz, 0, None), np.clip(inc, 0, None) * (cz > 0)


def gradientes(X):
    """Pendiente media del campo GFS crudo (17×13, fila 0 = norte) en x (este) y en y (norte), por variable."""
    A = X - X.mean((1, 2), keepdims=True)
    ddx = (A * gx_[None, None, :, None]).sum((1, 2)) / (gx_ ** 2).sum() / 17
    ddy = -(A * gy_[None, :, None, None]).sum((1, 2)) / (gy_ ** 2).sum() / 13    # fila 0 = norte: y crece hacia el sur
    return ddx, ddy


def tabla(X, t):
    G = interp(X, d).astype(np.float64); U, V = G[..., 2], G[..., 3]
    al = U * ax[..., 0] + V * ax[..., 1]; cr = -U * ax[..., 1] + V * ax[..., 0]
    cz, inc = solar(t)
    up = U * dzx + V * dzy
    ddx, ddy = gradientes(X)
    cte = lambda a: np.broadcast_to(a[:, None, None], (len(X), 70, 35))
    return np.stack([al, cr, al * cz, up * inc, cte(ddx[:, 1]), cte(ddy[:, 1]), cte(ddx[:, 0]), cte(ddy[:, 0])], 1)


Ftr, Fte = tabla(d['Xtr'], d['ttr']), tabla(d['Xte'], d['tte'])
mu, sd = Ftr[trn].mean((0, 2, 3), keepdims=True), Ftr[trn].std((0, 2, 3), keepdims=True) + 1e-9
np.save(f'{OUT}/tab_valle_tr.npy', ((Ftr - mu) / sd).astype(np.float16)); np.save(f'{OUT}/tab_valle_te.npy', ((Fte - mu) / sd).astype(np.float16))
print('valle listo', Ftr.shape, '| eje medio del valle (grados desde el norte):',
      round(float(np.degrees(np.arctan2(ax[..., 0], ax[..., 1])).mean()), 1))
