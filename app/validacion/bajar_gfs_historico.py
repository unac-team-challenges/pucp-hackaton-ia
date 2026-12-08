"""Baja GFS histórico (Open-Meteo, función de la plantilla) en bloques de 14 días, jul–dic 2024."""
import sys, datetime as dt, numpy as np, pathlib
sys.path.insert(0, 'app'); from gfs_forecast import get_gfs_forecast
out = pathlib.Path(sys.argv[1]); out.mkdir(exist_ok=True)
import os
INI, FIN = (dt.date.fromisoformat(x) for x in os.environ.get("RANGO", "2024-07-01,2024-12-31").split(","))
d = INI
while d <= FIN:
    e = min(d + dt.timedelta(days=13), FIN)
    f = out / f'gfs_{d:%Y%m%d}.npz'
    if not f.exists():
        X, t = get_gfs_forecast(start_date=str(d), end_date=str(e))
        np.savez_compressed(f, X=X, times=t); print(f.name, X.shape, flush=True)
    d = e + dt.timedelta(days=1)
