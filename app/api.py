"""Publica la API estática v1 (app/contrato/pronostico.schema.json) a partir de la salida del motor.

api/v1/pronostico.json       todo (meta + 10 pueblos)
api/v1/pueblos/<id>.json     un pueblo
api/v1/grilla.json           campo 70×35 por hora (clase, viento, T) + viento GFS crudo, para el mapa
api/v1/validacion.json       comparación con estaciones (app/validacion/resultado_estaciones.json)
api/v1/openapi.json          descripción OpenAPI (app/contrato/openapi.json) y el esquema JSON
api/v1/ayer.json             «¿Cómo le fue ayer?» en SPHZ: lo escribe app/ayer.py (make live), no esta función
"""
import json
import shutil
import warnings
from pathlib import Path

import numpy as np

import reglas

APP = Path(__file__).resolve().parent
RAIZ = APP.parent
LATS_GFS = np.round(np.arange(-7.25, -11.25 - 1e-9, -0.25), 2).tolist()   # como app/gfs_forecast.py: fila 0 = norte
LONS_GFS = np.round(np.arange(-79.0, -76.0 + 1e-9, 0.25), 2).tolist()


def _escribir(ruta, doc):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    return ruta


def grilla(Y, t, st, Xgfs=None, G=None):
    """G (GFS interpolado a 3 km) es opcional: con él cada hora lleva clase_gfs para el comparador del mapa."""
    dem = st['dem'].astype(np.float64)
    horas = []
    for n, k in enumerate(t):
        c = reglas.clase(Y[n], dem)   # (70,35), la cota de cada celda corrige la presión
        horas.append(dict(t=str(k), clase=''.join(map(str, c.ravel().tolist())),
                          u=np.rint(Y[n, ..., 2] * 10).astype(int).ravel().tolist(), v=np.rint(Y[n, ..., 3] * 10).astype(int).ravel().tolist(),
                          T=np.rint((Y[n, ..., 1] - 273.15) * 10).astype(int).ravel().tolist()))
        if G is not None:   # misma regla y misma cota que el `cg` de los pueblos
            horas[-1]['clase_gfs'] = ''.join(map(str, reglas.clase(G[n], dem).ravel().tolist()))
    gfs: dict = dict(filas=17, columnas=13, lat=LATS_GFS, lon=LONS_GFS, horas=[])
    if Xgfs is None or len(Xgfs) != len(t):
        warnings.warn('sin GFS crudo de las horas publicadas: grilla.gfs.horas va vacío (el comparador del mapa no se dibuja)')
    else:
        gfs['horas'] = [dict(t=str(k), u=np.rint(Xgfs[n, ..., 2] * 10).astype(int).ravel().tolist(),
                             v=np.rint(Xgfs[n, ..., 3] * 10).astype(int).ravel().tolist()) for n, k in enumerate(t)]
    return dict(version='1', filas=70, columnas=35, lat=np.round(st['wlat'], 4).tolist(), lon=np.round(st['wlon'], 4).tolist(),
                dem=np.rint(dem).astype(int).ravel().tolist(), horas=horas, gfs=gfs)


def validacion():
    ruta = APP / 'validacion' / 'resultado_estaciones.json'
    r = json.loads(ruta.read_text())['horarias']
    est, hm, hg, n = [], 0.0, 0.0, 0
    for nombre, x in r.items():
        b = x['B_jul24_mar25']
        if 'modelo' not in b:   # comparar() no evalúa con menos de 10 horas
            continue
        est.append(dict(nombre=nombre, horas=b['n'], acierto_modelo=b['modelo']['acierto_IC'], acierto_gfs=b['gfs']['acierto_IC'],
                        precision_verde_modelo=(b['modelo']['precision_verde'] or [None])[0], precision_verde_gfs=(b['gfs']['precision_verde'] or [None])[0]))
        n += b['n']; hm += b['n'] * b['modelo']['acierto_IC'][0]; hg += b['n'] * b['gfs']['acierto_IC'][0]
    return dict(version='1', periodo='jul-2024 a mar-2025, horas de 7 a 16 de Lima, fuera del entrenamiento',
                fuente='SENAMHI (sin control de calidad) y NOAA ISD (aeropuerto de Anta, SPHZ)', estaciones=est,
                total=dict(horas=n, acierto_modelo=round(hm / n, 1), acierto_gfs=round(hg / n, 1)))


def exportar(out, Y, t, st, destino, Xgfs=None, G=None):
    """Escribe api/v1 bajo `destino`. Devuelve la lista de archivos escritos."""
    v1 = Path(destino) / 'v1'
    hechos = [_escribir(v1 / 'pronostico.json', out)]
    hechos += [_escribir(v1 / 'pueblos' / f"{p['id']}.json", p) for p in out['pueblos'].values()]
    hechos.append(_escribir(v1 / 'grilla.json', grilla(Y, t, st, Xgfs, G)))
    hechos.append(_escribir(v1 / 'validacion.json', validacion()))
    for f in ('openapi.json', 'pronostico.schema.json'):   # la descripción y el esquema viajan con los datos
        shutil.copyfile(APP / 'contrato' / f, v1 / f); hechos.append(v1 / f)
    return hechos
