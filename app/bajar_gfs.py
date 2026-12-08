"""Baja el GFS de hoy con `app/gfs_forecast.py` (llamada de la plantilla, sin cambios) y lo guarda para pronosticar.py.

past_hours=30: la tabla `ini` necesita las 00 UTC del día de cada hora pronosticada. Horizonte 72 h.
Uso:  python app/bajar_gfs.py app/salidas/gfs_hoy.npz
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gfs_forecast import get_gfs_forecast  # noqa: E402

dst = Path(sys.argv[1] if len(sys.argv) > 1 else 'app/salidas/gfs_hoy.npz')
ahora = datetime.now(timezone.utc).strftime('%Y%m%d%H')
X, t = get_gfs_forecast(forecast_hours=72, past_hours=30)
dt = np.diff(np.array([np.datetime64(f'{k[:4]}-{k[4:6]}-{k[6:8]}T{k[8:]}') for k in t]).astype('datetime64[h]').astype(int))
assert (dt == 1).all(), 'horas no consecutivas en la respuesta de Open-Meteo'
assert any(k[:8] == ahora[:8] and k[8:] == '00' for k in t), 'falta las 00 UTC de hoy: revisa past_hours'
dst.parent.mkdir(parents=True, exist_ok=True)
np.savez_compressed(dst, X=X, times=t, descargado=ahora)
print(f'{dst}: {X.shape}, {t[0]}..{t[-1]} UTC, descargado {ahora} UTC')
